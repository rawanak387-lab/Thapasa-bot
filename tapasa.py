import telebot
import time
import threading
import sqlite3
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ChatPermissions

# --- CONFIGURATION ---
API_TOKEN = '2145232079:AAEJFZHot1Kw82Rmkq7EIbJrfunlvhHGwww'
ADMIN_ID = 1489473558
WHATSAPP_LINK = "https://whatsapp.com/channel/0029Vb7uvKKIN9ihKcatME1Z"

bot = telebot.TeleBot(API_TOKEN)
user_messages = {}

# --- DATABASE SETUP ---
def init_db():
    conn = sqlite3.connect('thapasa.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS pdfs (name TEXT, file_id TEXT)''')
    conn.commit()
    conn.close()

def add_pdf(name, file_id):
    conn = sqlite3.connect('thapasa.db')
    c = conn.cursor()
    c.execute("INSERT INTO pdfs VALUES (?, ?)", (name, file_id))
    conn.commit()
    conn.close()

def get_all_pdfs():
    conn = sqlite3.connect('thapasa.db')
    c = conn.cursor()
    c.execute("SELECT * FROM pdfs")
    data = c.fetchall()
    conn.close()
    return data

init_db()

# --- UTILS ---
def delete_later(chat_id, message_id, delay):
    time.sleep(delay)
    try: bot.delete_message(chat_id, message_id)
    except: pass

# --- HANDLERS ---
@bot.message_handler(commands=['start'])
def handle_start(message):
    if message.chat.type == 'private':
        markup = InlineKeyboardMarkup(row_width=1)
        markup.add(
            InlineKeyboardButton("📚 PDF පුස්තකාලය", callback_data="view_pdfs"),
            InlineKeyboardButton("🔰 WhatsApp Channel", url=WHATSAPP_LINK),
            InlineKeyboardButton("👨‍💻 Admin සම්බන්ධ කරගන්න", url="t.me/thapasaramaya")
        )
        bot.send_message(message.chat.id, f"♕ සාදරයෙන් පිළිගන්නවා {message.from_user.first_name} ❕", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):
    bot.answer_callback_query(call.id)
    if call.data == "view_pdfs":
        pdfs = get_all_pdfs()
        if not pdfs:
            bot.send_message(call.message.chat.id, "❌ දැනට පුස්තකාලයේ පොත් නොමැත.")
            return
        markup = InlineKeyboardMarkup(row_width=1)
        for i, (name, f_id) in enumerate(pdfs):
            markup.add(InlineKeyboardButton(f"📙 {name}", callback_data=f"getpdf_{i}"))
        markup.add(InlineKeyboardButton("⬅️ Back", callback_data="back_start"))
        bot.edit_message_text("ඔබට අවශ්‍ය පොත තෝරාගන්න:", call.message.chat.id, call.message.message_id, reply_markup=markup)
    elif call.data.startswith("getpdf_"):
        index = int(call.data.split("_")[1])
        pdfs = get_all_pdfs()
        bot.send_document(call.message.chat.id, pdfs[index][1], caption=f"✨ මෙන්න පොත: {pdfs[index][0]}")
    elif call.data == "back_start":
        handle_start(call.message)

@bot.message_handler(content_types=['new_chat_members'])
def welcome_member(message):
    for member in message.new_chat_members:
        markup = InlineKeyboardMarkup().add(InlineKeyboardButton("🔰 WhatsApp Channel", url=WHATSAPP_LINK))
        sent_msg = bot.send_message(message.chat.id, f"♕ සාදරයෙන් පිළිගන්නවා {member.first_name} ❕", reply_markup=markup)
        threading.Thread(target=delete_later, args=(message.chat.id, sent_msg.message_id, 3600)).start()

@bot.message_handler(content_types=['text', 'document', 'photo', 'sticker', 'video', 'voice'])
def main_handler(message):
    user_id = message.from_user.id
    chat_id = message.chat.id

    if message.chat.type in ['group', 'supergroup']:
        is_admin = bot.get_chat_member(chat_id, user_id).status in ['administrator', 'creator']
        if not is_admin:
            if message.text and ("http" in message.text or "t.me" in message.text):
                try: bot.delete_message(chat_id, message.message_id)
                except: pass
                return
            now = time.time()
            user_messages[user_id] = [t for t in user_messages.get(user_id, []) if now - t < 10]
            user_messages[user_id].append(now)
            if len(user_messages[user_id]) > 5:
                bot.restrict_chat_member(chat_id, user_id, until_date=int(now + 3600), permissions=ChatPermissions(can_send_messages=False))
                bot.send_message(chat_id, f"🚫 {message.from_user.first_name} Mute කළා!")

    elif message.chat.type == 'private':
        if user_id == ADMIN_ID:
            # ඇඩ්මින් PDF එකක් එව්වොත් පුස්තකාලයට එක් කරයි
            if message.content_type == 'document':
                add_pdf(message.document.file_name, message.document.file_id)
                bot.reply_to(message, "✅ පුස්තකාලයට එක් කළා!")
            
            # ඇඩ්මින් රිප්ලයි කරන කොටස (Fix)
            elif message.reply_to_message:
                if message.reply_to_message.forward_from:
                    bot.send_message(message.reply_to_message.forward_from.id, message.text)
                    bot.send_message(ADMIN_ID, "✅ පිළිතුර යවන ලදී!")
                else:
                    bot.send_message(ADMIN_ID, "⚠️ මොහුගේ Privacy නිසා reply යැවිය නොහැක.")
        else:
            bot.forward_message(ADMIN_ID, chat_id, message.message_id)
            bot.reply_to(message, "✅ ඔබේ පණිවිඩය ලැබුණා. ඉක්මනින් පිළිතුරක් ලැබෙනු ඇත.")

while True:
    try:
        print("🚀 V19 (Final Fixed) Is Running...")
        bot.polling(none_stop=True)
    except:
        time.sleep(5)
