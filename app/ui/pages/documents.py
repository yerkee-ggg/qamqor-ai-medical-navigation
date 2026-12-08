from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QFileDialog, QPlainTextEdit, QTableWidget, QTableWidgetItem, QMessageBox, QComboBox, QInputDialog
)
from PySide6.QtGui import QTextDocument, QFont
from PySide6.QtPrintSupport import QPrinter
from app.db import DB
from app.repositories import PatientRepository, DocumentRepository, AIHistoryRepository
from app.services.document_service import DocumentService
from app.services.ai_service import AIService
from app.services.email_service import EmailService
from app.audit import log_action
from app.local_store import add_record
from app.ui.widgets import Worker, card, page_heading, muted_label, green_button


class DocumentsPage(QWidget):
    def __init__(self, current_user=None):
        super().__init__()
        self.current_user = current_user or {}
        self.service = DocumentService()
        self.ai = AIService()
        self.ai_history = AIHistoryRepository()
        self.current_file = None
        self.patient_id = self.current_user.get("patient_id")
        self.document_id = None
        self.analysis_text = ""
        self.email_service = EmailService()
        root = QVBoxLayout(self)
        root.setContentsMargins(34, 24, 34, 28)
        root.setSpacing(14)
        root.addWidget(page_heading("Медициналық құжаттар", "AI арқылы медициналық құжаттарды талдау",
                                    "PDF, JPG немесе PNG құжатыңызды жүктеңіз. Жүйе мәтінді оқып, түсіндіруге көмектеседі."))

        upload, upload_l = card(object_name="BlueCard")
        row = QHBoxLayout()
        info = QVBoxLayout()
        info.addWidget(QLabel("♧  Құжатты жүктеу"))
        info.addWidget(muted_label("PDF немесе сурет форматы · Ең үлкен өлшем 10 МБ"))
        row.addLayout(info, 1)
        self.upload_button = green_button("Жаңа құжат жүктеу", True)
        self.upload_button.clicked.connect(self.choose_file)
        row.addWidget(self.upload_button)
        upload_l.addLayout(row)
        root.addWidget(upload)

        body = QHBoxLayout()
        body.setSpacing(14)
        left, left_l = card("Нәтиже дайын")
        self.file_label = muted_label("Әзірге құжат таңдалмады.")
        left_l.addWidget(self.file_label)
        self.text_box = QPlainTextEdit()
        self.text_box.setPlaceholderText("Жүктелген құжаттан оқылған мәтін осы жерде көрсетіледі...")
        self.text_box.setMinimumHeight(170)
        left_l.addWidget(self.text_box)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Көрсеткіш", "Мәні", "Өлшем бірлігі"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setMinimumHeight(160)
        left_l.addWidget(self.table)
        self.analyze_button = green_button("AI арқылы түсіндіру", True)
        self.analyze_button.setEnabled(False)
        self.analyze_button.clicked.connect(self.analyze_document)
        left_l.addWidget(self.analyze_button, 0, Qt.AlignmentFlag.AlignLeft)
        action_row = QHBoxLayout()
        self.export_button = green_button("Есепті экспорттау")
        self.export_button.clicked.connect(self.export_report)
        self.email_button = green_button("Email-ға жіберу")
        self.email_button.clicked.connect(self.send_report_email)
        self.export_button.setEnabled(False)
        self.email_button.setEnabled(False)
        action_row.addWidget(self.export_button)
        action_row.addWidget(self.email_button)
        action_row.addStretch()
        left_l.addLayout(action_row)
        body.addWidget(left, 2)

        right = QVBoxLayout()
        hint, hint_l = card("Біз сізге көмектесеміз", "MintCard")
        hint_l.addWidget(muted_label("Жүйе құжаттағы мәтінді оқиды, көрсеткіштерді бөліп көрсетеді және AI арқылы түсініктеме дайындайды."))
        hint_l.addWidget(muted_label("AI түсіндірмесі диагноз емес. Нәтижені дәрігермен бірге қараңыз."))
        right.addWidget(hint)
        progress, progress_l = card("Құжатты жүктеу — қадамдар")
        self.status_label = QLabel("1. Файлды таңдау\n2. Мәтінді оқу\n3. Көрсеткіштерді көрсету\n4. AI түсіндірмесі")
        self.status_label.setObjectName("Muted")
        progress_l.addWidget(self.status_label)
        right.addWidget(progress)
        body.addLayout(right, 1)
        root.addLayout(body, 1)
        self._worker = None

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Медициналық құжатты таңдау", "",
            "Құжаттар (*.pdf *.png *.jpg *.jpeg *.bmp *.tif *.tiff)"
        )
        if not path:
            return
        if self._worker and self._worker.isRunning():
            QMessageBox.information(self, "Өңдеу жүріп жатыр", "Алдыңғы құжат өңделіп болғанша күтіңіз.")
            return
        if Path(path).stat().st_size > 10 * 1024 * 1024:
            QMessageBox.warning(self, "Файл көлемі", "Файл көлемі 10 МБ-тан аспауы керек.")
            return
        self.file_label.setText(f"Оқылып жатыр: {Path(path).name}")
        self.status_label.setText("Құжат өңделіп жатыр. Күте тұрыңыз...")
        self.upload_button.setEnabled(False)
        self._worker = Worker(self.service.read_file, path)
        self._worker.done.connect(self.file_loaded)
        self._worker.failed.connect(self.file_error)
        self._worker.start()

    def file_loaded(self, result):
        self.upload_button.setEnabled(True)
        self.current_file = result
        text = result.get("text", "")
        self.text_box.setPlainText(text or "Құжаттан мәтін табылмады.")
        values = self.service.extract_common_values(text)
        self.table.setRowCount(len(values))
        for row, data in enumerate(values):
            for col, value in enumerate(data):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))
        self.file_label.setText(f"Файл сақталды: {result['name']}\n{result['path']}")
        self.status_label.setText(f"Файл сақталды. Мәтіннен табылған көрсеткіш саны: {len(values)}. Құжатты AI арқылы талдау үшін батырманы басыңыз.")
        self.analyze_button.setEnabled(bool(result.get("path")))
        add_record("documents", {"name": result["name"], "path": result["path"]})
        if DB.is_ready() and not self.patient_id and self.current_user.get("id"):
            patient_row = PatientRepository().get_for_user(self.current_user["id"])
            self.patient_id = patient_row["id"] if patient_row else None
            if self.patient_id:
                self.current_user["patient_id"] = self.patient_id
        if self.patient_id:
            saved = self.service.save_metadata(self.patient_id, result)
            self.document_id = saved["id"] if saved else None
            self.service.save_detected_labs(self.patient_id, values)
        elif DB.is_ready():
            self.file_label.setText(self.file_label.text() + "\nПациент профилі аккаунтқа байланыстырылмаған. Файл компьютерде сақталды, базаға тіркелмеді.")
        self.export_button.setEnabled(True)
        self.email_button.setEnabled(True)
        if self.current_user.get("id"):
            log_action(self.current_user["id"], "Медициналық құжатты жүктеу", result["name"])

    def file_error(self, error):
        self.upload_button.setEnabled(True)
        self.status_label.setText("Құжатты оқу кезінде қате пайда болды.")
        QMessageBox.warning(self, "Құжатты оқу", error)

    def analyze_document(self):
        if not self.current_file:
            QMessageBox.information(self, "Құжат жоқ", "Алдымен PDF немесе PNG/JPG файлын жүктеңіз.")
            return
        text = self.current_file.get("text", "")
        answer = QMessageBox.question(
            self, "Құжатты AI-ға жіберу",
            "Құжат мәтіні немесе суреті сыртқы AI қызметіне жіберіледі. Нақты пациенттің аты-жөні, ЖСН, телефон және басқа жеке деректерін алдын ала алып тастаңыз. Файлды жіберуге келісесіз бе?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        if self._worker and self._worker.isRunning():
            QMessageBox.information(self, "Өңдеу жүріп жатыр", "Алдыңғы операция аяқталғанша күтіңіз.")
            return
        self.analyze_button.setEnabled(False)
        self.upload_button.setEnabled(False)
        self.status_label.setText("AI құжатты түсіндіріп жатыр...")
        self._worker = Worker(self.ai.explain_file, self.current_file["path"], text)
        self._worker.done.connect(self.analysis_done)
        self._worker.failed.connect(self.analysis_error)
        self._worker.start()

    def analysis_done(self, result):
        self.analyze_button.setEnabled(True)
        self.upload_button.setEnabled(True)
        self.analysis_text = result
        self.text_box.appendPlainText("\n\n--- AI ТҮСІНДІРМЕСІ ---\n" + result)
        self.status_label.setText("AI түсіндірмесі дайын. Бұл медициналық диагноз емес.")
        if DB.is_ready() and self.patient_id:
            self.ai_history.add(self.patient_id, self.document_id, "document_explanation",
                                self.current_file.get("text", "")[:5000] or self.current_file.get("name", ""),
                                result, self.ai.model, user_id=self.current_user.get("id"))

    def export_report(self):
        if not self.current_file:
            QMessageBox.information(self, "Есеп", "Алдымен құжат жүктеңіз.")
            return
        path, selected = QFileDialog.getSaveFileName(
            self, "Есепті сақтау", "qamqor_medical_report.txt",
            "Мәтіндік файл (*.txt);;PDF құжаты (*.pdf)"
        )
        if not path:
            return
        report = (
            "Qamqor AI — медициналық құжат есебі\n"
            f"Файл: {self.current_file.get('name', '')}\n\n"
            "Құжаттан оқылған мәтін:\n"
            + self.current_file.get("text", "Мәтін табылмады.")
            + "\n\nAI түсіндірмесі:\n"
            + (self.analysis_text or "AI талдауы әлі орындалмаған.")
            + "\n\nЕскерту: бұл есеп диагноз емес. Нәтижені дәрігермен талқылаңыз."
        )
        try:
            if path.lower().endswith(".pdf"):
                document = QTextDocument()
                document.setDefaultFont(QFont("Arial", 10))
                document.setPlainText(report)
                printer = QPrinter(QPrinter.PrinterMode.HighResolution)
                printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
                printer.setOutputFileName(path)
                document.print_(printer)
            else:
                if not path.lower().endswith(".txt"):
                    path += ".txt"
                Path(path).write_text(report, encoding="utf-8")
            QMessageBox.information(self, "Экспорт", f"Есеп сақталды:\n{path}")
            if self.current_user.get("id"):
                log_action(self.current_user["id"], "Есепті экспорттау", path)
        except Exception as error:
            QMessageBox.warning(self, "Экспорт қатесі", str(error))

    def send_report_email(self):
        if not self.current_file:
            QMessageBox.information(self, "Email", "Алдымен құжат жүктеңіз.")
            return
        email, accepted = QInputDialog.getText(self, "Есепті жіберу", "Алушының email мекенжайы:")
        if not accepted or not email.strip():
            return
        confirm = QMessageBox.question(
            self, "Медициналық деректерді жіберу",
            "Бұл хатта медициналық құжат мәтіні мен AI түсіндірмесі болуы мүмкін.\n"
            "Алушы мекенжайын тексеріп, пациенттің келісімін алғаныңызды растаңыз.\n\n"
            "Жалғастырасыз ба?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return
        report = (
            f"Qamqor AI медициналық есебі\nФайл: {self.current_file.get('name', '')}\n\n"
            f"Құжат мәтіні:\n{self.current_file.get('text', '')[:8000]}\n\n"
            f"AI түсіндірмесі:\n{self.analysis_text or 'AI талдауы орындалмаған.'}\n\n"
            "Ескерту: бұл материал медициналық диагноз емес."
        )
        try:
            self.email_service.send_report(email.strip(), report)
            QMessageBox.information(self, "Email", "Есеп электрондық поштаға жіберілді.")
            if self.current_user.get("id"):
                log_action(self.current_user["id"], "Есепті email арқылы жіберу", email.strip())
        except Exception as error:
            QMessageBox.warning(self, "Email жіберу", str(error))

    def analysis_error(self, error):
        self.analyze_button.setEnabled(True)
        self.upload_button.setEnabled(True)
        self.status_label.setText("AI қызметі қосылмаған немесе сұраныс орындалмады.")
        QMessageBox.warning(self, "AI талдауы", error)
