import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "qamqor_ai")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

AI_PROVIDER = os.getenv("AI_PROVIDER", "ollama").strip().lower()
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3-vl:2b")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")

DGIS_CATALOG_KEY = os.getenv("DGIS_CATALOG_KEY", "")
DGIS_MAP_KEY = os.getenv("DGIS_MAP_KEY", "")
DGIS_ROUTING_KEY = os.getenv("DGIS_ROUTING_KEY", "")
TESSERACT_CMD = os.getenv("TESSERACT_CMD", "")

EMAIL_HOST = os.getenv("EMAIL_HOST", "")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_USER = os.getenv("EMAIL_USER", "")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "")
EMAIL_FROM = os.getenv("EMAIL_FROM", EMAIL_USER)
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "true").lower() in ("1", "true", "yes")
APP_DEBUG = os.getenv("APP_DEBUG", "false").lower() in ("1", "true", "yes")
OCR_LANG = os.getenv("OCR_LANG", "rus+eng")

DOCUMENT_DIR = BASE_DIR / "data" / "documents"
DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)
