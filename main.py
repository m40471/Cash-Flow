import json
import os
import random
from datetime import date
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler, filters,
    ContextTypes, ConversationHandler
)

BOT_TOKEN = "7674774992:AAHjSs64KBIbggcOWal4HNk6Bf-qZX2vqls"  # তোমার বট টোকেন
ADMIN_ID = 7942678832  # তোমার অ্যাডমিন আইডি
ADMIN_PASSWORD = "Tom223380@"  # অ্যাডমিন পাসওয়ার্ড
DATA_FILE = "data.json"

# Conversation States
(
    ADMIN_PASS,
    WITHDRAW_AMOUNT, WITHDRAW_NUMBER,
    DEPOSIT_TXID,
    ADMIN_MENU, ADMIN_USER_BAL_ADD, ADMIN_USER_BAL_ADD_AMOUNT,
    ADMIN_USER_BAL_SUB, ADMIN_USER_BAL_SUB_AMOUNT,
    ADMIN_USER_ACTIVATE_TOGGLE,
    ADMIN_TASK_ADD, ADMIN_TASK_REMOVE,
    ADMIN_SET_DEPOSIT_NUMBER, ADMIN_SET_HELP_TEXT
) = range(14)


def load_data():
    if not os.path.exists(DATA_FILE):
        data = {
            "users": {},
            "tasks": [],
            "settings": {
                "deposit_number": "01745326352",
                "help_text": "সহায়তার জন্য অ্যাডমিনের সাথে যোগাযোগ করুন।"
            },
            "pending_deposits": [],
            "pending_withdraws": [],
            "admin_logged_in": {}
        }
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def is_admin(user_id):
    return user_id == ADMIN_ID


def admin_logged_in(data, user_id):
    return data.get("admin_logged_in", {}).get(str(user_id), False)


def set_admin_login(data, user_id, status=True):
    if "admin_logged_in" not in data:
        data["admin_logged_in"] = {}
    data["admin_logged_in"][str(user_id)] = status
    save_data(data)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    user_id = str(update.effective_user.id)
    user_name = update.effective_user.first_name
    args = context.args

    users = data.get("users", {})
    if user_id not in users:
        ref_by = None
        if args:
            ref = args[0]
            if ref != user_id and ref in users:
                ref_by = ref
                users[ref]["referrals"] = users[ref].get("referrals", 0) + 1
                users[ref]["balance"] = users[ref].get("balance", 0) + 100

        users[user_id] = {
            "name": user_name,
            "balance": 30,
            "referrals": 0,
            "activated": False,
            "ref_by": ref_by,
            "last_spin_date": None
        }
        data["users"] = users
        save_data(data)

    keyboard = [
        [KeyboardButton("💰 ডিপোজিট"), KeyboardButton("🏧 উইথড্র")],
        [KeyboardButton("👤 একাউন্ট"), KeyboardButton("💳 ব্যালেন্স")],
        [KeyboardButton("🎯 স্পিন গেম"), KeyboardButton("🆘 হেল্প")]
    ]
    await update.message.reply_text(
        f"📢 মোবাইল ফ্রিল্যান্সিং এর দুনিয়ায় আপনাকে স্বাগতম, {user_name}!\n"
        "✅ আপনার একাউন্ট সফলভাবে তৈরি হয়েছে এবং ওয়েলকাম ব্যালেন্স ৩০ টাকা যোগ হয়েছে।\n"
        "💡 উপার্জনের জন্য ডিপোজিট বা স্পিন গেম খেলুন।",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    )


