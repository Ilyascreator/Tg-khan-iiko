
import os
import logging
import hmac
import anthropic
from aiohttp import web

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
WEBHOOK_SECRET = os.getenv("IIKO_WEBHOOK_AUTH_TOKEN")
PORT = int(os.getenv("PORT", "8080"))

claude = anthropic.AsyncAnthropic(api_key=API_KEY) if API_KEY else None

web_runner = None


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
            system=(
                "Ты опытный консультант по управлению рестораном. "
                "Отвечай на русском языке, понятно и по делу. "
                "Не выдумывай данные о ресторане."
            ),
            messages=[
                {
                    "role": "user",
                    "content": update.message.text
                }
            ]
        )

        text_parts = []

        for block in response.content:
            if getattr(block, "type", None) == "text":
                block_text = getattr(block, "text", None)
                if block_text:
                    text_parts.append(block_text)

        answer = "\n".join(text_parts)

        if not answer:
            await update.message.reply_text(
                "Claude не вернул текстовый ответ."
            )
            return

        await update.message.reply_text(answer[:4000])

    except Exception as e:
        logger.exception("Ошибка Claude API: %s", e)
        await update.message.reply_text(
            f"Ошибка AI: {type(e).__name__}. Проверьте логи Railway."
        )


async def iiko_webhook(request):
    if not WEBHOOK_SECRET:
        logger.error("Не задан IIKO_WEBHOOK_AUTH_TOKEN")
        return web.Response(status=503, text="Webhook is not configured")

    received_token = request.headers.get("Authorization", "")

    if received_token.startswith("Bearer "):
        received_token = received_token[7:]

    if not hmac.compare_digest(received_token, WEBHOOK_SECRET):
        logger.warning("Отклонён вебхук с неверной авторизацией")
        return web.Response(status=401, text="Unauthorized")

    try:
        data = await request.json()
    except Exception:
        return web.Response(status=400, text="Invalid JSON")

    event_type = data.get("eventType", data.get("event", "unknown"))
    logger.info("Получен вебхук iiko. Тип события: %s", event_type)

    return web.json_response({"status": "received"})


async def health_check(request):
    return web.json_response({"status": "ok"})


async def start_web_server(application):
    global web_runner

    web_app = web.Application()
    web_app.router.add_post("/iiko-webhook", iiko_webhook)
    web_app.router.add_get("/health", health_check)

    web_runner = web.AppRunner(web_app)
    await web_runner.setup()

    site = web.TCPSite(web_runner, "0.0.0.0", PORT)
    await site.start()

    logger.info("HTTP-сервер запущен на порту %s", PORT)


async def stop_web_server(application):
    global web_runner

    if web_runner:
        await web_runner.cleanup()
        logger.info("HTTP-сервер остановлен")


async def error_handler(update, context):
    logger.error("Ошибка Telegram: %s", context.error)


def main():
    if not TELEGRAM_TOKEN:
        raise RuntimeError("Не задан TELEGRAM_BOT_TOKEN")

    if not API_KEY:
        raise RuntimeError("Не задан ANTHROPIC_API_KEY")

    app = (
        Application.builder()
        .token(TELEGRAM_TOKEN)
        .post_init(start_web_server)
        .post_shutdown(stop_web_server)
        .build()
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )
    app.add_error_handler(error_handler)

    logger.info("AI-помощник ресторана Хан запускается")
    app.run_polling()


if __name__ == "__main__":
    main()

