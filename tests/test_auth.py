import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import config, local_store
from app.services.auth_service import AuthService, hash_password, verify_password


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store_file = Path(self.temp_dir.name) / "local_data.json"
        self.store_patch = patch.object(local_store, "STORE_FILE", self.store_file)
        self.store_patch.start()
        self.db_patch = patch("app.services.auth_service.DB.is_ready", return_value=False)
        self.db_patch.start()
        self.debug_patch = patch.object(config, "APP_DEBUG", True)
        self.debug_patch.start()
        self.service = AuthService()

    def tearDown(self):
        self.debug_patch.stop()
        self.db_patch.stop()
        self.store_patch.stop()
        self.temp_dir.cleanup()

    def test_password_hash_is_not_plain_text(self):
        password = "Qamqor2026"
        saved = hash_password(password)
        self.assertNotEqual(saved, password)
        self.assertTrue(verify_password(password, saved))
        self.assertFalse(verify_password("wrong-password", saved))

    def test_register_login_and_change_password(self):
        user = self.service.register("Сабина Мұқаш", "sabina@example.com", "+77000000000", "Qamqor2026")
        logged_in = self.service.login("sabina@example.com", "Qamqor2026")
        self.assertEqual(logged_in["email"], user["email"])
        self.service.change_password(logged_in, "Qamqor2026", "Qamqor2027")
        self.assertEqual(self.service.login("sabina@example.com", "Qamqor2027")["email"], user["email"])

    def test_duplicate_email_is_rejected(self):
        self.service.register("Сабина Мұқаш", "sabina@example.com", "", "Qamqor2026")
        with self.assertRaises(ValueError):
            self.service.register("Басқа адам", "SABINA@example.com", "", "Qamqor2026")

    def test_password_reset_code_updates_password(self):
        self.service.register("Сабина Мұқаш", "sabina@example.com", "", "Qamqor2026")
        with patch.object(self.service.mail, "send_reset_code", side_effect=RuntimeError("SMTP is not configured")):
            result = self.service.request_reset("sabina@example.com")
        code = result["debug_code"]
        self.assertTrue(code)
        self.service.reset_password("sabina@example.com", code, "NewQamqor2028")
        self.assertEqual(self.service.login("sabina@example.com", "NewQamqor2028")["email"], "sabina@example.com")

    def test_password_reset_blocks_after_five_wrong_codes(self):
        self.service.register("Сабина Мұқаш", "sabina@example.com", "", "Qamqor2026")
        with patch.object(self.service.mail, "send_reset_code", side_effect=RuntimeError("SMTP is not configured")):
            self.service.request_reset("sabina@example.com")
        for attempt in range(5):
            with self.assertRaises(ValueError):
                self.service.reset_password("sabina@example.com", "000000", "NewQamqor2028")


if __name__ == "__main__":
    unittest.main()
