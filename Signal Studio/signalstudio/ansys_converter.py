"""Qt converter tab, using the same standalone conversion engine as analysis."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import csv
import queue
import re
from PySide6 import QtCore, QtWidgets as Q
from .localization import LocalizedComboBox
from .convert_eye_csv_for_ansys import convert, analyze_source, detect_delimiter, open_text, _kind, TIME_UNITS, VOLT_UNITS
from .studio_theme import icon
from .design_system import WorkflowHeader

PROFILES={"auto":("Automat",()),"pcie":("PCIe",(r"\b(?:vdiff|diff|differential|pcie)\b",)),
          "ddr":("DDR / RAM",(r"\b(?:dq\d*|dqs\d*|ddr\d*|dram)\b",)),
          "ethernet":("Ethernet",(r"\b(?:mdi\d*|ethernet|eth|diff|differential)\b",)),
          "usb":("USB",(r"\b(?:usb|vdiff|diff|differential)\b",)),"manual":("Manual",())}
FORMATS={"Automat":"auto","Eye-grid":"eye","Tabel":"table","Matrice":"matrix"}
SEPARATORS={"Automat":"auto","Virgula":",","Punct si virgula":";","TAB":"\t","Bara |":"|"}
LIMITS={"Complet":None,"Max. 20.000":20000,"Max. 50.000":50000,"Max. 100.000":100000,
        "Max. 150.000":150000,"Personalizat":"custom"}


def suggest_channel(headers,profile):
    generic=[i for i,h in enumerate(headers) if _kind(h)=="voltage" or "aeyeprobe(" in h.casefold()]
    if len(generic)==1:return generic[0]
    matches=[i for i,h in enumerate(headers) if _kind(h) not in ("time","population") and
             any(re.search(pattern,h.replace("_"," "),re.I) for pattern in PROFILES[profile][1])]
    return matches[0] if len(matches)==1 else None


def convert_file(source,destination,options,skip_zero=True,limit=None):
    """The engine validates signed values and writes atomically."""
    return convert(Path(source),Path(destination),skip_zero=skip_zero,max_eye_points=limit,**options)


class AnsysConverter(Q.QWidget):
    open_in_analysis=QtCore.Signal(str)
    request_active_source=QtCore.Signal()
    def __init__(self,parent=None):
        super().__init__(parent)
        self.jobs=ThreadPoolExecutor(max_workers=1,thread_name_prefix="ansys-converter")
        self.results=queue.Queue();self.revision=0;self.stats=None;self.output_path=None;self.busy=False
        self.pending_count=None;self.inspecting=False
        layout=Q.QVBoxLayout(self);layout.setContentsMargins(16,12,16,12)
        layout.setSpacing(14)
        layout.addWidget(WorkflowHeader('Convertor CSV pentru Ansys',
            '01  Alege sursa     ·     02  Verifică unitățile și canalul     ·     03  Convertește', 'ansys'))
        split=Q.QSplitter();layout.addWidget(split,1)
        scroll=Q.QScrollArea();scroll.setWidgetResizable(True);split.addWidget(scroll)
        settings=Q.QWidget();scroll.setWidget(settings);form=Q.QVBoxLayout(settings)
        self.settings=settings
        profiles=Q.QGroupBox("Preset semnal");pl=Q.QGridLayout(profiles);form.addWidget(profiles)
        self.profile=Q.QButtonGroup(self);self.profile_buttons={}
        for i,(key,(label,_)) in enumerate(PROFILES.items()):
            button=Q.QRadioButton(label);self.profile.addButton(button);self.profile_buttons[key]=button
            pl.addWidget(button,i//3,i%3);button.toggled.connect(lambda checked,k=key:self.apply_profile(k) if checked else None)
        self.profile_buttons["auto"].setChecked(True)
        files=Q.QFormLayout();form.addLayout(files)
        self.source=Q.QLineEdit();self.source.setPlaceholderText("Fisierul CSV original")
        self.source_kind=None
        self.source.textChanged.connect(lambda _:setattr(self,"source_kind",None))
        self.destination=Q.QLineEdit();self.destination.setPlaceholderText("Fisierul rezultat pentru Ansys")
        self.source.textChanged.connect(self.source.setToolTip);self.destination.textChanged.connect(self.destination.setToolTip)
        for label,entry,callback in (("Sursa CSV",self.source,self.pick_source),("Destinatie CSV",self.destination,self.pick_destination)):
            row=Q.QWidget();r=Q.QHBoxLayout(row);r.setContentsMargins(0,0,0,0);r.addWidget(entry,1)
            b=Q.QPushButton("Alege");b.setIcon(icon("open"));b.clicked.connect(callback);r.addWidget(b);files.addRow(label,row)
        active=Q.QPushButton("Foloseste sursa graficului activ");active.setIcon(icon("signal"))
        active.clicked.connect(self.request_active_source.emit);form.addWidget(active)
        self.channel=LocalizedComboBox();self.channel.setEditable(True);self.channel.addItem("Automat","")
        files.addRow("Canal / coloana tensiune",self.channel)
        self.limit=LocalizedComboBox();self.limit.addItems(LIMITS);files.addRow("Marime export",self.limit)
        self.custom_limit=Q.QSpinBox();self.custom_limit.setRange(1,2_000_000_000);self.custom_limit.setValue(100000)
        self.custom_limit.setEnabled(False);files.addRow("Limita personalizata",self.custom_limit)
        self.skip_zero=Q.QCheckBox("Omite celulele cu populatie zero");self.skip_zero.setChecked(True);form.addWidget(self.skip_zero)
        self.count_label=Q.QLabel("Numarul de puncte se calculeaza automat dupa alegerea sursei.")
        self.count_label.setWordWrap(True);form.addWidget(self.count_label)
        advanced=Q.QPushButton("Setari manuale");advanced.setCheckable(True);advanced.setIcon(icon("settings"));form.addWidget(advanced)
        self.advanced=Q.QGroupBox("Format, coloane si unitati sursa");af=Q.QFormLayout(self.advanced);form.addWidget(self.advanced)
        def combo(label,items):
            box=LocalizedComboBox();box.addItems(list(items));af.addRow(label,box);return box
        self.format=combo("Structura",FORMATS);self.separator=combo("Separator",SEPARATORS)
        self.decimal=combo("Separator zecimal",["auto",".",","])
        self.time_unit=combo("Unitate timp sursa",["auto",*TIME_UNITS]);self.volt_unit=combo("Unitate tensiune sursa",["auto",*VOLT_UNITS])
        self.time_column=Q.QLineEdit();af.addRow("Coloana timp (gol = auto)",self.time_column)
        self.population_column=Q.QLineEdit();self.population_column.setPlaceholderText("auto / none / numar / antet")
        af.addRow("Coloana populatie",self.population_column)
        for attr,label in (("time_scale","Multiplicator timp"),("volt_scale","Multiplicator tensiune")):
            box=Q.QDoubleSpinBox();box.setDecimals(12);box.setRange(1e-12,1e12);box.setValue(1);box.setKeyboardTracking(False)
            setattr(self,attr,box);af.addRow(label,box)
        self.advanced.hide();advanced.toggled.connect(self.advanced.setVisible);self.advanced_button=advanced
        explain=Q.QLabel("Reducerea se aplica numai eye-grid-urilor cu populatie reala; vecinii se grupeaza prin insumare. "
            "Limita este maxima, iar numarul exact apare dupa conversie. Sursa originala ramane intacta; zoomul si decalajele graficului nu sunt aplicate.")
        explain.setWordWrap(True);explain.setObjectName("muted");form.addWidget(explain);form.addStretch()
        right=Q.QWidget();rl=Q.QVBoxLayout(right);split.addWidget(right);split.setSizes([550,650])
        preview_title=Q.QLabel('PREVIZUALIZARE SURSĂ');preview_title.setObjectName('sectionTitle');rl.addWidget(preview_title)
        self.preview=Q.QPlainTextEdit();self.preview.setReadOnly(True);self.preview.setPlaceholderText('Alege un fișier pentru a verifica structura și primele rânduri.');rl.addWidget(self.preview,1)
        self.status=Q.QLabel("Pregatit.");self.status.setWordWrap(True);rl.addWidget(self.status)
        self.progress=Q.QProgressBar();self.progress.setRange(0,1);self.progress.setValue(0);rl.addWidget(self.progress)
        row=Q.QHBoxLayout();rl.addLayout(row)
        self.convert_button=Q.QPushButton("Converteste pentru Ansys");self.convert_button.setProperty("primary",True)
        self.convert_button.setIcon(icon("export"));self.convert_button.clicked.connect(self.start_conversion);row.addWidget(self.convert_button)
        self.open_button=Q.QPushButton("Deschide rezultatul in analiza");self.open_button.setEnabled(False)
        self.open_button.clicked.connect(lambda:self.open_in_analysis.emit(str(self.output_path)));row.addWidget(self.open_button)
        self.debounce=QtCore.QTimer(self);self.debounce.setSingleShot(True);self.debounce.timeout.connect(self.launch_count)
        self.poll_timer=QtCore.QTimer(self);self.poll_timer.timeout.connect(self.poll);self.poll_timer.start(80)
        self.source.editingFinished.connect(self.inspect_source)
        for box in (self.format,self.separator,self.decimal,self.time_unit,self.volt_unit,self.channel):box.currentTextChanged.connect(self.schedule_count)
        self.separator.currentTextChanged.connect(lambda _:self.inspect_source(force=True))
        for box in (self.time_column,self.population_column):box.editingFinished.connect(self.schedule_count)
        for box in (self.time_scale,self.volt_scale):box.valueChanged.connect(self.schedule_count)
        self.skip_zero.toggled.connect(self.schedule_count)
        self.limit.currentTextChanged.connect(self.update_limit);self.custom_limit.valueChanged.connect(self.update_count_label)

    def current_profile(self):
        return next((key for key,b in self.profile_buttons.items() if b.isChecked()),"auto")

    def apply_profile(self,key):
        if self.inspecting or not hasattr(self,"advanced_button"):return
        if key=="manual":self.advanced_button.setChecked(True);return
        self.inspecting=True
        for box in (self.format,self.separator,self.decimal,self.time_unit,self.volt_unit):box.setCurrentIndex(0)
        self.time_scale.setValue(1);self.volt_scale.setValue(1);self.time_column.clear();self.population_column.clear()
        self.skip_zero.setChecked(True);self.inspecting=False
        self.inspect_source(force=True)

    def pick_source(self):
        path,_=Q.QFileDialog.getOpenFileName(self,"Sursa CSV","","Date (*.csv *.tsv *.txt);;Toate (*)")
        if path:self.set_source(path)

    def set_source(self,path,options=None):
        self.source.setText(str(path));self.source_kind=(options or {}).get("kind");self.inspect_source()
        if options:
            for attr,key in (("time_unit","time_unit"),("volt_unit","volt_unit"),("decimal","decimal")):
                getattr(self,attr).setCurrentText(options.get(key,"auto"))
            for attr in ("time_column","population_column"):
                getattr(self,attr).setText(str(options.get(attr) or ""))
            for attr in ("time_scale","volt_scale"):getattr(self,attr).setValue(options.get(attr,1.))
            for box,mapping,key in ((self.format,FORMATS,"input_format"),(self.separator,SEPARATORS,"delimiter")):
                value=options.get(key,"auto");box.setCurrentText(next((label for label,v in mapping.items() if v==value),next(iter(mapping))))
            value=str(options.get("voltage_column") or "")
            index=self.channel.findData(value)
            if index>=0:self.channel.setCurrentIndex(index)
            elif value:self.channel.setEditText(value)
            self.schedule_count()

    def inspect_source(self,force=False):
        if self.busy or self.inspecting:return
        path=Path(self.source.text().strip())
        if not path.is_file():return
        stat=path.stat();key=(str(path.resolve()),stat.st_mtime_ns,stat.st_size,self.separator.currentText(),self.current_profile())
        if not force and key==getattr(self,"inspected_key",None):return
        self.inspecting=True
        try:
            sep=SEPARATORS[self.separator.currentText()]
            if sep=="auto":sep=detect_delimiter(path)
            headers=[]
            with open_text(path) as f:
                lines=[line[:1000] for _,line in zip(range(12),f)]
            self.preview.setPlainText("".join(lines))
            with open_text(path) as f:
                for _,row in zip(range(80),csv.reader(f,delimiter=sep)):
                    if row and "time" in [_kind(h) for h in row]:headers=row;break
            self.channel.clear();self.channel.addItem("Automat","")
            for i,h in enumerate(headers):
                if _kind(h) not in ("time","population") and h.strip():self.channel.addItem(f"{i+1}. {h}",str(i+1))
            suggestion=suggest_channel(headers,self.current_profile())
            if suggestion is not None:self.channel.setCurrentIndex(max(0,self.channel.findData(str(suggestion+1))))
            self.update_destination()
            self.inspected_key=key
        except Exception as exc:self.status.setText(str(exc))
        finally:self.inspecting=False
        self.schedule_count()

    def chosen_limit(self):
        value=LIMITS[self.limit.currentText()]
        return self.custom_limit.value() if value=="custom" else value

    def update_destination(self):
        src=Path(self.source.text().strip());limit=self.chosen_limit()
        suffix=f"_ansys_fast_{limit}.csv" if limit else "_ansys_import.csv"
        self.destination.setText(str(src.with_name(src.stem+suffix)))

    def update_limit(self,*_):
        self.custom_limit.setEnabled(LIMITS[self.limit.currentText()]=="custom")
        if self.source.text().strip():self.update_destination()
        self.update_count_label()

    def update_count_label(self,*_):
        if LIMITS[self.limit.currentText()]=="custom" and self.source.text().strip():self.update_destination()
        if self.stats:
            limit=self.chosen_limit();count=min(self.stats["eligible"],limit) if limit else self.stats["eligible"]
            self.count_label.setText(f"Sursa: {self.stats['points']:,} puncte | nenule: {self.stats['nonzero']:,}\n"
                                     f"Export: {'cel mult ' if limit else ''}{count:,} puncte. Numarul exact apare la final.")

    def options(self):
        text=self.channel.currentText();index=self.channel.currentIndex()
        column=self.channel.itemData(index) if index>=0 and text==self.channel.itemText(index) else text.strip()
        return dict(input_format=FORMATS[self.format.currentText()],delimiter=SEPARATORS[self.separator.currentText()],
                    decimal=self.decimal.currentText(),time_unit=self.time_unit.currentText(),volt_unit=self.volt_unit.currentText(),
                    time_column=self.time_column.text().strip() or None,voltage_column=column or None,
                    population_column=self.population_column.text().strip() or None,
                    time_scale=self.time_scale.value(),volt_scale=self.volt_scale.value())

    def pick_destination(self):
        path,_=Q.QFileDialog.getSaveFileName(self,"CSV pentru Ansys",self.destination.text(),"CSV (*.csv)")
        if path:self.destination.setText(path)

    def schedule_count(self,*_):
        if self.inspecting or self.busy:return
        self.revision+=1;self.stats=None;self.open_button.setEnabled(False)
        if not self.source.text().strip():
            self.count_label.setText("Alege un fisier pentru numararea punctelor.");return
        self.count_label.setText("Se recalculeaza numarul de puncte...")
        self.debounce.start(400)

    def launch_count(self):
        path=Path(self.source.text().strip())
        if not path.is_file():return
        revision=self.revision;options=self.options();skip=self.skip_zero.isChecked()
        if self.pending_count:self.pending_count.cancel()
        def work():
            if revision!=self.revision:return
            try:self.results.put(("count",revision,analyze_source(path,skip_zero=skip,**options),None))
            except Exception as exc:self.results.put(("count",revision,None,str(exc)))
        self.pending_count=self.jobs.submit(work)

    def start_conversion(self):
        if self.busy:return
        src=Path(self.source.text().strip());dst=Path(self.destination.text().strip())
        if not src.is_file() or not self.destination.text().strip():
            self.status.setText("Alege sursa si destinatia CSV.");return
        if src.resolve()==dst.resolve():self.status.setText("Sursa si destinatia trebuie sa fie diferite.");return
        if dst.exists() and Q.QMessageBox.question(self,"Inlocuire CSV","Fisierul rezultat exista. Il inlocuiesti?")!=Q.QMessageBox.Yes:return
        options=self.options();limit=self.chosen_limit();skip=self.skip_zero.isChecked()
        self.busy=True;self.debounce.stop();self.revision+=1;self.settings.setEnabled(False)
        self.convert_button.setEnabled(False);self.open_button.setEnabled(False)
        self.progress.setRange(0,0);self.status.setText("Se converteste in fundal...")
        def work():
            try:self.results.put(("conversion",0,(dst,convert_file(src,dst,options,skip,limit)),None))
            except Exception as exc:self.results.put(("conversion",0,None,str(exc)))
        self.jobs.submit(work)

    def poll(self):
        try:
            while True:
                kind,revision,result,error=self.results.get_nowait()
                if kind=="count":
                    if revision!=self.revision:continue
                    self.stats=result
                    if error:self.count_label.setText("Verifica setarile: "+error)
                    else:self.update_count_label()
                else:
                    self.busy=False;self.settings.setEnabled(True);self.convert_button.setEnabled(True)
                    self.progress.setRange(0,1);self.progress.setValue(0 if error else 1)
                    if error:self.status.setText("Conversie esuata: "+error)
                    else:
                        self.output_path,rows=result;self.status.setText(f"Gata: {rows:,} puncte exportate.\n{self.output_path}")
                        self.open_button.setEnabled(True)
        except queue.Empty:pass

    def shutdown(self):
        self.debounce.stop();self.poll_timer.stop();self.jobs.shutdown(wait=False,cancel_futures=True)

    def settings_payload(self):
        return dict(profile=self.current_profile(),source=self.source.text(),destination=self.destination.text(),
                    options=self.options(),limit=self.limit.currentText(),custom_limit=self.custom_limit.value(),
                    skip_zero=self.skip_zero.isChecked(),source_kind=self.source_kind)

    def restore_settings(self,state):
        if not state:return
        self.profile_buttons.get(state.get("profile"),self.profile_buttons["auto"]).setChecked(True)
        self.set_source(state.get("source",""),dict(state.get("options",{}),kind=state.get("source_kind")))
        self.limit.setCurrentText(state.get("limit","Complet"));self.custom_limit.setValue(state.get("custom_limit",100000))
        self.skip_zero.setChecked(state.get("skip_zero",True));self.destination.setText(state.get("destination",""))
        self.schedule_count()
