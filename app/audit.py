from app.db import DB
from app.local_store import add_record


def log_action(user_id, action, details=""):
    """Әрекет тарихын базаға немесе демонстрациялық файлға жазады."""
    if DB.is_ready():
        result = DB.execute(
            '''INSERT INTO "ActionHistory" (user_id, action, details)
               VALUES (%s, %s, %s)''',
            (user_id, action, details)
        )
        return result is not None

    add_record("history", {
        "user_id": user_id,
        "action": action,
        "details": details,
    })
    return True
