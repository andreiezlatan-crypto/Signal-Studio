"""Native Qt preparation of complete, independently verified AEDT import bundles."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import queue
from PySide6 import QtCore,QtGui,QtWidgets as Q
from .localization import LocalizedComboBox, tr
from .aedt_lossless import prepare_bundle
from .studio_theme import icon


class AnsysLosslessTab(Q.QWidget):
    request_active_source=QtCore.Signal()
    request_help=QtCore.Signal()

    def __init__(self,sources_provider,parent=None):
        super().__init__(parent);self.sources_provider=sources_provider;self.sources={}
        self.busy=False;self.last_result=None;self.last_output=None;self.source_kind=None
        self.results=queue.Queue();self.jobs=ThreadPoolExecutor(max_workers=1,thread_name_prefix='aedt-lossless')
        outer=Q.QVBoxLayout(self);outer.setContentsMargins(16,12,16,12)
        title=Q.QLabel('Export Ansys integral — fara pierderi');title.setObjectName('brandTitle');outer.addWidget(title)
        intro=Q.QLabel('Pregatesti pachetul aici, din canalul incarcat. Importul efectiv se face apoi in Ansys Electronics Desktop 2026 pe Windows.')
        intro.setWordWrap(True);outer.addWidget(intro)
        scroll=Q.QScrollArea();scroll.setWidgetResizable(True);outer.addWidget(scroll,1)
        host=Q.QWidget();layout=Q.QVBoxLayout(host);scroll.setWidget(host)
        self.inputs=Q.QGroupBox('1. Semnalul si folderul rezultat');form=Q.QFormLayout(self.inputs)
        form.setRowWrapPolicy(Q.QFormLayout.WrapLongRows);layout.addWidget(self.inputs)
        self.loaded=LocalizedComboBox();self.loaded.setMinimumContentsLength(20);form.addRow('Canal incarcat',self.loaded)
        self.active_button=Q.QPushButton('Foloseste canalul activ din grafic')
        self.active_button.setIcon(icon('signal'));self.active_button.clicked.connect(self.request_active_source.emit);form.addRow(self.active_button)
        self.source=Q.QLineEdit();self.source.setReadOnly(True);self.source.setPlaceholderText('Alege un canal eye sau fisierul original')
        source_row=Q.QWidget();sr=Q.QHBoxLayout(source_row);sr.setContentsMargins(0,0,0,0);sr.addWidget(self.source,1)
        self.source_button=Q.QPushButton('Alege fisier...');self.source_button.clicked.connect(self.pick_source);sr.addWidget(self.source_button)
        form.addRow('Fisier sursa',source_row)
        self.destination=Q.QLineEdit();self.destination.setPlaceholderText('Un folder nou pentru pachetul integral')
        dest_row=Q.QWidget();dr=Q.QHBoxLayout(dest_row);dr.setContentsMargins(0,0,0,0);dr.addWidget(self.destination,1)
        dest_button=Q.QPushButton('Alege folder...');dest_button.clicked.connect(self.pick_destination);dr.addWidget(dest_button)
        form.addRow('Folder rezultat nou',dest_row)
        note=Q.QLabel('Se pastreaza fiecare celula, inclusiv zero, fara agregare sau reducerea rezolutiei. Se exporta fisierul selectat integral; zoom-ul, netezirea si referintele vizuale nu schimba datele pentru Ansys. Pentru captura completa, alege exportul original al osciloscopului.\n\nFormate: eye-grid LeCroy sau Time_s,Voltage_V,Population. Waveform-urile nu sunt pliate sau transformate aici.')
        note.setWordWrap(True);form.addRow(note)
        self.preview=Q.QPlainTextEdit();self.preview.setReadOnly(True);self.preview.setMinimumHeight(165)
        self.preview.setPlaceholderText('Rezultatul verificarii integrale va aparea aici.');layout.addWidget(self.preview,1)
        steps=Q.QGroupBox('3. Import simplu in Ansys');steps_layout=Q.QVBoxLayout(steps);layout.addWidget(steps)
        self.steps=Q.QLabel(self.import_steps());self.steps.setWordWrap(True);self.steps.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse);steps_layout.addWidget(self.steps)
        self.progress=Q.QProgressBar();self.progress.setRange(0,1);self.progress.setValue(0);outer.addWidget(self.progress)
        self.status=Q.QLabel('Alege canalul eye masurat sau fisierul original.');self.status.setWordWrap(True);outer.addWidget(self.status)
        buttons=Q.QHBoxLayout();outer.addLayout(buttons)
        self.create_button=Q.QPushButton('2. Pregateste pachetul integral');self.create_button.setProperty('primary',True)
        self.create_button.setIcon(icon('export'));self.create_button.clicked.connect(self.start);buttons.addWidget(self.create_button)
        self.open_button=Q.QPushButton('Deschide pachetul');self.open_button.setEnabled(False);self.open_button.clicked.connect(self.open_output);buttons.addWidget(self.open_button)
        self.copy_button=Q.QPushButton('Copiaza pasii Ansys');self.copy_button.clicked.connect(lambda:Q.QApplication.clipboard().setText(tr(self.import_steps())));buttons.addWidget(self.copy_button)
        help_button=Q.QPushButton('Ajutor');help_button.setIcon(icon('help'));help_button.clicked.connect(self.request_help.emit);buttons.addWidget(help_button)
        self.loaded.currentIndexChanged.connect(self.choose_loaded)
        self.poll_timer=QtCore.QTimer(self);self.poll_timer.timeout.connect(self.poll);self.poll_timer.start(80)

    @staticmethod
    def import_steps():
        return ('1. Copiaza INTREGUL folder rezultat pe discul local al calculatorului Windows.\n'
                '2. In Ansys Electronics Desktop 2026: Tools > Run Script > IMPORTA_INTEGRAL_LINK.py.\n'
                '3. Verifica solutia din Analysis, apoi creeaza raportul: X=Time_s, Y=Voltage_V, Z=Population.\n'
                'Pachetul contine tabelul integral, originalul, verificarea, scripturile si GHID_IMPORT.txt.\n'
                'LINK pastreaza toate datele si poate amana citirea; nu garanteaza eliminarea unui crash la postprocesare. Importul nativ trebuie verificat in instalarea ta Windows.')

    def refresh_sources(self):
        old=self.loaded.currentData();self.sources={s.channel:s for s in self.sources_provider()}
        self.loaded.blockSignals(True);self.loaded.clear();self.loaded.addItem('Alege canalul incarcat...',None)
        for channel,s in self.sources.items():self.loaded.addItem(f'CH{channel} — {s.name} ({s.kind})',channel)
        self.loaded.setCurrentIndex(max(0,self.loaded.findData(old)));self.loaded.blockSignals(False)

    def choose_loaded(self,*_):
        source=self.sources.get(self.loaded.currentData())
        if source is not None:self.set_from_signal(source)

    def set_from_signal(self,source):
        if self.busy:return
        self.set_source(source.path,source.kind)
        self.loaded.blockSignals(True);self.loaded.setCurrentIndex(max(0,self.loaded.findData(source.channel)));self.loaded.blockSignals(False)

    def set_source(self,path,kind=None):
        if self.busy:return
        if not path:self.status.setText('Canalul nu are un fisier sursa. Alege exportul original al osciloscopului.');return
        self.source.setText(str(path));self.source.setToolTip(str(path));self.source_kind=kind
        p=Path(path);base=p.with_name(p.stem+'_AEDT_INTEGRAL');target=base;index=2
        while target.exists():target=base.with_name(base.name+'_'+str(index));index+=1
        self.destination.setText(str(target));self.last_result=None;self.last_output=None;self.open_button.setEnabled(False)
        self.status.setText('Canal waveform: aceasta ruta necesita un eye-grid cu Population; nu se pierde ordinea temporala prin pliere automata.' if kind=='waveform' else 'Sursa selectata. Se vor exporta toate celulele din fisier, fara setarile vizuale ale graficului.')

    def pick_source(self):
        if self.busy:return
        path,_=Q.QFileDialog.getOpenFileName(self,'Eye-grid original pentru Ansys','','Eye CSV (*.csv *.CSV *.tab);;Toate (*)')
        if path:
            self.loaded.blockSignals(True);self.loaded.setCurrentIndex(0);self.loaded.blockSignals(False);self.set_source(path)

    def pick_destination(self):
        path=Q.QFileDialog.getExistingDirectory(self,'Folder parinte pentru pachet')
        if path:self.destination.setText(str(Path(path)/(Path(self.source.text()).stem+'_AEDT_INTEGRAL')))

    def start(self):
        if self.busy:return
        source=self.source.text().strip();destination=self.destination.text().strip()
        if not source or not destination:self.status.setText('Alege sursa si folderul rezultat.');return
        if self.source_kind=='waveform':self.status.setText('Alege un eye-grid. Aceasta ruta nu transforma waveform-ul cronologic intr-o histograma.');return
        if not Path(source).is_file():self.status.setText('Fisierul sursa nu exista.');return
        if Path(destination).exists():self.status.setText('Folderul rezultat exista deja. Alege un folder nou; nu se suprascriu fisiere.');return
        self.busy=True;self.inputs.setEnabled(False);self.create_button.setEnabled(False);self.open_button.setEnabled(False)
        self.progress.setRange(0,0);self.status.setText('Se pregateste integral in fundal...')
        def work():
            try:
                result=prepare_bundle(source,destination,progress=lambda text:self.results.put(('progress',text)))
                self.results.put(('done',(destination,result)))
            except Exception as exc:self.results.put(('error',str(exc)))
        self.jobs.submit(work)

    def poll(self):
        try:
            while True:
                kind,value=self.results.get_nowait()
                if kind=='progress':self.status.setText(value);continue
                self.busy=False;self.inputs.setEnabled(True);self.create_button.setEnabled(True)
                self.progress.setRange(0,1);self.progress.setValue(1 if kind=='done' else 0)
                if kind=='error':self.status.setText('Pregatire oprita: '+value);continue
                self.last_output,self.last_result=value;data=self.last_result;self.open_button.setEnabled(True)
                self.status.setText(f"Gata: {data['checked_cells']:,} celule verificate individual. Importa pachetul in Ansys.")
                self.preview.setPlainText(f"Sursa: {data['source_name']}\nPachet: {self.last_output}\n\n"
                    f"Celule originale: {data['rows']:,}\nCelule verificate: {data['checked_cells']:,}\n"
                    f"Celule zero pastrate: {data['zero_rows']:,}\nGrila: {data['nx']} x {data['ny']}\nSuma Population: {data['population']}\n\n"
                    'Agregare: NU\nReesantionare: NU\nEliminare zero: NU\nNormalizare: NU\n'
                    'Originalul este copiat byte cu byte. Blocurile reunite reproduc tabelul integral byte cu byte.\n\n'
                    'Fisier complet: eye_integral.tab\nScript Ansys: IMPORTA_INTEGRAL_LINK.py')
        except queue.Empty:pass

    def open_output(self):
        if self.last_output and Path(self.last_output).is_dir():QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(self.last_output))

    def settings_payload(self):return dict(source=self.source.text(),destination=self.destination.text(),source_kind=self.source_kind)

    def restore_settings(self,state):
        if state:
            self.source.setText(state.get('source',''));self.destination.setText(state.get('destination',''))
            self.source_kind=state.get('source_kind');self.status.setText('Setari restaurate. Generarea nu porneste automat.')

    def shutdown(self):self.poll_timer.stop();self.jobs.shutdown(wait=False,cancel_futures=True)
