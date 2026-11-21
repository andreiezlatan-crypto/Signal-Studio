"""Export controls for image/vector output."""
from dataclasses import asdict,replace
from PySide6 import QtWidgets as Q, QtGui,QtCore
from .localization import LocalizedComboBox
from .export_settings import ExportSettings
from .export_typography import LEGEND_FIELDS
from .export_report import EYE, WAVE
from .export_field_chooser import MeasurementChooser

BACKGROUNDS={"Alb":"white","Negru":"black","Ca pe ecran":"screen",
             "Transparent (text inchis)":"transparent","Transparent (text deschis)":"transparent_dark"}
FORMATS={"PNG":"png","JPEG":"jpg","SVG":"svg","PDF":"pdf"}


class ExportDialog(Q.QDialog):
    def __init__(self,settings,parent=None,screen_size=(1280,720),report=None):
        super().__init__(parent)
        self.setWindowTitle("Setari export");self.resize(640,760)
        self.changing=False
        self._legacy_axis_font_px=settings.axis_font_px
        self.report=report if report is not None else parent.export_report_context() if hasattr(parent,'export_report_context') else None
        self.measurement_keys=list(settings.measurement_keys) if settings.measurement_keys is not None else list(dict.fromkeys(key for key,_ in EYE+WAVE))
        self._measurement_keys_explicit=settings.measurement_keys is not None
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
        from .plot_presentation import PresentationControls,FIELDS
        self.presentation=PresentationControls(self);self.presentation.set_values({key:getattr(settings,key) for key in FIELDS})
        body.addWidget(self.presentation)
        fonts=Q.QGroupBox('Fonturi separate in imagine (px; 0 = automat)');ff=Q.QFormLayout(fonts);body.addWidget(fonts)
        self.fonts={}
        for key,label in [('x_font_px','Font axa X'),('y_font_px','Font axa Y'),('title_font_px','Font titlu'),('legend_font_px','Font legenda'),
                          ('marker_font_px','Font markeri'),('table_font_px','Font tabele')]:
            box=Q.QSpinBox();box.setRange(0,96);box.setSpecialValueText('Automat')
            box.setValue((getattr(settings,key) or settings.axis_font_px) if key in ('x_font_px','y_font_px') else getattr(settings,key));ff.addRow(label,box);self.fonts[key]=box
        font_presets=Q.QHBoxLayout();ff.addRow(font_presets)
        for label,preset in [('Automat','auto'),('Text mare','readable'),('Publicatie 4K','print')]:
            button=Q.QPushButton(label);font_presets.addWidget(button);button.clicked.connect(lambda _,p=preset:self.font_preset(p))
        hint=Q.QLabel('Fonturile in px au marimea finala, independent de DPI. Scara procentuala se aplica fonturilor automate.');hint.setWordWrap(True);ff.addRow(hint)
        group=Q.QGroupBox("Include in export");g=Q.QGridLayout(group);body.addWidget(group)
        self.include={}
        for i,(key,label) in enumerate((("markers","Markere"),
                       ("regions","Zone evidentiate"),("mask","Masca si indicatori"),("grid","Grila"))):
            check=Q.QCheckBox(label);check.setChecked(getattr(settings,key))
            g.addWidget(check,i//2,i%2);self.include[key]=check
        self.include['legend']=self.presentation.checks['legend']
        panels=Q.QGroupBox('Panouri in afara graficului');pf=Q.QFormLayout(panels);body.addWidget(panels)
        self.panels={}
        for key,label in (('legend_outside','Legenda canalelor in dreapta'),
                          ('measurements_table','Tabel caracteristici in dreapta (canalul selectat)'),
                          ('markers_table','Tabel markeri X / Y dedesubt')):
            check=Q.QCheckBox(label);check.setChecked(getattr(settings,key));pf.addRow(check);self.panels[key]=check
        self.measurement_detail=LocalizedComboBox();self.measurement_detail.addItem('Valori esentiale','essential')
        self.measurement_detail.addItem('Valori detaliate','detailed')
        self.measurement_detail.addItem('Aleg eu caracteristicile','custom')
        self.measurement_detail.setCurrentIndex(self.measurement_detail.findData(settings.measurement_detail));pf.addRow('Caracteristici',self.measurement_detail)
        self.choose_measurements=Q.QPushButton('Alege caracteristici...');self.choose_measurements.clicked.connect(self.choose_fields);pf.addRow(self.choose_measurements)
        self.choose_measurements.setEnabled(self.measurement_detail.currentData()=='custom')
        self.measurement_detail.currentIndexChanged.connect(lambda:self.choose_measurements.setEnabled(self.measurement_detail.currentData()=='custom'))
        self.hide_unavailable=Q.QCheckBox('Ascunde valorile N/A');self.hide_unavailable.setChecked(settings.hide_unavailable);pf.addRow(self.hide_unavailable)
        self.sidebar=Q.QSpinBox();self.sidebar.setRange(22,50);self.sidebar.setSuffix(' %');self.sidebar.setValue(settings.sidebar_percent);pf.addRow('Latime panou dreapta',self.sidebar)
        self.report_preset=Q.QPushButton('Raport curat: grafic + legenda externa + tabele')
        self.report_preset.clicked.connect(self.apply_report_preset);pf.addRow(self.report_preset)
        panel_note=Q.QLabel('Tabelul din dreapta foloseste masuratorile originale ale canalului selectat. Tabelul markerilor foloseste coordonatele axelor exportate (inclusiv referinta zero). Dimensiunile alese includ graficul si toate panourile.')
        panel_note.setWordWrap(True);pf.addRow(panel_note)
        self.legend_options=Q.QGroupBox('Personalizeaza textul legendei');self.legend_options.setCheckable(True)
        self.legend_options.setChecked(settings.legend_fields is not None);lg=Q.QGridLayout(self.legend_options);body.addWidget(self.legend_options)
        self.legend_fields={}
        for i,(key,label) in enumerate(LEGEND_FIELDS):
            box=Q.QCheckBox(label);box.setChecked(settings.legend_fields is None or key in settings.legend_fields)
            lg.addWidget(box,i//2,i%2);self.legend_fields[key]=box
        self.channel_options=Q.QGroupBox('Alege canalele din legenda');self.channel_options.setCheckable(True)
        self.channel_options.setChecked(settings.legend_channel_ids is not None);cg=Q.QVBoxLayout(self.channel_options);body.addWidget(self.channel_options)
        self.channel_checks={}
        for channel in (self.report or {}).get('channels',[]):
            box=Q.QCheckBox(f"CH{channel['channel']} — {channel['name']}")
            box.setChecked(settings.legend_channel_ids is None or channel['channel'] in settings.legend_channel_ids)
            cg.addWidget(box);self.channel_checks[channel['channel']]=box
        if not self.channel_checks:self.channel_options.setEnabled(False)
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
        self.preview_button=buttons.addButton('Previzualizare',Q.QDialogButtonBox.ActionRole)
        self.preview_button.clicked.connect(self.preview)
        self.preview_button.setEnabled(hasattr(parent,'figure'))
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

    def choose_fields(self):
        dialog=MeasurementChooser(self.measurement_keys,self)
        if dialog.exec()==Q.QDialog.Accepted:
            self.measurement_keys=dialog.selected_keys();self._measurement_keys_explicit=True

    def font_preset(self,preset):
        self.font_scale.setValue(100)
        self._legacy_axis_font_px=0
        values={'auto':(0,0,0,0,0,0),'readable':(22,22,28,20,18,18),'print':(28,28,36,26,24,24)}[preset]
        for box,value in zip(self.fonts.values(),values):box.setValue(value)
        if preset!='auto':
            self.width.setValue(2560 if preset=='readable' else 3840);self.height.setValue(1440 if preset=='readable' else 2160)

    def preview(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from .export_settings import export_figure
        try:
            settings=replace(self.values(),format='png');settings.validate()
            parent=self.parentWidget()
            if hasattr(parent,'prepare_export'):parent.prepare_export()
            elif parent.render_timer.isActive():parent.render_timer.stop();parent.render()
            with TemporaryDirectory(prefix='signal-studio-preview-') as folder:
                path=Path(folder)/'preview.png';export_figure(parent.figure,path,settings,report=parent.export_report_context())
                pixmap=QtGui.QPixmap(str(path))
            from .export_preview import ExportPreview
            ExportPreview(pixmap,settings,self).exec()
        except Exception as exc:Q.QMessageBox.warning(self,'Export',str(exc))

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
        fonts={key:box.value() for key,box in self.fonts.items()}
        legacy=self._legacy_axis_font_px
        # Keep old sessions round-trippable while exposing independent controls.
        if legacy and (fonts['x_font_px']==0 or fonts['y_font_px']==0):
            legacy=0
        elif legacy:
            for key in ('x_font_px','y_font_px'):
                if fonts[key]==legacy:fonts[key]=0
        return ExportSettings(format=FORMATS[self.format.currentText()],
            background=BACKGROUNDS[self.background.currentText()],width=self.width.value(),height=self.height.value(),
            dpi=self.dpi.value(),jpeg_quality=self.quality.value(),font_scale=self.font_scale.value(),
            measurement_detail=self.measurement_detail.currentData(),
            measurement_keys=self.measurement_keys.copy() if self._measurement_keys_explicit or self.measurement_detail.currentData()=='custom' else None,
            hide_unavailable=self.hide_unavailable.isChecked(),
            legend_fields=[key for key,box in self.legend_fields.items() if box.isChecked()] if self.legend_options.isChecked() else None,
            legend_channel_ids=[key for key,box in self.channel_checks.items() if box.isChecked()] if self.channel_options.isChecked() else None,
            sidebar_percent=self.sidebar.value(),axis_font_px=legacy,**fonts,
            **{key:value for key,value in self.presentation.values().items() if key!='legend'},
            **{key:box.isChecked() for key,box in self.panels.items()},
            **{key:box.isChecked() for key,box in self.include.items()})

    def accept(self):
        try:self.values().validate()
        except ValueError as exc:
            Q.QMessageBox.warning(self,"Setari export",str(exc));return
        super().accept()
