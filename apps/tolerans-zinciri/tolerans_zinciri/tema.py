"""Ortak koyu tema: renkler, yazı tipleri, tam Qt stil sayfası ve küçük yardımcılar."""
from __future__ import annotations

import os
import sys
import tempfile

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QImage, QPainter, QPainterPath, QPen

BG = "#0A0A0A"
SURFACE_1 = "#0F0F0F"
SURFACE_2 = "#141414"
SURFACE_3 = "#1C1C1C"
BORDER = "#262626"
BORDER_STRONG = "#3A3A3A"
TEXT = "#F5F5F5"
TEXT_2 = "#9A9A9A"
TEXT_DIM = "#6B6B6B"
LIME = "#C6F135"
LIME_HOVER = "#D6FF52"
LIME_PRESSED = "#9BC21A"
ON_LIME = "#0A0A0A"
OK = "#3FB950"
WARN = "#D29922"
ERROR = "#F85149"


def ui_font_family() -> str:
    fams = set(QFontDatabase.families())
    for f in ("Segoe UI Variable Text", "Segoe UI", "Inter", "Arial"):
        if f in fams:
            return f
    return QFont().defaultFamily()


def mono_font_family() -> str:
    fams = set(QFontDatabase.families())
    for f in ("Cascadia Mono", "Cascadia Code", "Consolas", "Courier New"):
        if f in fams:
            return f
    return "monospace"


def heading_font(px: int = 15) -> QFont:
    f = QFont(ui_font_family())
    f.setPixelSize(px)
    f.setWeight(QFont.Weight.DemiBold)
    return f


def mono_font(px: int = 13, bold: bool = False) -> QFont:
    f = QFont(mono_font_family())
    f.setPixelSize(px)
    if bold:
        f.setWeight(QFont.Weight.DemiBold)
    f.setStyleHint(QFont.StyleHint.Monospace)
    return f


def _asset_dir() -> str:
    d = os.path.join(tempfile.gettempdir(), "yaka-tema-varliklari")
    os.makedirs(d, exist_ok=True)
    return d


def _save_icon(name: str, size: int, draw) -> str:
    path = os.path.join(_asset_dir(), name)
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    draw(p, size)
    p.end()
    img.save(path)
    return path.replace("\\", "/")


def _chevron(color: str, up: bool = False):
    def draw(p: QPainter, s: int):
        pen = QPen(QColor(color), s * 0.12)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        path = QPainterPath()
        if up:
            path.moveTo(s * 0.25, s * 0.62)
            path.lineTo(s * 0.5, s * 0.38)
            path.lineTo(s * 0.75, s * 0.62)
        else:
            path.moveTo(s * 0.25, s * 0.38)
            path.lineTo(s * 0.5, s * 0.62)
            path.lineTo(s * 0.75, s * 0.38)
        p.drawPath(path)
    return draw


def _check(p: QPainter, s: int):
    pen = QPen(QColor(ON_LIME), s * 0.14)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    path = QPainterPath(QPointF(s * 0.22, s * 0.52))
    path.lineTo(s * 0.42, s * 0.72)
    path.lineTo(s * 0.78, s * 0.3)
    p.drawPath(path)


def _dot(p: QPainter, s: int):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(ON_LIME))
    p.drawEllipse(QRectF(s * 0.3, s * 0.3, s * 0.4, s * 0.4))


