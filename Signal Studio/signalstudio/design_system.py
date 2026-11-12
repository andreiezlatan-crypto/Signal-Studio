"""Shared application surfaces, hierarchy and workflow headers."""
from PySide6 import QtCore, QtWidgets as Q


def application_styles(settings):
    light = settings.theme == 'white'
    dark = settings.theme == 'black'
    canvas = '#f4f6fa' if light else ('#0c0f14' if dark else '#101722')
    surface = '#ffffff' if light else ('#14181f' if dark else '#162130')
    inset = '#f8fafc' if light else ('#10141a' if dark else '#111b28')
    line = '#dfe5ed' if light else ('#2b323d' if dark else '#2a3a4d')
    text = '#202e42' if light else '#e6edf5'
    muted = '#64748b' if light else '#9aaabe'
    accent = '#167a9a' if light else '#66c9dd'
    selected = '#e9f4f8' if light else '#203b4b'
    hover = '#f0f4f8' if light else '#223246'
    disabled = '#8a97a8' if light else '#718096'
    font = settings.font_px
    pad = 5 if settings.compact else 7
    return f'''
QMainWindow,QDialog {{background:{canvas};}}
QWidget {{color:{text};}}
QLabel {{background:transparent; border:0;}}
QLabel#muted,QLabel#sectionTitle {{color:{muted};}}
QLabel#brandTitle {{font-size:{font+7}px; font-weight:600; color:{text};}}
QLabel#workspaceBrand {{font-size:{font+2}px; font-weight:700; color:{text}; padding:0 8px 0 2px;}}
QLabel#pageTitle {{font-size:{font+8}px; font-weight:600; color:{text};}}
QLabel#pageSubtitle {{color:{muted}; font-size:{font}px;}}
QLabel#sectionTitle {{font-size:{max(10,font-1)}px; font-weight:600;}}
QLabel#settingsEyebrow {{color:{muted}; font-size:{max(10,font-1)}px; font-weight:600; padding:5px 0 2px;}}
QFrame#pageHeader {{background:{surface}; border:1px solid {line}; border-radius:12px;}}
QWidget#sidebar {{background:{canvas}; border-radius:0;}}
QWidget#plotCard {{background:{surface}; border:0; border-radius:10px;}}
QWidget#graphPanel {{background:{surface}; border:1px solid {line}; border-radius:12px;}}
QWidget#graphPanel[active="true"] {{border:1px solid {accent};}}
QWidget#graphPanelHeader {{background:transparent; border:0;}}
QPushButton#graphBadge {{background:{inset}; color:{muted}; border:1px solid {line}; padding:5px 8px; border-radius:7px; font-weight:600;}}
QWidget#graphPanel[active="true"] QPushButton#graphBadge {{background:{selected}; color:{accent}; border-color:{accent};}}
QGroupBox {{background:{surface}; border:1px solid {line}; border-radius:10px; margin-top:14px; padding:16px 12px 12px; font-weight:600;}}
QGroupBox::title {{subcontrol-origin:margin; left:12px; padding:0 5px; color:{muted};}}
QFrame#settingsGroupCard {{background:{surface}; border:1px solid {line}; border-radius:10px;}}
QPushButton#settingsGroupHeader {{text-align:left; background:transparent; color:{text}; border:0; border-radius:9px; padding:10px 30px 10px 12px; font-weight:600;}}
QPushButton#settingsGroupHeader:hover {{background:{hover};}}
QPushButton#settingsGroupHeader:checked {{background:transparent; color:{text};}}
QPushButton#settingsGroupHeader:focus {{border:1px solid {accent};}}
QPushButton#settingsDomain {{text-align:left; background:{surface}; color:{muted}; border:1px solid {line}; border-radius:8px; padding:9px 12px; font-weight:500;}}
QPushButton#settingsDomain:hover {{background:{hover}; color:{text};}}
QPushButton#settingsDomain:checked {{background:{selected}; color:{accent}; border-color:{accent}; font-weight:600;}}
QLineEdit,QAbstractSpinBox,QComboBox,QPlainTextEdit,QTextBrowser {{background:{inset}; color:{text}; border:1px solid {line}; border-radius:7px; padding:{pad}px 9px; selection-background-color:{accent}; selection-color:#ffffff;}}
QLineEdit:hover,QAbstractSpinBox:hover,QComboBox:hover {{border-color:{muted};}}
QLineEdit:focus,QAbstractSpinBox:focus,QComboBox:focus,QPlainTextEdit:focus {{background:{surface}; border:1px solid {accent};}}
QLineEdit:disabled,QAbstractSpinBox:disabled,QComboBox:disabled {{color:{disabled}; background:{canvas};}}
QComboBox {{padding-right:28px; min-height:18px;}}
QAbstractSpinBox {{padding-right:24px; min-height:18px;}}
QComboBox QAbstractItemView {{background:{surface}; border:1px solid {line}; selection-background-color:{selected}; selection-color:{text}; padding:5px;}}
QPushButton {{background:{surface}; color:{text}; border:1px solid {line}; border-radius:7px; padding:{pad}px 11px; min-height:18px; font-weight:500;}}
QPushButton:hover {{background:{hover}; border-color:{muted};}}
QPushButton:pressed {{background:{selected}; border-color:{accent};}}
QPushButton:checked {{background:{selected}; color:{accent}; border-color:{accent};}}
QPushButton:focus {{border-color:{accent};}}
QPushButton:disabled {{background:{inset}; color:{disabled}; border-color:{line};}}
QPushButton[primary="true"],QToolButton[primary="true"] {{background:{accent}; color:{'#ffffff' if light else '#101722'}; border:1px solid {accent}; font-weight:600;}}
QPushButton[primary="true"]:hover,QToolButton[primary="true"]:hover {{background:{'#126580' if light else '#85d9e9'};}}
QPushButton[primary="true"]:disabled,QToolButton[primary="true"]:disabled {{background:{inset}; color:{disabled}; border-color:{line};}}
QPushButton[danger="true"] {{color:{'#b43e54' if light else '#f19aaa'};}}
QToolButton {{background:transparent; color:{text}; border:1px solid transparent; border-radius:6px; padding:5px;}}
QToolButton:hover {{background:{hover}; border-color:{line};}}
QToolButton:checked {{background:{selected}; color:{accent}; border-color:{line};}}
QToolButton:disabled {{color:{disabled};}}
QToolButton:checked:disabled {{background:{inset}; color:{disabled}; border-color:{line};}}
QToolBar {{background:{surface}; border:1px solid {line}; border-radius:9px; padding:4px; spacing:4px;}}
QToolBar#workspaceToolbar {{border:0; border-bottom:1px solid {line}; border-radius:0; padding:8px; spacing:4px;}}
QToolBar QToolButton {{padding:6px 8px; border-radius:6px;}}
QToolBar::separator {{background:{line}; width:1px; margin:5px 7px;}}
QToolBar QLabel {{color:{muted}; padding:0 4px;}}
QTabWidget::pane {{background:{canvas}; border:0; top:0;}}
QTabBar::tab {{background:transparent; color:{muted}; border:0; border-bottom:2px solid transparent; padding:12px 15px; margin:0 2px 4px; font-weight:500;}}
QTabBar::tab:selected {{background:{selected}; color:{accent}; border-bottom:2px solid {accent}; border-top-left-radius:7px; border-top-right-radius:7px;}}
QTabBar::tab:hover {{background:{hover}; color:{text};}}
QTabBar QToolButton {{background:{surface}; border:1px solid {line};}}
QListWidget,QTreeWidget,QTableWidget {{background:{surface}; alternate-background-color:{inset}; color:{text}; border:1px solid {line}; border-radius:8px; selection-background-color:{selected}; selection-color:{text}; gridline-color:{line}; outline:0;}}
QListWidget::item {{padding:7px 8px; margin:2px 3px; border-radius:5px;}}
QListWidget::item:selected,QTreeWidget::item:selected,QTableWidget::item:selected {{background:{selected}; color:{text};}}
QListWidget::item:hover {{background:{hover};}}
QHeaderView::section {{background:{inset}; color:{muted}; border:0; border-right:1px solid {line}; border-bottom:1px solid {line}; padding:8px 10px; font-weight:600;}}
QTableCornerButton::section {{background:{inset}; border:0;}}
QCheckBox,QRadioButton {{spacing:8px; padding:4px 0;}}
QCheckBox::indicator:unchecked {{background:{inset}; border:1px solid {line}; border-radius:4px;}}
QCheckBox::indicator:checked {{background:{accent}; border:1px solid {accent}; border-radius:4px;}}
QRadioButton::indicator {{width:15px; height:15px; border-radius:8px; border:1px solid {muted}; background:{inset};}}
QRadioButton::indicator:checked {{background:{accent}; border:4px solid {surface};}}
QSlider::groove:horizontal {{height:4px; background:{line}; border-radius:2px;}}
QSlider::sub-page:horizontal {{background:{accent}; border-radius:2px;}}
QSlider::handle:horizontal {{background:{surface}; border:2px solid {accent}; width:12px; margin:-5px 0; border-radius:8px;}}
QProgressBar {{background:{inset}; border:1px solid {line}; border-radius:6px; min-height:8px; color:{muted}; text-align:center;}}
QProgressBar::chunk {{background:{accent}; border-radius:5px;}}
QScrollArea {{background:transparent; border:0;}}
QScrollBar::handle:vertical,QScrollBar::handle:horizontal {{background:{line}; border-radius:4px;}}
QScrollBar::handle:vertical:hover,QScrollBar::handle:horizontal:hover {{background:{muted};}}
QDockWidget::title {{background:{canvas}; color:{muted}; padding:9px 12px; border:0; font-weight:600;}}
QDockWidget::close-button,QDockWidget::float-button {{border-radius:4px;}}
QDockWidget::close-button:hover,QDockWidget::float-button:hover {{background:{hover};}}
QSplitter::handle {{background:{canvas};}}
QSplitter::handle:hover {{background:{line};}}
QStatusBar {{background:{surface}; color:{muted}; border-top:1px solid {line}; padding:3px 6px;}}
QStatusBar::item {{border:0;}}
QMenu {{background:{surface}; color:{text}; border:1px solid {line}; padding:5px;}}
QMenu::item {{padding:7px 22px 7px 10px; border-radius:4px;}}
QMenu::item:selected {{background:{selected}; color:{accent};}}
QMenu::separator {{height:1px; background:{line}; margin:4px 6px;}}
QToolTip {{background:{surface}; color:{text}; border:1px solid {line}; padding:8px;}}
'''


class WorkflowHeader(Q.QFrame):
    def __init__(self, title, subtitle, glyph, parent=None):
        super().__init__(parent)
        from .studio_theme import icon
        self.setObjectName('pageHeader')
        row = Q.QHBoxLayout(self)
        row.setContentsMargins(18, 16, 18, 16)
        row.setSpacing(14)
        mark = Q.QLabel()
        def refresh_mark(): mark.setPixmap(icon(glyph, size=28).pixmap(28, 28))
        refresh_mark()
        from .appearance import current_appearance
        if current_appearance() is not None: current_appearance().changed.connect(refresh_mark)
        row.addWidget(mark, 0, QtCore.Qt.AlignVCenter)
        text = Q.QVBoxLayout()
        text.setSpacing(5)
        heading = Q.QLabel(title); heading.setObjectName('pageTitle'); heading.setWordWrap(True)
        detail = Q.QLabel(subtitle); detail.setObjectName('pageSubtitle'); detail.setWordWrap(True)
        text.addWidget(heading); text.addWidget(detail)
        row.addLayout(text, 1)
