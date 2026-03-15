#!/usr/bin/env python3
# =============================================================================
#  SimpleTasks88 Telegram Bot  —  bot.py  (single file, full version)
#  Target : https://simpletasks88.com
#  UI Ref : BD BOT screenshot
#  Compat : Termux (Android) | Linux | VPS
#
#  Install:
#    pip install python-telegram-bot==20.7 selenium webdriver-manager \
#                beautifulsoup4 requests pycryptodome lxml
#  Run:
#    export BOT_TOKEN="your_token"
#    python bot.py
# =============================================================================

import os, re, json, time, sqlite3, logging, asyncio, html
from datetime        import datetime
from base64          import b64encode, b64decode

from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
    ReplyKeyboardMarkup, KeyboardButton, BotCommand,
    ReplyKeyboardRemove
)
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

from selenium                          import webdriver
from selenium.webdriver.common.by      import By
from selenium.webdriver.common.keys    import Keys
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui     import WebDriverWait
from selenium.webdriver.support        import expected_conditions as EC
from selenium.common.exceptions        import (
    TimeoutException, NoSuchElementException, WebDriverException
)

from Crypto.Cipher      import AES
from Crypto.Util.Padding import pad, unpad
from bs4                 import BeautifulSoup
import requests

# ═════════════════════════════════════════════════════════════════════════════
#  CONFIG
# ═════════════════════════════════════════════════════════════════════════════
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8623879378:AAHIUsSVonLA3j7zr1T0mG1lmFpgX8JhlBE")
SITE_URL  = "https://simpletasks88.com"
DB_PATH   = "simpletasks_bot.db"
_raw_key  = os.environ.get("AES_KEY", "SimpleTaskKey!!1").encode()
AES_KEY   = (_raw_key + b'\x00' * 16)[:16]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

# Conversation flow keys
FLOW_LOGIN_ID   = "login_id"
FLOW_LOGIN_PASS = "login_pass"
FLOW_ADD_PHONE  = "add_phone"
FLOW_SEND_SMS   = "send_sms"
FLOW_OTP        = "otp"

