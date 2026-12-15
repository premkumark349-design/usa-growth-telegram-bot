import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters

logging.basicConfig(level=logging.INFO)
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
QR_FILE_ID = os.getenv("QR_FILE_ID", "").strip()

WELCOME = """🎉 Welcome to USA YouTube Growth!

यहाँ आपको मिलेगा:

✅ Channel Setup — A to Z
✅ New USA 🇺🇸 YouTube Channel Setup
✅ 0 Views Problem Solution
✅ Best USA Upload Time
✅ USA Content Ideas & Trends
✅ USA Audience Targeting
✅ Video Editing Process
✅ Monetization Tips
✅ USA Video Upload Strategy
✅ 6000+ HD Car Crash Gameplay Videos

📩 DM: @emirnoiryt

आगे बढ़ने के लिए Continue दबाएँ 👇"""

def is_admin(update: Update) -> bool:
    return bool(ADMIN_ID and update.effective_user and update.effective_user.id == ADMIN_ID)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[InlineKeyboardButton("🚀 Continue", callback_data="continue")]]
    await update.message.reply_text(WELCOME, reply_markup=InlineKeyboardMarkup(keyboard))

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "continue":
        keyboard = [[InlineKeyboardButton("💳 Payment Done", callback_data="paid")]]
        text = "💳 Payment QR\n\nनीचे दिए गए QR को Google Pay / PhonePe / Paytm से scan करें। Payment करने के बाद Payment Done दबाकर screenshot भेजें।\n\n⚠️ Payment verify होने के बाद ही access confirm होगा।"
        if QR_FILE_ID:
            await query.message.reply_photo(QR_FILE_ID, caption=text, reply_markup=InlineKeyboardMarkup(keyboard))
        else:
            await query.message.reply_text("Payment QR अभी सेट नहीं हुआ है। कृपया थोड़ी देर बाद कोशिश करें।", reply_markup=InlineKeyboardMarkup(keyboard))
    elif query.data == "paid":
        context.user_data["awaiting_receipt"] = True
        await query.message.reply_text("कृपया अपना payment screenshot इसी चैट में भेजें। Admin payment verify करेगा।")

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo = update.message.photo[-1]
    file_id = photo.file_id
    if is_admin(update):
        await update.message.reply_text(f"QR_FILE_ID (इसे Render Environment में डालें):\n\n{file_id}")
        return
    if context.user_data.get("awaiting_receipt"):
        if ADMIN_ID:
            user = update.effective_user
            await context.bot.send_photo(
                chat_id=ADMIN_ID,
                photo=file_id,
                caption=f"💰 Payment screenshot received\nName: {user.full_name}\nUsername: @{user.username or 'none'}\nUser ID: {user.id}\nPlease verify manually."
            )
            await update.message.reply_text("✅ Screenshot admin को भेज दिया गया है। Payment verify होने पर आपको सूचना मिलेगी।")
        else:
            await update.message.reply_text("Admin setup pending है। कृपया बाद में कोशिश करें।")
        context.user_data["awaiting_receipt"] = False
    else:
        await update.message.reply_text("Screenshot भेजने से पहले Continue → Payment Done दबाएँ।")

async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"आपका Telegram ID: {update.effective_user.id}\nइसे ADMIN_ID के रूप में सेट करें।")

async def getqr(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    if not update.message.reply_to_message or not update.message.reply_to_message.photo:
        await update.message.reply_text("पहले अपना QR photo इस bot को भेजें, फिर उस photo पर reply करके /getqr लिखें।")
        return
    await update.message.reply_text("QR_FILE_ID:\n" + update.message.reply_to_message.photo[-1].file_id)

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("/start — Welcome\n/id — अपना Telegram ID\nAdmin: QR photo पर reply करके /getqr")

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is required")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("id", myid))
    app.add_handler(CommandHandler("getqr", getqr))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.PHOTO, photo_handler))
    app.run_polling()

if __name__ == "__main__":
    main()
