from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QFrame, QSizePolicy
)
from app.ui.widgets import card, green_button, muted_label


class HomePage(QWidget):
    def __init__(self, go_to):
        super().__init__()
        self.go_to = go_to
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 25, 30, 28)
        root.setSpacing(22)

        hero = QHBoxLayout()
        hero.setSpacing(22)
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 8, 0, 8)
        left_layout.setSpacing(13)
        tag = QLabel("Сізге жақын. Әр қадамда.")
        tag.setObjectName("Tag")
        tag.setMaximumWidth(190)
        left_layout.addWidget(tag, 0, Qt.AlignmentFlag.AlignLeft)
        title = QLabel("Денсаулық жолында әр\nқадамда жаныңыздамыз")
        title.setObjectName("HeroTitle")
        title.setWordWrap(True)
        left_layout.addWidget(title)
        desc = QLabel("Дәрігерге жазылыңыз, талдау нәтижелерін түсініңіз\nжәне медициналық маршрутыңызды бір жерден\nбақылаңыз.")
        desc.setObjectName("Muted")
        desc.setStyleSheet("font-size: 14px; line-height: 1.5;")
        desc.setWordWrap(True)
        left_layout.addWidget(desc)
        buttons = QHBoxLayout()
        booking = green_button("➜  Дәрігерге жазылу", True)
        upload = green_button("Құжатты жүктеу")
        booking.clicked.connect(lambda: self.go_to("booking"))
        upload.clicked.connect(lambda: self.go_to("documents"))
        buttons.addWidget(booking)
        buttons.addWidget(upload)
        buttons.addStretch()
        left_layout.addLayout(buttons)
        left_layout.addStretch()
        note = muted_label("ⓘ  Қазақ тіліндегі көмек     ◉  Медициналық контекст AI-ға тек келісіміңізбен беріледі")
        left_layout.addWidget(note)

        visual = QFrame()
        visual.setObjectName("MintCard")
        visual.setMinimumHeight(270)
        visual.setMaximumHeight(300)
        visual.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        visual_layout = QVBoxLayout(visual)
        visual_layout.setContentsMargins(22, 22, 22, 20)
        visual_layout.addStretch()
        image_label = QLabel()
        image_label.setMinimumHeight(210)
        image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        image_path = Path(__file__).resolve().parents[3] / "assets" / "hero_patient_care.png"
        pixmap = QPixmap(str(image_path))
        if not pixmap.isNull():
            image_label.setPixmap(pixmap.scaled(520, 245, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                                Qt.TransformationMode.SmoothTransformation))
        else:
            image_label.setText("♡")
            image_label.setStyleSheet("font-size: 90px; color: #0D8B82;")
        image_label.setStyleSheet("border-radius:12px; background:#DCEDE4;")
        visual_layout.addWidget(image_label, 1)
        hero.addWidget(left, 1)
        hero.addWidget(visual, 1)
        root.addLayout(hero)

        row_title = QHBoxLayout()
        h = QLabel("Сізге қажет көмектің бәрі")
        h.setObjectName("SectionTitle")
        row_title.addWidget(h)
        row_title.addStretch()
        row_title.addWidget(muted_label("Бір жүйе. Түсінікті қадамдар."))
        root.addLayout(row_title)

        features = QGridLayout()
        features.setSpacing(14)
        feature_data = [
            ("✚", "Дәрігерді табу", "Мамандық, тіл және ыңғайлы уақыт бойынша өз дәрігеріңізді таңдаңыз.", "Дәрігерлерді қарау", "booking"),
            ("☷", "Құжаттарды AI арқылы түсіну", "PDF не суретті жүктеп, көрсеткіштерді қарапайым тілде түсініңіз.", "Құжатты жүктеу", "documents"),
            ("♡", "AI көмекші", "Медициналық терминдер мен құжаттағы мәліметтерді түсінікті тілмен қараңыз.", "AI көмекшіні ашу", "ai"),
        ]
        for i, (icon, title_text, desc_text, link_text, target) in enumerate(feature_data):
            box, box_layout = card()
            icon_label = QLabel(icon)
            icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon_label.setFixedSize(42, 42)
            icon_label.setStyleSheet("background:#E4F4E9; color:#0B817A; border-radius:12px; font-size:20px; font-weight:700;")
            box_layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignLeft)
            title_label = QLabel(title_text)
            title_label.setObjectName("CardTitle")
            box_layout.addWidget(title_label)
            text = muted_label(desc_text)
            box_layout.addWidget(text)
            link = QPushButton(link_text + "  ↗")
            link.setObjectName("Nav")
            link.clicked.connect(lambda checked=False, page=target: self.go_to(page))
            box_layout.addWidget(link, 0, Qt.AlignmentFlag.AlignLeft)
            features.addWidget(box, 0, i)
        root.addLayout(features)

        steps_box, steps_layout = card(object_name="MintCard")
        steps_layout.setContentsMargins(22, 18, 22, 18)
        steps_layout.addWidget(QLabel("Қабылдауға барудың үш қарапайым қадамы"))
        steps = QHBoxLayout()
        for number, title_text, text in [
            ("01", "Дәрігерді таңдаңыз", "Мамандықты таңдап, өзіңізге ыңғайлы күн мен уақытқа жазылыңыз."),
            ("02", "Дайындалып, жолды біліңіз", "Еске салғыш пен дайындық тізімін алыңыз. Кабинетке дейінгі жолды көріңіз."),
            ("03", "Нәтижені бақылаңыз", "Құжаттарыңыз бен талдауларыңызды жеке кабинеттен қарап отырыңыз."),
        ]:
            col = QVBoxLayout()
            n = QLabel(number)
            n.setStyleSheet("font-size:25px; font-weight:800; color:#0B817A;")
            t = QLabel(title_text)
            t.setObjectName("CardTitle")
            d = muted_label(text)
            col.addWidget(n)
            col.addWidget(t)
            col.addWidget(d)
            steps.addLayout(col, 1)
        steps_layout.addLayout(steps)
        root.addWidget(steps_box)

        support = QHBoxLayout()
        support_title = QLabel("Неден бастарыңызды білмейсіз бе?")
        support_title.setObjectName("CardTitle")
        support.addWidget(support_title)
        support.addStretch()
        support.addWidget(muted_label("AI көмекші медициналық ақпаратты түсіндіреді, бірақ дәрігердің орнын алмастырмайды."))
        help_button = green_button("◌  AI көмекшіні ашу")
        help_button.clicked.connect(lambda: self.go_to("ai"))
        support.addWidget(help_button)
        root.addLayout(support)
