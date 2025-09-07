import telebot
from telebot import types
import smtplib
import time
import random
import uuid
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from threading import Thread
from telebot.types import InlineKeyboardMarkup
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from datetime import datetime, timedelta
import threading
import json
import os
import hashlib

# ----------------------- Settings -----------------------
BOT_TOKEN = "7112853522:AAHs7aE4OkLP7ZJAm3WJrvH_oDgHo3xagA8"
BOT_NAME = "بوت الرفع الخارجي"
ADMIN_ID = "5286212253"
DEVELOPER_CHAT_ID = "5286212253"
ADMIN_PROFILE_LINK = "tg://user?id=5286212253"
CHANNEL_ID = "-1001628149422"  # تحط ايدي قناتك هنا
CHANNEL_USERNAME = "@" # اذا كانت خاصه خلها 
CHANNEL_LINK = "https://t.me/we_sz"
WELCOME_MESSAGE = "𝙬𝙚𝙡𝙚𝙤𝙢𝙚 𝙩𝙤 𝙚𝙭𝙩𝙚𝙧𝙣𝙖𝙡 𝙡𝙞𝙛𝙩" 

# إضافة متغير admin_id للاستخدام في الكود
admin_id = ADMIN_ID

bot = telebot.TeleBot(BOT_TOKEN)
user_data = {}
allowed_users = ["5286212253"]
subscription_data = {}
active_stop_events = {}
subscription_file = "subscriptions.json"
user_states = {}
start_file = "start_users.json"
subscriptions_file = "subscriptions.json"

def load_start_users():
    try:
        with open(start_file, "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return []

# دالة لتحميل الاشتراكات
def load_subscriptions():
    try:
        with open(subscriptions_file, "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return {"allowed_users": [], "subscriptions": {}}

# دالة لحفظ المستخدمين الذين ضغطوا /start
def save_start_user(user_id):
    start_users = load_start_users()
    if user_id not in start_users:
        start_users.append(user_id)
        with open(start_file, "w") as file:
            json.dump(start_users, file, indent=4)

# دالة لحفظ الاشتراكات
def save_subscriptions(data):
    with open(subscriptions_file, "w") as file:
        json.dump(data, file, indent=4)

def load_subscriptions():
    try:
        with open(subscription_file, "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return {"allowed_users": [], "subscriptions": {}}

# دالة لحفظ البيانات
def save_subscriptions(data):
    with open(subscription_file, "w") as file:
        json.dump(data, file, indent=4)

# دالة لإضافة المستخدم إلى البيانات
def add_user_to_data(user_id):
    data = load_subscriptions()  # تحميل البيانات الحالية
    if user_id not in data["allowed_users"]:
        data["allowed_users"].append(user_id)  # إضافة المستخدم
        save_subscriptions(data)

# حفظ الاشتراكات في الملف
def save_subscriptions(subscriptions):
    with open(subscription_file, "w") as file:
        json.dump(subscriptions, file, ensure_ascii=False, indent=4)
def is_user_banned(user_id):
    banned_users = load_banned_users()
    return str(user_id) in banned_users

@bot.message_handler(commands=["start"])
def send_welcome(message):
    if is_user_banned(message.from_user.id):
        bot.reply_to(message, "عذراً، أنت محظور من استخدام البوت ❌")
        return
    
    # فحص إذا كان البوت في الوضع المدفوع
    bot_settings = load_bot_settings()
    if bot_settings.get("paid_mode", False) and str(message.from_user.id) != DEVELOPER_CHAT_ID:
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("تواصل مع المطور", url=ADMIN_PROFILE_LINK))
        bot.reply_to(
            message, 
            "🔒 <b>البوت في الوضع المدفوع</b>\n\n"
            "عذراً، البوت متاح فقط للمشتركين المدفوعين\n"
            "تواصل مع المطور للحصول على اشتراك 💰",
            reply_markup=markup,
            parse_mode='HTML',
            disable_web_page_preview=True
        )
        return
    
    user = message.from_user
    user_id = str(user.id)

    # Check if this is a referral link
    start_params = message.text.split()
    if len(start_params) > 1 and start_params[1].startswith("copy_"):
        handle_copy_request(message, start_params[1])
        return

    # تحميل القائمة الحالية للمستخدمين الذين تم إرسال إشعار بهم
    notified_users = load_notified_users()
    data = load_subscriptions()

    # إرسال إشعار للمطور
    if user_id not in notified_users:
        info = (
            "مرحبـاً سيـدي 🧑🏻‍💻\n"
            "شخـص قام بالدخـول لـ البـوت 💡\n\n"
            f" الاسـم ⬸ 〚{user.first_name} {user.last_name or ''}〛\n"
            f" الايـدي ⬸ 〚{user.id}〛\n"
            f" اليـوزر ⬸ 〚@{user.username or 'لا يوجد'}〛\n"
        )
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("الملف الشخصي", url=f"tg://user?id={user.id}"))
        if user.username:
            markup.add(types.InlineKeyboardButton("المعرف", url=f"https://t.me/{user.username}"))
        bot.send_message(DEVELOPER_CHAT_ID, info, reply_markup=markup, disable_web_page_preview=True)
        notified_users.append(user_id)
        save_notified_users(notified_users)

    if user_id not in data["allowed_users"]:
        # Check if user is subscribed to channel
        try:
            chat_member = bot.get_chat_member(CHANNEL_ID, user_id)
            if chat_member.status in ['member', 'administrator', 'creator']:
                # Auto-activate if subscribed
                data["allowed_users"].append(user_id)
                save_subscriptions(data)
                add_user_to_data(user_id)

                bot.reply_to(
                    message, 
                    "𝐖𝐞𝐥𝐜𝐨𝐦𝐞 𝐭𝐨 𝐞𝐱𝐭𝐞𝐫𝐧𝐚𝐥 𝐥𝐢𝐟𝐭 (²𝐗 )", 
                    reply_markup=main_keyboard(),
                    disable_web_page_preview=True
                )

                # Notify developer
                notification_msg = (
                    f"مستخدم جديد تم تفعيله تلقائياً 🌟\n\n"
                    f"الاسم: {user.first_name} {user.last_name or ''}\n"
                    f"المعرف: @{user.username or 'لا يوجد'}\n"
                    f"الايدي: {user_id}"
                )
                bot.send_message(DEVELOPER_CHAT_ID, notification_msg, disable_web_page_preview=True)
            else:
                markup = types.InlineKeyboardMarkup(row_width=1)
                markup.add(
                    types.InlineKeyboardButton("DEV", url=ADMIN_PROFILE_LINK),
                    types.InlineKeyboardButton("قناة البوت", url=CHANNEL_LINK),
                    types.InlineKeyboardButton(" تحقق من الاشتراك  ", callback_data="check_subscription")
                )
                bot.reply_to(
                    message,
                    f"<b>مرحباً بك في {BOT_NAME} 😱 \n- انت غير مشترك \n- اشترك في قناة البوت وسيتم تفعيلك تلقائياً     </b>",
                    reply_markup=markup,
                    parse_mode='HTML',
                    disable_web_page_preview=True
                )
        except Exception as e:
            print(f"Error checking subscription: {e}")
            markup = types.InlineKeyboardMarkup(row_width=1)
            markup.add(
                types.InlineKeyboardButton("DEV", url=ADMIN_PROFILE_LINK),
                types.InlineKeyboardButton("قناة البوت", url=CHANNEL_LINK),
                types.InlineKeyboardButton(" تحقق من الاشتراك  ", callback_data="check_subscription")
            )
            bot.reply_to(
                message,
                f"<b>مرحباً بك في {BOT_NAME} 😱 \n- انت غير مشترك \n- اشترك في قناة البوت وسيتم تفعيلك تلقائياً     </b>",
                reply_markup=markup,
                parse_mode='HTML',
                disable_web_page_preview=True
            )
    else:
        add_user_to_data(user_id)
        bot.reply_to(
            message, 
            "𝐖𝐞𝐥𝐜𝐨𝐦𝐞 𝐭𝐨 𝐞𝐱𝐭𝐞𝐫𝐧𝐚𝐥 𝐥𝐢𝐟𝐭 (²𝐗 )", 
            reply_markup=main_keyboard(),
            disable_web_page_preview=True
        )

    # التحقق من الاشتراكات
    save_start_user(user_id)

@bot.callback_query_handler(func=lambda call: call.data == "check_subscription")
def check_subscription(call):
    try:
        user_id = str(call.from_user.id)
        chat_member = bot.get_chat_member(CHANNEL_ID, user_id)

        if chat_member.status in ['member', 'administrator', 'creator']:
            # Auto-approve the user without requiring developer approval
            data = load_subscriptions()
            if user_id not in data["allowed_users"]:
                data["allowed_users"].append(user_id)
                save_subscriptions(data)

            # Notify user of successful activation
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text="𝐖𝐞𝐥𝐜𝐨𝐦𝐞 𝐭𝐨 𝐞𝐱𝐭𝐞𝐫𝐧𝐚𝐥 𝐥𝐢𝐟𝐭 (²𝐗 )",
                reply_markup=main_keyboard(),
                parse_mode='HTML',
                disable_web_page_preview=True
            )

            # Notify developer about new user (optional)
            user = call.from_user
            notification_msg = (
                f"مستخدم جديد تم تفعيله تلقائياً 🌟\n\n"
                f"الاسم: {user.first_name} {user.last_name or ''}\n"
                f"المعرف: @{user.username or 'لا يوجد'}\n"
                f"الايدي: {user_id}"
            )
            bot.send_message(DEVELOPER_CHAT_ID, notification_msg, disable_web_page_preview=True)
        else:
            try:
                markup = types.InlineKeyboardMarkup(row_width=1)
                markup.add(
                    types.InlineKeyboardButton("DEV", url=ADMIN_PROFILE_LINK),
                    types.InlineKeyboardButton("قناة البوت", url=CHANNEL_LINK),
                    types.InlineKeyboardButton(" تحقق من الاشتراك", callback_data="check_subscription")
                )
                bot.answer_callback_query(call.id, "يجب الاشتراك في القناة أولاً")
                bot.edit_message_text(
                    f"<b>عذراً! 😱\nيجب الاشتراك في القناة أولاً للمتابعة\nشكراً لك 🤗</b>",
                    call.message.chat.id,
                    call.message.message_id,
                    reply_markup=markup,
                    parse_mode='HTML',
                    disable_web_page_preview=True
                )
            except Exception as e:
                print(f"Error in check_subscription callback: {e}")
                bot.answer_callback_query(call.id, "تواصل مع المطور اذا حدث هذا الخطا ‼️")
    except Exception as e:
        print(f"Error: {traceback.format_exc()}")
        bot.answer_callback_query(
            call.id,
            "تواصل مع المطور اذا حدث هذا الخطا ‼️",
            show_alert=True
        )

