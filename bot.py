import os
import json
import random
from datetime import datetime, timedelta
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# ----------------------------
BOT_TOKEN = "8590608028:AAFberkHEvNrHQfwK6QONGcQFAIKEdiuX38"
ADMIN_ID = 7316706820
VIP_CONTACT = "@Pesufdt"

# ----------------------------
USERS_FILE = "users.json"
CODES_VIP_FILE = "codes_vip.json"
CODES_NORMAL_FILE = "codes_normal.json"
CODES_DAILY_FILE = "codes_daily.json"

def load_json(file, default_type=dict):
    if os.path.exists(file):
        with open(file,"r") as f:
            data = json.load(f)
            if not isinstance(data, default_type):
                return default_type()
            return data
    return default_type()

def save_json(file, data):
    with open(file,"w") as f:
        json.dump(data, f)

users = load_json(USERS_FILE, dict)
codes_vip = load_json(CODES_VIP_FILE, list)
codes_normal = load_json(CODES_NORMAL_FILE, list)
codes_daily = load_json(CODES_DAILY_FILE, list)

VIP_USERS = {}
ALL_USERS = set()
LAST_MSG = {}

POINTS_PER_CODE = (10,50)  # عشوائية
DAILY_LIMIT_NORMAL = 3
DAILY_LIMIT_VIP = 5
CASH_PER_100_POINTS = 100

# ----------------------------
def save_all():
    save_json(USERS_FILE, users)
    save_json(CODES_VIP_FILE, codes_vip)
    save_json(CODES_NORMAL_FILE, codes_normal)
    save_json(CODES_DAILY_FILE, codes_daily)

# ----------------------------
main_menu = ReplyKeyboardMarkup(
    [["🎁 كود جاهز","🗓️ أكواد اليوم"],
     ["⭐ VIP","🎯 نقاطي"],
     ["🔧 إدارة الأدمن"]],
    resize_keyboard=True
)

code_buttons = ReplyKeyboardMarkup([["اخذ","كود تاني"],["🔙 رجوع"]], resize_keyboard=True)
VIP_BUTTONS = ReplyKeyboardMarkup([["💎 اشترك VIP"],["🔙 رجوع"]], resize_keyboard=True)
admin_menu = ReplyKeyboardMarkup(
    [["➕ إضافة كود VIP","➕ إضافة كود عادي","➕ إضافة كود اليوم"],
     ["⭐ ترقية VIP","📢 إرسال رسالة للجميع"],
     ["عرض المستخدمين","عرض الأكواد"],
     ["🔙 رجوع"]],
    resize_keyboard=True
)

# ----------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    ALL_USERS.add(uid)
    if uid not in users:
        users[uid] = {"points": random.randint(*POINTS_PER_CODE), "daily_count":0, "last_day": str(datetime.now().date())}
        save_all()
    await update.message.reply_text("أهلاً بك! اختر من القائمة:", reply_markup=main_menu)

# ----------------------------
def get_random_code(uid):
    if uid in VIP_USERS:
        available = codes_vip + codes_normal + codes_daily
    else:
        available = codes_normal + codes_daily
    return random.choice(available) if available else "❌ لا يوجد أكواد حالياً"

# ----------------------------
async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    uid = str(update.effective_user.id)
    username = update.effective_user.username or uid
    ALL_USERS.add(uid)
    if uid not in users:
        users[uid] = {"points": random.randint(*POINTS_PER_CODE), "daily_count":0, "last_day": str(datetime.now().date())}

    today = str(datetime.now().date())
    if users[uid]["last_day"] != today:
        users[uid]["daily_count"] = 0
        users[uid]["last_day"] = today

    # زر الرجوع
    if text == "🔙 رجوع":
        await update.message.reply_text("🔙 تم الرجوع للقائمة الرئيسية:", reply_markup=main_menu)
        users[uid]["last_code"] = ""
        users[uid]["wait_add_vip"] = False
        users[uid]["wait_add_normal"] = False
        users[uid]["wait_add_daily"] = False
        return

    # التعامل مع الأكواد
    if text == "كود تاني":
        await section_codes(update, context, uid)
        return
    if text == "اخذ":
        if "last_code" not in users[uid] or not users[uid]["last_code"]:
            await update.message.reply_text("❌ لم يتم تحديد كود بعد", reply_markup=main_menu)
            return
        code = users[uid]["last_code"]
        users[uid]["points"] += random.randint(*POINTS_PER_CODE)
        users[uid]["daily_count"] += 1
        await update.message.reply_text(
            f"🎁 كودك الكامل: {code}\n🎯 كسبت نقاط عشوائية\n💰 كل 100 نقطة = {CASH_PER_100_POINTS} جنيه\n💰 ادفع نص المال لاستخدام البوت",
            reply_markup=main_menu
        )
        users[uid]["last_code"] = ""
        save_all()
        return

    # الأقسام
    if text == "🎁 كود جاهز":
        await section_codes(update, context, uid)
    elif text == "🗓️ أكواد اليوم":
        await daily_codes(update, context, uid)
    elif text == "🎯 نقاطي":
        await show_points(update, context, uid)
    elif text == "⭐ VIP":
        await vip_section(update, context, uid)
    elif text == "🔧 إدارة الأدمن" and int(uid) == ADMIN_ID:
        await admin_section(update, context, uid)
    else:
        # الأدمن التعامل مع رسائل داخل الإدارة
        if int(uid) == ADMIN_ID:
            await admin_handle(update, context, uid, text)
        else:
            await update.message.reply_text(f"اختر من القائمة 👇", reply_markup=main_menu)