# ═════════════════════════════════════════════════════════════════════════════
#  LANGUAGE STRINGS  (Bangla + English)
# ═════════════════════════════════════════════════════════════════════════════
S = {
"en": {
  # ── welcome / login ──────────────────────────────────────────────────────
  "lang_select"   : "👋 *Welcome to SimpleTasks88 Bot!*\nChoose your language:",
  "login_gate"    : "🔒 Please *Login* first to access all features.",
  "login_id"      : "📱 Enter your *Phone Number or Email*:",
  "login_pass"    : "🔑 Enter your *Password*:\n_(will be deleted immediately)_",
  "logging_in"    : "⏳ Logging in…",
  "login_ok"      : (
        "✅ *Login Successful!*\n\n"
        "📱 Account: `{account}`\n"
        "🔗 Referral ID: `{referral}`\n"
        "💰 Balance: `{balance}`"
  ),
  "login_fail"    : "❌ Login failed.\n`{}`",
  "not_logged"    : "🔒 You are not logged in. Tap *🔐 Login* below.",
  "loading"       : "⏳ Loading…",
  "error"         : "❌ Error: `{}`",
  "logout_ok"     : "👋 Logged out successfully.",
  "session_exp"   : "⚠️ Session expired. Please login again.",
  # ── account / profile ────────────────────────────────────────────────────
  "account"       : (
        "👤 *Your Account*\n\n"
        "💰 Balance: `{balance}`\n"
        "📱 Account No: `{account}`\n"
        "📦 Package: `{package}`\n\n"
        "🔗 Referral: `{referral_info}`\n"
        "🔗 Your Link: `{ref_link}`"
  ),
  "profile_full"  : (
        "👤 *Profile Details*\n\n"
        "💰 Balance: `{balance}`\n"
        "📱 Account: `{account}`\n"
        "📦 Package: `{package}`\n"
        "📋 Tasks Completed: `{tasks_done}`\n"
        "📋 Tasks Pending: `{tasks_pending}`\n"
        "💵 Total Earned: `{earned}`\n"
        "🔗 Referral ID: `{referral}`\n"
        "📅 Member Since: `{joined}`"
  ),
  # ── stats ────────────────────────────────────────────────────────────────
  "stats"         : (
        "📊 *Statistics*\n\n"
        "💰 Balance: `{balance}`\n"
        "✅ Tasks Done Today: `{daily}`\n"
        "📋 Total Tasks: `{total}`\n"
        "💵 Total Earned: `{earned}`\n"
        "📦 Active Package: `{package}`"
  ),
  # ── package ──────────────────────────────────────────────────────────────
  "pkg_active"    : (
        "⚠️ *You already have an Active Package!*\n\n"
        "📦 Package: `{package}`\n"
        "📅 Expires: `{expires}`\n\n"
        "_You cannot purchase a new package while one is active._"
  ),
  "pkg_list"      : "📦 *Available Packages*\n\nChoose a package to buy:",
  "pkg_bought"    : "✅ Package *{name}* purchased successfully!",
  "pkg_fail"      : "❌ Package purchase failed. `{}`",
  # ── phone / sms ──────────────────────────────────────────────────────────
  "add_phone_ask" : "📱 Enter the phone number to add\n_(with country code, e.g. +8801XXXXXXXXX)_:",
  "sms_ask"       : "📱 Enter phone number to send verification code\n_(e.g. +8801XXXXXXXXX)_:",
  "otp_ask"       : "🔢 Enter the OTP / verification code you received:",
  "otp_ok"        : "✅ OTP submitted successfully!",
  "otp_fail"      : "❌ OTP failed. `{}`",
  "phone_added"   : "✅ Phone number added!\n\n📱 `{}`",
  "phone_add_fail": "❌ Could not add phone. `{}`",
  # ── send sms animation ───────────────────────────────────────────────────
  "sms_sending_1" : "📤 Sending to format *1/4*…\n`{}`",
  "sms_sending_2" : "📤 Sending to format *2/4*…\n`{}`",
  "sms_sending_3" : "📤 Sending to format *3/4*…\n`{}`",
  "sms_sending_4" : "📤 Sending to format *4/4*…\n`{}`",
  "sms_result"    : (
        "📊 *Send Message Results:*\n\n"
        "📱 `{f1}` | {r1}\n"
        "📱 `{f2}` | {r2}\n"
        "📱 `{f3}` | {r3}\n"
        "📱 `{f4}` | {r4}"
  ),
  # ── tasks ────────────────────────────────────────────────────────────────
  "tasks_hdr"     : "📋 *Available Tasks*\n_(tap to start)_\n\n{}",
  "no_tasks"      : "ℹ️ No tasks available right now.",
  "task_ok"       : "✅ Task started: *{}*",
  "task_fail"     : "❌ Could not start task. `{}`",
  # ── buttons (Reply keyboard — always visible) ─────────────────────────────
  "btn_login"     : "🔐 Login",
  "btn_account"   : "👤 My Account",
  "btn_add_num"   : "➕ Add Number",
  "btn_send_msg"  : "📨 Send Message",
  "btn_stats"     : "📊 Check Stats",
  "btn_pkg"       : "📦 Buy Package",
  # ── inline buttons ────────────────────────────────────────────────────────
  "ibtn_back"     : "🔙 Back",
  "ibtn_refresh"  : "🔄 Refresh",
  "ibtn_logout"   : "🚪 Logout",
  "ibtn_otp"      : "🔢 Enter OTP",
  "ibtn_profile"  : "👤 Full Profile",
  "ibtn_tasks"    : "📋 Tasks",
  "ibtn_lang"     : "🌐 Language",
},
"bn": {
  "lang_select"   : "👋 *SimpleTasks88 বটে স্বাগতম!*\nআপনার ভাষা বেছে নিন:",
  "login_gate"    : "🔒 সমস্ত ফিচার ব্যবহার করতে প্রথমে *লগইন* করুন।",
  "login_id"      : "📱 আপনার *ফোন নম্বর বা ইমেইল* লিখুন:",
  "login_pass"    : "🔑 আপনার *পাসওয়ার্ড* লিখুন:\n_(সাথে সাথে মুছে দেওয়া হবে)_",
  "logging_in"    : "⏳ লগইন হচ্ছে…",
  "login_ok"      : (
        "✅ *লগইন সফল হয়েছে!*\n\n"
        "📱 একাউন্ট: `{account}`\n"
        "🔗 রেফারেল ID: `{referral}`\n"
        "💰 ব্যালেন্স: `{balance}`"
  ),
  "login_fail"    : "❌ লগইন ব্যর্থ।\n`{}`",
  "not_logged"    : "🔒 আপনি লগইন করেননি। নিচে *🔐 লগইন* চাপুন।",
  "loading"       : "⏳ লোড হচ্ছে…",
  "error"         : "❌ ত্রুটি: `{}`",
  "logout_ok"     : "👋 সফলভাবে লগআউট হয়েছে।",
  "session_exp"   : "⚠️ সেশন শেষ। আবার লগইন করুন।",
  "account"       : (
        "👤 *আপনার একাউন্ট*\n\n"
        "💰 ব্যালেন্স: `{balance}`\n"
        "📱 একাউন্ট নং: `{account}`\n"
        "📦 প্যাকেজ: `{package}`\n\n"
        "🔗 রেফারেল: `{referral_info}`\n"
        "🔗 আপনার লিঙ্ক: `{ref_link}`"
  ),
  "profile_full"  : (
        "👤 *প্রোফাইল বিস্তারিত*\n\n"
        "💰 ব্যালেন্স: `{balance}`\n"
        "📱 একাউন্ট: `{account}`\n"
        "📦 প্যাকেজ: `{package}`\n"
        "📋 সম্পন্ন টাস্ক: `{tasks_done}`\n"
        "📋 বাকি টাস্ক: `{tasks_pending}`\n"
        "💵 মোট আয়: `{earned}`\n"
        "🔗 রেফারেল ID: `{referral}`\n"
        "📅 যোগদান: `{joined}`"
  ),
  "stats"         : (
        "📊 *পরিসংখ্যান*\n\n"
        "💰 ব্যালেন্স: `{balance}`\n"
        "✅ আজকের টাস্ক: `{daily}`\n"
        "📋 মোট টাস্ক: `{total}`\n"
        "💵 মোট আয়: `{earned}`\n"
        "📦 সক্রিয় প্যাকেজ: `{package}`"
  ),
  "pkg_active"    : (
        "⚠️ *আপনার একটি সক্রিয় প্যাকেজ আছে!*\n\n"
        "📦 প্যাকেজ: `{package}`\n"
        "📅 মেয়াদ: `{expires}`\n\n"
        "_সক্রিয় প্যাকেজ থাকতে নতুন কিনতে পারবেন না।_"
  ),
  "pkg_list"      : "📦 *প্যাকেজ সমূহ*\n\nকিনতে প্যাকেজ বেছে নিন:",
  "pkg_bought"    : "✅ প্যাকেজ *{name}* সফলভাবে কেনা হয়েছে!",
  "pkg_fail"      : "❌ প্যাকেজ কেনা ব্যর্থ। `{}`",
  "add_phone_ask" : "📱 যোগ করার ফোন নম্বর লিখুন\n_(কান্ট্রি কোড সহ, যেমন +8801XXXXXXXXX)_:",
  "sms_ask"       : "📱 ভেরিফিকেশন কোড পাঠানোর নম্বর লিখুন\n_(যেমন +8801XXXXXXXXX)_:",
  "otp_ask"       : "🔢 প্রাপ্ত OTP / ভেরিফিকেশন কোড লিখুন:",
  "otp_ok"        : "✅ OTP সফলভাবে জমা দেওয়া হয়েছে!",
  "otp_fail"      : "❌ OTP ব্যর্থ। `{}`",
  "phone_added"   : "✅ ফোন নম্বর যোগ হয়েছে!\n\n📱 `{}`",
  "phone_add_fail": "❌ ফোন যোগ করা যায়নি। `{}`",
  "sms_sending_1" : "📤 ফরম্যাট *১/৪* পাঠানো হচ্ছে…\n`{}`",
  "sms_sending_2" : "📤 ফরম্যাট *২/৪* পাঠানো হচ্ছে…\n`{}`",
  "sms_sending_3" : "📤 ফরম্যাট *৩/৪* পাঠানো হচ্ছে…\n`{}`",
  "sms_sending_4" : "📤 ফরম্যাট *৪/৪* পাঠানো হচ্ছে…\n`{}`",
  "sms_result"    : (
        "📊 *মেসেজ পাঠানোর ফলাফল:*\n\n"
        "📱 `{f1}` | {r1}\n"
        "📱 `{f2}` | {r2}\n"
        "📱 `{f3}` | {r3}\n"
        "📱 `{f4}` | {r4}"
  ),
  "tasks_hdr"     : "📋 *উপলব্ধ টাস্ক*\n_(শুরু করতে চাপুন)_\n\n{}",
  "no_tasks"      : "ℹ️ এখন কোনো টাস্ক নেই।",
  "task_ok"       : "✅ টাস্ক শুরু: *{}*",
  "task_fail"     : "❌ টাস্ক শুরু করা যায়নি। `{}`",
  "btn_login"     : "🔐 লগইন",
  "btn_account"   : "👤 আমার একাউন্ট",
  "btn_add_num"   : "➕ নম্বর যোগ",
  "btn_send_msg"  : "📨 মেসেজ পাঠান",
  "btn_stats"     : "📊 স্ট্যাটস",
  "btn_pkg"       : "📦 প্যাকেজ কিনুন",
  "ibtn_back"     : "🔙 পেছনে",
  "ibtn_refresh"  : "🔄 রিফ্রেশ",
  "ibtn_logout"   : "🚪 লগআউট",
  "ibtn_otp"      : "🔢 OTP দিন",
  "ibtn_profile"  : "👤 পূর্ণ প্রোফাইল",
  "ibtn_tasks"    : "📋 টাস্ক",
  "ibtn_lang"     : "🌐 ভাষা",
},
}

# ═════════════════════════════════════════════════════════════════════════════
#  TRANSLATION HELPER
# ═════════════════════════════════════════════════════════════════════════════

def _db_lang(uid: int) -> str:
    row = db_get(uid)
    return row.get("language", "en")

def T(uid: int, key: str) -> str:
    lang = _db_lang(uid)
    return S.get(lang, S["en"]).get(key, key)

# ═════════════════════════════════════════════════════════════════════════════
#  DATABASE
# ═════════════════════════════════════════════════════════════════════════════

