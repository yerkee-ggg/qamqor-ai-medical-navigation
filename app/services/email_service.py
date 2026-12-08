import os
import smtplib
import re
from email.message import EmailMessage
from app import config


class EmailService:
    def is_configured(self):
        return bool(config.EMAIL_HOST and config.EMAIL_USER and config.EMAIL_PASSWORD and config.EMAIL_FROM)

    def send(self, to_email, subject, body):
        to_email = (to_email or "").strip()
        if not re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", to_email):
            raise ValueError("Алушының email мекенжайын дұрыс енгізіңіз.")
        if not self.is_configured():
            raise RuntimeError("Электрондық пошта қызметі уақытша қолжетімсіз.")

        message = EmailMessage()
        message["From"] = config.EMAIL_FROM
        message["To"] = to_email
        message["Subject"] = subject
        message.set_content(body)

        with smtplib.SMTP(config.EMAIL_HOST, config.EMAIL_PORT, timeout=20) as smtp:
            if config.EMAIL_USE_TLS:
                smtp.starttls()
            smtp.login(config.EMAIL_USER, config.EMAIL_PASSWORD)
            smtp.send_message(message)
        return True

    def send_reset_code(self, to_email, code):
        body = (
            "Qamqor AI құпиясөзді қалпына келтіру коды\n\n"
            f"Растау коды: {code}\n"
            "Код 10 минут бойы жарамды. Егер бұл сұрауды сіз жасамаған болсаңыз, хатты елемеңіз.\n\n"
            "Бұл автоматты хабарлама."
        )
        return self.send(to_email, "Qamqor AI — құпиясөзді қалпына келтіру", body)

    def send_report(self, to_email, report_text):
        return self.send(to_email, "Qamqor AI — медициналық есеп", report_text)
