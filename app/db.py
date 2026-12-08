from contextlib import contextmanager
from app import config

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:
    psycopg = None
    dict_row = None


class Database:
    REQUIRED_TABLES = {
        "Users", "Patients", "FamilyMembers", "Clinics", "Doctors",
        "DoctorSchedules", "Appointments", "MedicalDocuments", "LabResults",
        "HealthMetrics", "MedicalRoutes", "MedicalRouteSteps", "Notifications",
        "AIAnalysisHistory", "DecisionCriteria", "ClinicComparisonSessions",
        "ClinicComparisonValues", "ClinicComparisonResults", "PasswordResetCodes",
        "ActionHistory",
    }

    def __init__(self):
        self.last_error = ""

    def connect(self):
        if psycopg is None:
            self.last_error = "Кітапхана орнатылмаған: psycopg[binary]"
            return None
        try:
            return psycopg.connect(
                host=config.DB_HOST,
                port=config.DB_PORT,
                dbname=config.DB_NAME,
                user=config.DB_USER,
                password=config.DB_PASSWORD,
                connect_timeout=4,
                row_factory=dict_row,
            )
        except Exception as error:
            self.last_error = str(error)
            return None

    def is_ready(self):
        conn = self.connect()
        if not conn:
            return False
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema = 'public' AND table_type = 'BASE TABLE'"
                )
                existing = {row["table_name"] for row in cur.fetchall()}
                missing = sorted(self.REQUIRED_TABLES - existing)
                if missing:
                    self.last_error = (
                        "PostgreSQL қосылды, бірақ Qamqor AI кестелері толық емес. "
                        "Жетіспейді: " + ", ".join(missing) + ". database/schema.sql скриптін орындаңыз."
                    )
                    return False
            self.last_error = ""
            return True
        except Exception as error:
            self.last_error = str(error)
            return False
        finally:
            conn.close()

    def fetch_all(self, sql, params=()):
        conn = self.connect()
        if not conn:
            return []
        try:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.fetchall()
        except Exception as error:
            self.last_error = str(error)
            return []
        finally:
            conn.close()

    def fetch_one(self, sql, params=()):
        rows = self.fetch_all(sql, params)
        return rows[0] if rows else None

    def execute(self, sql, params=(), returning=False):
        conn = self.connect()
        if not conn:
            return None
        try:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                result = cur.fetchone() if returning else cur.rowcount
            conn.commit()
            return result
        except Exception as error:
            conn.rollback()
            self.last_error = str(error)
            return None
        finally:
            conn.close()


DB = Database()
