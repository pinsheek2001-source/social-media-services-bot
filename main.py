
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
ADMIN_ID = int(os.getenv("ADMIN_ID", "8800455228"))
DB = "bot.db"

def setup():
    with sqlite3.connect(DB) as con:
        con.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT)")
        con.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
        con.execute("INSERT OR IGNORE INTO settings VALUES ('new_user_alerts','on')")

def menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🛍 الخدمات", callback_data="services")],
        [InlineKeyboardButton("👤 حسابي", callback_data="account"),
         InlineKeyboardButton("📦 طلباتي", callback_data="orders")],
        [InlineKeyboardButton("💬 الدعم", callback_data="support")],
        [InlineKeyboardButton("📢 التحديثات", callback_data="updates")]
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    with sqlite3.connect(DB) as con:
        exists = con.execute("SELECT id FROM users WHERE id=?", (user.id,)).fetchone()
        con.execute("INSERT OR IGNORE INTO users VALUES (?,?)", (user.id, user.full_name))
        alert = con.execute("SELECT value FROM settings WHERE key='new_user_alerts'").fetchone()[0]
    if not exists and alert == "on":
        try:
            await context.bot.send_message(
                ADMIN_ID,
                f"👤 مشترك جديد\nالاسم: {user.full_name}\nID: {user.id}"
            )
        except Exception:
            logging.exception("Admin notification failed")
    await update.message.reply_text(
        "أهلاً بك في بوت الخدمات الرقمية\nاختر من القائمة:",
        reply_markup=menu()
    )

async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("غير مسموح لك بالدخول.")
        return
    with sqlite3.connect(DB) as con:
        count = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        alert = con.execute("SELECT value FROM settings WHERE key='new_user_alerts'").fetchone()[0]
    state = "إيقاف" if alert == "on" else "تشغيل"
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"🔔 {state} تنبيهات المشتركين", callback_data="toggle_alerts")],
        [InlineKeyboardButton("📊 إحصائيات", callback_data="stats")]
    ])
    await update.message.reply_text(
        f"لوحة الإدارة\nعدد المستخدمين: {count}",
        reply_markup=keyboard
    )

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = q.data
    if data == "toggle_alerts":
        if q.from_user.id != ADMIN_ID:
            return
        with sqlite3.connect(DB) as con:
            old = con.execute("SELECT value FROM settings WHERE key='new_user_alerts'").fetchone()[0]
            new = "off" if old == "on" else "on"
            con.execute("UPDATE settings SET value=? WHERE key='new_user_alerts'", (new,))
        await admin_from_query(q, context)
    elif data == "stats":
        if q.from_user.id != ADMIN_ID:
            return
        with sqlite3.connect(DB) as con:
            count = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        await q.message.reply_text(f"📊 عدد المستخدمين: {count}")
    elif data == "services":
        await q.message.reply_text(
            "🛍 خدماتنا الرقمية:\n"
            "• تصميم الشعارات والمنشورات\n"
            "• إعداد وإدارة المحتوى\n"
            "• تصميم الفيديوهات\n"
            "• خدمات التسويق والإعلانات الملتزمة بسياسات المنصات\n\n"
            "لطلب خدمة، تواصل مع الدعم."
        )
    elif data == "account":
        await q.message.reply_text(f"👤 حسابك\nرقمك: {q.from_user.id}")
    elif data == "orders":
        await q.message.reply_text("📦 لا توجد طلبات مسجلة حالياً.")
    elif data == "support":
        await q.message.reply_text("💬 للدعم، تواصل مع إدارة البوت.")
    elif data == "updates":
        await q.message.reply_text("📢 لا توجد تحديثات حالياً.")

async def admin_from_query(q, context):
    with sqlite3.connect(DB) as con:
        count = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        alert = con.execute("SELECT value FROM settings WHERE key='new_user_alerts'").fetchone()[0]
    state = "إيقاف" if alert == "on" else "تشغيل"
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"🔔 {state} تنبيهات المشتركين", callback_data="toggle_alerts")],
        [InlineKeyboardButton("📊 إحصائيات", callback_data="stats")]
    ])
    await q.message.reply_text(f"لوحة الإدارة\nعدد المستخدمين: {count}", reply_markup=keyboard)

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is missing")
    setup()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CallbackQueryHandler(buttons))
    app.run_polling()

if __name__ == "__main__":
    main()
