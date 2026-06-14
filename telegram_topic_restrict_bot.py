
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters
from datetime import datetime, timedelta

BOT_TOKEN = '8335601505:AAF-yMOWXFAvoDPbTTS_wXcTZfK6P2Y_mBc'
PUBLIC_THREAD_ID = 105

# ساختار ذخیره تخلفات: {user_id: {'count': int, 'last_warning': datetime}}
violations = {}

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if message is None:
        return

    # فقط پیام‌های گروهی و داخل تاپیک بررسی شود
    if message.chat.type not in ['group', 'supergroup']:
        return
    if not message.is_topic_message:
        return

    user = message.from_user
    chat = message.chat
    msg_thread_id = message.message_thread_id

    # دریافت لیست ادمین‌ها
    admins = await chat.get_administrators()
    admin_ids = [admin.user.id for admin in admins]

    # اگر پیام توی تاپیک پابلیک نبود و فرستنده عضو (غیرادمین) بود
    if msg_thread_id != PUBLIC_THREAD_ID and user.id not in admin_ids:
        # حذف پیام
        try:
            await message.delete()
        except Exception as e:
            print(f"خطا در حذف پیام: {e}")

        # ثبت تخلف
        user_data = violations.get(user.id, {'count': 0, 'last_warning': None})
        user_data['count'] += 1
        user_data['last_warning'] = datetime.utcnow()
        violations[user.id] = user_data

        count = user_data['count']

        # ارسال اخطار توی تاپیک پابلیک
        warning_text = f"⚠️ {user.mention_html()} فقط مجاز به ارسال پیام در تاپیک پابلیک (ID: {PUBLIC_THREAD_ID}) هست."
        try:
            await context.bot.send_message(
                chat_id=chat.id,
                message_thread_id=PUBLIC_THREAD_ID,
                text=warning_text,
                parse_mode='HTML'
            )
        except Exception as e:
            print(f"خطا در ارسال پیام اخطار: {e}")

        # تعیین زمان بن
        ban_duration = None
        if count == 2:
            ban_duration = timedelta(hours=1)
        elif count >= 3:
            ban_duration = timedelta(days=1)

        # اعمال بن
        if ban_duration is not None:
            until_date = datetime.utcnow() + ban_duration
            try:
                await chat.ban_member(user.id, until_date=until_date)
                await context.bot.send_message(
                    chat_id=chat.id,
                    message_thread_id=PUBLIC_THREAD_ID,
                    text=f"🚫 {user.mention_html()} به مدت {ban_duration} به دلیل نقض قوانین محدود شد.",
                    parse_mode='HTML'
                )
            except Exception as e:
                print(f"خطا در بن کردن کاربر: {e}")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("ربات فعال شد و آماده کار است.")

def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(MessageHandler(filters.ChatType.GROUPS & filters.ALL, handle_message))

    print("ربات شروع به کار کرد.")
    app.run_polling()

if __name__ == "__main__":
    main()
