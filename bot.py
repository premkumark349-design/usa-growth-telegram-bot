import json
import logging
import os
from pathlib import Path
import time

from telegram import Bot, Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, MessageHandler,
    ChatJoinRequestHandler, ContextTypes, filters
)

logging.basicConfig(level=logging.INFO)
# deployment marker: admin-approval-v1
TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
QR_FILE_ID = os.getenv("QR_FILE_ID", "").strip()
JOIN_LINK = "https://t.me/+0Er6UIUjo3Q3ZTU1"
DATA_FILE = Path("bot_data.json")

WELCOME = """🎉 Welcome to USA YouTube Growth! 🇺🇸

🚀 अब अपना USA YouTube Channel Grow करना हुआ आसान!

यहाँ आपको मिलेगा:

✅ Channel Setup — Complete A to Z Guide
🇺🇸 New USA YouTube Channel Setup
👁️ 0 Views Problem Solution
⏰ Best USA Upload Time
🔥 USA Content Ideas & Latest Trends
🎯 USA Audience Targeting
🎬 Video Editing Tutorials
💰 Monetization Tips & Strategies
📈 USA Video Upload Strategy
🚗 6000+ HD Car Crash Gameplay Videos

🔥 सीखें, बनाएं और अपने USA YouTube Channel को Grow करें!

👇 आगे बढ़ने के लिए Continue दबाएँ!"""

def load_data():
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data.setdefault("users", [])
            data.setdefault("pending", {})
            data.setdefault("join_requests", {})
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return {"users": [], "pending": {}, "join_requests": {}}

def save_data(data):
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def is_admin(update: Update) -> bool:
    return bool(ADMIN_ID and update.effective_user and update.effective_user.id == ADMIN_ID)

async def delete_message_later(context: ContextTypes.DEFAULT_TYPE):
    chat_id, message_id = context.job.data
    try:
        await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception as exc:
        logging.info("Could not auto-delete message %s in chat %s: %s", message_id, chat_id, exc)

async def track_incoming_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    if message:
        context.job_queue.run_once(
            delete_message_later, when=7200,
            data=(message.chat_id, message.message_id)
        )

async def receive_join_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    request = update.chat_join_request
    if not request:
        return
    data = load_data()
    key = f"{request.chat.id}:{request.from_user.id}"
    data.setdefault("join_requests", {})[key] = {
        "chat_id": request.chat.id,
        "user_id": request.from_user.id,
        "name": request.from_user.full_name,
        "username": request.from_user.username or "",
        "requested_at": time.time(),
    }
    save_data(data)
    if ADMIN_ID:
        keyboard = [[InlineKeyboardButton(
            "✅ अभी Accept करें",
            callback_data=f"joinapprove:{request.chat.id}:{request.from_user.id}"
        )]]
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                "🔔 नया Channel Join Request\\n"
                f"Name: {request.from_user.full_name}\\n"
                f"Username: @{request.from_user.username or 'none'}\\n"
                f"User ID: {request.from_user.id}\\n\\n"
                "Auto-Accept 1 घंटे बाद होगा। Admin चाहे तो अभी Accept कर सकता है।"
            ),
            reply_markup=InlineKeyboardMarkup(keyboard)
        )


async def approve_join_request(context, chat_id: int, user_id: int) -> bool:
    try:
        await context.bot.approve_chat_join_request(chat_id=chat_id, user_id=user_id)
        return True
    except Exception as exc:
        logging.warning("Could not approve join request %s in %s: %s", user_id, chat_id, exc)
        return False


