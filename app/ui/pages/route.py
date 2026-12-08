from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QComboBox, QCheckBox, QGridLayout, QMessageBox
)
from app.repositories import ClinicRepository
from app.ui.widgets import card, page_heading, muted_label, green_button


class FloorPlanWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(360)
        self.destination = "204-кабинет"
        self.route_visible = True
        self.floor = "1-қабат"

    def set_route(self, floor, destination):
        self.floor = floor
        self.destination = destination
        self.route_visible = True
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#F5F8F6"))
        w, h = self.width(), self.height()
        margin = 18
        gap = 10
        room_w = (w - 2 * margin - 3 * gap) / 4
        top = 28
        rooms = ["Күту аймағы", "Тіркеу бөлімі", "Зертхана", "Баспалдақ"]
        for i, name in enumerate(rooms):
            x = margin + i * (room_w + gap)
            rect = QRectF(x, top, room_w, 74)
            painter.setPen(QPen(QColor("#D4E3DA"), 1))
            painter.setBrush(QBrush(QColor("#FFFFFF")))
            painter.drawRoundedRect(rect, 9, 9)
            painter.setPen(QColor("#17231D"))
            painter.setFont(QFont("Arial", 9, QFont.Weight.Bold))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, name)

        hall = QRectF(margin, 122, w - 2 * margin, 52)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor("#FFFFFF")))
        painter.drawRoundedRect(hall, 9, 9)
        painter.setPen(QColor("#63746C"))
        painter.drawText(hall, Qt.AlignmentFlag.AlignCenter, "ДӘЛІЗ")

        lower = ["Тіркеу бөлімі", "Әжетхана", "Дәріхана", self.destination]
        for i, name in enumerate(lower):
            x = margin + 35 + i * (room_w + gap)
            rect = QRectF(x, 205, room_w, 76)
            selected = name == self.destination
            painter.setPen(QPen(QColor("#0B8980") if selected else QColor("#D4E3DA"), 2 if selected else 1))
            painter.setBrush(QBrush(QColor("#E4F4E9") if selected else QColor("#FFFFFF")))
            painter.drawRoundedRect(rect, 9, 9)
            painter.setPen(QColor("#17231D"))
            painter.setFont(QFont("Arial", 9, QFont.Weight.Bold if selected else QFont.Weight.Normal))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, name)

        if self.route_visible:
            pen = QPen(QColor("#0B8980"), 5)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            points = [QPointF(margin + 18, h - 34), QPointF(margin + 18, 188),
                      QPointF(w - margin - room_w / 2, 188), QPointF(w - margin - room_w / 2, 204)]
            for i in range(len(points) - 1):
                painter.drawLine(points[i], points[i + 1])
            painter.setBrush(QBrush(QColor("#0B8980")))
            painter.drawEllipse(points[0], 7, 7)

        painter.setPen(QColor("#49625A"))
        painter.setFont(QFont("Arial", 9))
        painter.drawText(margin, h - 8, f"Маршрут: негізгі кіреберіс → тіркеу бөлімі → {self.destination}")


class RoutePage(QWidget):
    def __init__(self, go_to=None):
        super().__init__()
        self.clinics_repo = ClinicRepository()
        self.go_to = go_to or (lambda page: None)
        root = QVBoxLayout(self)
        root.setContentsMargins(34, 24, 34, 28)
        root.setSpacing(15)
        root.addWidget(page_heading("Клиника ішіндегі навигация", "Кабинетке дейін бірге барамыз",
                                    "Медициналық мекемеге келгенде қажетті бөлімге жету жолын қараңыз."))

        selected, selected_l = card(object_name="MintCard")
        row = QHBoxLayout()
        self.clinic = QComboBox()
        clinics = self.clinics_repo.list_clinics()
        if clinics:
            self.clinic.clear()
            for clinic in clinics:
                self.clinic.addItem(clinic.get("name", "Клиника"), clinic.get("id"))
        else:
            self.clinic.addItems(["Qamqor оқу клиникасы"])
        self.room = QComboBox()
        self.room.addItems(["204-кабинет · Кардиолог", "101-кабинет · Терапевт", "102-кабинет · Талдау тапсыру", "Зертхана", "Тіркеу бөлімі"])
        self.floor = QComboBox()
        self.floor.addItems(["1-қабат", "2-қабат", "3-қабат"])
        for label, widget in [("Медициналық мекеме", self.clinic), ("Қажетті кабинет", self.room), ("Қабат", self.floor)]:
            col = QVBoxLayout()
            small = QLabel(label)
            small.setObjectName("Tiny")
            col.addWidget(small)
            col.addWidget(widget)
            row.addLayout(col, 1)
        self.show_route_btn = green_button("Бағытты көрсету", True)
        self.show_route_btn.clicked.connect(self.show_route)
        row.addWidget(self.show_route_btn)
        selected_l.addLayout(row)
        root.addWidget(selected)

        body = QHBoxLayout()
        body.setSpacing(14)
        plan, plan_l = card("Емхана жоспары")
        floor_row = QHBoxLayout()
        for label in ["1-қабат", "2-қабат", "3-қабат"]:
            b = QPushButton(label)
            b.setObjectName("SmallButton")
            b.clicked.connect(lambda checked=False, x=label: self.floor.setCurrentText(x))
            floor_row.addWidget(b)
        floor_row.addStretch()
        plan_l.addLayout(floor_row)
        self.plan = FloorPlanWidget()
        plan_l.addWidget(self.plan)
        plan_l.addWidget(muted_label("Схема ақпараттық сипатта. Нақты бағытты клиника қызметкерінен нақтылауға болады."))
        body.addWidget(plan, 2)

        instructions, inst_l = card("Сіздің маршрутыңыз")
        self.steps_label = QLabel("1. Негізгі кіреберіс\n\n2. Тіркеу бөлімі\n\n3. Дәліз бойымен жүріңіз\n\n4. Қажетті қабатқа көтеріліңіз\n\n5. Кабинетке жеттіңіз")
        self.steps_label.setWordWrap(True)
        self.steps_label.setStyleSheet("line-height:1.6;")
        inst_l.addWidget(self.steps_label)
        self.accessible = QCheckBox("Лифтпен қолжетімді маршрут")
        self.accessible.setChecked(True)
        inst_l.addWidget(self.accessible)
        contact_btn = green_button("Үйлестірушіге жазу")
        contact_btn.clicked.connect(lambda: self.go_to("ai"))
        inst_l.addWidget(contact_btn)
        body.addWidget(instructions, 1)
        root.addLayout(body, 1)

    def reload_clinics(self):
        current_id = self.clinic.currentData()
        clinics = self.clinics_repo.list_clinics()
        if not clinics:
            return
        self.clinic.clear()
        for clinic in clinics:
            self.clinic.addItem(clinic.get("name", "Клиника"), clinic.get("id"))
        index = self.clinic.findData(current_id)
        if index >= 0:
            self.clinic.setCurrentIndex(index)

    def show_route(self):
        floor = self.floor.currentText()
        room = self.room.currentText().split(" · ")[0]
        self.plan.set_route(floor, room)
        if self.accessible.isChecked():
            way = "Лифт арқылы"
        else:
            way = "Баспалдақ арқылы"
        self.steps_label.setText(
            f"1. Негізгі кіреберіс\n\n2. Тіркеу бөліміне өтіңіз\n\n3. {way.lower()} {floor.lower()} көтеріліңіз\n\n4. Дәліз бойымен жүріңіз\n\n5. {room} кабинетіне келдіңіз."
        )
