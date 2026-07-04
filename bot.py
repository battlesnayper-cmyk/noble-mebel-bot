import os
import logging
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", "0"))
MINI_APP_URL = os.getenv("MINI_APP_URL", "https://example.com")

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Forward qilingan xabar ID -> mijozning chat ID (xotirada saqlanadi)
# Eslatma: bot qayta ishga tushsa bu ro'yxat tozalanadi.
# Productionda buni bazaga (masalan SQLite) saqlash tavsiya etiladi.
forward_map = {}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🛒 Do'konni ochish", web_app=WebAppInfo(url=MINI_APP_URL))]
    ])
    await update.message.reply_text(
        f"Assalomu alaykum, {update.effective_user.first_name}! 🛋️\n\n"
        "Noble Mebel botiga xush kelibsiz. Quyidagi tugma orqali do'konimizni ochishingiz mumkin.",
        reply_markup=keyboard,
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Savol yoki buyurtma bo'yicha shu yerga yozing — operatorimiz tez orada javob beradi."
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    message = update.message

    # === Admin javob yozayotgan bo'lsa ===
    if chat_id == ADMIN_CHAT_ID:
        replied = message.reply_to_message
        if replied and replied.message_id in forward_map:
            customer_chat_id = forward_map[replied.message_id]
            try:
                await context.bot.copy_message(
                    chat_id=customer_chat_id,
                    from_chat_id=ADMIN_CHAT_ID,
                    message_id=message.message_id,
                )
            except Exception as e:
                logger.error(f"Mijozga javob yuborishda xatolik: {e}")
                await message.reply_text(
                    "⚠️ Xabarni yuborib bo'lmadi. Mijoz botni bloklagan bo'lishi mumkin."
                )
        else:
            await message.reply_text(
                'ℹ️ Mijozga javob berish uchun uning xabariga "Reply" qilib yozing.'
            )
        return

    # === Mijoz xabari — adminga forward qilinadi ===
    try:
        forwarded = await message.forward(ADMIN_CHAT_ID)
        forward_map[forwarded.message_id] = chat_id

        username_part = f" (@{update.effective_user.username})" if update.effective_user.username else ""
        await context.bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=f"👤 {update.effective_user.first_name}{username_part} dan yangi xabar.\n"
                 'Javob berish uchun shu xabarga "Reply" qiling.',
            reply_to_message_id=forwarded.message_id,
        )
        await message.reply_text("✅ Xabaringiz qabul qilindi, tez orada operatorimiz javob beradi.")
    except Exception as e:
        logger.error(f"Xabarni forward qilishda xatolik: {e}")


def main():
    if not BOT_TOKEN:
        raise SystemExit("Xato: .env faylida BOT_TOKEN topilmadi.")

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, handle_message))

    logger.info("✅ Bot ishga tushdi va xabarlarni kutmoqda...")
    app.run_polling()


if __name__ == "__main__":
    main()