async def auto_accept_join_requests(context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    requests = data.setdefault("join_requests", {})
    now = time.time()
    changed = False
    for key, item in list(requests.items()):
        if now - float(item.get("requested_at", now)) < 3600:
            continue
        if await approve_join_request(context, int(item["chat_id"]), int(item["user_id"])):
            requests.pop(key, None)
            changed = True
    if changed:
        save_data(data)


async def pending_requests(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    data = load_data()
    requests = data.get("join_requests", {})
    if not requests:
        await update.message.reply_text("अभी कोई Pending Join Request नहीं है।")
        return
    await update.message.reply_text(f"📥 Pending Join Requests: {len(requests)}")
    for item in requests.values():
        keyboard = [[InlineKeyboardButton(
            "✅ अभी Accept करें",
            callback_data=f"joinapprove:{item['chat_id']}:{item['user_id']}"
        )]]
        await update.message.reply_text(
            f"Name: {item.get('name', 'Unknown')}\\n"
            f"Username: @{item.get('username') or 'none'}\\n"
            f"User ID: {item['user_id']}",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    uid = str(update.effective_user.id)
    if uid not in data["users"]:
        data["users"].append(uid)
        save_data(data)
    keyboard = [[InlineKeyboardButton("🚀 Continue", callback_data="continue")]]
    await update.message.reply_text(WELCOME, reply_markup=InlineKeyboardMarkup(keyboard))

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = load_data()

    if query.data == "continue":
        keyboard = [[InlineKeyboardButton("💳 Payment Done", callback_data="paid")]]
        text = (
            "💳 Payment QR\n\n"
            "💰 कुल Payment: ₹699\n\n"
            "नीचे दिए गए QR को Google Pay / PhonePe / Paytm से scan करें। "
            "Payment करने के बाद Payment Done दबाकर screenshot भेजें।\n\n"
            "⚠️ Payment verify होने के बाद ही confirmation मिलेगा।"
        )
        if QR_FILE_ID:
            await query.message.reply_photo(
                QR_FILE_ID, caption=text,
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        else:
            await query.message.reply_text(
                "Payment QR अभी सेट नहीं हुआ है। कृपया थोड़ी देर बाद कोशिश करें।",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
    elif query.data == "paid":
        context.user_data["awaiting_receipt"] = True
        await query.message.reply_text(
            "कृपया payment screenshot इसी चैट में भेजें। Admin payment verify करेगा।"
        )
    elif query.data.startswith("joinapprove:"):
        if not is_admin(update):
            await query.answer("यह बटन सिर्फ Admin इस्तेमाल कर सकता है।", show_alert=True)
            return
        _, chat_id, user_id = query.data.split(":", 2)
        key = f"{chat_id}:{user_id}"
        item = data.get("join_requests", {}).get(key)
        if not item:
            await query.edit_message_text("यह Join Request पहले ही process हो चुकी है या उपलब्ध नहीं है।")
            return
        if await approve_join_request(context, int(chat_id), int(user_id)):
            data["join_requests"].pop(key, None)
            save_data(data)
            await query.edit_message_text("✅ Join Request Admin द्वारा Accept कर दी गई।")
        else:
            await query.answer("Accept नहीं हुआ। Bot की Channel permission जाँचें।", show_alert=True)
    elif query.data.startswith("approve:") or query.data.startswith("reject:"):
        if not is_admin(update):
            await query.answer("यह बटन सिर्फ Admin इस्तेमाल कर सकता है।", show_alert=True)
            return
        action, user_id = query.data.split(":", 1)
        pending = data.get("pending", {})
        if user_id not in pending:
            await query.edit_message_reply_markup(reply_markup=None)
            await query.message.reply_text("यह payment पहले ही process हो चुका है या record नहीं मिला।")
            return
        pending.pop(user_id, None)
        save_data(data)
        if action == "approve":
            await context.bot.send_message(
                chat_id=int(user_id),
                text="✅ आपका ₹699 payment Admin द्वारा verify कर दिया गया है। धन्यवाद!\n\n⚠️ Join Telegram Channel Only One Time.",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("🚀 Join Telegram Channel", url=JOIN_LINK)
                ]])
            )
            await query.edit_message_caption(
                caption=(query.message.caption or "") + "\n\n✅ APPROVED by Admin",
                reply_markup=None
            )
        else:
            await context.bot.send_message(
                chat_id=int(user_id),
                text="❌ आपका payment screenshot verify नहीं हो पाया। कृपया सही payment proof भेजें या @emirnoiryt से संपर्क करें।"
            )
            await query.edit_message_caption(
                caption=(query.message.caption or "") + "\n\n❌ REJECTED by Admin",
                reply_markup=None
            )

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo = update.message.photo[-1]
    file_id = photo.file_id

    # Admin can upload a QR image and reply to it with /getqr to retrieve its file_id.
    if is_admin(update):
        await update.message.reply_text(
            "यह Admin photo है। QR के लिए इसी फोटो पर reply करके /getqr लिखें।"
        )
        return

    if context.user_data.get("awaiting_receipt"):
        if not ADMIN_ID:
            await update.message.reply_text("Admin setup pending है। कृपया बाद में कोशिश करें।")
            return

        user = update.effective_user
        data = load_data()
        data["pending"][str(user.id)] = {
            "name": user.full_name,
            "username": user.username or "",
        }
        save_data(data)

        keyboard = [[
            InlineKeyboardButton("✅ Approve Payment", callback_data=f"approve:{user.id}"),
            InlineKeyboardButton("❌ Reject Payment", callback_data=f"reject:{user.id}")
        ]]
        await context.bot.send_photo(
            chat_id=ADMIN_ID,
            photo=file_id,
            caption=(
                "💰 Payment screenshot received\n"
                f"Name: {user.full_name}\n"
                f"Username: @{user.username or 'none'}\n"
                f"User ID: {user.id}\n\n"
                "Payment Amount: ₹699\n"
                "Payment को अपने UPI app/bank में verify करके ही Approve करें।"
            ),
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        await update.message.reply_text(
            "✅ आपका screenshot Admin को भेज दिया गया है। Payment verify होने के बाद आपको सूचना मिलेगी।"
        )
        context.user_data["awaiting_receipt"] = False
    else:
        await update.message.reply_text(
            "Screenshot भेजने से पहले Continue → Payment Done दबाएँ।"
        )

async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"आपका Telegram ID: {update.effective_user.id}\nइसे ADMIN_ID के रूप में सेट करें।"
    )

async def getqr(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    if not update.message.reply_to_message or not update.message.reply_to_message.photo:
        await update.message.reply_text(
            "पहले अपना QR photo इस bot को भेजें, फिर उस photo पर reply करके /getqr लिखें।"
        )
        return
    await update.message.reply_text(
        "QR_FILE_ID (FadeHost में QR_FILE_ID की Value में डालें):\n" +
        update.message.reply_to_message.photo[-1].file_id
    )

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    data = load_data()
    await update.message.reply_text(
        f"📊 Bot Stats\nTotal users who started the bot: {len(data['users'])}\nPending payments: {len(data['pending'])}"
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "/start — Welcome\n/id — अपना Telegram ID\n"
        "/stats — Admin statistics\n"
        "Admin: QR photo पर reply करके /getqr"
    )

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN (or TELEGRAM_BOT_TOKEN) environment variable is required")
    app = Application.builder().token(TOKEN).build()

    # Schedule every message sent by the bot for deletion after two hours.
    original_send_message = Bot.send_message
    original_send_photo = Bot.send_photo

    async def send_message_with_expiry(self, *args, **kwargs):
        message = await original_send_message(self, *args, **kwargs)
        app.job_queue.run_once(
            delete_message_later, when=7200,
            data=(message.chat_id, message.message_id)
        )
        return message

    async def send_photo_with_expiry(self, *args, **kwargs):
        message = await original_send_photo(self, *args, **kwargs)
        app.job_queue.run_once(
            delete_message_later, when=7200,
            data=(message.chat_id, message.message_id)
        )
        return message

    Bot.send_message = send_message_with_expiry
    Bot.send_photo = send_photo_with_expiry
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("id", myid))
    app.add_handler(CommandHandler("getqr", getqr))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("pendingrequests", pending_requests))
    app.add_handler(ChatJoinRequestHandler(receive_join_request))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.PHOTO, photo_handler))
    app.add_handler(MessageHandler(filters.ALL, track_incoming_message), group=1)
    app.job_queue.run_repeating(auto_accept_join_requests, interval=30, first=30)
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
