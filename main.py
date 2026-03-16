#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ============================================
# ANIME BOT YARATUVCHI BOT (TO'LIQ VERSIYA)
# Version: 25.0 - HAR XIL TOKEN UCHUN HAR XIL BOT
# Muallif: @Admin
# Sana: 2026-03-16
# ============================================

import telebot
from telebot import types
import sqlite3
import os
import hashlib
import logging
import threading
import re
import time
from datetime import datetime, date
import traceback

# ============================================
# KONFIGURATSIYA
# ============================================

MAIN_BOT_TOKEN = "8620666063:AAEgwARsN0tNPGOI0grfyciujri44nZLzwg"
OWNER_ID = 5675087151

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('main_bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ============================================
# MA'LUMOTLAR BAZASI
# ============================================

class Database:
    def __init__(self, db_name='anime_bots.db'):
        self.db_name = db_name
        self.conn = None
        self.connect()
        self.create_tables()

    def connect(self):
        """Bazaga ulanish"""
        try:
            self.conn = sqlite3.connect(self.db_name, check_same_thread=False, timeout=10)
            self.conn.row_factory = sqlite3.Row
            logger.info(f"Bazaga ulandi: {self.db_name}")
        except Exception as e:
            logger.error(f"Bazaga ulanishda xatolik: {e}")
            raise

    def create_tables(self):
        """Jadvallarni yaratish"""
        with self.conn:
            # Botlar
            self.conn.execute('''
            CREATE TABLE IF NOT EXISTS bots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                bot_token TEXT UNIQUE NOT NULL,
                bot_username TEXT,
                bot_name TEXT,
                created_at TEXT,
                last_active TEXT,
                status TEXT DEFAULT 'active'
            )''')

            # Animelar
            self.conn.execute('''
            CREATE TABLE IF NOT EXISTS animes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_token TEXT NOT NULL,
                anime_id TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                title_en TEXT,
                title_ru TEXT,
                title_uz TEXT,
                description TEXT,
                genre TEXT,
                release_year INTEGER,
                country TEXT,
                studio TEXT,
                director TEXT,
                status TEXT DEFAULT 'davom etmoqda',
                total_episodes INTEGER DEFAULT 0,
                poster_file_id TEXT,
                created_at TEXT,
                updated_at TEXT,
                views INTEGER DEFAULT 0,
                FOREIGN KEY (bot_token) REFERENCES bots(bot_token) ON DELETE CASCADE
            )''')

            # Qismlar
            self.conn.execute('''
            CREATE TABLE IF NOT EXISTS episodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_token TEXT NOT NULL,
                anime_id TEXT NOT NULL,
                episode_number INTEGER NOT NULL,
                title TEXT,
                file_id TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size INTEGER DEFAULT 0,
                duration INTEGER DEFAULT 0,
                caption TEXT,
                views INTEGER DEFAULT 0,
                created_at TEXT,
                UNIQUE(bot_token, anime_id, episode_number),
                FOREIGN KEY (bot_token) REFERENCES bots(bot_token) ON DELETE CASCADE,
                FOREIGN KEY (anime_id) REFERENCES animes(anime_id) ON DELETE CASCADE
            )''')

            # Adminlar
            self.conn.execute('''
            CREATE TABLE IF NOT EXISTS admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_token TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                username TEXT,
                added_at TEXT,
                UNIQUE(bot_token, user_id),
                FOREIGN KEY (bot_token) REFERENCES bots(bot_token) ON DELETE CASCADE
            )''')

            # Foydalanuvchilar
            self.conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_token TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                username TEXT,
                first_name TEXT,
                joined_at TEXT,
                last_active TEXT,
                UNIQUE(bot_token, user_id),
                FOREIGN KEY (bot_token) REFERENCES bots(bot_token) ON DELETE CASCADE
            )''')

            # Majburiy kanallar
            self.conn.execute('''
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_token TEXT NOT NULL,
                channel_id TEXT NOT NULL,
                channel_title TEXT,
                channel_url TEXT,
                added_at TEXT,
                UNIQUE(bot_token, channel_id),
                FOREIGN KEY (bot_token) REFERENCES bots(bot_token) ON DELETE CASCADE
            )''')

            # Baza kanali
            self.conn.execute('''
            CREATE TABLE IF NOT EXISTS base_channel (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_token TEXT UNIQUE NOT NULL,
                channel_id TEXT NOT NULL,
                channel_title TEXT,
                channel_username TEXT,
                added_at TEXT,
                is_active INTEGER DEFAULT 1,
                FOREIGN KEY (bot_token) REFERENCES bots(bot_token) ON DELETE CASCADE
            )''')

            # Postlar
            self.conn.execute('''
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_token TEXT NOT NULL,
                post_id TEXT UNIQUE NOT NULL,
                content TEXT,
                media_id TEXT,
                media_type TEXT,
                created_at TEXT,
                sent_count INTEGER DEFAULT 0,
                FOREIGN KEY (bot_token) REFERENCES bots(bot_token) ON DELETE CASCADE
            )''')

            # Statistika
            self.conn.execute('''
            CREATE TABLE IF NOT EXISTS stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_token TEXT NOT NULL,
                date TEXT NOT NULL,
                new_users INTEGER DEFAULT 0,
                views INTEGER DEFAULT 0,
                episodes_added INTEGER DEFAULT 0,
                UNIQUE(bot_token, date),
                FOREIGN KEY (bot_token) REFERENCES bots(bot_token) ON DELETE CASCADE
            )''')

            # Sevimlilar
            self.conn.execute('''
            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_token TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                anime_id TEXT NOT NULL,
                added_at TEXT,
                UNIQUE(bot_token, user_id, anime_id),
                FOREIGN KEY (bot_token) REFERENCES bots(bot_token) ON DELETE CASCADE,
                FOREIGN KEY (anime_id) REFERENCES animes(anime_id) ON DELETE CASCADE
            )''')

            # Ko'rish tarixi
            self.conn.execute('''
            CREATE TABLE IF NOT EXISTS watch_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_token TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                anime_id TEXT NOT NULL,
                episode_number INTEGER NOT NULL,
                watched_at TEXT,
                FOREIGN KEY (bot_token) REFERENCES bots(bot_token) ON DELETE CASCADE,
                FOREIGN KEY (anime_id) REFERENCES animes(anime_id) ON DELETE CASCADE
            )''')

            # Sozlamalar
            self.conn.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_token TEXT UNIQUE NOT NULL,
                welcome_message TEXT DEFAULT '✨ Anime botga xush kelibsiz! ✨',
                force_subscribe INTEGER DEFAULT 0,
                max_file_size INTEGER DEFAULT 50,
                bot_name TEXT,
                bot_photo TEXT,
                bot_language TEXT DEFAULT 'uz',
                bot_type TEXT DEFAULT 'anime',
                created_by INTEGER,
                FOREIGN KEY (bot_token) REFERENCES bots(bot_token) ON DELETE CASCADE
            )''')

        logger.info("Barcha jadvallar yaratildi")

    def execute(self, query, params=()):
        """SQL so'rovini bajarish"""
        try:
            with self.conn:
                return self.conn.execute(query, params)
        except Exception as e:
            logger.error(f"DB xatosi: {e}")
            return None

    def fetch_one(self, query, params=()):
        """Bitta qatorni olish"""
        try:
            return self.conn.execute(query, params).fetchone()
        except Exception as e:
            logger.error(f"Fetch one xatosi: {e}")
            return None

    def fetch_all(self, query, params=()):
        """Barcha qatorlarni olish"""
        try:
            return self.conn.execute(query, params).fetchall()
        except Exception as e:
            logger.error(f"Fetch all xatosi: {e}")
            return []

    def close(self):
        """Bazani yopish"""
        try:
            if self.conn:
                self.conn.close()
                logger.info("Baza yopildi")
        except Exception as e:
            logger.error(f"Bazani yopishda xatolik: {e}")

# ============================================
# BOT MANAGER - BAZADAGI BOTLARNI SAQLASH
# ============================================

