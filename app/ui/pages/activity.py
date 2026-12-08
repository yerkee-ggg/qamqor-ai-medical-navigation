import csv
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QMessageBox, QFileDialog
from app.db import DB
from app.local_store import load_data
from app.ui.widgets import card, page_heading, muted_label, green_button


class ActivityPage(QWidget):
    def __init__(self, current_user=None):
        super().__init__()
        self.current_user = current_user or {}
        root = QVBoxLayout(self)
        root.setContentsMargins(34, 24, 34, 28)
        root.setSpacing(14)
        root.addWidget(page_heading("Әрекеттер тарихы", "Орындалған әрекеттер", "Аккаунтта орындалған негізгі әрекеттердің тарихы."))

        panel, panel_layout = card()
        row = QHBoxLayout()
        refresh_btn = green_button("Жаңарту")
        refresh_btn.clicked.connect(self.load_data)
        export_btn = green_button("CSV экспорттау", True)
        export_btn.clicked.connect(self.export_csv)
        row.addWidget(refresh_btn)
        row.addWidget(export_btn)
        panel_layout.addLayout(row)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Әрекет", "Толық ақпарат", "Күні"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        panel_layout.addWidget(self.table)
        root.addWidget(panel, 1)
        self.rows = []
        self.load_data()

    def load_data(self):
        user_id = self.current_user.get("id")
        if DB.is_ready():
            if user_id:
                self.rows = DB.fetch_all(
                    '''SELECT action, details, created_at FROM "ActionHistory"
                       WHERE user_id = %s ORDER BY created_at DESC LIMIT 300''', (user_id,)
                )
            else:
                # Демо-пайдаланушы басқа аккаунттардың тарихын көрмеуі керек.
                self.rows = []
        else:
            if user_id:
                self.rows = [r for r in load_data().get("history", []) if r.get("user_id") == user_id]
                self.rows.reverse()
            else:
                self.rows = []
        self.table.setRowCount(len(self.rows))
        for i, row in enumerate(self.rows):
            values = [row.get("action", ""), row.get("details", ""), row.get("created_at", "")]
            for j, value in enumerate(values):
                if hasattr(value, "strftime"):
                    value = value.strftime("%d.%m.%Y %H:%M")
                self.table.setItem(i, j, QTableWidgetItem(str(value or "")))

    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Әрекеттер тарихын сақтау", "qamqor_history.csv", "CSV (*.csv)")
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file, delimiter=";")
                writer.writerow(["Әрекет", "Толық ақпарат", "Күні"])
                for row in self.rows:
                    writer.writerow([row.get("action", ""), row.get("details", ""), str(row.get("created_at", ""))])
            QMessageBox.information(self, "Экспорт", "CSV есебі сақталды.")
        except OSError as error:
            QMessageBox.warning(self, "Экспорт қатесі", str(error))
