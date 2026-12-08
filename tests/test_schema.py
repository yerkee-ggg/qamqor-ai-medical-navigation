import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SchemaTests(unittest.TestCase):
    def test_schema_defines_twenty_required_tables(self):
        sql = (ROOT / "database" / "schema.sql").read_text(encoding="utf-8")
        names = set(re.findall(r'CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+"([^"]+)"', sql, re.I))
        expected = {
            "Users", "Patients", "FamilyMembers", "Clinics", "Doctors",
            "DoctorSchedules", "Appointments", "MedicalDocuments", "LabResults",
            "HealthMetrics", "MedicalRoutes", "MedicalRouteSteps", "Notifications",
            "AIAnalysisHistory", "DecisionCriteria", "ClinicComparisonSessions",
            "ClinicComparisonValues", "ClinicComparisonResults", "PasswordResetCodes",
            "ActionHistory",
        }
        self.assertEqual(names, expected)
        self.assertEqual(len(names), 20)

    def test_full_setup_script_contains_demo_data_warning(self):
        sql = (ROOT / "database" / "01_FULL_SETUP.sql").read_text(encoding="utf-8")
        self.assertIn("(үлгі)", sql)
        self.assertIn('CREATE TABLE IF NOT EXISTS "Appointments"', sql)
        self.assertIn("COMMIT;", sql)


if __name__ == "__main__":
    unittest.main()
