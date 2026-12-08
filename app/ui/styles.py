APP_STYLE = """
* { font-family: 'Inter', 'Segoe UI', Arial; color: #111111; }
QMainWindow, QWidget#Root { background: #F4F8F6; }
QStackedWidget#MainPages, QStackedWidget#MainPages > QWidget { background: #F4F8F6; }
QWidget { font-size: 13px; }
QFrame#Header { background: #FFFFFF; border-bottom: 1px solid #E3ECE7; }
QScrollArea#NavScroll, QScrollArea#NavScroll QWidget#qt_scrollarea_viewport { background: transparent; border: 0; }
QScrollBar:horizontal { background: #EAF2ED; height: 6px; margin: 0 4px; border: 0; border-radius: 3px; }
QScrollBar::handle:horizontal { background: #C5D9CE; min-width: 28px; border-radius: 3px; }
QScrollBar::handle:horizontal:hover { background: #9FBFAE; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; border: 0; }
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }
QFrame#Footer { background: #FFFFFF; border-top: 1px solid #E3ECE7; }
QLabel#Brand { font-size: 22px; font-weight: 700; color: #101B19; }
QLabel#BrandMark { background: #E4F4EB; color: #0A817B; border-radius: 9px; font-size: 18px; font-weight: 800; }
QPushButton#Nav { border: 0; background: transparent; padding: 10px 11px; color: #1F2926; font-size: 12px; }
QPushButton#Nav:hover { color: #087F78; background: #F0F8F3; border-radius: 8px; }
QPushButton#Nav:checked { color: #087F78; border-bottom: 2px solid #0C8A80; font-weight: 700; }
QPushButton#ProfileButton { background: #E3F4E9; border: 1px solid #D4EBDD; border-radius: 9px; padding: 9px 14px; font-weight: 600; }
QPushButton#ProfileButton:hover, QPushButton#GreenButton:hover { background: #D2EEDF; }
QPushButton#GreenButton { background: #E1F4E8; border: 1px solid #D5EBDD; border-radius: 9px; padding: 10px 15px; font-weight: 600; }
QPushButton#DarkButton { background: #0B817A; border: 1px solid #0B817A; color: #FFFFFF; border-radius: 9px; padding: 10px 16px; font-weight: 700; }
QPushButton#DarkButton:hover { background: #096D68; color: #FFFFFF; }
QPushButton#OutlineButton { background: #FFFFFF; border: 1px solid #D5E5DD; border-radius: 9px; padding: 9px 13px; }
QPushButton#OutlineButton:hover { background: #F0F8F3; }
QPushButton#SmallButton { background: #E4F4E9; border: 0; border-radius: 7px; padding: 7px 11px; font-weight: 600; }
QPushButton#SmallButton:checked { background: #CDEBDD; border: 1px solid #0B817A; }
QLabel#HeroTitle { font-size: 34px; font-weight: 800; line-height: 1.2; color: #0D1714; }
QLabel#PageTitle { font-size: 27px; font-weight: 800; color: #111A17; }
QLabel#SectionTitle { font-size: 21px; font-weight: 750; color: #121A17; }
QLabel#CardTitle { font-size: 15px; font-weight: 700; color: #17211D; }
QLabel#Muted { color: #596A63; font-size: 12px; }
QLabel#Tiny { color: #64736D; font-size: 10px; }
QLabel#WarningText { background: #FFF7DF; color: #725311; border: 1px solid #F1E2B7; border-radius: 8px; padding: 10px 12px; }
QLabel#InfoText { background: #E6F4EC; color: #205C4B; border: 1px solid #D3E9DC; border-radius: 8px; padding: 10px 12px; }
QLabel#Tag { background: #E4F4E9; color: #0A756E; border-radius: 10px; padding: 5px 9px; font-size: 10px; font-weight: 700; }
QLabel#Metric { color: #101915; font-size: 27px; font-weight: 800; }
QFrame#Card { background: #FFFFFF; border: 1px solid #E4ECE7; border-radius: 13px; }
QFrame#MintCard { background: #E6F4EC; border: 1px solid #D9EEE2; border-radius: 13px; }
QFrame#BlueCard { background: #EEF6F8; border: 1px solid #E1EEF1; border-radius: 13px; }
QFrame#SelectedCard { background: #FFFFFF; border: 1.5px solid #0B8A81; border-radius: 13px; }
QLineEdit, QComboBox, QDateEdit, QSpinBox, QTextEdit, QPlainTextEdit {
    background: #FFFFFF; border: 1px solid #D8E5DE; border-radius: 8px;
    padding: 9px 10px; selection-background-color: #CDEBDD; color: #101915;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QTextEdit:focus, QPlainTextEdit:focus { border: 1px solid #0B8A81; }
QComboBox { background: #FFFFFF; color: #101915; padding-right: 28px; }
QComboBox::drop-down { background: #FFFFFF; border: 0; border-left: 1px solid #E4ECE7; width: 26px; }
QComboBox::down-arrow { width: 9px; height: 9px; }
QAbstractItemView, QListView { background: #FFFFFF; color: #101915; border: 1px solid #D8E5DE; selection-background-color: #CDEBDD; selection-color: #101915; outline: 0; padding: 4px; }
QComboBox QAbstractItemView { background: #FFFFFF; color: #101915; border: 1px solid #D8E5DE; selection-background-color: #CDEBDD; selection-color: #101915; outline: 0; padding: 4px; }
QAbstractItemView::item, QListView::item { min-height: 28px; padding: 5px 8px; background: #FFFFFF; color: #101915; }
QComboBox QAbstractItemView::item { min-height: 28px; padding: 5px 8px; background: #FFFFFF; color: #101915; }
QAbstractItemView::item:hover, QAbstractItemView::item:selected, QListView::item:hover, QListView::item:selected { background: #CDEBDD; color: #101915; }
QComboBox QAbstractItemView::item:hover, QComboBox QAbstractItemView::item:selected { background: #CDEBDD; color: #101915; }
QDateEdit, QDoubleSpinBox, QSpinBox { background: #FFFFFF; color: #101915; }
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button, QSpinBox::up-button, QSpinBox::down-button { background: #F4F8F6; border: 0; width: 18px; }
QDoubleSpinBox::up-arrow, QDoubleSpinBox::down-arrow, QSpinBox::up-arrow, QSpinBox::down-arrow { width: 7px; height: 7px; }
QTableWidget { background: #FFFFFF; border: 1px solid #E4ECE7; border-radius: 10px; gridline-color: #EEF2EF; selection-background-color: #E4F4E9; selection-color: #111111; alternate-background-color: #FAFCFB; }
QHeaderView::section { background: #F0F7F3; color: #26342E; padding: 9px; border: 0; border-bottom: 1px solid #E2EBE5; font-weight: 700; }
QTableWidget::item { padding: 7px; }
QListWidget { background: #FFFFFF; border: 1px solid #E4ECE7; border-radius: 10px; padding: 5px; }
QListWidget::item { padding: 10px; border-radius: 7px; }
QListWidget::item:selected { background: #E4F4E9; color: #111111; }
QScrollArea { border: 0; background: #F4F8F6; }
QAbstractScrollArea::viewport, QScrollArea QWidget#qt_scrollarea_viewport { background: #F4F8F6; }
QWidget#DoctorListContainer { background: #F4F8F6; }
QScrollBar:vertical { background: #EAF2ED; width: 12px; margin: 2px; border: 0; border-radius: 6px; }
QScrollBar::handle:vertical { background: #C5D9CE; min-height: 32px; border-radius: 5px; }
QScrollBar::handle:vertical:hover { background: #9FBFAE; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; border: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QProgressBar { background: #E7EFEA; border: 0; border-radius: 5px; text-align: center; height: 9px; }
QProgressBar::chunk { background: #0B8A81; border-radius: 5px; }
QStatusBar { background: #FFFFFF; border-top: 1px solid #E3ECE7; color: #56665F; }
QDialog { background: #F4F8F6; }
QMenu { background: #FFFFFF; color: #111111; border: 1px solid #DDE9E1; padding: 5px; }
QMenu::item { padding: 8px 22px; border-radius: 6px; }
QMenu::item:selected { background: #E4F4E9; color: #0B817A; }
QMessageBox { background: #FFFFFF; }
"""
