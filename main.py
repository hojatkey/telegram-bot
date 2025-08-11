import json
import logging
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes,
)
from telegram.error import Forbidden
import datetime

# Setup logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger("__main__")

# Data file path
DATA_PATH = "habits.json"

# Initialize data file
def init_data():
        try:
            logger.info(f"Attempting to initialize data file at: {DATA_PATH}")
            dir_path = os.path.dirname(DATA_PATH)
            if dir_path:  # فقط اگر مسیر پوشه‌ای وجود داشت، بساز
                os.makedirs(dir_path, exist_ok=True)
            if not os.path.exists(DATA_PATH):
                with open(DATA_PATH, 'w', encoding='utf-8') as f:
                    json.dump({"users": {}, "reports": {}}, f, ensure_ascii=False)
                logger.info("Data file initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing data file: {e}")
            raise

# Load data from JSON
def load_data():
    try:
        with open(DATA_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading data: {e}")
        return {"users": {}, "reports": {}}

# Save data to JSON
def save_data(data):
    try:
        with open(DATA_PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"Error saving data: {e}")

# Error handler
async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Update {update} caused error {context.error}")
    if update and update.message:
        await update.message.reply_text("خطایی رخ داد. لطفاً دوباره امتحان کنید یا با ادمین تماس بگیرید.")

# Clear all data command
async def clear_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    logger.info(f"Received /clear_data command from user {user_id}")
    data = load_data()
    if user_id in data["users"]:
        del data["users"][user_id]
        if user_id in data["reports"]:
            del data["reports"][user_id]
        save_data(data)
        await update.message.reply_text("همه داده‌های شما پاک شد! حالا می‌تونید با /start از نو شروع کنید.")
        logger.info(f"User {user_id} data cleared")
    else:
        await update.message.reply_text("شما هنوز ثبت‌نام نکردید.")
    context.user_data.clear()

# Reset command
async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await clear_data(update, context)

# Start command to register user
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    logger.info(f"Received /start command from user {user_id}")
    context.user_data.clear()
    await update.message.reply_text("سلام! 😊 لطفاً اسمتون رو وارد کنید:")
    context.user_data["state"] = "awaiting_name"

# Handle user input for registration and edit habits
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    state = context.user_data.get("state")
    text = update.message.text.strip()
    logger.info(f"Message received from user {user_id}, state: {state}, text: {text}")

    if state == "awaiting_name":
        context.user_data["name"] = text
        context.user_data["state"] = "awaiting_nickname"
        await update.message.reply_text("عالی! حالا لقبتون رو وارد کنید (مثلاً شکارچی عادت‌ها):")

    elif state == "awaiting_nickname":
        context.user_data["nickname"] = text
        context.user_data["state"] = "awaiting_habits"
        await update.message.reply_text(
            "خوبه! حالا عادت‌های روزانه‌تون رو وارد کنید (هر عادت تو یه خط، یا با کاما جدا کنید):\nمثال:\nکتاب\nورزش\nزبان"
        )

    elif state == "awaiting_habits":
        if "\n" in text:
            habits = [h.strip() for h in text.split("\n") if h.strip()]
        else:
            habits = [h.strip() for h in text.split(",") if h.strip()]
        data = load_data()
        data["users"][user_id] = {
            "name": context.user_data["name"],
            "nickname": context.user_data["nickname"],
            "habits": habits,
            "red_count": 0,
            "yellow_count": 0
        }
        # پاک کردن گزارش‌های قبلی وقتی عادت‌ها تغییر می‌کند
        if user_id in data["reports"]:
            del data["reports"][user_id]
        save_data(data)
        await update.message.reply_text("ثبت‌نام با موفقیت انجام شد! 🎉 حالا می‌تونید با /tasks گزارش روزانه‌تون رو ثبت کنید.")
        if update.effective_chat.type != "private":
            await update.message.reply_text(
                f"{context.user_data['name']} ({context.user_data['nickname']}) عادت‌هایش رو ثبت کرد."
            )
        logger.info(f"User {user_id} registered successfully with habits: {habits}")
        context.user_data.clear()

    elif state == "editing_habits":
        if "\n" in text:
            habits = [h.strip() for h in text.split("\n") if h.strip()]
        else:
            habits = [h.strip() for h in text.split(",") if h.strip()]
        data = load_data()
        if user_id in data["users"]:
            data["users"][user_id]["habits"] = habits
            data["users"][user_id]["red_count"] = 0
            data["users"][user_id]["yellow_count"] = 0
            # پاک کردن گزارش‌های قبلی وقتی عادت‌ها تغییر می‌کند
            if user_id in data["reports"]:
                del data["reports"][user_id]
            save_data(data)
            await update.message.reply_text("عادت‌ها با موفقیت ویرایش شدند! ✅")
            if update.effective_chat.type != "private":
                await update.message.reply_text(
                    f"{data['users'][user_id]['name']} ({data['users'][user_id]['nickname']}) عادت‌هایش رو ویرایش کرد."
                )
            logger.info(f"User {user_id} edited habits: {habits}")
        else:
            await update.message.reply_text("شما هنوز ثبت‌نام نکردید.")
        context.user_data.clear()

    # اگر کاربر در وسط فرآیند ثبت‌نام نیست، پیام عادی رو نادیده بگیر
    elif state is None:
        # هیچ پاسخی نده - پیام‌های عادی رو نادیده بگیر
        logger.info(f"Ignoring casual message from user {user_id}: {text}")
        return

    else:
        await update.message.reply_text("لطفاً از دستورات موجود استفاده کنید (مثل /start یا /tasks).")

# Edit habits command
async def edit_habits(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    logger.info(f"Received /edit_habits command from user {user_id}")
    data = load_data()
    if user_id in data["users"]:
        context.user_data.clear()
        context.user_data["state"] = "editing_habits"
        await update.message.reply_text(
            "لطفاً عادت‌های جدیدتون رو وارد کنید (هر عادت تو یه خط، یا با کاما جدا کنید):\nمثال:\nکتاب\nورزش\nزبان"
        )
    else:
        await update.message.reply_text("شما هنوز ثبت‌نام نکردید. لطفاً با /start شروع کنید.")

# Delete user command
async def delete_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    logger.info(f"Received /delete command from user {user_id}")
    data = load_data()
    if user_id in data["users"]:
        name = data["users"][user_id]["name"]
        nickname = data["users"][user_id]["nickname"]
        del data["users"][user_id]
        if user_id in data["reports"]:
            del data["reports"][user_id]
        save_data(data)
        await update.message.reply_text("حساب شما با موفقیت حذف شد. 😢")
        if update.effective_chat.type != "private":
            await update.message.reply_text(f"{name} ({nickname}) از سیستم حذف شد.")
        logger.info(f"User {user_id} deleted")
    else:
        await update.message.reply_text("شما هنوز ثبت‌نام نکردید.")
    context.user_data.clear()

# Tasks command with interactive buttons
async def tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    logger.info(f"Received /tasks command from user {user_id}")
    context.user_data.clear()
    data = load_data()

    if user_id not in data["users"]:
        await update.message.reply_text("شما هنوز ثبت‌نام نکردید. لطفاً با /start شروع کنید.")
        return

    habits = data["users"][user_id]["habits"]
    name = data["users"][user_id]["name"]
    nickname = data["users"][user_id]["nickname"]
    date = datetime.date.today().isoformat()

    # بررسی گزارش امروز
    if user_id in data["reports"] and date in data["reports"][user_id]:
        completed = data["reports"][user_id][date]["completed"]
        # اگر همه عادت‌ها انجام شده (سبز)
        if set(completed) == set(habits):
            await update.message.reply_text("تو گزارشت رو ثبت کردی، خیلی باحال! 😎 امروز دیگه نیازی به ثبت دوباره نیست.")
            logger.info(f"User {user_id} already submitted green report for {date}")
            return
        else:
            # نمایش عادت‌های باقی‌مانده
            remaining_habits = [h for h in habits if h not in completed]
            context.user_data["already_completed"] = completed
    else:
        remaining_habits = habits
        context.user_data["already_completed"] = []

    # تنظیم عادت‌های فعلی
    context.user_data["current_habits"] = {h: False for h in remaining_habits}

    # ایجاد کی‌برد
    keyboard = []
    for h in remaining_habits:
        keyboard.append([InlineKeyboardButton(f"⬜ {h}", callback_data=f"toggle_{h}")])
    keyboard.append([InlineKeyboardButton("ثبت گزارش", callback_data="submit_report")])

    reply_markup = InlineKeyboardMarkup(keyboard)

    # نمایش پیام
    if context.user_data["already_completed"]:
        completed_text = "\n".join([f"✅ {h}" for h in context.user_data["already_completed"]])
        message = f"عادت‌های {name} ({nickname}):\n\n{completed_text}\n\nعادت‌های باقی‌مانده:"
    else:
        message = f"عادت‌های {name} ({nickname}) که امروز باید انجام بدید:"

    await update.message.reply_text(message, reply_markup=reply_markup)
    logger.info(f"User {user_id} tasks displayed, remaining habits: {remaining_habits}")

# Handle submit report
async def submit_report_handler(query, context):
    user_id = str(query.from_user.id)
    logger.info(f"Submit report by user {user_id}")
    data = load_data()

    if user_id not in data["users"]:
        await query.message.reply_text("شما هنوز ثبت‌نام نکردید. لطفاً با /start شروع کنید.")
        return

    name = data["users"][user_id]["name"]
    nickname = data["users"][user_id]["nickname"]
    habits = data["users"][user_id]["habits"]
    date = datetime.date.today().isoformat()

    # دریافت عادت‌های انجام‌شده در این جلسه
    current_data = context.user_data.get("current_habits", {})
    completed_now = [h for h, done in current_data.items() if done]

    # دریافت عادت‌های قبلاً انجام‌شده
    already_completed = context.user_data.get("already_completed", [])

    # ترکیب همه عادت‌های انجام‌شده
    all_completed = list(set(already_completed + completed_now))

    # محاسبه وضعیت
    status, message = evaluate_report(habits, all_completed)

    # دریافت وضعیت قبلی امروز
    previous_status = None
    if user_id in data["reports"] and date in data["reports"][user_id]:
        previous_status = data["reports"][user_id][date]["status"]

    # مدیریت پوینت‌ها
    red_count = data["users"][user_id]["red_count"]
    yellow_count = data["users"][user_id]["yellow_count"]

    # تعیین تغییرات پوینت
    red_change = 0
    yellow_change = 0
    status_message = ""

    if previous_status is None:  # اولین گزارش امروز
        if status == "قرمز":
            red_change = 1
            status_message = "هیچ کاری انجام نشد! 😅 برو یه تلاشی بده!"
        elif status == "زرد":
            yellow_change = 1
            status_message = "برای اون چیزی که ناقص کردی، ۵ دقیقه یا یه ربع وقت بذار!"
        elif status == "سبز":
            status_message = "آفرین! همه عادت‌ها رو کامل کردی! 💪"
    else:  # ویرایش گزارش
        if previous_status == "قرمز" and red_count > 0:
            if status == "زرد":
                red_change = -1
                yellow_change = 1
                status_message = "آفرین! قرمزت رو به زرد تبدیل کردی! 😊"
            elif status == "سبز":
                red_change = -1
                status_message = "عالی! قرمزت رو به سبز تبدیل کردی! 🎉"
        elif previous_status == "زرد" and status == "سبز" and yellow_count > 0:
            yellow_change = -1
            status_message = "آفرین! زردت رو به سبز تبدیل کردی! 🎉"
        elif previous_status == "سبز" and status == "زرد":
            yellow_change = 1
            status_message = "وضعیتت از سبز به زرد تغییر کرد."
        elif previous_status == "سبز" and status == "قرمز":
            red_change = 1
            status_message = "وضعیتت از سبز به قرمز تغییر کرد."
        elif previous_status == "زرد" and status == "قرمز":
            if yellow_count > 0:
                yellow_change = -1
            red_change = 1
            status_message = "وضعیتت از زرد به قرمز تغییر کرد."
        else:
            status_message = message

    # به‌روزرسانی پوینت‌ها
    data["users"][user_id]["red_count"] = max(0, red_count + red_change)
    data["users"][user_id]["yellow_count"] = max(0, yellow_count + yellow_change)

    # ذخیره گزارش
    if user_id not in data["reports"]:
        data["reports"][user_id] = {}
    data["reports"][user_id][date] = {"status": status, "completed": all_completed}
    save_data(data)

    logger.info(f"User {user_id} report updated: status={status}, red={data['users'][user_id]['red_count']}, yellow={data['users'][user_id]['yellow_count']}")

    # نمایش گزارش
    username = f"@{query.from_user.username}" if query.from_user.username else "بدون یوزرنیم"
    completed_text = "\n".join(all_completed) if all_completed else "هیچ عادتی انجام نشده"

    status_emoji = "🟢" if status == "سبز" else ("🟡" if status == "زرد" else "🔴")

    await query.message.reply_text(
        f"گزارش کار {name} ({nickname})\nایدی: {username}\n\n{completed_text}\n\n{status_message} {status_emoji}"
    )

    # بررسی بن شدن کاربر
    final_red = data["users"][user_id]["red_count"]
    final_yellow = data["users"][user_id]["yellow_count"]

    if final_red >= 7 or final_yellow >= 14:
        try:
            await context.bot.ban_chat_member(-1002746836477, user_id)
            await context.bot.send_message(
                -1002746836477,
                f"{name} ({nickname}) به دلیل دریافت {final_red} قرمز یا {final_yellow} زرد از گروه حذف شد. 😔",
            )
        except Forbidden:
            await context.bot.send_message(
                -1002746836477,
                "بات اجازه حذف کاربر رو نداره. لطفاً دسترسی‌های لازم رو فراهم کنید."
            )
        except Exception as e:
            logger.error(f"Error banning user: {e}")

    context.user_data.clear()
    await query.message.delete()

# Handle button clicks for tasks
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = str(query.from_user.id)
    logger.info(f"Button clicked by user {user_id}: {data}")

    if data.startswith("toggle_"):
        habit = data[len("toggle_"):]
        if "current_habits" in context.user_data and habit in context.user_data["current_habits"]:
            # تغییر وضعیت عادت
            context.user_data["current_habits"][habit] = not context.user_data["current_habits"][habit]

            # ایجاد کی‌برد جدید
            habits = context.user_data["current_habits"]
            keyboard = []
            for h in habits:
                icon = "✅" if habits[h] else "⬜"
                keyboard.append([InlineKeyboardButton(f"{icon} {h}", callback_data=f"toggle_{h}")])
            keyboard.append([InlineKeyboardButton("ثبت گزارش", callback_data="submit_report")])

            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.edit_reply_markup(reply_markup=reply_markup)
            logger.info(f"User {user_id} toggled habit: {habit} to {habits[habit]}")

    elif data == "submit_report":
        await submit_report_handler(query, context)

    elif data == "close_message":
        await query.message.delete()

# Point command to show all users' red and yellow counts
async def point(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info(f"Received /point command from user {update.effective_user.id}")
    data = load_data()

    if not data["users"]:
        await update.message.reply_text("هیچ کاربری ثبت‌نام نکرده است.")
        return

    report = "😎 points:\n\n"
    for user_id, user_data in data["users"].items():
        points = ""
        points += "🔴" * user_data.get("red_count", 0)
        points += "🟡" * user_data.get("yellow_count", 0)
        report += f"{user_data['name']} ({user_data['nickname']}): {points if points else 'هیچ پوینتی ثبت نشده'}\n"

    keyboard = [[InlineKeyboardButton("بستن", callback_data="close_message")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(report, reply_markup=reply_markup)

# Evaluate daily report
def evaluate_report(habits, completed):
    completed_set = set(completed)
    habits_set = set(habits)

    if completed_set == habits_set:
        return "سبز", "آفرین! همه عادت‌ها رو کامل کردی."
    elif completed_set:
        return "زرد", "برای اون چیزی که ناقص کردی، ۵ دقیقه یا یه ربع وقت بذار."
    else:
        return "قرمز", "هیچ کاری انجام نشد! 😅 برو یه تلاشی بده."

# Daily group report
async def daily_report(context: ContextTypes.DEFAULT_TYPE):
    logger.info("Running daily group report")
    data = load_data()
    date = datetime.date.today().isoformat()
    report = f"🔗 گزارش امروز\n📅 روز {datetime.date.today().timetuple().yday}\n\n🎯 وضعیت امروز:\n\n"
    all_green = True

    for user_id, user_data in data["users"].items():
        status = "قرمز"  # پیش‌فرض
        if user_id in data["reports"] and date in data["reports"][user_id]:
            status = data["reports"][user_id][date]["status"]

        if status != "سبز":
            all_green = False

        status_emoji = "✅" if status == "سبز" else ("🟡" if status == "زرد" else "🔴")
        report += f"🔸 {user_data['name']}: {status_emoji}\n"

    report += "\n" + ("✨ همه عالی بودن! 🎉" if all_green else "🛠️ هر روز یه قدم به موفقیت نزدیک‌تر!")
    report += "\nفردا بهتر می‌شیم! 💪🔥"

    try:
        await context.bot.send_message(-1002746836477, report)
        logger.info("Daily report sent successfully")
    except Exception as e:
        logger.error(f"Error sending daily report: {e}")

def main():
    init_data()
    print("Bot started successfully")
    logger.info("Starting bot...")
    from stay_alive import stay_alive
    # توکن بات
    application = Application.builder().token("8126027178:AAG32bhYTh6YJUQELi_YoBy0puHJKNv7pzY").build()
    application.add_error_handler(error_handler)

    # Command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("edit_habits", edit_habits))
    application.add_handler(CommandHandler("delete", delete_user))
    application.add_handler(CommandHandler("tasks", tasks))
    application.add_handler(CommandHandler("point", point))
    application.add_handler(CommandHandler("reset", reset))
    application.add_handler(CommandHandler("clear_data", clear_data))
    application.add_handler(CallbackQueryHandler(button))

    # Message handler for registration and editing habits
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Daily report job - 24:00 Iran Time (UTC+3:30)
    # 24:00 Iran = 20:30 UTC
    application.job_queue.run_daily(
        daily_report, 
        time=datetime.time(hour=20, minute=30), 
        chat_id=-1002746836477
    )

    logger.info("Bot handlers registered successfully")
    application.run_polling()
    stay_alive()

if __name__ == "__main__":
    main()