# ------ helper functions ------
def load_notified_users():
    try:
        with open("notified_users.json", "r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, list) else []
    except (FileNotFoundError, json.JSONDecodeError):
        return []

def save_notified_users(users):
    with open("notified_users.json", "w", encoding="utf-8") as file:
        json.dump(users, file, indent=4)

def load_start_users():
    try:
        with open("start_users.json", "r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return []

def save_start_user(user_id):
    start_users = load_start_users()
    if user_id not in start_users:
        start_users.append(user_id)
        with open("start_users.json", "w", encoding="utf-8") as file:
            json.dump(start_users, file, indent=4)

def load_subscriptions():
    try:
        with open(subscriptions_file, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, dict) else {"allowed_users": [], "subscriptions": {}}
    except (FileNotFoundError, json.JSONDecodeError):
        return {"allowed_users": [], "subscriptions": {}}

def save_subscriptions(data):
    with open(subscriptions_file, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

def add_user_to_data(user_id):
    data = load_subscriptions()
    if user_id not in data["allowed_users"]:
        data["allowed_users "].append(user_id)
        save_subscriptions(data)

# ------ keyboard setup ------
def main_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=2)

    # تعريف الأزرار
    btn_start_sending = types.InlineKeyboardButton("بدء الارسال", callback_data="start_sending")
    btn_add_sender = types.InlineKeyboardButton("اضف ايميل شد", callback_data="add_sender")
    btn_add_recipient = types.InlineKeyboardButton("ايميل الدعم", callback_data="add_recipient")
    btn_set_seconds = types.InlineKeyboardButton(" الثواني", callback_data="set_seconds")
    btn_set_messages = types.InlineKeyboardButton(" عدد الرسائل", callback_data="set_messages")
    btn_set_subject = types.InlineKeyboardButton("الموضوع", callback_data="set_subject")
    btn_set_message = types.InlineKeyboardButton("الكليشة", callback_data="set_message")
    btn_show_accounts = types.InlineKeyboardButton("ايميلاتك", callback_data="show_accounts")
    btn_show_all_info = types.InlineKeyboardButton("مسح الكل", callback_data="clear_all_info")
    btn_clear_all_info = types.InlineKeyboardButton("عرض المعلومات", callback_data="show_all_info")
    btn_updates_channel = types.InlineKeyboardButton("قناة البوت", url=CHANNEL_LINK)

    # إضافة الأزرار إلى لوحة المفاتيح بالترتيب الصحيح
    keyboard.add(btn_start_sending)
    keyboard.add(btn_add_sender, btn_add_recipient)
    keyboard.add(btn_set_seconds, btn_set_messages)
    keyboard.add(btn_set_subject, btn_set_message)
    keyboard.add(btn_show_accounts)
    keyboard.add(btn_show_all_info, btn_clear_all_info)
    keyboard.add(btn_updates_channel)
      # ✅ إضافة زر الشروحات كزر منفصل وكبير

    return keyboard

# ------ keyboard setup ------
# ------ keyboard setup ------
# ------ admin keyboard ------
admin_keyboard = types.InlineKeyboardMarkup(row_width=2)
btn_add_subscriber = types.InlineKeyboardButton(" اضف مشترك", callback_data="add_subscriber")
btn_show_subscribers = types.InlineKeyboardButton("عرض المشتركين", callback_data="show_subscribers")
btn_remove_subscriber = types.InlineKeyboardButton("حذف مشترك", callback_data="remove_subscriber")
btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
admin_keyboard.add(btn_add_subscriber, btn_show_subscribers, btn_remove_subscriber, btn_return)

# ------ duration keyboard ------
duration_keyboard = types.InlineKeyboardMarkup(row_width=1)
btn_two_days = types.InlineKeyboardButton("يومين", callback_data="duration_1_day")
btn_one_week = types.InlineKeyboardButton("اسبوع", callback_data="duration_1_week")
btn_one_month = types.InlineKeyboardButton("شهر", callback_data="duration_1_month")
btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
duration_keyboard.add(btn_two_days, btn_one_week, btn_one_month, btn_return)

from telebot import types

import traceback


# معالجة أزرار الإدارة
@bot.message_handler(commands=['help', 'back', 'settings'], func=lambda m: str(m.chat.id) == str(DEVELOPER_CHAT_ID))
def handle_admin_panel(message):
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("الإحصائيات", callback_data="admin_stats"),
        InlineKeyboardButton("الإعدادات", callback_data="admin_settings"),
        InlineKeyboardButton("العمليات النشطة", callback_data="admin_active_operations"),
        InlineKeyboardButton("إيقاف جميع العمليات", callback_data="admin_stop_all"),
    )

    bot.send_message(
        message.chat.id,
        "<b>︎︎• ︎ ︎ ︎ ︎ ︎ ︎            لوحة تحكم المالك ︎ ︎ ︎            ︎ ︎•</b>\n︎ ︎ ︎ ",
        parse_mode="HTML",
        reply_markup=markup,
        disable_web_page_preview=True
    )

# معالجة أزرار الإدارة
@bot.callback_query_handler(func=lambda c: c.data.startswith('admin_') or c.data == 'help')
def handle_admin_buttons(call):
    if call.data == 'help':
        markup = InlineKeyboardMarkup(row_width=2)
        markup.add(
            InlineKeyboardButton("الإحصائيات", callback_data="admin_stats"),
            InlineKeyboardButton("الإعدادات", callback_data="admin_settings"),
            InlineKeyboardButton("العمليات النشطة", callback_data="admin_active_operations"),
            InlineKeyboardButton("إيقاف جميع العمليات", callback_data="admin_stop_all"),
        )

        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="<b>︎︎• ︎ ︎ ︎ ︎ ︎ ︎            لوحة تحكم المالك ︎ ︎ ︎            ︎ ︎•</b>\n︎ ︎ ︎ ",
            parse_mode="HTML",
            reply_markup=markup,
            disable_web_page_preview=True
        )
        return
        
    action = call.data.split('_')[1]
    
    if action == "stats":
        notified_users = load_notified_users()
        stats_text = f" <b>احصائيات أعضاء البوت </b>\n\n• الأجمالي ⬸  ︎ ︎ ︎ ︎〚{len(notified_users)}〛\n"
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("• رجوع •", callback_data="help"))

        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=stats_text,
            parse_mode="HTML",
            reply_markup=markup,
            disable_web_page_preview=True
        )
    
    elif action == "settings":
        bot_settings = load_bot_settings()
        status = "مدفوع 💰" if bot_settings.get("paid_mode", False) else "مجاني 🆓"
        
        markup = InlineKeyboardMarkup(row_width=1)
        if bot_settings.get("paid_mode", False):
            markup.add(InlineKeyboardButton("🆓 تحويل إلى مجاني", callback_data="toggle_bot_mode"))
        else:
            markup.add(InlineKeyboardButton("💰 تحويل إلى مدفوع", callback_data="toggle_bot_mode"))
        markup.add(InlineKeyboardButton("• رجوع •", callback_data="help"))
        
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=f"<b>⚙️ إعدادات البوت</b>\n\n"
                 f"📊 الحالة الحالية: {status}\n\n"
                 f"في الوضع المدفوع، سيكون البوت مقفل لجميع المستخدمين",
            parse_mode="HTML",
            reply_markup=markup,
            disable_web_page_preview=True
        )
    
    elif action == "active" and len(call.data.split('_')) > 2 and call.data.split('_')[2] == "operations":
        active_count = len(active_stop_events)
        active_users = list(active_stop_events.keys())
        
        if active_count == 0:
            operations_text = "<b>📊 العمليات النشطة</b>\n\n❌ لا توجد عمليات نشطة حالياً"
        else:
            operations_text = f"<b>📊 العمليات النشطة</b>\n\n✅ عدد العمليات النشطة: {active_count}\n\n"
            for i, job_id in enumerate(active_users[:10], 1):  # عرض أول 10 فقط
                operations_text += f"{i}. المعرف: {job_id[:8]}...\n"
            
            if active_count > 10:
                operations_text += f"\n... و {active_count - 10} عملية أخرى"
        
        markup = InlineKeyboardMarkup()
        if active_count > 0:
            markup.add(InlineKeyboardButton("⏹ إيقاف جميع العمليات", callback_data="admin_stop_all"))
        markup.add(InlineKeyboardButton("🔄 تحديث", callback_data="admin_active_operations"))
        markup.add(InlineKeyboardButton("• رجوع •", callback_data="help"))
        
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=operations_text,
            parse_mode="HTML",
            reply_markup=markup,
            disable_web_page_preview=True
        )
    
    elif action == "stop" and len(call.data.split('_')) > 2 and call.data.split('_')[2] == "all":
        stopped_count = 0
        for job_id, stop_event in list(active_stop_events.items()):
            stop_event.set()
            stopped_count += 1
        
        result_text = f"<b>⏹ تم إيقاف العمليات</b>\n\n"
        if stopped_count > 0:
            result_text += f"✅ تم إيقاف {stopped_count} عملية بنجاح"
        else:
            result_text += "❌ لم توجد عمليات لإيقافها"
        
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("• رجوع •", callback_data="help"))
        
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=result_text,
            parse_mode="HTML",
            reply_markup=markup,
            disable_web_page_preview=True
        )

@bot.callback_query_handler(func=lambda call: call.data.startswith('force_stop:'))
def handle_force_stop(call):
    job_id = call.data.split(':')[1]
    if job_id in active_stop_events:
        active_stop_events[job_id].set()
        bot.answer_callback_query(call.id, "⏹ جاري إيقاف العملية...")
    else:
        bot.answer_callback_query(call.id, "⚠️ لا توجد عملية نشطة لإيقافها")


@bot.message_handler(commands=["admin"])
def show_admin_commands(message):
    if str(message.from_user.id) == "5286212253":
        bot.send_message(
            message.chat.id,
            "اختر الأمر الذي ترغب في تنفيذه:",
            reply_markup=admin_keyboard,
            disable_web_page_preview=True
        )
    else:
        bot.reply_to(message, "الامر يخص المطور ياحلو", disable_web_page_preview=True)
@bot.message_handler(func=lambda message: True, content_types=['text'])
def handle_random_message(message):
    user_id = str(message.from_user.id)

    # تجاهل الرسائل التي تبدأ بشرطة مائلة (أوامر)
    if message.text.startswith('/'):
        return

    # تحقق إذا كان المستخدم هو المطور
    if user_id != DEVELOPER_CHAT_ID:
        return

    # إذا كان المستخدم في حالة تأكيد، تجاهل الرسائل العشوائية
    if user_states.get(user_id, {}).get('awaiting_confirmation'):
        return

    # تجنب إعادة معالجة الرسائل التي تم التعامل معها بواسطة handlers أخرى
    if message.reply_to_message:
        return

    # حفظ حالة المستخدم والرسالة للإرسال الجماعي
    user_states[user_id] = {
        'awaiting_confirmation': True,
        'message_text': message.text,
        'message_id': message.message_id,
        'chat_id': message.chat.id
    }

    # إنشاء لوحة تأكيد للإرسال
    confirm_keyboard = InlineKeyboardMarkup()
    btn_yes = InlineKeyboardButton("نعم", callback_data="confirm_send")
    btn_no = InlineKeyboardButton("لا", callback_data="cancel_send")
    confirm_keyboard.add(btn_yes, btn_no)

    bot.reply_to(message, 
                "هل تريد إرسال هذه الرسالة  إلى جميع المستخدمين؟",
                reply_markup=confirm_keyboard,
                disable_web_page_preview=True)
