"""Application-wide settings, release details and local documentation."""
from .paths import PROJECT_ROOT
from importlib.metadata import version
from pathlib import Path
import platform
from PySide6 import QtCore, QtGui, QtWidgets as Q
from .localization import LocalizedComboBox, install_localization, tr
from .studio_theme import icon
from .version import __version__, RELEASE_DATE
from .appearance import AppearanceSettings, install_appearance
from dataclasses import replace


class AppSettingsDialog(Q.QDialog):
    def __init__(self,parent=None):
        super().__init__(parent);self.setWindowTitle('Setari aplicatie');self.resize(620,780)
        self.manager=install_localization()
        self.appearance=install_appearance();self.updating=False
        frame=Q.QVBoxLayout(self);scroll=Q.QScrollArea();scroll.setWidgetResizable(True);frame.addWidget(scroll)
        content=Q.QWidget();outer=Q.QVBoxLayout(content);scroll.setWidget(content);outer.setSpacing(14)
        title=Q.QLabel(f'Signal Studio {__version__}');title.setObjectName('brandTitle');outer.addWidget(title)
        outer.addWidget(Q.QLabel(f'{RELEASE_DATE}  ·  Python {platform.python_version()}  ·  {platform.system()}'))
        group=Q.QGroupBox('Limba interfetei');form=Q.QFormLayout(group);outer.addWidget(group)
        self.language=LocalizedComboBox();self.language.addItem('Romana','ro');self.language.addItem('English','en')
        self.language.setCurrentIndex(self.language.findData(self.manager.code))
        form.addRow('Limba interfetei',self.language)
        note=Q.QLabel('Limba se aplica imediat si se pastreaza la urmatoarea pornire. Datele si numele fisierelor raman neschimbate.')
        note.setWordWrap(True);form.addRow(note)
        self.language.currentIndexChanged.connect(lambda:self.manager.set_language(self.language.currentData()))
        appearance=Q.QGroupBox('Aspect si lizibilitate');form=Q.QFormLayout(appearance);outer.addWidget(appearance)
        def choice(label,items,key):
            box=LocalizedComboBox()
            for caption,value in items:box.addItem(caption,value)
            box.setCurrentIndex(box.findData(getattr(self.appearance.values,key)))
            form.addRow(label,box);box.currentIndexChanged.connect(lambda:self.change_appearance(key,box.currentData()));return box
        self.theme=choice('Tema interfetei',[('Albastru original','blue'),('Alb','white'),('Negru','black')],'theme')
        self.plot_theme=choice('Fundal grafic',[('Urmeaza tema','follow'),('Albastru original','blue'),('Alb','white'),('Negru','black')],'plot_theme')
        self.font_family=Q.QFontComboBox();self.font_family.setCurrentFont(Q.QApplication.font());form.addRow('Familie font',self.font_family)
        self.font_family.currentFontChanged.connect(lambda font:self.change_appearance('font_family',font.family()))
        def number(label,key,low,high,suffix):
            box=Q.QSpinBox();box.setRange(low,high);box.setValue(getattr(self.appearance.values,key));box.setSuffix(suffix)
            box.setKeyboardTracking(False);form.addRow(label,box);box.valueChanged.connect(lambda value:self.change_appearance(key,value));return box
        self.font_size=number('Font interfata','font_px',10,20,' px')
        self.icon_size=number('Marime pictograme','icon_size',14,28,' px')
        self.compact=Q.QCheckBox('Controale compacte');self.compact.setChecked(self.appearance.values.compact);form.addRow(self.compact)
        self.compact.toggled.connect(lambda value:self.change_appearance('compact',value))
        self.grid_mode=choice('Tip grila',[('Completa','full'),('Numai principala','major'),('Cruce la zero','cross'),('Fara grila','none')],'grid_mode')
        self.grid_opacity=number('Intensitate grila','grid_opacity',0,100,' %')
        presets=Q.QHBoxLayout();form.addRow(presets)
        for label,size,icons,compact in [('Compact',11,14,True),('Confort',14,20,False),('Prezentare',16,24,False)]:
            button=Q.QPushButton(label);presets.addWidget(button)
            button.clicked.connect(lambda checked=False,s=size,i=icons,c=compact:self.appearance_preset(s,i,c))
        reset=Q.QPushButton('Reseteaza aspectul');form.addRow(reset);reset.clicked.connect(self.reset_appearance)
        docs=Q.QGroupBox('Documentatie si versiuni');rows=Q.QVBoxLayout(docs);outer.addWidget(docs)
        updates=getattr(Q.QApplication.instance(),'studio_updates',None)
        if updates is not None:
            for label,callback in [('Actualizări aplicație',updates.show),('Istoric versiuni / Ce este nou',updates.show_history)]:
                button=Q.QPushButton(label);rows.addWidget(button);button.clicked.connect(callback)
        for label,glyph,filename in [('Ghid de instalare','import','docs/INSTALL.md'),
                                    ('Ghid de utilizare (English)','help','docs/USER_GUIDE.en.md')]:
            button=Q.QPushButton(label);button.setIcon(icon(glyph));rows.addWidget(button)
            button.clicked.connect(lambda checked=False,name=filename:QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(PROJECT_ROOT/name))))
        deps=Q.QLabel('  ·  '.join(f'{name} {version(name)}' for name in ('numpy','scipy','matplotlib','pillow','PySide6')))
        deps.setWordWrap(True);deps.setObjectName('muted');outer.addWidget(deps)
        outer.addStretch();close=Q.QPushButton('Inchide');close.clicked.connect(self.accept);frame.addWidget(close)
        self.manager.apply(self)

    def change_appearance(self,key,value):
        if not self.updating:self.appearance.set_values(replace(self.appearance.values,**{key:value}))

    def appearance_preset(self,size,icons,compact):
        self.font_size.setValue(size);self.icon_size.setValue(icons);self.compact.setChecked(compact)

    def reset_appearance(self):
        self.updating=True;values=AppearanceSettings();self.appearance.set_values(values)
        for box,key in [(self.theme,'theme'),(self.plot_theme,'plot_theme'),(self.grid_mode,'grid_mode')]:box.setCurrentIndex(box.findData(getattr(values,key)))
        self.font_size.setValue(values.font_px);self.icon_size.setValue(values.icon_size);self.grid_opacity.setValue(values.grid_opacity)
        self.compact.setChecked(values.compact);self.font_family.setCurrentFont(Q.QApplication.font());self.updating=False
