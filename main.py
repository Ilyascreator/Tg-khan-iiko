
import os
import logging
import anthropic

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

claude = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY")
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Здравствуйте! Я AI-помощник ресторана Хан. Задайте свой вопрос."
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        response = claude.messages.create(
            model="claude-sonnet-4-5-20250929",
            max_tokens=1000,
            messages=[
                {
                    "role": "user",
                    "content": update.message.text
                }
            ]
        )

        answer = response.content[0].text
        await update.message.reply_text(answer)

    except Exception:
        logger.exception("Ошибка Claude API")
        await update.message.reply_text(
            "Не удалось получить ответ от AI. Попробуйте позже."
        )


def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN")

    if not token:
        raise RuntimeError("Не задан TELEGRAM_BOT_TOKEN")

    if not os.getenv("ANTHROPIC_API_KEY"):
        raise RuntimeError("Не задан ANTHROPIC_API_KEY")

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    logger.info("Бот с Claude запущен")
    app.run_polling()


if __name__ == "__main__":
    main()
