import sys
from PySide6.QtWidgets import QApplication, QDialog
from PySide6.QtGui import QColor, QPalette
from PySide6.QtCore import QTimer, QEvent, QObject
from PySide6.QtWidgets import QComboBox, QListView, QStyleFactory
from app.ui.auth_dialog import AuthDialog
from app.ui.main_window import MainWindow
from app.ui.styles import APP_STYLE


class LightComboPopupFilter(QObject):
    """Force all combo-box popups to use the app's light palette on Windows."""

    def __init__(self, parent=None):
        super().__init__(parent)

    def _style_combo(self, combo):
        if not isinstance(combo, QComboBox) or combo.property("qamqorLightPopup"):
            return
        combo.setProperty("qamqorLightPopup", True)
        palette = combo.palette()
        palette.setColor(QPalette.ColorRole.Base, QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.Window, QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.Text, QColor("#101915"))
        palette.setColor(QPalette.ColorRole.Button, QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor("#101915"))
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#CDEBDD"))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#101915"))
        combo.setPalette(palette)
        view = QListView(combo)
        view.setStyle(QStyleFactory.create("Fusion"))
        view.setPalette(palette)
        view.setUniformItemSizes(True)
        view.setSpacing(1)
        view.setStyleSheet(
            "QListView { background: #FFFFFF; color: #101915; border: 1px solid #D8E5DE; padding: 4px; outline: 0; }"
            "QListView::item { background: #FFFFFF; color: #101915; min-height: 28px; padding: 5px 8px; }"
            "QListView::item:hover, QListView::item:selected { background: #CDEBDD; color: #101915; }"
        )
        combo.setView(view)

    def eventFilter(self, watched, event):
        if isinstance(watched, QComboBox) and event.type() in (QEvent.Type.Polish, QEvent.Type.Show):
            self._style_combo(watched)
        elif event.type() == QEvent.Type.ChildAdded:
            child = event.child()
            if child is not None and child.inherits("QComboBox"):
                QTimer.singleShot(0, lambda item=child: self._style_combo(item))
        return False


app = QApplication(sys.argv)
app.setApplicationName("Qamqor AI")
app.setStyle("Fusion")
light_palette = QPalette()
light_palette.setColor(QPalette.ColorRole.Window, QColor("#F4F8F6"))
light_palette.setColor(QPalette.ColorRole.WindowText, QColor("#111111"))
light_palette.setColor(QPalette.ColorRole.Base, QColor("#FFFFFF"))
light_palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#F8FBF9"))
light_palette.setColor(QPalette.ColorRole.Text, QColor("#101915"))
light_palette.setColor(QPalette.ColorRole.Button, QColor("#FFFFFF"))
light_palette.setColor(QPalette.ColorRole.ButtonText, QColor("#101915"))
light_palette.setColor(QPalette.ColorRole.Highlight, QColor("#CDEBDD"))
light_palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#101915"))
app.setPalette(light_palette)
app.setQuitOnLastWindowClosed(True)
app.setStyleSheet(APP_STYLE)
combo_theme_filter = LightComboPopupFilter(app)
app.installEventFilter(combo_theme_filter)

windows = {"main": None}


def open_login():
    login = AuthDialog()
    if login.exec() != QDialog.DialogCode.Accepted:
        app.quit()
        return

    old_window = windows.get("main")
    window = MainWindow(login.user)
    windows["main"] = window
    window.logout_requested.connect(logout)
    window.show()
    if old_window:
        old_window.close()


def logout():
    if windows["main"]:
        windows["main"].hide()
    QTimer.singleShot(0, open_login)


QTimer.singleShot(0, open_login)
sys.exit(app.exec())
