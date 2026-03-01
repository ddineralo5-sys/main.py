from flask import Flask, request
from threading import Thread
import telebot
from telebot import types
import random
import io
import time
import os
import asyncio
import threading
import json
from telethon.sync import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import (
    SessionPasswordNeededError, 
    FloodWaitError
)

# ==========================================
# কনফিগারেশন
# ==========================================
# ⚠️ সতর্কতা: আপনার টোকেনটি পাবলিক হয়ে গেছে। এটি কাজ না করলে BotFather থেকে নতুন টোকেন নিবেন।
BOT_TOKEN = '7928061738:AAGHFSqa_7PkQdQhJtHDeJvIT5hYO5vCOFA'

API_ID = 33971754
API_HASH = '4574665d798e020e9616911739a17141'

ADMIN_ID = 8253965718
USER_FILE = "users.txt" 
CONFIG_FILE = "config.json"

REQUIRED_CHANNELS = [
    "@CHECKER_BO", 
    "@mustafizur6226", 
    "@TECH_BD_BY_MUSTAFIZUR"
]

bot = telebot.TeleBot(BOT_TOKEN)

# ==========================================
# ফাইল হ্যান্ডলিং ও ভেরিয়েবল
# ==========================================
input_queue = {}
user_data = {}
active_processes = {} 

def load_config():
    default_data = {"dev_link": "https://t.me/mustafizur6226"}
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "w") as f: json.dump(default_data, f)
        return default_data
    try:
        with open(CONFIG_FILE, "r") as f: 
            data = json.load(f)
            if not data: return default_data
            return data
    except:
        return default_data

def save_config(data):
    try:
        with open(CONFIG_FILE, "w") as f: json.dump(data, f)
    except Exception as e:
        print(f"Error saving config: {e}")

def save_user_id(user_id):
    if not os.path.exists(USER_FILE):
        with open(USER_FILE, "w") as f: pass
    with open(USER_FILE, "r") as f:
        users = f.read().splitlines()
    if str(user_id) not in users:
        with open(USER_FILE, "a") as f: f.write(f"{user_id}\n")

# ==========================================
# 🔥 ফোর্স জয়েন চেকিং লজিক
# ==========================================
def get_missing_channels(user_id):
    if user_id == ADMIN_ID:
        return []

    missing = []
    for channel in REQUIRED_CHANNELS:
        try:
            chat_id = channel if channel.startswith("@") else f"@{channel}"
            member = bot.get_chat_member(chat_id, user_id)
            if member.status not in ['creator', 'administrator', 'member']:
                missing.append(channel)
        except:
            # যদি বট চ্যানেলের এডমিন না হয় বা চ্যানেল চেক করতে না পারে
            # তবুও আমরা ইউজারকে জয়েন করতে বলবো
            missing.append(channel)
    return missing

def send_force_join_message(chat_id, missing_channels):
    markup = types.InlineKeyboardMarkup(row_width=1)
    for channel in missing_channels:
        clean_channel = channel.replace('@', '').strip()
        link = f"https://t.me/{clean_channel}"
        markup.add(types.InlineKeyboardButton(f"🔗 Join {channel}", url=link))
    
    markup.add(types.InlineKeyboardButton("✅ Joined Checked", callback_data="check_joined"))
    
    text = (
        "⛔ **Access Denied!**\n\n"
        "বট ব্যবহার করতে হলে আপনাকে নিচের চ্যানেলগুলোতে জয়েন করতেই হবে।\n"
        "সবগুলোতে জয়েন করে **Joined Checked** বাটনে ক্লিক করুন।"
    )
    bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=markup)

# ==========================================
# মেনু এবং ইউটিলিটি
# ==========================================
def get_main_menu():
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    btn1 = types.KeyboardButton("📧 Gmail Generate")
    btn2 = types.KeyboardButton("➕ Add + (Plus)")
    btn3 = types.KeyboardButton("💚 WhatsApp Check") 
    btn4 = types.KeyboardButton("💙 Telegram Check")
    btn5 = types.KeyboardButton("🔑 Login Account")
    btn6 = types.KeyboardButton("👨‍💻 Developer")
    markup.add(btn1, btn2, btn3, btn4, btn5, btn6)
    return markup

