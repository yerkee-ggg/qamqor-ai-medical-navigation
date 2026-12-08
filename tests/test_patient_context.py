import unittest
from unittest.mock import patch
from datetime import date, datetime

from app.services.patient_context_service import PatientContextService


class PatientContextTests(unittest.TestCase):
    def test_context_includes_database_results_without_identity_fields(self):
        lab_rows = [{
            "test_name": "Гемоглобин", "result_value": "120", "unit": "г/л",
            "reference_range": "120-160", "tested_at": date(2026, 11, 1),
        }]
        metric_rows = [{
            "metric_type": "Қан қысымы", "metric_value": 120,
            "unit": "мм сын.бағ.", "measured_at": datetime(2026, 11, 2, 9, 30),
        }]
        route_rows = [{
            "title": "Тексеру маршруты", "description": "Жоспарлы тексеру",
            "status": "in_progress", "planned_end_date": date(2026, 11, 15),
        }]
        with patch("app.services.patient_context_service.DB.is_ready", return_value=True), \
             patch("app.services.patient_context_service.DB.fetch_all", side_effect=[lab_rows, metric_rows, route_rows]):
            context = PatientContextService().build_context(10)

        self.assertIn("Гемоглобин", context)
        self.assertIn("120 г/л", context)
        self.assertIn("Қан қысымы", context)
        self.assertIn("Тексеру маршруты", context)
        self.assertNotIn("email", context.lower())
        self.assertNotIn("телефон", context.lower())

    def test_context_requires_database_and_patient_id(self):
        service = PatientContextService()
        self.assertEqual(service.build_context(None), "")
        with patch("app.services.patient_context_service.DB.is_ready", return_value=False):
            with self.assertRaises(RuntimeError):
                service.build_context(1)


if __name__ == "__main__":
    unittest.main()
