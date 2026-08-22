import asyncio
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, MessageHandler, CallbackQueryHandler, filters
from agent.core import AuraAgent
from config.settings import TELEGRAM_BOT_TOKEN, ALLOWED_USERS

logger = logging.getLogger(__name__)


class AuraTelegramBot:
    def __init__(self, agent: AuraAgent):
        self.agent = agent
        self.app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
        self._setup_handlers()
        self.pending_approvals = {}

    def _setup_handlers(self):
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_message))
        self.app.add_handler(MessageHandler(filters.PHOTO, self._handle_photo))
        self.app.add_handler(CallbackQueryHandler(self._handle_callback))

    async def _handle_message(self, update: Update, context):
        if ALLOWED_USERS and str(update.effective_user.id) not in ALLOWED_USERS:
            await update.message.reply_text("Sem permissão para usar a Aura.")
            return

        user_id = str(update.effective_user.id)
        text = update.message.text
        thinking = await update.message.reply_text("A pensar...")

        try:
            loop = asyncio.get_running_loop()
            response = await loop.run_in_executor(None, self.agent.process, user_id, text)

            if "[APROVAR]" in response:
                parts = response.split("[APROVAR]")
                text_part = parts[0].strip()
                approval_part = parts[1].strip() if len(parts) > 1 else ""
                await thinking.edit_text(text_part)
                cid = f"approve_{user_id}_{hash(approval_part) % 10000}"
                self.pending_approvals[cid] = {"description": approval_part}
                keyboard = InlineKeyboardMarkup([[
                    InlineKeyboardButton("✅ Aprovar", callback_data=f"yes_{cid}"),
                    InlineKeyboardButton("❌ Rejeitar", callback_data=f"no_{cid}")
                ]])
                await update.message.reply_text(f"⚠️ Confirma esta ação?\n\n{approval_part}", reply_markup=keyboard)
            else:
                await thinking.edit_text(response)
        except Exception as e:
            logger.error(f"Error: {e}")
            await thinking.edit_text(f"Desculpa, ocorreu um erro: {str(e)}")

    async def _handle_photo(self, update: Update, context):
        if ALLOWED_USERS and str(update.effective_user.id) not in ALLOWED_USERS:
            return
        await update.message.reply_text("📷 Recebi a imagem! Em breve saberei usá-la nas publicações.")

    async def _handle_callback(self, update: Update, context):
        query = update.callback_query
        await query.answer()
        data = query.data
        if data.startswith("yes_"):
            cid = data[4:]
            approval = self.pending_approvals.pop(cid, None)
            if approval:
                await query.edit_message_text(f"✅ Ação aprovada.\n\n{approval['description']}")
                if self.agent.memory:
                    self.agent.memory.add_audit({"action": "approved", "description": approval["description"]})
            else:
                await query.edit_message_text("Aprovação expirada.")
        elif data.startswith("no_"):
            cid = data[3:]
            self.pending_approvals.pop(cid, None)
            await query.edit_message_text("❌ Ação rejeitada.")

    def run(self):
        logger.info("Aura Telegram Bot iniciado")
        self.app.run_polling(drop_pending_updates=True)