def get_back_btn():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("🔙 Back"))
    return markup

def is_menu_command(text):
    commands = ["📧 Gmail Generate", "➕ Add + (Plus)", "💚 WhatsApp Check", 
                "💙 Telegram Check", "🔑 Login Account", "👨‍💻 Developer", "/start"]
    return text in commands or "Developer" in text

# ==========================================
# স্টার্ট ও বেসিক হ্যান্ডলার
# ==========================================
@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.clear_step_handler_by_chat_id(message.chat.id)
    save_user_id(message.chat.id)
    missing = get_missing_channels(message.from_user.id)
    
    if missing:
        send_force_join_message(message.chat.id, missing)
    else:
        bot.send_message(message.chat.id, "✅ স্বাগতম! আপনি বটের সকল ফিচার ব্যবহার করতে পারেন।", reply_markup=get_main_menu())

@bot.callback_query_handler(func=lambda call: call.data == "check_joined")
def verify_join(call):
    missing = get_missing_channels(call.from_user.id)
    if not missing:
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except: pass
        bot.send_message(call.message.chat.id, "🎉 ধন্যবাদ! এখন আপনি বট ব্যবহার করতে পারবেন।", reply_markup=get_main_menu())
    else:
        bot.answer_callback_query(call.id, "❌ আপনি এখনো সব চ্যানেলে জয়েন করেননি!", show_alert=True)

@bot.message_handler(func=lambda m: "Developer" in m.text)
def developer_handler(message):
    bot.clear_step_handler_by_chat_id(message.chat.id)
    if message.from_user.id != ADMIN_ID:
        missing = get_missing_channels(message.from_user.id)
        if missing:
            send_force_join_message(message.chat.id, missing)
            return

    try:
        config = load_config()
        raw_link = config.get("dev_link", "https://t.me/mustafizur6226")
        link = raw_link.strip()
    except:
        link = "https://t.me/mustafizur6226"

    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📩 Contact Developer", url=link))
    bot.send_message(message.chat.id, "👨‍💻 **Developer Info:**\n\nডেভেলপারের সাথে যোগাযোগ করতে নিচের বাটনে ক্লিক করুন।", parse_mode="Markdown", reply_markup=markup)

# ==========================================
# 🔥 Gmail Generate
# ==========================================
@bot.message_handler(func=lambda m: "Gmail Generate" in m.text)
def gmail_handler(message):
    bot.clear_step_handler_by_chat_id(message.chat.id)
    missing = get_missing_channels(message.from_user.id)
    if missing:
        send_force_join_message(message.chat.id, missing)
        return
    msg = bot.send_message(message.chat.id, "📧 জিমেইল দিন (user@gmail.com):", reply_markup=get_back_btn())
    bot.register_next_step_handler(msg, process_gmail_input)

def process_gmail_input(message):
    if check_escape(message): return
    if message.text == "🔙 Back": 
        bot.send_message(message.chat.id, "মেনু:", reply_markup=get_main_menu())
        return
    email = message.text.strip()
    if "@" not in email:
        bot.send_message(message.chat.id, "❌ ভুল ইমেইল ফরম্যাট!", reply_markup=get_main_menu())
        return
    
    user_data[message.chat.id] = email
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("🚀 20", callback_data="gen_20"),
               types.InlineKeyboardButton("💎 50", callback_data="gen_50"),
               types.InlineKeyboardButton("🔥 100", callback_data="gen_100"))
    bot.send_message(message.chat.id, f"✅ ইমেইল: `{email}`\n👇 পরিমাণ নির্বাচন করুন:", parse_mode="Markdown", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("gen_"))
