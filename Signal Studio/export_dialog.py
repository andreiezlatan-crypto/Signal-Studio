"""Export controls for image/vector output."""
from dataclasses import asdict
from PySide6 import QtWidgets as Q, QtGui
from localization import LocalizedComboBox
from export_settings import ExportSettings

BACKGROUNDS={"Alb":"white","Negru":"black","Ca pe ecran":"screen",
             "Transparent (text inchis)":"transparent","Transparent (text deschis)":"transparent_dark"}
FORMATS={"PNG":"png","JPEG":"jpg","SVG":"svg","PDF":"pdf"}


class ExportDialog(Q.QDialog):
    def __init__(self,settings,parent=None,screen_size=(1280,720)):
        super().__init__(parent)
        self.setWindowTitle("Setari export");self.resize(640,760)
        self.changing=False
        outer=Q.QVBoxLayout(self)
        scroll=Q.QScrollArea();scroll.setWidgetResizable(True);outer.addWidget(scroll,1)
        content=Q.QWidget();body=Q.QVBoxLayout(content);scroll.setWidget(content)
        form=Q.QFormLayout();form.setRowWrapPolicy(Q.QFormLayout.WrapLongRows);body.addLayout(form)
        def combo(label,items,current):
            box=LocalizedComboBox();box.addItems(list(items))
            for name,value in items.items():
                if value==current:box.setCurrentText(name)
            form.addRow(label,box);return box
        self.format=combo("Format",FORMATS,settings.format)
        self.background=combo("Fundal export",BACKGROUNDS,settings.background)
        self.sizes={"HD — 1280 x 720":(1280,720),"Full HD — 1920 x 1080":(1920,1080),
                    "4K — 3840 x 2160":(3840,2160),"Dimensiunea graficului pe ecran":screen_size,
                    "Personalizat":None}
        self.preset=LocalizedComboBox();self.preset.addItems(self.sizes)
        self.preset.setCurrentText(next((name for name,size in self.sizes.items()
                                        if size==(settings.width,settings.height)),"Personalizat"))
        form.addRow("Dimensiuni",self.preset)
        def spin(label,value,minimum,maximum,suffix=""):
            box=Q.QSpinBox();box.setRange(minimum,maximum);box.setValue(value)
            box.setSuffix(suffix);form.addRow(label,box);return box
        self.width=spin("Latime",settings.width,320,8192," px")
        self.height=spin("Inaltime",settings.height,240,8192," px")
        self.dpi=spin("Rezolutie / densitate",settings.dpi,72,600," DPI")
        self.quality=spin("Calitate JPEG",settings.jpeg_quality,1,100," %")
        self.font_scale=spin("Scara fonturilor in export",settings.font_scale,25,300," %")
        group=Q.QGroupBox("Include in export");g=Q.QGridLayout(group);body.addWidget(group)
        self.include={}
        for i,(key,label) in enumerate((("legend","Legenda CH"),("markers","Markere"),
                       ("regions","Zone evidentiate"),("mask","Masca si indicatori"),("grid","Grila"))):
            check=Q.QCheckBox(label);check.setChecked(getattr(settings,key))
            g.addWidget(check,i//2,i%2);self.include[key]=check
        panels=Q.QGroupBox('Panouri in afara graficului');pf=Q.QFormLayout(panels);body.addWidget(panels)
        self.panels={}
        for key,label in (('legend_outside','Legenda canalelor in dreapta'),
                          ('measurements_table','Tabel caracteristici in dreapta (canalul selectat)'),
                          ('markers_table','Tabel markeri X / Y dedesubt')):
            check=Q.QCheckBox(label);check.setChecked(getattr(settings,key));pf.addRow(check);self.panels[key]=check
        self.measurement_detail=LocalizedComboBox();self.measurement_detail.addItem('Valori esentiale','essential')
        self.measurement_detail.addItem('Valori detaliate','detailed')
        self.measurement_detail.setCurrentIndex(self.measurement_detail.findData(settings.measurement_detail));pf.addRow('Caracteristici',self.measurement_detail)
        self.report_preset=Q.QPushButton('Raport curat: grafic + legenda externa + tabele')
        self.report_preset.clicked.connect(self.apply_report_preset);pf.addRow(self.report_preset)
        panel_note=Q.QLabel('Tabelul din dreapta foloseste masuratorile originale ale canalului selectat. Tabelul markerilor foloseste coordonatele axelor exportate (inclusiv referinta zero). Dimensiunile alese includ graficul si toate panourile.')
        panel_note.setWordWrap(True);pf.addRow(panel_note)
        self.info=Q.QLabel();self.info.setWordWrap(True);body.addWidget(self.info)
        explanation=Q.QLabel(
            "Latimea si inaltimea stabilesc numarul de pixeli. DPI-ul stabileste dimensiunea fizica la tiparire. "
            "SVG/PDF pastreaza axele si trasele vectoriale; densitatea eye ramane imagine. "
            "Setarile de aici nu modifica fundalul graficului de pe ecran.")
        explanation.setWordWrap(True);body.addWidget(explanation)
        buttons=Q.QDialogButtonBox(Q.QDialogButtonBox.Ok|Q.QDialogButtonBox.Cancel|Q.QDialogButtonBox.Help)
        buttons.button(Q.QDialogButtonBox.Help).setText("Ajutor")
        buttons.helpRequested.connect(lambda:parent.show_help(topic="Export: fiecare setare") if parent else None)
        self.help_shortcut=QtGui.QShortcut(QtGui.QKeySequence("F1"),self)
        self.help_shortcut.activated.connect(buttons.helpRequested.emit)
        buttons.button(Q.QDialogButtonBox.Ok).setText("Alege fisierul...")
        buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);outer.addWidget(buttons)
        self.preset.currentTextChanged.connect(self.apply_size)
        for box in (self.width,self.height):
            box.valueChanged.connect(self.custom_size)
        for box in (self.width,self.height,self.dpi):
            box.valueChanged.connect(self.update_info)
        self.format.currentTextChanged.connect(self.update_info)
        self.background.currentTextChanged.connect(self.update_info)
        self.update_info()

    def apply_report_preset(self):
        for check in self.panels.values():check.setChecked(True)
        self.include['legend'].setChecked(True)
        if self.width.value()<1280 or self.height.value()<720:
            self.preset.setCurrentText('Full HD — 1920 x 1080')

    def apply_size(self,name):
        size=self.sizes[name]
        if size:
            self.changing=True
            self.width.setValue(size[0]);self.height.setValue(size[1])
            self.changing=False
        self.update_info()

    def custom_size(self,*_):
        if not self.changing:self.preset.setCurrentText("Personalizat")

    def update_info(self,*_):
        self.quality.setEnabled(self.format.currentText()=="JPEG")
        w,h,dpi=self.width.value(),self.height.value(),self.dpi.value()
        self.info.setText(f"{w:,} x {h:,} px • {w/dpi*2.54:.2f} x {h/dpi*2.54:.2f} cm • "
                          f"buffer imagine aproximativ {w*h*4/1024**2:.1f} MB.\n"
                          "JPEG necesita un fundal opac." if self.format.currentText()=="JPEG" else
                          f"{w:,} x {h:,} px • {w/dpi*2.54:.2f} x {h/dpi*2.54:.2f} cm • "
                          f"buffer imagine aproximativ {w*h*4/1024**2:.1f} MB.")

    def values(self):
        return ExportSettings(format=FORMATS[self.format.currentText()],
            background=BACKGROUNDS[self.background.currentText()],width=self.width.value(),height=self.height.value(),
            dpi=self.dpi.value(),jpeg_quality=self.quality.value(),font_scale=self.font_scale.value(),
            measurement_detail=self.measurement_detail.currentData(),
            **{key:box.isChecked() for key,box in self.panels.items()},
            **{key:box.isChecked() for key,box in self.include.items()})

    def accept(self):
        try:self.values().validate()
        except ValueError as exc:
            Q.QMessageBox.warning(self,"Setari export",str(exc));return
        super().accept()
