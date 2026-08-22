import os, logging
from telegram.ext import ApplicationBuilder, MessageHandler, filters

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s')

TOKEN = os.environ['TELEGRAM_BOT_TOKEN']

async def hello(update, context):
    await update.message.reply_text('Aura v3 esta online! Ola!')

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, hello))
print('Bot starting...')
app.run_polling()