def stylesheet() -> str:
    down = _save_icon("asagi.png", 32, _chevron(TEXT_2))
    down_hover = _save_icon("asagi-acik.png", 32, _chevron(TEXT))
    up = _save_icon("yukari.png", 32, _chevron(TEXT_2, up=True))
    check = _save_icon("isaret.png", 32, _check)
    dot = _save_icon("nokta.png", 32, _dot)
    ui = ui_font_family()
    mono = mono_font_family()
    return f"""
* {{
    font-family: "{ui}";
    font-size: 13px;
    color: {TEXT};
    outline: 0;
}}
QMainWindow, QDialog, QWidget#root {{ background: {BG}; }}
QWidget {{ background: transparent; }}
QToolTip {{
    background: {SURFACE_3}; color: {TEXT}; border: 1px solid {BORDER_STRONG};
    padding: 6px 8px; border-radius: 6px;
}}
QFrame#header {{ background: {SURFACE_1}; border-bottom: 1px solid {BORDER}; }}
QFrame#panel {{ background: {SURFACE_1}; border: 1px solid {BORDER}; border-radius: 10px; }}
QFrame#card {{ background: {SURFACE_2}; border: 1px solid {BORDER}; border-radius: 8px; }}
QFrame#cardAccent {{ background: {SURFACE_2}; border: 1px solid {BORDER}; border-left: 3px solid {LIME}; border-radius: 8px; }}
QFrame#row {{ background: {SURFACE_2}; border: 1px solid {BORDER}; border-radius: 8px; }}
QFrame#row:hover {{ border-color: {BORDER_STRONG}; }}
QFrame#rowOff {{ background: {SURFACE_1}; border: 1px solid {BORDER}; border-radius: 8px; }}
QFrame#view {{ background: {BG}; border: 1px solid {BORDER}; border-radius: 10px; }}
QFrame#sep {{ background: {BORDER}; max-width: 1px; min-width: 1px; }}
QFrame#hsep {{ background: {BORDER}; max-height: 1px; min-height: 1px; }}
QLabel {{ background: transparent; }}
QLabel#title {{ font-size: 16px; font-weight: 600; color: {TEXT}; }}
QLabel#subtitle {{ font-size: 12px; color: {TEXT_2}; }}
QLabel#section {{ font-size: 11px; font-weight: 600; color: {TEXT_DIM}; letter-spacing: 1.2px; }}
QLabel#muted {{ color: {TEXT_2}; }}
QLabel#dim {{ color: {TEXT_DIM}; font-size: 12px; }}
QLabel#value {{ font-family: "{mono}"; font-size: 15px; font-weight: 600; color: {TEXT}; }}
QLabel#bigValue {{ font-family: "{mono}"; font-size: 22px; font-weight: 600; color: {TEXT}; }}
QLabel#mono {{ font-family: "{mono}"; color: {TEXT}; }}
QLabel#accent {{ color: {LIME}; font-weight: 600; }}
QLabel#ok {{ color: {OK}; font-weight: 600; }}
QLabel#warn {{ color: {WARN}; font-weight: 600; }}
QLabel#error {{ color: {ERROR}; font-weight: 600; }}

QPushButton, QToolButton {{
    background: {SURFACE_3}; color: {TEXT}; border: 1px solid {BORDER};
    border-radius: 7px; padding: 6px 12px; min-height: 20px;
}}
QPushButton:hover, QToolButton:hover {{ background: #232323; border-color: {BORDER_STRONG}; }}
QPushButton:pressed, QToolButton:pressed {{ background: #111111; }}
QPushButton:disabled, QToolButton:disabled {{ color: {TEXT_DIM}; background: {SURFACE_2}; border-color: {BORDER}; }}
QPushButton:checked, QToolButton:checked {{ background: {LIME}; color: {ON_LIME}; border-color: {LIME}; font-weight: 600; }}
QPushButton:checked:hover, QToolButton:checked:hover {{ background: {LIME_HOVER}; border-color: {LIME_HOVER}; }}
QPushButton#primary {{ background: {LIME}; color: {ON_LIME}; border: 1px solid {LIME}; font-weight: 600; }}
QPushButton#primary:hover {{ background: {LIME_HOVER}; border-color: {LIME_HOVER}; }}
QPushButton#primary:pressed {{ background: {LIME_PRESSED}; border-color: {LIME_PRESSED}; }}
QToolButton#seg {{ border-radius: 0px; padding: 6px 12px; margin: 0px; }}
QToolButton#segFirst {{ border-top-right-radius: 0px; border-bottom-right-radius: 0px; padding: 6px 12px; }}
QToolButton#segLast {{ border-top-left-radius: 0px; border-bottom-left-radius: 0px; padding: 6px 12px; }}
QToolButton#swatch {{ border-radius: 4px; padding: 0px; min-height: 0px; }}
QToolButton::menu-indicator {{ image: none; width: 0px; }}

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background: {SURFACE_2}; color: {TEXT}; border: 1px solid {BORDER};
    border-radius: 6px; padding: 5px 8px; min-height: 20px;
    selection-background-color: {LIME}; selection-color: {ON_LIME};
}}
QLineEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover, QComboBox:hover {{ border-color: {BORDER_STRONG}; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{ border-color: {LIME}; }}
QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QComboBox:disabled {{ color: {TEXT_DIM}; }}
QComboBox {{ padding-right: 26px; }}
QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: center right; width: 24px; border: none; }}
QComboBox::down-arrow {{ image: url({down}); width: 14px; height: 14px; }}
QComboBox::down-arrow:hover {{ image: url({down_hover}); }}
QComboBox QAbstractItemView {{
    background: {SURFACE_3}; color: {TEXT}; border: 1px solid {BORDER_STRONG};
    selection-background-color: #2A2A2A; selection-color: {LIME}; padding: 4px; outline: 0;
}}
QSpinBox::up-button, QDoubleSpinBox::up-button {{ subcontrol-origin: border; subcontrol-position: top right; width: 18px; border: none; background: transparent; }}
QSpinBox::down-button, QDoubleSpinBox::down-button {{ subcontrol-origin: border; subcontrol-position: bottom right; width: 18px; border: none; background: transparent; }}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image: url({up}); width: 10px; height: 10px; }}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image: url({down}); width: 10px; height: 10px; }}

QCheckBox, QRadioButton {{ spacing: 8px; background: transparent; }}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 16px; height: 16px; border: 1px solid {BORDER_STRONG}; background: {SURFACE_2}; border-radius: 4px;
}}
QRadioButton::indicator {{ border-radius: 8px; }}
QCheckBox::indicator:hover, QRadioButton::indicator:hover {{ border-color: {LIME}; }}
QCheckBox::indicator:checked {{ background: {LIME}; border-color: {LIME}; image: url({check}); }}
QRadioButton::indicator:checked {{ background: {LIME}; border-color: {LIME}; image: url({dot}); }}

QListWidget, QTreeWidget, QTableWidget, QTableView, QListView, QTreeView {{
    background: {SURFACE_1}; alternate-background-color: {SURFACE_2}; color: {TEXT};
    border: 1px solid {BORDER}; border-radius: 8px; gridline-color: {BORDER};
    selection-background-color: #24300F; selection-color: {TEXT};
}}
QTableView::item, QTableWidget::item {{ padding: 4px 6px; border: none; }}
QTableView::item:selected, QTableWidget::item:selected, QListWidget::item:selected {{ background: #24300F; color: {TEXT}; }}
QListWidget::item {{ border: none; padding: 0px; }}
QListWidget::item:hover {{ background: {SURFACE_2}; }}
QHeaderView {{ background: {SURFACE_2}; border: none; }}
QHeaderView::section {{
    background: {SURFACE_2}; color: {TEXT_2}; border: none; border-bottom: 1px solid {BORDER};
    border-right: 1px solid {BORDER}; padding: 6px 8px; font-size: 11px; font-weight: 600;
}}
QHeaderView::section:last {{ border-right: none; }}
QTableCornerButton::section {{ background: {SURFACE_2}; border: none; border-bottom: 1px solid {BORDER}; }}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle {{ background: {BORDER_STRONG}; border-radius: 3px; min-height: 30px; min-width: 30px; }}
QScrollBar::handle:hover {{ background: #555555; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0px; height: 0px; background: none; border: none; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}

QTabWidget::pane {{ border: 1px solid {BORDER}; border-radius: 10px; background: {SURFACE_1}; top: -1px; }}
QTabBar {{ background: transparent; }}
QTabBar::tab {{
    background: transparent; color: {TEXT_2}; padding: 8px 16px; margin-right: 2px;
    border: 1px solid transparent; border-bottom: 2px solid transparent; font-weight: 600;
}}
QTabBar::tab:hover {{ color: {TEXT}; }}
QTabBar::tab:selected {{ color: {TEXT}; border-bottom: 2px solid {LIME}; }}

QSplitter::handle {{ background: {BG}; }}
QSplitter::handle:hover {{ background: {BORDER}; }}
QStatusBar {{ background: {SURFACE_1}; color: {TEXT_2}; border-top: 1px solid {BORDER}; }}
QStatusBar QLabel {{ color: {TEXT_2}; padding: 0px 8px; }}
QStatusBar::item {{ border: none; }}
QMenu {{ background: {SURFACE_3}; border: 1px solid {BORDER_STRONG}; padding: 4px; border-radius: 8px; }}
QMenu::item {{ padding: 6px 18px; border-radius: 5px; color: {TEXT}; }}
QMenu::item:selected {{ background: #2A2A2A; color: {LIME}; }}
QMenu::separator {{ height: 1px; background: {BORDER}; margin: 4px 6px; }}
QSlider::groove:horizontal {{ height: 4px; background: {BORDER_STRONG}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {LIME}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {TEXT}; width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; }}
QProgressBar {{ background: {SURFACE_2}; border: 1px solid {BORDER}; border-radius: 5px; text-align: center; color: {TEXT}; }}
QProgressBar::chunk {{ background: {LIME}; border-radius: 4px; }}
QGroupBox {{ border: 1px solid {BORDER}; border-radius: 8px; margin-top: 14px; padding-top: 6px; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; color: {TEXT_2}; }}
QMessageBox {{ background: {SURFACE_1}; }}
QMessageBox QLabel {{ color: {TEXT}; }}
QAbstractScrollArea {{ background: transparent; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QGraphicsView {{ background: {BG}; border: 1px solid {BORDER}; border-radius: 10px; }}
QColorDialog {{ background: {SURFACE_1}; }}
"""