async def account(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    user_id = str(update.effective_user.id)
    user = data.get("users", {}).get(user_id)

    if not user:
        await update.message.reply_text("❌ আপনার অ্যাকাউন্ট পাওয়া যায়নি, দয়া করে /start দিন।")
        return

    refer_link = f"https://t.me/{context.bot.username}?start={user_id}"

    msg = (
        f"👤 নাম: {user.get('name')}\n"
        f"💳 ব্যালেন্স: {user.get('balance')} টাকা\n"
        f"👥 রেফার করেছেন: {user.get('referrals')} জন\n"
        f"🔗 রেফার লিঙ্ক: {refer_link}\n"
        f"✅ অ্যাক্টিভেশন স্ট্যাটাস: {'হ্যাঁ' if user.get('activated') else 'না'}"
    )
    await update.message.reply_text(msg)


async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    user_id = str(update.effective_user.id)
    user = data.get("users", {}).get(user_id)
    if not user:
        await update.message.reply_text("❌ আপনার অ্যাকাউন্ট পাওয়া যায়নি, দয়া করে /start দিন।")
        return
    bal = user.get("balance", 0)
    await update.message.reply_text(f"💳 আপনার ব্যালেন্স: {bal} টাকা")


async def deposit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    deposit_number = data["settings"].get("deposit_number", "01745326352")
    await update.message.reply_text(
        f"💰 ডিপোজিট করতে নিচের নম্বরে টাকা পাঠান:\n\n"
        f"নম্বর: {deposit_number}\n\n"
        "টাকা পাঠানোর পর এখানে ট্রানজেকশন আইডি (TXID) পাঠান।"
    )
    return DEPOSIT_TXID


async def deposit_txid_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txid = update.message.text.strip()
    user_id = str(update.effective_user.id)

    data = load_data()
    if "pending_deposits" not in data:
        data["pending_deposits"] = []

    data["pending_deposits"].append({
        "user_id": user_id,
        "txid": txid,
        "time": str(date.today())
    })
    save_data(data)

    await update.message.reply_text(
        f"✅ আপনার ডিপোজিট অনুরোধ গ্রহণ করা হয়েছে। অ্যাডমিন যাচাইয়ের পরে ব্যালেন্স আপডেট হবে।"
    )
    return ConversationHandler.END


async def withdraw(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🏧 আপনি কত টাকা উত্তোলন করতে চান?")
    return WITHDRAW_AMOUNT


async def withdraw_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    amt_text = update.message.text.strip()
    if not amt_text.isdigit() or int(amt_text) <= 0:
        await update.message.reply_text("❌ দয়া করে একটি সঠিক সংখ্যার এমাউন্ট লিখুন।")
        return WITHDRAW_AMOUNT
    amt = int(amt_text)
    context.user_data["withdraw_amount"] = amt
    await update.message.reply_text("📱 আপনার বিকাশ নাম্বার দিন:")
    return WITHDRAW_NUMBER


async def withdraw_number(update: Update, context: ContextTypes.DEFAULT_TYPE):
    number = update.message.text.strip()
    amt = context.user_data.get("withdraw_amount")
    user_id = str(update.effective_user.id)

    data = load_data()
    user = data.get("users", {}).get(user_id)

    if not user:
        await update.message.reply_text("❌ আপনার অ্যাকাউন্ট পাওয়া যায়নি, দয়া করে /start দিন।")
        return ConversationHandler.END

    if user.get("balance", 0) < amt:
        await update.message.reply_text("❌ আপনার ব্যালেন্স উত্তোলনের জন্য যথেষ্ট নয়।")
        return ConversationHandler.END

    # Deduct balance
    user["balance"] -= amt
    data["users"][user_id] = user

    # Save pending withdraw
    if "pending_withdraws" not in data:
        data["pending_withdraws"] = []

    data["pending_withdraws"].append({
        "user_id": user_id,
        "amount": amt,
        "number": number,
        "time": str(date.today())
    })
    save_data(data)

    await update.message.reply_text(
        f"✅ আপনার {amt} টাকা উত্তোলনের অনুরোধ গ্রহণ করা হয়েছে। দয়া করে ৩-১০ মিনিট অপেক্ষা করুন।"
    )
    return ConversationHandler.END


async def spin_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    user_id = str(update.effective_user.id)
    user = data.get("users", {}).get(user_id)

    if not user:
        await update.message.reply_text("❌ আপনার অ্যাকাউন্ট পাওয়া যায়নি, দয়া করে /start দিন।")
        return

    today_str = str(date.today())
    if user.get("last_spin_date") == today_str:
        await update.message.reply_text("🎯 আপনি আজকে ইতিমধ্যে স্পিন করেছেন। আগামীকাল আবার চেষ্টা করুন।")
        return

    await update.message.reply_text("🎯 ১ থেকে ৫ এর মধ্যে একটি সংখ্যা অনুমান করুন:")

    context.user_data["spin_state"] = "waiting_guess"


async def spin_guess_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("spin_state") != "waiting_guess":
        return
    guess_text = update.message.text.strip()
    if not guess_text.isdigit():
        await update.message.reply_text("❌ দয়া করে একটি সংখ্যা লিখুন।")
        return

    guess = int(guess_text)
    if guess < 1 or guess > 5:
        await update.message.reply_text("❌ অনুমান অবশ্যই ১ থেকে ৫ এর মধ্যে হতে হবে।")
        return

    actual = random.randint(1, 5)
    user_id = str(update.effective_user.id)
    data = load_data()
    user = data["users"].get(user_id)

    if guess == actual:
        reward = 50
        user["balance"] += reward
        user["last_spin_date"] = str(date.today())
        save_data(data)
        await update.message.reply_text(f"🎉 অভিনন্দন! আপনি সঠিক অনুমান করেছেন। {reward} টাকা আপনার ব্যালেন্সে যোগ হয়েছে।")
    else:
        user["last_spin_date"] = str(date.today())
        save_data(data)
        await update.message.reply_text(f"😞 দুর্ভাগ্য! সঠিক সংখ্যা ছিল {actual}। আগামীকাল আবার চেষ্টা করুন।")

    context.user_data["spin_state"] = None


async def patch_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("❌ আপনি অ্যাডমিন নন।")
        return ConversationHandler.END

    data = load_data()
    if admin_logged_in(data, user_id):
        await update.message.reply_text("✅ আপনি ইতিমধ্যে লগইন করেছেন। /admin লিখে অ্যাডমিন মেনুতে যান।")
        return ConversationHandler.END
    else:
        await update.message.reply_text("🔐 অ্যাডমিন পাসওয়ার্ড দিন:")
        return ADMIN_PASS


async def admin_pass_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    user_id = update.effective_user.id
    if text == ADMIN_PASSWORD:
        data = load_data()
        set_admin_login(data, user_id, True)
        await update.message.reply_text("✅ পাসওয়ার্ড সঠিক। /admin লিখে অ্যাডমিন মেনুতে প্রবেশ করুন।")
        return ConversationHandler.END
    else:
        await update.message.reply_text("❌ পাসওয়ার্ড ভুল। আবার চেষ্টা করুন।")
        return ADMIN_PASS


async def admin_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    data = load_data()
    if not admin_logged_in(data, user_id):
        await update.message.reply_text("❌ লগইন করা নেই। প্রথমে /Patch দিয়ে লগইন করুন।")
        return

    keyboard = [
        ["👤 ইউজার ব্যালেন্স বৃদ্ধি", "👤 ইউজার ব্যালেন্স কমানো"],
        ["✅ ইউজার এক্টিভেশন টগল"],
        ["➕ টাস্ক যোগ করুন", "➖ টাস্ক মুছে দিন"],
        ["⚙️ সেটিংস পরিবর্তন", "🚪 লগআউট"]
    ]
    await update.message.reply_text(
        "🛠️ অ্যাডমিন মেনু\n"
        "আপনি নিচের অপশন থেকে নির্বাচন করুন:",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    )
    return ADMIN_MENU


async def admin_logout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    data = load_data()
    set_admin_login(data, user_id, False)
    await update.message.reply_text("✅ আপনি সফলভাবে লগআউট হয়েছেন।")

    return ConversationHandler.END
