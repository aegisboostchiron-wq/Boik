#!/usr/bin/env python3
# Stars & Premium Shop Bot
# by Night_Exciting

import telebot
from telebot import types
import time
import random
import sqlite3
import json
import os
from datetime import datetime
from flask import Flask, request

BOT_TOKEN = "8250561053:AAFRebjYyJt7ghWCdOBtB83TcA0XFLjUErE"
ADMIN_PASSWORD = "fjekkcUfixma9737qozXUAJFNA"

bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)

# ========== КОНФИГ ==========
CONFIG_FILE = "config.json"
awaiting_price = {}

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    return {
        "card_number": "2202208183140145",
        "bank": "Сбер",
        "admin_ids": [],
        "photos": {
            "welcome": None,
            "stars_menu": None,
            "premium_menu": None,
            "order_confirm": None,
            "thank_you": None
        },
        "stars_prices": {
            50: 72,
            100: 150,
            150: 230,
            250: 310,
            500: 720,
            1000: 1400,
            2500: 3500
        },
        "premium_prices": {
            "1": 150,
            "3": 400,
            "6": 750,
            "12": 1400
        }
    }

def save_config(config):
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)

config = load_config()

def get_stars_prices():
    return config.get("stars_prices", {})

def get_premium_prices():
    return config.get("premium_prices", {})

