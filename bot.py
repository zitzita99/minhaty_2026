import telebot
from telebot import types
import requests
import urllib3
import time
from datetime import datetime

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

TOKEN = '8733830169:AAGeSp13tdU8qIc8d5gZ03PnuuB35xGSkWE'
bot = telebot.TeleBot(TOKEN)
session = requests.Session()
session.verify = False

@bot.message_handler(commands=['start'])
def start(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("🔍 فحص حالة المنحة", "🔄 تجديد طلب العمل")
    bot.send_message(message.chat.id, "🌟 **أهلاً بك في بوت خدمات منحة البطالة!**\nاختر الخدمة المطلوبة:", reply_markup=markup, parse_mode='Markdown')

@bot.message_handler(func=lambda m: m.text in ["🔍 فحص حالة المنحة", "🔄 تجديد طلب العمل"])
def ask_nin(message):
    mode = "check" if "فحص" in message.text else "renew"
    msg = bot.send_message(message.chat.id, "🔹 من فضلك، أرسل **رقم التعريف الوطني (18 رقم)**:", parse_mode='Markdown')
    bot.register_next_step_handler(msg, get_nin, mode)

def get_nin(message, mode):
    nin = message.text.strip()
    if len(nin) != 18:
        return bot.reply_to(message, "⚠️ خطأ! يجب أن يتكون الرقم من 18 رقماً.")
    msg = bot.send_message(message.chat.id, "🔸 الآن أرسل **رقم بطاقة طالب العمل (RFN)**:", parse_mode='Markdown')
    bot.register_next_step_handler(msg, final_process, nin, mode)

def final_process(message, nin, mode):
    rfn = message.text.strip()
    status_msg = bot.send_message(message.chat.id, "⏳ جاري المعالجة...")
    try:
        if mode == "check":
            url = f"https://ac-controle.anem.dz/AllocationChomage/api/validateCandidate/query?wassitNumber={rfn}&identityDocNumber={nin}"
            res = session.get(url, timeout=25)
            if res.status_code == 200:
                d = res.json().get('detailsAllocation', {})
                if d:
                    res_text = (f"**تفاصيل المنحة**\n\n👤 الإسم: {d.get('prenomAr')}\n👤 اللقب: {d.get('nomAr')}\n"
                               f"🏢 الملحقة: {d.get('intituleAlemAr')}\n📊 الوضعية: {'جارية ✅' if d.get('etat')==1 else 'موقوفة'}\n"
                               f"📅 البداية: {d.get('dateDebut').split('T')[0]}\n\n💳 ملاحظة: الصب يوم 26.")
                    bot.edit_message_text(res_text, message.chat.id, status_msg.message_id, parse_mode='Markdown')
                else: bot.edit_message_text("❌ لم يتم العثور على بيانات.", message.chat.id, status_msg.message_id)
        elif mode == "renew":
            res = session.post("https://wassitonline.anem.dz/api/extendMyDemandePublic", json={"nin": nin, "rfn": rfn}, timeout=25)
            bot.edit_message_text("✅ تم التجديد بنجاح!" if res.status_code == 200 else "❌ فشل التجديد.", message.chat.id, status_msg.message_id)
    except: bot.edit_message_text("⚠️ خطأ في الاتصال بالسيرفر.", message.chat.id, status_msg.message_id)

while True:
    try: bot.polling(none_stop=True)
    except: time.sleep(5)

