# Telegram Setup

CasaPing sends accepted rental listings through a Telegram bot.

1. Open Telegram and chat with `@BotFather`.
2. Run `/newbot` and follow the prompts.
3. Copy the bot token into `TELEGRAM_BOT_TOKEN`.
4. Start a chat with your new bot and send any message.
5. Get your chat ID. A common method is visiting:
   `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
6. Copy the chat ID into `TELEGRAM_CHAT_ID`.

Keep the bot token secret. Anyone with the token can control the bot.
