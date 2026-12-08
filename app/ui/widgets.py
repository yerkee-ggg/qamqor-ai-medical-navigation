from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QHBoxLayout, QPushButton, QWidget


class Worker(QThread):
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, function, *args, **kwargs):
        super().__init__()
        self.function = function
        self.args = args
        self.kwargs = kwargs

    def run(self):
        try:
            self.done.emit(self.function(*self.args, **self.kwargs))
        except Exception as error:
            self.failed.emit(str(error))


def card(title=None, object_name="Card"):
    frame = QFrame()
    frame.setObjectName(object_name)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(10)
    if title:
        label = QLabel(title)
        label.setObjectName("CardTitle")
        layout.addWidget(label)
    return frame, layout


def page_heading(kicker, title, description=""):
    block = QWidget()
    layout = QVBoxLayout(block)
    layout.setContentsMargins(0, 0, 0, 6)
    layout.setSpacing(5)
    if kicker:
        small = QLabel(kicker.upper())
        small.setObjectName("Tiny")
        layout.addWidget(small)
    heading = QLabel(title)
    heading.setObjectName("PageTitle")
    layout.addWidget(heading)
    if description:
        sub = QLabel(description)
        sub.setObjectName("Muted")
        sub.setWordWrap(True)
        layout.addWidget(sub)
    return block


def green_button(text, primary=False):
    button = QPushButton(text)
    button.setObjectName("DarkButton" if primary else "GreenButton")
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def muted_label(text):
    label = QLabel(text)
    label.setObjectName("Muted")
    label.setWordWrap(True)
    return label


def make_badge(text):
    label = QLabel(text)
    label.setObjectName("Tag")
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return label
