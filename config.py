import os
from dotenv import load_dotenv

load_dotenv(override=True)

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
GROUP_CHAT_ID = os.getenv("GROUP_CHAT_ID", "").strip()
MY_TG_ID = os.getenv("MY_TG_ID", "").strip()
BROTHER_TG_ID = os.getenv("BROTHER_TG_ID", "").strip()
PROXY_URL = os.getenv("PROXY_URL", "").strip() or None

DB_PATH = "leads.db"
CHECK_INTERVAL_SEC = 180

RSS_FEEDS = [
    ("FL.ru — Сайты", "https://fl.ru"),
    ("FL.ru — Программирование", "https://fl.ru"),
    ("FL.ru — Мобильные приложения", "https://fl.ru"),
    ("Weblancer — Заказы", "https://www.weblancer.net/freelance/"),
]

HTML_SOURCES = [
    ("Habr Freelance", "https://habr.com"),
    ("Kwork", "https://kwork.ru/projects"),
]

TG_CHANNELS = [
    "freelance_rabota",
    "zakazy_freelance",
    "it_freelance_ru",
    "dev_orders",
]

KEYWORDS = (
    "сайт", "лендинг", "верстк", "frontend", "backend", "react", "vue", "next",
    "приложен", "android", "ios", "flutter", "mobile", "crm", "saas", "web",
    "python", "fastapi", "django", "flask", "бот", "telegram", "aiogram",
    "парсер", "playwright", "автоматизац", "нейросет", "gpt", "llm", "ии",
    "ffmpeg", "видео", "озвучк", "tts", "whisper", "api", "sql", "скрипт",
)
import urllib.request
_sys = urllib.request.getproxies()
if not PROXY_URL:
    PROXY_URL = (_sys.get("https") or _sys.get("http") or "").strip() or None
if PROXY_URL and (PROXY_URL.startswith("https://127.0.0.1") or PROXY_URL.startswith("https://localhost")):
    PROXY_URL = "http://" + PROXY_URL.split("://", 1)[1]

PROXY_URL = None
