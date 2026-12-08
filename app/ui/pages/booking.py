from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from PySide6.QtCore import Qt, QDate, QLocale
from PySide6.QtGui import QPixmap, QPalette, QColor
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QFrame, QComboBox, QDateEdit, QLineEdit, QScrollArea, QMessageBox,
    QDialog, QFormLayout, QDialogButtonBox
)
from app.db import DB
from app.repositories import DoctorRepository, PatientRepository, AppointmentRepository
from app.local_store import add_record, load_data
from app.ui.widgets import card, page_heading, muted_label, green_button


DEMO_DOCTORS = [
    {"id": None, "full_name": "Айдана Мұратқызы Сәрсенова", "specialization": "Кардиолог",
     "experience_years": 18, "clinic_name": "Демо медициналық орталығы", "city": "Астана",
     "address": "Астана", "consultation_price": 12000, "language": "Қазақша, орысша"},
    {"id": None, "full_name": "Ерлан Болатұлы Әбішев", "specialization": "Терапевт",
     "experience_years": 15, "clinic_name": "Демо медициналық орталығы", "city": "Астана",
     "address": "Астана", "consultation_price": 10000, "language": "Қазақша, орысша"},
    {"id": None, "full_name": "Мадина Асқарқызы Төлегенова", "specialization": "Невролог",
     "experience_years": 12, "clinic_name": "Демо медициналық орталығы", "city": "Астана",
     "address": "Астана", "consultation_price": 11000, "language": "Қазақша"},
]


