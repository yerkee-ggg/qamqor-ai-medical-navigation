from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QFrame, QListWidget, QProgressBar, QMessageBox, QLineEdit, QComboBox, QDialog, QFormLayout
)
from app.db import DB
from app.repositories import AppointmentRepository, PatientRepository, DocumentRepository, LabRepository
from app.audit import log_action
from app.local_store import load_data, add_record
from app.ui.widgets import card, muted_label, green_button, page_heading


class CabinetPage(QWidget):
    def __init__(self, go_to=None, current_user=None):
        super().__init__()
        self.go_to = go_to or (lambda page: None)
        self.current_user = current_user or {}
        self.appointments = AppointmentRepository()
        self.patients = PatientRepository()
        self.documents = DocumentRepository()
        self.labs = LabRepository()
        root = QVBoxLayout(self)
        root.setContentsMargins(34, 24, 34, 28)
        root.setSpacing(16)
        user_name = self.current_user.get("name") or "Құрметті пайдаланушы"
        root.addWidget(page_heading("ЖЕКЕ КАБИНЕТ", f"Сәлеметсіз бе, {user_name}!",
                                    "Денсаулығыңызға қатысты маңызды ақпарат — бір жерде."))

        body = QHBoxLayout()
        body.setSpacing(14)
        menu, menu_layout = card()
        menu.setFixedWidth(230)
        menu_layout.addWidget(QLabel("Жеке кабинет мәзірі"))
        self.menu_buttons = []
        for i, text in enumerate(["Шолу", "Қабылдаулар", "Медициналық құжаттар", "Талдаулар динамикасы",
                                  "Менің маршрутым", "Клиникалар картасы", "Отбасылық кабинет", "AI көмекші"]):
            b = QPushButton(f"{text}     {i+1}")
            b.setObjectName("SmallButton")
            page_map = {"Шолу": "cabinet", "Қабылдаулар": "booking", "Медициналық құжаттар": "documents",
                        "Талдаулар динамикасы": "labs", "Менің маршрутым": "route",
                        "Клиникалар картасы": "map", "Отбасылық кабинет": "cabinet", "AI көмекші": "ai"}
            b.clicked.connect(lambda checked=False, p=page_map[text]: self.go_to(p))
            menu_layout.addWidget(b)
            self.menu_buttons.append(b)
        menu_layout.addStretch()
        body.addWidget(menu)

        centre = QVBoxLayout()
        centre.setSpacing(12)
        next_card, next_l = card("Келесі қабылдау")
        header = QHBoxLayout()
        header.addWidget(muted_label("Жақын арадағы жоспарланған қабылдау"))
        header.addStretch()
        header.addWidget(QLabel("Расталды"))
        next_l.addLayout(header)
        appointment = self._next_appointment()
        self.appointment_label = QLabel(appointment)
        self.appointment_label.setObjectName("CardTitle")
        self.appointment_label.setWordWrap(True)
        next_l.addWidget(self.appointment_label)
        controls = QHBoxLayout()
        route_btn = green_button("Маршрутты көру")
        route_btn.clicked.connect(lambda: self.go_to("route"))
        details_btn = green_button("Қабылдау мәліметтері")
        details_btn.clicked.connect(lambda: self.go_to("booking"))
        controls.addWidget(route_btn)
        controls.addWidget(details_btn)
        next_l.addLayout(controls)
        centre.addWidget(next_card)

        route_card, route_l = card("Менің маршрутым")
        row = QHBoxLayout()
        for title, sub, value in [("Жазылу", "Расталды", 100), ("Дайындық", "2 / 3 дайын", 66), ("Қабылдау", "12 қараша, 10:30", 35)]:
            col = QVBoxLayout()
            col.addWidget(QLabel(title))
            col.addWidget(muted_label(sub))
            bar = QProgressBar()
            bar.setValue(value)
            bar.setTextVisible(False)
            col.addWidget(bar)
            row.addLayout(col, 1)
        route_l.addLayout(row)
        centre.addWidget(route_card)

        prepare, prep_l = card("Қабылдауға дайындық тізімі")
        for text in ["Жеке куәлікті дайындау", "Алдыңғы тексеру нәтижелерін тіркеу", "Қабылдауға қатысты сұрақтарды жазу"]:
            from PySide6.QtWidgets import QCheckBox
            check = QCheckBox(text)
            prep_l.addWidget(check)
        centre.addWidget(prepare)
        centre.addStretch()
        body.addLayout(centre, 2)

        right = QVBoxLayout()
        reminder, reminder_l = card("♧  Еске салғыш", "BlueCard")
        reminder_l.addWidget(QLabel("Қабылдауға 15 минут ерте келіңіз"))
        reminder_l.addWidget(muted_label("Құжаттарыңызды және алдыңғы талдау нәтижелерін өзіңізбен бірге алыңыз."))
        right.addWidget(reminder)
        docs, docs_l = card("Құжаттар")
        docs_l.addWidget(muted_label(self._document_count()))
        docs_btn = green_button("Құжаттарды ашу")
        docs_btn.clicked.connect(lambda: self.go_to("documents"))
        docs_l.addWidget(docs_btn)
        right.addWidget(docs)
        family, family_l = card("Отбасылық кабинет", "MintCard")
        family_l.addWidget(muted_label("Отбасы мүшелерінің қабылдаулары мен тексерулерін келісім арқылы бақылаңыз."))
        family_btn = green_button("Отбасы мүшесін қосу")
        family_btn.clicked.connect(self.add_family_member)
        family_l.addWidget(family_btn)
        right.addWidget(family)
        labs, labs_l = card("Талдаулар динамикасы")
        labs_l.addWidget(muted_label("Соңғы талдау көрсеткіштерін салыстыру үшін «Талдаулар» бөлімін ашыңыз."))
        right.addWidget(labs)
        right.addStretch()
        body.addLayout(right, 1)
        root.addLayout(body, 1)

    def _get_patient_id(self):
        patient_id = self.current_user.get("patient_id")
        if patient_id:
            return patient_id
        user_id = self.current_user.get("id")
        if DB.is_ready() and user_id:
            patient = self.patients.get_for_user(user_id)
            if patient:
                self.current_user["patient_id"] = patient["id"]
                return patient["id"]
        return None

    def _next_appointment(self):
        if DB.is_ready():
            patient_id = self._get_patient_id()
            if not patient_id:
                return "Аккаунтқа пациент профилі байланыстырылмаған. Жеке медициналық деректерді көру үшін профильді толықтырыңыз."
            rows = self.appointments.list_upcoming(1, patient_id)
            if rows:
                row = rows[0]
                return f"{row['doctor_name']} · {row['specialization']}\n{row['clinic_name']}\n{row['appointment_at']}"
            return "Қазір жоспарланған қабылдау жоқ. Дәрігерге жазылу бөлімінен қабылдау уақытын таңдаңыз."

        local = load_data().get("appointments", [])
        if local:
            row = local[-1]
            return f"{row.get('doctor')} · {row.get('specialty')}\n{row.get('clinic')}\n{row.get('date')} · {row.get('time')}"
        return "Қазір жоспарланған қабылдау жоқ. Дәрігерге жазылу бөлімінен қабылдау уақытын таңдаңыз."

    def _document_count(self):
        if DB.is_ready():
            patient_id = self._get_patient_id()
            if not patient_id:
                return "Пациент профилі байланыстырылмаған"
            rows = self.documents.list_documents(patient_id)
            return f"{len(rows)} құжат сақталған"
        return f"{len(load_data().get('documents', []))} файл жергілікті сақталған"

    def add_family_member(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Отбасы мүшесін қосу")
        form = QFormLayout(dialog)
        name = QLineEdit()
        relation = QComboBox()
        relation.addItems(["Анасы", "Әкесі", "Бала", "Жұбайы", "Басқа"])
        phone = QLineEdit()
        from PySide6.QtWidgets import QCheckBox, QDialogButtonBox
        consent = QCheckBox("Медициналық ақпаратты көруге келісім берілді")
        form.addRow("Аты-жөні", name)
        form.addRow("Туыстық қатынас", relation)
        form.addRow("Телефон", phone)
        form.addRow("Келісім", consent)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            if not name.text().strip():
                QMessageBox.warning(self, "Қате", "Аты-жөнін енгізіңіз.")
                return
            if DB.is_ready() and self.current_user.get("id"):
                conn = DB.connect()
                if not conn:
                    QMessageBox.warning(self, "Сақтау қатесі", "Мәліметті сақтау мүмкін болмады. Қайтадан көріңіз.")
                    return
                try:
                    with conn.cursor() as cur:
                        cur.execute(
                            """INSERT INTO "Patients" (full_name, phone)
                               VALUES (%s, %s) RETURNING id""",
                            (name.text().strip(), phone.text().strip()),
                        )
                        patient_id = cur.fetchone()["id"]
                        cur.execute(
                            """INSERT INTO "FamilyMembers" (user_id, patient_id, relationship,
                               has_access_consent, consent_date)
                               VALUES (%s, %s, %s, %s, CASE WHEN %s THEN CURRENT_TIMESTAMP ELSE NULL END)""",
                            (self.current_user["id"], patient_id, relation.currentText(),
                             consent.isChecked(), consent.isChecked()),
                        )
                    conn.commit()
                    log_action(self.current_user["id"], "Отбасы мүшесін қосу", relation.currentText())
                    QMessageBox.information(self, "Сақталды", "Отбасы мүшесі сәтті қосылды.")
                except Exception as error:
                    conn.rollback()
                    QMessageBox.warning(self, "Сақтау қатесі", str(error))
                finally:
                    conn.close()
            else:
                add_record("family", {"name": name.text().strip(), "relationship": relation.currentText(),
                                       "phone": phone.text().strip(), "consent": consent.isChecked()})
                QMessageBox.information(self, "Сақталды", "Отбасы мүшесі осы құрылғыда сақталды.")