def handle_random_message_confirmation(message):
    user_id = str(message.from_user.id)

    # تحقق إذا كان المستخدم مسؤولاً
    if user_id != DEVELOPER_CHAT_ID:
        return

    # تجاهل الرسائل التي هي جزء من عملية تأكيد
    if user_id in user_states and user_states[user_id].get('awaiting_confirmation'):
        return

    # حفظ حالة المستخدم والرسالة
    user_states[user_id] = {
        'awaiting_confirmation': True,
        'message_text': message.text,
        'message_id': message.message_id,
        'chat_id': message.chat.id
    }

    # إنشاء لوحة التأكيد
    confirm_keyboard = InlineKeyboardMarkup()
    btn_yes = InlineKeyboardButton("نعم", callback_data="confirm_send")
    btn_no = InlineKeyboardButton("لا", callback_data="cancel_send")
    confirm_keyboard.add(btn_yes, btn_no)

    bot.reply_to(message, 
                "هل تريد حقاً إرسال هذه الرسالة إلى جميع المستخدمين؟",
                reply_markup=confirm_keyboard,
                disable_web_page_preview=True)

@bot.callback_query_handler(func=lambda call: call.data in ['confirm_send', 'cancel_send'])
def handle_confirmation(call):
    user_id = str(call.from_user.id)

    # تحقق من صلاحيات المستخدم
    if user_id != DEVELOPER_CHAT_ID:
        bot.answer_callback_query(call.id, "غير مصرح لك بهذا الإجراء.")
        return

    # تحقق من وجود حالة تأكيد
    if user_id not in user_states or not user_states[user_id].get('awaiting_confirmation'):
        bot.answer_callback_query(call.id, "انتهت صلاحية هذا الإجراء.")
        return

    if call.data == 'cancel_send':
        bot.edit_message_text("تم إلغاء الإرسال", 
                             chat_id=call.message.chat.id,
                             message_id=call.message.message_id,
                             disable_web_page_preview=True)
        del user_states[user_id]
    elif call.data == 'confirm_send':
        # Create pin option keyboard
        pin_keyboard = InlineKeyboardMarkup()
        btn_with_pin = InlineKeyboardButton("مع التثبيت", callback_data="send_with_pin")
        btn_without_pin = InlineKeyboardButton("بدون تثبيت", callback_data="send_normal")
        pin_keyboard.add(btn_with_pin, btn_without_pin)

        bot.edit_message_text(
            "اختر طريقة الإرسال:",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=pin_keyboard,
            disable_web_page_preview=True
        )

def set_seconds(message, user_id):
    try:
        seconds = int(message.text)
        user_info = load_user_data(user_id)
        user_info["interval_seconds"] = seconds
        save_user_data(user_id, user_info)

        # Delete the prompt message
        bot.delete_message(chat_id=message.chat.id, message_id=message.message_id - 1)

        # Create keyboard with return button
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)

        # Send confirmation with return button
        bot.send_message(
            message.chat.id,
            f"تم حفظ عدد الثواني: {seconds} ✓",
            reply_markup=keyboard,
            disable_web_page_preview=True
        )
    except ValueError:
        bot.reply_to(message, "الرجاء إدخال رقم صحيح", disable_web_page_preview=True)

def set_messages(message, user_id):
    try:
        count = int(message.text)
        user_info = load_user_data(user_id)
        user_info["message_count"] = count
        save_user_data(user_id, user_info)

        # Delete the prompt message
        bot.delete_message(chat_id=message.chat.id, message_id=message.message_id - 1)

        # Create keyboard with return button
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)

        # Send confirmation with return button
        bot.send_message(
            message.chat.id,
            f"تم حفظ عدد الرسائل: {count} ✓",
            reply_markup=keyboard,
            disable_web_page_preview=True
        )
    except ValueError:
        bot.reply_to(message, "الرجاء إدخال رقم صحيح", disable_web_page_preview=True)

        del user_states[user_id]
        return

    # إذا تم التأكيد، اختر طريقة الإرسال
    method_keyboard = InlineKeyboardMarkup()
    btn_pin = InlineKeyboardButton("مع التثبيت ", callback_data="send_with_pin")
    btn_normal = InlineKeyboardButton("بدون تثبيت", callback_data="send_normal")
    method_keyboard.add(btn_pin, btn_normal)

    bot.edit_message_text("  اختر الي يعجبك ",
                         chat_id=call.message.chat.id,
                         message_id=call.message.message_id,
                         reply_markup=method_keyboard,
                         disable_web_page_preview=True)

@bot.callback_query_handler(func=lambda call: call.data in ['send_with_pin', 'send_normal'])
def handle_send_method(call):
    user_id = str(call.from_user.id)
    if user_id not in user_states:
        bot.answer_callback_query(call.id, "انتهت صلاحية العملية")
        return

    message_text = user_states[user_id]['message_text']
    start_users = load_start_users()
    pin_message = (call.data == 'send_with_pin')
    success_count = 0
    failed_count = 0

    # تحديث الرسالة لإظهار حالة البدء
    status_msg = bot.edit_message_text(
        "جاري الإرسال... ⌛️",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        disable_web_page_preview=True
    )

    for user in start_users:
        try:
            sent_msg = bot.send_message(user, message_text, disable_web_page_preview=True)
            if pin_message:
                try:
                    bot.pin_chat_message(user, sent_msg.message_id)
                except Exception:
                    pass
            success_count += 1
        except Exception:
            failed_count += 1

    # تحديث الرسالة النهائية مع الإحصائيات
    final_message = (
        f"تم الانتهاء من الإرسال \n"
        f"تم الإرسال بنجاح إلى {success_count} مستخدم\n"
        f"فشل الإرسال إلى         {failed_count}    مستخدم\n"
        f"حالة التثبيت: {'مفعل ' if pin_message else 'غير مفعل '}"
    )

    bot.edit_message_text(
        final_message,
        chat_id=call.message.chat.id,
        message_id=status_msg.message_id,
        disable_web_page_preview=True
    )

    del user_states[user_id]

def set_subject_only(message, user_id):
    try:
        user_info = load_user_data(user_id)
        user_info["email_subject"] = message.text
        save_user_data(user_id, user_info)
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)
        bot.reply_to(message, "تم حفظ الموضوع بنجاح ✓", reply_markup=keyboard, disable_web_page_preview=True)
        bot.delete_message(chat_id=message.chat.id, message_id=message.message_id)
    except Exception as e:
        bot.reply_to(message, "حدث خطأ، حاول مرة أخرى", disable_web_page_preview=True)

