"""Choose table contents and all per-plot font sizes in one small dialog."""
from PySide6 import QtWidgets as Q
from .table_view import TablePreferences
from .eye_measurements import EYE_KEYS
from .characteristics_panel import GROUPS
from .export_field_chooser import MeasurementChooser
from .localization import install_localization


class TablePreferencesDialog(Q.QDialog):
    def __init__(self,studio):
        super().__init__(studio);self.studio=studio;self.setWindowTitle('Fonturi si continut tabel');self.resize(590,640)
        outer=Q.QVBoxLayout(self)
        group=Q.QGroupBox('Continut tabel');layout=Q.QVBoxLayout(group);outer.addWidget(group)
        self.hide_na=Q.QCheckBox('Ascunde valorile N/A');self.hide_na.setChecked(studio.table_preferences.hide_na);layout.addWidget(self.hide_na)
        self.custom=Q.QCheckBox('Aleg eu randurile afisate');self.custom.setChecked(studio.table_preferences.selected_keys is not None);layout.addWidget(self.custom)
        self.keys=list(studio.table_preferences.selected_keys) if studio.table_preferences.selected_keys is not None else list(dict.fromkeys([k for rows in GROUPS.values() for k,_,_ in rows]+list(studio.table_metrics)))
        choose=Q.QPushButton('Alege randurile...');choose.clicked.connect(self.choose_rows);layout.addWidget(choose)
        self.ansys_preset=Q.QPushButton('Ansys: cele 13 caracteristici eye')
        self.ansys_preset.setToolTip('Selecteaza exact cele 13 randuri Ansys, inclusiv N/A. Apasa Aplica pentru tabelul activ.')
        self.ansys_preset.clicked.connect(self.select_ansys);layout.addWidget(self.ansys_preset)
        self.note=Q.QLabel('Filtrul ascunde randuri din tabelele graficului; valorile originale raman disponibile pentru analiza si export.');self.note.setWordWrap(True);layout.addWidget(self.note)
        fonts=Q.QGroupBox('Fonturi pentru graficul activ');form=Q.QFormLayout(fonts);outer.addWidget(fonts)
        self.fonts={}
        for key,label in [('xfont','Font axa X (pt)'),('yfont','Font axa Y (pt)'),('legend_font','Font legenda (pt)'),('mfont','Font markeri (pt)'),('table_font','Font text tabel (px; 0 = automat)')]:
            box=Q.QSpinBox();box.setRange(0 if key=='table_font' else 6,40 if key=='table_font' else 72)
            if key=='table_font':box.setSpecialValueText('Automat')
            box.setValue(getattr(studio,key).value());box.setKeyboardTracking(False);form.addRow(label,box);self.fonts[key]=box
        note=Q.QLabel('Fonturile graficului sunt in puncte; tabelul foloseste pixeli. In Export poti seta separat marimile finale in pixeli.');note.setWordWrap(True);outer.addWidget(note)
        buttons=Q.QDialogButtonBox(Q.QDialogButtonBox.Apply|Q.QDialogButtonBox.Close);outer.addWidget(buttons)
        buttons.button(Q.QDialogButtonBox.Apply).setText('Aplica');buttons.button(Q.QDialogButtonBox.Apply).clicked.connect(self.apply_values)
        buttons.button(Q.QDialogButtonBox.Close).setText('Inchide');buttons.rejected.connect(self.reject)
        install_localization().apply(self)

    def select_ansys(self):
        self.keys=list(EYE_KEYS);self.custom.setChecked(True);self.hide_na.setChecked(False)

    def choose_rows(self):
        known={key for rows in GROUPS.values() for key,_,_ in rows}
        extras=sorted((set(self.studio.table_metrics)|set(self.keys))-known)
        groups=dict(GROUPS)
        if extras:groups['Alte valori / metadate']=[(key,key,'') for key in extras]
        dialog=MeasurementChooser(self.keys,self,groups=groups,title='Randuri afisate in tabel')
        if dialog.exec()==Q.QDialog.Accepted:self.keys=dialog.selected_keys();self.custom.setChecked(True)

    def apply_values(self):
        s=self.studio;s.table_preferences=TablePreferences(self.hide_na.isChecked(),self.keys.copy() if self.custom.isChecked() else None)
        previous=s.refreshing;s.refreshing=True
        try:
            for key,box in self.fonts.items():getattr(s,key).setValue(box.value())
        finally:s.refreshing=previous
        s.apply_table_preferences();s.schedule()
