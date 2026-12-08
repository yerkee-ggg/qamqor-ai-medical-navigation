import json
from pathlib import Path
from app.config import BASE_DIR

STORE_FILE = BASE_DIR / "data" / "local_data.json"


def load_data():
    if not STORE_FILE.exists():
        return {"appointments": [], "family": [], "documents": [], "chat": []}
    try:
        return json.loads(STORE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"appointments": [], "family": [], "documents": [], "chat": []}


def save_data(data):
    STORE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STORE_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def add_record(section, record):
    data = load_data()
    data.setdefault(section, []).append(record)
    save_data(data)
    return record