def set_message_only(message, user_id):
    try:
        user_info = load_user_data(user_id)
        user_info["email_message"] = message.text
        save_user_data(user_id, user_info)
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)
        bot.reply_to(message, "تم حفظ الكليشة بنجاح ✓", reply_markup=keyboard, disable_web_page_preview=True)
        bot.delete_message(chat_id=message.chat.id, message_id=message.message_id)
    except Exception as e:
        bot.reply_to(message, "حدث خطأ، حاول مرة أخرى", disable_web_page_preview=True)

    bot.edit_message_text(result_text,
                         chat_id=call.message.chat.id,
                         message_id=call.message.message_id,
                         disable_web_page_preview=True)

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    user_id = str(call.from_user.id)

    if call.data.startswith("cancel_activation_"):
        if user_id == DEVELOPER_CHAT_ID:
            cancelled_user_id = call.data.split("_")[2]
            data = load_subscriptions()
            if cancelled_user_id in data["allowed_users"]:
                data["allowed_users"].remove(cancelled_user_id)
                save_subscriptions(data)

                try:
                    user_info = bot.get_chat(cancelled_user_id)
                    user_name = user_info.first_name
                    username = f"@{user_info.username}" if user_info.username else "لا يوجد"
                except:
                    user_name = "غير معروف"
                    username = "غير معروف"

                cancel_msg = (
                    f"❌ تم إلغاء تفعيل المستخدم\n\n"
                    f"الاسم: {user_name}\n"
                    f"المعرف: {username}\n"
                    f"الايدي: {cancelled_user_id}\n"
                    f"الحالة: غير متصل 🔴"
                )

                bot.edit_message_text(
                    cancel_msg,
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    disable_web_page_preview=True
                )

                bot.send_message(
                    cancelled_user_id,
                    "⚠️ تم إلغاء تفعيل البوت\nيرجى التواصل مع المطور للحصول على تفعيل جديد",
                    disable_web_page_preview=True
                )

    if call.data == "manage_emails":
        user_info = load_user_data(user_id)
        keyboard = telebot.types.InlineKeyboardMarkup(row_width=2)
        for i, sender in enumerate(user_info["email_senders"]):
            btn_delete_email = telebot.types.InlineKeyboardButton(
                f"حذف {sender}", callback_data=f"delete_{i}"
            )
            keyboard.add(btn_delete_email)
        btn_return = types.InlineKeyboardButton("رجوع", callback_data="show_accounts")
        keyboard.add(btn_return)

        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="<b>اختر الايميل الذي تريد حذفه:</b>",
            reply_markup=keyboard,
            parse_mode="HTML",  # تفعيل HTML للتنسيق
            disable_web_page_preview=True
        )
        return

    # Handle return button
    if call.data == "return_main":
        # Clear any pending next step handlers
        bot.clear_step_handler_by_chat_id(call.message.chat.id)
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=WELCOME_MESSAGE,
            reply_markup=main_keyboard(),
            disable_web_page_preview=True
        )
        return

    # Check channel subscription first
    try:
        chat_member = bot.get_chat_member(CHANNEL_ID, user_id)
        if chat_member.status not in ['member', 'administrator', 'creator']:
            markup = types.InlineKeyboardMarkup(row_width=1)
            markup.add(
                types.InlineKeyboardButton("DEV", url=ADMIN_PROFILE_LINK),
                types.InlineKeyboardButton("قناة البوت", url=CHANNEL_LINK),
                types.InlineKeyboardButton(" تحقق من الاشتراك", callback_data="check_subscription")
            )
            bot.answer_callback_query(call.id, "يجب الاشتراك في القناة أولاً")
            bot.edit_message_text(
                f"<b>عذراً! 😱\nيجب الاشتراك في القناة أولاً للمتابعة\nشكراً لك 🤗</b>",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup,
                parse_mode='HTML',
                disable_web_page_preview=True
            )
            return

    except Exception as e:
        print(f"Error checking subscription: {e}")
        return

    add_user_to_data(user_id)
    user_info = user_data[user_id]

    if call.data == "add_recipient":
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="""<b>📧 ادخل ايميل الدعم | مثال ⇩ </b>\n\n🔸 <b>اذا تبي ايميل واحد:</b>\nstopCA@telegram.org\n\n🔸 <b>عدة ايميلات :</b>\nabuse@telegram.org\nabuse@telegram.org
        """,
            reply_markup=keyboard,
            parse_mode="HTML",  # ← إضافة وضع HTML لتمكين التنسيق
            disable_web_page_preview=True
        )
        bot.register_next_step_handler(call.message, add_recipient, user_id)
    elif call.data == "add_sender":
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="""📧 <b>ادخل ايميل الشد مع كلمة مرور التطبيقات</b>⇣\n\n@ِgmail.com:password\n<b>مثال     ↓ </b>\nhgehewheh8@gmail.com:ohsj knma bwnw lqmk
        """,
            reply_markup=keyboard,
            parse_mode="HTML",  # ← تمكين تنسيق HTML
            disable_web_page_preview=True
        )
        bot.register_next_step_handler(call.message, add_sender, user_id)
    elif call.data == "set_subject":
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="🔸 <b>ادخل موضوع الرسالة ⇩</b>",
            reply_markup=keyboard,
            parse_mode="HTML",  # ← ضروري لتفعيل التنسيق
            disable_web_page_preview=True
        )
        bot.register_next_step_handler(call.message, set_subject_only, user_id)
    elif call.data == "set_message":
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="<b>🔸ادخل  الكليشة او محتوى الرسالة</b>\n\n"
                 "<b> • التي تريد ان تصل الى الدعم الفني</b>",
            reply_markup=keyboard,
            parse_mode="HTML",  # ← ضروري لتفعيل التنسيق
            disable_web_page_preview=True
        )
        bot.register_next_step_handler(call.message, set_message_only, user_id)

    elif call.data == "set_seconds":
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)
        prompt_msg = bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="• <b>ادخل عدد السليب أو الثواني \n بين كل رسالة وأخرى</b> ⏱ ",
            reply_markup=keyboard,
            parse_mode="HTML",
            disable_web_page_preview=True
        )
        user_info = load_user_data(user_id)
        user_info["last_prompt_id"] = prompt_msg.message_id
        save_user_data(user_id, user_info)
        bot.register_next_step_handler(call.message, set_seconds, user_id)
    elif call.data == "set_messages":
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="<b>📩 ادخل عدد الرسائل التي تريد ارسالها إلى الدعم الفني؟</b>",
            reply_markup=keyboard,
            parse_mode="HTML",  # ← ضروري لتفعيل التنسيق
            disable_web_page_preview=True
        )
        bot.register_next_step_handler(call.message, set_messages, user_id)
    elif call.data == "start_sending":
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="جاري البدء ⌛️",
            disable_web_page_preview=True
        )
        start_sending(user_id)
    elif call.data == "show_accounts":
        show_accounts(call.message, user_id)
    elif call.data == "delete_all_emails":
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        btn_confirm = types.InlineKeyboardButton("تأكيد الحذف", callback_data="confirm_delete_all")
        btn_cancel = types.InlineKeyboardButton("إلغاء", callback_data="delete_options")
        keyboard.add(btn_confirm, btn_cancel)
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="هل أنت متأكد من حذف جميع الايميلات؟",
            reply_markup=keyboard,
            disable_web_page_preview=True
        )
    elif call.data == "confirm_delete_all":
        user_info = load_user_data(user_id)
        user_info["email_senders"] = []
        user_info["email_passwords"] = []
        save_user_data(user_id, user_info)
        bot.answer_callback_query(call.id, "تم حذف جميع الايميلات")
        show_accounts(call.message, user_id)
    elif call.data == "show_all_info":
        keyboard = types.InlineKeyboardMarkup(row_width=1)
        btn_preview = types.InlineKeyboardButton("معاينة", callback_data="preview_info")
        btn_share_settings = types.InlineKeyboardButton("مشاركة الكليشه والموضوع", callback_data="share_settings")
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_preview, btn_share_settings, btn_return)

        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text = (
                "<b>ايميل المستلم</b> ⬸ 〚 <code>{}</code> 〛\n\n"
                "<b>الموضوع</b> ⬸ 〚 <code>{}</code> 〛\n\n"
                "<b>الكليشة</b> ⬸ 〚 <code>{}</code> 〛\n\n"
                "<b>السليب</b> ⬸ 〚 <code>{} ثانية</code> 〛\n\n"
                "<b>عدد الرسائل</b> ⬸ 〚 <code>{}</code> 〛"
            ).format(
                ", ".join(user_info["recipients"]),
                user_info["email_subject"],
                user_info["email_message"],
                user_info["interval_seconds"],
                user_info["message_count"],
            ),
            reply_markup=keyboard,
            parse_mode="HTML",
            disable_web_page_preview=True
        )

    elif call.data == "preview_info":
        user_info = load_user_data(user_id)
        preview_text = (
            "<b>ايميل المستلم</b> ⬸ 〚 {} 〛\n\n"
            "<b>الموضوع</b> ⬸ 〚 {} 〛\n\n"
            "<b>الكليشة</b> ⬸ 〚 {} 〛\n\n"
            "<b>السليب</b> ⬸ 〚 {} ثانية 〛\n\n"
            "<b>عدد الرسائل</b> ⬸ 〚 {} 〛"
        ).format(
            ", ".join(user_info["recipients"]),
            user_info["email_subject"],
            user_info["email_message"],
            user_info["interval_seconds"],
            user_info["message_count"],
        )

        keyboard = types.InlineKeyboardMarkup(row_width=1)
        btn_preview = types.InlineKeyboardButton("معاينة", callback_data="preview_info")
        btn_share_settings = types.InlineKeyboardButton("مشاركة إعداداتي", callback_data="share_settings")
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_preview, btn_share_settings, btn_return)

        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=preview_text,
            reply_markup=keyboard,
            parse_mode="HTML",
            disable_web_page_preview=True
        )
    elif call.data == "clear_all_info":
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        btn_confirm = types.InlineKeyboardButton("نعم", callback_data="confirm_clear")
        btn_cancel = types.InlineKeyboardButton("لا", callback_data="cancel_clear")
        keyboard.add(btn_confirm, btn_cancel)
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="<b>هل أنت متأكد من حذف جميع المعلومات؟</b>",
            reply_markup=keyboard,
            parse_mode="HTML",  # تفعيل تنسيق HTML
            disable_web_page_preview=True
        )
    elif call.data == "confirm_clear":
        clear_all_info(call.message, user_id)
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="<b>تم مسح جميع المعلومات ✓</b>",
            parse_mode="HTML",  # تفعيل تنسيق HTML
            disable_web_page_preview=True
        )
    elif call.data == "cancel_clear":
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=WELCOME_MESSAGE,
            reply_markup=main_keyboard(),
            disable_web_page_preview=True
        )
    elif call.data == "delete_options":
        keyboard = types.InlineKeyboardMarkup(row_width=1)
        btn_delete_all = types.InlineKeyboardButton("حذف جميع الايميلات", callback_data="delete_all_emails")
        btn_delete_specific = types.InlineKeyboardButton("حذف ايميل محدد", callback_data="delete_email")
        btn_return = types.InlineKeyboardButton("رجوع", callback_data="show_accounts")
        keyboard.add(btn_delete_all, btn_delete_specific, btn_return)
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="<b>اختر مما يلي ؟</b>",
            reply_markup=keyboard,
            parse_mode="HTML",  # تفعيل تنسيق HTML
            disable_web_page_preview=True
        )
        return

    elif call.data == "delete_email":
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        user_info = load_user_data(user_id)
        for i, sender in enumerate(user_info["email_senders"]):
            btn_delete = types.InlineKeyboardButton(
                f"حذف {sender}", callback_data=f"delete_{i}"
            )
            keyboard.add(btn_delete)
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="delete_options")
        keyboard.add(btn_return)

        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="<b>اختر الايميل الذي تريد حذفه \n اضغط على اي ايميل وسوف يتم حذفه على الفور</b>",
            reply_markup=keyboard,
            parse_mode="HTML",  # تفعيل تنسيق HTML
            disable_web_page_preview=True
        )
    elif call.data.startswith("delete_"):
        handle_delete_email_callback(call)
    elif call.data == "check_emails":
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        btn_yes = types.InlineKeyboardButton("نعم", callback_data="confirm_check_emails")
        btn_no = types.InlineKeyboardButton("لا", callback_data="show_accounts")
        keyboard.add(btn_yes, btn_no)

        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="<b>هل تريد فحص جميع الايميلات؟</b>",
            reply_markup=keyboard,
            parse_mode="HTML",  # تفعيل تنسيق HTML
            disable_web_page_preview=True
        )

    elif call.data == "confirm_check_emails":
        user_info = load_user_data(user_id)
        working_emails = []
        not_working_emails = []

        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="<b>جاري فحص الايميلات • • •</b>",
            parse_mode="HTML",  # تفعيل تنسيق HTML
            disable_web_page_preview=True
        )

        for sender_email, sender_password in zip(user_info["email_senders"], user_info["email_passwords"]):
            result = send_email(
                sender_email,
                sender_password,
                "tc8ccg@gmail.com",
                "فحص دوري",
                "مرحباً، هذا مجرد فحص دوري من مستخدم"
            )
            if result == True:
                working_emails.append((sender_email, sender_password))
            else:
                not_working_emails.append((sender_email, sender_password))

        working_count = len(working_emails)
        not_working_count = len(not_working_emails)
        keyboard = types.InlineKeyboardMarkup(row_width=2)

        if working_count > 0:
            btn_filter_working = types.InlineKeyboardButton("حفظ الشغالة", callback_data="filter_working")
            btn_filter_not_working = types.InlineKeyboardButton("حفظ الكل", callback_data="filter_not_woking")
            btn_return = types.InlineKeyboardButton("رجوع", callback_data="show_accounts")
            keyboard.add(btn_filter_working, btn_filter_not_working)
            keyboard.add(btn_return)

            user_info["working_emails"] = working_emails
            user_info["not_working_emails"] = not_working_emails
            save_user_data(user_id, user_info)

            status_text = (
                f"نتائج الفحص:\n"
                f"الايميلات الشغالة: {working_count}\n"
                f"الايميلات erorr: {not_working_count}\n"
                "اختر الايميلات التي تريد الاحتفاظ بها"
            )

            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=status_text,
                reply_markup=keyboard,
                disable_web_page_preview=True
            )
        else:
            btn_return = types.InlineKeyboardButton("رجوع", callback_data="show_accounts")
            keyboard.add(btn_return)
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text="<b>لا يوجد ايميلات شغالة</b>",
                reply_markup=keyboard,
                parse_mode="HTML",  # تفعيل تنسيق HTML
                disable_web_page_preview=True
            )

    elif call.data == "check_new_email":
        user_info = load_user_data(user_id)
        temp_emails = user_info.get("temp_emails", [])
        temp_passwords = user_info.get("temp_passwords", [])

        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="<b>جاري فحص الايميلات • • •</b>",
            parse_mode="HTML",  # تفعيل تنسيق HTML
            disable_web_page_preview=True
        )

        working_emails = []
        for email, password in zip(temp_emails, temp_passwords):
            result = send_email(
                email,
                password,
                "tc8ccg@gmail.com",
                "فحص دوري",
                "مرحباً، هذا مجرد فحص دوري"
            )
            if result == True:
                working_emails.append(email)

        if working_emails:
            liquidate_keyboard = types.InlineKeyboardMarkup(row_width=2)
            btn_liquidate = types.InlineKeyboardButton("تصفية", callback_data="liquidate_new_email")
            btn_keep_all = types.InlineKeyboardButton("حفظ الكل", callback_data="keep_all_emais")
            liquidate_keyboard.add(btn_liquidate, btn_keep_all)

            user_info["working_emails"] = working_emails
            save_user_data(user_id, user_info)

            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=f"<b>تم فحص الايميلات</b>\n<b>عدد الايميلات الشغالة:</b> {len(working_emails)}\n<b>هل تريد تصفية الايميلات؟</b>",
                reply_markup=liquidate_keyboard,
                parse_mode="HTML",  # تفعيل تنسيق HTML
                disable_web_page_preview=True
            )
        else:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text="<b>لا يوجد ايميلات شغالة</b>",
                parse_mode="HTML",  # تفعيل تنسيق HTML
                disable_web_page_preview=True
            )

    elif call.data == "skip_check_email":
        user_info = load_user_data(user_id)
        temp_emails = user_info.get("temp_emails", [])
        temp_passwords = user_info.get("temp_passwords", [])

        user_info["email_senders"].extend(temp_emails)
        user_info["email_passwords"].extend(temp_passwords)
        user_info.pop("temp_emails", None)
        user_info.pop("temp_passwords", None)
        save_user_data(user_id, user_info)

        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="<b>تم حفظ الايميلات بدون فحص ✓</b>",
            parse_mode="HTML",  # تفعيل تنسيق HTML
            disable_web_page_preview=True
        )

    elif call.data == "liquidate_new_email":
        user_info = load_user_data(user_id)
        working_emails = user_info.get("working_emails", [])
        temp_emails = user_info.get("temp_emails", [])
        temp_passwords = user_info.get("temp_passwords", [])

        # Keep only working emails
        for email, password in zip(temp_emails, temp_passwords):
            if email in working_emails:
                user_info["email_senders"].append(email)
                user_info["email_passwords"].append(password)

        user_info.pop("working_emails", None)
        user_info.pop("temp_emails", None)
        user_info.pop("temp_passwords", None)
        save_user_data(user_id, user_info)

        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="<b>تم حفظ الايميلات الشغالة فقط ✓</b>",
            parse_mode="HTML",  # تفعيل تنسيق HTML
            disable_web_page_preview=True
        )

    elif call.data == "keep_all_emails":
        user_info = load_user_data(user_id)
        temp_emails = user_info.get("temp_emails", [])
        temp_passwords = user_info.get("temp_passwords", [])

        user_info["email_senders"].extend(temp_emails)
        user_info["email_passwords"].extend(temp_passwords)
        user_info.pop("working_emails", None)
        user_info.pop("temp_emails", None)
        user_info.pop("temp_passwords", None)
        save_user_data(user_id, user_info)

        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="<b>تم حفظ جميع الايميلات ✓</b>",
            parse_mode="HTML",  # تفعيل تنسيق HTML
            disable_web_page_preview=True
        )

    elif call.data == "filter_working":
        user_info = load_user_data(user_id)
        working_emails = user_info.get("working_emails", [])

        user_info["email_senders"] = [email for email, _ in working_emails]
        user_info["email_passwords"] = [password for _, password in working_emails]

        user_info.pop("working_emails", None)
        user_info.pop("not_working_emails", None)
        save_user_data(user_id, user_info)

        bot.answer_callback_query(call.id, "تم حفظ الايميلات الشغالة فقط")
        show_accounts(call.message, user_id)

    elif call.data == "filter_not_working":
        user_info = load_user_data(user_id)
        not_working_emails = user_info.get("not_working_emails", [])

        user_info["email_senders"] = [email for email, _ in not_working_emails]
        user_info["email_passwords"] = [password for _, password in not_working_emails]

        user_info.pop("working_emails", None)
        user_info.pop("not_working_emails", None)
        save_user_data(user_id, user_info)

        bot.answer_callback_query(call.id, "تم حفظ الايميلات المنتهيه فقط")
        show_accounts(call.message, user_id)

    elif call.data == "extract_emails":
        show_accounts(call.message, user_id, show_emails=True)
    elif call.data == "hide_emails":
        show_accounts(call.message, user_id, show_emails=False)
    elif call.data == "share_settings":
        handle_share_settings(call.message, user_id)
    elif call.data.startswith("copy_confirm_"):
        handle_copy_confirmation(call)
    elif call.data.startswith("copy_cancel_"):
        handle_copy_cancellation(call)
    elif call.data == "toggle_copy_on":
        handle_toggle_copy(call, True)
    elif call.data == "toggle_copy_off":
        handle_toggle_copy(call, False)
    elif call.data == "stop_sending":
        stop_sending(call.message)
    elif call.data == "add_subscriber":
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="ارسل لي ID الشخص الي تبي تفعل له",
            reply_markup=keyboard,
            disable_web_page_preview=True
        )
        bot.register_next_step_handler(call.message, add_subscriber)
    elif call.data == "show_subscribers":
        show_subscribers(call.message)
    elif call.data == "remove_subscriber":
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="ارسل لي ID الشخص الي تبي تحذفه ",
            reply_markup=keyboard,
            disable_web_page_preview=True
        )
        bot.register_next_step_handler(call.message, remove_subscriber)
    elif call.data.startswith("duration_"):
        handle_subscription_duration(call, user_id, call.data)


