"""Dedicated Qt tab for generating Population from a raw time/voltage CSV."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import queue
from PySide6 import QtCore, QtWidgets as Q
from .localization import LocalizedComboBox
from .ansys_converter import AnsysConverter
from .eye_population import create_population, parse_ui_duration
from .studio_theme import icon


class PopulationSourceEditor(AnsysConverter):
    def schedule_count(self,*_):
        owner=self.parentWidget()
        if owner is not None and hasattr(owner,"invalidate"):owner.invalidate()

    def launch_count(self):
        pass

    def update_destination(self):
        path=self.source.text().strip()
        if path:self.destination.setText(str(Path(path).with_name(Path(path).stem+"_eye_population.csv")))


class PopulationTab(Q.QWidget):
    request_active_source=QtCore.Signal()
    open_in_analysis=QtCore.Signal(str,float)

    def __init__(self,parent=None):
        super().__init__(parent)
        self.jobs=ThreadPoolExecutor(max_workers=1,thread_name_prefix="eye-population")
        self.results=queue.Queue();self.busy=False;self.last_result=None
        layout=Q.QVBoxLayout(self);layout.setContentsMargins(16,12,16,12)
        title=Q.QLabel("Creare Population din waveform");title.setObjectName("brandTitle");layout.addWidget(title)
        intro=Q.QLabel("Timp + tensiune → pliere pe UI → numarare in celule → Time_s, Voltage_V, Population")
        intro.setWordWrap(True);intro.setObjectName("muted");layout.addWidget(intro)
        # Reuse the source/column/unit editor, not the legacy conversion operation.
        self.editor=PopulationSourceEditor(self);self.editor.poll_timer.stop();self.editor.debounce.stop()
        self.editor.convert_button.hide();self.editor.open_button.hide()
        self.editor.limit.setCurrentText("Complet");self.editor.limit.hide();self.editor.custom_limit.hide()
        self.editor.population_column.hide()
        self.editor.skip_zero.hide();self.editor.count_label.hide()
        for label in self.editor.findChildren(Q.QLabel):
            if label.text() in ("Convertor CSV pentru Ansys","Marime export","Limita personalizata","Coloana populatie") or label.text().startswith(("1. Alege sursa","Reducerea se aplica")):
                label.hide()
        self.editor.request_active_source.connect(self.request_active_source.emit)
        # Counting a large waveform with the generic converter would materialize CSV rows.
        self.editor.source.textChanged.connect(self.source_changed)
        split=Q.QSplitter();layout.addWidget(split,1)
        source_settings=self.editor.settings
        original_scroll=source_settings.parentWidget().parentWidget()
        if isinstance(original_scroll,Q.QScrollArea):original_scroll.takeWidget()
        source_scroll=Q.QScrollArea();source_scroll.setWidgetResizable(True);source_scroll.setWidget(source_settings)
        self.editor.hide()
        split.addWidget(source_scroll)
        right_host=Q.QWidget();right_layout=Q.QVBoxLayout(right_host);right_layout.setContentsMargins(0,0,0,0)
        right=Q.QWidget();rl=Q.QVBoxLayout(right)
        right_scroll=Q.QScrollArea();right_scroll.setWidgetResizable(True);right_scroll.setWidget(right)
        right_layout.addWidget(right_scroll,1);split.addWidget(right_host);split.setSizes([650,650])
        calculator=Q.QGroupBox("Calculator UI — copiaza valoarea din Ansys");calc=Q.QVBoxLayout(calculator);rl.addWidget(calculator)
        self.calculator=calculator
        calc_row=Q.QHBoxLayout();calc.addLayout(calc_row)
        self.ui_input=Q.QLineEdit();self.ui_input.setPlaceholderText("2.5e-9 s, 2.5 ns sau 2500 ps")
        self.ui_input.setClearButtonEnabled(True);calc_row.addWidget(self.ui_input,1)
        self.ui_unit=LocalizedComboBox();self.ui_unit.addItems(["s","ns","ps","us","ms","fs"]);calc_row.addWidget(self.ui_unit)
        self.ui_unit.setMinimumWidth(90)
        apply_ui=Q.QPushButton("Converteste si aplica UI");apply_ui.clicked.connect(self.apply_calculator);calc.addWidget(apply_ui)
        self.calculator_result=Q.QLabel("Poti lipi direct 2.5e-9 si lasa unitatea s. UI ramane durata unui bit.")
        self.calculator_result.setWordWrap(True);calc.addWidget(self.calculator_result)
        group=Q.QGroupBox("Pliere si rezolutie");form=Q.QFormLayout(group);rl.addWidget(group)
        self.parameters=group
        def number(label,value,lo,hi,decimals=3):
            box=Q.QDoubleSpinBox();box.setDecimals(decimals);box.setRange(lo,hi);box.setValue(value)
            box.setKeyboardTracking(False);form.addRow(label,box);return box
        self.ui=number("UI din Ansys (ps)",0,0,1e12);self.ui.setSpecialValueText("Introdu UI-ul din Ansys")
        self.ui.setDecimals(9)
        self.ui.setToolTip("Valoare obligatorie. Nu se deduce automat din numele AEYEPROBE.")
        self.origin=number("Origine faza / offset (ps)",0,-1e15,1e15)
        self.window=LocalizedComboBox();self.window.addItem("2 UI — fereastra completa",2);self.window.addItem("1 UI — un interval",1)
        form.addRow("Fereastra eye",self.window)
        self.alignment=LocalizedComboBox();self.alignment.addItem("Automat — un ochi central", "central")
        self.alignment.addItem("De la zero (aranjament anterior)","from_zero")
        form.addRow("Aranjament temporal",self.alignment)
        self.auto_center=Q.QCheckBox("Centreaza automat eye-ul dupa fronturi");self.auto_center.setChecked(True);form.addRow(self.auto_center)
        self.origin.setEnabled(False);self.auto_center.toggled.connect(lambda enabled:self.origin.setEnabled(not enabled))
        self.window_info=Q.QLabel();self.window_info.setWordWrap(True);form.addRow(self.window_info)
        self.discard=number("Ignora inceputul capturii (ns)",0,0,1e15)
        for attr,label in (("bins_x","Celule timp X"),("bins_y","Celule tensiune Y")):
            box=Q.QSpinBox();box.setRange(2,2048);box.setValue(256);setattr(self,attr,box);form.addRow(label,box)
        self.respect_sampling=Q.QCheckBox("Limiteaza X la esantioanele reale / UI");self.respect_sampling.setChecked(True);form.addRow(self.respect_sampling)
        self.include_empty=Q.QCheckBox("Include celulele cu populatie zero");self.include_empty.setChecked(True);form.addRow(self.include_empty)
        note=Q.QLabel("Population este numarul de esantioane observate in fiecare celula. Timpul si tensiunea din CSV sunt centrele celulelor; amplitudinea nu se normalizeaza. "
            "UI si offsetul trebuie sa corespunda raportului Ansys. O grila cu mai multe celule nu creeaza informatie suplimentara.")
        note.setWordWrap(True);note.setObjectName("muted");rl.addWidget(note)
        self.preview=Q.QPlainTextEdit();self.preview.setReadOnly(True);self.preview.setPlaceholderText("Rezumatul generarii va aparea aici.");rl.addWidget(self.preview,1)
        self.status=Q.QLabel("Alege WRITE.csv si introdu UI-ul din Ansys.");self.status.setWordWrap(True);right_layout.addWidget(self.status)
        self.progress=Q.QProgressBar();self.progress.setRange(0,1);self.progress.setValue(0);right_layout.addWidget(self.progress)
        buttons=Q.QHBoxLayout();right_layout.addLayout(buttons)
        self.create_button=Q.QPushButton("Creeaza Population");self.create_button.setProperty("primary",True)
        self.create_button.setIcon(icon("export"));self.create_button.clicked.connect(self.start);buttons.addWidget(self.create_button)
        self.open_button=Q.QPushButton("Deschide eye-ul generat");self.open_button.setEnabled(False)
        self.open_button.clicked.connect(lambda:self.open_in_analysis.emit(self.last_result["path"],self.last_result["ui_ps"]));buttons.addWidget(self.open_button)
        self.poll_timer=QtCore.QTimer(self);self.poll_timer.timeout.connect(self.poll);self.poll_timer.start(80)
        for box in (self.ui,self.origin,self.discard,self.bins_x,self.bins_y):box.valueChanged.connect(self.invalidate)
        self.ui.valueChanged.connect(self.update_window_info);self.window.currentIndexChanged.connect(self.update_window_info)
        self.window.currentIndexChanged.connect(self.invalidate);self.auto_center.toggled.connect(self.invalidate)
        self.alignment.currentIndexChanged.connect(self.invalidate);self.alignment.currentIndexChanged.connect(self.update_window_info)
        self.respect_sampling.toggled.connect(self.invalidate);self.include_empty.toggled.connect(self.invalidate)
        self.source_changed()
        self.update_window_info()

    def apply_calculator(self):
        try:
            value=parse_ui_duration(self.ui_input.text(),self.ui_unit.currentText())
            self.ui.setValue(value)
            self.calculator_result.setText(f"1 UI = {value:.12g} ps = {value/1000:.12g} ns. Valoarea a fost aplicata.")
        except ValueError as exc:self.calculator_result.setText(str(exc))

    def update_window_info(self,*_):
        ui=self.ui.value();window=self.window.currentData()
        lower=-ui/2 if self.alignment.currentData()=="central" else 0.
        self.window_info.setText(f"1 UI = {ui/1000:.12g} ns | {window} UI = {ui*window/1000:.12g} ns | Axa X: {lower/1000:.12g} ... {(lower+ui*window)/1000:.12g} ns. "
            "Sunt folosite toate esantioanele ramase din captura, nu doar primele UI." if ui>0 else "Introdu UI sau foloseste calculatorul de mai sus.")

    def source_changed(self,*_):
        path=self.editor.source.text().strip()
        if path:self.editor.destination.setText(str(Path(path).with_name(Path(path).stem+"_eye_population.csv")))
        self.invalidate()

    def invalidate(self,*_):
        if hasattr(self,"open_button"):self.open_button.setEnabled(False)

    def set_source(self,path,options=None):
        self.editor.set_source(path,options);self.editor.debounce.stop();self.source_changed()

    def start(self):
        if self.busy:return
        source=self.editor.source.text().strip();destination=self.editor.destination.text().strip()
        if not source or not Path(source).is_file():self.status.setText("Alege un waveform CSV valid.");return
        if self.ui.value()<=0:self.status.setText("Introdu UI-ul din Ansys in ps, apoi porneste generarea.");return
        if not destination:self.status.setText("Alege destinatia CSV.");return
        if Path(source).resolve()==Path(destination).resolve():self.status.setText("Destinatia nu poate fi sursa.");return
        if Path(destination).exists() and Q.QMessageBox.question(self,"Inlocuire rezultat","CSV-ul rezultat exista. Il inlocuiesti?")!=Q.QMessageBox.Yes:return
        settings=dict(ui_ps=self.ui.value(),bins_x=self.bins_x.value(),bins_y=self.bins_y.value(),origin_ps=self.origin.value(),
            discard_initial_ns=self.discard.value(),include_empty=self.include_empty.isChecked(),respect_sampling=self.respect_sampling.isChecked(),
            options=self.editor.options(),window_uis=self.window.currentData(),auto_center=self.auto_center.isChecked(),axis_mode=self.alignment.currentData())
        self.busy=True;self.editor.settings.setEnabled(False);self.parameters.setEnabled(False);self.calculator.setEnabled(False);self.create_button.setEnabled(False);self.open_button.setEnabled(False)
        self.progress.setRange(0,0);self.status.setText("Se genereaza in fundal...")
        def work():
            try:
                result=create_population(source,destination,progress=lambda message:self.results.put(("progress",message)),**settings)
                self.results.put(("done",result))
            except Exception as exc:self.results.put(("error",str(exc)))
        self.jobs.submit(work)

    def poll(self):
        try:
            while True:
                kind,value=self.results.get_nowait()
                if kind=="progress":self.status.setText(value);continue
                self.busy=False;self.editor.settings.setEnabled(True);self.parameters.setEnabled(True);self.calculator.setEnabled(True);self.create_button.setEnabled(True)
                self.progress.setRange(0,1);self.progress.setValue(1 if kind=="done" else 0)
                if kind=="error":self.status.setText("Generare esuata: "+value);continue
                self.last_result=value;self.open_button.setEnabled(True)
                self.status.setText(f"Gata: {value['rows']:,} celule exportate; populatie totala {value['population_total']:,}.")
                self.preview.setPlainText(f"Sursa: {value['source']}\nRezultat: {value['path']}\n\nUI: {value['ui_ps']} ps\n"
                    f"Fereastra: {value['window_uis']} UI = {value['window_ps']/1000:.12g} ns\nOrigine folosita: {value['origin_ps']:.9g} ps\n{value['auto_center_note']}\n"
                    f"Axa X: {value['time_min_ps']/1000:.9g} ... {value['time_max_ps']/1000:.9g} ns\nCentru eye: {value['eye_center_ps']/1000:.9g} ns\n"
                    f"Grila: {value['bins_x']} x {value['bins_y']}\nEsantioane sursa: {value['source_samples']:,}\n"
                    f"Esantioane ignorate: {value['ignored_samples']:,}\nPopulatie totala: {value['population_total']:,}\n"
                    f"Celule ocupate: {value['nonzero_cells']:,}\n\nSuma Population = numarul esantioanelor utilizate.\n"
                    f"Coloane: Time_s,Voltage_V,Population\nMetadate pentru reimport automat: {value['metadata_path']}\n"
                    "CSV: numarare pe UI constant, fara CDR sau interpolare a populatiilor.\n"
                    "Afisare: Trase fine, segmente liniare intre esantioanele consecutive.\n"
                    "Pastreaza impreuna CSV + .population.json + .population.display.npz pentru reimport cu trase fine.")
        except queue.Empty:pass

    def settings_payload(self):
        return dict(source=self.editor.settings_payload(),ui_ps=self.ui.value(),origin_ps=self.origin.value(),discard_initial_ns=self.discard.value(),
                    bins_x=self.bins_x.value(),bins_y=self.bins_y.value(),include_empty=self.include_empty.isChecked(),respect_sampling=self.respect_sampling.isChecked(),
                    window_uis=self.window.currentData(),auto_center=self.auto_center.isChecked(),ui_input=self.ui_input.text(),ui_unit=self.ui_unit.currentText(),
                    axis_mode=self.alignment.currentData())

    def restore_settings(self,state):
        if not state:return
        self.editor.restore_settings(state.get("source",{}));self.editor.debounce.stop()
        for key,box in (("ui_ps",self.ui),("origin_ps",self.origin),("discard_initial_ns",self.discard),("bins_x",self.bins_x),("bins_y",self.bins_y)):
            if key in state:box.setValue(state[key])
        self.include_empty.setChecked(state.get("include_empty",True));self.respect_sampling.setChecked(state.get("respect_sampling",True))
        self.window.setCurrentIndex(max(0,self.window.findData(state.get("window_uis",1))))
        self.auto_center.setChecked(state.get("auto_center",False));self.ui_input.setText(state.get("ui_input",""));self.ui_unit.setCurrentText(state.get("ui_unit","s"))
        self.alignment.setCurrentIndex(max(0,self.alignment.findData(state.get("axis_mode","central"))))

    def shutdown(self):
        self.poll_timer.stop();self.editor.shutdown();self.jobs.shutdown(wait=False,cancel_futures=True)
