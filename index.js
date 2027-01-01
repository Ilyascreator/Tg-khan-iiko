
import { Telegraf } from "telegraf";
import Anthropic from "@anthropic-ai/sdk";

const botToken = process.env.TELEGRAM_BOT_TOKEN;
const apiKey = process.env.ANTHROPIC_API_KEY;

if (!botToken || !apiKey) {
  throw new Error("Не найдены TELEGRAM_BOT_TOKEN или ANTHROPIC_API_KEY в Railway Variables");
}

const bot = new Telegraf(botToken);

const claude = new Anthropic({
  apiKey
});

const conversations = new Map();

const SYSTEM_PROMPT = `
Ты — AI-помощник управляющего рестораном.
Общайся на русском языке.
Помогай анализировать работу ресторана,
выручку, продажи, склад, списания,
себестоимость и эффективность сотрудников.

Будь вежливым, конкретным и полезным.
Не придумывай финансовые показатели.
Если данных нет, прямо сообщай об этом.
Пока доступ к iiko не подключён,
не утверждай, что видишь реальные данные ресторана.
`;

bot.start(async (ctx) => {
  conversations.delete(ctx.chat.id);

  await ctx.reply(
    "Привет! Я AI-помощник управляющего рестораном. " +
    "Скоро подключу данные iiko. " +
    "Пока можешь задавать вопросы по управлению рестораном."
  );
});

bot.command("reset", async (ctx) => {
  conversations.delete(ctx.chat.id);
  await ctx.reply("История диалога очищена.");
});

bot.on("text", async (ctx) => {
  const chatId = ctx.chat.id;
  const question = ctx.message.text;

  if (question.startsWith("/")) return;

  await ctx.sendChatAction("typing");

  try {
    const history = conversations.get(chatId) || [];

    history.push({
      role: "user",
      content: question
    });

    const response = await claude.messages.create({
      model: process.env.ANTHROPIC_MODEL || "claude-sonnet-4-5-20250929",
      max_tokens: 1200,
      system: SYSTEM_PROMPT,
      messages: history.slice(-12)
    });

    const answer = response.content
      .filter(item => item.type === "text")
      .map(item => item.text)
      .join("\n");

    history.push({
      role: "assistant",
      content: answer
    });

    conversations.set(chatId, history.slice(-12));

    await ctx.reply(answer || "Не удалось получить ответ.");
  } catch (error) {
    console.error("Ошибка Claude:", error.message);
    await ctx.reply(
      "Не удалось получить ответ. Проверь настройки API в Railway."
    );
  }
});

bot.catch((error) => {
  console.error("Ошибка Telegram:", error);
});

bot.launch()
  .then(() => console.log("Telegram bot started"))
  .catch((error) => console.error("Bot startup error:", error));

process.once("SIGINT", () => bot.stop("SIGINT"));
process.once("SIGTERM", () => bot.stop("SIGTERM"));