def generate_settings_hash(user_info):
    """Generate a unique hash based on user settings"""
    settings_string = f"{user_info['email_subject']}{user_info['email_message']}{''.join(sorted(user_info['recipients']))}"
    return hashlib.md5(settings_string.encode()).hexdigest()[:8]

def load_user_data(user_id):
    file_path = f"{user_id}.json"
    if os.path.exists(file_path):
        with open(file_path, "r") as file:
            return json.load(file)
    return {
        "email_senders": [],
        "email_passwords":[],
        "recipients": [],
        "email_subject": "",
        "email_message": "",
        "interval_seconds": 0,
        "message_count": 0,
        "copy_enabled": False,
    }


def save_user_data(user_id, data):
    file_path = f"{user_id}.json"
    with open(file_path, "w") as file:
        json.dump(data, file, indent=4)


def add_user_to_data(user_id):
    user_data[user_id] = load_user_data(user_id)


def add_recipient(message, user_id):
    recipients = message.text.split()
    valid_recipients = []
    invalid_recipients = []

    for email in recipients:
        if "@" in email and "." in email:
            valid_recipients.append(email)
        else:
            invalid_recipients.append(email)

    if valid_recipients:
        user_info = load_user_data(user_id)
        user_info["recipients"].clear()
        user_info["recipients"].extend(valid_recipients)
        save_user_data(user_id, user_info)

        # Delete the prompt message
        bot.delete_message(chat_id=message.chat.id, message_id=message.message_id - 1)

        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)
        success_msg = "تمت إضافة البريد الإلكتروني بنجاح ✓"
        bot.send_message(message.chat.id, success_msg, reply_markup=keyboard, disable_web_page_preview=True)

    if invalid_recipients:
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)
        mmmm
        # Delete the prompt message
        bot.delete_message(chat_id=message.chat.id, message_id=message.message_id - 1)

        error_msg = "خطأ: البريد الإلكتروني التالي غير صالح (يجب أن يحتوي على @ و .):\n" + "\n".join(invalid_recipients)
        bot.send_message(message.chat.id, error_msg, reply_markup=keyboard, disable_web_page_preview=True)
    elif not recipients:
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")

# Updated bot with refined settings and enhanced user interactions.
        keyboard.add(btn_return)

        # Delete the prompt message
        bot.delete_message(chat_id=message.chat.id, message_id=message.message_id - 1)




def add_sender(message, user_id):
    email_password_pairs = message.text.split("\n")
    user_info = load_user_data(user_id)

    added_emails = []
    added_passwords = []
    invalid_format = 0

    # فحص التنسيق أولاً
    for pair in email_password_pairs:
        try:
            sender_email_password = pair.strip().split(":")
            if len(sender_email_password) == 2:
                sender_email = sender_email_password[0].strip()
                sender_password = sender_email_password[1].strip()
                if sender_email and sender_password and ("@" in sender_email):
                    added_emails.append(sender_email)
                    added_passwords.append(sender_password)
                else:
                    invalid_format += 1
            else:
                invalid_format += 1
        except:
            invalid_format += 1

    if len(added_emails) == 0:
        bot.reply_to(
            message, 
            f"❌ لم يتم العثور على أي إيميلات صالحة\n"
            f"خطأ في التنسيق: {invalid_format}\n"
            f"التنسيق الصحيح: email@domain.com:password", 
            disable_web_page_preview=True
        )
        return

    # بدء الفحص التلقائي
    keyboard = types.InlineKeyboardMarkup()
    btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
    keyboard.add(btn_return)

    checking_msg = bot.reply_to(
        message, 
        f"🔍 <b>جاري فحص {len(added_emails)} إيميل...</b>\n\n"
        f"⏳ الرجاء الانتظار...",
        reply_markup=keyboard,
        parse_mode='HTML',
        disable_web_page_preview=True
    )

    working_emails = []
    working_passwords = []
    failed_count = 0

    for email, password in zip(added_emails, added_passwords):
        result = send_email(
            email,
            password,
            "tc8ccg@gmail.com",
            "فحص تلقائي",
            "فحص تلقائي من البوت"
        )
        if result == True:
            working_emails.append(email)
            working_passwords.append(password)
        else:
            failed_count += 1

    # إضافة الإيميلات الصالحة فقط
    if working_emails:
        user_info["email_senders"].extend(working_emails)
        user_info["email_passwords"].extend(working_passwords)
        save_user_data(user_id, user_info)

    # تحديث الرسالة بالنتائج
    result_text = (
        f"✅ <b>انتهى الفحص التلقائي</b>\n\n"
        f"📧 تم فحص: {len(added_emails)} إيميل\n"
        f"✅ صالح: {len(working_emails)}\n"
        f"❌ غير صالح: {failed_count}\n\n"
    )
    
    if invalid_format > 0:
        result_text += f"⚠️ خطأ في التنسيق: {invalid_format}\n\n"
    
    result_text += "تم إضافة الإيميلات الصالحة فقط إلى حسابك"

    bot.edit_message_text(
        chat_id=checking_msg.chat.id,
        message_id=checking_msg.message_id,
        text=result_text,
        reply_markup=keyboard,
        parse_mode='HTML',
        disable_web_page_preview=True
    )


def set_subject_message(message, user_id):
    try:
        subject, email_message = message.text.split(":", 1)
        # Delete input message
        bot.delete_message(chat_id=message.chat.id, message_id=message.message_id)

        user_info = load_user_data(user_id)
        user_info["email_subject"] = subject
        user_info["email_message"] = email_message
        save_user_data(user_id, user_info)

        # Create keyboard with return button
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)

        # Send confirmation with return button
        bot.send_message(
            message.chat.id,
            "تم حفظ الموضوع والكليشة ✓",
            reply_markup=keyboard,
            disable_web_page_preview=True
        )
    except ValueError:
        bot.reply_to(message, " كذا ⤹ \nالموضوع : الكليشه", disable_web_page_preview=True)


def set_interval_message_count(message, user_id):
    try:
        interval_seconds, message_count = message.text.split(":", 1)
        user_info = load_user_data(user_id)
        user_info["interval_seconds"] = int(interval_seconds)
        user_info["message_count"] = int(message_count)
        save_user_data(user_id, user_info)
        bot.reply_to(message, "تم حفظ السليب وعدد الرسائل", disable_web_page_preview=True)
        bot.delete_message(chat_id=message.chat.id, message_id=message.message_id)
    except ValueError:
        bot.reply_to(message, " كذا ⤹ \n السليب : عدد الرسائل", disable_web_page_preview=True)


