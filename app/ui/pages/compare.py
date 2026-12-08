from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QDoubleSpinBox,
    QComboBox, QPushButton, QTableWidget, QTableWidgetItem, QMessageBox
)
from app.services.decision_service import saw_compare
from app.repositories import ComparisonRepository
from app.db import DB
from app.ui.widgets import card, page_heading, muted_label, green_button


class ComparePage(QWidget):
    def __init__(self, current_user=None):
        super().__init__()
        self.current_user = current_user or {}
        self.rows = []
        self.repo = ComparisonRepository()
        root = QVBoxLayout(self)
        root.setContentsMargins(34, 24, 34, 28)
        root.setSpacing(14)
        root.addWidget(page_heading("Шешім қабылдау", "Клиникаларды салыстыру",
                                    "SAW әдісі арқылы енгізілген критерийлер бойынша нұсқаларды бағалаңыз."))

        form, form_l = card("Салыстыруға клиника қосу")
        row = QHBoxLayout()
        self.name = QLineEdit(); self.name.setPlaceholderText("Клиника атауы")
        self.distance = QDoubleSpinBox(); self.distance.setRange(0, 1000); self.distance.setSuffix(" км"); self.distance.setValue(5)
        self.price = QDoubleSpinBox(); self.price.setRange(0, 1000000); self.price.setSuffix(" ₸"); self.price.setValue(10000)
        self.rating = QDoubleSpinBox(); self.rating.setRange(0, 5); self.rating.setSingleStep(0.1); self.rating.setValue(4.5)
        self.access = QComboBox(); self.access.addItems(["Қолжетімді", "Қолжетімді емес"])
        for label, widget in [("Клиника", self.name), ("Қашықтық", self.distance), ("Бағасы", self.price), ("Рейтинг", self.rating), ("Қолжетімділік", self.access)]:
            col = QVBoxLayout(); lab = QLabel(label); lab.setObjectName("Tiny"); col.addWidget(lab); col.addWidget(widget); row.addLayout(col, 1)
        add = green_button("Қосу")
        add.clicked.connect(self.add_clinic)
        row.addWidget(add)
        form_l.addLayout(row)
        root.addWidget(form)

        result, result_l = card("Салыстыру нәтижелері")
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Клиника", "Қашықтық", "Бағасы", "Рейтинг", "Қолжетімділік"])
        self.table.horizontalHeader().setStretchLastSection(True)
        result_l.addWidget(self.table)
        actions = QHBoxLayout()
        compare = green_button("SAW бойынша есептеу", True)
        compare.clicked.connect(self.compare)
        clear = QPushButton("Тазалау"); clear.setObjectName("OutlineButton"); clear.clicked.connect(self.clear)
        actions.addWidget(compare); actions.addWidget(clear); actions.addStretch()
        result_l.addLayout(actions)
        self.output = QLabel("Кемінде екі клиника қосып, салыстыруды бастаңыз.")
        self.output.setWordWrap(True)
        result_l.addWidget(self.output)
        root.addWidget(result, 1)

    def add_clinic(self):
        name = self.name.text().strip()
        if not name:
            QMessageBox.warning(self, "Клиника атауы", "Клиника атауын енгізіңіз.")
            return
        self.rows.append({"name": name, "distance": self.distance.value(), "price": self.price.value(),
                          "rating": self.rating.value(), "access": 1 if self.access.currentIndex() == 0 else 0})
        self.name.clear()
        self.refresh_table()

    def refresh_table(self):
        self.table.setRowCount(len(self.rows))
        for i, row in enumerate(self.rows):
            values = [row["name"], f"{row['distance']:.1f} км", f"{row['price']:.0f} ₸", str(row["rating"]), "Иә" if row["access"] else "Жоқ"]
            for j, value in enumerate(values):
                self.table.setItem(i, j, QTableWidgetItem(value))

    def compare(self):
        if len(self.rows) < 2:
            QMessageBox.information(self, "Салыстыру", "Кемінде екі клиника қосу керек.")
            return
        weights = {"distance": 0.30, "price": 0.25, "rating": 0.30, "access": 0.15}
        directions = {"distance": "min", "price": "min", "rating": "max", "access": "max"}
        results = saw_compare(self.rows, weights, directions)
        text = "\n".join([f"{i+1}. {row['name']} — {row['score']:.3f}" for i, row in enumerate(results)])
        self.output.setText("Ең жоғары балл — енгізілген критерийлер бойынша ең қолайлы нұсқа.\n\n" + text +
                            "\n\nСалмақтар: қашықтық 0.30, баға 0.25, рейтинг 0.30, қолжетімділік 0.15. "
                            "Есептеу тек сіз енгізген деректерге негізделген.")
        if DB.is_ready():
            session_id = self.repo.save_session("Клиникаларды салыстыру", self.rows, weights, directions, results, self.current_user.get("id"))
            if session_id:
                self.output.setText(self.output.text() + f"\n\nСалыстыру нәтижесі сақталды.")
            else:
                self.output.setText(self.output.text() + "\n\nНәтижені базаға сақтау мүмкін болмады: " + DB.last_error)

    def clear(self):
        self.rows.clear()
        self.refresh_table()
        self.output.setText("Кемінде екі клиника қосып, салыстыруды бастаңыз.")
