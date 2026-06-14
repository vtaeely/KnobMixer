DARK_STYLE = """
* {
    font-family: "Segoe UI";
    font-size: 10pt;
    color: #f3f5f8;
}

QWidget#AppRoot,
QMainWindow {
    background: #111214;
}

QWidget#MainPanel {
    background: #151619;
}

QFrame#Sidebar {
    background: #101113;
    border-right: 1px solid #2a2c31;
}

QFrame#Divider {
    color: #2a2c31;
    background: #2a2c31;
    max-height: 1px;
}

QLabel#LogoBadge {
    min-width: 44px;
    max-width: 44px;
    min-height: 44px;
    max-height: 44px;
    background: transparent;
}

QLabel#BrandTitle {
    color: #ffffff;
    font-size: 16pt;
    font-weight: 800;
}

QLabel#TitleLabel {
    color: #ffffff;
    font-size: 24pt;
    font-weight: 800;
}

QLabel#BreadcrumbLabel {
    color: #8f949d;
    font-size: 10pt;
    font-weight: 600;
}

QLabel#MutedLabel,
QLabel#StatusLabel {
    color: #9da3ad;
}

QLabel#StatusLabel {
    min-height: 22px;
}

QLabel#SectionLabel,
QLabel#SettingLabel {
    color: #8f949d;
    font-size: 9.5pt;
    font-weight: 600;
}

QLabel#CardTitle {
    color: #ffffff;
    font-size: 13pt;
    font-weight: 750;
}

QLabel#UpdateTitle {
    color: #ffffff;
    font-size: 11pt;
    font-weight: 750;
}

QLabel#ValueLabel {
    color: #ffffff;
    font-weight: 650;
}

QLabel#HeroValue {
    color: #ffffff;
    font-size: 18pt;
    font-weight: 800;
}

QLabel#VolumeValue {
    color: #ffffff;
    font-size: 27pt;
    font-weight: 850;
}

QFrame#HeroCard {
    background: #1b1d22;
    border: 1px solid #30333a;
    border-radius: 12px;
}

QFrame#UpdateCard {
    background: #172033;
    border: 1px solid #345ea8;
    border-radius: 10px;
}

QFrame#ToastFrame {
    background: #181c24;
    border: 1px solid #3b66d9;
    border-radius: 10px;
}

QLabel#ToastTitle {
    color: #ffffff;
    font-size: 11pt;
    font-weight: 800;
}

QLabel#ToastMessage {
    color: #c9d2e3;
    font-size: 9.5pt;
}

QFrame#LanguageCard {
    background: #15171c;
    border: 1px solid #2c2f36;
    border-radius: 10px;
}

QFrame#PanelCard,
QFrame#SidebarCard,
QFrame#SwitchBox {
    background: #181a1f;
    border: 1px solid #2c2f36;
    border-radius: 10px;
}

QFrame#SidebarCard {
    background: #1c1e23;
}

QPushButton {
    border: 0;
    border-radius: 8px;
    padding: 9px 13px;
    font-weight: 650;
}

QPushButton#PrimaryButton {
    background: #3367d6;
    color: #ffffff;
}

QPushButton#PrimaryButton:hover {
    background: #3f78ef;
}

QPushButton#PrimaryButton:pressed {
    background: #2857ba;
}

QPushButton#NavButton,
QPushButton#NavActive {
    text-align: left;
    padding: 11px 14px;
    border-radius: 8px;
}

QPushButton#NavButton:disabled {
    background: transparent;
    color: #858a94;
}

QPushButton#NavActive:disabled {
    background: #24262b;
    border: 1px solid #3a3d45;
    color: #ffffff;
}

QListWidget#AppsList {
    background: #131417;
    border: 1px solid #2c2f36;
    border-radius: 10px;
    padding: 6px;
    outline: 0;
}

QListWidget#AppsList::item {
    color: #c8ced8;
    padding: 9px 10px;
    border-radius: 8px;
}

QListWidget#AppsList::item:hover {
    background: #202228;
}

QListWidget#AppsList::item:selected {
    background: #252a33;
    color: #ffffff;
    border: 1px solid #3b66d9;
}

QComboBox,
QPlainTextEdit {
    background: #111214;
    border: 1px solid #30333a;
    border-radius: 8px;
    padding: 4px 8px;
    color: #f3f5f8;
    selection-background-color: #3367d6;
}

QComboBox {
    min-height: 22px;
}

QPlainTextEdit#PriorityEdit {
    min-height: 48px;
    max-height: 54px;
}

QScrollArea#SettingsScroll,
QScrollArea#MainScroll,
QWidget#SettingsContent {
    background: transparent;
    border: 0;
}

QComboBox:hover,
QPlainTextEdit:hover {
    border-color: #40444d;
}

QComboBox:focus,
QPlainTextEdit:focus {
    border-color: #4b7dff;
}

QComboBox::drop-down {
    border: 0;
    width: 28px;
}

QComboBox QAbstractItemView {
    background: #17191e;
    border: 1px solid #30333a;
    selection-background-color: #3367d6;
    color: #f3f5f8;
}

QCheckBox {
    spacing: 9px;
    color: #d8dde6;
    min-height: 21px;
}

QCheckBox:disabled {
    color: #d8dde6;
}

QCheckBox::indicator {
    width: 17px;
    height: 17px;
    border-radius: 5px;
    border: 1px solid #4a4f5a;
    background: #111214;
}

QCheckBox::indicator:checked {
    background: #3367d6;
    border: 1px solid #5d8bff;
}

QCheckBox::indicator:disabled:checked {
    background: #3367d6;
    border: 1px solid #5d8bff;
}

QProgressBar#VolumeBar {
    background: #111214;
    border: 1px solid #30333a;
    border-radius: 5px;
    min-height: 10px;
    max-height: 10px;
}

QProgressBar#VolumeBar::chunk {
    background: #3367d6;
    border-radius: 5px;
}

QProgressBar#UpdateProgress {
    background: #101826;
    border: 1px solid #3b5f9f;
    border-radius: 4px;
    min-height: 8px;
    max-height: 8px;
}

QProgressBar#UpdateProgress::chunk {
    background: #5d8bff;
    border-radius: 4px;
}

QScrollBar:vertical {
    background: transparent;
    width: 10px;
}

QScrollBar::handle:vertical {
    background: #3a3d45;
    border-radius: 5px;
    min-height: 28px;
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {
    height: 0;
}
"""