def init_db():
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS orders
                 (order_id TEXT PRIMARY KEY, user_id INTEGER, amount TEXT, product TEXT, 
                  status TEXT, created_at TEXT, screenshot TEXT)''')
    conn.commit()
    conn.close()

def save_order(user_id, amount, product):
    order_id = f"ORD{user_id}{int(time.time())}{random.randint(10,99)}"
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    c.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?)",
              (order_id, user_id, amount, product, 'pending', datetime.now().isoformat(), ''))
    conn.commit()
    conn.close()
    return order_id

def update_order_screenshot(order_id, screenshot):
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    c.execute("UPDATE orders SET screenshot = ? WHERE order_id = ?", (screenshot, order_id))
    conn.commit()
    conn.close()

def get_orders(status=None):
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    if status:
        c.execute("SELECT order_id, user_id, amount, product, screenshot FROM orders WHERE status=?", (status,))
    else:
        c.execute("SELECT order_id, user_id, amount, product, screenshot FROM orders")
    orders = c.fetchall()
    conn.close()
    return orders

def update_order_status(order_id, status):
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    c.execute("UPDATE orders SET status = ? WHERE order_id = ?", (status, order_id))
    conn.commit()
    conn.close()

init_db()

def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton("⭐ Купить Stars"),
        types.KeyboardButton("👑 Telegram Premium"),
        types.KeyboardButton("👑 Админ панель")
    )
    return markup

def admin_main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton("⭐ Купить Stars"),
        types.KeyboardButton("👑 Telegram Premium"),
        types.KeyboardButton("👑 Админ панель")
    )
    return markup

def admin_panel_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("📦 Новые заказы", callback_data="admin_orders"),
        types.InlineKeyboardButton("📊 Статистика", callback_data="admin_stats"),
        types.InlineKeyboardButton("💰 Реквизиты", callback_data="admin_payment"),
        types.InlineKeyboardButton("🖼️ Фото", callback_data="admin_photos_menu"),
        types.InlineKeyboardButton("⭐ Цены Stars", callback_data="admin_stars_prices"),
        types.InlineKeyboardButton("👑 Цены Premium", callback_data="admin_premium_prices"),
        types.InlineKeyboardButton("👥 Админы", callback_data="admin_list"),
        types.InlineKeyboardButton("🔄 Обновить", callback_data="admin_refresh"),
        types.InlineKeyboardButton("❌ Выход", callback_data="admin_exit")
    )
    return markup

def photos_menu():
    markup = types.InlineKeyboardMarkup(row_width=1)
    photos = config.get("photos", {})
    markup.add(
        types.InlineKeyboardButton("🖼️ Приветствие" + (" ✅" if photos.get("welcome") else ""), callback_data="photo_welcome"),
        types.InlineKeyboardButton("⭐ Меню Stars" + (" ✅" if photos.get("stars_menu") else ""), callback_data="photo_stars_menu"),
        types.InlineKeyboardButton("👑 Меню Premium" + (" ✅" if photos.get("premium_menu") else ""), callback_data="photo_premium_menu"),
        types.InlineKeyboardButton("📦 Подтверждение заказа" + (" ✅" if photos.get("order_confirm") else ""), callback_data="photo_order_confirm"),
        types.InlineKeyboardButton("🎉 Спасибо после оплаты" + (" ✅" if photos.get("thank_you") else ""), callback_data="photo_thank_you"),
        types.InlineKeyboardButton("◀️ Назад", callback_data="admin_panel_back")
    )
    return markup

def stars_amount_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    prices = get_stars_prices()
    for amount, price in sorted(prices.items()):
        markup.add(types.InlineKeyboardButton(f"{amount} ⭐ — {price}₽", callback_data=f"stars_{amount}"))
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="back_to_main"))
    return markup

def premium_amount_menu():
    markup = types.InlineKeyboardMarkup(row_width=1)
    prices = get_premium_prices()
    for months, price in sorted(prices.items()):
        markup.add(types.InlineKeyboardButton(f"{months} мес — {price}₽", callback_data=f"premium_{months}"))
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="back_to_main"))
    return markup

def confirm_menu(order_id, amount, price, product):
    text = f"📦 **Ваш заказ**\n\n"
    text += f"⭐ Товар: {product}\n"
    text += f"📦 Количество: {amount}\n"
    text += f"💰 Сумма: {price}₽\n\n"
    text += f"💳 **Реквизиты для оплаты:**\n"
    text += f"`{config['card_number']}` ({config['bank']})\n\n"
    text += f"✅ После оплаты отправь скриншот сюда"
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📋 Копировать карту", callback_data="copy_card"))
    markup.add(types.InlineKeyboardButton("❌ Отмена", callback_data="cancel"))
    return markup, text

def admin_photo_menu(order_id):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("✅ Выдать", callback_data=f"deliver_{order_id}"))
    return markup

def send_with_photo(chat_id, text, photo_key, reply_markup=None):
    photo_id = config.get("photos", {}).get(photo_key)
    if photo_id:
        bot.send_photo(chat_id, photo_id, caption=text, parse_mode="Markdown", reply_markup=reply_markup)
    else:
        bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=reply_markup)

def notify_admins(order_id, user_id, amount, product, file_id):
    if str(user_id).startswith("@"):
        user_link = user_id
    else:
        user_link = f"https://t.me/{user_id}"
    
    text = f"💰 **НОВЫЙ ЗАКАЗ!**\n\n"
    text += f"🆔 Заказ: `{order_id}`\n"
    text += f"👤 Покупатель: [{user_id}]({user_link})\n"
    text += f"⭐ Товар: {product}\n"
    text += f"📦 Количество: {amount}\n\n"
    text += f"📸 **Скриншот оплаты:**"
    
    for admin_id in config.get("admin_ids", []):
        try:
            bot.send_photo(admin_id, file_id, caption=text, parse_mode="Markdown", reply_markup=admin_photo_menu(order_id))
        except:
            pass

@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    if user_id in awaiting_price:
        bot.send_message(message.chat.id, "⏳ Сначала введи цену для изменения или /cancel")
        return
    welcome_text = "⭐ **Добро пожаловать!**\n\nУ нас Вы можете приобрести Telegram Stars и Telegram Premium на свой аккаунт за рубли.\n\nХороших покупок!"
    send_with_photo(message.chat.id, welcome_text, "welcome", main_menu())

@bot.message_handler(commands=['cancel'])
def cancel_command(message):
    user_id = message.from_user.id
    if user_id in awaiting_price:
        del awaiting_price[user_id]
        bot.send_message(message.chat.id, "✅ Режим ожидания цены отменён. Теперь /start работает.")
    else:
        bot.send_message(message.chat.id, "❌ Нет активного режима ожидания.")

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    user_id = message.from_user.id
    
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    c.execute("SELECT order_id, amount, product FROM orders WHERE user_id = ? AND status = 'pending' ORDER BY created_at DESC LIMIT 1", (user_id,))
    order = c.fetchone()
    conn.close()
    
    if not order:
        bot.reply_to(message, "❌ У вас нет активных заказов. Сначала сделайте заказ через меню.")
        return
    
    order_id, amount, product = order
    file_id = message.photo[-1].file_id
    
    update_order_screenshot(order_id, file_id)
    update_order_status(order_id, "paid")
    
    notify_admins(order_id, user_id, amount, product, file_id)
    
    send_with_photo(message.chat.id, "✅ Скриншот отправлен! Ожидайте подтверждения от администратора.", "thank_you")

@bot.message_handler(func=lambda m: m.text == "⭐ Купить Stars")
def buy_stars_handler(message):
    send_with_photo(message.chat.id, "⭐ **Выбери количество звёзд:**", "stars_menu", stars_amount_menu())

@bot.message_handler(func=lambda m: m.text == "👑 Telegram Premium")
def buy_premium_handler(message):
    send_with_photo(message.chat.id, "👑 **Выбери срок Premium:**", "premium_menu", premium_amount_menu())

@bot.message_handler(func=lambda m: m.text == "👑 Админ панель")
def admin_panel_handler(message):
    user_id = message.from_user.id
    if user_id in awaiting_price:
        del awaiting_price[user_id]
        bot.send_message(message.chat.id, "🔄 Ввод цены отменён")
    if user_id in config["admin_ids"]:
        bot.send_message(message.chat.id, "👑 **Админ панель**", reply_markup=admin_main_menu())
        bot.send_message(message.chat.id, "Выбери действие в админ-меню:", reply_markup=admin_panel_menu())
    else:
        msg = bot.send_message(message.chat.id, "🔐 **Введите пароль для входа в админ-панель:**")
        bot.register_next_step_handler(msg, check_admin_password)

def check_admin_password(message):
    if message.text == ADMIN_PASSWORD:
        user_id = message.from_user.id
        if user_id not in config["admin_ids"]:
            config["admin_ids"].append(user_id)
            save_config(config)
        bot.send_message(message.chat.id, "✅ **Добро пожаловать в админ-панель!**", reply_markup=admin_main_menu())
        bot.send_message(message.chat.id, "Выбери действие в админ-меню:", reply_markup=admin_panel_menu())
    else:
        bot.send_message(message.chat.id, "❌ **Неверный пароль!**")

@bot.callback_query_handler(func=lambda call: True)
def callback(call):
    data = call.data
    user_id = call.from_user.id

    if data == "back_to_main":
        if user_id in config["admin_ids"]:
            send_with_photo(call.message.chat.id, "⭐ Главное меню", "welcome", admin_main_menu())
        else:
            send_with_photo(call.message.chat.id, "⭐ Главное меню", "welcome", main_menu())

    elif data == "copy_card":
        bot.answer_callback_query(call.id, f"✅ Карта скопирована: {config['card_number']}", show_alert=True)
        bot.send_message(call.message.chat.id, f"💳 **Реквизиты:**\n`{config['card_number']}` ({config['bank']})", parse_mode="Markdown")

    elif data == "cancel":
        if user_id in config["admin_ids"]:
            send_with_photo(call.message.chat.id, "❌ Заказ отменён", "welcome", admin_main_menu())
        else:
            send_with_photo(call.message.chat.id, "❌ Заказ отменён", "welcome", main_menu())

    elif data == "admin_exit":
        if user_id in config["admin_ids"]:
            send_with_photo(call.message.chat.id, "⭐ Главное меню", "welcome", admin_main_menu())
        else:
            send_with_photo(call.message.chat.id, "⭐ Главное меню", "welcome", main_menu())

    elif data == "admin_refresh":
        bot.edit_message_text("👑 **Админ панель**", call.message.chat.id, call.message.message_id, reply_markup=admin_panel_menu())

    elif data == "admin_panel_back":
        bot.edit_message_text("👑 **Админ панель**", call.message.chat.id, call.message.message_id, reply_markup=admin_panel_menu())

    elif data == "admin_photos_menu":
        bot.edit_message_text("🖼️ **Управление фото**\n\nВыбери, где хочешь загрузить или удалить фото:", call.message.chat.id, call.message.message_id, reply_markup=photos_menu())

    elif data == "photo_welcome":
        bot.edit_message_text("🖼️ **Фото приветствия**\n\nОтправь новое фото или нажми удалить:", call.message.chat.id, call.message.message_id)
        bot.register_next_step_handler(call.message, lambda m: set_photo(m, "welcome"))
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🗑️ Удалить", callback_data="del_photo_welcome"))
        bot.send_message(call.message.chat.id, "Или нажми кнопку:", reply_markup=markup)

    elif data == "photo_stars_menu":
        bot.edit_message_text("⭐ **Фото меню Stars**\n\nОтправь новое фото или нажми удалить:", call.message.chat.id, call.message.message_id)
        bot.register_next_step_handler(call.message, lambda m: set_photo(m, "stars_menu"))
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🗑️ Удалить", callback_data="del_photo_stars_menu"))
        bot.send_message(call.message.chat.id, "Или нажми кнопку:", reply_markup=markup)

    elif data == "photo_premium_menu":
        bot.edit_message_text("👑 **Фото меню Premium**\n\nОтправь новое фото или нажми удалить:", call.message.chat.id, call.message.message_id)
        bot.register_next_step_handler(call.message, lambda m: set_photo(m, "premium_menu"))
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🗑️ Удалить", callback_data="del_photo_premium_menu"))
        bot.send_message(call.message.chat.id, "Или нажми кнопку:", reply_markup=markup)

    elif data == "photo_order_confirm":
        bot.edit_message_text("📦 **Фото подтверждения заказа**\n\nОтправь новое фото или нажми удалить:", call.message.chat.id, call.message.message_id)
        bot.register_next_step_handler(call.message, lambda m: set_photo(m, "order_confirm"))
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🗑️ Удалить", callback_data="del_photo_order_confirm"))
        bot.send_message(call.message.chat.id, "Или нажми кнопку:", reply_markup=markup)

    elif data == "photo_thank_you":
        bot.edit_message_text("🎉 **Фото после оплаты**\n\nОтправь новое фото или нажми удалить:", call.message.chat.id, call.message.message_id)
        bot.register_next_step_handler(call.message, lambda m: set_photo(m, "thank_you"))
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🗑️ Удалить", callback_data="del_photo_thank_you"))
        bot.send_message(call.message.chat.id, "Или нажми кнопку:", reply_markup=markup)

    elif data.startswith("del_photo_"):
        key = data.replace("del_photo_", "")
        if key in config["photos"]:
            config["photos"][key] = None
            save_config(config)
            bot.answer_callback_query(call.id, "✅ Фото удалено")
            bot.edit_message_text("✅ Фото удалено", call.message.chat.id, call.message.message_id, reply_markup=photos_menu())

    elif data == "admin_orders":
        if user_id not in config["admin_ids"]:
            bot.answer_callback_query(call.id, "❌ Нет доступа")
            return
        orders = get_orders("paid")
        if not orders:
            bot.edit_message_text("📭 **Нет заказов, ожидающих выдачи**", call.message.chat.id, call.message.message_id, reply_markup=admin_panel_menu())
            return
        text = "📦 **ЗАКАЗЫ, ОЖИДАЮЩИЕ ВЫДАЧИ**\n\n"
        for o in orders:
            text += f"🆔 `{o[0]}` | 👤 {o[1]} | {o[3]}\n"
        text += "\n📌 Для выдачи используй /deliver <order_id>"
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode="Markdown", reply_markup=admin_panel_menu())

    elif data == "admin_stats":
        if user_id not in config["admin_ids"]:
            bot.answer_callback_query(call.id, "❌ Нет доступа")
            return
        orders = get_orders()
        total = len(orders)
        pending = len([o for o in orders if o[4] == 'pending'])
        paid = len([o for o in orders if o[4] == 'paid'])
        completed = len([o for o in orders if o[4] == 'completed'])
        text = f"📊 **СТАТИСТИКА**\n\n"
        text += f"📦 Всего заказов: {total}\n"
        text += f"⏳ Ожидают оплаты: {pending}\n"
        text += f"💰 Оплачено (ждёт выдачи): {paid}\n"
        text += f"✅ Выполнено: {completed}"
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=admin_panel_menu())

    elif data == "admin_payment":
        if user_id not in config["admin_ids"]:
            bot.answer_callback_query(call.id, "❌ Нет доступа")
            return
        text = f"💰 **ТЕКУЩИЕ РЕКВИЗИТЫ**\n\n"
        text += f"💳 Карта: `{config['card_number']}`\n"
        text += f"🏦 Банк: {config['bank']}\n\n"
        text += "📝 Для изменения введи:\n`номер карты|банк`"
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode="Markdown")
        bot.register_next_step_handler(call.message, update_payment_details)

    elif data == "admin_stars_prices":
        if user_id not in config["admin_ids"]:
            bot.answer_callback_query(call.id, "❌ Нет доступа")
            return
        bot.edit_message_text("⭐ **Цены на Stars**\n\nВыбери количество для изменения:", call.message.chat.id, call.message.message_id, reply_markup=edit_prices_menu("stars"))

    elif data == "admin_premium_prices":
        if user_id not in config["admin_ids"]:
            bot.answer_callback_query(call.id, "❌ Нет доступа")
            return
        bot.edit_message_text("👑 **Цены на Premium**\n\nВыбери срок для изменения:", call.message.chat.id, call.message.message_id, reply_markup=edit_prices_menu("premium"))

    elif data.startswith("edit_stars_"):
        if user_id not in config["admin_ids"]:
            bot.answer_callback_query(call.id, "❌ Нет доступа")
            return
        amount = int(data.split("_")[2])
        awaiting_price[user_id] = {"type": "stars", "amount": amount}
        current_price = config["stars_prices"].get(amount, 0)
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("❌ Отмена", callback_data="cancel_price_input"))
        bot.edit_message_text(f"⭐ **Изменить цену для {amount} ⭐**\n\nТекущая цена: {current_price}₽\n\nВведи новую цену (или нажми отмена):", call.message.chat.id, call.message.message_id, reply_markup=markup)
        bot.register_next_step_handler(call.message, update_price_input)

    elif data.startswith("edit_premium_"):
        if user_id not in config["admin_ids"]:
            bot.answer_callback_query(call.id, "❌ Нет доступа")
            return
        months = data.split("_")[2]
        awaiting_price[user_id] = {"type": "premium", "amount": months}
        current_price = config["premium_prices"].get(months, 0)
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("❌ Отмена", callback_data="cancel_price_input"))
        bot.edit_message_text(f"👑 **Изменить цену для Premium {months} мес**\n\nТекущая цена: {current_price}₽\n\nВведи новую цену (или нажми отмена):", call.message.chat.id, call.message.message_id, reply_markup=markup)
        bot.register_next_step_handler(call.message, update_price_input)

    elif data == "cancel_price_input":
        if user_id in awaiting_price:
            del awaiting_price[user_id]
            bot.edit_message_text("✅ Изменение цены отменено", call.message.chat.id, call.message.message_id, reply_markup=admin_panel_menu())

    elif data == "admin_list":
        if user_id not in config["admin_ids"]:
            bot.answer_callback_query(call.id, "❌ Нет доступа")
            return
        admins = config.get("admin_ids", [])
        text = "👥 **СПИСОК АДМИНОВ**\n\n"
        for aid in admins:
            text += f"👤 `{aid}`\n"
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode="Markdown", reply_markup=admin_panel_menu())

    elif data.startswith("deliver_"):
        if user_id not in config["admin_ids"]:
            bot.answer_callback_query(call.id, "❌ Нет доступа")
            return
        order_id = data.split("_")[1]
        update_order_status(order_id, "completed")
        bot.answer_callback_query(call.id, f"✅ Заказ {order_id} выдан", show_alert=True)
        bot.edit_message_text("✅ Заказ выдан", call.message.chat.id, call.message.message_id, reply_markup=admin_panel_menu())

    elif data.startswith("stars_"):
        amount = int(data.split("_")[1])
        price = config["stars_prices"].get(amount, 0)
        if price == 0:
            bot.answer_callback_query(call.id, "❌ Цена не установлена")
            return
        order_id = save_order(user_id, amount, f"{amount} ⭐")
        markup, text = confirm_menu(order_id, amount, price, f"{amount} ⭐")
        send_with_photo(call.message.chat.id, text, "order_confirm", markup)

    elif data.startswith("premium_"):
        months = data.split("_")[1]
        price = config["premium_prices"].get(months, 0)
        if price == 0:
            bot.answer_callback_query(call.id, "❌ Цена не установлена")
            return
        order_id = save_order(user_id, months, f"Premium {months} мес")
        markup, text = confirm_menu(order_id, months, price, f"Premium {months} мес")
        send_with_photo(call.message.chat.id, text, "order_confirm", markup)

def update_price_input(message):
    user_id = message.from_user.id
    if user_id not in awaiting_price:
        return
    try:
        new_price = int(message.text.strip())
        if new_price < 0:
            bot.send_message(message.chat.id, "❌ Цена не может быть отрицательной")
            return
        data = awaiting_price[user_id]
        if data["type"] == "stars":
            config["stars_prices"][data["amount"]] = new_price
            save_config(config)
            bot.send_message(message.chat.id, f"✅ Цена для {data['amount']} ⭐ обновлена: {new_price}₽", reply_markup=admin_panel_menu())
        else:
            config["premium_prices"][data["amount"]] = new_price
            save_config(config)
            bot.send_message(message.chat.id, f"✅ Цена для Premium {data['amount']} мес обновлена: {new_price}₽", reply_markup=admin_panel_menu())
        del awaiting_price[user_id]
    except ValueError:
        bot.send_message(message.chat.id, "❌ Введи целое число (только цифры)")

def set_photo(message, key):
    if message.photo:
        file_id = message.photo[-1].file_id
        config["photos"][key] = file_id
        save_config(config)
        bot.send_message(message.chat.id, f"✅ Фото сохранено для {key}", reply_markup=photos_menu())
    else:
        bot.send_message(message.chat.id, "❌ Отправь фото", reply_markup=photos_menu())

def edit_prices_menu(prices_type):
    markup = types.InlineKeyboardMarkup(row_width=2)
    if prices_type == "stars":
        prices = get_stars_prices()
        for amount, price in sorted(prices.items()):
            markup.add(types.InlineKeyboardButton(f"{amount} ⭐ — {price}₽", callback_data=f"edit_stars_{amount}"))
    else:
        prices = get_premium_prices()
        for months, price in sorted(prices.items()):
            markup.add(types.InlineKeyboardButton(f"{months} мес — {price}₽", callback_data=f"edit_premium_{months}"))
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="admin_panel_back"))
    return markup

def update_payment_details(message):
    try:
        card, bank = message.text.split("|")
        config["card_number"] = card.strip()
        config["bank"] = bank.strip()
        save_config(config)
        bot.send_message(message.chat.id, f"✅ **Реквизиты обновлены!**\n\n💳 `{config['card_number']}` ({config['bank']})", parse_mode="Markdown", reply_markup=admin_panel_menu())
    except:
        bot.send_message(message.chat.id, "❌ **Неверный формат!**\nИспользуй: `номер карты|банк`", parse_mode="Markdown")

@bot.message_handler(commands=['deliver'])
def deliver_order(message):
    if message.from_user.id not in config["admin_ids"]:
        bot.reply_to(message, "❌ У вас нет доступа")
        return
    try:
        order_id = message.text.split()[1]
        update_order_status(order_id, "completed")
        bot.send_message(message.chat.id, f"✅ Заказ {order_id} помечен как выданный")
    except:
        bot.send_message(message.chat.id, "❌ Использование: /deliver ORD123")

# ========== WEBHOOK ==========
@app.route('/webhook', methods=['POST'])
def webhook():
    json_str = request.get_data().decode('UTF-8')
    update = telebot.types.Update.de_json(json_str)
    bot.process_new_updates([update])
    return 'ok', 200

@app.route('/')
def index():
    return 'Bot is running!', 200

if __name__ == "__main__":
    app.run()