class BotManager:
    def __init__(self):
        self.db = Database()
        self.active_bots = {}
        self.load_bots_from_db()

    def load_bots_from_db(self):
        """Bazadagi barcha faol botlarni yuklash"""
        try:
            bots = self.db.fetch_all('SELECT bot_token, owner_id, status FROM bots WHERE status=?', ('active',))
            for bot in bots:
                self.start_bot(bot[0], bot[1])
            logger.info(f"{len(bots)} ta bot bazadan yuklandi")
        except Exception as e:
            logger.error(f"Botlarni yuklashda xatolik: {e}")

    def create_bot(self, token, owner_id, bot_username, bot_name, bot_type='anime', language='uz'):
        try:
            now = str(datetime.now())
            existing = self.db.fetch_one('SELECT bot_token FROM bots WHERE bot_token=?', (token,))
            if not existing:
                self.db.execute('''
                    INSERT INTO bots (owner_id, bot_token, bot_username, bot_name, created_at, status)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (owner_id, token, bot_username, bot_name, now, 'active'))
                self.db.execute('''
                    INSERT INTO settings (bot_token, welcome_message, force_subscribe, max_file_size, bot_name, bot_language, bot_type, created_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (token, '✨ Anime botga xush kelibsiz! ✨', 0, 50, bot_name, language, bot_type, owner_id))
                logger.info(f"Yangi {bot_type} bot yaratildi: {bot_username}")
            else:
                logger.info(f"Bot allaqachon mavjud: {bot_username}")
                self.db.execute('UPDATE bots SET status=?, last_active=? WHERE bot_token=?', 
                               ('active', now, token))

            self.start_bot(token, owner_id)
            return True
        except Exception as e:
            logger.error(f"Bot yaratishda xatolik: {e}")
            return False

    def start_bot(self, token, owner_id):
        if token in self.active_bots:
            logger.info(f"Bot allaqachon ishlayapti: {token[:10]}...")
            return self.active_bots[token]
        try:
            # Bot turini aniqlash
            settings = self.db.fetch_one('SELECT bot_type FROM settings WHERE bot_token=?', (token,))
            bot_type = settings[0] if settings else 'anime'
            
            if bot_type == 'anime':
                anime_bot = AnimeBot(token, owner_id, self.db)
            else:
                anime_bot = AnimeBot(token, owner_id, self.db)  # Default
            
            thread = threading.Thread(target=anime_bot.run, daemon=True)
            thread.start()
            self.active_bots[token] = anime_bot
            logger.info(f"Bot ishga tushdi: {token[:10]}... (type: {bot_type})")
            return anime_bot
        except Exception as e:
            logger.error(f"Bot ishga tushmadi: {e}")
            return None

    def stop_bot(self, token):
        if token in self.active_bots:
            self.active_bots[token].stop()
            del self.active_bots[token]
        self.db.execute('UPDATE bots SET status=? WHERE bot_token=?', ('stopped', token))

    def get_user_bots(self, owner_id):
        return self.db.fetch_all('''
            SELECT bot_name, bot_username, created_at, status, bot_type 
            FROM bots b
            JOIN settings s ON b.bot_token = s.bot_token
            WHERE owner_id=? ORDER BY created_at DESC
        ''', (owner_id,))

    def get_all_bots(self):
        return self.db.fetch_all('SELECT bot_token, owner_id, bot_username, bot_name, status FROM bots')

# ============================================
# ANIME BOT - MOSLASHUVCHAN TUGMALAR BILAN
# ============================================

class AnimeBot:
    def __init__(self, token, owner_id, db):
        self.token = token
        self.owner_id = owner_id
        self.db = db
        self.bot = telebot.TeleBot(token)
        self.temp_data = {}
        self.setup_handlers()

    def setup_handlers(self):
        @self.bot.message_handler(commands=['start'])
        def start(message):
            self.handle_start(message)

        @self.bot.message_handler(commands=['help'])
        def help(message):
            self.handle_help(message)

        @self.bot.message_handler(commands=['admin'])
        def admin(message):
            self.handle_admin(message)

        @self.bot.message_handler(commands=['done'])
        def done(message):
            self.finish_episode_collection(message)

        @self.bot.message_handler(commands=['cancel'])
        def cancel(message):
            self.cancel_episode_collection(message)

        @self.bot.callback_query_handler(func=lambda call: True)
        def callback(call):
            self.handle_callback(call)

        @self.bot.message_handler(func=lambda message: True, content_types=['text', 'video', 'photo', 'document', 'animation'])
        def handle_all(message):
            self.handle_text(message)

    # ============ RAQAMNI ANIQLASH ============

    def extract_episode_number(self, text):
        if not text:
            return None
        numbers = re.findall(r'\d+', text)
        if numbers:
            return int(numbers[0])
        return None

    # ============ MOSLASHUVCHAN TUGMALAR YARATISH ============

    def create_main_menu(self):
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
        buttons = [
            [
                types.KeyboardButton("🎬 Animelar"),
                types.KeyboardButton("🔍 Qidirish")
            ],
            [
                types.KeyboardButton("🎲 Random"),
                types.KeyboardButton("📊 Top")
            ],
            [
                types.KeyboardButton("🆕 Yangi qismlar"),
                types.KeyboardButton("⭐ Sevimlilar")
            ],
            [
                types.KeyboardButton("👤 Profil"),
                types.KeyboardButton("❓ Yordam")
            ]
        ]
        for row in buttons:
            markup.row(*row)
        return markup

    def create_admin_menu(self):
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=3)
        buttons = [
            [
                types.KeyboardButton("📝 Media Qo'shish"),
                types.KeyboardButton("➕ Qism Qo'shish"),
                types.KeyboardButton("✏️ Media Tahrirlash")
            ],
            [
                types.KeyboardButton("🔄 Qismni Tahrirlash"),
                types.KeyboardButton("📊 Statistika"),
                types.KeyboardButton("📢 Xabar Yuborish")
            ],
            [
                types.KeyboardButton("👥 Majburiy A'zo"),
                types.KeyboardButton("👑 Admin Qo'shish"),
                types.KeyboardButton("👑 Admin Chiqarish")
            ],
            [
                types.KeyboardButton("📨 Post Qilish"),
                types.KeyboardButton("📺 Qismni Post Qilish"),
                types.KeyboardButton("🗄 Baza Kanal")
            ],
            [
                types.KeyboardButton("⚙ Sozlamalar"),
                types.KeyboardButton("❌ Chiqish")
            ]
        ]
        for row in buttons:
            markup.row(*row)
        return markup

    def create_inline_keyboard(self, buttons, row_width=2):
        markup = types.InlineKeyboardMarkup(row_width=row_width)
        for button in buttons:
            if isinstance(button, list):
                row = []
                for btn in button:
                    if isinstance(btn, tuple):
                        row.append(types.InlineKeyboardButton(btn[0], callback_data=btn[1]))
                markup.row(*row)
            else:
                if isinstance(button, tuple):
                    markup.add(types.InlineKeyboardButton(button[0], callback_data=button[1]))
        return markup

    # ============ MAJBURIY A'ZOLIK ============

    def check_force_subscription(self, user_id):
        channels = self.db.fetch_all('SELECT channel_id FROM channels WHERE bot_token=?', (self.token,))
        if not channels:
            return True
        for channel in channels:
            try:
                member = self.bot.get_chat_member(channel[0], user_id)
                if member.status in ['left', 'kicked']:
                    return False
            except:
                return False
        return True

    def send_force_channels(self, message):
        channels = self.db.fetch_all('SELECT channel_title, channel_url FROM channels WHERE bot_token=?', (self.token,))
        text = "⚠️ Botdan foydalanish uchun quyidagi kanallarga a'zo bo'lishingiz kerak:\n\n"
        for ch in channels:
            text += f"👉 {ch[0]}\n{ch[1]}\n\n"
        text += "A'zo bo'lgandan so'ng /start ni qayta bosing."
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("✅ Tekshirish", callback_data="check_subscription"))
        self.bot.send_message(message.chat.id, text, reply_markup=markup)

    # ============ START ============

    def handle_start(self, message):
        self.save_user(message)
        user_id = message.from_user.id

        args = message.text.split()
        if len(args) > 1:
            param = args[1]
            if param.startswith('anime_'):
                anime_id = param.replace('anime_', '')
                self.show_anime_details(message, anime_id)
                return
            elif param.startswith('episode_'):
                parts = param.split('_')
                if len(parts) == 3:
                    anime_id = parts[1]
                    episode_num = int(parts[2])
                    self.send_episode_direct(message, anime_id, episode_num)
                    return

        settings = self.db.fetch_one('SELECT force_subscribe FROM settings WHERE bot_token=?', (self.token,))
        if settings and settings['force_subscribe'] == 1:
            if not self.check_force_subscription(user_id):
                self.send_force_channels(message)
                return

        username = message.from_user.username
        first_name = message.from_user.first_name
        user_info = f"@{username}" if username else first_name

        settings = self.db.fetch_one('SELECT * FROM settings WHERE bot_token=?', (self.token,))
        if settings:
            welcome = settings['welcome_message']
            bot_name = settings['bot_name'] or self.bot.get_me().first_name
            bot_type = settings['bot_type'] or 'anime'
        else:
            welcome = "✨ Anime botga xush kelibsiz! ✨"
            bot_name = self.bot.get_me().first_name
            bot_type = 'anime'

        type_emoji = "🎬" if bot_type == 'anime' else "🎥"
        welcome_text = f"""
╔══════════════════════════════╗
║     {type_emoji} {bot_name} {type_emoji}     ║
╚══════════════════════════════╝

✨ Assalomu alaykum, {user_info}!
🎌 {bot_type.capitalize()} botiga xush kelibsiz!

📊 Bot statistikasi:
├ 🎬 Animelar: {self.get_total_anime()}
├ 📺 Qismlar: {self.get_total_episodes()}
└ 👥 Foydalanuvchilar: {self.get_total_users()}

{welcome}

🎯 Nima qilish mumkin:
├ 🔍 {bot_type.capitalize()} qidirish
├ 🎲 Random {bot_type}
├ 📊 Top {bot_type}lar
├ ⭐ Sevimlilar
└ 👤 Shaxsiy profil

👇 Quyidagi tugmalardan birini tanlang:
        """

        markup = self.create_main_menu()

        if settings and settings['bot_photo']:
            try:
                self.bot.send_photo(
                    message.chat.id,
                    settings['bot_photo'],
                    caption=welcome_text,
                    reply_markup=markup
                )
            except:
                self.bot.send_message(message.chat.id, welcome_text, reply_markup=markup)
        else:
            self.bot.send_message(message.chat.id, welcome_text, reply_markup=markup)

    def send_episode_direct(self, message, anime_id, episode_num):
        ep = self.db.fetch_one('SELECT file_id, caption FROM episodes WHERE bot_token=? AND anime_id=? AND episode_number=?', 
                               (self.token, anime_id, episode_num))
        if not ep:
            self.bot.reply_to(message, "❌ Qism topilmadi!")
            return
        
        self.db.execute('UPDATE episodes SET views=views+1 WHERE bot_token=? AND anime_id=? AND episode_number=?', 
                        (self.token, anime_id, episode_num))
        self.db.execute('UPDATE animes SET views=views+1 WHERE bot_token=? AND anime_id=?', (self.token, anime_id))
        
        uid = message.from_user.id
        now = str(datetime.now())
        self.db.execute('INSERT OR IGNORE INTO watch_history (bot_token, user_id, anime_id, episode_number, watched_at) VALUES (?, ?, ?, ?, ?)',
                        (self.token, uid, anime_id, episode_num, now))
        
        buttons = [
            ("📋 Barcha qismlar", f"anime_{anime_id}"),
            ("⭐ Sevimlilarga qo'shish", f"fav_{anime_id}")
        ]
        markup = self.create_inline_keyboard(buttons, row_width=2)
        
        self.bot.send_video(message.chat.id, ep[0], caption=ep[1], reply_markup=markup)

    def handle_help(self, message):
        user_id = message.from_user.id
        username = message.from_user.username
        user_str = f"@{username}" if username else "mavjud emas"

        admins = self.db.fetch_all('SELECT username FROM admins WHERE bot_token=?', (self.token,))
        admin_text = f"👑 Owner: @{self.bot.get_me().username}\n"
        for a in admins:
            if a[0]:
                admin_text += f"👤 Admin: @{a[0]}\n"

        settings = self.db.fetch_one('SELECT bot_type FROM settings WHERE bot_token=?', (self.token,))
        bot_type = settings[0] if settings else 'anime'

        help_text = f"""
╔══════════════════════════════╗
║            ❓ YORDAM            ║
╚══════════════════════════════╝

👤 Sizning profilingiz:
├ 🆔 ID: {user_id}
├ 👤 Username: {user_str}
└ 📝 Ism: {message.from_user.first_name}

📋 BUYRUQLAR:
├ /start - Botni ishga tushirish
├ /help - Yordam oynasi
├ /admin - Admin panel

👑 ADMINLAR:
{admin_text}

🤖 Bot: @{self.bot.get_me().username}
📊 Statistika: {bot_type.capitalize()}lar: {self.get_total_anime()}, Qismlar: {self.get_total_episodes()}
        """
        
        self.bot.reply_to(message, help_text)

    # ============ ADMIN PANEL ============

    def handle_admin(self, message):
        if not self.is_admin(message.from_user.id):
            self.bot.reply_to(message, "⛔ Siz admin emassiz!")
            return

        markup = self.create_admin_menu()

        stats = self.get_stats()
        text = f"""
╔══════════════════════════════╗
║         👋 ADMIN PANEL         ║
╚══════════════════════════════╝

👑 Owner ID: {self.owner_id}
🤖 Bot: @{self.bot.get_me().username}

📊 STATISTIKA:
├ 👥 Foydalanuvchilar: {stats['users']}
├ 🎬 Animelar: {stats['animes']}
├ 📺 Qismlar: {stats['episodes']}
├ 👁 Ko'rishlar: {stats['views']}
└ 👑 Adminlar: {stats['admins']}

🕐 So'nggi faoliyat: {datetime.now().strftime('%Y-%m-%d %H:%M')}

👇 Quyidagi tugmalardan birini tanlang:
        """
        
        self.bot.send_message(message.chat.id, text, reply_markup=markup)

    # ============ MEDIA QO'SHISH ============

    def add_media_start(self, message):
        if not self.is_admin(message.from_user.id):
            return
        text = """
╔══════════════════════════════╗
║     📝 MEDIA QO'SHISH          ║
╚══════════════════════════════╝

Anime haqida ma'lumotlarni kiriting (10 ta):

1️⃣ Anime nomi (asosiy)
2️⃣ Inglizcha nomi
3️⃣ Ruscha nomi
4️⃣ O'zbekcha nomi
5️⃣ Janri
6️⃣ Chiqish yili
7️⃣ Davlati
8️⃣ Studiyasi
9️⃣ Rejissyor
🔟 Tavsif

Format: Barchasini bir qatorda | bilan ajratib yuboring
Misol: Naruto | Naruto | Naruto | Naruto | Jangari | 2002 | Yaponiya | Pierrot | Kishimoto | Ninja haqida

Yoki /skip - faqat asosiy nom bilan qo'shish
        """
        msg = self.bot.reply_to(message, text)
        self.bot.register_next_step_handler(msg, self.process_media_info)

    def process_media_info(self, message):
        if message.text == "/skip":
            self.temp_data[message.from_user.id] = {'action': 'add_media', 'skip': True}
            msg = self.bot.reply_to(message, "Anime uchun rasm yuboring:")
            self.bot.register_next_step_handler(msg, self.save_media_poster)
            return

        parts = message.text.split('|')
        if len(parts) < 10:
            self.bot.reply_to(message, "❌ Kamida 10 ta ma'lumot kiriting yoki /skip dan foydalaning.")
            return

        anime_info = {
            'title': parts[0].strip(),
            'title_en': parts[1].strip(),
            'title_ru': parts[2].strip(),
            'title_uz': parts[3].strip(),
            'genre': parts[4].strip(),
            'release_year': int(parts[5].strip()) if parts[5].strip().isdigit() else None,
            'country': parts[6].strip(),
            'studio': parts[7].strip(),
            'director': parts[8].strip(),
            'description': parts[9].strip()
        }
        self.temp_data[message.from_user.id] = {'action': 'add_media', 'anime_info': anime_info}
        msg = self.bot.reply_to(message, "✅ Ma'lumotlar saqlandi. Endi anime uchun rasm yuboring:")
        self.bot.register_next_step_handler(msg, self.save_media_poster)

    def save_media_poster(self, message):
        if message.content_type != 'photo':
            self.bot.reply_to(message, "❌ Iltimos, rasm yuboring!")
            return

        data = self.temp_data.get(message.from_user.id)
        if not data:
            self.bot.reply_to(message, "❌ Xatolik. Qaytadan boshlang.")
            return

        poster = message.photo[-1].file_id
        now = str(datetime.now())

        if data.get('skip'):
            msg = self.bot.reply_to(message, "Anime nomini kiriting:")
            self.bot.register_next_step_handler(msg, self.save_simple_media, poster)
        else:
            info = data['anime_info']
            anime_id = hashlib.md5(f"{info['title']}_{self.token}".encode()).hexdigest()[:10]
            self.db.execute('''
                INSERT INTO animes 
                (bot_token, anime_id, title, title_en, title_ru, title_uz, description,
                 genre, release_year, country, studio, director, poster_file_id, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (self.token, anime_id, info['title'], info['title_en'], info['title_ru'],
                  info['title_uz'], info['description'], info['genre'], info['release_year'],
                  info['country'], info['studio'], info['director'], poster, now))
            self.bot.reply_to(message, f"✅ Anime qo'shildi: {info['title']}")
            del self.temp_data[message.from_user.id]

    def save_simple_media(self, message, poster):
        title = message.text
        anime_id = hashlib.md5(f"{title}_{self.token}".encode()).hexdigest()[:10]
        now = str(datetime.now())
        self.db.execute('''
            INSERT INTO animes (bot_token, anime_id, title, poster_file_id, created_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (self.token, anime_id, title, poster, now))
        self.bot.reply_to(message, f"✅ Anime qo'shildi: {title}")
        del self.temp_data[message.from_user.id]

    # ============ BAZA KANAL ============

    def base_channel_start(self, message):
        if not self.is_admin(message.from_user.id):
            return
        
        existing = self.db.fetch_one('SELECT channel_id, channel_title FROM base_channel WHERE bot_token=?', (self.token,))
        
        if existing:
            text = f"🗄 BAZA KANAL\n\nHozirgi baza kanalingiz:\n📢 {existing[1]} (ID: {existing[0]})\n\nYangi kanal sozlash uchun quyidagi kanaldan istalgan xabarni forward qiling:"
        else:
            text = "🗄 BAZA KANAL\n\nHozircha baza kanali o'rnatilmagan.\n\nBaza kanalini sozlash uchun quyidagi kanaldan istalgan xabarni forward qiling:"
        
        self.bot.reply_to(message, text)
        self.bot.register_next_step_handler(message, self.process_base_channel_forward)

    def process_base_channel_forward(self, message):
        if not self.is_admin(message.from_user.id):
            return
        
        if not message.forward_from_chat:
            self.bot.reply_to(message, "❌ Iltimos, kanaldan forward qilingan xabarni yuboring!")
            return
        
        channel = message.forward_from_chat
        channel_id = str(channel.id)
        channel_title = channel.title or "Noma'lum kanal"
        channel_username = channel.username or ""
        
        try:
            bot_info = self.bot.get_me()
            member = self.bot.get_chat_member(channel_id, bot_info.id)
            if member.status not in ['administrator', 'creator']:
                self.bot.reply_to(
                    message,
                    f"❌ Bot kanalda admin emas! Avval botni kanalga admin qiling.\n\nKanal: {channel_title}\nBot: @{bot_info.username}"
                )
                return
        except Exception as e:
            self.bot.reply_to(
                message,
                f"❌ Kanalga ulanishda xatolik: {e}\n\nBotni kanalga admin qilganingizni tekshiring."
            )
            return
        
        self.temp_data[message.from_user.id] = {
            'action': 'base_channel',
            'channel_id': channel_id,
            'channel_title': channel_title,
            'channel_username': channel_username
        }
        
        buttons = [
            ("✅ Tasdiqlash", "confirm_base_channel"),
            ("❌ Rad etish", "cancel_base_channel")
        ]
        markup = self.create_inline_keyboard(buttons, row_width=2)
        
        self.bot.reply_to(
            message,
            f"📢 Kanal topildi!\n\nNomi: {channel_title}\nID: {channel_id}\nUsername: @{channel_username if channel_username else 'yoq'}\n\nBu kanalni baza kanali sifatida tasdiqlaysizmi?",
            reply_markup=markup
        )

    def confirm_base_channel(self, call):
        data = self.temp_data.get(call.from_user.id)
        if not data or data.get('action') != 'base_channel':
            self.bot.answer_callback_query(call.id, "❌ Xatolik yuz berdi. Qaytadan boshlang.")
            return
        
        self.db.execute('DELETE FROM base_channel WHERE bot_token=?', (self.token,))
        self.db.execute('''
            INSERT INTO base_channel (bot_token, channel_id, channel_title, channel_username, added_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (self.token, data['channel_id'], data['channel_title'], data['channel_username'], str(datetime.now())))
        
        self.bot.edit_message_text(
            f"✅ Baza kanali muvaffaqiyatli sozlandi!\n\n📢 {data['channel_title']}\n\nEndi barcha videolar shu kanalga yuboriladi.",
            call.message.chat.id,
            call.message.message_id
        )
        
        del self.temp_data[call.from_user.id]

    def cancel_base_channel(self, call):
        self.bot.edit_message_text(
            "❌ Baza kanali sozlash bekor qilindi.",
            call.message.chat.id,
            call.message.message_id
        )
        if call.from_user.id in self.temp_data:
            del self.temp_data[call.from_user.id]

    # ============ QISM QO'SHISH - ANIME NOMI BILAN QIDIRISH ============

    def add_episode_start(self, message):
        if not self.is_admin(message.from_user.id):
            return
        
        base_channel = self.db.fetch_one('SELECT channel_id FROM base_channel WHERE bot_token=?', (self.token,))
        if not base_channel:
            self.bot.reply_to(
                message,
                "❌ Avval baza kanalini sozlang!\n\nAdmin panel -> Baza Kanal"
            )
            return
        
        msg = self.bot.reply_to(
            message,
            "➕ QISM QO'SHISH\n\n"
            "Qism qo'shmoqchi bo'lgan anime nomini kiriting:"
        )
        self.bot.register_next_step_handler(msg, self.search_anime_for_episode)

    def search_anime_for_episode(self, message):
        query = message.text.strip().lower()
        
        animes = self.db.fetch_all('''
            SELECT anime_id, title FROM animes 
            WHERE bot_token=? AND (LOWER(title) LIKE ? OR LOWER(title_en) LIKE ? OR LOWER(title_ru) LIKE ? OR LOWER(title_uz) LIKE ?)
            LIMIT 10
        ''', (self.token, f'%{query}%', f'%{query}%', f'%{query}%', f'%{query}%'))
        
        if not animes:
            self.bot.reply_to(
                message,
                f"❌ '{message.text.strip()}' nomli anime topilmadi.\n\n"
                "Iltimos, qaytadan urinib ko'ring yoki avval anime qo'shing."
            )
            return
        
        if len(animes) == 1:
            self.start_episode_collection(message, animes[0][0], animes[0][1])
            return
        
        text = f"🔍 '{message.text.strip()}' bo'yicha {len(animes)} ta anime topildi:\n\nQaysi biriga qism qo'shmoqchisiz?\n"
        
        buttons = []
        for anime in animes:
            buttons.append((anime[1], f"select_anime_{anime[0]}"))
        
        button_rows = [[btn] for btn in buttons]
        markup = self.create_inline_keyboard(button_rows, row_width=1)
        
        self.bot.send_message(message.chat.id, text, reply_markup=markup)

    def start_episode_collection(self, message, anime_id, anime_title):
        existing_eps = self.db.fetch_all('SELECT episode_number FROM episodes WHERE bot_token=? AND anime_id=?', (self.token, anime_id))
        existing_numbers = [ep[0] for ep in existing_eps]

        self.temp_data[message.from_user.id] = {
            'action': 'add_episode',
            'anime_id': anime_id,
            'anime_title': anime_title,
            'episodes': {},
            'received_numbers': set(),
            'existing_numbers': existing_numbers
        }

        warning = f"""
╔══════════════════════════════╗
║     📹 QISM QO'SHISH          ║
╚══════════════════════════════╝

🎬 Anime: {anime_title}

📌 QOIDALAR:
• Videolarni istalgan tartibda yuboring
• Har bir video **captioniga qism raqamini yozing** 
  (masalan: "1", "2", "3" yoki "1-qism", "2-qism")
• Bot captiondagi raqamga qarab videoni qabul qiladi
• Bir xil raqamli video qayta yuborsangiz, yangisi bilan almashtiriladi

✅ Tugatish uchun /done yozing
❌ Bekor qilish uchun /cancel yozing

▶️ Videolarni yuborishni boshlang:
        """
        self.bot.send_message(message.chat.id, warning)

    def collect_videos(self, message):
        data = self.temp_data.get(message.from_user.id)
        if not data or data.get('action') != 'add_episode':
            return False

        if message.text and message.text == "/done":
            self.finish_episode_collection(message)
            return True

        if message.text and message.text == "/cancel":
            self.cancel_episode_collection(message)
            return True

        if message.content_type != 'video':
            self.bot.reply_to(message, "❌ Iltimos, video yuboring!\n\nTugatish uchun /done\nBekor qilish uchun /cancel")
            return True

        ep_number = None
        if message.caption:
            ep_number = self.extract_episode_number(message.caption)
            logger.info(f"Caption: {message.caption}, Topilgan raqam: {ep_number}")
        
        if not ep_number:
            self.bot.reply_to(
                message, 
                "❌ Video captionida raqam topilmadi!\n\n"
                "Iltimos, video captioniga qism raqamini yozing (masalan: '1', '2-qism', 'Episode 3')\n\n"
                "Tugatish uchun /done\nBekor qilish uchun /cancel"
            )
            return True

        if ep_number in data['existing_numbers']:
            self.bot.reply_to(
                message,
                f"❌ {ep_number}-qism allaqachon mavjud!\n"
                f"Agar almashtirmoqchi bo'lsangiz, avval eskisini o'chiring.\n\n"
                f"Tugatish uchun /done\nBekor qilish uchun /cancel"
            )
            return True

        video_data = {
            'file_id': message.video.file_id,
            'file_size': message.video.file_size,
            'duration': message.video.duration,
            'caption': message.caption or "",
            'message_id': message.message_id,
            'episode_number': ep_number
        }
        
        if ep_number in data['episodes']:
            data['episodes'][ep_number] = video_data
            msg = f"🔄 {ep_number}-qism yangilandi!"
        else:
            data['episodes'][ep_number] = video_data
            data['received_numbers'].add(ep_number)
            msg = f"✅ {ep_number}-qism qabul qilindi!"
        
        self.temp_data[message.from_user.id] = data

        received_list = sorted(list(data['received_numbers']))
        response = f"{msg}\n\n📊 Hozircha qabul qilingan qismlar: {', '.join(map(str, received_list))}\n\n"
        response += "Yana video yuboring yoki tugatish uchun /done bosing."
        
        self.bot.reply_to(message, response)

        return True

    def finish_episode_collection(self, message):
        data = self.temp_data.get(message.from_user.id)
        if not data or data.get('action') != 'add_episode':
            self.bot.reply_to(message, "❌ Hozircha qism qo'shish jarayoni yo'q.")
            return

        if not data['episodes']:
            self.bot.reply_to(message, "❌ Hech qanday video yuborilmadi!")
            del self.temp_data[message.from_user.id]
            return

        base_channel = self.db.fetch_one('SELECT channel_id FROM base_channel WHERE bot_token=?', (self.token,))
        if not base_channel:
            self.bot.reply_to(message, "❌ Baza kanali topilmadi!")
            del self.temp_data[message.from_user.id]
            return

        anime_id = data['anime_id']
        anime_title = data['anime_title']
        episodes = data['episodes']
        total_videos = len(episodes)

        progress_msg = self.bot.reply_to(
            message,
            f"⏳ {total_videos} ta qism saqlanmoqda..."
        )

        saved_count = 0
        episode_numbers = sorted(episodes.keys())

        for ep_number in episode_numbers:
            video = episodes[ep_number]
            now = str(datetime.now())
            
            caption = video['caption']

            try:
                self.db.execute('''
                    INSERT INTO episodes
                    (bot_token, anime_id, episode_number, title, file_id, file_type, file_size, duration, caption, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (self.token, anime_id, ep_number, f"{ep_number}-qism", video['file_id'], 
                      'video', video['file_size'], video['duration'], caption, now))
                logger.info(f"{ep_number}-qism saqlandi")
            except sqlite3.IntegrityError:
                self.db.execute('''
                    UPDATE episodes SET file_id=?, file_size=?, duration=?, caption=?, created_at=?
                    WHERE bot_token=? AND anime_id=? AND episode_number=?
                ''', (video['file_id'], video['file_size'], video['duration'], caption, now,
                      self.token, anime_id, ep_number))
                logger.info(f"{ep_number}-qism yangilandi")

            try:
                self.bot.send_video(
                    base_channel[0],
                    video['file_id'],
                    caption=caption
                )
            except Exception as e:
                logger.error(f"Baza kanaliga yuborishda xatolik: {e}")

            saved_count += 1

        max_episode = max(episode_numbers) if episode_numbers else 0
        self.db.execute('UPDATE animes SET total_episodes = ?, updated_at = ? WHERE bot_token=? AND anime_id=?',
                        (max_episode, str(datetime.now()), self.token, anime_id))

        episode_list = ', '.join(map(str, episode_numbers))
        self.bot.edit_message_text(
            f"✅ {total_videos} ta qism muvaffaqiyatli qo'shildi!\n\n"
            f"🎬 {anime_title}\n"
            f"📺 Qo'shilgan qismlar: {episode_list}",
            progress_msg.chat.id,
            progress_msg.message_id,
            reply_markup=types.ReplyKeyboardRemove()
        )

        del self.temp_data[message.from_user.id]

    def cancel_episode_collection(self, message):
        data = self.temp_data.get(message.from_user.id)
        if data and data.get('action') == 'add_episode':
            self.bot.reply_to(
                message,
                "❌ Qism qo'shish bekor qilindi.",
                reply_markup=types.ReplyKeyboardRemove()
            )
            del self.temp_data[message.from_user.id]
        else:
            self.bot.reply_to(message, "❌ Hozircha qism qo'shish jarayoni yo'q.")

    # ============ MEDIA TAHRIRLASH ============

    def edit_media_start(self, message):
        if not self.is_admin(message.from_user.id):
            return
        animes = self.db.fetch_all('SELECT anime_id, title FROM animes WHERE bot_token=?', (self.token,))
        if not animes:
            self.bot.reply_to(message, "❌ Animelar mavjud emas!")
            return

        text = "✏️ MEDIA TAHRIRLASH\nQaysi animeni tahrirlamoqchisiz?\n\n"
        
        buttons = []
        for a in animes[:10]:
            buttons.append((a[1], f"edit_anime_{a[0]}"))
        
        button_rows = [[btn] for btn in buttons]
        markup = self.create_inline_keyboard(button_rows, row_width=1)
        
        self.bot.send_message(message.chat.id, text, reply_markup=markup)

    def handle_edit_anime(self, call, anime_id):
        anime = self.db.fetch_one('SELECT * FROM animes WHERE bot_token=? AND anime_id=?', (self.token, anime_id))
        if not anime:
            self.bot.answer_callback_query(call.id, "Anime topilmadi!")
            return

        text = f"""
✏️ {anime['title']} - TAHRIRLASH

Qaysi ma'lumotni o'zgartirmoqchisiz?

1️⃣ Nomi: {anime['title']}
2️⃣ Inglizcha: {anime['title_en'] or 'mavjud emas'}
3️⃣ Ruscha: {anime['title_ru'] or 'mavjud emas'}
4️⃣ O'zbekcha: {anime['title_uz'] or 'mavjud emas'}
5️⃣ Janr: {anime['genre'] or 'mavjud emas'}
6️⃣ Yil: {anime['release_year'] or 'mavjud emas'}
7️⃣ Davlat: {anime['country'] or 'mavjud emas'}
8️⃣ Studiya: {anime['studio'] or 'mavjud emas'}
9️⃣ Rejissyor: {anime['director'] or 'mavjud emas'}
🔟 Tavsif: {anime['description'][:50] if anime['description'] else 'mavjud emas'}...
1️⃣1️⃣ Status: {anime['status']}

Raqamni tanlang (1-11):
        """
        self.temp_data[call.from_user.id] = {'action': 'edit_anime', 'anime_id': anime_id}
        msg = self.bot.send_message(call.message.chat.id, text)
        self.bot.register_next_step_handler(msg, self.process_edit_choice)

    def process_edit_choice(self, message):
        data = self.temp_data.get(message.from_user.id)
        if not data:
            return
        try:
            choice = int(message.text)
            fields = ['title', 'title_en', 'title_ru', 'title_uz', 'genre',
                      'release_year', 'country', 'studio', 'director', 'description', 'status']
            if 1 <= choice <= 11:
                self.temp_data[message.from_user.id]['field'] = fields[choice-1]
                msg = self.bot.reply_to(message, "Yangi qiymatni kiriting:")
                self.bot.register_next_step_handler(msg, self.save_edit)
            else:
                self.bot.reply_to(message, "Noto'g'ri tanlov!")
        except:
            self.bot.reply_to(message, "Noto'g'ri format!")

    def save_edit(self, message):
        data = self.temp_data.get(message.from_user.id)
        if not data:
            return
        anime_id = data['anime_id']
        field = data['field']
        new_value = message.text

        now = str(datetime.now())
        self.db.execute(f'UPDATE animes SET {field}=?, updated_at=? WHERE bot_token=? AND anime_id=?',
                        (new_value, now, self.token, anime_id))
        self.bot.reply_to(message, "✅ Ma'lumot yangilandi!")
        del self.temp_data[message.from_user.id]

    # ============ QISMNI TAHRIRLASH ============

    def edit_episode_start(self, message):
        if not self.is_admin(message.from_user.id):
            return
        animes = self.db.fetch_all('SELECT anime_id, title FROM animes WHERE bot_token=?', (self.token,))
        if not animes:
            self.bot.reply_to(message, "❌ Animelar mavjud emas!")
            return
        text = "🔄 QISMNI TAHRIRLASH\nQaysi anime qismlarini tahrirlamoqchisiz?\n\n"
        
        buttons = []
        for a in animes[:10]:
            buttons.append((a[1], f"edit_episodes_{a[0]}"))
        
        button_rows = [[btn] for btn in buttons]
        markup = self.create_inline_keyboard(button_rows, row_width=1)
        
        self.bot.send_message(message.chat.id, text, reply_markup=markup)

    def handle_edit_episodes(self, call, anime_id):
        eps = self.db.fetch_all('SELECT episode_number FROM episodes WHERE bot_token=? AND anime_id=? ORDER BY episode_number', (self.token, anime_id))
        if not eps:
            self.bot.answer_callback_query(call.id, "Qismlar mavjud emas!")
            return
        anime = self.db.fetch_one('SELECT title FROM animes WHERE anime_id=?', (anime_id,))
        text = f"🔄 {anime[0]} - QISMLAR\nQaysi qismni tahrirlamoqchisiz?\n\n"
        
        buttons = []
        row = []
        for ep in eps[:20]:
            row.append((str(ep[0]), f"edit_ep_{anime_id}_{ep[0]}"))
            if len(row) == 5:
                buttons.append(row)
                row = []
        if row:
            buttons.append(row)
        
        markup = self.create_inline_keyboard(buttons, row_width=5)
        
        self.bot.send_message(call.message.chat.id, text, reply_markup=markup)

    def handle_edit_single_episode(self, call, anime_id, episode_num):
        ep = self.db.fetch_one('SELECT * FROM episodes WHERE bot_token=? AND anime_id=? AND episode_number=?', (self.token, anime_id, episode_num))
        if not ep:
            self.bot.answer_callback_query(call.id, "Qism topilmadi!")
            return

        text = f"""
🔄 {episode_num}-QISMNI TAHRIRLASH

1️⃣ Caption: {ep['caption'][:50] if ep['caption'] else 'mavjud emas'}...
2️⃣ Videoni almashtirish
3️⃣ O'chirish

Raqamni tanlang (1-3):
        """
        self.temp_data[call.from_user.id] = {'action': 'edit_ep', 'anime_id': anime_id, 'ep_num': episode_num}
        msg = self.bot.send_message(call.message.chat.id, text)
        self.bot.register_next_step_handler(msg, self.process_episode_edit)

    def process_episode_edit(self, message):
        data = self.temp_data.get(message.from_user.id)
        if not data:
            return
        try:
            choice = int(message.text)
            if choice == 1:
                msg = self.bot.reply_to(message, "Yangi caption matnini kiriting:")
                self.bot.register_next_step_handler(msg, self.save_episode_caption)
            elif choice == 2:
                msg = self.bot.reply_to(message, "Yangi video yuboring:")
                self.bot.register_next_step_handler(msg, self.replace_episode_video)
            elif choice == 3:
                self.confirm_delete_episode(message)
            else:
                self.bot.reply_to(message, "Noto'g'ri tanlov!")
        except:
            self.bot.reply_to(message, "Noto'g'ri format!")

    def save_episode_caption(self, message):
        data = self.temp_data.get(message.from_user.id)
        if not data:
            return
        self.db.execute('UPDATE episodes SET caption=? WHERE bot_token=? AND anime_id=? AND episode_number=?',
                        (message.text, self.token, data['anime_id'], data['ep_num']))
        self.bot.reply_to(message, "✅ Caption yangilandi!")
        del self.temp_data[message.from_user.id]

    def replace_episode_video(self, message):
        if message.content_type != 'video':
            self.bot.reply_to(message, "❌ Iltimos, video yuboring!")
            return
        data = self.temp_data.get(message.from_user.id)
        if not data:
            return
        self.db.execute('UPDATE episodes SET file_id=? WHERE bot_token=? AND anime_id=? AND episode_number=?',
                        (message.video.file_id, self.token, data['anime_id'], data['ep_num']))
        self.bot.reply_to(message, "✅ Video yangilandi!")
        del self.temp_data[message.from_user.id]

    def confirm_delete_episode(self, message):
        data = self.temp_data.get(message.from_user.id)
        if not data:
            return
        buttons = [
            ("✅ Ha", f"confirm_del_{data['anime_id']}_{data['ep_num']}"),
            ("❌ Yo'q", "cancel_del")
        ]
        markup = self.create_inline_keyboard(buttons, row_width=2)
        
        self.bot.reply_to(message, f"{data['ep_num']}-qismni o'chirishni tasdiqlaysizmi?", reply_markup=markup)

    def delete_episode(self, call, anime_id, ep_num):
        self.db.execute('DELETE FROM episodes WHERE bot_token=? AND anime_id=? AND episode_number=?',
                        (self.token, anime_id, ep_num))
        self.bot.answer_callback_query(call.id, "✅ Qism o'chirildi!")
        self.bot.edit_message_text(f"{ep_num}-qism o'chirildi!", call.message.chat.id, call.message.message_id)

    # ============ MAJBURIY A'ZO FUNKSIYALARI ============

    def force_channels_menu(self, message):
        if not self.is_admin(message.from_user.id):
            return
        channels = self.db.fetch_all('SELECT id, channel_title, channel_url FROM channels WHERE bot_token=?', (self.token,))
        text = "👥 MAJBURIY KANALLAR\n\n"
        if channels:
            for i, ch in enumerate(channels, 1):
                text += f"{i}. {ch[1]} - {ch[2]}\n"
        else:
            text += "Hozircha kanallar mavjud emas.\n"
        text += "\nAmallar:"
        
        buttons = [
            ("➕ Qo'shish", "add_channel"),
            ("➖ O'chirish", "remove_channel")
        ]
        markup = self.create_inline_keyboard(buttons, row_width=2)
        
        self.bot.send_message(message.chat.id, text, reply_markup=markup)

    def add_channel_start(self, call):
        msg = self.bot.send_message(call.message.chat.id, "➕ KANAL QO'SHISH\n\nKanal ID, nomi va havolasini | bilan ajratib yuboring:\nMasalan: -100123456789 | Anime Kanal | https://t.me/kanal")
        self.bot.register_next_step_handler(msg, self.save_channel)

    def save_channel(self, message):
        try:
            parts = message.text.split('|')
            if len(parts) != 3:
                raise ValueError("Noto'g'ri format")
            ch_id = parts[0].strip()
            title = parts[1].strip()
            url = parts[2].strip()
            now = str(datetime.now())
            self.db.execute('INSERT INTO channels (bot_token, channel_id, channel_title, channel_url, added_at) VALUES (?, ?, ?, ?, ?)',
                            (self.token, ch_id, title, url, now))
            self.bot.reply_to(message, f"✅ Kanal qo'shildi: {title}")
        except Exception as e:
            self.bot.reply_to(message, f"❌ Xatolik: {e}")

    def remove_channel_start(self, call):
        channels = self.db.fetch_all('SELECT id, channel_title FROM channels WHERE bot_token=?', (self.token,))
        if not channels:
            self.bot.send_message(call.message.chat.id, "Kanallar mavjud emas!")
            return
        text = "➖ KANAL O'CHIRISH\nQaysi kanalni o'chirmoqchisiz?\n\n"
        
        buttons = []
        for ch in channels:
            buttons.append((ch[1], f"del_channel_{ch[0]}"))
        
        button_rows = [[btn] for btn in buttons]
        markup = self.create_inline_keyboard(button_rows, row_width=1)
        
        self.bot.send_message(call.message.chat.id, text, reply_markup=markup)

    def delete_channel(self, call, channel_id):
        self.db.execute('DELETE FROM channels WHERE id=? AND bot_token=?', (channel_id, self.token))
        self.bot.answer_callback_query(call.id, "✅ Kanal o'chirildi!")
        self.bot.edit_message_text("Kanal o'chirildi!", call.message.chat.id, call.message.message_id)

    # ============ ADMIN QO'SHISH ============

    def add_admin_start(self, message):
        if message.from_user.id != self.owner_id:
            self.bot.reply_to(message, "Faqat bot egasi admin qo'sha oladi!")
            return
        msg = self.bot.reply_to(message, "👑 ADMIN QO'SHISH\n\nFoydalanuvchi ID sini yuboring:")
        self.bot.register_next_step_handler(msg, self.add_admin)

    def add_admin(self, message):
        try:
            uid = int(message.text)
            try:
                user = self.bot.get_chat(uid)
                username = user.username or "No username"
            except:
                username = "Unknown"
            now = str(datetime.now())
            self.db.execute('INSERT OR IGNORE INTO admins (bot_token, user_id, username, added_at) VALUES (?, ?, ?, ?)',
                            (self.token, uid, username, now))
            self.bot.reply_to(message, f"✅ Admin qo'shildi!\nID: {uid}\nUsername: @{username}")
        except:
            self.bot.reply_to(message, "❌ Noto'g'ri ID!")

    # ============ ADMIN CHIQARISH ============

    def remove_admin_start(self, message):
        if message.from_user.id != self.owner_id:
            self.bot.reply_to(message, "Faqat bot egasi admin chiqara oladi!")
            return
        
        admins = self.db.fetch_all('SELECT user_id, username FROM admins WHERE bot_token=?', (self.token,))
        if not admins:
            self.bot.reply_to(message, "📋 Hozircha adminlar mavjud emas!")
            return
        
        text = "👑 ADMIN CHIQARISH\n\nQaysi adminni chiqarmoqchisiz?\n"
        buttons = []
        for admin in admins:
            buttons.append((f"@{admin[1]}" if admin[1] else str(admin[0]), f"remove_admin_{admin[0]}"))
        
        button_rows = [[btn] for btn in buttons]
        markup = self.create_inline_keyboard(button_rows, row_width=1)
        
        self.bot.send_message(message.chat.id, text, reply_markup=markup)

    def confirm_remove_admin(self, call, user_id):
        if call.from_user.id != self.owner_id:
            self.bot.answer_callback_query(call.id, "Faqat bot egasi admin chiqara oladi!")
            return
        
        self.db.execute('DELETE FROM admins WHERE bot_token=? AND user_id=?', (self.token, user_id))
        self.bot.answer_callback_query(call.id, "✅ Admin chiqarildi!")
        self.bot.edit_message_text(
            f"✅ Admin muvaffaqiyatli chiqarildi!\n\nID: {user_id}",
            call.message.chat.id,
            call.message.message_id
        )

    # ============ POST QILISH ============

    def create_post_start(self, message):
        if not self.is_admin(message.from_user.id):
            return
        
        msg = self.bot.reply_to(
            message,
            "📝 Post qilmoqchi bo'lgan anime nomini kiriting:"
        )
        self.bot.register_next_step_handler(msg, self.check_anime_for_post)

    def check_anime_for_post(self, message):
        anime_name = message.text.strip()
        
        anime = self.db.fetch_one('''
            SELECT anime_id, title, total_episodes, description, genre, release_year, poster_file_id, status
            FROM animes WHERE bot_token=? AND title LIKE ?
        ''', (self.token, f'%{anime_name}%'))
        
        if not anime:
            self.bot.reply_to(
                message,
                f"❌ '{anime_name}' nomli anime topilmadi.\n\nAvval anime qo'shishingiz kerak: /admin -> Media Qo'shish"
            )
            return
        
        channels = self.db.fetch_all('SELECT channel_id, channel_title FROM channels WHERE bot_token=?', (self.token,))
        if not channels:
            self.bot.reply_to(
                message,
                "❌ Post qilish uchun kanallar mavjud emas. Avval kanal qo'shing!"
            )
            return
        
        self.temp_data[message.from_user.id] = {
            'action': 'post_anime',
            'anime_id': anime[0],
            'anime_title': anime[1],
            'total_episodes': anime[2],
            'description': anime[3],
            'genre': anime[4],
            'release_year': anime[5],
            'poster': anime[6],
            'status': anime[7]
        }
        
        status_icon = "🟢" if anime[7] == "davom etmoqda" else "🔴"
        text = f"📢 Qaysi kanalga post qilamiz?\n\n🎬 {anime[1]}\n{status_icon} {anime[7]}\n📺 {anime[2]} qism\n🏷 {anime[4] or 'Nomaʼlum'}\n📅 {anime[5] or 'Nomaʼlum'}"
        
        buttons = []
        for ch in channels:
            buttons.append((ch[1], f"post_to_channel_{ch[0]}"))
        
        button_rows = [[btn] for btn in buttons]
        markup = self.create_inline_keyboard(button_rows, row_width=1)
        
        self.bot.send_message(message.chat.id, text, reply_markup=markup)

    def post_to_channel(self, call, channel_id):
        try:
            bot_info = self.bot.get_me()
            member = self.bot.get_chat_member(channel_id, bot_info.id)
            if member.status not in ['administrator', 'creator']:
                self.bot.answer_callback_query(
                    call.id, 
                    "❌ Bot kanalda admin emas! Avval botni kanalga admin qiling."
                )
                return
        except Exception as e:
            self.bot.answer_callback_query(
                call.id,
                "❌ Kanalga ulanishda xatolik. Bot kanalda adminligini tekshiring."
            )
            return
        
        data = self.temp_data.get(call.from_user.id)
        if not data or data.get('action') != 'post_anime':
            self.bot.answer_callback_query(call.id, "❌ Xatolik yuz berdi. Qaytadan boshlang.")
            return
        
        status_icon = "🟢" if data['status'] == "davom etmoqda" else "🔴"
        text = f"✅ Kanalda adminlik tasdiqlandi!\n\nQuyidagi animeni post qilishni tasdiqlaysizmi?\n\n🎬 {data['anime_title']}\n{status_icon} {data['status']}\n📺 {data['total_episodes']} qism\n🏷 {data['genre'] or 'Nomaʼlum'}\n📅 {data['release_year'] or 'Nomaʼlum'}\n📝 {data['description'][:100] if data['description'] else 'Tavsif mavjud emas'}..."
        
        buttons = [
            ("✅ Tasdiqlash", f"confirm_post_{channel_id}"),
            ("❌ Rad etish", "cancel_post")
        ]
        markup = self.create_inline_keyboard(buttons, row_width=2)
        
        self.bot.edit_message_text(
            text,
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup
        )

    def confirm_post(self, call, channel_id):
        data = self.temp_data.get(call.from_user.id)
        if not data or data.get('action') != 'post_anime':
            self.bot.answer_callback_query(call.id, "❌ Xatolik yuz berdi. Qaytadan boshlang.")
            return
        
        status_icon = "🟢" if data['status'] == "davom etmoqda" else "🔴"
        post_text = f"""
🎬 {data['anime_title']}
{status_icon} {data['status']}

📝 {data['description'] or 'Tavsif mavjud emas'}
🏷 Janr: {data['genre'] or 'Nomaʼlum'}
📅 Chiqish yili: {data['release_year'] or 'Nomaʼlum'}
📺 Qismlar soni: {data['total_episodes']}
        """
        
        try:
            if data['poster']:
                message = self.bot.send_photo(
                    channel_id,
                    data['poster'],
                    caption=post_text
                )
            else:
                message = self.bot.send_message(
                    channel_id,
                    post_text
                )
            
            buttons = [("🎬 Tomosha qilish", f"watch_anime_{data['anime_id']}")]
            markup = self.create_inline_keyboard(buttons, row_width=1)
            
            self.bot.edit_message_reply_markup(
                channel_id,
                message.message_id,
                reply_markup=markup
            )
            
            self.bot.edit_message_text(
                f"✅ Post muvaffaqiyatli yuborildi!\n\nKanal: {channel_id}",
                call.message.chat.id,
                call.message.message_id
            )
            
            del self.temp_data[call.from_user.id]
            
        except Exception as e:
            self.bot.edit_message_text(
                f"❌ Post yuborishda xatolik: {e}",
                call.message.chat.id,
                call.message.message_id
            )

    # ============ QISM POST QILISH ============

    def post_episode_start(self, message):
        if not self.is_admin(message.from_user.id):
            return
        
        animes = self.db.fetch_all('SELECT anime_id, title FROM animes WHERE bot_token=?', (self.token,))
        if not animes:
            self.bot.reply_to(message, "Animelar mavjud emas!")
            return
        
        text = "📺 QISM POST QILISH\nQaysi anime qismini post qilmoqchisiz?\n\n"
        
        buttons = []
        for a in animes[:10]:
            buttons.append((a[1], f"post_ep_anime_{a[0]}"))
        
        button_rows = [[btn] for btn in buttons]
        markup = self.create_inline_keyboard(button_rows, row_width=1)
        
        self.bot.send_message(message.chat.id, text, reply_markup=markup)

    def post_episode_anime(self, call, anime_id):
        eps = self.db.fetch_all('SELECT episode_number FROM episodes WHERE bot_token=? AND anime_id=? ORDER BY episode_number', (self.token, anime_id))
        if not eps:
            self.bot.answer_callback_query(call.id, "Qismlar mavjud emas!")
            return
        
        anime = self.db.fetch_one('SELECT title, status FROM animes WHERE anime_id=?', (anime_id,))
        status_icon = "🟢" if anime[1] == "davom etmoqda" else "🔴"
        
        text = f"📺 {anime[0]} {status_icon}\nQaysi qismni post qilmoqchisiz?\n\n"
        
        buttons = []
        row = []
        for ep in eps[:20]:
            row.append((str(ep[0]), f"post_ep_channel_{anime_id}_{ep[0]}"))
            if len(row) == 5:
                buttons.append(row)
                row = []
        if row:
            buttons.append(row)
        
        markup = self.create_inline_keyboard(buttons, row_width=5)
        
        self.bot.send_message(call.message.chat.id, text, reply_markup=markup)

    def post_episode_to_channel(self, call, anime_id, episode_num):
        channels = self.db.fetch_all('SELECT channel_id, channel_title FROM channels WHERE bot_token=?', (self.token,))
        if not channels:
            self.bot.answer_callback_query(call.id, "❌ Post qilish uchun kanallar mavjud emas!")
            return
        
        text = "Qaysi kanalga post qilamiz?\n\n"
        
        buttons = []
        for ch in channels:
            buttons.append((ch[1], f"confirm_ep_post_{anime_id}_{episode_num}_{ch[0]}"))
        
        button_rows = [[btn] for btn in buttons]
        markup = self.create_inline_keyboard(button_rows, row_width=1)
        
        self.bot.edit_message_text(
            text,
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup
        )

    def confirm_episode_post(self, call, anime_id, episode_num, channel_id):
        try:
            bot_info = self.bot.get_me()
            member = self.bot.get_chat_member(channel_id, bot_info.id)
            if member.status not in ['administrator', 'creator']:
                self.bot.answer_callback_query(
                    call.id, 
                    "❌ Bot kanalda admin emas! Avval botni kanalga admin qiling."
                )
                return
        except:
            self.bot.answer_callback_query(
                call.id,
                "❌ Kanalga ulanishda xatolik."
            )
            return
        
        ep = self.db.fetch_one('''
            SELECT a.title, a.status, e.episode_number, e.file_id, e.caption
            FROM episodes e
            JOIN animes a ON e.anime_id = a.anime_id
            WHERE e.bot_token=? AND e.anime_id=? AND e.episode_number=?
        ''', (self.token, anime_id, episode_num))
        
        if not ep:
            self.bot.answer_callback_query(call.id, "❌ Qism topilmadi!")
            return
        
        status_icon = "🟢" if ep[1] == "davom etmoqda" else "🔴"
        post_text = f"🎬 {ep[0]} {status_icon}\n📺 {ep[2]}-QISM\n\n{ep[4] or ''}"
        
        try:
            message = self.bot.send_video(
                channel_id,
                ep[3],
                caption=post_text
            )
            
            buttons = [("🎬 Tomosha qilish", f"watch_episode_{anime_id}_{episode_num}")]
            markup = self.create_inline_keyboard(buttons, row_width=1)
            
            self.bot.edit_message_reply_markup(
                channel_id,
                message.message_id,
                reply_markup=markup
            )
            
            self.bot.edit_message_text(
                f"✅ Qism muvaffaqiyatli post qilindi!",
                call.message.chat.id,
                call.message.message_id
            )
            
        except Exception as e:
            self.bot.edit_message_text(
                f"❌ Post yuborishda xatolik: {e}",
                call.message.chat.id,
                call.message.message_id
            )

    # ============ STATISTIKA ============

    def show_admin_stats(self, message):
        if not self.is_admin(message.from_user.id):
            return
        stats = self.get_stats()
        today = str(date.today())
        daily = self.db.fetch_one('SELECT new_users, views, episodes_added FROM stats WHERE bot_token=? AND date=?', (self.token, today))
        text = f"""
📊 BATAFSIL STATISTIKA

📈 UMUMIY:
├ 👥 Foydalanuvchilar: {stats['users']}
├ 🎬 Animelar: {stats['animes']}
├ 📺 Qismlar: {stats['episodes']}
├ 👁 Ko'rishlar: {stats['views']}
└ 👑 Adminlar: {stats['admins']}

📅 BUGUNGI:
├ 🆕 Yangi foydalanuvchilar: {daily[0] if daily else 0}
├ 👁 Ko'rishlar: {daily[1] if daily else 0}
└ ➕ Qo'shilgan qismlar: {daily[2] if daily else 0}

⚙️ TEXNIK:
├ 🤖 Bot token: {self.token[:10]}...
└ 🕐 So'nggi faol: {datetime.now().strftime('%Y-%m-%d %H:%M')}
        """
        self.bot.send_message(message.chat.id, text)

    # ============ XABAR YUBORISH ============

    def broadcast_start(self, message):
        if message.from_user.id != self.owner_id:
            return
        users_count = self.db.fetch_one('SELECT COUNT(*) FROM users WHERE bot_token=?', (self.token,))[0]
        msg = self.bot.reply_to(message, f"📢 XABAR YUBORISH\nJami foydalanuvchilar: {users_count}\n\nBarchaga yuboriladigan xabarni yozing yoki media yuboring:")
        self.bot.register_next_step_handler(msg, self.broadcast_message)

    def broadcast_message(self, message):
        users = self.db.fetch_all('SELECT user_id FROM users WHERE bot_token=?', (self.token,))
        if not users:
            self.bot.reply_to(message, "Foydalanuvchilar topilmadi!")
            return
        sent = 0
        failed = 0
        status = self.bot.reply_to(message, "⏳ Xabar yuborilmoqda... 0%")
        total = len(users)
        for i, u in enumerate(users):
            try:
                if message.content_type == 'text':
                    self.bot.send_message(u[0], message.text)
                elif message.content_type == 'photo':
                    self.bot.send_photo(u[0], message.photo[-1].file_id, caption=message.caption)
                elif message.content_type == 'video':
                    self.bot.send_video(u[0], message.video.file_id, caption=message.caption)
                elif message.content_type == 'document':
                    self.bot.send_document(u[0], message.document.file_id, caption=message.caption)
                sent += 1
            except:
                failed += 1
            if (i+1) % 10 == 0:
                percent = int((i+1)/total*100)
                try:
                    self.bot.edit_message_text(f"⏳ Xabar yuborilmoqda... {percent}%", status.chat.id, status.message_id)
                except:
                    pass
        self.bot.edit_message_text(f"✅ Xabar yuborildi!\nYuborildi: {sent}\nXatolik: {failed}", status.chat.id, status.message_id)

    # ============ SOZLAMALAR ============

    def settings_menu(self, message):
        if not self.is_admin(message.from_user.id):
            return
        s = self.db.fetch_one('SELECT * FROM settings WHERE bot_token=?', (self.token,))
        
        force_text = "✅ Yoqilgan" if s and s['force_subscribe'] else "❌ O'chirilgan"
        
        text = f"""
⚙ SOZLAMALAR

1️⃣ Xush kelibsiz xabari:
{s['welcome_message'] if s else "✨ Anime botga xush kelibsiz! ✨"}

2️⃣ Majburiy a'zolik: {force_text}

3️⃣ Maksimal fayl hajmi: {s['max_file_size'] if s else 50} MB

4️⃣ Bot nomi: {s['bot_name'] if s and s['bot_name'] else self.bot.get_me().first_name}

5️⃣ Bot rasmi: {'Mavjud' if s and s['bot_photo'] else "Mavjud emas"}

6️⃣ Bot tili: {s['bot_language'] if s and s['bot_language'] else 'uz'}

7️⃣ Bot turi: {s['bot_type'] if s and s['bot_type'] else 'anime'}

Raqamni tanlang (1-7):
        """
        msg = self.bot.reply_to(message, text)
        self.bot.register_next_step_handler(msg, self.process_settings)

    def process_settings(self, message):
        try:
            ch = int(message.text)
            if ch == 1:
                msg = self.bot.reply_to(message, "Yangi xush kelibsiz xabarini kiriting:")
                self.bot.register_next_step_handler(msg, self.update_welcome)
            elif ch == 2:
                self.toggle_force_subscribe(message)
            elif ch == 3:
                msg = self.bot.reply_to(message, "Maksimal fayl hajmini MB da kiriting (1-2000):")
                self.bot.register_next_step_handler(msg, self.update_max_size)
            elif ch == 4:
                msg = self.bot.reply_to(message, "Yangi bot nomini kiriting:")
                self.bot.register_next_step_handler(msg, self.update_bot_name)
            elif ch == 5:
                msg = self.bot.reply_to(message, "Yangi bot rasmini yuboring:")
                self.bot.register_next_step_handler(msg, self.update_bot_photo)
            elif ch == 6:
                msg = self.bot.reply_to(message, "Yangi bot tilini tanlang (uz/ru/en):")
                self.bot.register_next_step_handler(msg, self.update_bot_language)
            elif ch == 7:
                msg = self.bot.reply_to(message, "Yangi bot turini tanlang (anime/kino):")
                self.bot.register_next_step_handler(msg, self.update_bot_type)
            else:
                self.bot.reply_to(message, "Noto'g'ri tanlov!")
        except:
            self.bot.reply_to(message, "Noto'g'ri format!")

    def update_welcome(self, message):
        self.db.execute('UPDATE settings SET welcome_message=? WHERE bot_token=?', (message.text, self.token))
        self.bot.reply_to(message, "✅ Xabar yangilandi!")

    def toggle_force_subscribe(self, message):
        s = self.db.fetch_one('SELECT force_subscribe FROM settings WHERE bot_token=?', (self.token,))
        new = 0 if s[0] else 1
        self.db.execute('UPDATE settings SET force_subscribe=? WHERE bot_token=?', (new, self.token))
        status = "✅ Yoqildi" if new else "❌ O'chirildi"
        self.bot.reply_to(message, f"Majburiy a'zolik {status}!")

    def update_max_size(self, message):
        try:
            size = int(message.text)
            if 1 <= size <= 2000:
                self.db.execute('UPDATE settings SET max_file_size=? WHERE bot_token=?', (size, self.token))
                self.bot.reply_to(message, f"✅ Maksimal hajm {size} MB qilib belgilandi!")
            else:
                self.bot.reply_to(message, "❌ 1-2000 oralig'ida son kiriting!")
        except:
            self.bot.reply_to(message, "❌ Noto'g'ri format!")

    def update_bot_name(self, message):
        self.db.execute('UPDATE settings SET bot_name=? WHERE bot_token=?', (message.text, self.token))
        self.bot.reply_to(message, f"✅ Bot nomi yangilandi: {message.text}")

    def update_bot_photo(self, message):
        if message.content_type != 'photo':
            self.bot.reply_to(message, "❌ Iltimos, rasm yuboring!")
            return
        photo = message.photo[-1].file_id
        self.db.execute('UPDATE settings SET bot_photo=? WHERE bot_token=?', (photo, self.token))
        self.bot.reply_to(message, "✅ Bot rasmi yangilandi!")

    def update_bot_language(self, message):
        lang = message.text.lower()
        if lang in ['uz', 'ru', 'en']:
            self.db.execute('UPDATE settings SET bot_language=? WHERE bot_token=?', (lang, self.token))
            self.bot.reply_to(message, f"✅ Bot tili {lang} qilib belgilandi!")
        else:
            self.bot.reply_to(message, "❌ Noto'g'ri til! uz, ru, en dan birini tanlang.")

    def update_bot_type(self, message):
        btype = message.text.lower()
        if btype in ['anime', 'kino']:
            self.db.execute('UPDATE settings SET bot_type=? WHERE bot_token=?', (btype, self.token))
            self.bot.reply_to(message, f"✅ Bot turi {btype} qilib belgilandi!")
        else:
            self.bot.reply_to(message, "❌ Noto'g'ri tur! anime yoki kino tanlang.")

    # ============ CHIQISH ============

    def exit_admin(self, message):
        markup = self.create_main_menu()
        self.bot.send_message(message.chat.id, "✅ Admin panelidan chiqildi!", reply_markup=markup)

    # ============ USER FUNKSIYALARI ============

    def handle_text(self, message):
        text = message.text
        
        data = self.temp_data.get(message.from_user.id)
        if data and data.get('action') == 'add_episode':
            self.collect_videos(message)
            return

        if text == "🎬 Animelar":
            self.show_anime_list(message)
        elif text == "🔍 Qidirish":
            self.search_anime_start(message)
        elif text == "🎲 Random":
            self.random_anime(message)
        elif text == "📊 Top":
            self.top_anime(message)
        elif text == "🆕 Yangi qismlar":
            self.latest_episodes(message)
        elif text == "⭐ Sevimlilar":
            self.show_favorites(message)
        elif text == "👤 Profil":
            self.show_profile(message)
        elif text == "❓ Yordam":
            self.handle_help(message)
        elif text == "📝 Media Qo'shish":
            self.add_media_start(message)
        elif text == "➕ Qism Qo'shish":
            self.add_episode_start(message)
        elif text == "✏️ Media Tahrirlash":
            self.edit_media_start(message)
        elif text == "🔄 Qismni Tahrirlash":
            self.edit_episode_start(message)
        elif text == "📊 Statistika":
            self.show_admin_stats(message)
        elif text == "📢 Xabar Yuborish":
            self.broadcast_start(message)
        elif text == "👥 Majburiy A'zo":
            self.force_channels_menu(message)
        elif text == "👑 Admin Qo'shish":
            self.add_admin_start(message)
        elif text == "👑 Admin Chiqarish":
            self.remove_admin_start(message)
        elif text == "📨 Post Qilish":
            self.create_post_start(message)
        elif text == "📺 Qismni Post Qilish":
            self.post_episode_start(message)
        elif text == "🗄 Baza Kanal":
            self.base_channel_start(message)
        elif text == "⚙ Sozlamalar":
            self.settings_menu(message)
        elif text == "❌ Chiqish":
            self.exit_admin(message)
        else:
            self.bot.reply_to(message, "Iltimos, tugmalardan foydalaning yoki /start bosing.")

    def show_anime_list(self, message):
        animes = self.db.fetch_all('SELECT anime_id, title, total_episodes, status FROM animes WHERE bot_token=? ORDER BY created_at DESC LIMIT 20', (self.token,))
        if not animes:
            self.bot.reply_to(message, "Hozircha animelar mavjud emas!")
            return
        text = "📺 ANIMELAR:\n\n"
        
        buttons = []
        for a in animes:
            status_icon = "🟢" if a[3] == "davom etmoqda" else "🔴"
            buttons.append((f"{status_icon} {a[1]} ({a[2]} qism)", f"anime_{a[0]}"))
        
        button_rows = [[btn] for btn in buttons]
        markup = self.create_inline_keyboard(button_rows, row_width=1)
        
        self.bot.send_message(message.chat.id, text, reply_markup=markup)

    def search_anime_start(self, message):
        msg = self.bot.reply_to(message, "🔍 Qidirilayotgan anime nomini kiriting:")
        self.bot.register_next_step_handler(msg, self.search_anime)

    def search_anime(self, message):
        query = message.text.lower()
        animes = self.db.fetch_all('SELECT anime_id, title, total_episodes, status FROM animes WHERE bot_token=? AND LOWER(title) LIKE ? LIMIT 10', (self.token, f'%{query}%'))
        if not animes:
            self.bot.reply_to(message, f"'{query}' bo'yicha hech narsa topilmadi!")
            return
        text = f"🔍 '{query}' bo'yicha natijalar:\n\n"
        
        buttons = []
        for a in animes:
            status_icon = "🟢" if a[3] == "davom etmoqda" else "🔴"
            buttons.append((f"{status_icon} {a[1]}", f"anime_{a[0]}"))
        
        button_rows = [[btn] for btn in buttons]
        markup = self.create_inline_keyboard(button_rows, row_width=1)
        
        self.bot.send_message(message.chat.id, text, reply_markup=markup)

    def random_anime(self, message):
        anime = self.db.fetch_one('SELECT anime_id, title FROM animes WHERE bot_token=? ORDER BY RANDOM() LIMIT 1', (self.token,))
        if not anime:
            self.bot.reply_to(message, "Animelar mavjud emas!")
            return
        self.show_anime_details(message, anime[0])

    def top_anime(self, message):
        animes = self.db.fetch_all('''
            SELECT a.anime_id, a.title, a.total_episodes, a.status, COALESCE(a.views, 0) as views
            FROM animes a
            WHERE a.bot_token=?
            ORDER BY views DESC, a.total_episodes DESC
            LIMIT 10
        ''', (self.token,))
        if not animes:
            self.bot.reply_to(message, "Animelar mavjud emas!")
            return
        text = "🏆 TOP 10 ANIMELAR:\n\n"
        
        buttons = []
        for i, a in enumerate(animes, 1):
            status_icon = "🟢" if a[3] == "davom etmoqda" else "🔴"
            text += f"{i}. {status_icon} {a[1]} - {a[2]} qism\n"
            buttons.append((f"{i}. {a[1]}", f"anime_{a[0]}"))
        
        button_rows = [[btn] for btn in buttons]
        markup = self.create_inline_keyboard(button_rows, row_width=1)
        
        self.bot.send_message(message.chat.id, text, reply_markup=markup)

    def latest_episodes(self, message):
        eps = self.db.fetch_all('''
            SELECT e.anime_id, a.title, a.status, e.episode_number
            FROM episodes e
            JOIN animes a ON e.anime_id = a.anime_id
            WHERE e.bot_token=?
            ORDER BY e.id DESC LIMIT 10
        ''', (self.token,))
        if not eps:
            self.bot.reply_to(message, "Hozircha qismlar mavjud emas!")
            return
        text = "🆕 SO'NGI QISMLAR:\n\n"
        
        buttons = []
        for e in eps:
            status_icon = "🟢" if e[2] == "davom etmoqda" else "🔴"
            buttons.append((f"{status_icon} {e[1]} - {e[3]}-qism", f"episode_{e[0]}_{e[3]}"))
        
        button_rows = [[btn] for btn in buttons]
        markup = self.create_inline_keyboard(button_rows, row_width=1)
        
        self.bot.send_message(message.chat.id, text, reply_markup=markup)

    def show_favorites(self, message):
        uid = message.from_user.id
        favs = self.db.fetch_all('''
            SELECT a.anime_id, a.title, a.status
            FROM favorites f
            JOIN animes a ON f.anime_id = a.anime_id
            WHERE f.bot_token=? AND f.user_id=?
        ''', (self.token, uid))
        if not favs:
            self.bot.reply_to(message, "⭐ Sevimlilar ro'yxati bo'sh!")
            return
        text = "⭐ SEVIMLI ANIMELAR:\n\n"
        
        buttons = []
        for f in favs:
            status_icon = "🟢" if f[2] == "davom etmoqda" else "🔴"
            buttons.append((f"{status_icon} {f[1]}", f"anime_{f[0]}"))
        
        button_rows = [[btn] for btn in buttons]
        markup = self.create_inline_keyboard(button_rows, row_width=1)
        
        self.bot.send_message(message.chat.id, text, reply_markup=markup)

    def show_profile(self, message):
        uid = message.from_user.id
        user = self.db.fetch_one('SELECT joined_at, last_active FROM users WHERE bot_token=? AND user_id=?', (self.token, uid))
        fav_count = self.db.fetch_one('SELECT COUNT(*) FROM favorites WHERE bot_token=? AND user_id=?', (self.token, uid))[0]
        watch_count = self.db.fetch_one('SELECT COUNT(*) FROM watch_history WHERE bot_token=? AND user_id=?', (self.token, uid))[0]
        
        if user:
            joined = user[0][:16] if user[0] else 'Nomaʼlum'
            last = user[1][:16] if user[1] else 'Nomaʼlum'
        else:
            joined = 'Nomaʼlum'
            last = 'Nomaʼlum'
        
        text = f"""
👤 PROFIL

ID: {uid}
Ism: {message.from_user.first_name}
Username: @{message.from_user.username or 'mavjud emas'}
Qo'shilgan: {joined}
Oxirgi faol: {last}

⭐ Sevimlilar: {fav_count}
👁 Ko'rilgan: {watch_count}
        """
        
        buttons = [
            ("⭐ Sevimlilar", "favorites"),
            ("⬅️ Orqaga", "back_to_main")
        ]
        markup = self.create_inline_keyboard(buttons, row_width=2)
        
        self.bot.send_message(message.chat.id, text, reply_markup=markup)

    def show_anime_details(self, message, anime_id):
        anime = self.db.fetch_one('SELECT title, description, genre, release_year, total_episodes, poster_file_id, status FROM animes WHERE bot_token=? AND anime_id=?', (self.token, anime_id))
        if not anime:
            self.bot.reply_to(message, "Anime topilmadi!")
            return
        eps = self.db.fetch_all('SELECT episode_number FROM episodes WHERE bot_token=? AND anime_id=? ORDER BY episode_number', (self.token, anime_id))
        status_icon = "🟢" if anime[6] == "davom etmoqda" else "🔴"
        text = f"""
🎬 {anime[0]} {status_icon}
📝 {anime[1] or 'Tavsif mavjud emas'}
🏷 {anime[2] or 'Nomaʼlum'}
📅 {anime[3] or 'Nomaʼlum'}
📺 {anime[4]} qism
        """
        
        buttons = []
        if eps:
            row = []
            for e in eps[:10]:
                row.append((str(e[0]), f"episode_{anime_id}_{e[0]}"))
                if len(row) == 5:
                    buttons.append(row)
                    row = []
            if row:
                buttons.append(row)
        else:
            text += "\n❌ Hali qismlar mavjud emas."
        
        buttons.append([("⭐ Sevimlilarga qo'shish", f"fav_{anime_id}")])
        
        markup = self.create_inline_keyboard(buttons, row_width=5)
        
        if anime[5]:
            self.bot.send_photo(message.chat.id, anime[5], caption=text, reply_markup=markup)
        else:
            self.bot.send_message(message.chat.id, text, reply_markup=markup)

    def send_episode(self, call, anime_id, ep_num):
        ep = self.db.fetch_one('SELECT file_id, caption FROM episodes WHERE bot_token=? AND anime_id=? AND episode_number=?', (self.token, anime_id, ep_num))
        if not ep:
            self.bot.answer_callback_query(call.id, "Qism topilmadi!")
            return
        self.db.execute('UPDATE episodes SET views=views+1 WHERE bot_token=? AND anime_id=? AND episode_number=?', (self.token, anime_id, ep_num))
        self.db.execute('UPDATE animes SET views=views+1 WHERE bot_token=? AND anime_id=?', (self.token, anime_id))
        
        uid = call.from_user.id
        now = str(datetime.now())
        self.db.execute('INSERT OR IGNORE INTO watch_history (bot_token, user_id, anime_id, episode_number, watched_at) VALUES (?, ?, ?, ?, ?)',
                        (self.token, uid, anime_id, ep_num, now))
        
        buttons = []
        nav_row = []
        
        prev = self.db.fetch_one('SELECT episode_number FROM episodes WHERE bot_token=? AND anime_id=? AND episode_number=?', (self.token, anime_id, ep_num-1))
        nxt = self.db.fetch_one('SELECT episode_number FROM episodes WHERE bot_token=? AND anime_id=? AND episode_number=?', (self.token, anime_id, ep_num+1))
        
        if prev:
            nav_row.append(("⬅️ Oldingi", f"episode_{anime_id}_{ep_num-1}"))
        nav_row.append(("📋 Qismlar", f"anime_{anime_id}"))
        if nxt:
            nav_row.append(("Keyingi ➡️", f"episode_{anime_id}_{ep_num+1}"))
        
        buttons.append(nav_row)
        buttons.append([("⭐ Sevimlilarga qo'shish", f"fav_{anime_id}")])
        
        markup = self.create_inline_keyboard(buttons, row_width=3)
        
        self.bot.send_video(call.message.chat.id, ep[0], caption=ep[1], reply_markup=markup)

    # ============ CALLBACK HANDLER ============

    def handle_callback(self, call):
        data = call.data
        try:
            if data == "check_subscription":
                user_id = call.from_user.id
                if self.check_force_subscription(user_id):
                    self.bot.answer_callback_query(call.id, "✅ A'zolik tasdiqlandi!")
                    self.handle_start(call.message)
                else:
                    self.bot.answer_callback_query(call.id, "❌ Hali a'zo emassiz!")
                return

            elif data == "back_to_main":
                self.handle_start(call.message)
                return

            elif data == "favorites":
                self.show_favorites(call.message)
                return

            elif data.startswith("anime_"):
                anime_id = data.replace("anime_", "")
                self.show_anime_details(call.message, anime_id)
            elif data.startswith("episode_"):
                parts = data.split("_")
                anime_id = parts[1]
                ep_num = int(parts[2])
                self.send_episode(call, anime_id, ep_num)
            elif data.startswith("fav_"):
                anime_id = data.replace("fav_", "")
                self.toggle_favorite(call, anime_id)
            elif data.startswith("select_anime_"):
                anime_id = data.replace("select_anime_", "")
                anime = self.db.fetch_one('SELECT title FROM animes WHERE bot_token=? AND anime_id=?', (self.token, anime_id))
                if anime:
                    self.start_episode_collection(call.message, anime_id, anime[0])
                else:
                    self.bot.answer_callback_query(call.id, "Anime topilmadi!")
            elif data.startswith("edit_anime_"):
                anime_id = data.replace("edit_anime_", "")
                self.handle_edit_anime(call, anime_id)
            elif data.startswith("edit_episodes_"):
                anime_id = data.replace("edit_episodes_", "")
                self.handle_edit_episodes(call, anime_id)
            elif data.startswith("edit_ep_"):
                parts = data.split("_")
                anime_id = parts[2]
                ep_num = int(parts[3])
                self.handle_edit_single_episode(call, anime_id, ep_num)
            elif data.startswith("confirm_del_"):
                parts = data.split("_")
                anime_id = parts[2]
                ep_num = int(parts[3])
                self.delete_episode(call, anime_id, ep_num)
            elif data == "cancel_del":
                self.bot.answer_callback_query(call.id, "Bekor qilindi")
                self.bot.delete_message(call.message.chat.id, call.message.message_id)
            elif data == "add_channel":
                self.add_channel_start(call)
            elif data == "remove_channel":
                self.remove_channel_start(call)
            elif data.startswith("del_channel_"):
                ch_id = int(data.replace("del_channel_", ""))
                self.delete_channel(call, ch_id)
            elif data.startswith("remove_admin_"):
                user_id = int(data.replace("remove_admin_", ""))
                self.confirm_remove_admin(call, user_id)
            elif data.startswith("post_to_channel_"):
                channel_id = data.replace("post_to_channel_", "")
                self.post_to_channel(call, channel_id)
            elif data.startswith("confirm_post_"):
                channel_id = data.replace("confirm_post_", "")
                self.confirm_post(call, channel_id)
            elif data == "cancel_post":
                self.bot.answer_callback_query(call.id, "Bekor qilindi")
                self.bot.edit_message_text("Post bekor qilindi!", call.message.chat.id, call.message.message_id)
            elif data.startswith("post_ep_anime_"):
                anime_id = data.replace("post_ep_anime_", "")
                self.post_episode_anime(call, anime_id)
            elif data.startswith("post_ep_channel_"):
                parts = data.split("_")
                anime_id = parts[3]
                ep_num = int(parts[4])
                self.post_episode_to_channel(call, anime_id, ep_num)
            elif data.startswith("confirm_ep_post_"):
                parts = data.split("_")
                anime_id = parts[3]
                ep_num = int(parts[4])
                channel_id = parts[5]
                self.confirm_episode_post(call, anime_id, ep_num, channel_id)
            elif data.startswith("watch_anime_"):
                anime_id = data.replace("watch_anime_", "")
                self.bot.answer_callback_query(call.id, url=f"https://t.me/{self.bot.get_me().username}?start=anime_{anime_id}")
            elif data.startswith("watch_episode_"):
                parts = data.split("_")
                anime_id = parts[2]
                ep_num = parts[3]
                self.bot.answer_callback_query(call.id, url=f"https://t.me/{self.bot.get_me().username}?start=episode_{anime_id}_{ep_num}")
            elif data == "confirm_base_channel":
                self.confirm_base_channel(call)
            elif data == "cancel_base_channel":
                self.cancel_base_channel(call)
            self.bot.answer_callback_query(call.id)
        except Exception as e:
            logger.error(f"Callback xatosi: {e}")
            self.bot.answer_callback_query(call.id, "Xatolik yuz berdi!")

    def toggle_favorite(self, call, anime_id):
        uid = call.from_user.id
        exists = self.db.fetch_one('SELECT id FROM favorites WHERE bot_token=? AND user_id=? AND anime_id=?', (self.token, uid, anime_id))
        if exists:
            self.db.execute('DELETE FROM favorites WHERE bot_token=? AND user_id=? AND anime_id=?', (self.token, uid, anime_id))
            self.bot.answer_callback_query(call.id, "❌ Sevimlilardan olib tashlandi")
        else:
            now = str(datetime.now())
            self.db.execute('INSERT INTO favorites (bot_token, user_id, anime_id, added_at) VALUES (?, ?, ?, ?)',
                            (self.token, uid, anime_id, now))
            self.bot.answer_callback_query(call.id, "✅ Sevimlilarga qo'shildi")

    # ============ YORDAMCHI FUNKSIYALAR ============

    def save_user(self, message):
        uid = message.from_user.id
        username = message.from_user.username or ""
        first_name = message.from_user.first_name or ""
        existing = self.db.fetch_one('SELECT id FROM users WHERE bot_token=? AND user_id=?', (self.token, uid))
        now = str(datetime.now())
        if existing:
            self.db.execute('UPDATE users SET last_active=? WHERE bot_token=? AND user_id=?', (now, self.token, uid))
        else:
            self.db.execute('INSERT INTO users (bot_token, user_id, username, first_name, joined_at, last_active) VALUES (?, ?, ?, ?, ?, ?)',
                            (self.token, uid, username, first_name, now, now))
            today = str(date.today())
            stat = self.db.fetch_one('SELECT id FROM stats WHERE bot_token=? AND date=?', (self.token, today))
            if stat:
                self.db.execute('UPDATE stats SET new_users=new_users+1 WHERE bot_token=? AND date=?', (self.token, today))
            else:
                self.db.execute('INSERT INTO stats (bot_token, date, new_users) VALUES (?, ?, ?)', (self.token, today, 1))

    def is_admin(self, user_id):
        if user_id == self.owner_id:
            return True
        admin = self.db.fetch_one('SELECT id FROM admins WHERE bot_token=? AND user_id=?', (self.token, user_id))
        return admin is not None

    def get_total_anime(self):
        return self.db.fetch_one('SELECT COUNT(*) FROM animes WHERE bot_token=?', (self.token,))[0]

    def get_total_episodes(self):
        return self.db.fetch_one('SELECT COUNT(*) FROM episodes WHERE bot_token=?', (self.token,))[0]

    def get_total_users(self):
        return self.db.fetch_one('SELECT COUNT(*) FROM users WHERE bot_token=?', (self.token,))[0]

    def get_stats(self):
        users = self.db.fetch_one('SELECT COUNT(*) FROM users WHERE bot_token=?', (self.token,))[0]
        animes = self.db.fetch_one('SELECT COUNT(*) FROM animes WHERE bot_token=?', (self.token,))[0]
        episodes = self.db.fetch_one('SELECT COUNT(*) FROM episodes WHERE bot_token=?', (self.token,))[0]
        views = self.db.fetch_one('SELECT SUM(views) FROM episodes WHERE bot_token=?', (self.token,))[0] or 0
        admins = self.db.fetch_one('SELECT COUNT(*) FROM admins WHERE bot_token=?', (self.token,))[0]
        return {'users': users, 'animes': animes, 'episodes': episodes, 'views': views, 'admins': admins}

    def run(self):
        try:
            logger.info(f"Anime bot ishga tushdi: {self.token[:10]}...")
            self.bot.infinity_polling(timeout=60, long_polling_timeout=60)
        except Exception as e:
            logger.error(f"Bot xatosi: {e}")

# ============================================
# ASOSIY BOT
# ============================================

class MainBot:
    def __init__(self):
        self.token = MAIN_BOT_TOKEN
        self.owner_id = OWNER_ID
        self.bot = telebot.TeleBot(self.token)
        self.manager = BotManager()
        self.db = Database()
        self.setup_handlers()

    def setup_handlers(self):
        @self.bot.message_handler(commands=['start'])
        def start(message):
            self.handle_start(message)

        @self.bot.message_handler(func=lambda message: True)
        def text(message):
            self.handle_text(message)

    def handle_start(self, message):
        username = message.from_user.username
        user_info = f"@{username}" if username else message.from_user.first_name
        
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
        buttons = [
            [
                types.KeyboardButton("🤖 Anime Bot Yaratish"),
                types.KeyboardButton("📋 Mening Botlarim")
            ],
            [
                types.KeyboardButton("❓ Yordam")
            ]
        ]
        for row in buttons:
            markup.row(*row)
        
        self.bot.send_message(
            message.chat.id,
            f"Assalomu alaykum {user_info}!\nBu bot orqali o'zingizning anime botingizni yaratishingiz mumkin.\nBot yaratish uchun @BotFather dan token oling.",
            reply_markup=markup
        )

    def handle_text(self, message):
        if message.text == "🤖 Anime Bot Yaratish":
            self.ask_bot_details(message)
        elif message.text == "📋 Mening Botlarim":
            self.my_bots(message)
        elif message.text == "❓ Yordam":
            self.help(message)

    def ask_bot_details(self, message):
        """Bot yaratish uchun avval ma'lumotlarni so'rash"""
        self.temp_data[message.from_user.id] = {'step': 'bot_type'}
        
        text = """
🤖 ANIME BOT YARATISH

Bot yaratish uchun quyidagi ma'lumotlarni kiriting:

1️⃣ Bot turi: anime (🎬) yoki kino (🎥)
2️⃣ Bot tili: uz (🇺🇿), ru (🇷🇺), en (🇺🇸)
3️⃣ Xush kelibsiz xabari (ixtiyoriy)
4️⃣ Bot rasmi (ixtiyoriy)

Avval bot turini tanlang (anime/kino):
        """
        
        msg = self.bot.reply_to(message, text)
        self.bot.register_next_step_handler(msg, self.get_bot_type)

    def get_bot_type(self, message):
        bot_type = message.text.lower()
        if bot_type not in ['anime', 'kino']:
            self.bot.reply_to(message, "❌ Noto'g'ri tur! Iltimos, 'anime' yoki 'kino' yozing.")
            return
        
        self.temp_data[message.from_user.id] = {
            'step': 'bot_language',
            'bot_type': bot_type
        }
        
        msg = self.bot.reply_to(
            message,
            "✅ Bot turi qabul qilindi!\n\nEndi bot tilini tanlang (uz/ru/en):"
        )
        self.bot.register_next_step_handler(msg, self.get_bot_language)

    def get_bot_language(self, message):
        language = message.text.lower()
        if language not in ['uz', 'ru', 'en']:
            self.bot.reply_to(message, "❌ Noto'g'ri til! Iltimos, 'uz', 'ru' yoki 'en' yozing.")
            return
        
        data = self.temp_data.get(message.from_user.id, {})
        data['step'] = 'welcome_message'
        data['bot_language'] = language
        self.temp_data[message.from_user.id] = data
        
        msg = self.bot.reply_to(
            message,
            "✅ Bot tili qabul qilindi!\n\nEndi xush kelibsiz xabarini kiriting (yoki /skip):"
        )
        self.bot.register_next_step_handler(msg, self.get_welcome_message)

    def get_welcome_message(self, message):
        data = self.temp_data.get(message.from_user.id, {})
        
        if message.text == "/skip":
            welcome = "✨ Anime botga xush kelibsiz! ✨"
        else:
            welcome = message.text
        
        data['step'] = 'bot_photo'
        data['welcome_message'] = welcome
        self.temp_data[message.from_user.id] = data
        
        msg = self.bot.reply_to(
            message,
            "✅ Xush kelibsiz xabari qabul qilindi!\n\nEndi bot rasmini yuboring (yoki /skip):"
        )
        self.bot.register_next_step_handler(msg, self.get_bot_photo)

    def get_bot_photo(self, message):
        data = self.temp_data.get(message.from_user.id, {})
        
        if message.text == "/skip":
            # Rasm yo'q, to'g'ridan-to'g'ri token so'rashga o'tamiz
            msg = self.bot.reply_to(
                message,
                "✅ Barcha ma'lumotlar qabul qilindi!\n\nEndi @BotFather dan olgan bot tokeningizni yuboring:"
            )
            self.bot.register_next_step_handler(msg, self.create_bot_with_details, data)
            return
        
        if message.content_type != 'photo':
            self.bot.reply_to(message, "❌ Iltimos, rasm yuboring yoki /skip bosing!")
            self.bot.register_next_step_handler(message, self.get_bot_photo)
            return
        
        data['bot_photo'] = message.photo[-1].file_id
        self.temp_data[message.from_user.id] = data
        
        msg = self.bot.reply_to(
            message,
            "✅ Bot rasmi qabul qilindi!\n\nEndi @BotFather dan olgan bot tokeningizni yuboring:"
        )
        self.bot.register_next_step_handler(msg, self.create_bot_with_details, data)

    def create_bot_with_details(self, message, data):
        token = message.text.strip()
        uid = message.from_user.id
        
        try:
            test = telebot.TeleBot(token)
            info = test.get_me()
            
            # Bot yaratish
            if self.manager.create_bot(token, uid, info.username, info.first_name, 
                                       data.get('bot_type', 'anime'), 
                                       data.get('bot_language', 'uz')):
                
                # Sozlamalarni yangilash
                settings_data = {}
                if 'welcome_message' in data:
                    settings_data['welcome_message'] = data['welcome_message']
                if 'bot_photo' in data:
                    settings_data['bot_photo'] = data['bot_photo']
                
                if settings_data:
                    for key, value in settings_data.items():
                        self.db.execute(f'UPDATE settings SET {key}=? WHERE bot_token=?', (value, token))
                
                self.bot.reply_to(
                    message,
                    f"✅ Bot muvaffaqiyatli yaratildi!\n\n"
                    f"🤖 Bot: @{info.username}\n"
                    f"📝 Nomi: {info.first_name}\n"
                    f"🎬 Turi: {data.get('bot_type', 'anime')}\n"
                    f"🌐 Tili: {data.get('bot_language', 'uz')}\n"
                    f"🔑 Token: {token}\n\n"
                    f"Botingizga /admin yozib ishga tushiring!"
                )
            else:
                self.bot.reply_to(message, "❌ Bot yaratilmadi!")
                
        except Exception as e:
            self.bot.reply_to(message, f"❌ Xatolik: {e}")
        
        # Vaqtinchalik ma'lumotlarni tozalash
        if message.from_user.id in self.temp_data:
            del self.temp_data[message.from_user.id]

    def my_bots(self, message):
        uid = message.from_user.id
        bots = self.manager.get_user_bots(uid)
        if not bots:
            self.bot.reply_to(message, "Sizda hali botlar mavjud emas!")
            return
        text = "SIZNING BOTLARINGIZ:\n\n"
        for i, b in enumerate(bots, 1):
            status_icon = "✅" if b[3] == "active" else "❌"
            type_icon = "🎬" if b[4] == "anime" else "🎥"
            text += f"{i}. {status_icon} {type_icon} {b[0]} (@{b[1]})\n   📅 {b[2][:16]}\n\n"
        self.bot.send_message(message.chat.id, text)

    def help(self, message):
        username = message.from_user.username
        user_info = f"@{username}" if username else message.from_user.first_name
        text = f"""
❓ YORDAM

👤 Siz: {user_info}
🆔 ID: {message.from_user.id}

🤖 Bot yaratish:
1. @BotFather ga o'ting
2. /newbot yozing
3. Bot nomini tanlang
4. Bot username ni tanlang
5. Berilgan tokenni nusxalang
6. Bu botda "🤖 Anime Bot Yaratish" tugmasini bosing
7. Bot turini tanlang (anime/kino)
8. Bot tilini tanlang (uz/ru/en)
9. Xush kelibsiz xabarini yozing (ixtiyoriy)
10. Bot rasmini yuboring (ixtiyoriy)
11. Tokenni yuboring

📋 Mening Botlarim - Yaratgan botlaringiz ro'yxati
❓ Yordam - Bu yordam oynasi

👑 Owner: @{self.bot.get_me().username}
        """
        self.bot.reply_to(message, text)

    def run(self):
        logger.info("Asosiy bot ishga tushdi")
        self.bot.infinity_polling()

# ============================================
# BOTNI ISHGA TUSHIRISH
# ============================================

if __name__ == "__main__":
    print("=" * 60)
    print("🎌 ANIME BOT YARATUVCHI BOT v25.0 - HAR XIL TOKEN UCHUN HAR XIL BOT")
    print("=" * 60)
    print(f"🤖 Bot token: {MAIN_BOT_TOKEN[:10]}...")
    print(f"👑 Owner ID: {OWNER_ID}")
    print("=" * 60)
    print("⚡ Bot ishga tushmoqda...")
    print("📋 YANGI FUNKSIYALAR:")
    print("   • Bot yaratishda AVVALGI MA'LUMOTLAR so'raladi")
    print("   • Bot turi: anime (🎬) yoki kino (🎥)")
    print("   • Bot tili: uz (🇺🇿), ru (🇷🇺), en (🇺🇸)")
    print("   • Xush kelibsiz xabari (ixtiyoriy)")
    print("   • Bot rasmi (ixtiyoriy)")
    print("   • HAR XIL TOKEN UCHUN HAR XIL BOT tayyorlanadi")
    print("   • Admin qo'shish va chiqarish")
    print("   • Moslashuvchan tugmalar")
    print("   • Bazadagi botlarni saqlash")
    print("=" * 60)

    try:
        main_bot = MainBot()
        main_bot.run()
    except KeyboardInterrupt:
        print("\n❌ Bot to'xtatildi")
        try:
            if 'main_bot' in locals() and hasattr(main_bot, 'db'):
                main_bot.db.close()
        except:
            pass
    except Exception as e:
        print(f"\n❌ Xatolik: {e}")
        traceback.print_exc()
