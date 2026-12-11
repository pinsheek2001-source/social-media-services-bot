
import os
import sqlite3
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    ContextTypes
)

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

db = sqlite3.connect("bot.db", check_same_thread=False)
db.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    name TEXT,
    username TEXT
)
""")
db.execute("""
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
)
""")
db.execute("""
INSERT OR IGNORE INTO settings VALUES ('new_user_alert', '1')
""")
db.commit()


def alert_enabled():
    row = db.execute(
        "SELECT value FROM settings WHERE key='new_user_alert'"
    ).fetchone()
    return row and row[0] == "1"


def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📱 جميع الخدمات", callback_data="services")],
        [
            InlineKeyboardButton("💰 شحن الرصيد", callback_data="charge"),
            InlineKeyboardButton("👤 حسابي", callback_data="account")
        ],
        [
            InlineKeyboardButton("📦 طلباتي", callback_data="orders"),
            InlineKeyboardButton("🎁 الإحالات", callback_data="referrals")
        ],
        [
            InlineKeyboardButton("💬 الدعم الفني", callback_data="support"),
            InlineKeyboardButton("📢 التحديثات", callback_data="updates")
        ]
    ])


def admin_menu():
    status = "🟢 تشغيل" if alert_enabled() else "🔴 إيقاف"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(
            f"🔔 تنبيه الأعضاء الجدد: {status}",
            callback_data="toggle_alert"
        )],
        [InlineKeyboardButton(
            "📊 إحصائيات المستخدمين",
            callback_data="stats"
        )]
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    exists = db.execute(
        "SELECT user_id FROM users WHERE user_id=?",
        (user.id,)
    ).fetchone()

    if not exists:
        db.execute(
            "INSERT INTO users VALUES (?, ?, ?)",
            (user.id, user.full_name, user.username or "")
        )
        db.commit()

        if ADMIN_ID and user.id != ADMIN_ID and alert_enabled():
            await context.bot.send_message(
                ADMIN_ID,
                "🔔 عضو جديد دخل البوت!\n\n"
                f"👤 الاسم: {user.full_name}\n"
                f"🆔 الآيدي: {user.id}\n"
                f"📛 المستخدم: @{user.username or 'لا يوجد'}"
            )

    await update.message.reply_text(
        f"أهلاً بك {user.first_name} 🌟\n\n"
        "مرحباً بك في بوت خدمات السوشيال ميديا.\n"
        "اختر القسم الذي تريده من القائمة:",
        reply_markup=main_menu()
    )


async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"🆔 الآيدي الخاص بك:\n{update.effective_user.id}"
    )


async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID or not ADMIN_ID:
        return

    await update.message.reply_text(
        "⚙️ لوحة الإدارة",
        reply_markup=admin_menu()
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    uid = query.from_user.id

    if data == "toggle_alert":
        if uid != ADMIN_ID or not ADMIN_ID:
            return

        new_value = "0" if alert_enabled() else "1"
        db.execute(
            "UPDATE settings SET value=? WHERE key='new_user_alert'",
            (new_value,)
        )
        db.commit()

        await query.edit_message_text(
            "⚙️ إعدادات تنبيه الأعضاء",
            reply_markup=admin_menu()
        )

    elif data == "stats":
        if uid != ADMIN_ID or not ADMIN_ID:
            return

        count = db.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        await query.message.reply_text(
            f"📊 إحصائيات البوت\n\n👥 عدد المستخدمين: {count}"
        )

    elif data == "services":
        await query.message.reply_text(
            "📱 قسم الخدمات\nسيتم تجهيز قائمة الخدمات وربطها بمزود API."
        )

    elif data == "account":
        await query.message.reply_text(
            f"👤 حسابك\n🆔 الآيدي: {uid}"
        )

    elif data == "charge":
        await query.message.reply_text("💰 قسم شحن الرصيد قيد التجهيز.")

    elif data == "orders":
        await query.message.reply_text("📦 قسم طلباتي قيد التجهيز.")

    elif data == "referrals":
        await query.message.reply_text("🎁 نظام الإحالات قيد التجهيز.")

    elif data == "support":
        await query.message.reply_text("💬 الدعم الفني قيد التجهيز.")

    elif data == "updates":
        await query.message.reply_text("📢 قناة التحديثات قيد التجهيز.")


def main():
    if not TOKEN or not ADMIN_ID:
        raise RuntimeError("BOT_TOKEN و ADMIN_ID مطلوبان")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CallbackQueryHandler(buttons))
    app.run_polling()


if __name__ == "__main__":
    main()