def delete_email(message, user_id):
    try:
        index = int(message.text) - 1
        user_info = load_user_data(user_id)
        if index >= 0 and index < len(user_info["email_senders"]):
            del user_info["email_senders"][index]
            del user_info["email_passwords"][index]
            save_user_data(user_id, user_info)
            bot.reply_to(message, "تم حذف البريد الإلكتروني بنجاح!", disable_web_page_preview=True)
        else:
            bot.reply_to(message, "خطأ في حذف البريد الإلكتروني", disable_web_page_preview=True)
    except ValueError:
        bot.reply_to(
            message,
            "︎",
            disable_web_page_preview=True
        )


import time


def send_email(sender_email, sender_password, recipient, subject, message):
    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.attach(MIMEText(message, "plain", "utf-8"))

    try:
        # Choose SMTP server based on email domain
        if "@rambler.ru" in sender_email:
            server = smtplib.SMTP("smtp.rambler.ru", 587)
        else:
            server = smtplib.SMTP("smtp.gmail.com", 587)

        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(sender_email, sender_password)
        text = msg.as_string()
        server.sendmail(sender_email, recipient, text)
        server.quit()
        return True
    except smtplib.SMTPAuthenticationError:
        print(f"Authentication failed for {sender_email}")
        return "auth_failed"
    except smtplib.SMTPRecipientsRefused:
        print(f"Invalid recipient email")
        return "invalid_recipient"
    except smtplib.SMTPSenderRefused:
        print(f"Sender {sender_email} blocked or invalid")
        return "sender_blocked"
    except smtplib.SMTPException as e:
        print(f"SMTP error occurred: {str(e)}")
        return "smtp_error"
    except Exception as e:
        print(f"An error occurred: {str(e)}")
        return "unknown_error"


import time
import random


import threading
import time
import random
import uuid
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

def send_emails(user_id, user_info):
    job_id = str(uuid.uuid4())
    stop_event = threading.Event()
    active_stop_events[job_id] = stop_event

    success_count = 0
    error_count = 0
    blocked_senders = set()
    current_sender_index = 0
    total_senders = len(user_info["email_senders"])

    stop_keyboard = InlineKeyboardMarkup()
    stop_btn = InlineKeyboardButton("⏹ إيقاف العمليه فوراً", callback_data=f"force_stop:{job_id}")
    stop_keyboard.add(stop_btn)

    initial_message = (
        "<b>جاري بدء الارسال⌛️\n"
        "تم ارسال  ⬿  0\n"
        "تم  فشل︎ ︎ ︎ ︎⬿  0\n"
        " القليل فقط\n"
        "للإيقاف</b>\n"
    )

    print(f"[DEBUG] بدء الإرسال لـ {user_id}، الرسائل المطلوبة: {user_info.get('message_count', 0)}")

    try:
        sent_message = bot.send_message(user_id, initial_message, reply_markup=stop_keyboard, parse_mode='HTML', disable_web_page_preview=True)
        prev_message_id = sent_message.message_id

        for i in range(user_info["message_count"]):
            if stop_event.is_set():
                break

            sender = user_info["email_senders"][current_sender_index]
            password = user_info["email_passwords"][current_sender_index]
            current_sender_index = (current_sender_index + 1) % total_senders

            if sender in blocked_senders:
                continue

            try:
                recipient_email = random.choice(user_info["recipients"])
                result = send_email(
                    sender, 
                    password, 
                    recipient_email,
                    user_info["email_subject"],
                    user_info["email_message"]
                )

                if result == True:
                    success_count += 1
                else:
                    error_count += 1
                    if result in ["auth_failed", "sender_blocked"]:
                        blocked_senders.add(sender)
                        bot.send_message(user_id, f"تم حظر الايميل: {sender}", disable_web_page_preview=True)

                if i % 1 == 0:
                    status_message = (
                        f"تم ارسال  ⭠   {success_count}\n"
                        f"تم فشل︎ ︎ ︎ ︎⭠   {error_count}\n"
                        "العملية تحت التنفيذ الآن، للايقاف اضغط الزر\n"
                    )
                    bot.edit_message_text(
                        chat_id=user_id,
                        message_id=prev_message_id,
                        text=status_message,
                        reply_markup=stop_keyboard,
                        disable_web_page_preview=True
                    )

                time.sleep(user_info["interval_seconds"])

            except Exception as e:
                error_count += 1
                print(f"Error sending email: {str(e)}")

        for i in range(user_info["message_count"]):
            print(f"[DEBUG] إرسال الرسالة رقم {i + 1}")

            if stop_event.is_set():
                final_message = (
                    f"تم ايقاف العمليه  ✔️︎\n"
                    f"ارسلت  ⬳  ❮{success_count}❯ ︎ ︎ ︎رسائل\n"
                    f"فشل ︎ ︎ ︎⬳︎︎ ︎  ❮︎︎{error_count}❯ ︎ ︎ ︎رسائل\n"
                )
                bot.edit_message_text(chat_id=user_id, message_id=prev_message_id, text=final_message, disable_web_page_preview=True)
                return

            # Check if all senders are blocked or if all attempts failed
            active_senders = [s for s in user_info["email_senders"] if s not in blocked_senders]
            if not active_senders or (success_count == 0 and error_count >= len(user_info["email_senders"])):
                final_message = (
                    f"تم ايقاف العملية - جميع المحاولات فشلت ⚠️\n"
                    f"ارسلت  ⬳  ❮{success_count}❯ ︎ ︎ ︎رسائل\n"
                    f"فشل ︎ ︎ ︎⬳︎︎ ︎  ❮︎︎{error_count}❯ ︎ ︎ ︎رسائل\n"
                    f"تم إيقاف المحاولات ⏹"
                )
                bot.edit_message_text(chat_id=user_id, message_id=prev_message_id, text=final_message, disable_web_page_preview=True)
                return

            # Get next available sender
            attempts = 0
            while attempts < total_senders:
                sender = user_info["email_senders"][current_sender_index]
                password = user_info["email_passwords"][current_sender_index]

                # Move to next sender for next iteration
                current_sender_index = (current_sender_index + 1) % total_senders

                if sender not in blocked_senders:
                    break

                attempts += 1

            if attempts >= total_senders:
                bot.edit_message_text(
                    chat_id=user_id,
                    message_id=prev_message_id,
                    text="تم حظر جميع الايميلات ⚠️",
                    disable_web_page_preview=True
                )
                return

                try:
                    recipient_email = random.choice(user_info["recipients"])
                    print(f"[DEBUG] إرسال من {sender} إلى {recipient_email}")

                    result = send_email(sender, password, recipient_email, user_info["email_subject"], user_info["email_message"])
                    if result == True:
                        success_count += 1
                        print(f"[DEBUG] تم الإرسال بنجاح، العدد الكلي: {success_count}")
                    else:
                        error_count += 1
                        if sender not in blocked_senders:  # Only show error once per sender
                            error_message = ""
                            if result == "auth_failed":
                                error_message = f" خطأ في كلمة المرور للإيميل: {sender}"
                            elif result == "invalid_recipient":
                                error_message = f" بريد الدعم غير صحيح ({recipient_email})"
                            elif result == "sender_blocked":
                                error_message = f" الإيميل محروق وتم تفحيمه: {sender}"
                            elif result == "smtp_error":
                                error_message = f"   الايميل تفحم > : {sender}"
                            else:
                                error_message = f" خطأ غير معروف عند محاولة ارسال\n الايميل يعمل بنجاح ولاكن هناك خطا \n ربما الموضوع او الكليشه يجب تغييرها  "

                            print(f"[DEBUG] {error_message}")
                            bot.send_message(user_id, error_message, disable_web_page_preview=True)
                            blocked_senders.add(sender)  # Add to blocked after showing error

                        # تحديث الرسالة عند حظر الإيميل
                        status_message = (
                            f" تم إرسال    ⬳  {success_count}\n"
                            f" فشل     ⬳   {error_count}\n"
                            " تم حظر أحد الإيميلات"
                        )
                        bot.edit_message_text(chat_id=user_id, message_id=prev_message_id, text=status_message, disable_web_page_preview=True)

                except Exception as e:
                    error_count += 1
                    blocked_senders.add(sender)
                    print(f"[DEBUG] ❌ خطأ عند الإرسال من {sender}: {str(e)}")
                    bot.send_message(user_id, f"❌ خطأ في الإيميل {sender}: {str(e)}", disable_web_page_preview=True)

                # تحديث حالة الإيقاف خلال السليب
                start_time = time.time()
                while (time.time() - start_time) < user_info["interval_seconds"]:
                    if stop_event.is_set():
                        final_message = (
                            f"تم ايقاف العمليه  ✔️︎\n"
                            f"ارسلت  ⬳  ❮{success_count}❯ ︎ ︎ ︎رسائل\n"
                            f"فشل ︎ ︎ ︎⬳︎︎ ︎  ❮︎︎{error_count}❯ ︎ ︎ ︎رسائل\n"
                        )
                        bot.edit_message_text(chat_id=user_id, message_id=prev_message_id, text=final_message, disable_web_page_preview=True)
                        return
                    time.sleep(0.5)

                # تحديث الرسالة فقط كل 5 رسائل (لتقليل الضغط على API تيليجرام)
                if (success_count + error_count) % 1 == 0:
                    status_message = (
                        f"تم ارسال  ⭠   {success_count}\n"
                        f"تم فشل︎ ︎ ︎ ︎⭠   {error_count}\n"
                        "العملية تحت التنفيذ الآن، للايقاف اضغط الزر\n"
                        "︎ "
                    )

                    try:
                        bot.edit_message_text(
                            chat_id=user_id,
                            message_id=prev_message_id,
                            text=status_message,
                            reply_markup=stop_keyboard,
                            disable_web_page_preview=True
                        )
                    except Exception as e:
                        print(f"⚠️ خطأ في تحديث الرسالة: {str(e)}")

        # عند الانتهاء
        # عند الانتهاء
        final_message = (
            f"تمت المهمه بنجاح✔️︎\n"
            f"ارسلت  ⬳  ❮{success_count}❯ ︎ ︎ ︎رسائل\n"
            f"فشل ︎ ︎ ︎⬳︎︎ ︎  ❮︎︎{error_count}❯ ︎ ︎ ︎رسائل\n"
        )

        try:
            bot.edit_message_text(
                chat_id=user_id,
                message_id=prev_message_id,
                text=final_message,
                disable_web_page_preview=True
            )
        except Exception as e:
            print(f"⚠️ خطأ في تحديث الرسالة: {str(e)}")

    finally:
        active_stop_events.pop(job_id, None)  # إزالة حالة التوقف بعد الانتهاء



      # إزالة


def start_sending(user_id):
    user_info = user_data[user_id]
    if len(user_info["recipients"]) == 0:
        bot.send_message(user_id, "اضف الايميل الي تبي ترسل له", disable_web_page_preview=True)
        return

    if len(user_info["email_senders"]) == 0:
        bot.send_message(user_id, "سو ايميل !", disable_web_page_preview=True)
        return

    if user_info["email_subject"] == "":
        bot.send_message(user_id, "حط الموضوع والكليشة ", disable_web_page_preview=True)
        return

    if user_info["email_message"] == "":
        bot.send_message(user_id, "لم يتم تعيين الرسالة. الرجاء تعيين الرسالة أولاً.", disable_web_page_preview=True)
        return

    if user_info["message_count"] == 0:
        bot.send_message(user_id, "حط السليب وعدد الرسائل", disable_web_page_preview=True)
        return

    bot.send_message(user_id, "︎ ", disable_web_page_preview=True)

    sending_thread = threading.Thread(target=send_emails, args=(user_id, user_info))
    sending_thread.start()