# ----------------------------
async def section_codes(update, context, uid):
    daily_limit = DAILY_LIMIT_VIP if uid in VIP_USERS else DAILY_LIMIT_NORMAL
    if users[uid]["daily_count"] >= daily_limit:
        await update.message.reply_text("⚠️ لقد استهلكت كل الأكواد اليوم", reply_markup=main_menu)
        return
    code = get_random_code(uid)
    users[uid]["last_code"] = code
    hidden_code = code[:3] + "***" if len(code) > 3 else "***"
    await update.message.reply_text(f"🎁 كود جزئي: {hidden_code}", reply_markup=code_buttons)

async def daily_codes(update, context, uid):
    today_codes = codes_daily[-5:] if codes_daily else []
    msg = "🗓️ أكواد اليوم:\n" + ("\n".join(today_codes) if today_codes else "❌ لا توجد أكواد اليوم")
    await update.message.reply_text(msg, reply_markup=main_menu)

async def show_points(update, context, uid):
    await update.message.reply_text(f"🎯 نقاطك الحالية: {users[uid]['points']} نقطة", reply_markup=main_menu)

async def vip_section(update, context, uid):
    if uid in VIP_USERS:
        end = datetime.fromtimestamp(VIP_USERS[uid]["end"])
        vip_codes = codes_vip[-5:] if codes_vip else []
        msg = f"✨ انت VIP لحد: {end}\n🎁 أكواد VIP:\n" + ("\n".join(vip_codes) if vip_codes else "❌ لا توجد أكواد VIP")
        await update.message.reply_text(msg, reply_markup=main_menu)
    else:
        await update.message.reply_text(
            f"❌ هذا القسم VIP، للتسجيل تواصل مع {VIP_CONTACT}",
            reply_markup=VIP_BUTTONS
        )

# ----------------------------
async def admin_section(update, context, uid):
    await update.message.reply_text("لوحة تحكم الأدمن:", reply_markup=admin_menu)

async def admin_handle(update, context, uid, text):
    # إضافة الأكواد
    if text.startswith("➕ إضافة كود"):
        if "VIP" in text: users[uid]["wait_add_vip"] = True
        elif "عادي" in text: users[uid]["wait_add_normal"] = True
        elif "اليوم" in text: users[uid]["wait_add_daily"] = True
        await update.message.reply_text("✍️ أرسل الكود:", reply_markup=ReplyKeyboardMarkup([["🔙 رجوع"]], resize_keyboard=True))
    elif text == "⭐ ترقية VIP":
        await update.message.reply_text(f"✍️ أرسل اليوزر ليتم ترقيته VIP:", reply_markup=ReplyKeyboardMarkup([["🔙 رجوع"]], resize_keyboard=True))
    elif text == "📢 إرسال رسالة للجميع":
        await update.message.reply_text(f"✍️ أرسل الرسالة للجميع:", reply_markup=ReplyKeyboardMarkup([["🔙 رجوع"]], resize_keyboard=True))
    elif text == "عرض المستخدمين":
        msg = "👥 المستخدمين:\n" + "\n".join(ALL_USERS)
        await update.message.reply_text(msg, reply_markup=admin_menu)
    elif text == "عرض الأكواد":
        msg = "🎁 أكواد VIP:\n" + "\n".join(codes_vip)
        msg += "\n\n🎁 أكواد عادي:\n" + "\n".join(codes_normal)
        msg += "\n\n🗓️ أكواد اليوم:\n" + "\n".join(codes_daily)
        await update.message.reply_text(msg, reply_markup=admin_menu)
    else:
        # استقبال الأكواد أو اليوزر للترقية
        if users[uid].get("wait_add_vip"):
            codes_vip.append(text)
            users[uid]["wait_add_vip"] = False
            save_all()
            await update.message.reply_text("✅ تم إضافة كود VIP", reply_markup=admin_menu)
        elif users[uid].get("wait_add_normal"):
            codes_normal.append(text)
            users[uid]["wait_add_normal"] = False
            save_all()
            await update.message.reply_text("✅ تم إضافة كود عادي", reply_markup=admin_menu)
        elif users[uid].get("wait_add_daily"):
            codes_daily.append(text)
            users[uid]["wait_add_daily"] = False
            save_all()
            await update.message.reply_text("✅ تم إضافة كود اليوم", reply_markup=admin_menu)
        elif "@" in text:  # ترقية VIP
            VIP_USERS[text] = {"end": (datetime.now() + timedelta(days=30)).timestamp()}
            save_all()
            await update.message.reply_text(f"✅ تم ترقية {text} إلى VIP", reply_markup=admin_menu)
        else:
            await update.message.reply_text("❌ لم أفهم الأمر", reply_markup=admin_menu)

# ----------------------------
app = Application.builder().token(BOT_TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT, handle))

app.run_polling()