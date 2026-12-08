"""Build a short, privacy-aware context from the signed-in patient's database records."""
from app.db import DB


class PatientContextService:
    """Read only clinically relevant records; do not include identity/contact fields."""

    def build_context(self, patient_id: int) -> str:
        if not patient_id:
            return ""
        if not DB.is_ready():
            raise RuntimeError("PostgreSQL қосылмаған. Медициналық контекстті жүктеу мүмкін емес.")

        labs = DB.fetch_all(
            '''SELECT test_name, result_value, unit, reference_range, tested_at
               FROM "LabResults"
               WHERE patient_id = %s AND status IN ('ready', 'reviewed')
               ORDER BY tested_at DESC NULLS LAST, created_at DESC
               LIMIT 20''',
            (patient_id,),
        )
        metrics = DB.fetch_all(
            '''SELECT metric_type, metric_value, unit, measured_at
               FROM "HealthMetrics"
               WHERE patient_id = %s
               ORDER BY measured_at DESC
               LIMIT 20''',
            (patient_id,),
        )
        routes = DB.fetch_all(
            '''SELECT title, description, status, planned_end_date
               FROM "MedicalRoutes"
               WHERE patient_id = %s
               ORDER BY created_at DESC
               LIMIT 5''',
            (patient_id,),
        )

        sections = [
            "Пациенттің PostgreSQL базасынан алынған медициналық деректері. "
            "Бұл деректер тек түсіндіру және сұраққа жауап беру үшін берілген; диагноз қойма.",
        ]
        if labs:
            sections.append("Зертханалық нәтижелер:")
            for row in labs:
                date = self._format_date(row.get("tested_at"))
                unit = row.get("unit") or ""
                reference = row.get("reference_range") or "референс көрсетілмеген"
                sections.append(
                    f"- {row.get('test_name')}: {row.get('result_value')} {unit}; "
                    f"референс: {reference}; күні: {date}"
                )
        else:
            sections.append("Зертханалық нәтижелер: базаға енгізілмеген.")

        if metrics:
            sections.append("Денсаулық көрсеткіштері:")
            for row in metrics:
                sections.append(
                    f"- {row.get('metric_type')}: {row.get('metric_value')} "
                    f"{row.get('unit')}; күні: {self._format_date(row.get('measured_at'))}"
                )
        else:
            sections.append("Денсаулық көрсеткіштері: базаға енгізілмеген.")

        if routes:
            sections.append("Медициналық маршруттар:")
            for row in routes:
                sections.append(
                    f"- {row.get('title')}; мәртебесі: {row.get('status')}; "
                    f"жоспарланған аяқталу күні: {self._format_date(row.get('planned_end_date'))}; "
                    f"сипаттамасы: {row.get('description') or 'көрсетілмеген'}"
                )
        else:
            sections.append("Медициналық маршруттар: базаға енгізілмеген.")

        return "\n".join(sections)[:9000]

    @staticmethod
    def _format_date(value):
        if value is None:
            return "көрсетілмеген"
        if hasattr(value, "strftime"):
            return value.strftime("%d.%m.%Y %H:%M") if hasattr(value, "hour") else value.strftime("%d.%m.%Y")
        return str(value)
