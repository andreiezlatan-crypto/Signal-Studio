"""Presentation-only localisation; combo/model values remain stable in saved sessions."""
from .paths import ASSETS_DIR
import json
import re
from pathlib import Path
from PySide6 import QtCore, QtGui, QtWidgets as Q

CATALOG = json.loads((ASSETS_DIR/'languages'/'en.json').read_text(encoding='utf-8'))


def language():
    app=Q.QApplication.instance()
    return app.studio_language.code if app and hasattr(app,'studio_language') else 'ro'


def tr(text):
    if language()!='en' or not isinstance(text,str):return text
    if text in CATALOG:return CATALOG[text]
    for prefix,english in (
        ('N/A: eye-grid fara ordine temporala. ','N/A: eye grid has no chronological order. '),
        ('N/A: model neales, date insuficiente sau masuratoare neimplementata. ','N/A: model not selected, insufficient data or measurement not implemented. ')):
        if text.startswith(prefix):return english+tr(text[len(prefix):])
    # Only known phrases at word boundaries; never substitute parts of filenames or identifiers.
    if '\n' in text:return '\n'.join(tr(line) for line in text.split('\n'))
    if ' | Redare: ' in text:
        note,style=text.rsplit(' | Redare: ',1);return tr(note)+' | Rendering: '+tr(style)
    if re.match(r'^G\d+ \| ',text):
        badge,note=text.split(' | ',1);return badge+' | '+tr(note)
    for pattern,replacement in (
        (r'^Setari G(\d+) — grafic activ$',r'G\1 settings — active plot'),
        (r'^G(\d+) — Caracteristici si markere$',r'G\1 — Measurements and markers'),
        (r'^Masuratori G(\d+)$',r'G\1 measurements'),
        (r'^Arata / redeschide G(\d+)$',r'Show / reopen G\1'),
        (r'^(\d+) articole$',r'\1 articles'),(r'^(\d+) rezultate$',r'\1 results'),
        (r'^([\d,.]+) puncte • (.+)$',r'\1 points • \2'),
        (r'^(.+ \| [\d,.]+) puncte originale \| zoomul nu reduce datele$',r'\1 original points | zoom does not reduce data'),
        (r'^G(\d+) — Scari comune / Min, Max, Pas$',r'G\1 — Shared scales / Min, Max, Step')):
        if re.match(pattern,text):return re.sub(pattern,replacement,text)
    return text


class TranslatedDelegate(Q.QStyledItemDelegate):
    """Translate display text while keeping model data and signals canonical."""
    def initStyleOption(self,option,index):
        super().initStyleOption(option,index);option.text=tr(option.text)

    def helpEvent(self,event,view,option,index):
        tooltip=index.data(QtCore.Qt.ToolTipRole)
        if event.type()==QtCore.QEvent.ToolTip and tooltip:
            Q.QToolTip.showText(event.globalPos(),tr(tooltip),view);return True
        return super().helpEvent(event,view,option,index)


class LocalizedComboBox(Q.QComboBox):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.setItemDelegate(TranslatedDelegate(self))

    def paintEvent(self,event):
        painter=Q.QStylePainter(self);option=Q.QStyleOptionComboBox();self.initStyleOption(option)
        if not self.isEditable():
            option.currentText=tr(option.currentText)
            if self.currentIndex()<0 and self.placeholderText():
                option.currentText=tr(self.placeholderText())
                option.palette.setColor(QtGui.QPalette.ButtonText, option.palette.color(QtGui.QPalette.PlaceholderText))
        painter.drawComplexControl(Q.QStyle.CC_ComboBox,option)
        painter.drawControl(Q.QStyle.CE_ComboBoxLabel,option)


class LanguageManager(QtCore.QObject):
    changed=QtCore.Signal(str)
    def __init__(self,app):
        super().__init__(app)
        self.settings=QtCore.QSettings('SignalStudio','SignalStudio')
        self.code=self.settings.value('interface/language','ro')
        if self.code not in ('ro','en'):self.code='ro'
        self.pending=False;self.applying=False
        app.installEventFilter(self)

    def set_language(self,code,persist=True):
        if code not in ('ro','en'):raise ValueError('Unsupported language')
        self.code=code
        if persist:self.settings.setValue('interface/language',code);self.settings.sync()
        self.apply_all();self.changed.emit(code)

    def eventFilter(self,obj,event):
        if not self.applying and event.type() in (QtCore.QEvent.Show,QtCore.QEvent.Polish,QtCore.QEvent.LayoutRequest):
            if not self.pending:
                self.pending=True;QtCore.QTimer.singleShot(0,self.apply_all)
        return False

    def apply_all(self):
        self.pending=False
        if self.applying:return
        self.applying=True
        try:
            for window in Q.QApplication.topLevelWidgets():self.apply(window)
        finally:self.applying=False

    def property_text(self,obj,key,getter,setter):
        state=getattr(obj,'_studio_translations',None)
        if state is None:state={};obj._studio_translations=state
        current=getter();source,display=state.get(key,(current,current))
        if current!=display:source=current
        translated=tr(source)
        state[key]=(source,translated)
        if current!=translated:setter(translated)

    def apply(self,root):
        for obj in [root,*root.findChildren(QtCore.QObject)]:
            prop=self.property_text
            if isinstance(obj,Q.QWidget):
                for key in ('toolTip','whatsThis','windowTitle'):
                    prop(obj,key,getattr(obj,key),getattr(obj,'set'+key[0].upper()+key[1:]))
            if isinstance(obj,(Q.QLabel,Q.QAbstractButton,QtGui.QAction)):
                prop(obj,'text',obj.text,obj.setText)
            if isinstance(obj,QtGui.QAction):prop(obj,'toolTip',obj.toolTip,obj.setToolTip)
            if isinstance(obj,Q.QGroupBox):prop(obj,'title',obj.title,obj.setTitle)
            if isinstance(obj,(Q.QLineEdit,Q.QPlainTextEdit)):
                prop(obj,'placeholder',obj.placeholderText,obj.setPlaceholderText)
            if isinstance(obj,(Q.QSpinBox,Q.QDoubleSpinBox)):
                prop(obj,'specialValue',obj.specialValueText,obj.setSpecialValueText)
            if isinstance(obj,Q.QTabBar):
                for i in range(obj.count()):
                    prop(obj,f'tab{i}',lambda i=i:obj.tabText(i),lambda text,i=i:obj.setTabText(i,text))
            if isinstance(obj,Q.QTreeWidget):
                header=obj.headerItem()
                for i in range(obj.columnCount()):
                    prop(header,f'column{i}',lambda i=i:header.text(i),lambda text,i=i:header.setText(i,text))
            if isinstance(obj,Q.QTableWidget):
                for i in range(obj.columnCount()):
                    header=obj.horizontalHeaderItem(i)
                    if header is not None:prop(header,'text',header.text,header.setText)
            if isinstance(obj,Q.QAbstractItemView) and not isinstance(obj.parent(),Q.QComboBox):
                if not isinstance(obj.itemDelegate(),TranslatedDelegate):obj.setItemDelegate(TranslatedDelegate(obj))
            if isinstance(obj,(Q.QComboBox,Q.QAbstractItemView)):obj.viewport().update() if isinstance(obj,Q.QAbstractItemView) else obj.update()


def install_localization():
    app=Q.QApplication.instance()
    if not hasattr(app,'studio_language'):app.studio_language=LanguageManager(app)
    return app.studio_language