def init_db():
    c = sqlite3.connect(DB_PATH)
    c.execute("""CREATE TABLE IF NOT EXISTS users(
        uid          INTEGER PRIMARY KEY,
        language     TEXT    DEFAULT 'en',
        login_id     TEXT    DEFAULT '',
        enc_pass     TEXT    DEFAULT '',
        cookies      TEXT    DEFAULT '',
        logged_in    INTEGER DEFAULT 0,
        account_no   TEXT    DEFAULT '',
        balance      TEXT    DEFAULT '',
        package      TEXT    DEFAULT '',
        referral_id  TEXT    DEFAULT '',
        ref_link     TEXT    DEFAULT '',
        tasks_done   INTEGER DEFAULT 0,
        total_earned TEXT    DEFAULT '0',
        joined       TEXT    DEFAULT '',
        created_at   TEXT    DEFAULT CURRENT_TIMESTAMP
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS sms_log(
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        uid      INTEGER,
        phone    TEXT,
        fmt      TEXT,
        status   TEXT,
        ts       TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    c.commit(); c.close()

def db_get(uid: int) -> dict:
    c   = sqlite3.connect(DB_PATH)
    cur = c.execute("SELECT * FROM users WHERE uid=?", (uid,))
    row = cur.fetchone(); c.close()
    if row:
        cols = ["uid","language","login_id","enc_pass","cookies","logged_in",
                "account_no","balance","package","referral_id","ref_link",
                "tasks_done","total_earned","joined","created_at"]
        return dict(zip(cols, row))
    return {}

def db_set(uid: int, **kw):
    c = sqlite3.connect(DB_PATH)
    c.execute("INSERT OR IGNORE INTO users(uid) VALUES(?)", (uid,))
    for k, v in kw.items():
        c.execute(f"UPDATE users SET {k}=? WHERE uid=?", (v, uid))
    c.commit(); c.close()

def db_log_sms(uid: int, phone: str, fmt: str, status: str):
    c = sqlite3.connect(DB_PATH)
    c.execute("INSERT INTO sms_log(uid,phone,fmt,status) VALUES(?,?,?,?)",
              (uid, phone, fmt, status))
    c.commit(); c.close()

# ═════════════════════════════════════════════════════════════════════════════
#  ENCRYPTION
# ═════════════════════════════════════════════════════════════════════════════

def encrypt(plain: str) -> str:
    iv  = os.urandom(16)
    c   = AES.new(AES_KEY, AES.MODE_CBC, iv)
    ct  = c.encrypt(pad(plain.encode(), AES.block_size))
    return b64encode(iv + ct).decode()

def decrypt(enc: str) -> str:
    try:
        raw = b64decode(enc)
        iv, ct = raw[:16], raw[16:]
        c   = AES.new(AES_KEY, AES.MODE_CBC, iv)
        return unpad(c.decrypt(ct), AES.block_size).decode()
    except Exception:
        return ""

# ═════════════════════════════════════════════════════════════════════════════
#  PHONE FORMAT GENERATOR
# ═════════════════════════════════════════════════════════════════════════════

def phone_formats(phone: str) -> list:
    """
    +8801793835956  →
      +8801793835956      (original, no extra zero)
      +88001793835956     (1 zero inserted after CC)
      +880001793835956    (2 zeros)
      +8800001793835956   (3 zeros)
    """
    phone = re.sub(r'[\s\-\(\)]', '', phone.strip())
    if not phone.startswith('+'): phone = '+' + phone
    m = re.match(r'(\+\d{1,4})(\d+)', phone)
    if not m:
        return [phone, phone, phone, phone]
    cc, sub = m.group(1), m.group(2)
    return [
        f"{cc}{sub}",
        f"{cc}0{sub}",
        f"{cc}00{sub}",
        f"{cc}000{sub}",
    ]

# ═════════════════════════════════════════════════════════════════════════════
#  SELENIUM DRIVER
# ═════════════════════════════════════════════════════════════════════════════

_DRIVERS: dict = {}

def _make_driver() -> webdriver.Chrome:
    opts = Options()
    for arg in ["--headless=new","--no-sandbox","--disable-dev-shm-usage",
                "--disable-gpu","--window-size=1280,900",
                "--disable-blink-features=AutomationControlled"]:
        opts.add_argument(arg)
    opts.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    try:
        from webdriver_manager.chrome import ChromeDriverManager
        drv = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)
    except Exception:
        drv = webdriver.Chrome(options=opts)
    drv.execute_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
    return drv

def get_driver(uid: int) -> webdriver.Chrome:
    if uid in _DRIVERS:
        try: _ = _DRIVERS[uid].current_url; return _DRIVERS[uid]
        except Exception: pass
    _DRIVERS[uid] = _make_driver()
    return _DRIVERS[uid]

def kill_driver(uid: int):
    if uid in _DRIVERS:
        try: _DRIVERS[uid].quit()
        except Exception: pass
        del _DRIVERS[uid]

# ═════════════════════════════════════════════════════════════════════════════
#  SITE AUTOMATION
# ═════════════════════════════════════════════════════════════════════════════

class Site:
    def __init__(self, uid: int):
        self.uid = uid

    @property
    def d(self): return get_driver(self.uid)

    def _find(self, candidates, timeout=8):
        for by, sel in candidates:
            try:
                return WebDriverWait(self.d, timeout).until(
                    EC.presence_of_element_located((by, sel))
                )
            except Exception: pass
        return None

    def _click(self, candidates, timeout=8):
        for by, sel in candidates:
            try:
                el = WebDriverWait(self.d, timeout).until(
                    EC.element_to_be_clickable((by, sel))
                )
                el.click(); return True
            except Exception: pass
        return False

    def _soup(self) -> BeautifulSoup:
        return BeautifulSoup(self.d.page_source, "html.parser")

    def _text(self) -> str:
        return self._soup().get_text(" ", strip=True)

    # ── Cookie persistence ────────────────────────────────────────────────
    def save_cookies(self):
        db_set(self.uid, cookies=json.dumps(self.d.get_cookies()))

    def load_cookies(self) -> bool:
        row = db_get(self.uid)
        if not row.get("cookies"): return False
        self.d.get(SITE_URL); time.sleep(1)
        for c in json.loads(row["cookies"]):
            try: self.d.add_cookie(c)
            except Exception: pass
        self.d.refresh(); time.sleep(2)
        return True

    def is_logged_in(self) -> bool:
        try:
            self.d.get(SITE_URL + "/dashboard"); time.sleep(2)
            return "login" not in self.d.current_url.lower()
        except Exception: return False

    # ── Login (phone OR email) ─────────────────────────────────────────────
    def login(self, login_id: str, password: str) -> dict:
        try:
            self.d.get(SITE_URL + "/login"); time.sleep(2)

            # Detect field: email or phone
            id_field = self._find([
                (By.NAME,  "email"),
                (By.NAME,  "phone"),
                (By.NAME,  "username"),
                (By.NAME,  "login"),
                (By.ID,    "email"),
                (By.ID,    "phone"),
                (By.XPATH, "//input[@type='email']"),
                (By.XPATH, "//input[@type='tel']"),
                (By.XPATH, "//input[@type='text'][1]"),
                (By.CSS_SELECTOR, "input[placeholder*='phone' i]"),
                (By.CSS_SELECTOR, "input[placeholder*='email' i]"),
                (By.CSS_SELECTOR, "input[placeholder*='mobile' i]"),
            ])
            pw_field = self._find([
                (By.NAME, "password"), (By.ID, "password"),
                (By.XPATH, "//input[@type='password']"),
            ])
            if not id_field or not pw_field:
                return {"ok": False, "msg": "Login form not found on page."}

            id_field.clear();  id_field.send_keys(login_id)
            pw_field.clear();  pw_field.send_keys(password)
            time.sleep(0.4)

            submitted = self._click([
                (By.CSS_SELECTOR, "button[type='submit']"),
                (By.XPATH, "//button[@type='submit']"),
                (By.XPATH, "//input[@type='submit']"),
                (By.XPATH, "//button[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'login')]"),
                (By.XPATH, "//button[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'sign')]"),
            ])
            if not submitted: pw_field.send_keys(Keys.RETURN)
            time.sleep(3)

            if "login" not in self.d.current_url.lower():
                self.save_cookies()
                info = self._scrape_account_info()
                db_set(self.uid,
                    login_id=login_id, logged_in=1,
                    account_no=info.get("account",""),
                    balance=info.get("balance",""),
                    package=info.get("package",""),
                    referral_id=info.get("referral",""),
                    ref_link=info.get("ref_link",""),
                    total_earned=info.get("earned","0"),
                    joined=info.get("joined",""),
                )
                return {"ok": True, **info}
            # error message
            try:
                err = self.d.find_element(
                    By.CSS_SELECTOR,
                    ".alert-danger,.error,.invalid-feedback,[class*='error'],[class*='alert']"
                )
                return {"ok": False, "msg": err.text.strip()[:120]}
            except Exception:
                return {"ok": False, "msg": "Invalid credentials"}
        except Exception as e:
            return {"ok": False, "msg": str(e)[:120]}

    # ── Scrape account info from dashboard ────────────────────────────────
    def _scrape_account_info(self) -> dict:
        try:
            self.d.get(SITE_URL + "/dashboard"); time.sleep(2)
            soup = self._soup()
            text = soup.get_text(" ", strip=True)
            info = {
                "account" : "", "balance": "", "package": "",
                "referral": "", "ref_link": "", "earned": "0",
                "joined"  : "", "tasks_done": "0", "tasks_pending": "0", "daily": "0",
            }
            # balance
            for pat in [r'(?:Balance|ব্যালেন্স)[:\s]+([0-9,\.]+)', r'\$([0-9,\.]+)',r'৳([0-9,\.]+)']:
                m = re.search(pat, text, re.I)
                if m: info["balance"] = m.group(1); break

            # account / phone number
            for pat in [r'(?:Account|No|Number)[:\s]+([\d\+\-\s]{8,20})',
                        r'(?:Phone|Mobile)[:\s]+([\d\+\-\s]{8,20})']:
                m = re.search(pat, text, re.I)
                if m: info["account"] = m.group(1).strip(); break

            # package
            for pat in [r'(?:Package|Plan)[:\s]+([^\n|,]{3,40})']:
                m = re.search(pat, text, re.I)
                if m: info["package"] = m.group(1).strip()[:40]; break

            # referral
            for pat in [r'(?:Referral\s*ID|Ref\s*ID)[:\s]+([A-Za-z0-9\-_]{4,20})']:
                m = re.search(pat, text, re.I)
                if m: info["referral"] = m.group(1).strip(); break

            # ref link
            m = re.search(r'(https?://[^\s]+ref[^\s]{3,80})', text, re.I)
            if m: info["ref_link"] = m.group(1)

            # tasks done
            for pat in [r'(?:Completed|Done|সম্পন্ন)[:\s]+(\d+)',
                        r'(\d+)\s*(?:task|টাস্ক)\s*(?:completed|done|সম্পন্ন)']:
                m = re.search(pat, text, re.I)
                if m: info["tasks_done"] = m.group(1); break

            # total earned
            for pat in [r'(?:Total\s*Earned|মোট\s*আয়)[:\s]+([0-9,\.]+)']:
                m = re.search(pat, text, re.I)
                if m: info["earned"] = m.group(1); break

            # card-style stat scraping
            for card in soup.find_all(class_=re.compile(
                    r'card|stat|widget|info|balance|earn|task', re.I))[:15]:
                t = card.get_text(" ", strip=True)
                if not info["balance"] and re.search(r'\d', t):
                    m = re.search(r'([0-9,\.]{3,})', t)
                    if m: info["balance"] = m.group(1)

            return info
        except Exception as e:
            log.error(f"_scrape_account_info: {e}")
            return {"account":"","balance":"","package":"","referral":"",
                    "ref_link":"","earned":"0","joined":"",
                    "tasks_done":"0","tasks_pending":"0","daily":"0"}

    def get_account(self) -> dict:
        try:
            self.d.get(SITE_URL + "/dashboard"); time.sleep(2)
            if "login" in self.d.current_url.lower():
                return {"expired": True}
            return self._scrape_account_info()
        except Exception as e:
            return {"error": str(e)[:80]}

    # ── Full profile scrape ───────────────────────────────────────────────
    def get_profile(self) -> dict:
        try:
            for path in ["/profile","/account","/user/profile","/dashboard"]:
                self.d.get(SITE_URL + path); time.sleep(1.5)
                if "login" not in self.d.current_url.lower(): break
            info = self._scrape_account_info()

            # extra: tasks pending
            text = self._text()
            for pat in [r'(?:Pending|বাকি)[:\s]+(\d+)',
                        r'(\d+)\s*(?:pending|বাকি)']:
                m = re.search(pat, text, re.I)
                if m: info["tasks_pending"] = m.group(1); break

            # joined date
            for pat in [r'(?:Joined|Member\s*Since|যোগদান)[:\s]+([\d\-\/\s:]+)']:
                m = re.search(pat, text, re.I)
                if m: info["joined"] = m.group(1).strip()[:20]; break

            return info
        except Exception as e:
            return {"error": str(e)[:80]}

    # ── Stats / Analytics ────────────────────────────────────────────────
    def get_stats(self) -> dict:
        try:
            for path in ["/stats","/analytics","/earnings","/report","/dashboard"]:
                self.d.get(SITE_URL + path); time.sleep(1.5)
                if "login" not in self.d.current_url.lower(): break
            info  = self._scrape_account_info()
            text  = self._text()

            # daily tasks
            for pat in [r'(?:Today|Daily|আজ)[:\s]+(\d+)',
                        r'(\d+)\s*(?:today|daily|আজ)']:
                m = re.search(pat, text, re.I)
                if m: info["daily"] = m.group(1); break

            # total tasks
            for pat in [r'(?:Total\s*Task|মোট\s*টাস্ক)[:\s]+(\d+)',
                        r'(\d+)\s*total\s*task']:
                m = re.search(pat, text, re.I)
                if m: info["total"] = m.group(1); break
            else:
                info.setdefault("total", info.get("tasks_done","0"))

            return info
        except Exception as e:
            return {"error": str(e)[:80]}

    # ── Tasks ────────────────────────────────────────────────────────────
    def get_tasks(self) -> list:
        try:
            for path in ["/tasks","/task","/dashboard/tasks","/dashboard"]:
                self.d.get(SITE_URL + path); time.sleep(1.5)
                if "login" not in self.d.current_url.lower(): break
            soup  = self._soup()
            tasks = []
            for row in soup.select("tr, li.task-item, div.task-item, [class*='task-row']")[:20]:
                txt = row.get_text(" ", strip=True)
                if txt and len(txt) > 4: tasks.append(txt[:90])
            if not tasks:
                for tr in soup.find_all("tr")[1:21]:
                    txt = tr.get_text(" | ", strip=True)
                    if txt: tasks.append(txt[:90])
            return tasks
        except Exception: return []

    def start_task(self, idx: int = 0) -> dict:
        try:
            for path in ["/tasks","/task","/dashboard/tasks","/dashboard"]:
                self.d.get(SITE_URL + path); time.sleep(1.5)
                if "login" not in self.d.current_url.lower(): break
            btns = self.d.find_elements(By.XPATH,
                "//button[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ',"
                "'abcdefghijklmnopqrstuvwxyz'),'start') or "
                "contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ',"
                "'abcdefghijklmnopqrstuvwxyz'),'do')]")
            if not btns:
                btns = self.d.find_elements(By.CSS_SELECTOR,
                    "a.btn, button.btn, .start-btn, .task-btn, [class*='start']")
            if idx < len(btns):
                name = btns[idx].text.strip() or f"Task #{idx+1}"
                btns[idx].click(); time.sleep(2)
                row = db_get(self.uid)
                db_set(self.uid, tasks_done=(row.get("tasks_done",0) or 0) + 1)
                return {"ok": True, "task": name}
            return {"ok": False, "msg": "No startable tasks found"}
        except Exception as e:
            return {"ok": False, "msg": str(e)[:80]}

    # ── Package ──────────────────────────────────────────────────────────
    def check_package(self) -> dict:
        try:
            for path in ["/package","/packages","/buy","/dashboard"]:
                self.d.get(SITE_URL + path); time.sleep(1.5)
                if "login" not in self.d.current_url.lower(): break
            text = self._text()
            soup = self._soup()
            # active package
            for pat in [r'(?:Active\s*Package|সক্রিয়\s*প্যাকেজ)[:\s]+([^\n]{3,40})']:
                m = re.search(pat, text, re.I)
                if m:
                    pkg_name = m.group(1).strip()[:40]
                    # expiry
                    exp_m = re.search(
                        r'(?:Expires?|Expiry|মেয়াদ)[:\s]+([\d\-\s:\.]+)', text, re.I)
                    expires = exp_m.group(1).strip()[:30] if exp_m else "—"
                    return {"active": True, "package": pkg_name, "expires": expires}
            # available packages
            pkgs = []
            for card in soup.find_all(class_=re.compile(r'package|plan|pkg', re.I))[:8]:
                txt = card.get_text(" ", strip=True)
                if txt and len(txt) > 3: pkgs.append(txt[:60])
            return {"active": False, "packages": pkgs}
        except Exception as e:
            return {"error": str(e)[:80]}

    def buy_package(self, pkg_text: str) -> dict:
        """Attempt to buy a package by clicking its button."""
        try:
            for path in ["/package","/packages","/buy"]:
                self.d.get(SITE_URL + path); time.sleep(1.5)
                if "login" not in self.d.current_url.lower(): break
            # find button matching pkg_text
            for btn in self.d.find_elements(By.XPATH, "//button | //a[contains(@class,'btn')]"):
                if pkg_text.lower()[:15] in btn.text.lower():
                    btn.click(); time.sleep(2)
                    return {"ok": True, "name": pkg_text}
            return {"ok": False, "msg": "Package button not found"}
        except Exception as e:
            return {"ok": False, "msg": str(e)[:80]}

    # ── Add phone number ─────────────────────────────────────────────────
    def add_phone(self, phone: str) -> dict:
        try:
            for path in ["/phone","/phones","/add-phone","/profile","/account","/settings"]:
                self.d.get(SITE_URL + path); time.sleep(1.5)
                if "login" not in self.d.current_url.lower(): break
            for sel in ["input[type='tel']","input[name*='phone']","input[id*='phone']",
                        "input[placeholder*='phone' i]","input[placeholder*='mobile' i]"]:
                try:
                    f = self.d.find_element(By.CSS_SELECTOR, sel)
                    f.clear(); f.send_keys(phone)
                    self.d.find_element(By.CSS_SELECTOR,
                        "button[type='submit'],input[type='submit']").click()
                    time.sleep(2)
                    return {"ok": True}
                except Exception: pass
            return {"ok": False, "msg": "Phone input not found"}
        except Exception as e:
            return {"ok": False, "msg": str(e)[:80]}

    # ── Send SMS (verification code) ──────────────────────────────────────
    def send_sms(self, phone: str) -> dict:
        """
        Submit a phone number to trigger an SMS verification.
        Returns success/fail.
        """
        try:
            for path in ["/send-sms","/sms","/verify-phone","/phone","/add-phone",
                         "/profile","/settings","/account"]:
                self.d.get(SITE_URL + path); time.sleep(1.5)
                if "login" not in self.d.current_url.lower(): break
            for sel in ["input[type='tel']","input[name*='phone']","input[id*='phone']",
                        "input[placeholder*='phone' i]","input[placeholder*='number' i]",
                        "input[placeholder*='mobile' i]","input[type='text']"]:
                try:
                    f = self.d.find_element(By.CSS_SELECTOR, sel)
                    f.clear(); f.send_keys(phone)
                    # click send / submit / verify
                    sent = self._click([
                        (By.XPATH, "//button[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'send')]"),
                        (By.XPATH, "//button[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'verif')]"),
                        (By.CSS_SELECTOR, "button[type='submit'],input[type='submit']"),
                    ])
                    if not sent: f.send_keys(Keys.RETURN)
                    time.sleep(2)
                    return {"ok": True}
                except Exception: pass
            return {"ok": False, "msg": "SMS send field not found"}
        except Exception as e:
            return {"ok": False, "msg": str(e)[:80]}

    # ── OTP verify ────────────────────────────────────────────────────────
    def verify_otp(self, otp: str) -> dict:
        try:
            for sel in ["input[name*='otp']","input[name*='code']","input[id*='otp']",
                        "input[placeholder*='OTP' i]","input[placeholder*='code' i]",
                        "input[type='number'][maxlength]"]:
                try:
                    f = self.d.find_element(By.CSS_SELECTOR, sel)
                    f.clear(); f.send_keys(otp)
                    self.d.find_element(By.CSS_SELECTOR,
                        "button[type='submit'],input[type='submit']").click()
                    time.sleep(2)
                    return {"ok": True}
                except Exception: pass
            return {"ok": False, "msg": "OTP field not found"}
        except Exception as e:
            return {"ok": False, "msg": str(e)[:80]}

    # ── Logout ────────────────────────────────────────────────────────────
    def logout(self):
        try:
            for path in ["/logout","/user/logout","/auth/logout"]:
                try: self.d.get(SITE_URL + path); time.sleep(1); break
                except Exception: pass
        except Exception: pass
        db_set(self.uid, cookies="", logged_in=0)
        kill_driver(self.uid)

# ═════════════════════════════════════════════════════════════════════════════
#  HELPER: run in thread
# ═════════════════════════════════════════════════════════════════════════════

async def run(func):
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, func)

def site(uid: int) -> Site:
    s   = Site(uid)
    row = db_get(uid)
    if row.get("cookies"):
        try: s.load_cookies()
        except Exception: pass
    return s

# ═════════════════════════════════════════════════════════════════════════════
#  KEYBOARDS
# ═════════════════════════════════════════════════════════════════════════════

def reply_kb(uid: int, logged_in: bool = False) -> ReplyKeyboardMarkup:
    """Bottom persistent keyboard — always visible."""
    if not logged_in:
        # before login: only Login button
        return ReplyKeyboardMarkup(
            [[KeyboardButton(T(uid,"btn_login"))]],
            resize_keyboard=True
        )
    # after login: full menu like screenshot
    return ReplyKeyboardMarkup([
        [KeyboardButton(T(uid,"btn_login")),    KeyboardButton(T(uid,"btn_account"))],
        [KeyboardButton(T(uid,"btn_add_num")),  KeyboardButton(T(uid,"btn_send_msg"))],
        [KeyboardButton(T(uid,"btn_stats")),    KeyboardButton(T(uid,"btn_pkg"))],
    ], resize_keyboard=True)

def kb_lang() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("🇧🇩 বাংলা নির্বাচন", callback_data="lang:bn"),
        InlineKeyboardButton("🇬🇧 Select English",  callback_data="lang:en"),
    ]])

def kb_back(uid: int, cb: str = "back:menu") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(T(uid,"ibtn_back"), callback_data=cb)
    ]])

def kb_account(uid: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(T(uid,"ibtn_profile"), callback_data="do:profile"),
         InlineKeyboardButton(T(uid,"ibtn_tasks"),   callback_data="do:tasks")],
        [InlineKeyboardButton(T(uid,"ibtn_logout"),  callback_data="do:logout"),
         InlineKeyboardButton(T(uid,"ibtn_lang"),    callback_data="do:lang")],
        [InlineKeyboardButton(T(uid,"ibtn_refresh"), callback_data="do:account")],
    ])

def kb_tasks(uid: int, task_list: list) -> InlineKeyboardMarkup:
    rows = []
    for i, tk in enumerate(task_list[:8]):
        short = tk[:30] + ("…" if len(tk)>30 else "")
        rows.append([InlineKeyboardButton(f"▶️ {short}", callback_data=f"task:{i}")])
    rows.append([InlineKeyboardButton(T(uid,"ibtn_refresh"), callback_data="do:tasks"),
                 InlineKeyboardButton(T(uid,"ibtn_back"),    callback_data="back:menu")])
    return InlineKeyboardMarkup(rows)

def kb_pkg(uid: int, pkgs: list) -> InlineKeyboardMarkup:
    rows = []
    for i, pkg in enumerate(pkgs[:6]):
        short = pkg[:30]
        rows.append([InlineKeyboardButton(f"📦 {short}", callback_data=f"buypkg:{i}")])
    rows.append([InlineKeyboardButton(T(uid,"ibtn_back"), callback_data="back:menu")])
    return InlineKeyboardMarkup(rows)

# ═════════════════════════════════════════════════════════════════════════════
#  SEND HELPERS
# ═════════════════════════════════════════════════════════════════════════════

async def send(update: Update, text: str, kb=None, parse="Markdown"):
    kw = {"text": text, "parse_mode": parse}
    if kb: kw["reply_markup"] = kb
    if update.callback_query:
        try:    await update.callback_query.edit_message_text(**kw)
        except Exception: await update.callback_query.message.reply_text(**kw)
    else:
        await update.message.reply_text(**kw)

async def edit(msg, text: str, kb=None, parse="Markdown"):
    kw = {"text": text, "parse_mode": parse}
    if kb: kw["reply_markup"] = kb
    try:    await msg.edit_text(**kw)
    except Exception: pass

# ═════════════════════════════════════════════════════════════════════════════
#  /start
# ═════════════════════════════════════════════════════════════════════════════

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    db_set(uid)
    row = db_get(uid)
    logged = bool(row.get("logged_in"))
    await update.message.reply_text(
        T(uid,"lang_select"),
        reply_markup=kb_lang(),
        parse_mode="Markdown"
    )

# ═════════════════════════════════════════════════════════════════════════════
#  CALLBACK HANDLER
# ═════════════════════════════════════════════════════════════════════════════

async def cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q    = update.callback_query
    await q.answer()
    uid  = q.from_user.id
    data = q.data
    row  = db_get(uid)

    # ── Language select ────────────────────────────────────────────────────
    if data.startswith("lang:"):
        lang   = data.split(":")[1]
        db_set(uid, language=lang)
        logged = bool(row.get("logged_in"))
        if logged:
            await q.edit_message_text(T(uid,"main_menu") if "main_menu" in S[lang] else
                                      "🏠 Main Menu", parse_mode="Markdown")
            await q.message.reply_text(
                "✅ Language updated!",
                reply_markup=reply_kb(uid, logged_in=True)
            )
        else:
            await q.edit_message_text(
                T(uid,"login_gate"),
                parse_mode="Markdown"
            )
            await q.message.reply_text(
                T(uid,"login_gate"),
                reply_markup=reply_kb(uid, logged_in=False)
            )
        return

    # ── back:menu ──────────────────────────────────────────────────────────
    if data == "back:menu":
        if not row.get("logged_in"):
            await q.edit_message_text(T(uid,"login_gate"), parse_mode="Markdown")
            return
        r = await run(lambda: site(uid).get_account())
        txt = T(uid,"account").format(
            balance=r.get("balance","—"),
            account=r.get("account","—"),
            package=r.get("package","—"),
            referral_info=f"0 invited | 0h bonus earned",
            ref_link=r.get("ref_link","—")
        )
        await q.edit_message_text(txt, reply_markup=kb_account(uid), parse_mode="Markdown")
        return

    # ── do: actions ───────────────────────────────────────────────────────
    if data.startswith("do:"):
        action = data[3:]

        if action == "lang":
            await q.edit_message_text(T(uid,"lang_select"), reply_markup=kb_lang(), parse_mode="Markdown")
            return

        if not row.get("logged_in"):
            await q.edit_message_text(T(uid,"not_logged"), parse_mode="Markdown"); return

        if action == "account":
            await q.edit_message_text(T(uid,"loading"))
            r = await run(lambda: site(uid).get_account())
            if r.get("expired"):
                await q.edit_message_text(T(uid,"session_exp")); return
            txt = T(uid,"account").format(
                balance=r.get("balance","—"),
                account=r.get("account","—"),
                package=r.get("package","—"),
                referral_info="0 invited | 0h bonus earned",
                ref_link=r.get("ref_link","—")
            )
            await q.edit_message_text(txt, reply_markup=kb_account(uid), parse_mode="Markdown")

        elif action == "profile":
            await q.edit_message_text(T(uid,"loading"))
            r = await run(lambda: site(uid).get_profile())
            txt = T(uid,"profile_full").format(
                balance=r.get("balance","—"),
                account=r.get("account","—"),
                package=r.get("package","—"),
                tasks_done=r.get("tasks_done","0"),
                tasks_pending=r.get("tasks_pending","0"),
                earned=r.get("earned","0"),
                referral=r.get("referral","—"),
                joined=r.get("joined","—")
            )
            await q.edit_message_text(txt, reply_markup=kb_back(uid), parse_mode="Markdown")

        elif action == "stats":
            await q.edit_message_text(T(uid,"loading"))
            r = await run(lambda: site(uid).get_stats())
            txt = T(uid,"stats").format(
                balance=r.get("balance","—"),
                daily=r.get("daily","0"),
                total=r.get("total","0"),
                earned=r.get("earned","0"),
                package=r.get("package","—")
            )
            await q.edit_message_text(txt, reply_markup=kb_back(uid), parse_mode="Markdown")

        elif action == "tasks":
            await q.edit_message_text(T(uid,"loading"))
            tlist = await run(lambda: site(uid).get_tasks())
            ctx.user_data["tasks"] = tlist
            if not tlist:
                await q.edit_message_text(T(uid,"no_tasks"), reply_markup=kb_back(uid)); return
            body = "\n".join(f"{i+1}. {tk}" for i,tk in enumerate(tlist[:15]))
            await q.edit_message_text(
                T(uid,"tasks_hdr").format(body),
                reply_markup=kb_tasks(uid, tlist),
                parse_mode="Markdown"
            )

        elif action == "pkg":
            await q.edit_message_text(T(uid,"loading"))
            r = await run(lambda: site(uid).check_package())
            if r.get("active"):
                txt = T(uid,"pkg_active").format(
                    package=r.get("package","—"), expires=r.get("expires","—"))
                await q.edit_message_text(txt, reply_markup=kb_back(uid), parse_mode="Markdown")
            else:
                pkgs = r.get("packages",[])
                ctx.user_data["pkgs"] = pkgs
                await q.edit_message_text(
                    T(uid,"pkg_list"),
                    reply_markup=kb_pkg(uid, pkgs),
                    parse_mode="Markdown"
                )

        elif action == "logout":
            await q.edit_message_text(T(uid,"loading"))
            await run(lambda: site(uid).logout())
            db_set(uid, logged_in=0, cookies="")
            await q.edit_message_text(T(uid,"logout_ok"))
            await q.message.reply_text(
                T(uid,"login_gate"),
                reply_markup=reply_kb(uid, logged_in=False)
            )
        return

    # ── task: start ───────────────────────────────────────────────────────
    if data.startswith("task:"):
        idx = int(data.split(":")[1])
        await q.edit_message_text(T(uid,"loading"))
        r = await run(lambda: site(uid).start_task(idx))
        if r.get("ok"):
            await q.edit_message_text(
                T(uid,"task_ok").format(r["task"]),
                reply_markup=kb_back(uid), parse_mode="Markdown")
        else:
            await q.edit_message_text(
                T(uid,"task_fail").format(r.get("msg","")),
                reply_markup=kb_back(uid), parse_mode="Markdown")
        return

    # ── buypkg: ───────────────────────────────────────────────────────────
    if data.startswith("buypkg:"):
        idx  = int(data.split(":")[1])
        pkgs = ctx.user_data.get("pkgs",[])
        pkg  = pkgs[idx] if idx < len(pkgs) else ""
        await q.edit_message_text(T(uid,"loading"))
        r = await run(lambda: site(uid).buy_package(pkg))
        if r.get("ok"):
            await q.edit_message_text(
                T(uid,"pkg_bought").format(name=r["name"]),
                reply_markup=kb_back(uid), parse_mode="Markdown")
        else:
            await q.edit_message_text(
                T(uid,"pkg_fail").format(r.get("msg","")),
                reply_markup=kb_back(uid), parse_mode="Markdown")
        return

# ═════════════════════════════════════════════════════════════════════════════
#  TEXT / REPLY KEYBOARD HANDLER
# ═════════════════════════════════════════════════════════════════════════════

async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid  = update.effective_user.id
    text = update.message.text.strip()
    row  = db_get(uid)
    flow = ctx.user_data.get("flow")

    # ═══════════════════════════════════════════
    #  ACTIVE FLOW: Login step 1 — ID
    # ═══════════════════════════════════════════
    if flow == FLOW_LOGIN_ID:
        ctx.user_data["login_id"] = text
        ctx.user_data["flow"]     = FLOW_LOGIN_PASS
        await update.message.reply_text(T(uid,"login_pass"), parse_mode="Markdown")
        return

    # ═══════════════════════════════════════════
    #  ACTIVE FLOW: Login step 2 — Password
    # ═══════════════════════════════════════════
    if flow == FLOW_LOGIN_PASS:
        try: await update.message.delete()
        except Exception: pass
        login_id = ctx.user_data.pop("login_id","")
        ctx.user_data.pop("flow", None)
        msg = await update.effective_chat.send_message(T(uid,"logging_in"))
        r   = await run(lambda: Site(uid).login(login_id, text))
        if r.get("ok"):
            db_set(uid, enc_pass=encrypt(text))
            txt = T(uid,"login_ok").format(
                account  = r.get("account", login_id),
                referral = r.get("referral","—"),
                balance  = r.get("balance","—")
            )
            await edit(msg, txt, parse="Markdown")
            await update.effective_chat.send_message(
                "🏠",
                reply_markup=reply_kb(uid, logged_in=True)
            )
        else:
            await edit(msg, T(uid,"login_fail").format(r.get("msg","")), parse="Markdown")
            await update.effective_chat.send_message(
                T(uid,"login_gate"),
                reply_markup=reply_kb(uid, logged_in=False)
            )
        return

    # ═══════════════════════════════════════════
    #  ACTIVE FLOW: Add Phone
    # ═══════════════════════════════════════════
    if flow == FLOW_ADD_PHONE:
        ctx.user_data.pop("flow", None)
        phone = text
        msg   = await update.effective_chat.send_message(T(uid,"loading"))
        r     = await run(lambda: site(uid).add_phone(phone))
        if r.get("ok"):
            await edit(msg, T(uid,"phone_added").format(phone), parse="Markdown")
        else:
            await edit(msg, T(uid,"phone_add_fail").format(r.get("msg","")), parse="Markdown")
        return

    # ═══════════════════════════════════════════
    #  ACTIVE FLOW: Send SMS (4-format animation)
    # ═══════════════════════════════════════════
    if flow == FLOW_SEND_SMS:
        ctx.user_data.pop("flow", None)
        phone = text
        fmts  = phone_formats(phone)

        # Animated step-by-step sending
        msg = await update.effective_chat.send_message(T(uid,"loading"))
        results = []
        steps   = ["sms_sending_1","sms_sending_2","sms_sending_3","sms_sending_4"]

        for i, fmt in enumerate(fmts):
            await edit(msg, T(uid, steps[i]).format(fmt), parse="Markdown")
            await asyncio.sleep(0.6)
            r = await run(lambda f=fmt: site(uid).send_sms(f))
            status = "✅ success" if r.get("ok") else "❌ failed"
            results.append(status)
            db_log_sms(uid, phone, fmt, status)
            await asyncio.sleep(0.5)

        # Final result display
        result_txt = T(uid,"sms_result").format(
            f1=fmts[0], r1=results[0],
            f2=fmts[1], r2=results[1],
            f3=fmts[2], r3=results[2],
            f4=fmts[3], r4=results[3],
        )
        await edit(msg, result_txt, kb=kb_back(uid), parse="Markdown")
        return

    # ═══════════════════════════════════════════
    #  ACTIVE FLOW: OTP
    # ═══════════════════════════════════════════
    if flow == FLOW_OTP:
        ctx.user_data.pop("flow", None)
        otp = text
        msg = await update.effective_chat.send_message(T(uid,"loading"))
        r   = await run(lambda: site(uid).verify_otp(otp))
        if r.get("ok"):
            await edit(msg, T(uid,"otp_ok"), parse="Markdown")
        else:
            await edit(msg, T(uid,"otp_fail").format(r.get("msg","")), parse="Markdown")
        return

    # ═══════════════════════════════════════════
    #  REPLY KEYBOARD BUTTONS
    # ═══════════════════════════════════════════
    lang  = _db_lang(uid)
    S_cur = S[lang]

    # ── Login button ────────────────────────────────────────────────────
    if text == S_cur["btn_login"]:
        ctx.user_data.clear()
        ctx.user_data["flow"] = FLOW_LOGIN_ID
        await update.message.reply_text(T(uid,"login_id"), parse_mode="Markdown")
        return

    # ── Guard: must be logged in for all below ──────────────────────────
    if not row.get("logged_in"):
        await update.message.reply_text(
            T(uid,"not_logged"),
            reply_markup=reply_kb(uid, logged_in=False),
            parse_mode="Markdown"
        ); return

    # ── My Account ──────────────────────────────────────────────────────
    if text == S_cur["btn_account"]:
        msg = await update.message.reply_text(T(uid,"loading"))
        r   = await run(lambda: site(uid).get_account())
        if r.get("expired"):
            await edit(msg, T(uid,"session_exp")); return
        txt = T(uid,"account").format(
            balance=r.get("balance","—"),
            account=r.get("account","—"),
            package=r.get("package","—"),
            referral_info="0 invited | 0h bonus earned",
            ref_link=r.get("ref_link","—")
        )
        await edit(msg, txt, kb=kb_account(uid), parse="Markdown")
        return

    # ── Add Number ──────────────────────────────────────────────────────
    if text == S_cur["btn_add_num"]:
        ctx.user_data["flow"] = FLOW_ADD_PHONE
        await update.message.reply_text(T(uid,"add_phone_ask"), parse_mode="Markdown")
        return

    # ── Send Message (SMS 4-format) ──────────────────────────────────────
    if text == S_cur["btn_send_msg"]:
        ctx.user_data["flow"] = FLOW_SEND_SMS
        await update.message.reply_text(T(uid,"sms_ask"), parse_mode="Markdown")
        return

    # ── Check Stats ──────────────────────────────────────────────────────
    if text == S_cur["btn_stats"]:
        msg = await update.message.reply_text(T(uid,"loading"))
        r   = await run(lambda: site(uid).get_stats())
        txt = T(uid,"stats").format(
            balance=r.get("balance","—"),
            daily=r.get("daily","0"),
            total=r.get("total","0"),
            earned=r.get("earned","0"),
            package=r.get("package","—")
        )
        await edit(msg, txt, kb=kb_back(uid), parse="Markdown")
        return

    # ── Buy Package ──────────────────────────────────────────────────────
    if text == S_cur["btn_pkg"]:
        msg = await update.message.reply_text(T(uid,"loading"))
        r   = await run(lambda: site(uid).check_package())
        if r.get("active"):
            txt = T(uid,"pkg_active").format(
                package=r.get("package","—"), expires=r.get("expires","—"))
            await edit(msg, txt, kb=kb_back(uid), parse="Markdown")
        else:
            pkgs = r.get("packages",[])
            ctx.user_data["pkgs"] = pkgs
            await edit(msg, T(uid,"pkg_list"), kb=kb_pkg(uid, pkgs), parse="Markdown")
        return

    # ── Default ──────────────────────────────────────────────────────────
    await update.message.reply_text(
        T(uid,"not_logged") if not row.get("logged_in") else "ℹ️ Use the menu buttons below.",
        reply_markup=reply_kb(uid, logged_in=bool(row.get("logged_in")))
    )

# ═════════════════════════════════════════════════════════════════════════════
#  COMMANDS  (same actions via slash commands)
# ═════════════════════════════════════════════════════════════════════════════

async def cmd_login(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    ctx.user_data.clear(); ctx.user_data["flow"] = FLOW_LOGIN_ID
    await update.message.reply_text(T(uid,"login_id"), parse_mode="Markdown")

async def cmd_account(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if not db_get(uid).get("logged_in"):
        await update.message.reply_text(T(uid,"not_logged"),
            reply_markup=reply_kb(uid, False)); return
    msg = await update.message.reply_text(T(uid,"loading"))
    r   = await run(lambda: site(uid).get_account())
    txt = T(uid,"account").format(
        balance=r.get("balance","—"), account=r.get("account","—"),
        package=r.get("package","—"), referral_info="0 invited | 0h bonus earned",
        ref_link=r.get("ref_link","—"))
    await edit(msg, txt, kb=kb_account(uid), parse="Markdown")

async def cmd_stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if not db_get(uid).get("logged_in"):
        await update.message.reply_text(T(uid,"not_logged")); return
    msg = await update.message.reply_text(T(uid,"loading"))
    r   = await run(lambda: site(uid).get_stats())
    txt = T(uid,"stats").format(
        balance=r.get("balance","—"), daily=r.get("daily","0"),
        total=r.get("total","0"), earned=r.get("earned","0"),
        package=r.get("package","—"))
    await edit(msg, txt, kb=kb_back(uid), parse="Markdown")

async def cmd_tasks(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if not db_get(uid).get("logged_in"):
        await update.message.reply_text(T(uid,"not_logged")); return
    msg   = await update.message.reply_text(T(uid,"loading"))
    tlist = await run(lambda: site(uid).get_tasks())
    ctx.user_data["tasks"] = tlist
    if not tlist:
        await edit(msg, T(uid,"no_tasks"), kb=kb_back(uid)); return
    body = "\n".join(f"{i+1}. {tk}" for i,tk in enumerate(tlist[:15]))
    await edit(msg, T(uid,"tasks_hdr").format(body), kb=kb_tasks(uid,tlist), parse="Markdown")

async def cmd_logout(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await run(lambda: site(uid).logout())
    db_set(uid, logged_in=0, cookies="")
    await update.message.reply_text(T(uid,"logout_ok"),
        reply_markup=reply_kb(uid, logged_in=False))

async def cmd_otp(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    ctx.user_data["flow"] = FLOW_OTP
    await update.message.reply_text(T(uid,"otp_ask"), parse_mode="Markdown")

# ═════════════════════════════════════════════════════════════════════════════
#  MAIN
# ═════════════════════════════════════════════════════════════════════════════

def main():
    init_db()

    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("\n" + "═"*60)
        print("  ❌  BOT_TOKEN পাওয়া যায়নি!")
        print("  নিচের কমান্ড দিয়ে টোকেন সেট করুন:")
        print("     export BOT_TOKEN='your_telegram_bot_token'")
        print("     python bot.py")
        print("═"*60 + "\n")
        return

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start",   cmd_start))
    app.add_handler(CommandHandler("login",   cmd_login))
    app.add_handler(CommandHandler("account", cmd_account))
    app.add_handler(CommandHandler("stats",   cmd_stats))
    app.add_handler(CommandHandler("tasks",   cmd_tasks))
    app.add_handler(CommandHandler("logout",  cmd_logout))
    app.add_handler(CommandHandler("otp",     cmd_otp))
    app.add_handler(CallbackQueryHandler(cb))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))

    async def post_init(application):
        await application.bot.set_my_commands([
            BotCommand("start",   "🌐 Start / Language"),
            BotCommand("login",   "🔐 Login"),
            BotCommand("account", "👤 My Account"),
            BotCommand("stats",   "📊 Check Stats"),
            BotCommand("tasks",   "📋 View Tasks"),
            BotCommand("otp",     "🔢 Enter OTP"),
            BotCommand("logout",  "🚪 Logout"),
        ])
    app.post_init = post_init

    print("\n" + "═"*60)
    print("  ✅  SimpleTasks88 Bot চালু হয়েছে!")
    print(f"  🌐  Site  : {SITE_URL}")
    print(f"  🗄️  DB    : {DB_PATH}")
    print("  Ctrl+C দিয়ে বন্ধ করুন")
    print("═"*60 + "\n")

    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()

# =============================================================================
#  requirements.txt:
#    python-telegram-bot==20.7
#    selenium==4.16.0
#    webdriver-manager==4.0.1
#    beautifulsoup4==4.12.2
#    requests==2.31.0
#    pycryptodome==3.20.0
#    lxml==4.9.4
#
#  ── Termux ──────────────────────────────────────────────────────────────
#  pkg update && pkg upgrade -y
#  pkg install python git chromium -y
#  pip install python-telegram-bot==20.7 selenium webdriver-manager \
#              beautifulsoup4 requests pycryptodome lxml
#  export BOT_TOKEN="your_token"
#  python bot.py
#
#  ── Linux/VPS ────────────────────────────────────────────────────────────
#  sudo apt install -y python3 python3-pip chromium-browser
#  pip3 install python-telegram-bot==20.7 selenium webdriver-manager \
#               beautifulsoup4 requests pycryptodome lxml
#  export BOT_TOKEN="your_token"
#  python3 bot.py
# =============================================================================
