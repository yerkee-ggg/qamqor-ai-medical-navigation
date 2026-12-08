import hashlib
import hmac
import re
import secrets
import time
from datetime import datetime, timedelta, timezone

from app.db import DB
from app.local_store import load_data, save_data
from app.services.email_service import EmailService
from app.audit import log_action

ITERATIONS = 420_000
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    try:
        algorithm, iterations, salt_hex, digest_hex = stored.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def _local_data():
    data = load_data()
    data.setdefault("users", [])
    data.setdefault("password_resets", [])
    return data


class AuthService:
    def __init__(self):
        self.mail = EmailService()
        self.last_message = ""

    @staticmethod
    def validate_password(password):
        if len(password) < 8:
            return "Құпиясөз кемінде 8 таңбадан тұруы керек."
        if not any(ch.isdigit() for ch in password):
            return "Құпиясөзде кемінде бір сан болуы керек."
        if not any(ch.isalpha() for ch in password):
            return "Құпиясөзде кемінде бір әріп болуы керек."
        return ""

    def register(self, full_name, email, phone, password):
        full_name = full_name.strip()
        email = email.strip().lower()
        phone = phone.strip()
        if len(full_name) < 3:
            raise ValueError("Аты-жөніңізді толық енгізіңіз.")
        if not EMAIL_RE.match(email):
            raise ValueError("Электрондық пошта мекенжайын дұрыс енгізіңіз.")
        error = self.validate_password(password)
        if error:
            raise ValueError(error)
        password_hash = hash_password(password)

        if DB.is_ready():
            conn = DB.connect()
            if not conn:
                raise RuntimeError(DB.last_error)
            try:
                with conn.cursor() as cur:
                    cur.execute('SELECT id FROM "Users" WHERE lower(email) = %s', (email,))
                    if cur.fetchone():
                        raise ValueError("Бұл электрондық пошта бұрын тіркелген.")
                    cur.execute(
                        '''INSERT INTO "Users" (full_name, email, phone, password_hash, role)
                           VALUES (%s, %s, %s, %s, 'patient') RETURNING id''',
                        (full_name, email, phone, password_hash)
                    )
                    user_id = cur.fetchone()["id"]
                    cur.execute(
                        '''INSERT INTO "Patients" (user_id, full_name, phone)
                           VALUES (%s, %s, %s) RETURNING id''',
                        (user_id, full_name, phone)
                    )
                    patient_id = cur.fetchone()["id"]
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
            user = {"id": user_id, "patient_id": patient_id, "name": full_name,
                    "email": email, "phone": phone, "role": "patient"}
            log_action(user_id, "Тіркелу", "Жаңа пайдаланушы тіркелді")
            return user

        data = _local_data()
        if any(u.get("email", "").lower() == email for u in data["users"]):
            raise ValueError("Бұл электрондық пошта бұрын тіркелген.")
        user_id = max([int(u.get("id", 0)) for u in data["users"]] or [0]) + 1
        user = {"id": user_id, "patient_id": None, "name": full_name,
                "full_name": full_name, "email": email, "phone": phone,
                "role": "patient", "password_hash": password_hash, "is_active": True}
        data["users"].append(user)
        save_data(data)
        log_action(user_id, "Тіркелу", "Жергілікті демонстрациялық режим")
        return {k: v for k, v in user.items() if k != "password_hash"}

    def login(self, email, password):
        email = email.strip().lower()
        if not EMAIL_RE.match(email) or not password:
            raise ValueError("Электрондық пошта мен құпиясөзді енгізіңіз.")

        if DB.is_ready():
            row = DB.fetch_one(
                """SELECT id, full_name, email, phone, role, password_hash, is_active
                   FROM "Users" WHERE lower(email) = %s""", (email,)
            )
            if not row or not row.get("is_active") or not verify_password(password, row["password_hash"]):
                raise ValueError("Электрондық пошта немесе құпиясөз дұрыс емес.")
            patient = DB.fetch_one('SELECT id FROM "Patients" WHERE user_id = %s', (row["id"],))
            if not patient:
                created = DB.execute(
                    """INSERT INTO "Patients" (user_id, full_name, phone)
                       VALUES (%s, %s, %s) RETURNING id""",
                    (row["id"], row["full_name"], row.get("phone")), returning=True
                )
                patient_id = created["id"] if created else None
            else:
                patient_id = patient["id"]
            user = {"id": row["id"], "patient_id": patient_id,
                    "name": row["full_name"], "email": row["email"],
                    "phone": row.get("phone") or "", "role": row["role"]}
            log_action(user["id"], "Жүйеге кіру", "Пайдаланушы авторизациядан өтті")
            return user

        data = _local_data()
        for row in data["users"]:
            if row.get("email", "").lower() == email and row.get("is_active", True):
                if verify_password(password, row.get("password_hash", "")):
                    user = {"id": row["id"], "patient_id": row.get("patient_id"),
                            "name": row.get("name") or row.get("full_name"),
                            "email": row["email"], "phone": row.get("phone", ""),
                            "role": row.get("role", "patient")}
                    log_action(user["id"], "Жүйеге кіру", "Жергілікті демонстрациялық режим")
                    return user
        raise ValueError("Электрондық пошта немесе құпиясөз дұрыс емес.")

    def request_reset(self, email):
        email = email.strip().lower()
        if not EMAIL_RE.match(email):
            raise ValueError("Электрондық пошта мекенжайын дұрыс енгізіңіз.")
        code = f"{secrets.randbelow(1_000_000):06d}"
        code_hash = hashlib.sha256(code.encode()).hexdigest()
        expires = datetime.now(timezone.utc) + timedelta(minutes=10)
        user_id = None

        if DB.is_ready():
            user = DB.fetch_one('SELECT id FROM "Users" WHERE lower(email) = %s AND is_active = TRUE', (email,))
            if user:
                user_id = user["id"]
                DB.execute('''UPDATE "PasswordResetCodes" SET used_at = CURRENT_TIMESTAMP
                              WHERE user_id = %s AND used_at IS NULL''', (user_id,))
                result = DB.execute(
                    '''INSERT INTO "PasswordResetCodes" (user_id, code_hash, expires_at)
                       VALUES (%s, %s, %s) RETURNING id''',
                    (user_id, code_hash, expires), returning=True
                )
                if not result:
                    raise RuntimeError(DB.last_error or "Қалпына келтіру кодын сақтау мүмкін болмады.")
        else:
            data = _local_data()
            user = next((u for u in data["users"] if u.get("email", "").lower() == email), None)
            if user:
                user_id = user["id"]
                data["password_resets"] = [r for r in data["password_resets"] if r.get("user_id") != user_id]
                data["password_resets"].append({"user_id": user_id, "code_hash": code_hash,
                                                "expires_at": expires.timestamp(), "used": False, "attempts": 0})
                save_data(data)

        if not user_id:
            # Do not reveal whether the email exists.
            return {"sent": False, "debug_code": None,
                    "message": "Егер мұндай аккаунт тіркелген болса, қалпына келтіру коды жіберіледі."}

        try:
            self.mail.send_reset_code(email, code)
            return {"sent": True, "debug_code": None,
                    "message": "Растау коды электрондық поштаға жіберілді. Код 10 минут жарамды."}
        except Exception as error:
            if config_debug():
                return {"sent": False, "debug_code": code,
                        "message": "Email бапталмаған. Тек оқу/демо режимінде код төменде көрсетілді."}
            raise RuntimeError(str(error))

    def reset_password(self, email, code, new_password):
        email = email.strip().lower()
        error = self.validate_password(new_password)
        if error:
            raise ValueError(error)
        code_hash = hashlib.sha256(code.strip().encode()).hexdigest()

        if DB.is_ready():
            conn = DB.connect()
            if not conn:
                raise RuntimeError(DB.last_error)
            try:
                with conn.cursor() as cur:
                    cur.execute('SELECT id FROM "Users" WHERE lower(email) = %s AND is_active = TRUE', (email,))
                    user = cur.fetchone()
                    if not user:
                        raise ValueError("Email немесе растау коды дұрыс емес.")
                    user_id = user["id"]
                    cur.execute(
                        '''SELECT id, code_hash, attempts FROM "PasswordResetCodes"
                           WHERE user_id = %s AND used_at IS NULL
                             AND expires_at > CURRENT_TIMESTAMP
                           ORDER BY created_at DESC LIMIT 1''',
                        (user_id,)
                    )
                    reset = cur.fetchone()
                    if not reset:
                        raise ValueError("Код қате немесе оның мерзімі аяқталған. Жаңа код сұраңыз.")
                    if not hmac.compare_digest(reset["code_hash"], code_hash):
                        attempts = int(reset.get("attempts") or 0) + 1
                        cur.execute(
                            '''UPDATE "PasswordResetCodes"
                               SET attempts = %s,
                                   used_at = CASE WHEN %s >= 5 THEN CURRENT_TIMESTAMP ELSE used_at END
                               WHERE id = %s''',
                            (attempts, attempts, reset["id"])
                        )
                        conn.commit()
                        if attempts >= 5:
                            raise ValueError("Қате код 5 рет енгізілді. Жаңа растау кодын сұраңыз.")
                        raise ValueError(f"Растау коды дұрыс емес. Қалған мүмкіндік: {5 - attempts}.")
                    cur.execute('UPDATE "Users" SET password_hash = %s WHERE id = %s',
                                (hash_password(new_password), user_id))
                    cur.execute('UPDATE "PasswordResetCodes" SET used_at = CURRENT_TIMESTAMP WHERE id = %s',
                                (reset["id"],))
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
            log_action(user_id, "Құпиясөзді қалпына келтіру", "Email арқылы код расталды")
            return True

        data = _local_data()
        user = next((u for u in data["users"] if u.get("email", "").lower() == email), None)
        if not user:
            raise ValueError("Email немесе растау коды дұрыс емес.")
        now = time.time()
        reset = next((r for r in reversed(data["password_resets"])
                      if r.get("user_id") == user["id"] and not r.get("used")
                      and r.get("expires_at", 0) > now), None)
        if not reset:
            raise ValueError("Код қате немесе оның мерзімі аяқталған. Жаңа код сұраңыз.")
        if not hmac.compare_digest(reset.get("code_hash", ""), code_hash):
            reset["attempts"] = int(reset.get("attempts", 0)) + 1
            if reset["attempts"] >= 5:
                reset["used"] = True
                save_data(data)
                raise ValueError("Қате код 5 рет енгізілді. Жаңа растау кодын сұраңыз.")
            save_data(data)
            raise ValueError(f"Растау коды дұрыс емес. Қалған мүмкіндік: {5 - reset['attempts']}.")
        user["password_hash"] = hash_password(new_password)
        reset["used"] = True
        save_data(data)
        log_action(user["id"], "Құпиясөзді қалпына келтіру", "Жергілікті демонстрациялық режим")
        return True

    def update_profile(self, user, full_name, email, phone=""):
        full_name = full_name.strip()
        email = email.strip().lower()
        phone = phone.strip()
        if len(full_name) < 3:
            raise ValueError("Аты-жөніңізді толық енгізіңіз.")
        if not EMAIL_RE.match(email):
            raise ValueError("Электрондық пошта мекенжайын дұрыс енгізіңіз.")
        user_id = user.get("id")
        if DB.is_ready() and user_id:
            conn = DB.connect()
            if not conn:
                raise RuntimeError(DB.last_error)
            try:
                with conn.cursor() as cur:
                    cur.execute('SELECT id FROM "Users" WHERE lower(email) = %s AND id <> %s', (email, user_id))
                    if cur.fetchone():
                        raise ValueError("Бұл email басқа аккаунтта тіркелген.")
                    cur.execute('UPDATE "Users" SET full_name = %s, email = %s, phone = %s WHERE id = %s',
                                (full_name, email, phone, user_id))
                    cur.execute('SELECT id FROM "Patients" WHERE user_id = %s', (user_id,))
                    patient = cur.fetchone()
                    if patient:
                        cur.execute('UPDATE "Patients" SET full_name = %s, phone = %s WHERE user_id = %s',
                                    (full_name, phone, user_id))
                    else:
                        cur.execute('INSERT INTO "Patients" (user_id, full_name, phone) VALUES (%s, %s, %s) RETURNING id',
                                    (user_id, full_name, phone))
                        patient = cur.fetchone()
                        user["patient_id"] = patient["id"] if patient else None
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
        else:
            data = _local_data()
            row = next((item for item in data["users"] if item.get("id") == user_id), None)
            if not row:
                raise ValueError("Демо аккаунты үшін профильді өзгерту қолжетімсіз.")
            if any(item.get("email", "").lower() == email and item.get("id") != user_id for item in data["users"]):
                raise ValueError("Бұл email басқа аккаунтта тіркелген.")
            row["name"] = full_name
            row["full_name"] = full_name
            row["email"] = email
            row["phone"] = phone
            save_data(data)
        user["name"] = full_name
        user["email"] = email
        user["phone"] = phone
        log_action(user_id, "Профильді өзгерту", "Жеке мәліметтер жаңартылды")
        return True

    def change_password(self, user, old_password, new_password):
        error = self.validate_password(new_password)
        if error:
            raise ValueError(error)
        user_id = user.get("id")
        if DB.is_ready() and user_id:
            row = DB.fetch_one('SELECT password_hash FROM "Users" WHERE id = %s', (user_id,))
            if not row or not verify_password(old_password, row["password_hash"]):
                raise ValueError("Ескі құпиясөз дұрыс емес.")
            result = DB.execute('UPDATE "Users" SET password_hash = %s WHERE id = %s',
                                (hash_password(new_password), user_id))
            if result is None:
                raise RuntimeError(DB.last_error)
        else:
            data = _local_data()
            row = next((u for u in data["users"] if u.get("id") == user_id), None)
            if not row or not verify_password(old_password, row.get("password_hash", "")):
                raise ValueError("Ескі құпиясөз дұрыс емес.")
            row["password_hash"] = hash_password(new_password)
            save_data(data)
        log_action(user_id, "Құпиясөзді өзгерту", "Пайдаланушы құпиясөзін жаңартты")
        return True


def config_debug():
    from app import config
    return config.APP_DEBUG
