"""Check the configured Qamqor AI PostgreSQL connection and its schema."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

try:
    from app.db import DB, Database
    from app import config
except Exception as exc:
    print(f"Не удалось загрузить настройки проекта: {exc}")
    raise SystemExit(1)


def main() -> int:
    print("Qamqor AI — проверка PostgreSQL")
    print(f"Сервер: {config.DB_HOST}:{config.DB_PORT}")
    print(f"База: {config.DB_NAME}")
    print(f"Пользователь: {config.DB_USER}")
    print("Пароль: [скрыт]")
    print("-" * 48)

    conn = DB.connect()
    if conn is None:
        print("ОШИБКА: подключение не выполнено.")
        print(DB.last_error or "Проверьте PostgreSQL, .env и пароль DB_PASSWORD.")
        return 1

    try:
        with conn.cursor() as cur:
            cur.execute("SELECT current_database(), current_user, version()")
            connection_info = cur.fetchone()
            db_name = connection_info["current_database"]
            db_user = connection_info["current_user"]
            version = connection_info["version"]
            cur.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'public' AND table_type = 'BASE TABLE'"
            )
            tables = {row["table_name"] for row in cur.fetchall()}
            missing = sorted(Database.REQUIRED_TABLES - tables)
            cur.execute('''
                SELECT 'Users' AS name, COUNT(*) AS total FROM "Users"
                UNION ALL SELECT 'Patients', COUNT(*) FROM "Patients"
                UNION ALL SELECT 'Clinics', COUNT(*) FROM "Clinics"
                UNION ALL SELECT 'Doctors', COUNT(*) FROM "Doctors"
                UNION ALL SELECT 'DoctorSchedules', COUNT(*) FROM "DoctorSchedules"
                UNION ALL SELECT 'Appointments', COUNT(*) FROM "Appointments"
                UNION ALL SELECT 'MedicalDocuments', COUNT(*) FROM "MedicalDocuments"
                UNION ALL SELECT 'LabResults', COUNT(*) FROM "LabResults"
                UNION ALL SELECT 'MedicalRoutes', COUNT(*) FROM "MedicalRoutes"
                ORDER BY name
            ''')
            counts = cur.fetchall()
        print(f"OK: подключение успешно. База: {db_name}; пользователь: {db_user}")
        print(f"Таблиц найдено: {len(tables)} из {len(Database.REQUIRED_TABLES)} обязательных.")
        if missing:
            print("Не хватает таблиц: " + ", ".join(missing))
            return 2
        print("Все 20 обязательных таблиц найдены.")
        print("\nКоличество записей в основных таблицах:")
        for row in counts:
            print(f"  {row['name']:<20} {row['total']}")
        print("\nВерсия PostgreSQL:", str(version).splitlines()[0])
        print("\nПроверка завершена успешно.")
        return 0
    except Exception as exc:
        print("Ошибка при проверке таблиц:", exc)
        return 3
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