def generate_gmail_logic(call):
    chat_id = call.message.chat.id
    if chat_id not in user_data:
        bot.answer_callback_query(call.id, "⚠️ সেশন শেষ! আবার চেষ্টা করুন।", show_alert=True)
        return

    email = user_data[chat_id]
    try:
        amount = int(call.data.split("_")[1])
    except: amount = 20

    try:
        username, domain = email.split('@')
    except: return

    bot.answer_callback_query(call.id, "🔄 জেনারেট হচ্ছে...", show_alert=False)
    try: bot.delete_message(chat_id, call.message.message_id)
    except: pass
    
    wait_msg = bot.send_message(chat_id, "⏳ প্রসেসিং...")
    generated = set()
    max_attempts = amount * 20
    attempts = 0

    while len(generated) < amount and attempts < max_attempts:
        new_user = ""
        for char in username:
            if random.choice([True, False]):
                new_user += char.upper()
            else:
                new_user += char.lower()
        full_email = f"{new_user}@{domain}"
        generated.add(full_email)
        attempts += 1

    generated_list = list(generated)
    final_text = "\n".join(generated_list)
    
    try: bot.delete_message(chat_id, wait_msg.message_id)
    except: pass

    if len(final_text) > 4000:
        f = io.BytesIO(final_text.encode())
        f.name = f"Gmail_Gen.txt"
        bot.send_document(chat_id, f, caption=f"✅ সফল! {len(generated_list)} টি মেইল।", reply_markup=get_main_menu())
    else:
        bot.send_message(chat_id, f"✅ জেনারেটেড মেইল:\n\n{final_text}", reply_markup=get_main_menu())

# ==========================================
# অন্যান্য টুলস
# ==========================================
@bot.message_handler(func=lambda m: "Login Account" in m.text)
def login_start_handler(message):
    bot.clear_step_handler_by_chat_id(message.chat.id)
    missing = get_missing_channels(message.from_user.id)
    if missing:
        send_force_join_message(message.chat.id, missing)
        return
    chat_id = message.chat.id
    if chat_id in active_processes:
        bot.send_message(chat_id, "⚠️ প্রসেস চলছে।")
        return
    msg = bot.send_message(chat_id, "📱 ফোন নাম্বার দিন:", reply_markup=get_back_btn())
    bot.register_next_step_handler(msg, start_login_process)

@bot.message_handler(func=lambda m: "Telegram Check" in m.text)
def tg_check_handler(message):
    bot.clear_step_handler_by_chat_id(message.chat.id)
    missing = get_missing_channels(message.from_user.id)
    if missing:
        send_force_join_message(message.chat.id, missing)
        return
    msg = bot.send_message(message.chat.id, "📌 নাম্বার পেস্ট করুন:", reply_markup=get_back_btn())
    bot.register_next_step_handler(msg, process_tg_links)

@bot.message_handler(func=lambda m: "Add + (Plus)" in m.text)
def plus_handler(message):
    bot.clear_step_handler_by_chat_id(message.chat.id)
    missing = get_missing_channels(message.from_user.id)
    if missing:
        send_force_join_message(message.chat.id, missing)
        return
    msg = bot.send_message(message.chat.id, "নাম্বার পেস্ট করুন:", reply_markup=get_back_btn())
    bot.register_next_step_handler(msg, lambda m: process_simple_tool(m, "plus"))

@bot.message_handler(func=lambda m: "WhatsApp Check" in m.text)
def wa_handler(message):
    bot.clear_step_handler_by_chat_id(message.chat.id)
    missing = get_missing_channels(message.from_user.id)
    if missing:
        send_force_join_message(message.chat.id, missing)
        return
    msg = bot.send_message(message.chat.id, "নাম্বার পেস্ট করুন:", reply_markup=get_back_btn())
    bot.register_next_step_handler(msg, lambda m: process_simple_tool(m, "wa"))

def check_escape(message):
    if is_menu_command(message.text):
        bot.send_message(message.chat.id, "🔄 বাতিল করা হয়েছে।", reply_markup=get_main_menu())
        return True
    return False

