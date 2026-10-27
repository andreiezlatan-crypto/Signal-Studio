"""Application-wide settings, release details and local documentation."""
from importlib.metadata import version
from pathlib import Path
import platform
from PySide6 import QtCore, QtGui, QtWidgets as Q
from localization import LocalizedComboBox, install_localization, tr
from studio_theme import icon
from version import __version__, RELEASE_DATE


class AppSettingsDialog(Q.QDialog):
    def __init__(self,parent=None):
        super().__init__(parent);self.setWindowTitle('Setari aplicatie');self.resize(560,530)
        self.manager=install_localization()
        outer=Q.QVBoxLayout(self);outer.setSpacing(14)
        title=Q.QLabel(f'Signal Studio {__version__}');title.setObjectName('brandTitle');outer.addWidget(title)
        outer.addWidget(Q.QLabel(f'{RELEASE_DATE}  ·  Python {platform.python_version()}  ·  {platform.system()}'))
        group=Q.QGroupBox('Limba interfetei');form=Q.QFormLayout(group);outer.addWidget(group)
        self.language=LocalizedComboBox();self.language.addItem('Romana','ro');self.language.addItem('English','en')
        self.language.setCurrentIndex(self.language.findData(self.manager.code))
        form.addRow('Limba interfetei',self.language)
        note=Q.QLabel('Limba se aplica imediat si se pastreaza la urmatoarea pornire. Datele si numele fisierelor raman neschimbate.')
        note.setWordWrap(True);form.addRow(note)
        self.language.currentIndexChanged.connect(lambda:self.manager.set_language(self.language.currentData()))
        docs=Q.QGroupBox('Documentatie si versiuni');rows=Q.QVBoxLayout(docs);outer.addWidget(docs)
        for label,glyph,filename in [('Ghid de instalare','import','INSTALL.md'),('Istoric versiuni','report','CHANGELOG.md'),
                                    ('Ghid de utilizare (English)','help','docs/USER_GUIDE.en.md')]:
            button=Q.QPushButton(label);button.setIcon(icon(glyph));rows.addWidget(button)
            button.clicked.connect(lambda checked=False,name=filename:QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(Path(__file__).parent/name))))
        deps=Q.QLabel('  ·  '.join(f'{name} {version(name)}' for name in ('numpy','scipy','matplotlib','pillow','PySide6')))
        deps.setWordWrap(True);deps.setObjectName('muted');outer.addWidget(deps)
        outer.addStretch();close=Q.QPushButton('Inchide');close.clicked.connect(self.accept);outer.addWidget(close)
        self.manager.apply(self)
