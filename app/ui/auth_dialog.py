from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QStackedWidget, QMessageBox, QFormLayout, QFrame
)
from app.services.auth_service import AuthService


AUTH_STYLE = """
QDialog#AuthDialog { background: #F3F8F5; }
QFrame#AuthCard { background: white; border: 1px solid #E1ECE5; border-radius: 18px; }
QLabel#AuthBrand { color: #0B817A; font-size: 24px; font-weight: 800; }
QLabel#AuthTitle { color: #111A17; font-size: 25px; font-weight: 800; }
QLabel#AuthSub { color: #65756D; font-size: 13px; }
QLabel#AuthSmall { color: #64736D; font-size: 11px; }
QLineEdit { background: #FFFFFF; color: #111111; border: 1px solid #D8E5DE; border-radius: 9px; padding: 11px; min-height: 18px; }
QLineEdit:focus { border: 1px solid #0B8A81; }
QPushButton#AuthPrimary { background: #0B817A; color: white; border: 0; border-radius: 9px; padding: 12px; font-weight: 700; }
QPushButton#AuthPrimary:hover { background: #096D68; }
QPushButton#AuthSecondary { background: #E4F4E9; color: #17342C; border: 1px solid #D4EBDD; border-radius: 9px; padding: 10px; font-weight: 600; }
QPushButton#AuthLink { background: transparent; color: #087F78; border: 0; padding: 5px; text-align: left; }
QPushButton#AuthLink:hover { text-decoration: underline; }
"""


def title_label(text, object_name="AuthTitle"):
    label = QLabel(text)
    label.setObjectName(object_name)
    label.setWordWrap(True)
    return label


def input_field(placeholder, password=False):
    field = QLineEdit()
    field.setPlaceholderText(placeholder)
    if password:
        field.setEchoMode(QLineEdit.EchoMode.Password)
    return field


class AuthDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("AuthDialog")
        self.setWindowTitle("Qamqor AI — Жүйеге кіру")
        self.setMinimumSize(980, 650)
        self.resize(1080, 700)
        self.setStyleSheet(AUTH_STYLE)
        self.service = AuthService()
        self.user = None

        outer = QHBoxLayout(self)
        outer.setContentsMargins(22, 22, 22, 22)
        outer.setSpacing(18)

        left = QFrame()
        left.setObjectName("AuthCard")
        left.setMinimumWidth(360)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(30, 30, 30, 30)
        left_layout.setSpacing(18)
        brand = title_label("♡  Qamqor", "AuthBrand")
        left_layout.addWidget(brand)
        left_layout.addStretch()
        left_layout.addWidget(title_label("Денсаулық жолында әр қадамда жаныңыздамыз"))
        left_layout.addWidget(title_label(
            "Дәрігерге жазылыңыз, медициналық құжаттарыңызды сақтаңыз және талдау нәтижелерінің өзгерісін бір жерден бақылаңыз.",
            "AuthSub"
        ))
        feature = QFrame()
        feature.setStyleSheet("background:#E6F4EC;border:0;border-radius:12px;padding:12px;")
        feature_l = QVBoxLayout(feature)
        for text in ["✓  Медициналық маршрут", "✓  Талдаулар динамикасы", "✓  AI арқылы құжатты түсіндіру"]:
            feature_l.addWidget(title_label(text, "AuthSub"))
        left_layout.addWidget(feature)
        left_layout.addStretch()
        left_layout.addWidget(title_label("Демо режимде де интерфейсті қарап, негізгі бөлімдерді сынауға болады.", "AuthSmall"))
        outer.addWidget(left, 1)

        right = QFrame()
        right.setObjectName("AuthCard")
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(34, 30, 34, 30)
        right_layout.setSpacing(12)
        self.stack = QStackedWidget()
        right_layout.addWidget(self.stack)
        outer.addWidget(right, 1)

        self._make_login_page()
        self._make_register_page()
        self._make_forgot_page()
        self._make_reset_page()
        self.stack.setCurrentWidget(self.login_page)

    def _page(self, kicker, heading, description):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(13)
        layout.addWidget(title_label(kicker.upper(), "AuthSmall"))
        layout.addWidget(title_label(heading))
        layout.addWidget(title_label(description, "AuthSub"))
        return page, layout

    def _make_login_page(self):
        page, layout = self._page("Qamqor AI", "Қош келдіңіз!", "Жеке кабинетке кіру үшін деректеріңізді енгізіңіз.")
        form = QFormLayout()
        form.setSpacing(10)
        self.login_email = input_field("example@mail.com")
        self.login_password = input_field("Құпиясөз", True)
        form.addRow("Электрондық пошта", self.login_email)
        form.addRow("Құпиясөз", self.login_password)
        layout.addLayout(form)
        login_btn = QPushButton("Жүйеге кіру")
        login_btn.setObjectName("AuthPrimary")
        login_btn.clicked.connect(self.login)
        layout.addWidget(login_btn)
        links = QHBoxLayout()
        forgot = QPushButton("Құпиясөзді ұмыттыңыз ба?")
        forgot.setObjectName("AuthLink")
        forgot.clicked.connect(lambda: self.stack.setCurrentWidget(self.forgot_page))
        register = QPushButton("Тіркелу")
        register.setObjectName("AuthLink")
        register.clicked.connect(lambda: self.stack.setCurrentWidget(self.register_page))
        links.addWidget(forgot)
        links.addStretch()
        links.addWidget(register)
        layout.addLayout(links)
        demo = QPushButton("Демо режимге кіру")
        demo.setObjectName("AuthSecondary")
        demo.clicked.connect(self.demo_login)
        layout.addWidget(demo)
        layout.addStretch()
        layout.addWidget(title_label("Жеке кабинетіңізге қауіпсіз кіріңіз.", "AuthSmall"))
        self.login_page = page
        self.stack.addWidget(page)

    def _make_register_page(self):
        page, layout = self._page("Жаңа аккаунт", "Тіркелу", "Жеке кабинет ашу үшін төмендегі өрістерді толтырыңыз.")
        form = QFormLayout()
        form.setSpacing(8)
        self.reg_name = input_field("Аты-жөніңіз")
        self.reg_email = input_field("example@mail.com")
        self.reg_phone = input_field("+7 700 000 00 00")
        self.reg_password = input_field("Кемінде 8 таңба", True)
        self.reg_password2 = input_field("Құпиясөзді қайталаңыз", True)
        for label, field in [("Аты-жөні", self.reg_name), ("Электрондық пошта", self.reg_email),
                             ("Телефон", self.reg_phone), ("Құпиясөз", self.reg_password),
                             ("Құпиясөзді қайталау", self.reg_password2)]:
            form.addRow(label, field)
        layout.addLayout(form)
        save = QPushButton("Аккаунт жасау")
        save.setObjectName("AuthPrimary")
        save.clicked.connect(self.register)
        layout.addWidget(save)
        back = QPushButton("← Кіру бетіне қайту")
        back.setObjectName("AuthLink")
        back.clicked.connect(lambda: self.stack.setCurrentWidget(self.login_page))
        layout.addWidget(back)
        layout.addStretch()
        self.register_page = page
        self.stack.addWidget(page)

    def _make_forgot_page(self):
        page, layout = self._page("Құпиясөзді қалпына келтіру", "Email мекенжайын енгізіңіз", "Біз 6 таңбалы растау кодын жібереміз. Код 10 минут жарамды.")
        self.forgot_email = input_field("example@mail.com")
        layout.addWidget(self.forgot_email)
        send = QPushButton("Растау кодын жіберу")
        send.setObjectName("AuthPrimary")
        send.clicked.connect(self.request_code)
        layout.addWidget(send)
        back = QPushButton("← Кіру бетіне қайту")
        back.setObjectName("AuthLink")
        back.clicked.connect(lambda: self.stack.setCurrentWidget(self.login_page))
        layout.addWidget(back)
        layout.addStretch()
        self.forgot_page = page
        self.stack.addWidget(page)

    def _make_reset_page(self):
        page, layout = self._page("Құпиясөзді қалпына келтіру", "Жаңа құпиясөз орнатыңыз", "Email-ға келген кодты және жаңа құпиясөзді енгізіңіз.")
        self.reset_email = input_field("Email мекенжайы")
        self.reset_code = input_field("6 таңбалы код")
        self.reset_password = input_field("Жаңа құпиясөз", True)
        self.reset_password2 = input_field("Құпиясөзді қайталаңыз", True)
        form = QFormLayout()
        form.setSpacing(9)
        form.addRow("Email", self.reset_email)
        form.addRow("Растау коды", self.reset_code)
        form.addRow("Жаңа құпиясөз", self.reset_password)
        form.addRow("Қайталау", self.reset_password2)
        layout.addLayout(form)
        save = QPushButton("Құпиясөзді жаңарту")
        save.setObjectName("AuthPrimary")
        save.clicked.connect(self.reset_password_action)
        layout.addWidget(save)
        back = QPushButton("← Кіру бетіне қайту")
        back.setObjectName("AuthLink")
        back.clicked.connect(lambda: self.stack.setCurrentWidget(self.login_page))
        layout.addWidget(back)
        layout.addStretch()
        self.reset_page = page
        self.stack.addWidget(page)

    def login(self):
        try:
            self.user = self.service.login(self.login_email.text(), self.login_password.text())
            self.accept()
        except Exception as error:
            QMessageBox.warning(self, "Жүйеге кіру", str(error))

    def register(self):
        if self.reg_password.text() != self.reg_password2.text():
            QMessageBox.warning(self, "Тіркелу", "Құпиясөздер бірдей емес.")
            return
        try:
            self.user = self.service.register(
                self.reg_name.text(), self.reg_email.text(), self.reg_phone.text(), self.reg_password.text()
            )
            QMessageBox.information(self, "Тіркелу", "Аккаунт сәтті құрылды. Енді Qamqor AI жүйесіне кіре аласыз.")
            self.login_email.setText(self.reg_email.text().strip())
            self.login_password.clear()
            self.stack.setCurrentWidget(self.login_page)
        except Exception as error:
            QMessageBox.warning(self, "Тіркелу", str(error))

    def request_code(self):
        try:
            email = self.forgot_email.text().strip()
            result = self.service.request_reset(email)
            self.reset_email.setText(email)
            if result.get("debug_code"):
                QMessageBox.information(self, "Демо код", result["message"] + f"\n\nКод: {result['debug_code']}")
            else:
                QMessageBox.information(self, "Қалпына келтіру", result["message"])
            self.stack.setCurrentWidget(self.reset_page)
        except Exception as error:
            QMessageBox.warning(self, "Қалпына келтіру", str(error))

    def reset_password_action(self):
        if self.reset_password.text() != self.reset_password2.text():
            QMessageBox.warning(self, "Құпиясөз", "Жаңа құпиясөздер бірдей емес.")
            return
        try:
            self.service.reset_password(self.reset_email.text(), self.reset_code.text(), self.reset_password.text())
            QMessageBox.information(self, "Құпиясөз", "Құпиясөз жаңартылды. Енді жаңа құпиясөзбен кіріңіз.")
            self.login_email.setText(self.reset_email.text())
            self.login_password.clear()
            self.stack.setCurrentWidget(self.login_page)
        except Exception as error:
            QMessageBox.warning(self, "Құпиясөз", str(error))

    def demo_login(self):
        self.user = {"id": None, "patient_id": None, "name": "Демо пайдаланушы",
                     "email": "demo@qamqor.local", "phone": "", "role": "admin", "demo": True}
        self.accept()


