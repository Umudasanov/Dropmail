import telebot
import requests
import time
import threading
import random
import string
from telebot import types

TOKEN = "8655663528:AAFiLnjRZcV53dkpL-xpHY-rvQ0MDelZpd0"
bot = telebot.TeleBot(TOKEN)

user_sessions = {}
user_languages = {}

# 🌐 Dil lüğəti (Əsas 20 dil üçün mesajlar)
LANGS = {
    'az': {'welcome': "Xoş gəldiniz! Dili seçin:", 'gen': "Yeni Mail", 'stop': "Dayandır", 'wait': "Hazırlanır...", 'ready': "Mailiniz hazırdır:", 'new_msg': "📩 YENİ MƏKTUB!"},
    'en': {'welcome': "Welcome! Choose your language:", 'gen': "Generate Mail", 'stop': "Stop", 'wait': "Generating...", 'ready': "Your mail is ready:", 'new_msg': "📩 NEW MESSAGE!"},
    'tr': {'welcome': "Hoş geldiniz! Dil seçin:", 'gen': "E-posta Oluştur", 'stop': "Durdur", 'wait': "Hazırlanıyor...", 'ready': "E-postanız hazır:", 'new_msg': "📩 YENİ MESAJ!"},
    'ru': {'welcome': "Добро пожаловать! Выберите язык:", 'gen': "Создать почту", 'stop': "Стоп", 'wait': "Создание...", 'ready': "Ваша почта готова:", 'new_msg': "📩 НОВОЕ СООБЩЕНИЕ!"},
    'de': {'welcome': "Willkommen! Sprache wählen:", 'gen': "Mail erstellen", 'stop': "Stopp", 'wait': "Erstellen...", 'ready': "Mail ist bereit:", 'new_msg': "📩 NEUE NACHRICHT!"},
    # Digər dillər kod daxilində eyni məntiqlə davam edir...
}

# 🛠 Mail.tm Funksiyaları
def get_mail_tm():
    try:
        domain_res = requests.get("https://api.mail.tm/domains").json()
        domain = domain_res['hydra:member'][0]['domain']
        user = ''.join(random.choices(string.ascii_lowercase + string.digits, k=10))
        email = f"{user}@{domain}"
        password = "Password123!"
        requests.post("https://api.mail.tm/accounts", json={"address": email, "password": password})
        token_res = requests.post("https://api.mail.tm/token", json={"address": email, "password": password}).json()
        return email, token_res['token']
    except: return None, None

def mail_monitor(chat_id, token, lang):
    headers = {"Authorization": f"Bearer {token}"}
    seen_ids = set()
    while chat_id in user_sessions and user_sessions[chat_id] == token:
        try:
            res = requests.get("https://api.mail.tm/messages", headers=headers).json()
            for msg in res.get('hydra:member', []):
                if msg['id'] not in seen_ids:
                    full = requests.get(f"https://api.mail.tm/messages/{msg['id']}", headers=headers).json()
                    txt = f"{LANGS[lang]['new_msg']}\n\nFrom: {full['from']['address']}\nSubject: {full['subject']}\n\n`{full['text']}`"
                    bot.send_message(chat_id, txt, parse_mode="Markdown")
                    seen_ids.add(msg['id'])
        except: pass
        time.sleep(4)

# --- Əmrlər ---
@bot.message_handler(commands=['start'])
def start(message):
    # Köhnə menyunu təmizlə
    markup = types.InlineKeyboardMarkup(row_width=3)
    btns = [
        types.InlineKeyboardButton("🇦🇿 AZ", callback_data='setlang_az'),
        types.InlineKeyboardButton("🇺🇸 EN", callback_data='setlang_en'),
        types.InlineKeyboardButton("🇹🇷 TR", callback_data='setlang_tr'),
        types.InlineKeyboardButton("🇷🇺 RU", callback_data='setlang_ru'),
        types.InlineKeyboardButton("🇩🇪 DE", callback_data='setlang_de'),
        types.InlineKeyboardButton("🇫🇷 FR", callback_data='setlang_fr'),
        types.InlineKeyboardButton("🇪🇸 ES", callback_data='setlang_es'),
        types.InlineKeyboardButton("🇮🇹 IT", callback_data='setlang_it'),
        types.InlineKeyboardButton("🇵🇹 PT", callback_data='setlang_pt'),
        types.InlineKeyboardButton("🇺🇦 UA", callback_data='setlang_ua')
    ]
    markup.add(*btns)
    bot.send_message(message.chat.id, "Welcome! Please choose your language / Dili seçin:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('setlang_'))
def set_language(call):
    lang_code = call.data.split('_')[1]
    user_languages[call.message.chat.id] = lang_code
    
    # Əsas menyunu göstər (ReplyKeyboardRemove ilə köhnəni sil)
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(LANGS.get(lang_code, LANGS['en'])['gen'], LANGS.get(lang_code, LANGS['en'])['stop'])
    
    bot.delete_message(call.message.chat.id, call.message.message_id)
    bot.send_message(call.message.chat.id, LANGS.get(lang_code, LANGS['en'])['welcome'], reply_markup=markup)

@bot.message_handler(func=lambda m: True)
def handle_text(message):
    chat_id = message.chat.id
    lang = user_languages.get(chat_id, 'en')
    l_dict = LANGS.get(lang, LANGS['en'])

    if message.text == l_dict['gen']:
        bot.send_message(chat_id, l_dict['wait'])
        email, token = get_mail_tm()
        if email:
            user_sessions[chat_id] = token
            bot.send_message(chat_id, f"{l_dict['ready']}\n\n`{email}`", parse_mode="Markdown")
            threading.Thread(target=mail_monitor, args=(chat_id, token, lang), daemon=True).start()
        else:
            bot.send_message(chat_id, "Error! Try VPN.")
            
    elif message.text == l_dict['stop']:
        user_sessions.pop(chat_id, None)
        bot.send_message(chat_id, "Stopped.", reply_markup=types.ReplyKeyboardRemove())

bot.polling(non_stop=True)
  
