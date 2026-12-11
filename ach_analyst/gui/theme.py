"""Dark and light palettes. The matrix delegate reads these at paint time."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import QApplication

MODES = ("dark", "light")
_mode = "dark"

PALETTES = {
    "dark": {
        "bg": "#171c24",
        "bg_sidebar": "#12171f",
        "bg_elevated": "#232b38",
        "bg_input": "#2a3342",
        "border": "#3c485c",
        "text": "#e8eef6",
        "text_muted": "#a9b6c8",
        "text_dim": "#7f8da1",
        "accent": "#9ec1ff",
        "accent_dim": "#2a4068",
        "button": "#2f6fed",
        "button_hover": "#4b84f3",
        "button_text": "#ffffff",
        "warning_bg": "#3a311c",
        "warning_border": "#8a7040",
        "warning_text": "#f4e3bc",
        "lead_bg": "#1c3d32",
        "lead_border": "#3f8f6e",
        "lead_text": "#d7f5e6",
        "impact_high_bg": "#6e2e36",
        "impact_high_text": "#ffd5d8",
        "impact_medium_bg": "#6a4a1c",
        "impact_medium_text": "#ffe3b8",
        "impact_low_bg": "#2c3648",
        "impact_low_text": "#d5deea",
        "cell_cc_bg": "#1b4a38",
        "cell_cc_fg": "#d2f8e4",
        "cell_c_bg": "#234238",
        "cell_c_fg": "#d5eee2",
        "cell_n_bg": "#313a48",
        "cell_n_fg": "#d7e0ea",
        "cell_i_bg": "#6b3e1c",
        "cell_i_fg": "#ffe1c4",
        "cell_ii_bg": "#722f38",
        "cell_ii_fg": "#ffd4d8",
        "cell_na_bg": "#1c2330",
        "cell_na_fg": "#8b98ab",
        "evidence_bg": "#222a36",
        "evidence_meta": "#93a1b5",
        "grid": "#3c485c",
        "header_bg": "#2a3344",
    },
    "light": {
        "bg": "#f3f6f8",
        "bg_sidebar": "#e7eef5",
        "bg_elevated": "#ffffff",
        "bg_input": "#ffffff",
        "border": "#c5d0dc",
        "text": "#1b2430",
        "text_muted": "#4e5d70",
        "text_dim": "#6a788a",
        "accent": "#1d5fbf",
        "accent_dim": "#d7e6f8",
        "button": "#1d5fbf",
        "button_hover": "#2c74db",
        "button_text": "#ffffff",
        "warning_bg": "#fff6e4",
        "warning_border": "#e0c48a",
        "warning_text": "#5c4310",
        "lead_bg": "#e5f6ee",
        "lead_border": "#7dbea0",
        "lead_text": "#114433",
        "impact_high_bg": "#f6d4d8",
        "impact_high_text": "#6e1c28",
        "impact_medium_bg": "#f8e4c4",
        "impact_medium_text": "#6a3e08",
        "impact_low_bg": "#e6ebf2",
        "impact_low_text": "#243044",
        "cell_cc_bg": "#c9eedd",
        "cell_cc_fg": "#0e3b28",
        "cell_c_bg": "#e1f4ea",
        "cell_c_fg": "#145238",
        "cell_n_bg": "#e7edf3",
        "cell_n_fg": "#243140",
        "cell_i_bg": "#f8dfc6",
        "cell_i_fg": "#5c2d08",
        "cell_ii_bg": "#f6d0d4",
        "cell_ii_fg": "#6e1d28",
        "cell_na_bg": "#f7f8fa",
        "cell_na_fg": "#6a7686",
        "evidence_bg": "#ffffff",
        "evidence_meta": "#5c6b7e",
        "grid": "#c5d0dc",
        "header_bg": "#e7eef5",
    },
}

_SCORE_KEYS = {
    "CC": ("cell_cc_bg", "cell_cc_fg"),
    "C": ("cell_c_bg", "cell_c_fg"),
    "N": ("cell_n_bg", "cell_n_fg"),
    "I": ("cell_i_bg", "cell_i_fg"),
    "II": ("cell_ii_bg", "cell_ii_fg"),
    "NA": ("cell_na_bg", "cell_na_fg"),
}

QSS = """
QWidget {
    background: @bg;
    color: @text;
    font-size: 10pt;
}
QFrame#sidebar {
    background: @bg_sidebar;
    border-right: 1px solid @border;
}
QLabel {
    background: transparent;
}
QLabel#brand {
    font-size: 15pt;
    font-weight: 700;
    padding-left: 2px;
}
QLabel#brandSub, QLabel#pageSubtitle, QLabel#hint {
    color: @text_muted;
}
QLabel#pageTitle {
    font-size: 16pt;
    font-weight: 700;
}
QLabel#banner {
    background: @bg_elevated;
    border: 1px solid @border;
    border-radius: 6px;
    padding: 8px 10px;
}
QLabel#warningBanner {
    background: @warning_bg;
    border: 1px solid @warning_border;
    border-radius: 6px;
    padding: 8px 10px;
    color: @warning_text;
}
QLabel#rankChip, QLabel#impactLow {
    background: @bg_elevated;
    border: 1px solid @border;
    border-radius: 6px;
    padding: 6px 10px;
    color: @text;
}
QLabel#rankChipLead {
    background: @lead_bg;
    border: 1px solid @lead_border;
    border-radius: 6px;
    padding: 6px 10px;
    color: @lead_text;
    font-weight: 700;
}
QLabel#impactHigh {
    background: @impact_high_bg;
    color: @impact_high_text;
    border-radius: 6px;
    padding: 4px 6px;
    font-weight: 700;
}
QLabel#impactMedium {
    background: @impact_medium_bg;
    color: @impact_medium_text;
    border-radius: 6px;
    padding: 4px 6px;
    font-weight: 700;
}
QLabel#impactLow {
    background: @impact_low_bg;
    color: @impact_low_text;
    border-radius: 6px;
    padding: 4px 6px;
    font-weight: 700;
}
QLabel#detailBox {
    background: @bg_elevated;
    border: 1px solid @border;
    border-radius: 6px;
    padding: 10px;
}
QPushButton {
    background: @bg_elevated;
    color: @text;
    border: 1px solid @border;
    border-radius: 5px;
    padding: 6px 12px;
    min-height: 18px;
}
QPushButton:hover {
    background: @bg_input;
}
QPushButton:pressed {
    background: @accent_dim;
}
QPushButton:disabled {
    color: @text_dim;
    background: @bg_elevated;
}
QPushButton#primary {
    background: @button;
    color: @button_text;
    border: none;
    font-weight: 700;
}
QPushButton#primary:hover {
    background: @button_hover;
}
QPushButton#nav {
    text-align: left;
    padding: 9px 12px;
    border: none;
    border-radius: 6px;
    background: transparent;
    color: @text_muted;
    font-weight: 500;
}
QPushButton#nav:hover {
    background: @bg_elevated;
    color: @text;
}
QPushButton#nav:checked {
    background: @accent_dim;
    color: @text;
    font-weight: 700;
}
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QDateEdit, QListWidget {
    background: @bg_input;
    color: @text;
    border: 1px solid @border;
    border-radius: 4px;
    padding: 4px 6px;
    selection-background-color: @accent_dim;
    selection-color: @text;
}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QDateEdit:focus, QListWidget:focus {
    border: 1px solid @accent;
}
QComboBox::drop-down, QDateEdit::drop-down {
    border: none;
    width: 18px;
}
QComboBox QAbstractItemView, QDateEdit QAbstractItemView {
    background: @bg_elevated;
    color: @text;
    selection-background-color: @accent_dim;
    selection-color: @text;
    border: 1px solid @border;
}
QListWidget::item {
    padding: 6px 8px;
    border-radius: 4px;
}
QListWidget::item:selected {
    background: @accent_dim;
    color: @text;
}
QTableWidget {
    background: @bg;
    color: @text;
    gridline-color: @grid;
    border: 1px solid @border;
    selection-background-color: transparent;
    selection-color: @text;
    alternate-background-color: @bg;
}
QHeaderView::section {
    background: @header_bg;
    color: @text;
    padding: 6px;
    border: none;
    border-right: 1px solid @border;
    border-bottom: 1px solid @border;
    font-weight: 700;
}
QCheckBox, QRadioButton {
    background: transparent;
    spacing: 6px;
}
QScrollArea {
    border: none;
    background: transparent;
}
QScrollArea > QWidget > QWidget {
    background: transparent;
}
QScrollBar:vertical {
    background: transparent;
    width: 12px;
    margin: 0;
}
QScrollBar:horizontal {
    background: transparent;
    height: 12px;
    margin: 0;
}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background: @border;
    border-radius: 4px;
    min-height: 24px;
    min-width: 24px;
}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {
    background: transparent;
    height: 0;
    width: 0;
}
QSplitter::handle {
    background: @border;
}
QMenuBar {
    background: @bg_sidebar;
    color: @text;
}
QMenuBar::item:selected {
    background: @accent_dim;
}
QMenu {
    background: @bg_elevated;
    color: @text;
    border: 1px solid @border;
}
QMenu::item:selected {
    background: @accent_dim;
}
QStatusBar {
    background: @bg_sidebar;
    color: @text_muted;
    border-top: 1px solid @border;
}
QStatusBar QLabel {
    color: @text_muted;
    padding-right: 14px;
}
QToolTip {
    background: @bg_elevated;
    color: @text;
    border: 1px solid @border;
    padding: 4px;
}
QDialog, QMessageBox {
    background: @bg_elevated;
}
QMessageBox QLabel {
    color: @text;
    background: transparent;
}
"""


def set_mode(mode: str) -> None:
    global _mode
    _mode = mode if mode in PALETTES else "dark"


def mode() -> str:
    return _mode


def palette() -> dict[str, str]:
    return PALETTES[_mode]


def score_colors(code: str) -> tuple[str, str]:
    colors = palette()
    background_key, foreground_key = _SCORE_KEYS.get(code, _SCORE_KEYS["NA"])
    return colors[background_key], colors[foreground_key]


def qcolor(hex_color: str) -> QColor:
    return QColor(hex_color)


def build_stylesheet() -> str:
    colors = palette()
    rendered = QSS
    for key in sorted(colors, key=len, reverse=True):
        rendered = rendered.replace("@" + key, colors[key])
    return rendered


def apply_theme(mode_name: str) -> None:
    set_mode(mode_name)
    app = QApplication.instance()
    if app is not None:
        app.setStyleSheet(build_stylesheet())


def app_icon() -> QIcon:
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#2f6fed"))
    painter.drawRoundedRect(0, 0, 64, 64, 14, 14)
    painter.setPen(QColor("#ffffff"))
    painter.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "ACH")
    painter.end()
    return QIcon(pixmap)