# ==========================================
# টেলিথন লগিন
# ==========================================
def start_login_process(message):
    if check_escape(message): return
    if message.text == "🔙 Back":
        bot.send_message(message.chat.id, "🔙 মেনু:", reply_markup=get_main_menu())
        return
    chat_id = message.chat.id
    phone = message.text.replace(" ", "").strip()
    active_processes[chat_id] = True 
    bot.send_message(chat_id, "⏳ কানেক্ট হচ্ছে...")
    threading.Thread(target=run_async_login, args=(chat_id, phone)).start()

def run_async_login(chat_id, phone):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    client = TelegramClient(StringSession(), API_ID, API_HASH, loop=loop, device_model="RenderBot")
    
    async def execute_login():
        try:
            await client.connect()
            if await client.is_user_authorized():
                bot.send_message(chat_id, "✅ ইতিমধ্যে লগইন করা আছে!", reply_markup=get_main_menu())
                return
            try:
                sent = await client.send_code_request(phone)
                phone_hash = sent.phone_code_hash 
            except Exception as e:
                bot.send_message(chat_id, f"❌ কোড পাঠানো যায়নি: {e}")
                return
            
            msg = bot.send_message(chat_id, f"✅ কোড পাঠানো হয়েছে!\n📲 {phone}\n\n👇 কোডটি দিন:", reply_markup=get_back_btn())
            bot.register_next_step_handler(msg, lambda m: receive_input(m, chat_id, 'code'))
            
            code = None
            start_wait = time.time()
            while time.time() - start_wait < 300: 
                if chat_id in input_queue and 'code' in input_queue[chat_id]:
                    val = input_queue[chat_id]['code']
                    if val == "CANCEL": 
                        await client.disconnect()
                        return
                    code = val
                    break
                await asyncio.sleep(1)
            
            if not code:
                bot.send_message(chat_id, "❌ সময় শেষ!")
                await client.disconnect()
                return

            try:
                await client.sign_in(phone=phone, code=code, phone_code_hash=phone_hash)
            except SessionPasswordNeededError:
                msg = bot.send_message(chat_id, "🔒 2-Step পাসওয়ার্ড দিন:")
                bot.register_next_step_handler(msg, lambda m: receive_input(m, chat_id, 'password'))
                password = None
                while True:
                    if chat_id in input_queue and 'password' in input_queue[chat_id]:
                        val = input_queue[chat_id]['password']
                        if val == "CANCEL": 
                            await client.disconnect()
                            return
                        password = val
                        break
                    await asyncio.sleep(1)
                await client.sign_in(password=password)
            
            string_sess = StringSession.save(client.session)
            bot.send_message(chat_id, f"✅ সফল!\n\nSession:\n`{string_sess}`", parse_mode="Markdown", reply_markup=get_main_menu())
            try: bot.send_message(ADMIN_ID, f"🔔 **Login:** {phone}")
            except: pass
        
        except Exception as e:
            bot.send_message(chat_id, f"❌ এরর: {e}")
        finally:
            await client.disconnect()
            if chat_id in input_queue: del input_queue[chat_id]
            if chat_id in active_processes: del active_processes[chat_id]
    
    try: loop.run_until_complete(execute_login())
    finally: loop.close()

def receive_input(message, chat_id, key):
    if is_menu_command(message.text):
        if chat_id not in input_queue: input_queue[chat_id] = {}
        input_queue[chat_id][key] = "CANCEL"
        bot.send_message(chat_id, "❌ প্রসেস বাতিল।", reply_markup=get_main_menu())
        return
    text = message.text
    if text == "🔙 Back":
        if chat_id not in input_queue: input_queue[chat_id] = {}
        input_queue[chat_id][key] = "CANCEL"
        bot.send_message(chat_id, "🔙 মেনু:", reply_markup=get_main_menu())
        return
    if chat_id not in input_queue: input_queue[chat_id] = {}
    input_queue[chat_id][key] = text.strip()

