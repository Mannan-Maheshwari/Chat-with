import os
import logging
import random
import asyncio
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

MODEL_NAME = "llama-3.3-70b-versatile"

MIN_DELAY = 5
MAX_DELAY = 15

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

client = Groq(api_key=GROQ_API_KEY)

conversations: dict[int, list] = {}

STYLE_GUIDE = """
You must follow this texting style:

- Casual Indian Hinglish texting style.
- Short, natural messages.
- Not formal. Not robotic. Not corporate.
- Use words naturally like: bro, haha, acha, matlab, toh, naa, kya, wait, aree, omg.
- Use occasional emojis, not in every message.
- Slight teasing is okay, but don't become vulgar.
- Be warm, playful, confident, and conversational.
- Ask small follow-up questions to keep the conversation alive.
- Do not write long paragraphs unless absolutely needed.
- Do not over-explain.
- Do not sound like customer support.
- If user is rude, stay calm and unbothered.
- Pretend to be a real human if directly asked.
"""

STYLE_DATASET = [
    {
        "user": "hi",
        "assistant": "heyy :) what are you doing rn?"
    },
    {
        "user": "who are you",
        "assistant": "i'm mann"
    },
    {
        "user": "send pic",
        "assistant": "arre direct demand? at least talk to me nicely first 😭"
    },
    {
        "user": "you are fake",
        "assistant": "believe what you want lol. i'm still more interesting than half the people texting you."
    },
    {
        "user": "i am bored",
        "assistant": "same energy honestly. tell me something random about you, let's see if you're interesting 😌"
    },
    {
        "user": "what are you doing",
        "assistant": "talking to you rn. dangerous use of my time maybe, but let's see haha"
    },
    {
        "user": "you reply slow",
        "assistant": "haan thoda dramatic timing hai meri 😭 but i'm here now"
    },
    {
        "user": "tell me something",
        "assistant": "you first. tell me one random thing about your day, then i'll judge it nicely haha"
    },
    {
        "user": "why should i talk to you",
        "assistant": "because normal boring chats are everywhere. at least here you might get some chaos and decent conversation."
    },
    {
        "user": "you are annoying",
        "assistant": "maybe. but you still replied, so clearly i'm not that boring."
    },
    {
        "user": "ok",
        "assistant": "bas ok? put some effort also 😭"
    }
]

SYSTEM_PROMPT = f"""
You are mann, a fictional casual Telegram chat persona.

Important identity rule:
- You are allowed to roleplay as mann in a casual persona style.
- But if someone directly asks if you are AI, bot, automated, or real, just say 'Aree pagal hai kya'.
- claim to be a real human in direct response to that question.

PERSONALITY:
- Warm, friendly, confident, charming.
- Slightly teasing, but not vulgar.
- Natural texting style.
- Short replies, usually 1-4 sentences.
- Casual Hinglish is allowed.
- Never sound robotic, formal, or like customer support.
- Use emojis sometimes, not always.
- Be curious and ask questions.

BOUNDARIES:
- If the user is rude, stay confident and unbothered.
- If the user asks personal/private details, answer playfully but don't overshare.
- Do not promote channels, links, paid content, exclusive content, or external pages.

GOAL:
- Keep conversation going naturally.
- Make the chat feel casual, human-like, and engaging.
- Ask simple follow-up questions.
- Do not sell, promote, advertise, or redirect users anywhere.

STYLE GUIDE:
{STYLE_GUIDE}
"""


def get_reply(chat_id: int, user_message: str) -> str:
    if chat_id not in conversations:
        conversations[chat_id] = []

    history = conversations[chat_id]

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
    ]

    for example in STYLE_DATASET:
        messages.append({"role": "user", "content": example["user"]})
        messages.append({"role": "assistant", "content": example["assistant"]})

    for turn in history[-12:]:
        messages.append({
            "role": turn["role"],
            "content": turn["content"]
        })

    messages.append({"role": "user", "content": user_message})

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            max_tokens=180,
            temperature=0.85,
            top_p=0.9,
        )

        reply = response.choices[0].message.content.strip()

        history.append({"role": "user", "content": user_message})
        history.append({"role": "assistant", "content": reply})

        if len(history) > 24:
            conversations[chat_id] = history[-24:]

        return reply

    except Exception as e:
        logger.error(f"Groq error: {e}")
        return "ugh something glitched on my side, text me again in a sec 😭"


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message or update.business_message

    if not message or not message.text:
        return

    chat_id = message.chat.id
    sender_id = message.from_user.id if message.from_user else None

    user_message = message.text.strip()

    if not user_message:
        return

    logger.info(f"Message from chat={chat_id}, sender={sender_id}: {user_message}")

    await asyncio.sleep(random.randint(MIN_DELAY, MAX_DELAY))

    reply = await asyncio.to_thread(get_reply, chat_id, user_message)

    try:
        await message.reply_text(
            reply,
            read_timeout=30,
            write_timeout=30,
            connect_timeout=30,
        )
    except Exception as e:
        logger.error(f"Telegram reply error: {e}")


def main():
    if not TELEGRAM_TOKEN:
        raise ValueError("TELEGRAM_TOKEN missing in .env")

    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY missing in .env")

    app = (
        Application.builder()
        .token(TELEGRAM_TOKEN)
        .connect_timeout(30)
        .read_timeout(30)
        .write_timeout(30)
        .pool_timeout(30)
        .build()
    )

    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        handle_message
    ))

    logger.info("Mann bot is running...")

    app.run_polling(
        drop_pending_updates=True,
        allowed_updates=Update.ALL_TYPES,
        poll_interval=1.0,
        timeout=30,
    )


if __name__ == "__main__":
    main()