class BookingPage(QWidget):
    def __init__(self, current_user=None):
        super().__init__()
        self.current_user = current_user or {}
        self.doctors_repo = DoctorRepository()
        self.patient_repo = PatientRepository()
        self.app_repo = AppointmentRepository()
        self.doctors = []
        self.selected_doctor = None
        self.selected_time = "10:30"

        root = QVBoxLayout(self)
        root.setContentsMargins(34, 25, 34, 28)
        root.setSpacing(16)
        root.addWidget(page_heading("Қабылдауға жазылу", "Өзіңізге лайық дәрігерді табыңыз",
                                    "Мамандықты, тілді және күнді таңдаңыз. Көрсетілген бос уақыттар клиника кестесімен расталуы керек."))

        filters, fl = card()
        row = QHBoxLayout()
        self.specialty = QComboBox()
        self.specialty.addItems(["Барлық мамандық", "Кардиолог", "Терапевт", "Невролог", "Офтальмолог", "Педиатр", "Стоматолог"])
        self.city = QComboBox()
        self.city.addItems(["Астана", "Алматы", "Қарағанды"])
        self.language = QComboBox()
        self.language.addItems(["Барлық тіл", "Қазақша", "Орысша"])
        self.date = QDateEdit()
        self.date.setLocale(QLocale(QLocale.Language.Kazakh, QLocale.Country.Kazakhstan))
        self.date.setCalendarPopup(True)
        self.date.setDate(QDate.currentDate().addDays(1))
        self.date.setDisplayFormat("dd MMMM yyyy")
        for label, widget in [("Мамандық", self.specialty), ("Қала", self.city),
                              ("Қабылдау тілі", self.language), ("Күн", self.date)]:
            col = QVBoxLayout()
            name = QLabel(label)
            name.setObjectName("Tiny")
            col.addWidget(name)
            col.addWidget(widget)
            row.addLayout(col, 1)
        fl.addLayout(row)
        root.addWidget(filters)

        body = QHBoxLayout()
        body.setSpacing(16)
        left = QVBoxLayout()
        self.count_label = QLabel("Дәрігерлер тізімі")
        self.count_label.setObjectName("CardTitle")
        left.addWidget(self.count_label)
        self.doctor_area = QScrollArea()
        self.doctor_area.setObjectName("DoctorScrollArea")
        self.doctor_area.setWidgetResizable(True)
        self.doctor_area.setFrameShape(QFrame.Shape.NoFrame)
        # Force a light background for the scroll area and its viewport.
        # This prevents Windows dark theme / native palette from showing black gaps
        # between the white doctor cards.
        self.doctor_area.setStyleSheet("""
            QScrollArea#DoctorScrollArea {
                background-color: #F4F8F6;
                border: none;
            }
            QScrollArea#DoctorScrollArea QWidget#qt_scrollarea_viewport {
                background-color: #F4F8F6;
                border: none;
            }
            QScrollBar:vertical {
                background: #EAF2ED;
                width: 12px;
                margin: 2px;
                border: none;
                border-radius: 6px;
            }
            QScrollBar::handle:vertical {
                background: #C5D9CE;
                min-height: 32px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical:hover {
                background: #9FBFAE;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
                border: none;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """)
        self.doctor_area.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.doctor_area.setAutoFillBackground(True)
        self.doctor_area.viewport().setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.doctor_area.viewport().setAutoFillBackground(True)
        self.doctor_area.viewport().setStyleSheet("background: #F4F8F6; border: none;")
        viewport_palette = self.doctor_area.viewport().palette()
        viewport_palette.setColor(QPalette.ColorRole.Window, QColor("#F4F8F6"))
        self.doctor_area.viewport().setPalette(viewport_palette)

        self.doctor_container = QWidget()
        self.doctor_container.setObjectName("DoctorListContainer")
        self.doctor_container.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.doctor_container.setAutoFillBackground(True)
        container_palette = self.doctor_container.palette()
        container_palette.setColor(QPalette.ColorRole.Window, QColor("#F4F8F6"))
        self.doctor_container.setPalette(container_palette)
        self.doctor_container.setStyleSheet("QWidget#DoctorListContainer { background-color: #F4F8F6; border: 0; }")
        self.doctor_layout = QVBoxLayout(self.doctor_container)
        self.doctor_layout.setContentsMargins(0, 0, 4, 0)
        self.doctor_layout.setSpacing(12)
        self.doctor_area.setWidget(self.doctor_container)
        left.addWidget(self.doctor_area)
        body.addLayout(left, 2)

        side, side_layout = card(object_name="SelectedCard")
        self.confirm_title = QLabel("Қабылдауды таңдаңыз")
        self.confirm_title.setObjectName("CardTitle")
        side_layout.addWidget(self.confirm_title)
        self.confirm_text = muted_label("Дәрігер карточкасынан уақытты таңдаңыз. Содан кейін жазылуды растай аласыз.")
        side_layout.addWidget(self.confirm_text)
        self.patient_name = QLineEdit()
        self.patient_name.setPlaceholderText("Пациенттің аты-жөні")
        self.patient_phone = QLineEdit()
        self.patient_phone.setPlaceholderText("Телефон нөмірі")
        self.patient_name.setText(self.current_user.get("name", ""))
        self.patient_phone.setText(self.current_user.get("phone", ""))
        side_layout.addWidget(QLabel("Пациент"))
        side_layout.addWidget(self.patient_name)
        side_layout.addWidget(self.patient_phone)
        self.confirm_button = green_button("Жазылуды растау", True)
        self.confirm_button.clicked.connect(self.confirm_booking)
        side_layout.addWidget(self.confirm_button)
        side_layout.addStretch()
        body.addWidget(side, 1)
        root.addLayout(body, 1)

        self.specialty.currentTextChanged.connect(self.load_doctors)
        self.city.currentTextChanged.connect(self.load_doctors)
        self.language.currentTextChanged.connect(self.load_doctors)
        self.date.dateChanged.connect(self.load_doctors)
        self.load_doctors()

    def load_doctors(self):
        while self.doctor_layout.count():
            item = self.doctor_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        spec = "" if self.specialty.currentText() == "Барлық мамандық" else self.specialty.currentText()
        connected = DB.is_ready()
        doctors = self.doctors_repo.list_doctors(spec, self.city.currentText()) if connected else []
        if not connected:
            doctors = list(DEMO_DOCTORS)
            if spec:
                doctors = [d for d in doctors if spec.lower() in d.get("specialization", "").lower()]
            city = self.city.currentText()
            doctors = [d for d in doctors if city.lower() == d.get("city", "").lower()]
        language = self.language.currentText()
        if language != "Барлық тіл":
            doctors = [d for d in doctors if language.lower() in (d.get("language") or "").lower()]
        self.selected_doctor = None
        self.selected_time = None
        self.confirm_title.setText("Қабылдауды таңдаңыз")
        self.confirm_text.setText("Дәрігер карточкасынан бос уақытты таңдаңыз.")
        self.doctors = list(doctors)
        self.count_label.setText(f"{len(self.doctors)} дәрігер табылды")
        if not self.doctors:
            self.doctor_layout.addWidget(muted_label("Таңдалған шарттар бойынша дәрігерлер табылмады. Іздеу параметрлерін өзгертіп көріңіз."))
            return
        for doctor in self.doctors:
            self.add_doctor_card(doctor)

    def add_doctor_card(self, doctor):
        frame, layout = card(object_name="Card")
        top = QHBoxLayout()
        photo = QLabel()
        photo.setFixedSize(62, 68)
        photo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        doctor_index = (self.doctors.index(doctor) % 3) + 1
        photo_path = Path(__file__).resolve().parents[3] / "assets" / f"doctor_{doctor_index}.png"
        photo_pixmap = QPixmap(str(photo_path))
        if not photo_pixmap.isNull():
            photo.setPixmap(photo_pixmap.scaled(62, 68, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation))
        else:
            photo.setText("♙")
            photo.setStyleSheet("background:#E4F4E9; border-radius:8px; font-size:24px; color:#0B817A;")
        top.addWidget(photo)
        info = QVBoxLayout()
        name = QLabel(doctor.get("full_name", "Дәрігер"))
        name.setObjectName("CardTitle")
        info.addWidget(name)
        info.addWidget(muted_label(f"{doctor.get('specialization', '')} · {doctor.get('experience_years') or 0} жыл тәжірибе"))
        info.addWidget(muted_label(f"{doctor.get('clinic_name') or 'Медициналық мекеме'} · {doctor.get('city') or 'Астана'}"))
        info.addWidget(muted_label(f"Қабылдау тілі: {doctor.get('language') or 'Қазақша, орысша'}"))
        top.addLayout(info, 1)
        price = QLabel(f"{doctor.get('consultation_price') or 'Бағасы көрсетілмеген'} ₸" if doctor.get("consultation_price") else "Бағасы нақтыланады")
        price.setStyleSheet("font-weight:700; color:#35443D;")
        top.addWidget(price, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(top)
        time_row = QHBoxLayout()
        time_row.addWidget(muted_label(self.date.locale().toString(self.date.date(), "dd MMMM, dddd")))
        database_ready = DB.is_ready() and doctor.get("id")
        if database_ready:
            available = self.app_repo.list_available_slots(doctor["id"], self.date.date().toPython())
            if not available:
                no_slots = muted_label("Бұл күнге бос қабылдау уақыты жоқ.")
                layout.addWidget(no_slots)
            time_values = available
        else:
            date_text = self.date.date().toString("yyyy-MM-dd")
            booked = {r.get("time") for r in load_data().get("appointments", [])
                      if r.get("date") == date_text and r.get("doctor") == doctor.get("full_name")}
            time_values = [t for t in ["09:00", "10:30", "11:00", "14:00"] if t not in booked]
            if not time_values:
                layout.addWidget(muted_label("Демо уақыттары бос емес."))
        for time_text in time_values:
            btn = QPushButton(time_text)
            btn.setObjectName("SmallButton")
            btn.clicked.connect(lambda checked=False, d=doctor, t=time_text: self.select_slot(d, t))
            time_row.addWidget(btn)
        time_row.addStretch()
        layout.addLayout(time_row)
        self.doctor_layout.addWidget(frame)

    def select_slot(self, doctor, time_text):
        self.selected_doctor = doctor
        self.selected_time = time_text
        self.confirm_title.setText("Қабылдау таңдалды")
        self.confirm_text.setText(
            f"{doctor.get('full_name')}\n{doctor.get('specialization')}\n"
            f"{doctor.get('clinic_name') or 'Клиника'}\n{self.date.date().toString('dd.MM.yyyy')} · {time_text}"
        )

    def confirm_booking(self):
        if not self.selected_doctor:
            QMessageBox.information(self, "Qamqor AI", "Алдымен дәрігер мен қабылдау уақытын таңдаңыз.")
            return
        if not self.patient_name.text().strip() or not self.patient_phone.text().strip():
            QMessageBox.warning(self, "Мәліметтер қажет", "Пациенттің аты-жөні мен телефонын енгізіңіз.")
            return
        date_text = self.date.date().toString("yyyy-MM-dd")
        appointment_at = datetime.strptime(
            f"{date_text} {self.selected_time}", "%Y-%m-%d %H:%M"
        ).replace(tzinfo=ZoneInfo("Asia/Almaty"))
        doctor = self.selected_doctor
        if DB.is_ready() and doctor.get("id") and doctor.get("clinic_id"):
            if self.selected_time not in self.app_repo.list_available_slots(doctor["id"], self.date.date().toPython()):
                QMessageBox.warning(self, "Уақыт бос емес", "Бұл уақыт клиника кестесінде жоқ немесе басқа пациент алып қойған. Басқа уақыт таңдаңыз.")
                self.load_doctors()
                return
            patient_id = self.current_user.get("patient_id")
            if not patient_id and self.current_user.get("id"):
                patient_row = self.patient_repo.get_for_user(self.current_user["id"])
                patient_id = patient_row["id"] if patient_row else None
            if not patient_id:
                patient = self.patient_repo.add_patient(self.patient_name.text().strip(), self.patient_phone.text().strip())
                patient_id = patient["id"] if patient else None
            if not patient_id:
                QMessageBox.critical(self, "Қате", f"Пациентті сақтау мүмкін болмады. {DB.last_error}")
                return
            result = self.app_repo.create(patient_id, doctor["id"], doctor["clinic_id"], appointment_at,
                                          "Қосымша арқылы жазылды")
            if not result:
                QMessageBox.critical(self, "Қате", f"Қабылдауды сақтау мүмкін болмады. {DB.last_error}")
                return
            message = "Қабылдау өтінімі сәтті сақталды."
        else:
            add_record("appointments", {
                "patient": self.patient_name.text().strip(), "phone": self.patient_phone.text().strip(),
                "doctor": doctor.get("full_name"), "specialty": doctor.get("specialization"),
                "clinic": doctor.get("clinic_name"), "date": date_text, "time": self.selected_time,
                "status": "Демо режим"
            })
            message = "Өтінім осы құрылғыда сақталды. Қабылдау клиникамен әлі расталған жоқ."
        QMessageBox.information(self, "Жазылу", "Қабылдау сәтті рәсімделді.\n\n" + message)
        self.patient_name.clear()
        self.patient_phone.clear()
        self.load_doctors()