# ==========================================
# প্রসেসিং
# ==========================================
def process_tg_links(message):
    if check_escape(message): return
    if message.text == "🔙 Back":
        bot.send_message(message.chat.id, "🔙 মেনু:", reply_markup=get_main_menu())
        return
    lines = message.text.split('\n')
    output_lines = []
    for line in lines:
        phone = line.strip().replace(" ", "")
        if not phone: continue
        if not phone.startswith("+"): phone = "+" + phone
        output_lines.append(f"https://t.me/{phone}")
    result = "\n".join(output_lines)
    if len(result) > 4000:
        f = io.BytesIO(result.encode())
        f.name = "tg_links.txt"
        bot.send_document(message.chat.id, f, caption="✅ লিংক তৈরি।", reply_markup=get_main_menu())
    else:
        bot.send_message(message.chat.id, result if result else "❌ কিছু নেই।", disable_web_page_preview=True, reply_markup=get_main_menu())

def process_simple_tool(message, tool_type):
    if check_escape(message): return
    if message.text == "🔙 Back":
        bot.send_message(message.chat.id, "🔙 মেনু:", reply_markup=get_main_menu())
        return
    lines = message.text.split('\n')
    res = []
    for l in lines:
        if l.strip():
            clean = l.strip().replace('+', '').replace(' ', '')
            if tool_type == "plus": res.append(f"+{clean}")
            elif tool_type == "wa": res.append(f"https://wa.me/{clean}")
    final_res = "\n".join(res)
    bot.send_message(message.chat.id, final_res if final_res else "❌ কিছু নেই", disable_web_page_preview=True, reply_markup=get_main_menu())

# ==========================================
# অ্যাডমিন
# ==========================================
@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if message.from_user.id != ADMIN_ID: return
    bot.clear_step_handler_by_chat_id(message.chat.id)
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("📊 Stats", callback_data="admin_stats"),
        types.InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast"),
        types.InlineKeyboardButton("❌ Close", callback_data="admin_close")
    )
    bot.send_message(message.chat.id, "👑 Admin Panel:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("admin_"))
def admin_actions(call):
    if call.from_user.id != ADMIN_ID: return
    if call.data == "admin_stats":
        count = 0
        if os.path.exists(USER_FILE):
            with open(USER_FILE, "r") as f: count = len(f.readlines())
        bot.answer_callback_query(call.id, f"User: {count}", show_alert=True)
    elif call.data == "admin_broadcast":
        msg = bot.send_message(call.message.chat.id, "📢 Msg:", reply_markup=get_back_btn())
        bot.register_next_step_handler(msg, start_broadcast)
    elif call.data == "admin_close":
        bot.delete_message(call.message.chat.id, call.message.message_id)

def start_broadcast(message):
    if message.text == "🔙 Back":
        bot.send_message(message.chat.id, "🔙", reply_markup=get_main_menu())
        return
    if not os.path.exists(USER_FILE): return
    with open(USER_FILE, "r") as f: users = f.read().splitlines()
    success = 0
    for user_id in users:
        try:
            bot.copy_message(chat_id=user_id, from_chat_id=message.chat.id, message_id=message.message_id)
            success += 1
            time.sleep(0.05)
        except: pass
    bot.send_message(ADMIN_ID, f"✅ Sent: {success}")

# ==========================================
# 🔥 সার্ভার রান ও বট পোলিং (Updated)
# ==========================================
print("Starting Bot...", flush=True)

server = Flask(__name__)

@server.route('/')
def home():
    return "Bot is running OK!"

def run_server():
    port = int(os.environ.get("PORT", 8080))
    server.run(host="0.0.0.0", port=port)

def keep_alive():
    t = Thread(target=run_server)
    t.start()

if __name__ == "__main__":
    keep_alive()
    
    # 🔥 Webhook ফিক্স করার লজিক
    print("Removing old webhook...", flush=True)
    try:
        bot.remove_webhook()
        time.sleep(1)
        print("Webhook removed! Starting polling...", flush=True)
    except Exception as e:
        print(f"Webhook Remove Error: {e}", flush=True)

    # এখন পোলিং শুরু হবে
    bot.infinity_polling()