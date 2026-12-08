from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QStackedWidget, QFrame, QMenu, QScrollArea
)
from app.db import DB
from app.ui.auth_dialog import ChangePasswordDialog, ProfileDialog
from app.ui.pages.home import HomePage
from app.ui.pages.booking import BookingPage
from app.ui.pages.cabinet import CabinetPage
from app.ui.pages.documents import DocumentsPage
from app.ui.pages.map_page import MapPage
from app.ui.pages.route import RoutePage
from app.ui.pages.ai_chat import AIChatPage
from app.ui.pages.compare import ComparePage
from app.ui.pages.labs import LabTrackerPage
from app.ui.pages.activity import ActivityPage
from app.ui.pages.patients import PatientsPage


class MainWindow(QMainWindow):
    logout_requested = Signal()

    def __init__(self, current_user=None):
        super().__init__()
        self.current_user = current_user or {"name": "Демо пайдаланушы", "role": "patient"}
        self.setWindowTitle("Qamqor AI — медициналық навигация және сүйемелдеу")
        self.resize(1450, 920)
        self.setMinimumSize(1180, 760)
        self.setObjectName("Root")

        central = QWidget()
        central.setObjectName("Root")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame()
        header.setObjectName("Header")
        header.setFixedHeight(72)
        header_l = QHBoxLayout(header)
        header_l.setContentsMargins(30, 8, 30, 8)
        header_l.setSpacing(12)

        mark = QLabel("♡")
        mark.setObjectName("BrandMark")
        mark.setFixedSize(36, 36)
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand = QLabel("Qamqor")
        brand.setObjectName("Brand")
        header_l.addWidget(mark)
        header_l.addWidget(brand)
        header_l.addSpacing(22)

        self.nav_buttons = {}
        nav_content = QWidget()
        nav_content.setStyleSheet("background: transparent;")
        nav_layout = QHBoxLayout(nav_content)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.setSpacing(4)
        nav_items = [
            ("Басты бет", "home"),
            ("Пациенттер", "patients"),
            ("Дәрігерлер", "booking"),
            ("Клиникалар картасы", "map"),
            ("Құжаттар", "documents"),
            ("Талдаулар", "labs"),
            ("Мүмкіндіктер", "compare"),
            ("Қолдау", "ai"),
        ]
        for title, page in nav_items:
            if page == "patients" and self.current_user.get("role") not in ("doctor", "admin"):
                continue
            button = QPushButton(title)
            button.setObjectName("Nav")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda checked=False, p=page: self.show_page(p))
            nav_layout.addWidget(button)
            self.nav_buttons[page] = button

        nav_scroll = QScrollArea()
        nav_scroll.setObjectName("NavScroll")
        nav_scroll.setWidgetResizable(True)
        nav_scroll.setFrameShape(QFrame.Shape.NoFrame)
        nav_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        nav_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        nav_scroll.setMaximumHeight(54)
        nav_scroll.setMinimumWidth(0)
        nav_scroll.setWidget(nav_content)
        header_l.addWidget(nav_scroll, 1)

        lang = QLabel("ҚАЗ")
        lang.setObjectName("Tiny")
        header_l.addWidget(lang)

        self.profile_button = QPushButton(f"♙  {self.current_user.get('name', 'Жеке кабинет')}")
        self.profile_button.setObjectName("ProfileButton")
        self.profile_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.profile_menu = QMenu(self)
        self.profile_menu.addAction("Жеке кабинет", lambda: self.show_page("cabinet"))
        self.profile_menu.addAction("Профильді өзгерту", self.edit_profile)
        self.profile_menu.addAction("Әрекеттер тарихы", lambda: self.show_page("activity"))
        self.profile_menu.addAction("Құпиясөзді өзгерту", self.change_password)
        self.profile_menu.addSeparator()
        self.profile_menu.addAction("Аккаунттан шығу", self.logout_requested.emit)
        self.profile_button.setMenu(self.profile_menu)
        header_l.addWidget(self.profile_button)
        root.addWidget(header)

        self.stack = QStackedWidget()
        self.stack.setObjectName("MainPages")
        self.pages = {
            "home": HomePage(self.show_page),
            "booking": BookingPage(self.current_user),
            "cabinet": CabinetPage(self.show_page, self.current_user),
            "documents": DocumentsPage(self.current_user),
            "labs": LabTrackerPage(self.current_user),
            "map": MapPage(),
            "route": RoutePage(self.show_page),
            "ai": AIChatPage(self.current_user),
            "compare": ComparePage(self.current_user),
            "activity": ActivityPage(self.current_user),
            "patients": PatientsPage(self.current_user),
        }
        for page in self.pages.values():
            self.stack.addWidget(page)
        root.addWidget(self.stack, 1)

        footer = QFrame()
        footer.setObjectName("Footer")
        footer.setFixedHeight(54)
        footer_l = QHBoxLayout(footer)
        footer_l.setContentsMargins(30, 6, 30, 6)
        left = QVBoxLayout()
        name = QLabel("Qamqor")
        name.setStyleSheet("font-weight:800; font-size:12px;")
        note = QLabel("Медициналық ақпаратты дәрігер растауы керек. AI түсіндірмесі диагноз емес.")
        note.setObjectName("Tiny")
        left.addWidget(name)
        left.addWidget(note)
        footer_l.addLayout(left)
        footer_l.addStretch()
        for label in ["Құпиялық саясаты", "Қолдау қызметі", "© Qamqor, 2026"]:
            text = QLabel(label)
            text.setObjectName("Tiny")
            footer_l.addWidget(text)
            footer_l.addSpacing(12)
        root.addWidget(footer)

        # Technical connection details are intentionally not shown in the patient interface.
        self.show_page("home")

    def edit_profile(self):
        dialog = ProfileDialog(self.current_user, self)
        if dialog.exec():
            self.profile_button.setText(f"♙  {self.current_user.get('name', 'Жеке кабинет')}")
            cabinet = self.pages.get("cabinet")
            if cabinet:
                self.stack.removeWidget(cabinet)
                cabinet.deleteLater()
                self.pages["cabinet"] = CabinetPage(self.show_page, self.current_user)
                self.stack.addWidget(self.pages["cabinet"])

    def change_password(self):
        dialog = ChangePasswordDialog(self.current_user, self)
        dialog.exec()

    def show_page(self, name):
        page = self.pages.get(name)
        if not page:
            return
        self.stack.setCurrentWidget(page)
        if name == "route" and hasattr(page, "reload_clinics"):
            page.reload_clinics()
        if name == "activity" and hasattr(page, "load_data"):
            page.load_data()
        for key, button in self.nav_buttons.items():
            button.setChecked(key == name)