def dark_title_bar(widget) -> None:
    """Windows 10/11 başlık çubuğunu koyu yapar (başka sistemlerde bir şey yapmaz)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        hwnd = int(widget.winId())
        val = ctypes.c_int(1)
        dwm = ctypes.windll.dwmapi
        for attr in (20, 19):
            if dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(val), ctypes.sizeof(val)) == 0:
                break
        color = ctypes.c_int(0x000F0F0F)  # COLORREF (BGR)
        dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(color), ctypes.sizeof(color))
    except Exception:  # noqa: BLE001 - görsel süs, hata önemsiz
        pass


def apply(app) -> None:
    from PySide6.QtGui import QPalette

    app.setStyle("Fusion")
    pal = QPalette()
    c = QColor
    pal.setColor(QPalette.ColorRole.Window, c(BG))
    pal.setColor(QPalette.ColorRole.WindowText, c(TEXT))
    pal.setColor(QPalette.ColorRole.Base, c(SURFACE_2))
    pal.setColor(QPalette.ColorRole.AlternateBase, c(SURFACE_3))
    pal.setColor(QPalette.ColorRole.Text, c(TEXT))
    pal.setColor(QPalette.ColorRole.Button, c(SURFACE_3))
    pal.setColor(QPalette.ColorRole.ButtonText, c(TEXT))
    pal.setColor(QPalette.ColorRole.Highlight, c(LIME))
    pal.setColor(QPalette.ColorRole.HighlightedText, c(ON_LIME))
    pal.setColor(QPalette.ColorRole.ToolTipBase, c(SURFACE_3))
    pal.setColor(QPalette.ColorRole.ToolTipText, c(TEXT))
    pal.setColor(QPalette.ColorRole.PlaceholderText, c(TEXT_DIM))
    pal.setColor(QPalette.ColorRole.Link, c(LIME))
    pal.setColor(QPalette.ColorRole.Mid, c(BORDER))
    pal.setColor(QPalette.ColorRole.Dark, c(SURFACE_1))
    pal.setColor(QPalette.ColorRole.Light, c(BORDER_STRONG))
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        pal.setColor(QPalette.ColorGroup.Disabled, role, c(TEXT_DIM))
    app.setPalette(pal)
    f = QFont(ui_font_family())
    f.setPixelSize(13)
    app.setFont(f)
    app.setStyleSheet(stylesheet())
