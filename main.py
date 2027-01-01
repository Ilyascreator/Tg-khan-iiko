
import os
import logging
import asyncio
import anthropic

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

logger = logging.getLogger(__name__)

API_KEY = os.getenv("ANTHROPIC_API_KEY")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

claude = anthropic.AsyncAnthropic(api_key=API_KEY) if API_KEY else None


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Здравствуйте! Я AI-помощник ресторана Хан.\n"
        "Задайте вопрос о продажах, управлении или работе ресторана."
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not claude:
        await update.message.reply_text("Не настроен ключ Claude API.")
        return

    try:
        response = await claude.messages.create(
            model="claude-sonnet-5-5",
            max_tokens=1000,
            system="Ты опытный консультант по управлению рестораном. "
                   "Отвечай на русском языке, понятно и по делу. "
                   "Не выдумывай данные о ресторане.",
            messages=[
                {
                    "role": "user",
                    "content": update.message.text
                }
            ]
        )

        answer = response.content[0].text
        await update.message.reply_text(answer)

    except Exception as e:
        logger.exception("Ошибка Claude API")
        await update.message.reply_text(
            f"Ошибка AI: {type(e).__name__}. Проверьте логи Railway."
        )


async def error_handler(update, context):
    logger.error("Ошибка Telegram: %s", context.error)


def main():
    if not TELEGRAM_TOKEN:
        raise RuntimeError("Не задан TELEGRAM_BOT_TOKEN")

    if not API_KEY:
        raise RuntimeError("Не задан ANTHROPIC_API_KEY")

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )
    app.add_error_handler(error_handler)

    logger.info("AI-помощник ресторана Хан запущен")

    app.run_polling()


if __name__ == "__main__":
    main()
