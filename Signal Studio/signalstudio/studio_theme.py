"""Native Qt theme and small, consistently drawn vector icons."""
from .paths import ASSETS_DIR
from PySide6 import QtCore, QtGui, QtWidgets as Q, QtSvg
from pathlib import Path
from functools import lru_cache
from .appearance import install_appearance, current_appearance, themed_color
from .localization import install_localization

PATHS={
"eye":'<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12Z"/><path d="M3 12c3 0 4-5 9-5s6 10 9 10M3 12c3 0 4 5 9 5s6-10 9-10"/>',
"network":'<path d="M3 6h5l8 12h5M3 18h5L16 6h5"/><circle cx="3" cy="6" r="1"/><circle cx="21" cy="6" r="1"/><circle cx="3" cy="18" r="1"/><circle cx="21" cy="18" r="1"/>',
"preferences":'<path d="m10 2-1 3-3 1-3-1-2 4 2 2v3l-2 2 2 4 3-1 3 1 1 3h4l1-3 3-1 3 1 2-4-2-2v-3l2-2-2-4-3 1-3-1-1-3Z"/><circle cx="12" cy="12" r="3"/>',
"axes":'<path d="M4 3v17h17M4 7h3M4 12h3M4 17h3M9 20v-3m5 3v-3m5 3v-3m-9-9 3-4 4 6 4-3"/>',
"layout":'<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M12 3v18m0-9h9"/>',
"table":'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M3 14h18M9 4v16m6-11v11"/>',
"maximize":'<path d="M8 3H3v5m13-5h5v5M3 16v5h5m13-5v5h-5"/>',
"overlay":'<rect x="3" y="3" width="12" height="12" rx="2"/><rect x="9" y="9" width="12" height="12" rx="2"/>',
"language":'<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18M5 6h14M5 18h14"/>',
"ansys":'<path d="m4 19 8-16 8 16M7 14h10M3 22h18"/>',
"signal":'<path d="M2 12h4l3-8 5 16 3-8h5"/>',
"home":'<path d="m3 10 9-7 9 7M6 9v12h5v-7h4v7h4V9"/>',
"back":'<path d="m14 5-7 7 7 7M7 12h14"/>',
"forward":'<path d="m10 5 7 7-7 7M3 12h14"/>',
"pan":'<path d="M12 2v20M2 12h20m-13-7 3-3 3 3m-6 14 3 3 3-3M5 9l-3 3 3 3m14-6 3 3-3 3"/>',
"zoom":'<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6M7 10h6m-3-3v6"/>',
"settings":'<path d="M4 6h16M4 12h16M4 18h16"/><rect x="7" y="3" width="3" height="6" rx="1"/><rect x="14" y="9" width="3" height="6" rx="1"/><rect x="7" y="15" width="3" height="6" rx="1"/>',
"save":'<path d="M4 3h13l4 4v14H3V3h1m3 0v6h10V3M7 21v-8h10v8"/>',
"open":'<path d="M3 8V4h7l2 3h9v4M2 10h20l-4 11H5L2 10Z"/>',
"import":'<path d="M12 2v12m-5-5 5 5 5-5M4 15v6h16v-6"/>',
"export":'<path d="M12 15V3m-5 5 5-5 5 5M4 15v6h16v-6"/>',
"help":'<circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 1 1 4 3c-1 .5-1 1-1 2m0 3h.01"/>',
"report":'<path d="M5 2h9l5 5v15H5V2Zm9 0v6h5M8 12h8m-8 4h8m-8 3h5"/>',
"demo":'<path d="m5 3 16 9-16 9V3Z"/>',
"reset":'<path d="M4 9a9 9 0 1 1 0 7M4 3v6h6"/>',
"search":'<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6"/>',
"close":'<path d="m6 6 12 12M18 6 6 18"/>',
"trash":'<path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7"/>',
"edit":'<path d="m14 4 6 6M4 20l5-1L21 7l-5-5L4 14v6Z"/>',
"copy":'<rect x="8" y="8" width="13" height="13" rx="3"/><path d="M16 8V3H3v13h5"/>',
"marker":'<path d="M12 22V11m-6-8h12l-2 8H8L6 3Z"/>',
"region":'<rect x="3" y="3" width="18" height="18" rx="4" stroke-dasharray="3 3"/>',
"palette":'<circle cx="12" cy="12" r="9"/><path d="M12 21c-4-8 9-1 9-9"/><path d="M7 11h.01M10 7h.01M15 7h.01"/>',
}


