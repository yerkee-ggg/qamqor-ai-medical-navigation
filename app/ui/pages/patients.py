from datetime import date
from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QLineEdit, QComboBox, QDialog, QFormLayout,
    QDialogButtonBox, QDateEdit, QMessageBox, QInputDialog
)
from app.db import DB
from app.repositories import PatientRepository
from app.local_store import load_data, save_data
from app.audit import log_action
from app.ui.widgets import card, page_heading, green_button, muted_label


class PatientDialog(QDialog):
    def __init__(self, patient=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Пациент мәліметтері")
        self.patient = patient or {}
        form = QFormLayout(self)
        self.name = QLineEdit(self.patient.get("full_name", ""))
        self.phone = QLineEdit(self.patient.get("phone", ""))
        self.gender = QComboBox()
        self.gender.addItem("Көрсетілмеген", "")
        self.gender.addItem("Әйел", "female")
        self.gender.addItem("Ер", "male")
        current_gender = self.patient.get("gender") or ""
        idx = self.gender.findData(current_gender)
        self.gender.setCurrentIndex(max(0, idx))
        self.birth = QDateEdit()
        self.birth.setCalendarPopup(True)
        self.birth.setDisplayFormat("dd.MM.yyyy")
        birth_value = self.patient.get("birth_date")
        if birth_value and hasattr(birth_value, "year"):
            self.birth.setDate(QDate(birth_value.year, birth_value.month, birth_value.day))
        elif self.patient.get("birth_date"):
            try:
                y, m, d = str(birth_value)[:10].split("-")
                self.birth.setDate(QDate(int(y), int(m), int(d)))
            except Exception:
                self.birth.setDate(QDate.currentDate().addYears(-25))
        else:
            self.birth.setDate(QDate.currentDate().addYears(-25))
        self.address = QLineEdit(self.patient.get("address", ""))
        form.addRow("Аты-жөні", self.name)
        form.addRow("Телефон", self.phone)
        form.addRow("Туған күні", self.birth)
        form.addRow("Жынысы", self.gender)
        form.addRow("Мекенжай", self.address)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def values(self):
        return {
            "full_name": self.name.text().strip(),
            "phone": self.phone.text().strip(),
            "birth_date": self.birth.date().toPython(),
            "gender": self.gender.currentData() or None,
            "address": self.address.text().strip(),
        }


class PatientsPage(QWidget):
    def __init__(self, current_user=None):
        super().__init__()
        self.current_user = current_user or {}
        self.repo = PatientRepository()
        self.rows = []
        root = QVBoxLayout(self)
        root.setContentsMargins(34, 24, 34, 28)
        root.setSpacing(14)
        root.addWidget(page_heading("ПАЦИЕНТТЕР", "Пациенттер тізімі", "Пациент мәліметтерін қосу, қарау, өзгерту, іздеу және реттеу."))

        filters, fl = card()
        line = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Аты-жөні бойынша іздеу...")
        self.search.textChanged.connect(self.load_data)
        self.gender_filter = QComboBox()
        self.gender_filter.addItem("Барлық жыныс", "")
        self.gender_filter.addItem("Әйел", "female")
        self.gender_filter.addItem("Ер", "male")
        self.gender_filter.currentIndexChanged.connect(self.load_data)
        add_btn = green_button("+ Пациент қосу", True)
        add_btn.clicked.connect(self.add_patient)
        edit_btn = green_button("Өзгерту")
        edit_btn.clicked.connect(self.edit_patient)
        delete_btn = green_button("Жою")
        delete_btn.clicked.connect(self.delete_patient)
        line.addWidget(self.search, 2)
        line.addWidget(self.gender_filter)
        line.addWidget(add_btn)
        line.addWidget(edit_btn)
        line.addWidget(delete_btn)
        fl.addLayout(line)
        root.addWidget(filters)

        panel, pl = card()
        self.count = muted_label("0 пациент")
        pl.addWidget(self.count)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["ID", "Аты-жөні", "Телефон", "Туған күні", "Жынысы", "Мекенжай"])
        self.table.setAlternatingRowColors(True)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.doubleClicked.connect(self.edit_patient)
        pl.addWidget(self.table)
        root.addWidget(panel, 1)
        self.load_data()

    def load_data(self):
        search = self.search.text().strip()
        gender = self.gender_filter.currentData()
        if DB.is_ready():
            rows = self.repo.list_patients(search)
        else:
            rows = [r for r in load_data().get("patients", [])
                    if search.lower() in r.get("full_name", "").lower()]
        self.rows = [r for r in rows if not gender or r.get("gender") == gender]
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(self.rows))
        for i, row in enumerate(self.rows):
            values = [row.get("id", ""), row.get("full_name", ""), row.get("phone", ""),
                      row.get("birth_date", ""), row.get("gender", "") or "—", row.get("address", "")]
            for j, value in enumerate(values):
                if hasattr(value, "strftime"):
                    value = value.strftime("%d.%m.%Y")
                self.table.setItem(i, j, QTableWidgetItem(str(value or "")))
        self.table.setSortingEnabled(True)
        self.count.setText(f"Таблицада {len(self.rows)} пациент бар")

    def selected_patient(self):
        row_index = self.table.currentRow()
        if row_index < 0:
            QMessageBox.information(self, "Пациент", "Алдымен кестеден пациентті таңдаңыз.")
            return None
        patient_id_item = self.table.item(row_index, 0)
        if not patient_id_item:
            return None
        patient_id = patient_id_item.text()
        return next((r for r in self.rows if str(r.get("id")) == patient_id), None)

    def add_patient(self):
        dialog = PatientDialog(parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        values = dialog.values()
        if len(values["full_name"]) < 3:
            QMessageBox.warning(self, "Қате", "Пациенттің аты-жөнін толық енгізіңіз.")
            return
        if DB.is_ready():
            saved = self.repo.add_patient(values["full_name"], values["phone"], values["birth_date"], values["gender"], values["address"])
            if not saved:
                QMessageBox.warning(self, "Сақтау қатесі", DB.last_error)
                return
        else:
            data = load_data()
            data.setdefault("patients", [])
            values["id"] = max([int(r.get("id", 0)) for r in data["patients"]] or [0]) + 1
            data["birth_date"] = values["birth_date"].isoformat()
            data["gender"] = values["gender"] or ""
            data["address"] = values["address"]
            data["phone"] = values["phone"]
            data["full_name"] = values["full_name"]
            data["patients"].append(values)
            save_data(data)
        log_action(self.current_user.get("id"), "Пациент қосу", values["full_name"])
        self.load_data()

    def edit_patient(self):
        patient = self.selected_patient()
        if not patient:
            return
        dialog = PatientDialog(patient, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        values = dialog.values()
        if len(values["full_name"]) < 3:
            QMessageBox.warning(self, "Қате", "Пациенттің аты-жөнін толық енгізіңіз.")
            return
        if DB.is_ready():
            result = self.repo.update_patient(patient["id"], values["full_name"], values["phone"], values["birth_date"], values["gender"], values["address"])
            if result is None:
                QMessageBox.warning(self, "Өзгерту қатесі", DB.last_error)
                return
        else:
            data = load_data()
            for row in data.get("patients", []):
                if str(row.get("id")) == str(patient.get("id")):
                    row.update(values)
                    row["birth_date"] = values["birth_date"].isoformat()
            save_data(data)
        log_action(self.current_user.get("id"), "Пациент мәліметін өзгерту", values["full_name"])
        self.load_data()

    def delete_patient(self):
        patient = self.selected_patient()
        if not patient:
            return
        answer = QMessageBox.question(self, "Жою", f"{patient.get('full_name')} мәліметін жоясыз ба?",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        if DB.is_ready():
            result = self.repo.delete_patient(patient["id"])
            if result is None:
                QMessageBox.warning(self, "Жою қатесі", DB.last_error)
                return
        else:
            data = load_data()
            data["patients"] = [r for r in data.get("patients", []) if str(r.get("id")) != str(patient.get("id"))]
            save_data(data)
        log_action(self.current_user.get("id"), "Пациентті жою", patient.get("full_name", ""))
        self.load_data()