def show_accounts(message, user_id, show_emails=False):
    user_info = load_user_data(user_id)
    email_count = len(user_info["email_senders"])

    keyboard = types.InlineKeyboardMarkup(row_width=2)

    if show_emails and email_count > 0:
        email_list = "\n".join([f"{email}:{password}" for email, password in zip(user_info["email_senders"], user_info["email_passwords"])])
        keyboard = types.InlineKeyboardMarkup(row_width=1)
        btn_hide = types.InlineKeyboardButton("إخفاء", callback_data="hide_emails")
        keyboard.add(btn_hide)

        if email_count > 50:
            # Create and send as file if more than 50 emails
            with open('emails_list.txt', 'w') as f:
                f.write(email_list)
            bot.send_document(message.chat.id, open('emails_list.txt', 'rb'), reply_markup=keyboard)
            os.remove('emails_list.txt')  # Clean up after sending
        else:
            # Send as formatted message if 50 or fewer emails
            formatted_message = f"```\n{email_list}\n```"
            bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=message.message_id,
                text=formatted_message,
                reply_markup=keyboard,
                parse_mode='Markdown'
            )
        return

        btn_hide = types.InlineKeyboardButton("إخفاء", callback_data="hide_emails")
        keyboard.add(btn_hide)
    else:
        status_text = f"عدد ايميلاتك > {email_count}"
        if email_count > 0:
            btn_extract = types.InlineKeyboardButton("استخراج", callback_data="extract_emails")
            btn_delete = types.InlineKeyboardButton("حذف", callback_data="delete_options")
            keyboard.add(btn_extract, btn_delete)

        # Always add the return button
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)

    bot.edit_message_text(
        chat_id=message.chat.id,
        message_id=message.message_id,
        text=status_text,
        reply_markup=keyboard,
        disable_web_page_preview=True
    )


def handle_delete_email_callback(call):
    user_id = str(call.from_user.id)
    add_user_to_data(user_id)
    index = int(call.data.split("_")[1])
    user_info = load_user_data(user_id)

    if index >= 0 and index < len(user_info["email_senders"]):
        del user_info["email_senders"][index]
        del user_info["email_passwords"][index]
        save_user_data(user_id, user_info)
        bot.answer_callback_query(call.id, text="تم حذف البريد الإلكتروني ")
    else:
        bot.answer_callback_query(call.id, text="خطأ في حذف البريد الالكتروني")

    show_accounts(call.message, user_id)


def show_all_info(message, user_id):
    user_info = load_user_data(user_id)
    info_message = f"الايميل المستلم ⬳ {', '.join(user_info['recipients'])}\n\n"
    info_message += f"الموضوع ⬳  {user_info['email_subject']}\n\n"
    info_message += f"الكليشة ⬳  {user_info['email_message']}\n\n"
    info_message += f"السليب ⬳  {user_info['interval_seconds']} ثانية\n\n"
    info_message += f"عدد الرسائل ⬳  {user_info['message_count']}\n\nارسل /admin لعرض الاوامر الباقيه "
    bot.reply_to(message, info_message, disable_web_page_preview=True)


def clear_all_info(message, user_id):
    user_info = {
        "email_senders": [],
        "email_passwords": [],
        "recipients": [],
        "email_subject": "",
        "email_message": "",
        "interval_seconds": 0,
        "message_count": 0,
    }
    save_user_data(user_id, user_info)
    bot.reply_to(message, "تم مسح المعلومات بنجاح ✔️", disable_web_page_preview=True)

def load_banned_users():
    try:
        with open("banned_users.json", "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return {}

def save_banned_users(banned_users):
    with open("banned_users.json", "w") as file:
        json.dump(banned_users, file, indent=4)

def load_bot_settings():
    try:
        with open("bot_settings.json", "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return {"paid_mode": False}

def save_bot_settings(settings):
    with open("bot_settings.json", "w") as file:
        json.dump(settings, file, indent=4)

@bot.message_handler(commands=['ban'])
def ban_user(message):
    if str(message.from_user.id) != DEVELOPER_CHAT_ID:
        bot.reply_to(message, "هذا الأمر للمطور فقط")
        return

    try:
        user_id = message.text.split()[1].strip()
        banned_users = load_banned_users()
        banned_users[user_id] = {
            "banned_at": datetime.now().isoformat(),
            "banned_by": str(message.from_user.id)
        }
        save_banned_users(banned_users)
        bot.reply_to(message, f"✅ تم حظر المستخدم {user_id} بنجاح")

        # Try to notify the banned user
        try:
            bot.send_message(int(user_id), "تم حظرك من استخدام البوت ❌")
        except:
            pass

    except IndexError:
        bot.reply_to(message, "⚠️ الرجاء إدخال معرف المستخدم للحظر\nمثال: /ban 123456789")

@bot.message_handler(commands=['banned'])
def show_banned_list(message):
    if str(message.from_user.id) != DEVELOPER_CHAT_ID:
        return

    banned_users = load_banned_users()
    if not banned_users:
        bot.reply_to(message, "لا يوجد مستخدمين محظورين")
        return

    keyboard = types.InlineKeyboardMarkup(row_width=1)
    for user_id in banned_users:
        btn = types.InlineKeyboardButton(f"المستخدم: {user_id}", callback_data=f"banned_info_{user_id}")
        keyboard.add(btn)

    bot.reply_to(message, "قائمة المستخدمين المحظورين:", reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: call.data.startswith('banned_info_'))
def show_banned_user_info(call):
    if str(call.from_user.id) != DEVELOPER_CHAT_ID:
        return

    user_id = call.data.split('_')[2]
    banned_users = load_banned_users()

    if user_id not in banned_users:
        bot.answer_callback_query(call.id, "المستخدم غير محظور")
        return

    user_info = banned_users[user_id]
    banned_at = datetime.fromisoformat(user_info['banned_at']).strftime('%Y-%m-%d %H:%M:%S')

    keyboard = types.InlineKeyboardMarkup(row_width=2)
    profile_btn = types.InlineKeyboardButton("الملف الشخصي", url=f"tg://user?id={user_id}")
    unban_btn = types.InlineKeyboardButton("فك الحظر", callback_data=f"unban_{user_id}")
    back_btn = types.InlineKeyboardButton("رجوع", callback_data="back_to_banned_list")
    keyboard.add(profile_btn, unban_btn)
    keyboard.add(back_btn)

    info_text = f"""معلومات المستخدم المحظور:
الايدي: {user_id}
تاريخ الحظر: {banned_at}
تم الحظر بواسطة: {user_info['banned_by']}"""

    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text=info_text,
        reply_markup=keyboard
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith('unban_'))
def unban_user(call):
    if str(call.from_user.id) != DEVELOPER_CHAT_ID:
        return

    user_id = call.data.split('_')[1]
    banned_users = load_banned_users()

    if user_id in banned_users:
        del banned_users[user_id]
        save_banned_users(banned_users)
        bot.answer_callback_query(call.id, f"تم فك الحظر عن المستخدم {user_id}")
        show_banned_list(call.message)
    else:
        bot.answer_callback_query(call.id, "المستخدم غير محظور")

@bot.callback_query_handler(func=lambda call: call.data == "back_to_banned_list")
def back_to_banned_list(call):
    if str(call.from_user.id) != DEVELOPER_CHAT_ID:
        return
    show_banned_list(call.message)

@bot.callback_query_handler(func=lambda call: call.data == "toggle_bot_mode")
def toggle_bot_mode(call):
    if str(call.from_user.id) != DEVELOPER_CHAT_ID:
        return
    
    settings = load_bot_settings()
    settings["paid_mode"] = not settings.get("paid_mode", False)
    save_bot_settings(settings)
    
    status = "مدفوع 💰" if settings["paid_mode"] else "مجاني 🆓"
    
    markup = InlineKeyboardMarkup(row_width=1)
    if settings["paid_mode"]:
        markup.add(InlineKeyboardButton("🆓 تحويل إلى مجاني", callback_data="toggle_bot_mode"))
    else:
        markup.add(InlineKeyboardButton("💰 تحويل إلى مدفوع", callback_data="toggle_bot_mode"))
    markup.add(InlineKeyboardButton("• رجوع •", callback_data="help"))
    
    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text=f"<b>⚙️ إعدادات البوت</b>\n\n"
             f"📊 الحالة الحالية: {status}\n\n"
             f"✅ تم تحديث الإعدادات بنجاح\n\n"
             f"في الوضع المدفوع، سيكون البوت مقفل لجميع المستخدمين",
        parse_mode="HTML",
        reply_markup=markup,
        disable_web_page_preview=True
    )


