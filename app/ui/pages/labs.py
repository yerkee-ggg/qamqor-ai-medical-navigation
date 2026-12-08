import re
from datetime import datetime
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QColor, QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QLineEdit, QComboBox, QDoubleSpinBox, QDialog,
    QFormLayout, QDialogButtonBox, QMessageBox
)
from app.db import DB
from app.repositories import PatientRepository, LabRepository
from app.local_store import add_record, load_data
from app.ui.widgets import card, page_heading, muted_label, green_button


class TrendChart(QWidget):
    def __init__(self):
        super().__init__()
        self.values = []
        self.setMinimumHeight(220)

    def set_values(self, values):
        self.values = values
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#FFFFFF"))
        if len(self.values) < 2:
            painter.setPen(QColor("#718078"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Көрсеткіш динамикасын көру үшін кемінде екі нәтиже қажет.")
            return
        left, right, top, bottom = 45, self.width() - 22, 22, self.height() - 35
        min_v = min(v[1] for v in self.values)
        max_v = max(v[1] for v in self.values)
        if max_v == min_v:
            max_v += 1
            min_v -= 1
        painter.setPen(QPen(QColor("#E8EFEB"), 1))
        for i in range(5):
            y = top + i * (bottom - top) / 4
            painter.drawLine(left, int(y), right, int(y))
        points = []
        for i, item in enumerate(self.values):
            x = left + i * (right - left) / (len(self.values) - 1)
            y = bottom - (item[1] - min_v) * (bottom - top) / (max_v - min_v)
            points.append(QPointF(x, y))
        painter.setPen(QPen(QColor("#0B8A81"), 3))
        for i in range(len(points) - 1):
            painter.drawLine(points[i], points[i + 1])
        painter.setBrush(QColor("#0B8A81"))
        for point in points:
            painter.drawEllipse(point, 5, 5)
        painter.setPen(QColor("#51635B"))
        painter.setFont(QFont("Arial", 8))
        for i, item in enumerate(self.values):
            x = left + i * (right - left) / (len(self.values) - 1)
            painter.drawText(int(x - 34), bottom + 18, 70, 16, Qt.AlignmentFlag.AlignCenter, item[0])


class LabTrackerPage(QWidget):
    def __init__(self, current_user=None):
        super().__init__()
        self.current_user = current_user or {}
        self.patient_id = self.current_user.get("patient_id")
        self.repo = LabRepository()
        self.patients = PatientRepository()
        root = QVBoxLayout(self)
        root.setContentsMargins(34, 24, 34, 28)
        root.setSpacing(14)
        root.addWidget(page_heading("Талдаулар", "Талдаулар динамикасы",
                                    "Бір көрсеткіштің әр айдағы нәтижелерін салыстырып, өзгерісін графиктен көріңіз."))

        filters, filters_l = card()
        row = QHBoxLayout()
        self.test_filter = QComboBox()
        self.test_filter.addItems(["Гемоглобин", "Глюкоза", "Холестерин", "Лейкоциттер", "Тромбоциттер", "Барлық көрсеткіш"])
        self.test_filter.currentTextChanged.connect(self.load_data)
        row.addWidget(QLabel("Көрсеткіш"))
        row.addWidget(self.test_filter)
        row.addStretch()
        add = green_button("+ Нәтиже қосу", True)
        add.clicked.connect(self.add_result)
        row.addWidget(add)
        filters_l.addLayout(row)
        root.addWidget(filters)

        body = QHBoxLayout()
        graph, graph_l = card("Көрсеткіштің өзгеруі")
        self.chart = TrendChart()
        graph_l.addWidget(self.chart)
        body.addWidget(graph, 2)
        latest, latest_l = card("Соңғы нәтижелер")
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Көрсеткіш", "Нәтиже", "Бірлік", "Күні"])
        self.table.horizontalHeader().setStretchLastSection(True)
        latest_l.addWidget(self.table)
        self.explanation = muted_label("Нәтижелер зертхананың референстік аралығымен салыстырылуы керек. AI түсіндірмесі диагноз болып саналмайды.")
        latest_l.addWidget(self.explanation)
        body.addWidget(latest, 1)
        root.addLayout(body, 1)
        self.load_data()

    def load_data(self):
        if DB.is_ready():
            if self.patient_id:
                rows = self.repo.list_results(self.patient_id)
            else:
                rows = []
                self.explanation.setText("Бұл аккаунт пациент профилімен байланыстырылмаған. Өз медициналық деректеріңізді көру үшін Patient профилін тіркеңіз.")
        else:
            rows = load_data().get("labs", [])
        filter_name = self.test_filter.currentText()
        if filter_name != "Барлық көрсеткіш":
            rows = [r for r in rows if r.get("test_name") == filter_name]
        self.table.setRowCount(len(rows))
        chart_values = []
        for i, row in enumerate(rows):
            date_value = row.get("tested_at") or row.get("created_at")
            date_text = date_value.strftime("%d.%m.%Y") if hasattr(date_value, "strftime") else str(date_value or "")[:10]
            value_text = str(row.get("result_value", ""))
            values = [row.get("test_name", ""), value_text, row.get("unit", ""), date_text]
            for j, value in enumerate(values):
                self.table.setItem(i, j, QTableWidgetItem(str(value)))
            numeric = row.get("result_numeric")
            if numeric is None:
                match = re.search(r"-?\d+(?:[.,]\d+)?", value_text)
                numeric = float(match.group(0).replace(",", ".")) if match else None
            if numeric is not None:
                chart_values.append((date_text, float(numeric)))
        chart_values.reverse()
        self.chart.set_values(chart_values)
        if not rows:
            self.explanation.setText("Әзірге талдау нәтижелері жоқ. «Нәтиже қосу» батырмасы арқылы енгізіңіз немесе құжат жүктеңіз.")

    def add_result(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Талдау нәтижесін қосу")
        form = QFormLayout(dialog)
        test = QComboBox(); test.addItems(["Гемоглобин", "Глюкоза", "Холестерин", "Лейкоциттер", "Тромбоциттер"])
        value = QLineEdit(); value.setPlaceholderText("Мысалы: 125")
        unit = QLineEdit(); unit.setPlaceholderText("г/л, ммоль/л...")
        reference = QLineEdit(); reference.setPlaceholderText("Зертхана берген референстік мән")
        form.addRow("Көрсеткіш", test)
        form.addRow("Нәтиже", value)
        form.addRow("Өлшем бірлігі", unit)
        form.addRow("Референстік мән", reference)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                float(value.text().replace(",", "."))
            except ValueError:
                QMessageBox.warning(self, "Қате", "Нәтиже сан болуы керек.")
                return
            if DB.is_ready() and self.patient_id:
                saved = self.repo.add_result(self.patient_id, test.currentText(), value.text(), unit.text(), reference.text())
                if saved:
                    QMessageBox.information(self, "Сақталды", "Талдау нәтижесі сәтті сақталды.")
                    self.load_data()
                else:
                    QMessageBox.warning(self, "Сақтау қатесі", DB.last_error)
            elif not DB.is_ready():
                add_record("labs", {"test_name": test.currentText(), "result_value": value.text(),
                                     "result_numeric": float(value.text().replace(",", ".")),
                                     "unit": unit.text(), "reference_range": reference.text(),
                                     "tested_at": datetime.now().isoformat()})
                QMessageBox.information(self, "Сақталды", "Нәтиже осы құрылғыда сақталды.")
                self.load_data()
            else:
                QMessageBox.warning(self, "Пациент профилі", "Талдауды сақтау үшін аккаунтқа байланыстырылған пациент профилі қажет.")
