from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QPlainTextEdit, QMessageBox, QCheckBox
)
from app.services.ai_service import AIService
from app.services.patient_context_service import PatientContextService
from app.db import DB
from app.repositories import PatientRepository, AIHistoryRepository
from app.local_store import add_record, load_data
from app.ui.widgets import Worker, card, page_heading, muted_label, green_button


class AIChatPage(QWidget):
    def __init__(self, current_user=None):
        super().__init__()
        self.current_user = current_user or {}
        self.ai = AIService()
        self.history_repo = AIHistoryRepository()
        self.patient_repo = PatientRepository()
        self.context_service = PatientContextService()
        self._worker = None
        self.conversation = []
        self.pending_context = ""

        root = QVBoxLayout(self)
        root.setContentsMargins(34, 24, 34, 28)
        root.setSpacing(14)
        root.addWidget(page_heading(
            "AI көмекші", "Сұрағыңызды қойыңыз",
            "Медициналық терминдер мен құжаттарды түсіндіруге көмектеседі. Диагноз қоймайды және ем тағайындамайды."
        ))

        chat, chat_l = card()
        if self.ai.provider == "ollama":
            setup_notice = muted_label(
                f"Тегін жергілікті AI: {self.ai.model}. Ollama іске қосылып, модель жүктелген болуы керек. "
                "Сұраулар мен келісім берген медициналық контекст осы компьютерде өңделеді."
            )
            setup_notice.setObjectName("InfoText")
            chat_l.addWidget(setup_notice)
        elif not self.ai.client:
            setup_message = self.ai.client_error
            setup_notice = muted_label(
                setup_message
            )
            setup_notice.setObjectName("WarningText")
            chat_l.addWidget(setup_notice)
        self.history = QPlainTextEdit()
        self.history.setReadOnly(True)
        self.history.setMinimumHeight(390)
        self.history.setPlaceholderText("Сәлеметсіз бе! Қандай сұрағыңыз бар?")
        chat_l.addWidget(self.history)

        self.include_data = QCheckBox(
            "Жеке медициналық деректерімді жауапты нақтылау үшін пайдалану"
        )
        self.include_data.setToolTip(
            "Белгіленсе, пациенттің аты-жөні, телефоны және email-і жіберілмейді. "
            "Тек соңғы зертханалық көрсеткіштер, денсаулық метрикалары және маршрут мәртебесі қосылады."
        )
        chat_l.addWidget(self.include_data)

        row = QHBoxLayout()
        self.message = QLineEdit()
        self.message.setPlaceholderText("Мысалы: соңғы гемоглобин нәтижемді түсіндіріп беріңіз")
        self.message.returnPressed.connect(self.send)
        self.send_button = green_button("Жіберу", True)
        self.send_button.setEnabled(bool(self.ai.client))
        if not self.ai.client:
            self.send_button.setToolTip(self.ai.client_error)
        self.send_button.clicked.connect(self.send)
        row.addWidget(self.message, 1)
        row.addWidget(self.send_button)
        chat_l.addLayout(row)
        root.addWidget(chat, 1)
        root.addWidget(muted_label(
            "Құпиялық: деректерді AI-ға жіберу тек құсбелгіні қосып, сұрауды растаған кезде орындалады. "
            "AI түсіндірмесі медициналық диагноз емес. Шұғыл белгілер болса, медициналық көмекке жүгініңіз."
        ))

        for item in load_data().get("chat", [])[-8:]:
            question = item.get("q", "")
            answer = item.get("a", "")
            self.history.appendPlainText(f"Сіз: {question}\nAI: {answer}\n")
            self.conversation.append({"role": "user", "text": question})
            self.conversation.append({"role": "assistant", "text": answer})

    def _get_patient_id(self):
        patient_id = self.current_user.get("patient_id")
        if patient_id:
            return patient_id
        user_id = self.current_user.get("id")
        if user_id and DB.is_ready():
            patient = self.patient_repo.get_for_user(user_id)
            if patient:
                patient_id = patient["id"]
                self.current_user["patient_id"] = patient_id
        return patient_id

    def send(self):
        if not self.ai.client:
            QMessageBox.information(self, "AI қосылмаған", self.ai.client_error)
            return
        question = self.message.text().strip()
        if not question:
            return
        if self._worker and self._worker.isRunning():
            QMessageBox.information(self, "AI", "Алдыңғы сұрау өңделіп жатыр. Оның аяқталуын күтіңіз.")
            return

        context = ""
        if self.include_data.isChecked():
            if not DB.is_ready():
                QMessageBox.warning(self, "Деректер қолжетімсіз", "Медициналық деректерді қазір жүктеу мүмкін емес.")
                return
            patient_id = self._get_patient_id()
            if not patient_id:
                QMessageBox.warning(self, "Пациент профилі", "Бұл аккаунтқа пациент профилі байланыстырылмаған.")
                return
            try:
                context = self.context_service.build_context(patient_id)
            except Exception as error:
                QMessageBox.warning(self, "Деректерді оқу", str(error))
                return
            consent = QMessageBox.question(
                self,
                "Медициналық деректерді AI-ға жіберу",
                "Соңғы зертханалық көрсеткіштер, денсаулық метрикалары және маршрут мәртебесі "
                "OpenAI API қызметіне сұрауыңызбен бірге жіберіледі. Аты-жөніңіз, телефоныңыз "
                "және email мекенжайыңыз бұл контекстке кірмейді. Жалғастырасыз ба?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if consent != QMessageBox.StandardButton.Yes:
                return

        self.pending_context = context
        self.history.appendPlainText("Сіз: " + question + "\nAI: жауап дайындалып жатыр...\n")
        if context:
            self.history.appendPlainText("[AI сұрауына жеке медициналық деректердің қысқаша контексті қосылды.]\n")
        self.message.clear()
        self.send_button.setEnabled(False)
        self._worker = Worker(self.ai.ask, question, context, list(self.conversation))
        self._worker.done.connect(lambda answer: self.answer_ready(question, answer))
        self._worker.failed.connect(self.answer_error)
        self._worker.start()

    def answer_ready(self, question, answer):
        self.send_button.setEnabled(True)
        self.history.appendPlainText("AI: " + answer + "\n")
        self.conversation.append({"role": "user", "text": question})
        self.conversation.append({"role": "assistant", "text": answer})
        add_record("chat", {"q": question, "a": answer})
        if DB.is_ready():
            patient_id = self._get_patient_id()
            if patient_id:
                summary = question
                if self.pending_context:
                    summary += "\n\nAI-ға берілген деректер контексті: " + self.pending_context[:4000]
                self.history_repo.add(
                    patient_id, None, "chat", summary, answer, self.ai.model,
                    user_id=self.current_user.get("id")
                )
        self.pending_context = ""

    def answer_error(self, error):
        self.send_button.setEnabled(True)
        self.pending_context = ""
        self.history.appendPlainText("AI: " + error + "\n")
        QMessageBox.information(self, "AI қызметі", error)