class ProfileDialog(QDialog):
    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.user = current_user
        self.service = AuthService()
        self.setWindowTitle("Жеке мәліметтерді өзгерту")
        self.setMinimumWidth(440)
        layout = QVBoxLayout(self)
        layout.addWidget(title_label("Жеке мәліметтер"))
        form = QFormLayout()
        self.name = input_field("Аты-жөні")
        self.email = input_field("Email")
        self.phone = input_field("Телефон")
        self.name.setText(current_user.get("name", ""))
        self.email.setText(current_user.get("email", ""))
        self.phone.setText(current_user.get("phone", ""))
        form.addRow("Аты-жөні", self.name)
        form.addRow("Email", self.email)
        form.addRow("Телефон", self.phone)
        layout.addLayout(form)
        button = QPushButton("Сақтау")
        button.setObjectName("AuthPrimary")
        button.clicked.connect(self.save)
        layout.addWidget(button)

    def save(self):
        try:
            self.service.update_profile(self.user, self.name.text(), self.email.text(), self.phone.text())
            QMessageBox.information(self, "Профиль", "Жеке мәліметтер жаңартылды.")
            self.accept()
        except Exception as error:
            QMessageBox.warning(self, "Профиль", str(error))


class ChangePasswordDialog(QDialog):
    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.user = current_user
        self.service = AuthService()
        self.setWindowTitle("Құпиясөзді өзгерту")
        self.setMinimumWidth(430)
        layout = QVBoxLayout(self)
        layout.addWidget(title_label("Құпиясөзді өзгерту"))
        form = QFormLayout()
        self.old = input_field("Ескі құпиясөз", True)
        self.new = input_field("Жаңа құпиясөз", True)
        self.repeat = input_field("Жаңа құпиясөзді қайталау", True)
        form.addRow("Ескі құпиясөз", self.old)
        form.addRow("Жаңа құпиясөз", self.new)
        form.addRow("Қайталау", self.repeat)
        layout.addLayout(form)
        button = QPushButton("Сақтау")
        button.setObjectName("AuthPrimary")
        button.clicked.connect(self.save)
        layout.addWidget(button)

    def save(self):
        if self.new.text() != self.repeat.text():
            QMessageBox.warning(self, "Қате", "Жаңа құпиясөздер сәйкес келмейді.")
            return
        try:
            self.service.change_password(self.user, self.old.text(), self.new.text())
            QMessageBox.information(self, "Дайын", "Құпиясөз сәтті өзгертілді.")
            self.accept()
        except Exception as error:
            QMessageBox.warning(self, "Құпиясөз", str(error))