ICON_REGISTRY={}


def icon(name,color=None,size=22):
    manager=current_appearance();theme=manager.values.theme if manager else 'blue'
    return _cached_icon(name,color,size,theme)


@lru_cache(maxsize=512)
def _cached_icon(name,color,size,theme):
    original=color
    color=themed_color(color or '#b7c9df',theme)
    svg=(f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">'
         f'<g fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'
         +PATHS.get(name,PATHS["signal"])+"</g></svg>")
    pixmap=QtGui.QPixmap(size*2,size*2);pixmap.fill(QtCore.Qt.transparent)
    painter=QtGui.QPainter(pixmap)
    QtSvg.QSvgRenderer(QtCore.QByteArray(svg.encode())).render(painter)
    painter.end();pixmap.setDevicePixelRatio(2)
    result=QtGui.QIcon(pixmap);ICON_REGISTRY[result.cacheKey()]=(name,original,size)
    return result


def setup_native_theme():
    app=Q.QApplication.instance()
    install_localization()
    if getattr(app,"studio_theme_ready",False):return
    app.studio_theme_ready=True
    app.setStyle("Fusion")
    font=QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.GeneralFont);font.setPointSize(10);app.setFont(font)
    install_appearance().apply_palette()


STYLESHEET="""
QWidget { color:#dce7f5; font-size:12px; }
QMainWindow,QDialog { background:#101722; }
QLabel { background:transparent; border:0; }
QLabel#brandTitle { font-size:20px; font-weight:700; color:#eff8ff; }
QLabel#muted { color:#8da3bc; }
QLabel#sectionTitle { color:#74dce5; font-weight:600; font-size:11px; }
QFrame#headerCard { background:#152131; border:1px solid #26374b; border-radius:16px; }
QWidget#sidebar { background:#131e2c; border-radius:14px; }
QWidget#plotCard { background:#101722; border:1px solid #26374b; border-radius:14px; }
QGroupBox { background:#152131; border:1px solid #293b50; border-radius:12px; margin-top:12px; padding:14px 10px 10px; }
QGroupBox::title { subcontrol-origin:margin; left:14px; padding:0 6px; color:#b3d1e6; }
QLineEdit,QAbstractSpinBox,QComboBox,QPlainTextEdit,QTextBrowser {
 background:#192637; color:#e6f0fa; border:1px solid #2b4057; border-radius:9px;
 padding:6px 8px; selection-background-color:#216a7c; }
QLineEdit:focus,QAbstractSpinBox:focus,QComboBox:focus { border:1px solid #55cbd5; background:#1c2d40; }
QAbstractSpinBox { padding-right:22px; min-height:20px; }
QAbstractSpinBox::up-button { subcontrol-origin:border; subcontrol-position:top right; width:20px; border:0; }
QAbstractSpinBox::down-button { subcontrol-origin:border; subcontrol-position:bottom right; width:20px; border:0; }
QAbstractSpinBox::up-arrow { image:url("@ASSETS@/chevron_up.svg"); width:12px; height:12px; }
QAbstractSpinBox::down-arrow { image:url("@ASSETS@/chevron_down.svg"); width:12px; height:12px; }
QAbstractSpinBox::up-button:hover,QAbstractSpinBox::down-button:hover { background:#2d4860; }
QComboBox { min-height:20px; padding-right:28px; }
QComboBox::drop-down { subcontrol-origin:padding; subcontrol-position:top right; width:24px; border:0; }
QComboBox::down-arrow { image:url("@ASSETS@/chevron_down.svg"); width:14px; height:14px; }
QComboBox QAbstractItemView { background:#1a2a3d; border:1px solid #3a536d; selection-background-color:#235a70; padding:5px; }
QPushButton { background:#1d3043; border:1px solid #304a63; border-radius:10px; padding:8px 12px; min-height:18px; font-weight:500; }
QPushButton:hover { background:#28435b; border-color:#4c7992; }
QPushButton:pressed { background:#163c51; }
QPushButton:checked { background:#175464; border-color:#4ad9dd; }
QPushButton:disabled { color:#6c8096; border-color:#26374b; background:#172332; }
QPushButton[primary="true"] { background:#146579; border-color:#329cb0; color:#f0ffff; }
QPushButton[primary="true"]:hover { background:#1c7d91; }
QPushButton[danger="true"] { color:#efb1bd; }
QTabWidget::pane { background:#131f2e; border:1px solid #2a3e54; border-radius:12px; top:-1px; }
QTabBar::tab { background:#162333; color:#91a7bf; border:0; border-bottom:2px solid transparent; padding:10px 9px; margin:0 2px 3px; }
QTabBar::tab:selected { background:#1d3548; color:#e5fcff; border-bottom:2px solid #50d4df; border-top-left-radius:9px; border-top-right-radius:9px; }
QTabBar::tab:hover { color:#e7f4ff; background:#203347; }
QTabBar QToolButton { background:#22374c; color:#cbe5f4; border:0; }
QListWidget,QTreeWidget,QTableWidget { background:#152131; alternate-background-color:#19283a; border:1px solid #293e55; border-radius:10px; outline:0; selection-background-color:#214a62; gridline-color:#26394d; }
QListWidget::item { border-radius:7px; padding:7px 6px; margin:2px 3px; }
QListWidget::item:selected { background:#234960; }
QListWidget::item:hover { background:#20364a; }
QTreeWidget::item { padding:3px 1px; }
QHeaderView::section { background:#203247; color:#b6cbe0; border:0; border-right:1px solid #2c435a; border-bottom:1px solid #354d64; padding:7px; font-weight:500; }
QCheckBox { spacing:8px; padding:3px 0; }
QCheckBox::indicator { width:16px; height:16px; }
QCheckBox::indicator:unchecked { border:1px solid #45617b; background:#192b3d; border-radius:5px; }
QCheckBox::indicator:checked { border:1px solid #51becb; background:#206a7a; border-radius:5px; image:url("@ASSETS@/check.svg"); }
QListWidget::indicator { width:16px; height:16px; border-radius:5px; }
QListWidget::indicator:unchecked { border:1px solid #45617b; background:#192b3d; }
QListWidget::indicator:checked { border:1px solid #51becb; background:#206a7a; image:url("@ASSETS@/check.svg"); }
QSlider::groove:horizontal { height:5px; background:#2b4055; border-radius:2px; }
QSlider::sub-page:horizontal { background:#45bfcf; border-radius:2px; }
QSlider::handle:horizontal { width:15px; margin:-5px 0; background:#b0edf0; border:2px solid #20677b; border-radius:8px; }
QScrollArea { border:0; background:transparent; }
QScrollArea > QWidget > QWidget { background:transparent; }
QScrollBar:vertical { background:transparent; width:10px; margin:3px 1px; }
QScrollBar::handle:vertical { background:#38516a; border-radius:4px; min-height:28px; }
QScrollBar::handle:vertical:hover { background:#52748f; }
QScrollBar:horizontal { background:transparent; height:10px; margin:1px 3px; }
QScrollBar::handle:horizontal { background:#38516a; border-radius:4px; min-width:28px; }
QScrollBar::add-line,QScrollBar::sub-line { width:0; height:0; }
QScrollBar::add-page,QScrollBar::sub-page { background:transparent; }
QSplitter::handle { background:transparent; }
QSplitter::handle:hover { background:#32556b; border-radius:3px; }
QToolBar { background:#172536; border:1px solid #293e55; border-radius:12px; spacing:4px; padding:5px; }
QToolBar QToolButton { background:transparent; border:1px solid transparent; border-radius:8px; padding:7px; }
QToolBar QToolButton:hover { background:#254258; border-color:#385e78; }
QToolBar QToolButton:checked { background:#1c5365; border-color:#44acbe; }
QToolBar QLabel { color:#8eafc7; background:transparent; padding:0 8px; }
QStatusBar { background:#101722; color:#86a1bb; border-top:1px solid #26394c; }
QToolTip { background:#20364b; color:#ecf9ff; border:1px solid #426580; border-radius:6px; padding:7px; }
"""
STYLESHEET=STYLESHEET.replace("@ASSETS@",(ASSETS_DIR).as_posix())