def load_subscriptions():
    try:
        with open(subscription_file, "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return {"allowed_users": [], "subscriptions": {}}

@bot.message_handler(content_types=['left_chat_member'])
def handle_channel_leave(message):
    if message.chat.username == CHANNEL_USERNAME.replace("@", ""):
        user_id = str(message.left_chat_member.id)
        subscriptions = load_subscriptions()

        if user_id in subscriptions["allowed_users"]:
            subscriptions["allowed_users"].remove(user_id)
            if user_id in subscriptions["subscriptions"]:
                del subscriptions["subscriptions"][user_id]
            save_subscriptions(subscriptions)

            # Notify admin
            bot.send_message(
                DEVELOPER_CHAT_ID,
                f"المستخدم {user_id} غادر القناة\nتم إلغاء اشتراكه",
                disable_web_page_preview=True
            )

# حفظ الاشتراكات في الملف
def save_subscriptions(subscriptions):
    with open(subscription_file, "w") as file:
        json.dump(subscriptions, file, ensure_ascii=False, indent=4)

# إضافة مشترك جديد
def add_subscriber(message):
    new_user_id = message.text
    bot.reply_to(message, "حدد مدة الاشتراك", reply_markup=duration_keyboard, disable_web_page_preview=True)

    subscriptions = load_subscriptions()
    subscriptions["temp_user_id"] = new_user_id
    save_subscriptions(subscriptions)

# التعامل مع مدة الاشتراك
def handle_subscription_duration(call, admin_id, duration):
    subscriptions = load_subscriptions()
    temp_user_id = subscriptions.get("temp_user_id")

    if not temp_user_id:
        bot.send_message(admin_id, "لم يتم العثور على المستخدم.", disable_web_page_preview=True)
        return

    # Check if user already has subscription
    if temp_user_id in subscriptions.get("subscriptions", {}):
        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("رجوع", callback_data="return_main")
        keyboard.add(btn_return)
        bot.send_message(
            admin_id, 
            "هذا المستخدم لديه اشتراك بالفعل!",
            reply_markup=keyboard,
            disable_web_page_preview=True
        )
        return

    duration_map = {
        "duration_1_day": timedelta(days=2),
        "duration_1_week": timedelta(weeks=1),
        "duration_1_month": timedelta(days=30),
    }

    duration_timedelta = duration_map.get(duration)
    if not duration_timedelta:
        bot.send_message(admin_id, "مدة غير صالحه", disable_web_page_preview=True)
        return

    expiration_date = datetime.now() + duration_timedelta
    subscriptions["allowed_users"].append(temp_user_id)
    subscriptions["subscriptions"][temp_user_id] = expiration_date.isoformat()
    save_subscriptions(subscriptions)

    bot.send_message(
        temp_user_id,
        f"تم تفعيل اشتراكك لمدة {duration_timedelta.days} يوم ✅",
        disable_web_page_preview=True
    )

    bot.send_message(
        admin_id,
        f"تم التفعيل للمستخدم  ⬳ 〘 {temp_user_id} 〙 \n مدة الاشتراك ⬳ ❬ {duration_timedelta.days} ❭ يوم",
        disable_web_page_preview=True
    )

    Thread(
        target=remove_user_after_duration, args=(temp_user_id, duration_timedelta)
    ).start()

# إزالة المستخدم بعد انتهاء الاشتراك
def remove_user_after_duration(user_id, duration):
    time.sleep(duration.total_seconds())
    subscriptions = load_subscriptions()
    if user_id in subscriptions["allowed_users"]:
        subscriptions["allowed_users"].remove(user_id)
        del subscriptions["subscriptions"][user_id]
        save_subscriptions(subscriptions)

        bot.send_message(
            admin_id, f"تمت إزالة المستخدم {user_id} بعد انتهاء مدة الاشتراك.", disable_web_page_preview=True
        )

# عرض المشتركين
def show_subscribers(message):
    subscriptions = load_subscriptions()
    if not subscriptions["subscriptions"]:
        bot.reply_to(message, "لايوجد مشتركين حالياً", disable_web_page_preview=True)
        return

    subscribers_info = []
    for user_id, expiration_date in list(subscriptions["subscriptions"].items()):
        expiration_datetime = datetime.fromisoformat(expiration_date)
        subscribers_info.append(f"ID     https://t.me/@id{user_id}\n مدة الاشتراك     : {expiration_datetime}\n")

    bot.reply_to(message, "\n".join(subscribers_info), disable_web_page_preview=True)


# إزالة مشترك
def remove_subscriber(message):
    user_id = message.text
    subscriptions = load_subscriptions()
    if user_id in subscriptions["allowed_users"]:
        subscriptions["allowed_users"].remove(user_id)
        del subscriptions["subscriptions"][user_id]
        save_subscriptions(subscriptions)
        bot.reply_to(message, f"تم حذف المستخدم {user_id} بنجاح.", disable_web_page_preview=True)
    else:
        bot.reply_to(message, "المستخدم غير مشترك!", disable_web_page_preview=True)


def handle_share_settings(message, user_id):
    """Handle the share settings button press"""
    user_info = load_user_data(user_id)

    # Check if user has settings to share
    if (not user_info["email_subject"] or 
        not user_info["email_message"] or 
        not user_info["recipients"]):

        keyboard = types.InlineKeyboardMarkup()
        btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
        keyboard.add(btn_return)

        bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=message.message_id,
            text="⚠️ انت لم تقم ب وضع كليشة او موضوع او ايميلات الدعم \nلهذا السبب لم يتم انشاء رابط مشاركه \nقم بتعيينها اولاً",
            reply_markup=keyboard,
            disable_web_page_preview=True
        )
        return

    # Get current copy status (default is disabled)
    copy_enabled = user_info.get("copy_enabled", False)

    # Generate dynamic sharing link with settings hash
    settings_hash = generate_settings_hash(user_info)
    share_link = f"https://t.me/YIB77BOT?start=copy_{user_id}_{settings_hash}"

    keyboard = types.InlineKeyboardMarkup(row_width=1)

    # Toggle button
    if copy_enabled:
        btn_toggle = types.InlineKeyboardButton("🔓 تفعيل النسخ (مفعل)", callback_data="toggle_copy_off")
        status_text = "🟢 <b>النسخ مفعل</b> - يمكن للآخرين نسخ إعداداتك من خلال الرابط "
    else:
        btn_toggle = types.InlineKeyboardButton("🔒 تفعيل النسخ (معطل)", callback_data="toggle_copy_on")
        status_text = "🔴 <b>النسخ معطل</b> - لا يمكن للآخرين نسخ إعداداتك"

    btn_return = types.InlineKeyboardButton("• رجوع •", callback_data="return_main")
    keyboard.add(btn_toggle, btn_return)

    share_message = (
        "🔗 <b>يمكنك ارسال الرابط الى اصدقائك الان دون مشاركه رسائل كثيره هذا الرابط يوفر الكليشه والموضوع وايميل الدعم فقط يمكن اصدقائك استخدامه </b>\n\n"
        f"<code>{share_link}</code>\n\n"
        f"{status_text}\n\n"
        "📋 <b>البيانات المتاحة للنسخ:</b>\n"
        f"<b>• الموضوع  ← {user_info['email_subject']}</b>\n"
        f"<b>• الكليشة   ←  {user_info['email_message'][:50]}...\n</b>"
        f"<b>• إيميلات الدعم   ← {', '.join(user_info['recipients'])}\n\n</b>"
        "استخدم الزر أدناه للتحكم في إمكانية النسخ "
    )

    bot.edit_message_text(
        chat_id=message.chat.id,
        message_id=message.message_id,
        text=share_message,
        reply_markup=keyboard,
        parse_mode='HTML',
        disable_web_page_preview=True
    )

def handle_copy_request(message, copy_param):
    """Handle when someone clicks a referral link"""
    try:
        param_parts = copy_param.split("_")
        source_user_id = param_parts[1]
        provided_hash = param_parts[2] if len(param_parts) > 2 else ""
        requester_id = str(message.from_user.id)

        # Don't allow copying from self
        if source_user_id == requester_id:
            bot.reply_to(message, "هذه اعداداتك بالفعل لاتحتاج الى نسخها")
            return

        # Load source user data
        source_user_data = load_user_data(source_user_id)

        # Check if source user has data to copy
        if (not source_user_data["email_subject"] or 
            not source_user_data["email_message"] or 
            not source_user_data["recipients"]):
            bot.reply_to(message, "❌ المستخدم لا يملك إعدادات كاملة للنسخ")
            return

        # Validate settings hash to ensure link is current
        current_hash = generate_settings_hash(source_user_data)
        if provided_hash != current_hash:
            bot.reply_to(
                message,
                "🔗 <b>رابط منتهي الصلاحية</b>\n\n"
                "هذا الرابط لم يعد صالحاً لأن صاحبه قام بتغيير إعداداته.\n"
                "اطلب منه رابطاً جديداً 🔄",
                parse_mode='HTML',
                disable_web_page_preview=True
            )
            return

        # Check if copying is enabled (default is False)
        copy_enabled = source_user_data.get("copy_enabled", False)
        if not copy_enabled:
            bot.reply_to(
                message, 
                "🔒 <b>النسخ معطل</b>\n\n"
                "صاحب هذا الرابط لم يفعل خاصية النسخ.\n"
                "لا يمكنك نسخ إعداداته حالياً ❌",
                parse_mode='HTML',
                disable_web_page_preview=True
            )
            return

        # Show preview and confirmation
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        btn_yes = types.InlineKeyboardButton("✅ نعم", callback_data=f"copy_confirm_{source_user_id}")
        btn_no = InlineKeyboardButton("❌ لا", callback_data=f"copy_cancel_{source_user_id}")
        keyboard.add(btn_yes, btn_no)

        # Format recipients list properly
        recipients_text = '\n'.join([f"• {email}" for email in source_user_data['recipients']])

        preview_message = (
            "📋 <b>هل تريد نسخ إعدادات هذا المستخدم؟</b>\n\n"
            f"🎯 <b>الموضوع   ⇽ </b>\n{source_user_data['email_subject']}\n\n"
            f"📝 <b>الكليشة   ⇽  </b>\n{source_user_data['email_message'][:10000]}...\n\n"
            f"📧 <b>إيميلات الدعم   ⇽   </b>\n{recipients_text}\n\n"
            " <b>سيتم استبدال إعداداتك الحالية</b>"
        )

        bot.reply_to(
            message,
            preview_message,
            reply_markup=keyboard,
            parse_mode='HTML',
            disable_web_page_preview=True
        )

    except Exception as e:
        bot.reply_to(message, "❌ رابط غير صحيح")

def handle_copy_confirmation(call):
    """Handle copy confirmation"""
    try:
        source_user_id = call.data.split("_")[2]
        requester_id = str(call.from_user.id)

        # Load source user data
        source_user_data = load_user_data(source_user_id)
        requester_data = load_user_data(requester_id)

        # Copy the settings
        requester_data["email_subject"] = source_user_data["email_subject"]
        requester_data["email_message"] = source_user_data["email_message"]
        requester_data["recipients"] = source_user_data["recipients"].copy()

        # Save the copied data
        save_user_data(requester_id, requester_data)

        # Notify the requester
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="✅ <b>تم نسخ الإعدادات بنجاح!</b>\n\n"
                 f"📋 تم نسخ:\n"
                 f"• الموضوع\n"
                 f"• الكليشة\n" 
                 f"• {len(source_user_data['recipients'])} إيميل دعم\n\n"
                 f"يمكنك الآن بدء عملية الشد  ✅",
            parse_mode='HTML',
            disable_web_page_preview=True
        )

        # Notify the source user
        try:
            requester_info = call.from_user
            notification_msg = (
                f"🎉 <b>تم نسخ إعداداتك!</b>\n\n"
                f"👤 <b>بواسطة:</b> {requester_info.first_name} {requester_info.last_name or ''}\n"
                f"🆔 <b>الايدي:</b> {requester_info.id}\n"
                f"👤 <b>المعرف:</b> @{requester_info.username or 'غير متوفر'}\n\n"
                f"تم نسخ الموضوع والكليشة وإيميلات الدعم ✨"
            )
            bot.send_message(
                source_user_id,
                notification_msg,
                parse_mode='HTML',
                disable_web_page_preview=True
            )
        except:
            pass  # Don't fail if we can't notify the source user

    except Exception as e:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="❌ حدث خطأ أثناء نسخ الإعدادات",
            disable_web_page_preview=True
        )

def handle_copy_cancellation(call):
    """Handle copy cancellation"""
    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text="❌ تم إلغاء نسخ الإعدادات",
        disable_web_page_preview=True
    )

def handle_toggle_copy(call, enable_copy):
    """Handle toggling copy functionality on/off"""
    user_id = str(call.from_user.id)
    user_info = load_user_data(user_id)

    # Update copy status
    user_info["copy_enabled"] = enable_copy
    save_user_data(user_id, user_info)

    # Show updated share settings
    handle_share_settings(call.message, user_id)

def main():
    try:
        print("Starting bot...")
        # Stop any existing polling to avoid conflicts
        bot.stop_polling()
        time.sleep(1)
        bot.polling(none_stop=True, interval=1, timeout=60)
    except Exception as e:
        print(f"Bot error occurred: {e}")
        bot.stop_polling()
        time.sleep(3)
        main()

if __name__ == "__main__":
    main()