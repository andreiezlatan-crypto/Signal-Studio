#!/usr/bin/env python3
"""Signal Studio — local waveform and eye-grid analysis."""
from __future__ import annotations
from .paths import EXAMPLES_DIR
import csv
import json
import math
import queue
import re
import sys
import threading
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from dataclasses import asdict

import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets as Q
from .localization import LocalizedComboBox, install_localization, tr
from .appearance import install_appearance, style_figure
from .settings_sections import SettingsSection
from .table_view import TablePreferences, style_table, unavailable, MeasurementTable
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT
from matplotlib.figure import Figure
from matplotlib.patches import Polygon, Rectangle
from matplotlib.widgets import RectangleSelector
from matplotlib.ticker import EngFormatter, AutoMinorLocator
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib import colormaps
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from .ui_controls import install_wheel_guard, readable_forms
from .axis_scales import AxisScalesDialog, configure_ticks, ScaleSpinBox
from .studio_theme import setup_native_theme, STYLESHEET, icon
from .help_center import HelpCenter, attach_control_help
from .qt_safety import SafeFigureCanvasQTAgg

from .analysis_core import SignalData, load_signal, weighted_stats, waveform_metrics, align_first_edge, align_signal_start_to_zero, fold_points, eye_histogram, eye_metrics, mask_metrics, polygon_vertices, display_envelope
from .mask_presets import PRESETS
from .plot_rendering import draw_eye, draw_waveform, STYLES
from .eye_trace_display import build_folded_trace_display
from .eye_directions import DIRECTION_MODES,transition_segments
from .eye_persistence import persistence_segments
from .clock_recovery import RAW_CLOCK,PLL_CLOCK,CLOCK_MODELS
from .analysis_core import external_clock_reference
from .eye_tone import attach as attach_tone,BAND_FIELDS
from .eye_comparison import native_grid, draw_channel_eye
from .eye_clarity import presentation_grid, boundary_note, CLARITY_MODES
from .eye_probability import NOISE_ACTIONS
from .export_settings import ExportSettings, export_figure, tag_artist
from .export_dialog import ExportDialog
from .signal_characteristics import waveform_characteristics, eye_characteristics, eye_transition_times, MODELS
from .eye_measurements import EYE_KEYS, EYE_LABELS, ordered_metric_keys, format_eye_value
from .population_source import link_population_source
from .eye_waveform import WaveformEyeSource
from .characteristics_panel import CharacteristicsPanel
from .ansys_eye_import import ansys_header
from .convert_eye_csv_for_ansys import open_text, detect_delimiter, _kind, TIME_UNITS, VOLT_UNITS
from .sparameter import load_sparameter_file,is_sparameter_file,validate_sparameter_data,deembed_2xthru
from .version import __version__

TIME_SCALES={"s":1.0,"ms":1e-3,"us":1e-6,"ns":1e-9,"ps":1e-12}
VOLT_SCALES={"V":1.0,"mV":1e-3}
COLORS=["#4ad9ee","#ffb35c","#ab91ff","#ff6f91","#7beaac","#f6dc6f"]
LINE_STYLES={"Continua":"-","Intrerupta":"--","Punctata":":","Punct-linie":"-."}
EYE_COLORS=["Comparatie clara CH", "Densitati colorate CH", "Densitati originale"]


class StudioToolbar(NavigationToolbar2QT):
    def __init__(self, canvas, studio):
        self.reset_callback=studio.reset_view
        super().__init__(canvas, studio)
        self.setIconSize(QtCore.QSize(21,21))
        labels={"home":("home","Incadreaza tot", "Revine la scara completa pe X si Y"),
                "back":("back","Inapoi","Revine la vederea precedenta"),
                "forward":("forward","Inainte","Trece la vederea urmatoare"),
                "pan":("pan","Deplasare","Activeaza pan si trage graficul"),
                "zoom":("zoom","Zoom","Activeaza zoom si selecteaza un dreptunghi"),
                "configure_subplots":("layout","Organizare","Configureaza marginile si subplot-urile"),
                "edit_parameters":("axes","Axe si trase","Editeaza axele si trasele cu dialogul Matplotlib"),
                "save_figure":("save","Salvare rapida","Salvare Matplotlib. Pentru setari complete foloseste Export de sus.")}
        for name,(glyph,label,tip) in labels.items():
            if name in self._actions:
                action=self._actions[name];action.setIcon(icon(glyph));action.setText(label);action.setToolTip(tip)

        self.addSeparator()
        self.addAction(icon('axes'),tr('Vizualizare'),studio.show_view_controls)
        self.addAction(icon('reset'),tr('Reset vizualizare'),studio.reset_display_settings)

    def home(self, *args):
        self.reset_callback()


def safe_json(value):
    if isinstance(value,dict): return {k:safe_json(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)): return [safe_json(v) for v in value]
    if isinstance(value,np.ndarray): return safe_json(value.tolist())
    if isinstance(value,(np.floating,float)): return float(value) if np.isfinite(value) else None
    if isinstance(value,np.integer): return int(value)
    return value


class ImportDialog(Q.QDialog):
    def __init__(self,path,parent=None):
        super().__init__(parent)
        self.path=Path(path); self.setWindowTitle("Import — "+self.path.name); self.resize(690,600)
        outer=Q.QVBoxLayout(self)
        label=Q.QLabel("Datele se incarca integral. Alege explicit canalul si unitatile cand antetul este neclar.")
        label.setWordWrap(True); outer.addWidget(label)
        self.preview=Q.QPlainTextEdit(); self.preview.setReadOnly(True)
        with open_text(self.path) as f:
            self.preview.setPlainText("".join(line[:500] for _,line in zip(range(12),f)))
        self.preview.setMaximumHeight(170); outer.addWidget(self.preview)
        form=Q.QFormLayout(); outer.addLayout(form)
        def combo(label,values):
            box=LocalizedComboBox(); box.addItems(values); form.addRow(label,box); return box
        self.kind=combo("Interpretare",["auto","waveform","eye","Ansys Eye (din waveform)"])
        self.eye_ui=Q.QDoubleSpinBox();self.eye_ui.setRange(.001,1e12);self.eye_ui.setDecimals(3)
        self.eye_ui.setValue(parent.ui.value() if parent is not None else 400.);self.eye_ui.setSuffix(" ps")
        self.eye_ui.setToolTip("Foloseste exact UI-ul din raportul Ansys; aceasta valoare nu este stocata in exportul cronologic.")
        form.addRow("UI pentru eye (ca in Ansys)",self.eye_ui)
        self.import_note=Q.QLabel("eye = grila deja pliata; Ansys Eye = reconstruieste eye din waveform folosind UI.")
        self.import_note.setWordWrap(True);outer.addWidget(self.import_note)
        self.kind.currentTextChanged.connect(lambda text:self.eye_ui.setEnabled(text=="Ansys Eye (din waveform)"))
        self.eye_ui.setEnabled(False)
        self.layout=combo("Structura CSV",["auto","eye","table","matrix"])
        self.sep=combo("Separator",["auto",",",";","TAB","|"])
        self.dec=combo("Zecimal",["auto",".",","])
        self.tunit=combo("Unitate timp sursa",["auto",*TIME_UNITS])
        self.vunit=combo("Unitate tensiune sursa",["auto",*VOLT_UNITS])
        self.tcol=Q.QLineEdit(); form.addRow("Coloana timp (gol=auto)",self.tcol)
        self.vcol=LocalizedComboBox(); self.vcol.setEditable(True); self.vcol.addItem("Automat","")
        form.addRow("Canal tensiune",self.vcol)
        self.pcol=Q.QLineEdit(); form.addRow("Coloana populatie (gol=auto / none)",self.pcol)
        self.name=Q.QLineEdit(self.path.stem); form.addRow("Nume semnal",self.name)
        try:
            sep=detect_delimiter(self.path)
            with open_text(self.path) as f:
                for _,row in zip(range(80),csv.reader(f,delimiter=sep)):
                    if row and "time" in [_kind(x) for x in row]:
                        for i,text in enumerate(row):
                            if _kind(text) not in ("time","population") and text.strip():
                                self.vcol.addItem(f"{i+1}. {text}",str(i+1))
                        if self.vcol.count()==2: self.vcol.setCurrentIndex(1)
                        break
        except (ValueError,OSError,csv.Error):
            pass
        if ansys_header(self.path) is not None:
            self.kind.setCurrentText("Ansys Eye (din waveform)")
            self.import_note.setText("Export AEYEPROBE detectat. Tensiunea ramane absoluta (in V); pentru eye trebuie UI-ul corect. "
                "Valoarea implicita nu este detectata din CSV. Cu UI gresit poti vedea doar benzi/niveluri. Alege waveform pentru semnalul in timp.")
        buttons=Q.QDialogButtonBox(Q.QDialogButtonBox.Ok|Q.QDialogButtonBox.Cancel|Q.QDialogButtonBox.Help)
        buttons.button(Q.QDialogButtonBox.Help).setText("Ajutor")
        buttons.helpRequested.connect(lambda:parent.show_help(topic="2. IMPORTUL IN ANALIZOR") if parent else None)
        self.help_shortcut=QtGui.QShortcut(QtGui.QKeySequence("F1"),self)
        self.help_shortcut.activated.connect(buttons.helpRequested.emit)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); outer.addWidget(buttons)

    def options(self):
        col=self.vcol.currentData()
        if self.vcol.currentText() not in [self.vcol.itemText(i) for i in range(self.vcol.count())]:
            col=self.vcol.currentText().strip()
        return dict(kind="ansys_eye" if self.kind.currentText()=="Ansys Eye (din waveform)" else self.kind.currentText(),
                    eye_ui_ps=self.eye_ui.value() if self.kind.currentText()=="Ansys Eye (din waveform)" else None,
                    name=self.name.text().strip() or self.path.stem,
                    input_format=self.layout.currentText(),
                    delimiter="\t" if self.sep.currentText()=="TAB" else self.sep.currentText(),
                    decimal=self.dec.currentText(),time_unit=self.tunit.currentText(),
                    volt_unit=self.vunit.currentText(),time_column=self.tcol.text().strip() or None,
                    voltage_column=col or None,population_column=self.pcol.text().strip() or None)


class Studio(Q.QMainWindow):
    source_added=QtCore.Signal(object)
    source_removed=QtCore.Signal(int)
    source_renamed=QtCore.Signal(int,str)
    metrics_changed=QtCore.Signal(object)

    def __init__(self,embedded=False):
        super().__init__()
        self.embedded=embedded
        self.overlay_channels=True
        setup_native_theme()
        self.setWindowTitle("Signal Studio | Waveform • Eye • Mask")
        self.resize(1480,940)
        self.signals=[]; self.results=queue.Queue(); self.loading=0
        self.markers=[]; self.regions=[]; self.marker_artists=[]
        self.mask_polygons=None; self.mask_provenance={}
        self.metrics={}; self.last_points=None; self.dragging=None; self.dragging_label=False; self.refreshing=False
        self.table_metrics={};self.table_preferences=TablePreferences()
        self.last_mode=None; self.last_selected=None; self.cached_eye=None
        self._active_signal=None
        self.render_suspended=False;self.render_pending=False;self._waveform_analysis=None
        self.pending_session=None
        self.applied_import_views=set()
        self.axis_tick_steps=dict(x_ns=0.,y_v=0.)
        self.axis_sources_provider=None;self.axis_scales_title="Scari manuale"
        install_wheel_guard()
        self.next_channel_id=1
        self.ber_settings={}
        self.eye_time_shift_s=0.
        self.export_settings=ExportSettings()
        self.loader=ThreadPoolExecutor(max_workers=1,thread_name_prefix="signal-import")
        self._build()
        self.poll_timer=QtCore.QTimer(self); self.poll_timer.timeout.connect(self.poll); self.poll_timer.start(100)
        self.render_timer=QtCore.QTimer(self); self.render_timer.setSingleShot(True)
        self.render_timer.timeout.connect(self.render)
        self.draw_empty()
        self.setStyleSheet(STYLESHEET)
        readable_forms(self.centralWidget())
        attach_control_help(self)
        self.help_shortcut=QtGui.QShortcut(QtGui.QKeySequence("F1"),self)
        self.help_shortcut.activated.connect(lambda:self.show_help(context=True))
        install_localization().changed.connect(self.schedule)
        install_appearance().changed.connect(self.schedule)

    def show_help(self,context=False,topic=""):
        if context:
            widget=Q.QApplication.focusWidget()
            while widget is not None:
                topic=widget.property("help_query") or ""
                if topic:break
                widget=widget.parentWidget()
        owner=Q.QApplication.activeModalWidget() or self
        if getattr(self,"help_window",None) is None:
            self.help_window=HelpCenter(owner)
            self.help_window.destroyed.connect(lambda *_:setattr(self,"help_window",None))
        elif self.help_window.parentWidget() is not owner:
            self.help_window.setParent(owner,QtCore.Qt.Window)
        self.help_window.open_topic(topic)

    def _build(self):
        root=Q.QWidget(); layout=Q.QVBoxLayout(root); self.setCentralWidget(root)
        layout.setContentsMargins(14,12,14,8);layout.setSpacing(10)
        header=Q.QFrame();header.setObjectName("headerCard");hl=Q.QHBoxLayout(header)
        hl.setContentsMargins(16,10,16,10)
        mark=Q.QLabel();mark.setPixmap(icon("signal","#64dce4",34).pixmap(34,34));hl.addWidget(mark)
        brand=Q.QVBoxLayout();brand.setSpacing(1)
        title=Q.QLabel("SIGNAL STUDIO");title.setObjectName("brandTitle");brand.addWidget(title)
        subtitle=Q.QLabel("Waveform  /  Eye diagram  /  Signal insight");subtitle.setObjectName("muted");brand.addWidget(subtitle)
        hl.addLayout(brand,1)
        help_button=Q.QPushButton("Ajutor  ·  F1");help_button.setIcon(icon("help","#73dce3"))
        help_button.clicked.connect(lambda:self.show_help());hl.addWidget(help_button)
        layout.addWidget(header)
        actions=Q.QGridLayout(); layout.addLayout(actions)
        actions.setSpacing(8)
        for i,(label,glyph,tip,callback) in enumerate([
                ("Importa CSV","import","Importa unul sau mai multe fisiere CSV",self.import_files),
                ("Exemple","demo","Incarca exemplele incluse",self.open_demo),
                ("Export","export","Export imagine / vector: PNG, JPEG, SVG, PDF si setari complete",self.export_image),
                ("Raport JSON","report","Salveaza masuratorile si contextul analizei",self.export_report),
                ("Salveaza","save","Salveaza sesiunea si setarile",self.save_session),
                ("Deschide","open","Incarca o sesiune salvata",self.load_session)]):
            b=Q.QPushButton(label);b.setIcon(icon(glyph));b.setToolTip(tip)
            if i==0:b.setProperty("primary",True)
            b.clicked.connect(callback); actions.addWidget(b,0,i)
        self.validation_banner=Q.QLabel("Analiza observata a datelor • selecteaza un semnal si o masca pentru verificare.")
        self.validation_banner.setWordWrap(True)
        layout.addWidget(self.validation_banner)
        split=Q.QSplitter();self.analysis_splitter=split; layout.addWidget(split,1)
        side=Q.QWidget();side.setObjectName("sidebar"); sl=Q.QVBoxLayout(side);sl.setContentsMargins(12,12,12,12)
        sl.setSizeConstraint(Q.QLayout.SetMinimumSize);sl.setAlignment(QtCore.Qt.AlignTop)
        side_scroll=Q.QScrollArea();side_scroll.setWidgetResizable(True);side_scroll.setAlignment(QtCore.Qt.AlignTop|QtCore.Qt.AlignLeft);side_scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded);side_scroll.setWidget(side);side.setSizePolicy(Q.QSizePolicy.Preferred,Q.QSizePolicy.Preferred);side.setMinimumWidth(430);self.settings_scroll=side_scroll;self.settings_sidebar=side
        self.settings_widget=Q.QWidget();self.settings_header_layout=Q.QVBoxLayout(self.settings_widget)
        self.settings_header_layout.setContentsMargins(0,0,0,0);self.settings_header_layout.addWidget(side_scroll,1)
        self.settings_widget.setMinimumWidth(450);split.addWidget(self.settings_widget)
        channels=Q.QLabel("CANALE  /  Bifeaza pentru suprapunere");channels.setObjectName("sectionTitle");sl.addWidget(channels)
        self.list=Q.QListWidget(); self.list.setMaximumHeight(96);self.list.setMinimumHeight(44)
        self.list.currentRowChanged.connect(self.select_signal)
        # A click on the visibility checkbox must also make that channel the
        # active one for per-channel actions such as Reset zoom and offset.
        self.list.itemClicked.connect(self.activate_clicked_signal)
        self.list.itemChanged.connect(self.signal_visibility); sl.addWidget(self.list)
        row=Q.QHBoxLayout(); sl.addLayout(row)
        for label,fun in [("Redenumeste",self.rename_signal),("Sterge",self.remove_signal)]:
            b=Q.QPushButton(label);b.setIcon(icon("edit" if label=="Redenumeste" else "trash"))
            if label=="Sterge":b.setProperty("danger",True)
            b.clicked.connect(fun); row.addWidget(b)
        channel_group=Q.QGroupBox("Canal selectat")
        cf=Q.QFormLayout(channel_group);cf.setRowWrapPolicy(Q.QFormLayout.WrapLongRows)
        self.channel_role=LocalizedComboBox()
        self.channel_role.addItems(["Nespecificat","Masurat","Simulat","Referinta / clock"])
        cf.addRow("Tip semnal",self.channel_role)
        opacity_row=Q.QWidget();ol=Q.QHBoxLayout(opacity_row);ol.setContentsMargins(0,0,0,0)
        self.channel_opacity=Q.QSlider(QtCore.Qt.Horizontal);self.channel_opacity.setRange(0,100);self.channel_opacity.setValue(100)
        self.opacity_value=Q.QSpinBox();self.opacity_value.setRange(0,100);self.opacity_value.setValue(100);self.opacity_value.setSuffix(" %")
        ol.addWidget(self.channel_opacity,1);ol.addWidget(self.opacity_value)
        cf.addRow("Opacitate",opacity_row)
        self.line_width=self.spin(cf,"Grosime semnal",1.25,.3,5,2)
        self.line_width.setToolTip("Se aplica doar canalului selectat. La eye diagram modifica numai grosimea vizuala; Celule exacte pastreaza grila originala.")
        self.line_width.valueChanged.connect(self.change_channel_style)
        self.channel_line=LocalizedComboBox();self.channel_line.addItems(LINE_STYLES);cf.addRow("Linie",self.channel_line)
        self.channel_fine_eye=Q.QCheckBox("Densitate continua / netezire vizuala")
        self.channel_fine_eye.setToolTip("Netezire subpixel a distributiei complete, cu jitter si dispersie vizibile. Nu extrage linii, nu modifica esantioane sau masuratori.")
        cf.addRow(self.channel_fine_eye)
        self.channel_eye_heatmap=Q.QCheckBox("Paleta densitate / persistenta (jitter)")
        self.channel_eye_heatmap.setToolTip("Rosu/galben/albastru dupa intensitatea relativa. Afiseaza intreaga distributie; jitter-ul este vizibil si in modul CH monocrom.")
        cf.addRow(self.channel_eye_heatmap)
        self.channel_cleanup=Q.QCheckBox("Claritate eye / reducere zgomot vizual")
        self.channel_cleanup.setToolTip("Doar afisare: atenueaza populatiile slabe si punctele izolate. Poate ascunde cozi reale de jitter; masuratorile, BER si exportul CSV raman pe date originale. Debifati pentru comparatie.")
        cf.addRow(self.channel_cleanup)
        self.channel_cleanup_mode=self.combo(cf,"Mod claritate",list(CLARITY_MODES),"Contur curat")
        self.channel_background=self.spin(cf,"Prag fundal (%)",20,0,70,0)
        self.channel_background.setToolTip("Prag vizual relativ la densitatea locala a fiecarei coloane. Creste pentru un fundal mai curat; evenimentele reale slabe pot fi ascunse. Nu este un prag de masurare.")
        self.channel_cleanup_strength=self.spin(cf,"Reducere vizuala (%)",50,0,100,0)
        self.channel_resolution=Q.QComboBox()
        self.channel_resolution.addItems(["1x", "2x", "3x"])
        self.channel_resolution.setCurrentIndex(1)
        self.channel_resolution.setToolTip("Interpolare vizuala, maximum 2,1 milioane pixeli/canal. Nu creste rezolutia masurarii. Celule exacte ocoleste filtrul.")
        cf.addRow("Finete imagine",self.channel_resolution)
        self.channel_publication=Q.QCheckBox("Calitate pentru articol (anti-pixelare)")
        self.channel_publication.setToolTip("Separat de Finete imagine: interpoleaza densitatea vizibila inainte de culoare si transparenta, la rezolutia ecranului sau exportului. Urmareste zoom-ul. Nu adauga informatie masurata; Celule exacte ocoleste optiunea. Poate creste timpul de redare.")
        cf.addRow(self.channel_publication)
        self.channel_publication.toggled.connect(self.change_channel_style)
        self.clear_complete_eye=Q.QPushButton('Ochi complet — persistenta 256 ns')
        cf.addRow(self.clear_complete_eye);self.clear_complete_eye.clicked.connect(self.apply_complete_eye_preset)
        self.clear_eye_64=Q.QPushButton('Evidentiaza tranzitiile')
        cf.insertRow(0,self.clear_eye_64);self.clear_eye_64.clicked.connect(self.apply_eye_64ns_preset)
        self.clear_eye_64.setToolTip('Stilul din imaginea 3 pentru orice CSV. Pe waveform selecteaza 64 ns; pe histograma eye stilizeaza intreaga diagrama. Nu modifica clock-ul, UI sau masuratorile.')
        self.preset_scope_note=Q.QLabel();self.preset_scope_note.setWordWrap(True);cf.insertRow(1,self.preset_scope_note)
        self.full_capture=Q.QPushButton('Afiseaza toata captura')
        cf.addRow(self.full_capture);self.full_capture.clicked.connect(lambda:self.channel_persistence_ns.setValue(0))
        self.channel_persistence_ns=Q.QDoubleSpinBox();self.channel_persistence_ns.setRange(0,1e12);self.channel_persistence_ns.setDecimals(3);self.channel_persistence_ns.setSingleStep(64)
        self.channel_persistence_ns.setToolTip('Alege un interval cronologic pentru desen, cu ambele tranzitii. 0 sau o durata mai mare decat captura arata tot. Nu este eliminare de zgomot; masuratorile raman pe intreaga captura.')
        cf.addRow('Persistenta desen (ns; 0 = toata captura)',self.channel_persistence_ns);self.channel_persistence_ns.valueChanged.connect(self.change_channel_style)
        self.channel_persistence_position=Q.QDoubleSpinBox();self.channel_persistence_position.setRange(0,100);self.channel_persistence_position.setValue(50);self.channel_persistence_position.setSingleStep(5)
        cf.addRow('Pozitia ferestrei (%)',self.channel_persistence_position);self.channel_persistence_position.valueChanged.connect(self.change_channel_style)
        self.channel_transition_view=LocalizedComboBox();self.channel_transition_view.addItems(DIRECTION_MODES)
        cf.addRow('Tranzitii eye (waveform)',self.channel_transition_view)
        self.channel_transition_view.setToolTip('Selectie numai vizuala a segmentelor reale 1→0 sau 0→1, la faza lor originala fata de clock. Masuratorile raman pe intregul semnal. Necesita waveform cronologic; nu se deduc directii din histograma.')
        self.channel_transition_view.currentIndexChanged.connect(self.change_channel_style)
        self.channel_tone=Q.QCheckBox('Intensitate eye / estompare fundal (vizual)')
        cf.addRow(self.channel_tone);self.channel_tone.toggled.connect(self.change_channel_style)
        self.channel_tone_preserve=Q.QCheckBox('Pastreaza tranzitiile slabe')
        self.channel_tone_preserve.setChecked(True)
        self.channel_tone_preserve.setToolTip('Estompare progresiva fara eliminarea stricta sub prag. Densitate mica poate insemna tranzitii rapide sau rare, nu doar zgomot.')
        cf.addRow(self.channel_tone_preserve);self.channel_tone_preserve.toggled.connect(self.change_channel_style)
        self.channel_tone_floor=Q.QDoubleSpinBox();self.channel_tone_floor.setRange(0,30);self.channel_tone_floor.setDecimals(1);self.channel_tone_floor.setValue(2)
        cf.addRow('Prag densitate relativa (%)',self.channel_tone_floor);self.channel_tone_floor.valueChanged.connect(self.change_channel_style)
        self.channel_tone_gamma=Q.QDoubleSpinBox();self.channel_tone_gamma.setRange(.3,3);self.channel_tone_gamma.setDecimals(2);self.channel_tone_gamma.setSingleStep(.1);self.channel_tone_gamma.setValue(.7)
        cf.addRow('Contrast densitate (gamma)',self.channel_tone_gamma);self.channel_tone_gamma.valueChanged.connect(self.change_channel_style)
        self.channel_tone_exposure=Q.QDoubleSpinBox();self.channel_tone_exposure.setRange(10,300);self.channel_tone_exposure.setValue(100)
        cf.addRow('Expunere eye (%)',self.channel_tone_exposure);self.channel_tone_exposure.valueChanged.connect(self.change_channel_style)
        self.channel_tone_preset=Q.QPushButton('Reset contrast si expunere')
        cf.addRow(self.channel_tone_preset);self.channel_tone_preset.clicked.connect(self.apply_eye_tone_preset)
        self.channel_clean_preset=Q.QPushButton("Aplica preset: eye curat")
        self.channel_clean_preset.setToolTip("Contur curat, netezire 85%, prag fundal 25%, finete 2x, grosime 0,60. Pastreaza axele, amplitudinea, culoarea si masuratorile.")
        cf.addRow(self.channel_clean_preset)
        self.channel_rx_preset=Q.QPushButton("Aplica preset: RX cu zgomot")
        self.channel_rx_preset.setToolTip("Selectie a celulelor originale dupa suport directional; fara amestecarea densitatilor sau construirea unor trase noi. Preset numai pe canalul selectat. Poate ascunde evenimente reale; masuratorile raman originale.")
        cf.addRow(self.channel_rx_preset)
        self.channel_probability_preset=Q.QPushButton("Separare semnal / fundal (model)")
        cf.addRow(self.channel_probability_preset);self.channel_probability_preset.clicked.connect(self.apply_probability_eye_preset)
        self.probability_controls=SettingsSection('Separare semnal/fundal',expanded=False);cf.addRow(self.probability_controls)
        pf=self.probability_controls.form
        self.channel_noise_action=self.combo(pf,"Fundal estimat",list(NOISE_ACTIONS),'Estompeaza')
        self.channel_signal_threshold=self.spin(pf,"Prag semnal in model (%)",25,1,99,0)
        self.channel_noise_opacity=self.spin(pf,"Vizibilitate fundal (%)",8,0,100,0)
        self.channel_model_band=self.spin(pf,"Largime benzi model (%)",4.5,.5,12,1)
        for control in (self.channel_signal_threshold,self.channel_noise_opacity,self.channel_model_band):control.valueChanged.connect(self.change_channel_style)
        self.channel_noise_action.currentIndexChanged.connect(self.change_channel_style)
        self.channel_rx_preset.clicked.connect(self.apply_rx_eye_preset)
        self.channel_clean_preset.clicked.connect(self.apply_clean_eye_preset)
        self.channel_cleanup_mode.currentIndexChanged.connect(self.change_channel_style)
        self.channel_background.valueChanged.connect(self.change_channel_style)
        self.channel_cleanup.toggled.connect(self.change_channel_style)
        self.channel_cleanup_strength.valueChanged.connect(self.change_channel_style)
        self.channel_resolution.currentIndexChanged.connect(self.change_channel_style)
        self.channel_color=Q.QPushButton("Alege culoarea CH");self.channel_color.clicked.connect(self.choose_channel_color)
        self.channel_color.setIcon(icon("palette"))
        cf.addRow(self.channel_color);sl.addWidget(channel_group)
        sparam_group=Q.QGroupBox("S-parameter — setări specifice")
        sp=Q.QFormLayout(sparam_group)
        self.sparam_view=self.combo(sp,"Afișare",["Magnitudine (dB)","Fază (°)","Real / Imaginare","Smith Chart","Timp (IFFT)"],"Magnitudine (dB)")
        self.sparam_deembed_button=Q.QPushButton('Aplică 2xThru…');self.sparam_deembed_button.clicked.connect(self.deembed_2xthru);sp.addRow(self.sparam_deembed_button)
        self.sparam_reset_deembed_button=Q.QPushButton('Reset de-embedding');self.sparam_reset_deembed_button.clicked.connect(self.reset_deembedding);sp.addRow(self.sparam_reset_deembed_button)
        self.sparam_threshold=self.spin(sp,"Prag ghidaj (dB)",-20,-300,100,2)
        self.sparam_minimum=Q.QCheckBox("Arată punctul minim");self.sparam_minimum.setChecked(True);sp.addRow(self.sparam_minimum)
        self.sparam_marker=Q.QCheckBox("Marker custom pe frecvență");sp.addRow(self.sparam_marker)
        self.sparam_marker_freq=self.spin(sp,"Frecvență marker (GHz)",0,0,1e6,4)
        self.sparam_marker_style=self.combo(sp,"Tip marker",["o","s","^","x","."],"o")
        self.sparam_marker_size=self.spin(sp,"Mărime marker",5,1,30,1)
        self.sparam_auto_x=Q.QCheckBox("X automat, fără margini");self.sparam_auto_x.setChecked(True);sp.addRow(self.sparam_auto_x)
        self.sparam_x_min=self.spin(sp,"X min (GHz)",0,0,1e6,4);self.sparam_x_max=self.spin(sp,"X max (GHz)",5,0,1e6,4)
        self.sparam_auto_y=Q.QCheckBox("Y automat");self.sparam_auto_y.setChecked(True);sp.addRow(self.sparam_auto_y)
        self.sparam_y_min=self.spin(sp,"Y min",-50,-1000,1000,2);self.sparam_y_max=self.spin(sp,"Y max",0,-1000,1000,2)
        self.sparam_zone=Q.QCheckBox("Evidențiază zonă de frecvență");sp.addRow(self.sparam_zone)
        self.sparam_zone_start=self.spin(sp,"Zonă de la (GHz)",0,0,1e6,4);self.sparam_zone_end=self.spin(sp,"Zonă până la (GHz)",5,0,1e6,4)
        self.sparam_zone_alpha=self.spin(sp,"Transparență zonă (%)",16,0,100,0)
        self.sparam_zone_label=Q.QLineEdit("Zonă evidențiată");sp.addRow("Etichetă zonă",self.sparam_zone_label)
        self.sparam_zone_color_button=Q.QPushButton("Culoare zonă");self.sparam_zone_color_button.clicked.connect(self.choose_sparam_zone_color);sp.addRow(self.sparam_zone_color_button)
        self.sparam_grid=Q.QCheckBox("Grilă");self.sparam_grid.setChecked(True);sp.addRow(self.sparam_grid)
        self.sparam_legend=Q.QCheckBox("Legendă");self.sparam_legend.setChecked(True);sp.addRow(self.sparam_legend)
        from .sparameter_customization import build_controls
        build_controls(self,sp)
        sparam_page=Q.QWidget();sparam_page_layout=Q.QVBoxLayout(sparam_page);sparam_page_layout.setContentsMargins(0,0,0,0);sparam_page_layout.addWidget(sparam_group);sparam_page_layout.addStretch();self.sparam_page=sparam_page;self.sparam_group=sparam_group
        self.channel_opacity.valueChanged.connect(self.opacity_value.setValue)
        self.opacity_value.valueChanged.connect(self.channel_opacity.setValue)
        self.channel_opacity.valueChanged.connect(self.change_channel_style)
        self.channel_role.currentTextChanged.connect(self.change_channel_style)
        self.channel_line.currentTextChanged.connect(self.change_channel_style)
        self.channel_fine_eye.toggled.connect(self.change_channel_style)
        for control in (self.sparam_view,self.sparam_threshold,self.sparam_minimum,self.sparam_marker,self.sparam_marker_freq,self.sparam_marker_style,self.sparam_marker_size,self.sparam_auto_x,self.sparam_x_min,self.sparam_x_max,self.sparam_auto_y,self.sparam_y_min,self.sparam_y_max,self.sparam_zone,self.sparam_zone_start,self.sparam_zone_end,self.sparam_zone_alpha,self.sparam_zone_label,self.sparam_grid,self.sparam_legend):
            signal=control.currentIndexChanged if isinstance(control,Q.QComboBox) else control.toggled if isinstance(control,Q.QCheckBox) else control.editingFinished if isinstance(control,Q.QLineEdit) else control.valueChanged
            signal.connect(self.change_channel_style)
        self.channel_eye_heatmap.toggled.connect(self.change_channel_style)
        self.note=Q.QLabel("Niciun semnal incarcat."); self.note.setWordWrap(True); self.note.hide();sl.addWidget(self.note)
        self.settings_search=Q.QLineEdit();self.settings_search.setPlaceholderText('Cauta setari: font, UI, masca, scara...')
        self.settings_search.addAction(icon('search'), Q.QLineEdit.LeadingPosition)
        self.settings_search.setToolTip('Caută o setare în toate cele trei tipuri de analiză · Ctrl+K')
        self.settings_search.setClearButtonEnabled(True);self.settings_header_layout.insertWidget(0,self.settings_search)
        tools=Q.QHBoxLayout();self.settings_header_layout.insertLayout(1,tools)
        for label,expanded in (('Extinde',True),('Restrange',False)):
            button=Q.QToolButton();button.setText(label);button.setToolTip('Deschide toate grupurile' if expanded else 'Închide toate grupurile');tools.addWidget(button)
            button.clicked.connect(lambda checked=False,value=expanded:[section.set_expanded(value) for section in self.settings_sections.values()])
        tools.addStretch()
        self.display_settings_button=Q.QPushButton("Extinde panoul")
        self.display_settings_button.setIcon(icon('axes'));self.display_settings_button.clicked.connect(self.show_view_controls)
        self.reset_display_button=Q.QPushButton("Reset afișare")
        self.reset_display_button.setIcon(icon('reset'));self.reset_display_button.clicked.connect(self.reset_display_settings)
        self.reset_display_button.setToolTip("Revine la afisarea nefiltrata, culori si fonturi standard, scari automate si referinte originale pentru graficul activ. Pastreaza datele, sincronizarea, UI, markerele si masuratorile.")
        quick=Q.QHBoxLayout();quick.addWidget(self.display_settings_button);quick.addWidget(self.reset_display_button)
        self.settings_header_layout.insertLayout(0,quick)
        self.settings_sections={};self._section_search_state=None

        def tab(title):
            section=SettingsSection(title,expanded=title=='Vizualizare')
            self.settings_sections[title]=section;sl.addWidget(section)
            return section.form
        view=tab("Vizualizare")
        self.mode=self.combo(view,"Afisare",["Eye diagram","Semnal in timp","FFT spectrum"],"Semnal in timp")
        self.xunit=self.combo(view,"Unitate X",list(TIME_SCALES),"ns")
        self.yunit=self.combo(view,"Unitate Y",list(VOLT_SCALES),"V")
        self.auto_view=Q.QCheckBox("Incadreaza automat"); self.auto_view.setChecked(True); view.addRow(self.auto_view)
        self.center=self.spin(view,"Centru fereastra (ns)",0,-1e15,1e15,12,compact=True)
        self.tdiv=self.spin(view,"Timp/div (ns), 10 diviz.",1,1e-9,1e15,12,compact=True)
        self.auto_y=Q.QCheckBox("Scara Y automata");self.auto_y.setChecked(True);view.addRow(self.auto_y)
        self.ycenter=self.spin(view,"Centru Y (V)",0,-1e9,1e9,12,compact=True)
        self.vdiv=self.spin(view,"Tensiune/div (V), 10 diviz.",.1,1e-9,1e9,12,compact=True)
        self.scales_button=Q.QPushButton("Scari comune / Min, Max, Pas")
        self.scales_button.setIcon(icon('axes'))
        self.scales_button.setProperty("help_query","Scari comune")
        self.scales_button.clicked.connect(self.show_axis_scales);view.addRow(self.scales_button)
        self.crop_eye_button=Q.QPushButton('Decupeaza un ochi / interval X');self.crop_eye_button.setIcon(icon('region'))
        self.crop_eye_button.clicked.connect(self.show_eye_window);view.addRow(self.crop_eye_button)
        self.ber_button=Q.QPushButton("Analiza BER / Bathtub / 3D")
        self.ber_button.setIcon(icon("signal"));self.ber_button.clicked.connect(self.show_ber_analysis);view.addRow(self.ber_button)
        reset=Q.QPushButton("Reset zoom / Incadreaza tot")
        reset.clicked.connect(self.reset_view);view.addRow(reset)
        self.binx=self.integer(view,"Binning X",512,32,2048)
        self.biny=self.integer(view,"Binning Y",256,32,2048)
        self.log_density=Q.QCheckBox("Densitate logaritmica"); self.log_density.setChecked(True); view.addRow(self.log_density)
        self.signal_guides=Q.QCheckBox("Ghidaje niveluri / undershoot"); view.addRow(self.signal_guides)
        self.eye_overlay=Q.QCheckBox("Suprapune alte diagrame eye"); view.addRow(self.eye_overlay)
        self.eye_colors=self.combo(view,"Culori suprapunere eye",EYE_COLORS)
        self.all_density_button=Q.QPushButton("Ambele / bifate: paleta densitate")
        self.all_density_button.clicked.connect(lambda:self.set_eye_palette_for_visible(True));view.addRow(self.all_density_button)
        self.all_ch_button=Q.QPushButton("Ambele / bifate: culori CH")
        self.all_ch_button.clicked.connect(lambda:self.set_eye_palette_for_visible(False));view.addRow(self.all_ch_button)
        self.eye_zero_time=Q.QCheckBox("Centru eye la 0 ps (numai afisare)");view.addRow(self.eye_zero_time)
        self.eye_start_zero_button=Q.QPushButton("Deplaseaza inceputul eye la 0")
        self.eye_start_zero_button.setToolTip("Muta referinta temporala a intregii ferestre eye: de exemplu -2..2 ns devine 0..4 ns. Pastreaza intervalul, toate canalele suprapuse, markerele si masuratorile; fara decupare. Se pastreaza la export si in sesiune.")
        self.eye_start_zero_button.clicked.connect(self.shift_eye_start_to_zero);view.addRow(self.eye_start_zero_button)
        self.eye_time_reset_button=Q.QPushButton("Anuleaza deplasarea referintei X")
        self.eye_time_reset_button.clicked.connect(lambda:self.set_eye_time_shift(0.));view.addRow(self.eye_time_reset_button)
        self.eye_zero_voltage=Q.QCheckBox("Referinta Y la 0 V (mijlocul nivelurilor)");view.addRow(self.eye_zero_voltage)
        for control in (self.eye_zero_time,self.eye_zero_voltage):control.toggled.connect(self.schedule)
        self.comparison_button=Q.QPushButton("Comparatie: culori CH + centre la 0")
        self.comparison_button.clicked.connect(self.prepare_eye_comparison);view.addRow(self.comparison_button)
        self.align_eye_button=Q.QPushButton("Aliniaza centrele eye la canalul selectat")
        self.align_eye_button.clicked.connect(self.align_eye_windows);view.addRow(self.align_eye_button)
        self.eye_zero_time.toggled.connect(lambda enabled:self.align_eye_button.setEnabled(not enabled))
        self.marker_mode=Q.QPushButton("Adauga marker prin click"); self.marker_mode.setCheckable(True); view.addRow(self.marker_mode)
        self.marker_mode.setIcon(icon("marker"))
        self.roi_mode=Q.QPushButton("Evidentiaza o zona prin drag"); self.roi_mode.setCheckable(True); view.addRow(self.roi_mode)
        self.roi_mode.setIcon(icon("region"))
        self.zone_name=Q.QLineEdit("Zona 1"); view.addRow("Nume zona",self.zone_name)
        self.region_color="#ffb35c";self.region_color_button=Q.QPushButton("Culoare zonă");self.region_color_button.setStyleSheet("background:#ffb35c;color:#07101c;font-weight:600;");self.region_color_button.clicked.connect(self.choose_region_color);view.addRow(self.region_color_button)
        self.region_alpha=self.spin(view,"Transparență zonă (%)",18,0,100,0)
        clear=Q.QPushButton("Sterge zonele"); clear.clicked.connect(self.clear_regions); view.addRow(clear)
        info=Q.QLabel("Zoom/pan: bara graficului sau rotita mouse-ului. Markerele pot fi mutate prin drag si redenumite in tabel.")
        info.setWordWrap(True); view.addRow(info)

        timing=tab("Sincronizare")
        self.clock=LocalizedComboBox(); self.clock.addItem("Fara clock extern",-1); timing.addRow("Clock / referinta",self.clock)
        self.ui=self.spin(timing,"Unit interval UI (ps)",400,0.001,1e15,6)
        self.divisions=self.integer(timing,"UI pe perioada clock",1,1,128)
        self.clock_threshold=self.spin(timing,"Prag clock (V)",0,-1e9,1e9,6)
        self.clock_hysteresis=self.spin(timing,'Histerezis clock extern (%)',10,0,30,1)
        self.clock_hysteresis.setToolTip('Confirma frontul clock-ului intre pragurile inferior/superior, pastrand timpul interpolat la pragul central. 10% inseamna +/-10% din amplitudinea 5/95%. 0 reproduce detectorul vechi. Nu netezeste clock-ul si nu recupereaza clock din date.')
        self.clock_auto=Q.QCheckBox("Prag clock automat (5/95%)"); self.clock_auto.setChecked(True); timing.addRow(self.clock_auto)
        self.clock_model=self.combo(timing,'Recuperare clock extern',CLOCK_MODELS,RAW_CLOCK)
        self.pll_fn=self.spin(timing,'PLL fn — frecventa naturala (MHz)',1.5,.001,20,4)
        self.pll_damping=self.spin(timing,'PLL amortizare (zeta)',.707,.2,5,3)
        self.pll_fn.setToolTip('Model personalizat Type II, ordin 2. fn este frecventa naturala, nu banda -3 dB. Copiaza valorile din osciloscop. Implicit 1,5 MHz este o configuratie software, nu un preset normativ PCIe.')
        self.clock_summary=Q.QLabel('Selecteaza referinta externa C2 pentru estimarea clock-ului si ratei.')
        self.clock_summary.setWordWrap(True);timing.addRow(self.clock_summary)
        self.gen3_external_preset=Q.QPushButton('PCIe Gen3 / clock extern 100 MHz')
        timing.addRow(self.gen3_external_preset);self.gen3_external_preset.clicked.connect(self.apply_gen3_external_preset)
        self.offset=self.spin(timing,"Decalaj semnal ales (ps)",0,-1e18,1e18,6)
        self.align_button=Q.QPushButton("Aliniaza primul front la referinta"); self.align_button.clicked.connect(self.align); timing.addRow(self.align_button)
        self.auto_start_button=Q.QPushButton("Muta primul front al semnalului la 0")
        self.auto_start_button.setToolTip("Detecteaza automat primul front al waveform-ului selectat si aplica un decalaj doar acestui canal; nu necesita un al doilea semnal.")
        self.auto_start_button.clicked.connect(self.align_selected_start); timing.addRow(self.auto_start_button)
        explain=Q.QLabel("Pastrarea timpilor originali este sincronizarea corecta pentru capturi cu acelasi trigger. Alinierea primului front aplica doar un decalaj; nu este clock recovery.")
        explain.setWordWrap(True); timing.addRow(explain)
        self.vref=self.spin(timing,"Vref / prag date (V)",0,-1e9,1e9,6)
        self.eye_center=self.spin(timing,"Centru masurare eye (ps)",200,-1e18,1e18,6)
        self.eye_interpolation=LocalizedComboBox()
        self.eye_interpolation.addItem("Liniara (compatibilitate)","linear")
        self.eye_interpolation.addItem("PCHIP (fara overshoot)","pchip")
        self.eye_interpolation.setCurrentIndex(1)
        self.eye_interpolation.setToolTip("Model pentru crossing-uri si MinEyeHeight pe waveform original. PCHIP pastreaza forma si monotonia; nu filtreaza punctele si nu modifica grila afisata.")
        timing.addRow("Interpolare masuratori eye",self.eye_interpolation)
        self.eye_interpolation.currentIndexChanged.connect(self.schedule)
        self.eye_auto_measure=Q.QCheckBox("Referinte automate eye (crossing + centru)")
        self.eye_auto_measure.setChecked(True)
        self.eye_auto_measure.setToolTip("Pe waveform original: intersectia fazelor medii rising/falling si centrul UI. Debifeaza pentru Vref si centru manuale. Metoda proprie, fara rafinarea privata AEDT.")
        timing.addRow(self.eye_auto_measure)
        self.eye_auto_measure.toggled.connect(self.schedule)
        self.occupancy=self.spin(timing,"Populatie minima ocupata",1,1e-12,1e15,6)

        masks=tab("Masca")
        self.preset=LocalizedComboBox(); self.preset.addItems([p["name"] for p in PRESETS]); masks.addRow("Referinta",self.preset)
        self.mask_enabled=Q.QCheckBox("Afiseaza si verifica masca"); masks.addRow(self.mask_enabled)
        self.shape=self.combo(masks,"Forma",["diamond","rectangle"])
        self.mask_width=self.spin(masks,"Latime masca (ps)",160,0.001,1e18,6)
        self.mask_height=self.spin(masks,"Inaltime masca (mV)",175,0.001,1e12,6)
        self.mask_cx=self.spin(masks,"Centru masca X (ps)",200,-1e18,1e18,6)
        self.mask_cy=self.spin(masks,"Centru masca Y (V)",0,-1e9,1e9,6)
        self.mask_context=Q.QLabel(PRESETS[0]["context"]); self.mask_context.setWordWrap(True); masks.addRow(self.mask_context)
        self.test_context=Q.QLineEdit(); masks.addRow("Punct test / conditii",self.test_context)
        for label,fun in [("Importa masca JSON",self.import_mask),("Exporta masca JSON",self.export_mask)]:
            b=Q.QPushButton(label); b.clicked.connect(fun); masks.addRow(b)
        self.preset.currentIndexChanged.connect(self.apply_mask_preset)
        note=Q.QLabel("Rezultatul priveste masca selectata si datele incarcate. Nu certifica PCI-SIG / JEDEC / IEEE. Preset-urile publice sunt referinte cu context, nu limite universale.")
        note.setWordWrap(True); masks.addRow(note)

        style=tab("Aspect")
        self.render_style=self.combo(style,"Redare",STYLES,"Trase fine")
        self.smoothing=self.spin(style,"Finete densitate / persistenta",.65,0,3,2)
        self.contrast=self.spin(style,"Saturatie la percentila",99.5,50,100,2)
        self.sample_points=Q.QCheckBox("Arata esantioanele (la zoom)"); style.addRow(self.sample_points)
        style_note=Q.QLabel("Trase fine uneste liniar esantioanele din waveform, fara a ingrosa celulele. Necesita fisierele Population generate cu trase. Celule exacte verifica grila originala; masuratorile raman nefiltrate.")
        style_note.setWordWrap(True); style.addRow(style_note)
        self.title=Q.QLineEdit("Signal analysis"); style.addRow("Titlu grafic",self.title)
        self.xlabel=Q.QLineEdit("Timp"); style.addRow("Eticheta X",self.xlabel)
        self.ylabel=Q.QLineEdit("Tensiune"); style.addRow("Eticheta Y",self.ylabel)
        self.xfont=self.integer(style,"Font axa X",11,6,72)
        self.yfont=self.integer(style,"Font axa Y",11,6,72)
        self.mfont=self.integer(style,"Font markere",10,6,72)
        self.title_font=self.integer(style,'Font titlu',10 if self.embedded else 14,6,40)
        self.legend_font=self.integer(style,'Font legenda',9,6,72)
        self.table_font=self.integer(style,'Font text tabel (px; 0 = automat)',0,0,40);self.table_font.setSpecialValueText('Automat')
        self.table_font.valueChanged.connect(self.apply_table_preferences)
        table_button=Q.QPushButton('Fonturi si continut tabel');table_button.setIcon(icon('table'));table_button.clicked.connect(self.show_table_settings);style.addRow(table_button)
        self.dpi=self.integer(style,"Rezolutie export (DPI)",300,72,600)
        self.cmap=self.combo(style,"Paleta eye",["turbo","Spectrum osciloscop","viridis","inferno","plasma","cividis"])
        refresh=Q.QPushButton("Actualizeaza graficul"); refresh.clicked.connect(self.schedule); style.addRow(refresh)

        main=Q.QSplitter(QtCore.Qt.Vertical);self.plot_details_splitter=main; split.addWidget(main)
        plot=Q.QWidget();plot.setObjectName("plotCard"); pl=Q.QVBoxLayout(plot); pl.setContentsMargins(6,6,6,6)
        self.figure=Figure(figsize=(10,6),dpi=120,facecolor="#101722",layout="constrained")
        self.canvas=SafeFigureCanvasQTAgg(self.figure)
        self.toolbar=StudioToolbar(self.canvas,self)
        reset_action=self.toolbar.addAction(icon("reset"),"Reset zoom",self.reset_view)
        reset_action.setToolTip("Incadreaza canalul activ pe X si Y")
        self.toolbar.widgetForAction(reset_action).setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        pl.addWidget(self.toolbar); pl.addWidget(self.canvas,1)
        main.addWidget(plot)
        self.details=Q.QTabWidget(); main.addWidget(self.details); main.setSizes([520,380]); split.setSizes([430,1050])
        self.characteristics=CharacteristicsPanel()
        self.characteristics.configure.clicked.connect(self.show_table_settings)
        self.details.addTab(self.characteristics,"Legenda / caracteristici")
        self.characteristics.model.currentIndexChanged.connect(self.schedule)
        self.metric_table=MeasurementTable(0,2); self.metric_table.setHorizontalHeaderLabels(["Masuratoare","Valoare"])
        self.metric_table.horizontalHeader().setStretchLastSection(True); self.metric_table.setEditTriggers(Q.QAbstractItemView.NoEditTriggers)
        self.details.addTab(self.metric_table,"Masuratori")
        self.marker_table=Q.QTableWidget(0,4); self.marker_table.setHorizontalHeaderLabels(["Nume / etichetă","Timp (ns)","Tensiune (V)","În legendă"])
        self.marker_table.horizontalHeader().setStretchLastSection(True); self.marker_table.cellChanged.connect(self.edit_marker)
        marker_panel=Q.QWidget(); ml=Q.QVBoxLayout(marker_panel); ml.addWidget(self.marker_table)
        delete=Q.QPushButton("Sterge markerul selectat"); delete.clicked.connect(self.remove_marker); ml.addWidget(delete)
        self.details.addTab(marker_panel,"Markere / delta")
        self.log=Q.QPlainTextEdit(); self.log.setReadOnly(True); self.details.addTab(self.log,"Jurnal / surse")
        self.statusBar().showMessage("Importa un CSV sau deschide exemplele.")
        self.render_style.currentIndexChanged.connect(self.update_render_controls)
        self.clock.currentIndexChanged.connect(self.update_clock_controls)
        self.clock_model.currentIndexChanged.connect(self.update_clock_controls)
        for w in [self.mode,self.xunit,self.yunit,self.shape,self.cmap,self.clock,self.clock_model,self.render_style,self.eye_colors]:
            w.currentIndexChanged.connect(self.schedule)
        for w in [self.auto_view,self.auto_y,self.log_density,self.signal_guides,self.eye_overlay,self.mask_enabled,self.clock_auto,self.sample_points]:
            w.toggled.connect(self.schedule)
        for w in [self.center,self.tdiv,self.binx,self.biny,self.ui,self.divisions,self.clock_threshold,self.clock_hysteresis,self.pll_fn,self.pll_damping,
                  self.vref,self.eye_center,self.occupancy,self.mask_width,self.mask_height,self.mask_cx,self.title_font,self.legend_font,
                  self.mask_cy,self.xfont,self.yfont,self.mfont,self.smoothing,self.contrast,self.ycenter,self.vdiv]:
            w.valueChanged.connect(self.schedule)
        self.offset.valueChanged.connect(self.change_offset)
        for w in [self.title,self.xlabel,self.ylabel]:
            w.editingFinished.connect(self.schedule)
        self.marker_mode.toggled.connect(self.toggle_marker)
        self.roi_mode.toggled.connect(self.toggle_roi)
        self.settings_search.textChanged.connect(self.search_settings)
        self.canvas.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.canvas.customContextMenuRequested.connect(self.plot_context_menu)
        self.canvas.mpl_connect("button_press_event",self.press)
        self.canvas.mpl_connect("motion_notify_event",self.motion)
        self.canvas.mpl_connect("button_release_event",self.release)
        self.canvas.mpl_connect("scroll_event",self.scroll)
        from .view_controls import build_display_panel
        build_display_panel(self,sl,channel_group)
        from .sparameter_customization import CanvasInteractions
        self.sparam_interactions=CanvasInteractions(self)
        if self.embedded:
            header.hide()
            for i in range(actions.count()):actions.itemAt(i).widget().hide()
            self.validation_banner.hide();self.details.hide();self.settings_widget.hide()
            self.statusBar().hide();layout.setContentsMargins(0,0,0,0);layout.setSpacing(0)
            main.setSizes([1000,0]);split.setSizes([0,1000])
            for box,value in ((self.xfont,9),(self.yfont,9),(self.mfont,8)):
                box.blockSignals(True);box.setValue(value);box.blockSignals(False)
        self.center.valueChanged.connect(self.manual_x_scale)
        self.tdiv.valueChanged.connect(self.manual_x_scale)
        self.ycenter.valueChanged.connect(self.manual_y_scale)
        self.vdiv.valueChanged.connect(self.manual_y_scale)

    def show_ber_analysis(self):
        if self.selected() is None or self.mode.currentText()!="Eye diagram":
            Q.QMessageBox.information(self,tr("Analiza BER"),tr("Selecteaza un canal si afisarea Eye diagram pentru analiza BER."));return
        self.render_timer.stop();self.render()
        if self.cached_eye is None:return
        from .ber_dialog import BERDialog
        dialog=BERDialog(self)
        try:dialog.exec()
        finally:dialog.deleteLater()

    def search_settings(self,query):
        if query and self._section_search_state is None:
            self._section_search_state={name:s.header.isChecked() for name,s in self.settings_sections.items()}
        for name,section in self.settings_sections.items():
            section.setVisible(not query or section.matches(query))
            if query:section.set_expanded(True)
            elif self._section_search_state is not None:section.set_expanded(self._section_search_state[name])
        if query:self.display_panel.select_matching_tab(query)
        if not query:self._section_search_state=None
        self.display_panel.resize_to_page()

    def plot_context_menu(self,position):
        menu=Q.QMenu(self)
        for glyph,label,callback in [('axes','Vizualizare',self.show_view_controls),
                                     ('reset','Reset vizualizare',self.reset_display_settings),
                                     ('home','Reset zoom / Incadreaza canalul activ',self.reset_view),
                                     ('axes','Scari comune / Min, Max, Pas',self.show_axis_scales),
                                     ('export','Export',self.export_image)]:
            menu.addAction(icon(glyph),tr(label),callback)
        menu.addSeparator()
        menu.addAction(tr('Incadreaza numai X'),lambda:self.auto_view.setChecked(True))
        menu.addAction(tr('Incadreaza numai Y'),lambda:self.auto_y.setChecked(True))
        menu.exec(self.canvas.mapToGlobal(position))

    def manual_x_scale(self):
        if not self.refreshing:self.auto_view.setChecked(False)

    def manual_y_scale(self):
        if not self.refreshing:self.auto_y.setChecked(False)

    def remember_axis_limits(self,axis,changed_axes=None):
        """Track native axes edits, pan and zoom before a new render replaces Axes."""
        if self.refreshing or self.selected() is None:return
        changed_axes=self.ax if changed_axes is None else changed_axes
        limits=getattr(changed_axes,'get_'+axis+'lim')()
        previous=getattr(changed_axes,'_studio_limits',{}).get(axis)
        if previous is not None and tuple(limits)==previous:return
        if self.selected().kind=='sparameter':
            low,high=map(float,limits)
            if math.isfinite(low) and math.isfinite(high) and low<high:
                data=self.selected();setattr(data,'sparam_auto_'+axis,False)
                setattr(data,'sparam_'+axis+'_min'+('_ghz' if axis=='x' else ''),low)
                setattr(data,'sparam_'+axis+'_max'+('_ghz' if axis=='x' else ''),high)
                self.sync_channel_controls(data)
            return
        unit=TIME_SCALES[self.xunit.currentText()]/1e-9 if axis=='x' else VOLT_SCALES[self.yunit.currentText()]
        low,high=(float(value)*unit for value in limits)
        if not math.isfinite(low) or not math.isfinite(high) or low>=high:return
        changed_axes._studio_limits=getattr(changed_axes,'_studio_limits',{})
        changed_axes._studio_limits[axis]=tuple(limits)
        centre,division=(self.center,self.tdiv) if axis=='x' else (self.ycenter,self.vdiv)
        self.refreshing=True
        try:
            centre.setValue((low+high)/2);division.setValue((high-low)/10)
            (self.auto_view if axis=='x' else self.auto_y).setChecked(False)
        finally:self.refreshing=False
        if changed_axes is not self.ax:self.schedule()

    def show_view_controls(self):
        from .view_controls import ViewControlsDialog
        dialog=ViewControlsDialog(self);dialog.exec();dialog.deleteLater()

    def reset_display_settings(self):
        """Reset appearance for this graph, never source/analysis parameters."""
        was_refreshing=self.refreshing;self.refreshing=True
        try:
            for index,data in enumerate(self.signals):
                data.opacity=1.;data.line_width=1.25;data.line_style='-';data.color=COLORS[index%len(COLORS)]
                data.fine_eye=False;data.eye_heatmap=False;data.eye_cleanup=False;data.eye_transition_view=DIRECTION_MODES[0];data.eye_persistence_ns=0.;data.eye_persistence_position=50.
                data.eye_cleanup_strength=50.;data.eye_cleanup_mode='Contur curat';data.eye_background=20.
                data.eye_resolution=2;data.eye_publication_quality=False;data.eye_clarity_cache={}
                data.eye_tone_enabled=False;data.eye_tone_preserve=True;data.eye_tone_floor=2.;data.eye_tone_gamma=.7;data.eye_tone_exposure=100.
                for field in BAND_FIELDS:setattr(data,field,100.)
                data.eye_noise_action='Estompeaza';data.eye_signal_threshold=.25;data.eye_noise_opacity=.08;data.eye_model_band_percent=4.5;data.eye_probability_cache={}
                self.refresh_channel_item(index)
            self.eye_time_shift_s=0.
            self.eye_zero_time.setChecked(False);self.eye_zero_voltage.setChecked(False)
            self.show_density_notice.setChecked(True)
            self.eye_overlay.setChecked(False);self.eye_colors.setCurrentText(EYE_COLORS[0])
            self.xunit.setCurrentText('ns');self.yunit.setCurrentText('V')
            self.center.setValue(0);self.tdiv.setValue(1);self.ycenter.setValue(0);self.vdiv.setValue(.1)
            self.auto_view.setChecked(True);self.auto_y.setChecked(True);self.axis_tick_steps=dict(x_ns=0.,y_v=0.)
            self.log_density.setChecked(True)
            self.render_style.setCurrentText('Trase fine');self.smoothing.setValue(.65);self.contrast.setValue(99.5)
            self.cmap.setCurrentText('turbo');self.sample_points.setChecked(False)
            for name,value in dict(xfont=11,yfont=11,mfont=10,title_font=10 if self.embedded else 14,legend_font=9,table_font=0).items():getattr(self,name).setValue(value)
            self.title.setText('Signal analysis');self.xlabel.setText('Timp');self.ylabel.setText('Tensiune')
            if self.selected():self.sync_channel_controls(self.selected())
        finally:self.refreshing=was_refreshing
        self.render_timer.stop();self.render()
        self.statusBar().showMessage(tr("Vizualizare resetata: datele si setarile de masurare sunt pastrate."))

    def reset_view(self):
        if self.selected() is None:
            self.statusBar().showMessage("Selecteaza canalul pe care vrei sa-l incadrezi.");return
        self.axis_tick_steps=dict(x_ns=0.,y_v=0.)
        self._fit_active_only=True
        self.auto_view.setChecked(True);self.auto_y.setChecked(True)
        if hasattr(self,"render_timer"):self.render_timer.stop()
        self.render()

    def show_axis_scales(self):
        if not self.selected():
            self.statusBar().showMessage("Selecteaza un semnal pentru configurarea scarilor.");return
        if self.selected().kind=='sparameter' and hasattr(self,'quick_tools'):
            self.quick_tools.show_limits();return
        sources=self.axis_sources_provider() if self.axis_sources_provider else ()
        AxisScalesDialog(self,sources=sources,title=self.axis_scales_title).exec()

    def show_table_settings(self):
        from .table_preferences_dialog import TablePreferencesDialog
        TablePreferencesDialog(self).exec()

    def apply_table_preferences(self,*_):
        if not hasattr(self,'metric_table'):return
        self.characteristics.table_preferences=self.table_preferences
        self.refresh_table_views()

    def show_eye_window(self):
        if self.selected() is None or self.selected().kind!='eye':
            self.statusBar().showMessage('Selecteaza un eye-grid cu Population. Pentru waveform foloseste Creare Population.');return
        from .eye_window_dialog import EyeWindowDialog
        EyeWindowDialog(self).exec()

    def eye_palette(self, signal):
        if self.eye_colors.currentText()=="Densitati colorate CH":
            rgb=np.array(to_rgb(signal.color))
            return LinearSegmentedColormap.from_list(f"CH{signal.channel}",[rgb*.16,rgb, .7+.3*rgb])
        return self.cmap.currentText()

    def clock_pll_config(self):
        if self.clock_model.currentText()!=PLL_CLOCK:return None
        return dict(natural_frequency_hz=self.pll_fn.value()*1e6,damping=self.pll_damping.value())

    def update_clock_controls(self,*_):
        data=self.selected();clock=self.reference()
        available=data is not None and data.kind=='waveform' and clock is not None and clock is not data
        self.clock_model.setEnabled(available)
        for control in (self.pll_fn,self.pll_damping):control.setEnabled(available and self.clock_model.currentText()==PLL_CLOCK)

    def clock_recovery_report(self):
        clock=self.reference();data=self.selected()
        report=dict(mode=self.clock_model.currentText(),natural_frequency_hz=self.pll_fn.value()*1e6,
                    damping=self.pll_damping.value(),parameter_scope='Custom software PLL; not a standard/instrument preset',applied=False)
        if data is not None and data.kind=='waveform' and clock is not None and clock is not data:
            try:
                _,info=external_clock_reference(clock,None if self.clock_auto.isChecked() else self.clock_threshold.value(),
                                                self.clock_hysteresis.value()/100,self.clock_pll_config())
            except ValueError as error:
                report['error']=str(error)
                return report
            report.update(info);report['applied']=True;report['estimated_bit_rate_hz']=info['recovered_clock_hz']*self.divisions.value()
            report['nominal_bit_rate_hz']=1/(self.ui.value()*1e-12)
            return report
        return report

    def visual_eye_grid(self,signal,hist,xe,ye):
        style=self.render_style.currentText();chronological=False
        selected_direction=signal.kind=='waveform' and (signal.eye_transition_view!=DIRECTION_MODES[0] or signal.eye_persistence_ns>0) and style!='Celule exacte'
        persistence_key=(signal.eye_persistence_ns,signal.eye_persistence_position)
        if signal.kind=='waveform' and (style in ('Trase fine','Densitate continua') or selected_direction):
            clock=self.reference();clock=None if clock is signal else clock
            threshold=None if self.clock_auto.isChecked() else self.clock_threshold.value()
            key=(id(signal.t),id(signal.v),signal.offset,self.ui.value(),id(clock),
                 clock.offset if clock else 0.,self.divisions.value(),threshold,self.clock_hysteresis.value()/100,self.clock_pll_config())
            cache=signal.eye_trace_cache;current=cache.get('key')==key
            need_selection=selected_direction and (not current or cache.get('direction')!=signal.eye_transition_view or cache.get('persistence_key')!=persistence_key)
            if not current or need_selection:
                ui=self.ui.value()*1e-12
                phase,voltage,_=fold_points(signal,ui,clock,self.divisions.value(),threshold,self.clock_hysteresis.value()/100,self.clock_pll_config())
                times=signal.t+signal.offset
                if clock is not None:
                    edges,_=external_clock_reference(clock,threshold,self.clock_hysteresis.value()/100,self.clock_pll_config())
                    times=times[(times>=edges[0])&(times<edges[-1])]
                if not current:
                    grid=build_folded_trace_display(phase,voltage,ui=ui,source_times=times)
                    signal.eye_trace_cache={'key':key,'grid':grid};cache=signal.eye_trace_cache
                if need_selection:
                    mask=np.ones(len(phase)-1,dtype=bool);info={};window={}
                    if signal.eye_transition_view!=DIRECTION_MODES[0]:
                        direction='falling' if signal.eye_transition_view==DIRECTION_MODES[1] else 'rising'
                        mask,info=transition_segments(times,voltage,ui,direction)
                    if signal.eye_persistence_ns>0:
                        window_mask,window=persistence_segments(times,*persistence_key)
                        mask&=window_mask
                    selected=build_folded_trace_display(phase,voltage,ui=ui,source_times=times,segment_mask=mask)
                    if not np.any(selected['hist']):raise ValueError('Nu sunt segmente in selectia aleasa. Foloseste Toate tranzitiile si persistenta 0.')
                    selected.update(persistence_info=window,transition_selection_info=info,
                                    occupied_y_bounds=self.visual_eye_voltage_bounds(cache['grid']))
                    if signal.eye_transition_view!=DIRECTION_MODES[0]:selected['transition_selection']=signal.eye_transition_view
                    cache.update(direction=signal.eye_transition_view,persistence_key=persistence_key,direction_grid=selected)
            grid=cache['direction_grid'] if selected_direction else cache['grid'];chronological=True
        elif signal.eye_display is not None and style in ('Trase fine','Densitate continua'):
            grid=signal.eye_display;chronological=True
        elif signal.kind=='eye':grid=native_grid(signal)
        else:grid=dict(hist=hist,xe=xe,ye=ye)
        if style=='Densitate continua' or chronological:
            return attach_tone(signal,dict(grid,publication_quality=True,continuous_density=not chronological,
                        chronological_traces=chronological,continuous_softness=self.smoothing.value()))
        return grid if style=='Celule exacte' else attach_tone(signal,presentation_grid(signal,grid))

    def eye_display_shift(self,signal=None):
        signal=signal or self.selected()
        if signal is None or self.mode.currentText()!="Eye diagram":return 0.,0.
        dx=self.eye_time_shift_s;dy=0.
        if self.render_style.currentText()=="Celule exacte":return dx,dy
        if self.eye_zero_time.isChecked():
            if signal.kind=="eye":
                centre=signal.initial_view.get('eye_center_ps',(float(signal.t.min())+float(signal.t.max()))*.5e12)*1e-12
                dx+=-centre-signal.offset
            else:dx+=-self.ui.value()*1e-12/2
        if self.eye_zero_voltage.isChecked():
            if signal.eye_reference_v is None:
                if signal.kind=="eye":
                    grid=native_grid(signal);weights=grid['hist'].sum(axis=1,dtype=float);cdf=np.cumsum(weights)
                    if not len(cdf) or cdf[-1]<=0:raise ValueError("Canal fara populatie pentru referinta Y.")
                    rows=np.searchsorted(cdf,np.array([.05,.95])*cdf[-1]);volts=(grid['ye'][:-1]+grid['ye'][1:])/2
                    low,high=volts[rows]
                else:low,high=np.percentile(signal.v,[5,95])
                signal.eye_reference_v=float((low+high)/2)
            dy=-signal.eye_reference_v
        return dx,dy

    def set_eye_time_shift(self,shift):
        if self.selected() is None or self.mode.currentText()!="Eye diagram":
            self.statusBar().showMessage(tr("Selecteaza un eye diagram pentru deplasarea referintei X."));return
        shift=float(shift)
        if not np.isfinite(shift):raise ValueError("Referinta temporala invalida.")
        delta=shift-self.eye_time_shift_s
        was_refreshing=self.refreshing;self.refreshing=True
        try:
            self.eye_time_shift_s=shift
            # Manual limits are stored in displayed coordinates. Translate
            # their centre as well, preserving width, tick step and Y limits.
            self.center.setValue(self.center.value()+delta*1e9)
        finally:self.refreshing=was_refreshing
        self.schedule()

    def shift_eye_start_to_zero(self):
        if self.selected() is None or self.mode.currentText()!="Eye diagram":
            self.statusBar().showMessage(tr("Selecteaza un eye diagram pentru deplasarea referintei X."));return
        self.render_timer.stop();self.render()
        if 'status' in self.metrics:return
        left=self.ax.get_xlim()[0]*TIME_SCALES[self.xunit.currentText()]
        self.set_eye_time_shift(self.eye_time_shift_s-left)

    @staticmethod
    def visual_eye_voltage_bounds(grid):
        if 'occupied_y_bounds' not in grid:
            occupied=np.flatnonzero(np.any(grid['hist']>0,axis=1))
            lo=grid['ye'][occupied[0]];hi=grid['ye'][occupied[-1]+1];pad=(hi-lo)*.035
            grid['occupied_y_bounds']=(lo-pad,hi+pad)
        return grid['occupied_y_bounds']

    def prepare_eye_comparison(self):
        selected=self.selected()
        if selected is None:return
        self.refreshing=True
        for i,signal in enumerate(self.signals):
            if signal.visible or signal is selected:
                signal.color=COLORS[i%len(COLORS)];signal.opacity=.7
                signal.fine_eye=signal.kind=="eye" and signal.eye_display is None
                self.refresh_channel_item(i)
        self.eye_colors.setCurrentText("Comparatie clara CH");self.render_style.setCurrentText("Trase fine")
        self.overlay_channels=True;self.eye_overlay.setChecked(True)
        self.eye_zero_time.setChecked(True);self.eye_zero_voltage.setChecked(True)
        self.channel_fine_eye.setChecked(selected.fine_eye)
        self.channel_opacity.setValue(70);self.refreshing=False;self.schedule()

    def set_eye_palette_for_visible(self,enabled):
        selected=self.selected()
        if selected is None:return
        self.refreshing=True
        for signal in self.signals:
            if signal.kind=='eye' and (signal.visible or signal is selected):signal.eye_heatmap=enabled
        self.eye_colors.setCurrentText('Comparatie clara CH')
        self.channel_eye_heatmap.setChecked(selected.eye_heatmap)
        self.refreshing=False;self.schedule()

    def align_eye_windows(self):
        reference=self.selected()
        if reference is None or reference.kind!="eye":return
        def centre(signal):return signal.initial_view.get("eye_center_ps",(float(signal.t.min())+float(signal.t.max()))*.5e12)*1e-12
        target=centre(reference)+reference.offset
        for signal in self.signals:
            if signal is reference or not signal.visible or signal.kind!="eye":continue
            a=reference.initial_view.get("ui_ps");b=signal.initial_view.get("ui_ps")
            if a and b and not math.isclose(a,b,rel_tol=1e-6):
                self.log.appendPlainText(signal.name+": aliniere omisa; UI diferit.");continue
            signal.offset=target-centre(signal)
            self.log.appendPlainText(f"{signal.name}: centru eye aliniat; offset X = {signal.offset*1e12:.6g} ps. Tensiunile sunt pastrate.")
        self.cached_eye=None;self.schedule()

    def eye_bins(self,data,ui,clock,bins=None):
        bins=bins or (self.binx.value(),self.biny.value())
        if data.kind=="waveform" and data.sample_step_s and clock is None:
            return (min(bins[0],max(2,int(round(ui/data.sample_step_s)))) ,bins[1])
        return bins

    @staticmethod
    def combo(form,label,values,default=None):
        box=LocalizedComboBox(); box.addItems(values)
        if default: box.setCurrentText(default)
        form.addRow(label,box); return box

    @staticmethod
    def spin(form,label,value,minimum,maximum,decimals,compact=False):
        box=ScaleSpinBox() if compact else Q.QDoubleSpinBox(); box.setDecimals(decimals); box.setRange(minimum,maximum)
        box.setValue(value); box.setKeyboardTracking(False); form.addRow(label,box); return box

    @staticmethod
    def integer(form,label,value,minimum,maximum):
        box=Q.QSpinBox(); box.setRange(minimum,maximum); box.setValue(value); box.setKeyboardTracking(False)
        form.addRow(label,box); return box

    def set_render_suspended(self,suspended):
        self.render_suspended=bool(suspended)
        if self.render_suspended:
            self.render_timer.stop();self.render_pending=True
            self.cached_eye=None;self.last_points=None
        elif self.render_pending:self.schedule()

    def schedule(self,*_):
        if self.refreshing:return
        if self.render_suspended:
            self.render_pending=True;return
        self.render_timer.start(180)

    def selected(self):
        row=self.list.currentRow()
        return self.signals[row] if 0<=row<len(self.signals) else None

    def save_active_view_state(self):
        data=self._active_signal
        if data is None:return
        data.view_state=dict(
            mode=self.mode.currentText(),xunit=self.xunit.currentText(),yunit=self.yunit.currentText(),
            auto_view=self.auto_view.isChecked(),center_ns=self.center.value(),time_div_ns=self.tdiv.value(),
            auto_y=self.auto_y.isChecked(),ycenter_v=self.ycenter.value(),volts_div=self.vdiv.value(),
            axis_tick_steps=dict(self.axis_tick_steps),log_density=self.log_density.isChecked(),signal_guides=self.signal_guides.isChecked(),
            eye_overlay=self.eye_overlay.isChecked(),eye_colors=self.eye_colors.currentText(),
            eye_time_shift_s=self.eye_time_shift_s,eye_zero_time=self.eye_zero_time.isChecked(),
            eye_zero_voltage=self.eye_zero_voltage.isChecked(),cmap=self.cmap.currentText(),
            render_style=self.render_style.currentText(),smoothing=self.smoothing.value(),
            contrast=self.contrast.value(),sample_points=self.sample_points.isChecked(),
            ui_ps=self.ui.value(),vref_v=self.vref.value(),eye_center_ps=self.eye_center.value(),
            clock_ui_divisions=self.divisions.value(),clock_auto=self.clock_auto.isChecked(),
            clock_threshold_v=self.clock_threshold.value(),clock_hysteresis=self.clock_hysteresis.value())
        from .configured_comparison import capture_channel_state
        data.view_state['configured']=capture_channel_state(self)

    def restore_channel_view_state(self,data):
        state=data.view_state if isinstance(data.view_state,dict) else {}
        if not state:return
        if state.get('configured'):
            from .configured_comparison import restore_channel_state
            restore_channel_state(self,state['configured'])
        self.mode.setCurrentText(state.get("mode",self.mode.currentText()))
        self.xunit.setCurrentText(state.get("xunit",self.xunit.currentText()))
        self.yunit.setCurrentText(state.get("yunit",self.yunit.currentText()))
        self.auto_view.setChecked(bool(state.get("auto_view",self.auto_view.isChecked())))
        self.center.setValue(float(state.get("center_ns",self.center.value())))
        self.tdiv.setValue(float(state.get("time_div_ns",self.tdiv.value())))
        self.auto_y.setChecked(bool(state.get("auto_y",self.auto_y.isChecked())))
        self.ycenter.setValue(float(state.get("ycenter_v",self.ycenter.value())))
        self.vdiv.setValue(float(state.get("volts_div",self.vdiv.value())))
        ticks=state.get("axis_tick_steps",{})
        if isinstance(ticks,dict):self.axis_tick_steps={k:float(ticks.get(k,0)) for k in ("x_ns","y_v")}
        self.log_density.setChecked(bool(state.get("log_density",self.log_density.isChecked())))
        self.signal_guides.setChecked(bool(state.get("signal_guides",self.signal_guides.isChecked())))
        self.eye_overlay.setChecked(bool(state.get("eye_overlay",self.eye_overlay.isChecked())))
        self.eye_colors.setCurrentText(state.get("eye_colors",self.eye_colors.currentText()))
        self.eye_time_shift_s=float(state.get("eye_time_shift_s",self.eye_time_shift_s))
        self.eye_zero_time.setChecked(bool(state.get("eye_zero_time",self.eye_zero_time.isChecked())))
        self.eye_zero_voltage.setChecked(bool(state.get("eye_zero_voltage",self.eye_zero_voltage.isChecked())))
        self.cmap.setCurrentText(state.get("cmap",self.cmap.currentText()))
        self.render_style.setCurrentText(state.get("render_style",self.render_style.currentText()))
        self.smoothing.setValue(float(state.get("smoothing",self.smoothing.value())))
        self.contrast.setValue(float(state.get("contrast",self.contrast.value())))
        self.sample_points.setChecked(bool(state.get("sample_points",self.sample_points.isChecked())))
        self.ui.setValue(float(state.get("ui_ps",self.ui.value())))
        self.vref.setValue(float(state.get("vref_v",self.vref.value())))
        self.eye_center.setValue(float(state.get("eye_center_ps",self.eye_center.value())))
        self.divisions.setValue(int(state.get("clock_ui_divisions",self.divisions.value())))
        self.clock_auto.setChecked(bool(state.get("clock_auto",self.clock_auto.isChecked())))
        self.clock_threshold.setValue(float(state.get("clock_threshold_v",self.clock_threshold.value())))
        self.clock_hysteresis.setValue(float(state.get("clock_hysteresis",self.clock_hysteresis.value())))

    def activate_clicked_signal(self,item):
        row=self.list.row(item)
        if row>=0 and row!=self.list.currentRow():
            self.list.setCurrentRow(row)

    def reference(self):
        index=self.clock.currentData()
        return self.signals[index] if index is not None and 0<=index<len(self.signals) else None

    @staticmethod
    def _is_sparameter_path(path):
        return is_sparameter_file(path)

    def _load_sparameter_data(self,path):
        parsed=load_sparameter_file(path)
        if not parsed.available_parameters: raise ValueError("CSV-ul S-parameter nu are un parametru detectabil.")
        row,col=parsed.available_parameters[0];values=parsed.values[:,row,col]
        label=parsed.label(row,col);freq=np.asarray(parsed.frequency_hz,dtype=float)
        magnitude=20*np.log10(np.maximum(np.abs(values),1e-15))
        validation=validate_sparameter_data(freq,parsed.values)
        stat=Path(path).stat()
        source_signature=dict(path=str(Path(path).resolve()),size_bytes=int(stat.st_size),mtime_ns=int(stat.st_mtime_ns))
        note=f"S-parameter detectat automat: {label}; domeniu {freq[0]/1e9:g}–{freq[-1]/1e9:g} GHz."
        if validation['warnings']:
            note += " Atenție: " + "; ".join(validation['warnings']) + "."
        data=SignalData(name=f"{Path(path).stem} — {label}",path=str(Path(path).resolve()),kind="sparameter",
                        t=freq,v=magnitude,w=np.ones(len(freq)),note=note,
                        import_options=dict(kind="sparameter",parameter=label,validation=validation,source_signature=source_signature,z0=float(parsed.z0)),sparam_values=values,sparam_matrix=parsed.values.copy(),sparam_raw_values=parsed.values.copy(),sparam_parameter=label,sparam_z0=float(parsed.z0),
                        sparam_marker_freq_ghz=float(freq[0]/1e9))
        data.note=note
        data.initial_view={"mode":"Semnal in timp"}
        return data

    def deembed_2xthru(self):
        source=self.selected()
        if source is None or source.kind!='sparameter':
            self.statusBar().showMessage('Selectează un canal S-parameter înainte de de-embedding.');return
        path,_=Q.QFileDialog.getOpenFileName(self,'Alege standardul 2xThru','','Touchstone (*.s*p *.S*P);;Toate (*)')
        if not path:return
        try:
            parsed=load_sparameter_file(path)
            if len(parsed.frequency_hz)!=len(source.t) or not np.allclose(parsed.frequency_hz,source.t,rtol=1e-8,atol=1e-3):
                raise ValueError('2xThru trebuie să aibă aceeași grilă de frecvență ca măsurarea.')
            match=re.search(r'S\s*([0-9]+)\s*([0-9]+)',source.sparam_parameter or '')
            row,col=(int(match.group(1))-1,int(match.group(2))-1) if match else (1,0)
            if (row,col) not in parsed.available_parameters:raise ValueError(f'2xThru nu conține parametrul S{row+1}{col+1}.')
            if source.sparam_raw_values is None:source.sparam_raw_values=np.asarray(source.sparam_values,dtype=complex).copy()
            corrected,info=deembed_2xthru(np.asarray(source.sparam_raw_values,dtype=complex),parsed.values,float(source.sparam_z0))
            source.sparam_values=corrected[:,row,col];source.sparam_deembedding=dict(info,fixture_path=str(Path(path).resolve()),parameter=source.sparam_parameter)
            source.sparam_matrix=corrected
            source.import_options['deembedding']=source.sparam_deembedding.copy();self.cached_eye=None;self.schedule()
            self.statusBar().showMessage(f"2xThru aplicat: {Path(path).name} | condiționare maximă {info['max_half_condition']:.3g}")
        except Exception as exc:self.error(exc)

    def reset_deembedding(self):
        source=self.selected()
        if source is None or source.kind!='sparameter' or source.sparam_raw_values is None:return
        source.sparam_matrix=np.asarray(source.sparam_raw_values,dtype=complex).copy();source.sparam_values=source.sparam_matrix[:,self._sparam_indices(source.sparam_parameter)[0],self._sparam_indices(source.sparam_parameter)[1]];source.sparam_deembedding={};source.import_options.pop('deembedding',None);self.cached_eye=None;self.schedule();self.statusBar().showMessage('De-embedding resetat; se folosesc datele raw.')

    @staticmethod
    def _sparam_indices(label):
        match=re.search(r'S\s*([0-9]+)\s*([0-9]+)',label or '')
        return (int(match.group(1))-1,int(match.group(2))-1) if match else (1,0)

    def load_path(self,path,options=None,restore=None):
        self.loading+=1; self.statusBar().showMessage("Se incarca: "+str(path))
        def work():
            try:
                data=self._load_sparameter_data(path) if self._is_sparameter_path(path) else link_population_source(load_signal(path,**(options or {})))
                self.results.put((data,restore,None))
            except Exception as exc:
                from .runtime_diagnostics import import_error
                import_error()
                message='Memorie insuficientă pentru import. Închide canalele nefolosite și reîncearcă.' if isinstance(exc,MemoryError) else str(exc)
                self.results.put((None,None,message))
        self.loader.submit(work)

    def import_files(self):
        paths,_=Q.QFileDialog.getOpenFileNames(self,"Importa semnale","","Date (*.csv *.CSV *.tsv *.txt);;Toate (*)")
        for path in paths:
            if self._is_sparameter_path(path):
                self.load_path(path);continue
            try: dialog=ImportDialog(path,self)
            except Exception as exc: self.error(exc); continue
            if dialog.exec()==Q.QDialog.Accepted: self.load_path(path,dialog.options())

    def poll(self):
        try:
            while True:
                data,restore,error=self.results.get_nowait(); self.loading-=1
                if error: self.error(error); continue
                if restore:
                    data.offset=restore.get("offset_s",0); data.name=restore.get("name",data.name)
                    data.visible=restore.get("visible",True)
                    data.channel=int(restore.get("channel",0))
                    data.opacity=float(restore.get("opacity",1))
                    data.color=restore.get("color","")
                    data.role=restore.get("role","Nespecificat")
                    data.line_style=restore.get("line_style","-")
                    data.line_width=restore.get("line_width",1.25)
                    data.fine_eye=bool(restore.get("fine_eye",False))
                    data.eye_heatmap=bool(restore.get("eye_heatmap",False))
                    data.eye_cleanup=bool(restore.get("eye_cleanup",False))
                    data.eye_cleanup_strength=float(np.clip(restore.get("eye_cleanup_strength",50),0,100))
                    data.eye_resolution=max(1,min(3,int(restore.get("eye_resolution",2))))
                    mode=restore.get("eye_cleanup_mode","Contur curat")
                    data.eye_cleanup_mode=mode if mode in CLARITY_MODES else "Contur curat"
                    data.eye_background=float(np.clip(restore.get("eye_background",20),0,70))
                    data.eye_publication_quality=bool(restore.get("eye_publication_quality",False))
                    data.eye_tone_enabled=bool(restore.get('eye_tone_enabled',False))
                    data.eye_tone_preserve=restore.get('eye_tone_preserve',True) is not False
                    data.eye_transition_view=restore.get('eye_transition_view') if restore.get('eye_transition_view') in DIRECTION_MODES else DIRECTION_MODES[0]
                    from .eye_appearance import apply as apply_appearance
                    apply_appearance(data,{k:restore[k] for k in ('eye_tone_floor','eye_tone_gamma','eye_tone_exposure','eye_persistence_ns','eye_persistence_position',*BAND_FIELDS) if k in restore})
                    data.eye_noise_action=restore.get('eye_noise_action','Estompeaza')
                    if data.eye_noise_action not in NOISE_ACTIONS:data.eye_noise_action='Estompeaza'
                    for field,default,lo,hi in [('eye_signal_threshold',.25,.01,.99),('eye_noise_opacity',.08,0.,1.),('eye_model_band_percent',4.5,.5,12.)]:
                        try:value=float(restore.get(field,default))
                        except (TypeError,ValueError):value=default
                        setattr(data,field,max(lo,min(hi,value)) if np.isfinite(value) else default)
                    data.initial_view=dict(restore.get("initial_view",{}),**data.initial_view)
                    data.view_state=restore.get("view_state",{}) if isinstance(restore.get("view_state",{}),dict) else {}
                    data.ab_cursors=restore.get('ab_cursors',{}) if isinstance(restore.get('ab_cursors',{}),dict) else {}
                    for key,value in restore.items():
                        if key.startswith('sparam_') and key!='sparam_values' and hasattr(data,key):setattr(data,key,value)
                self.add_signal(data)
        except queue.Empty: pass
        if self.pending_session and self.loading==0:
            obj=self.pending_session;self.pending_session=None
            if len(self.signals)!=len(obj.get("sources",[])):
                obj["clock_index"]=-1
                self.log.appendPlainText("Sesiune incompleta: referinta clock dezactivata; verifica fisierele lipsa.")
            self.restore_controls(obj)

    def add_signal(self,data):
        if data.channel<1 or data.channel in {s.channel for s in self.signals}:
            data.channel=self.next_channel_id
        self.next_channel_id=max(self.next_channel_id,data.channel+1)
        if not QtGui.QColor(data.color).isValid():
            data.color=(COLORS[data.channel-1] if data.channel<=len(COLORS) else
                        QtGui.QColor.fromHsvF((data.channel*.61803398875)%1,.65,.95).name())
        data.opacity=min(1.,max(0.,data.opacity if math.isfinite(data.opacity) else 1.))
        if data.line_style not in LINE_STYLES.values():data.line_style="-"
        try:data.line_width=float(data.line_width)
        except (TypeError,ValueError):data.line_width=1.25
        data.line_width=min(5.,max(.3,data.line_width)) if math.isfinite(data.line_width) else 1.25
        self.signals.append(data)
        item=Q.QListWidgetItem()
        item.setFlags(item.flags()|QtCore.Qt.ItemIsUserCheckable)
        item.setCheckState(QtCore.Qt.Checked if data.visible else QtCore.Qt.Unchecked)
        self.list.addItem(item);self.refresh_channel_item(len(self.signals)-1)
        self.update_clock_list()
        self.list.setCurrentRow(len(self.signals)-1)
        self.log.appendPlainText(f"{data.name}: {len(data.t):,} puncte. {data.note}\n{data.path}")
        self.statusBar().showMessage(f"Incarcat: {data.name}, {len(data.t):,} puncte")
        self.source_added.emit(data)

    def update_clock_list(self):
        old=self.clock.currentData()
        self.clock.blockSignals(True); self.clock.clear(); self.clock.addItem("Fara clock extern",-1)
        for i,data in enumerate(self.signals):
            if data.kind=="waveform": self.clock.addItem(f"CH{data.channel} — {data.name}",i)
        idx=self.clock.findData(old); self.clock.setCurrentIndex(max(0,idx)); self.clock.blockSignals(False)

    def sync_channel_controls(self,data):
        """Refresh appearance widgets without changing measurement controls."""
        was_refreshing=self.refreshing;self.refreshing=True
        try:
            from .sparameter_customization import sync_controls
            sync_controls(self,data)
            self.line_width.setValue(data.line_width)
            self.channel_opacity.setValue(round(data.opacity*100))
            self.channel_role.setCurrentText(data.role)
            self.channel_line.setCurrentText(next((name for name,value in LINE_STYLES.items() if value==data.line_style),"Continua"))
            self.sparam_view.setCurrentText(getattr(data,"sparam_view","Magnitudine (dB)"))
            self.sparam_threshold.setValue(float(getattr(data,"sparam_threshold_db",-20.)))
            self.sparam_minimum.setChecked(bool(getattr(data,"sparam_show_minimum",True)))
            self.sparam_marker.setChecked(bool(getattr(data,"sparam_marker_enabled",False)))
            self.sparam_marker_freq.setValue(float(getattr(data,"sparam_marker_freq_ghz",0.)))
            self.sparam_marker_style.setCurrentText(getattr(data,"sparam_marker_style","o"))
            self.sparam_marker_size.setValue(float(getattr(data,"sparam_marker_size",5.)))
            if data.kind=="sparameter":
                fmin,fmax=float(np.min(data.t)/1e9),float(np.max(data.t)/1e9);ymin,ymax=float(np.min(data.v)),float(np.max(data.v))
                self.sparam_x_min.setRange(0,1e6);self.sparam_x_max.setRange(0,1e6);self.sparam_x_min.setValue(float(getattr(data,"sparam_x_min_ghz",fmin)));self.sparam_x_max.setValue(float(getattr(data,"sparam_x_max_ghz",fmax) or fmax))
                self.sparam_y_min.setValue(float(getattr(data,"sparam_y_min",min(-50.,ymin))));self.sparam_y_max.setValue(float(getattr(data,"sparam_y_max",max(0.,ymax))))
                self.sparam_auto_x.setChecked(bool(getattr(data,"sparam_auto_x",True)));self.sparam_auto_y.setChecked(bool(getattr(data,"sparam_auto_y",True)))
                self.sparam_zone.setChecked(bool(getattr(data,"sparam_zone_enabled",False)));self.sparam_zone_start.setValue(float(getattr(data,"sparam_zone_start_ghz",fmin) or fmin));self.sparam_zone_end.setValue(float(getattr(data,"sparam_zone_end_ghz",fmax) or fmax));self.sparam_zone_alpha.setValue(float(getattr(data,"sparam_zone_alpha",.16))*100);self.sparam_zone_label.setText(getattr(data,"sparam_zone_label","Zonă evidențiată"));self.sparam_grid.setChecked(bool(getattr(data,"sparam_grid_enabled",True)));self.sparam_legend.setChecked(bool(getattr(data,"sparam_legend_enabled",True)));self.sparam_zone_color_button.setStyleSheet(f"background:{getattr(data,'sparam_zone_color','#f5d76e')};color:#07101c;font-weight:600;")
            self.channel_fine_eye.setChecked(data.fine_eye);self.channel_fine_eye.setEnabled(data.kind=="eye")
            self.channel_eye_heatmap.setChecked(data.eye_heatmap);self.channel_eye_heatmap.setEnabled(data.kind=="eye")
            self.channel_cleanup.setChecked(data.eye_cleanup)
            self.channel_cleanup_strength.setValue(data.eye_cleanup_strength)
            self.channel_resolution.setCurrentIndex(data.eye_resolution-1)
            self.channel_cleanup_mode.setCurrentText(data.eye_cleanup_mode)
            self.channel_background.setValue(data.eye_background)
            self.channel_publication.setChecked(data.eye_publication_quality)
            self.channel_noise_action.setCurrentText(data.eye_noise_action)
            self.channel_signal_threshold.setValue(data.eye_signal_threshold*100)
            self.channel_noise_opacity.setValue(data.eye_noise_opacity*100)
            self.channel_model_band.setValue(data.eye_model_band_percent)
            self.channel_persistence_ns.setValue(data.eye_persistence_ns)
            self.channel_persistence_position.setValue(data.eye_persistence_position)
            self.channel_transition_view.setCurrentText(data.eye_transition_view)
            self.channel_tone.setChecked(data.eye_tone_enabled)
            self.channel_tone_preserve.setChecked(data.eye_tone_preserve)
            self.channel_tone_floor.setValue(data.eye_tone_floor)
            self.channel_tone_gamma.setValue(data.eye_tone_gamma)
            self.channel_tone_exposure.setValue(data.eye_tone_exposure)
            for field,slider in self.eye_band_sliders.items():slider.setValue(round(getattr(data,field)))
            self.eye_band_gradient.update()
            for control in (self.channel_cleanup,self.channel_cleanup_strength,self.channel_resolution,self.channel_cleanup_mode,self.channel_background,self.channel_clean_preset,self.channel_publication,self.channel_rx_preset):control.setEnabled(data.kind=="eye")
            self.sparam_group.setEnabled(data.kind=="sparameter")
            self.channel_resolution.setEnabled(data.kind=="eye" and not data.eye_publication_quality)
            self.update_model_controls(data)
        finally:self.refreshing=was_refreshing

    def update_render_controls(self,*_):
        if self.refreshing:return
        data=self.selected()
        if data is not None:self.sync_channel_controls(data)

    def update_model_controls(self,data):
        continuous=self.render_style.currentText()=='Densitate continua'
        tone_allowed=self.render_style.currentText()!='Celule exacte'
        self.channel_transition_view.setEnabled(data.kind=='waveform' and tone_allowed)
        self.clear_complete_eye.setEnabled(data.kind=='waveform')
        self.clear_eye_64.setEnabled(True)
        self.preset_scope_note.setText('CSV eye: presetul stilizeaza intreaga diagrama. Selectia unui interval de 64 ns necesita waveform timp/tensiune.' if data.kind=='eye' else 'Waveform: presetul imaginea 3 selecteaza intervalul central de 64 ns. Masuratorile raman pe captura intreaga.')
        self.channel_persistence_ns.setEnabled(data.kind=='waveform' and tone_allowed)
        self.channel_persistence_position.setEnabled(bool(data.kind=='waveform' and tone_allowed and 0<data.eye_persistence_ns<(data.t[-1]-data.t[0])*1e9))
        self.channel_tone.setEnabled(tone_allowed);self.channel_tone_preset.setEnabled(True)
        for control in (self.channel_tone_preserve,self.channel_tone_floor,self.channel_tone_gamma,self.channel_tone_exposure):control.setEnabled(tone_allowed and data.eye_tone_enabled)
        self.eye_band_controls.setEnabled(tone_allowed and data.eye_tone_enabled)
        enabled=not continuous and data.kind=='eye' and data.eye_cleanup and data.eye_cleanup_mode=='Model semnal/fundal'
        self.channel_probability_preset.setEnabled(data.kind=='eye')
        self.probability_controls.set_expanded(enabled)
        self.channel_noise_action.setEnabled(enabled)
        self.channel_signal_threshold.setEnabled(enabled and data.eye_noise_action not in ('Original','Harta clasificarii'))
        self.channel_noise_opacity.setEnabled(enabled and data.eye_noise_action=='Estompeaza')
        self.channel_model_band.setEnabled(enabled)
        self.channel_background.setEnabled(data.kind=='eye' and data.eye_cleanup_mode not in ('Densitate filtrata','Model semnal/fundal'))
        self.channel_cleanup_strength.setEnabled(data.kind=='eye' and data.eye_cleanup_mode!='Model semnal/fundal')
        for control in (self.channel_cleanup,self.channel_cleanup_mode,self.channel_publication,self.channel_fine_eye):
            control.setEnabled(data.kind=='eye' and not continuous)
        self.channel_resolution.setEnabled(data.kind=='eye' and not continuous and not data.eye_publication_quality)
        if continuous:
            self.channel_background.setEnabled(False);self.channel_cleanup_strength.setEnabled(False)

    def select_signal(self,*_):
        data=self.selected()
        if not data: return
        self.save_active_view_state()
        was_refreshing=self.refreshing;self.refreshing=True
        self.note.setText(f"CH{data.channel} • {data.name}\n{len(data.t):,} puncte • {data.kind}\n{data.note}")
        self.sync_channel_controls(data)
        self.offset.setValue(data.offset*1e12)
        self.mode.setCurrentText("Eye diagram" if data.kind=="eye" or data.initial_view.get("mode")=="Eye diagram" else "Semnal in timp")
        if data.initial_view and data.channel not in self.applied_import_views:
            self.applied_import_views.add(data.channel)
            self.mode.setCurrentText(data.initial_view.get("mode",self.mode.currentText()))
            if data.initial_view.get("ui_ps") is not None:self.ui.setValue(data.initial_view["ui_ps"])
            if data.eye_display is not None:self.render_style.setCurrentText("Trase fine")
        midpoint=(float(data.t.min())+float(data.t.max()))/2 if data.kind=="eye" else self.ui.value()*1e-12/2
        if data.initial_view.get("eye_center_ps") is not None:midpoint=data.initial_view["eye_center_ps"]*1e-12
        self.eye_center.setValue(midpoint*1e12)
        self.mask_cx.setValue(midpoint*1e12)
        stats=weighted_stats(data.v,data.w)
        self.vref.setValue((stats.get("min_v",0)+stats.get("max_v",0))/2)
        self.restore_channel_view_state(data)
        self._active_signal=data
        self.refreshing=was_refreshing; self.cached_eye=None; self.schedule()

    def signal_visibility(self,item):
        i=self.list.row(item)
        if 0<=i<len(self.signals):
            self.signals[i].visible=item.checkState()==QtCore.Qt.Checked; self.schedule()

    def rename_signal(self):
        data=self.selected()
        if not data: return
        name,ok=Q.QInputDialog.getText(self,"Nume semnal","Eticheta:",text=data.name)
        if ok and name.strip():
            data.name=name.strip(); self.refresh_channel_item(self.list.currentRow())
            self.update_clock_list(); self.schedule()
            self.source_renamed.emit(data.channel,data.name)

    def remove_signal(self):
        i=self.list.currentRow()
        if i<0: return
        self.remove_channel(self.signals[i].channel)

    def remove_channel(self,channel):
        i=next((i for i,s in enumerate(self.signals) if s.channel==channel),None)
        if i is None:return
        reference=self.reference();reference_channel=reference.channel if reference else None
        removed=self.signals.pop(i);self.list.takeItem(i);self.update_clock_list()
        ref_index=next((i for i,s in enumerate(self.signals) if s.channel==reference_channel),-1)
        self.clock.setCurrentIndex(max(0,self.clock.findData(ref_index)))
        self.cached_eye=None;self.last_points=None;self._waveform_analysis=None;self.schedule();self.source_removed.emit(removed.channel)

    def channel_label(self,data):
        role="" if data.role=="Nespecificat" else " · "+tr(data.role)
        return f"CH{data.channel} — {data.name}"+role

    def refresh_channel_item(self,index):
        data=self.signals[index];item=self.list.item(index)
        if item is None:return
        self.list.blockSignals(True)
        item.setText(self.channel_label(data))
        item.setToolTip(f"{data.kind} | opacitate {data.opacity*100:.0f}%\n{data.path}")
        item.setIcon(icon("signal",data.color,18))
        item.setForeground(QtGui.QColor(data.color))
        self.list.blockSignals(False)

    def change_channel_style(self,*_):
        data=self.selected()
        if not data or self.refreshing:return
        data.line_width=self.line_width.value()
        data.opacity=self.channel_opacity.value()/100
        data.role=self.channel_role.currentText()
        data.line_style=LINE_STYLES[self.channel_line.currentText()]
        if data.kind=="sparameter":
            from .sparameter_customization import read_controls
            read_controls(self,data)
            data.sparam_view=self.sparam_view.currentText();data.sparam_threshold_db=self.sparam_threshold.value()
            data.sparam_show_minimum=self.sparam_minimum.isChecked();data.sparam_marker_enabled=self.sparam_marker.isChecked()
            data.sparam_marker_freq_ghz=self.sparam_marker_freq.value();data.sparam_marker_style=self.sparam_marker_style.currentText();data.sparam_marker_size=self.sparam_marker_size.value()
            data.sparam_auto_x=self.sparam_auto_x.isChecked();data.sparam_auto_y=self.sparam_auto_y.isChecked();data.sparam_x_min_ghz=self.sparam_x_min.value();data.sparam_x_max_ghz=self.sparam_x_max.value();data.sparam_y_min=self.sparam_y_min.value();data.sparam_y_max=self.sparam_y_max.value()
            data.sparam_zone_enabled=self.sparam_zone.isChecked();data.sparam_zone_start_ghz=self.sparam_zone_start.value();data.sparam_zone_end_ghz=self.sparam_zone_end.value();data.sparam_zone_alpha=self.sparam_zone_alpha.value()/100;data.sparam_zone_label=self.sparam_zone_label.text();data.sparam_grid_enabled=self.sparam_grid.isChecked();data.sparam_legend_enabled=self.sparam_legend.isChecked()
        data.fine_eye=self.channel_fine_eye.isChecked()
        data.eye_heatmap=self.channel_eye_heatmap.isChecked()
        data.eye_cleanup=self.channel_cleanup.isChecked()
        data.eye_cleanup_strength=self.channel_cleanup_strength.value()
        data.eye_resolution=self.channel_resolution.currentIndex()+1
        data.eye_cleanup_mode=self.channel_cleanup_mode.currentText()
        data.eye_background=self.channel_background.value()
        data.eye_publication_quality=self.channel_publication.isChecked()
        data.eye_persistence_ns=self.channel_persistence_ns.value()
        data.eye_persistence_position=self.channel_persistence_position.value()
        data.eye_transition_view=self.channel_transition_view.currentText()
        data.eye_tone_enabled=self.channel_tone.isChecked()
        data.eye_tone_preserve=self.channel_tone_preserve.isChecked()
        data.eye_tone_floor=self.channel_tone_floor.value()
        data.eye_tone_gamma=self.channel_tone_gamma.value()
        data.eye_tone_exposure=self.channel_tone_exposure.value()
        for field,slider in self.eye_band_sliders.items():setattr(data,field,float(slider.value()))
        self.eye_band_gradient.update()
        data.eye_noise_action=self.channel_noise_action.currentText()
        data.eye_signal_threshold=self.channel_signal_threshold.value()/100
        data.eye_noise_opacity=self.channel_noise_opacity.value()/100
        data.eye_model_band_percent=self.channel_model_band.value()
        self.channel_resolution.setEnabled(data.kind=="eye" and not data.eye_publication_quality)
        self.update_model_controls(data)
        if not data.eye_cleanup:data.eye_clarity_cache.clear()
        if data.fine_eye and self.eye_colors.currentText()=="Densitati originale":self.eye_colors.setCurrentText("Comparatie clara CH")
        self.refresh_channel_item(self.list.currentRow());self.schedule()

    def apply_complete_eye_preset(self):
        self.apply_persistence_eye_preset(256)

    def apply_eye_64ns_preset(self):
        self.apply_persistence_eye_preset(64)

    def apply_persistence_eye_preset(self,duration_ns):
        data=self.selected()
        if data is None:return
        self.apply_eye_tone_preset()
        self.refreshing=True
        try:
            self.mode.setCurrentText('Eye diagram')
            self.channel_transition_view.setCurrentText(DIRECTION_MODES[0])
            self.channel_persistence_ns.setValue(duration_ns if data.kind=='waveform' else 0)
            self.channel_persistence_position.setValue(50)
            self.smoothing.setValue(.65)
            self.contrast.setValue(99.5)
            self.log_density.setChecked(True)
            self.opacity_value.setValue(100)
            for slider in self.eye_band_sliders.values():slider.setValue(100)
        finally:self.refreshing=False
        self.change_channel_style()
        if data.kind=='eye':
            self.statusBar().showMessage(tr('Preset aplicat pe intreaga histograma eye; intervalul 64 ns necesita waveform cronologic.'))

    def apply_gen3_external_preset(self):
        data=self.selected();clock=self.reference()
        if data is None or data.kind!='waveform' or clock is None or clock is data:
            self.error('Selecteaza waveform-ul de date C1 si canalul extern C2 la Clock / referinta. Presetul nu poate reconstrui clock-ul dintr-o histograma eye.')
            return False
        was_refreshing=self.refreshing;self.refreshing=True
        try:
            self.ui.setValue(125);self.divisions.setValue(80)
            self.clock_auto.setChecked(True);self.clock_hysteresis.setValue(10)
            self.clock_model.setCurrentText(PLL_CLOCK)
            self.mode.setCurrentText('Eye diagram')
        finally:self.refreshing=was_refreshing
        self.cached_eye=None;self._waveform_analysis=None
        self.log.appendPlainText('PCIe Gen3: UI 125 ps, 80 UI pe perioada clock extern nominal 100 MHz, histerezis 10%. Referinta externa pastrata; PLL custom pe C2, fara CDR din date.')
        self.schedule()
        return True

    def apply_eye_tone_preset(self):
        if self.selected() is None:return
        self.apply_continuous_eye_preset()
        self.refreshing=True
        try:
            self.channel_tone.setChecked(True)
            self.channel_tone_preserve.setChecked(True)
            self.channel_tone_floor.setValue(2.)
            self.channel_tone_gamma.setValue(.7)
            self.channel_tone_exposure.setValue(100.)
            self.channel_eye_heatmap.setChecked(True)
            self.cmap.setCurrentText("Spectrum osciloscop")
        finally:self.refreshing=False
        self.change_channel_style()

    def reset_eye_bands(self):
        was_refreshing=self.refreshing;self.refreshing=True
        try:
            for slider in self.eye_band_sliders.values():slider.setValue(100)
        finally:self.refreshing=was_refreshing
        self.change_channel_style()

    def apply_continuous_eye_preset(self):
        data=self.selected()
        if data is None:return
        self.refreshing=True
        try:
            self.render_style.setCurrentText('Densitate continua')
            self.channel_cleanup.setChecked(False)
            self.channel_publication.setChecked(True)
            self.channel_fine_eye.setChecked(False)
            self.line_width.setValue(1.25)
        finally:self.refreshing=False
        self.change_channel_style()
        self.sync_channel_controls(data)

    def apply_probability_eye_preset(self):
        data=self.selected()
        if data is None or data.kind!='eye':return
        self.refreshing=True
        try:
            self.channel_cleanup.setChecked(True);self.channel_cleanup_mode.setCurrentText('Model semnal/fundal')
            self.channel_noise_action.setCurrentText('Estompeaza');self.channel_signal_threshold.setValue(25)
            self.channel_noise_opacity.setValue(8);self.channel_model_band.setValue(4.5)
            self.channel_publication.setChecked(True);self.channel_eye_heatmap.setChecked(True)
            self.channel_fine_eye.setChecked(False);self.line_width.setValue(1.25)
            if self.render_style.currentText() in ('Celule exacte','Densitate continua'):self.render_style.setCurrentText('Fluent')
        finally:self.refreshing=False
        self.change_channel_style()

    def apply_clean_eye_preset(self):
        data=self.selected()
        if data is None or data.kind!="eye":return
        self.refreshing=True
        try:
            self.channel_cleanup.setChecked(True)
            self.channel_cleanup_mode.setCurrentText("Contur curat")
            self.channel_background.setValue(25)
            self.channel_cleanup_strength.setValue(85)
            self.channel_resolution.setCurrentIndex(1)
            self.line_width.setValue(.60)
            if self.render_style.currentText() in ("Celule exacte","Densitate continua"):self.render_style.setCurrentText("Fluent")
        finally:self.refreshing=False
        self.change_channel_style()

    def apply_rx_eye_preset(self):
        data=self.selected()
        if data is None or data.kind!="eye":return
        self.refreshing=True
        try:
            self.channel_cleanup.setChecked(True)
            self.channel_cleanup_mode.setCurrentText("Trase selective")
            self.channel_background.setValue(40)
            self.channel_cleanup_strength.setValue(85)
            self.channel_publication.setChecked(True)
            self.line_width.setValue(1.25)
            if self.render_style.currentText() in ("Celule exacte","Densitate continua"):self.render_style.setCurrentText("Fluent")
        finally:self.refreshing=False
        self.change_channel_style()

    def choose_channel_color(self):
        data=self.selected()
        if not data:return
        color=Q.QColorDialog.getColor(QtGui.QColor(data.color),self,f"Culoare CH{data.channel}")
        if color.isValid():
            data.color=color.name();self.refresh_channel_item(self.list.currentRow());self.schedule()

    def choose_sparam_zone_color(self):
        data=self.selected();current=QtGui.QColor(getattr(data,"sparam_zone_color","#f5d76e"))
        color=Q.QColorDialog.getColor(current,self,"Culoare zonă S-parameter")
        if color.isValid():
            self.sparam_zone_color_button.setStyleSheet(f"background:{color.name()};color:#07101c;font-weight:600;")
            if data is not None:data.sparam_zone_color=color.name()
            self.schedule()

    def choose_region_color(self):
        color=Q.QColorDialog.getColor(QtGui.QColor(self.region_color),self,"Culoare zonă waveform/eye")
        if color.isValid():
            self.region_color=color.name();self.region_color_button.setStyleSheet(f"background:{self.region_color};color:#07101c;font-weight:600;");self.schedule()

    def change_offset(self,value):
        data=self.selected()
        if data and not self.refreshing:
            data.offset=value*1e-12; self.cached_eye=None; self.schedule()

    def align(self):
        try:
            data=self.selected(); reference=self.reference()
            if not data or not reference or data is reference:
                raise ValueError("Selecteaza semnalul de mutat si un alt waveform drept referinta.")
            delta=align_first_edge(data,reference,threshold=self.vref.value(),
                  ref_threshold=None if self.clock_auto.isChecked() else self.clock_threshold.value(),ref_hysteresis=self.clock_hysteresis.value()/100)
            self.offset.setValue((data.offset+delta)*1e12)
            self.log.appendPlainText(f"Aliniere {data.name}: decalaj suplimentar {delta:.9g} s.")
        except Exception as exc: self.error(exc)

    def align_selected_start(self):
        try:
            data=self.selected()
            if data is None:
                raise ValueError("Selecteaza un semnal sau un eye diagram.")
            if data.kind=="eye":
                if self.mode.currentText()!="Eye diagram":
                    raise ValueError("Pentru un eye diagram selecteaza modul Eye diagram.")
                self.shift_eye_start_to_zero()
                self.log.appendPlainText(f"{data.name}: inceputul ferestrei eye mutat la 0.")
                return
            if data.kind!="waveform":
                raise ValueError("Tip de semnal incompatibil pentru aliniere.")
            delta=align_signal_start_to_zero(data,threshold=None if self.clock_auto.isChecked() else self.vref.value())
            self.offset.setValue((data.offset+delta)*1e12)
            self.log.appendPlainText(f"{data.name}: primul front mutat la 0; decalaj total = {data.offset*1e12:.6g} ps.")
        except Exception as exc: self.error(exc)

    def current_vertices(self):
        if self.mask_polygons is not None: return self.mask_polygons
        return [polygon_vertices(self.shape.currentText(),self.mask_width.value()*1e-12,
                self.mask_height.value()*1e-3,self.mask_cx.value()*1e-12,self.mask_cy.value())]

    def apply_mask_preset(self,index):
        p=PRESETS[index]; self.mask_polygons=None; self.mask_provenance=p.copy()
        self.refreshing=True
        if p["ui_ps"] is not None: self.ui.setValue(p["ui_ps"])
        if p["ui_ps"] is not None and self.selected() and self.selected().kind=="waveform":
            self.eye_center.setValue(p["ui_ps"]/2)
            self.mask_cx.setValue(p["ui_ps"]/2)
        if p["width_ps"] is not None: self.mask_width.setValue(p["width_ps"])
        if p["height_mv"] is not None: self.mask_height.setValue(p["height_mv"])
        self.shape.setCurrentText(p["shape"])
        self.mask_context.setText(p["context"])
        self.mask_enabled.setChecked(p["width_ps"] is not None and p["height_mv"] is not None)
        self.refreshing=False
        self.log.appendPlainText(p["name"]+"\n"+p["context"]+"\n"+p["source"])
        self.schedule()

    def import_mask(self):
        path,_=Q.QFileDialog.getOpenFileName(self,"Masca JSON","","JSON (*.json)")
        if not path: return
        try:
            obj=json.loads(Path(path).read_text())
            if obj.get("coordinate_units",["s","V"])!=["s","V"]:
                raise ValueError("Varfurile mastii trebuie exprimate in secunde si volti (s, V).")
            raw=obj.get("polygons") or [obj["vertices"]]
            polygons=[np.asarray(p,dtype=float) for p in raw]
            for p in polygons: mask_metrics(np.array([0.]),np.array([0.]),np.array([1.]),p)
            self.mask_polygons=polygons; self.mask_provenance=obj
            self.mask_context.setText(obj.get("name","Masca JSON")+"\n"+obj.get("context",""))
            self.mask_enabled.setChecked(True); self.schedule()
        except Exception as exc: self.error(exc)

    def export_mask(self):
        path,_=Q.QFileDialog.getSaveFileName(self,"Export masca","masca.json","JSON (*.json)")
        if not path:return
        obj=dict(name=self.preset.currentText(),polygons=self.current_vertices(),
                 coordinate_units=["s","V"],context=self.test_context.text(),
                 provenance=self.mask_provenance,reference_only=True)
        self.write_json(path,obj)

    def _axes(self):
        self.figure.clear(); self.ax=self.figure.add_subplot(111,facecolor="#09131f")
        self.ax.tick_params(colors="#cfdfef",length=4,pad=7,direction="out")
        for spine in self.ax.spines.values(): spine.set_color("#34485f")
        self.ax.spines["top"].set_visible(False); self.ax.spines["right"].set_visible(False)
        self.ax.xaxis.set_minor_locator(AutoMinorLocator(5))
        self.ax.yaxis.set_minor_locator(AutoMinorLocator(5))
        self.ax.grid(which="major",alpha=.18,color="#91aec8",linewidth=.7)
        self.ax.grid(which="minor",alpha=.055,color="#91aec8",linewidth=.4)
        self.ax.set_axisbelow(True)
        self.ax.callbacks.connect('xlim_changed',lambda axes:self.remember_axis_limits('x',axes))
        self.ax.callbacks.connect('ylim_changed',lambda axes:self.remember_axis_limits('y',axes))
        return self.ax

    def draw_empty(self):
        self.cached_eye=None;self.last_points=None;self._waveform_analysis=None
        self.metrics={}
        self.table_metrics={}
        self.characteristics.tree.clear();self.characteristics.heading.setText("Selecteaza un semnal.")
        self.metrics_changed.emit({})
        ax=self._axes()
        from .appearance import palette
        colors=palette(plot=True)
        ax.set_axis_off()
        ax.text(.5,.57,tr('Pregătit pentru analiză'),ha='center',va='center',
                color=colors['text'],fontsize=20,fontweight='normal',transform=ax.transAxes)
        ax.text(.5,.46,tr('Importa un CSV sau deschide exemplele'),ha='center',va='center',
                color=colors['muted'],fontsize=11,transform=ax.transAxes)
        ax.text(.5,.36,'WAVEFORM   /   EYE DIAGRAM   /   S-PARAMETERS',ha='center',va='center',
                color=colors['accent'],fontsize=8,transform=ax.transAxes)
        style_figure(self.figure)
        self.canvas.draw_idle()

    def render_sparameter(self,data):
        from .sparameter_customization import render
        overlays=()
        if self.overlay_channels:
            overlays=tuple(source for source in self.signals
                           if source is not data and source.visible and source.kind=='sparameter'
                           and source.sparam_view==data.sparam_view)
        render(self,data,overlay_sources=overlays)
        from .plot_presentation import apply_screen
        apply_screen(self.figure,self.plot_presentation.values())

    def render_fft(self,data):
        t=np.asarray(data.t,dtype=float);v=np.asarray(data.v,dtype=float);finite=np.isfinite(t)&np.isfinite(v);t=t[finite];v=v[finite]
        if len(t)<8:raise ValueError('FFT necesită cel puțin 8 eșantioane finite.')
        order=np.argsort(t,kind='stable');t=t[order];v=v[order];unique=np.concatenate(([True],np.diff(t)>0));t=t[unique];v=v[unique]
        if len(t)<8:raise ValueError('FFT necesită cel puțin 8 timpi distincti.')
        dt=float(np.median(np.diff(t)))
        if not np.isfinite(dt) or dt<=0:raise ValueError('Pas temporal invalid pentru FFT.')
        count=1<<(len(t)-1).bit_length();grid=np.arange(count)*dt+t[0];samples=np.interp(grid,t,v);samples-=np.mean(samples);window=np.hanning(count);spectrum=np.fft.rfft(samples*window);frequency=np.fft.rfftfreq(count,dt);amplitude=np.abs(spectrum)*2/max(float(np.sum(window)),1e-30);db=20*np.log10(np.maximum(amplitude,1e-15))
        self.ax.plot(frequency/1e9,db,color=data.color,lw=data.line_width,ls=data.line_style,label=data.name)
        self.ax.set_xlabel('Frecvență (GHz)',fontsize=self.xfont.value());self.ax.set_ylabel('Amplitudine FFT (dB)',fontsize=self.yfont.value());self.ax.set_title(self.title.text()+' — FFT',fontsize=self.title_font.value());self.ax.grid(True,which='both',alpha=.25)
        if self.plot_presentation.values().get('legend',True):self.ax.legend(loc='best',fontsize=self.legend_font.value())
        peak=int(np.argmax(amplitude[1:])+1) if len(amplitude)>1 else 0
        self.metrics.update(fft_window='hann',fft_sample_rate_hz=1/dt,fft_frequency_resolution_hz=frequency[1]-frequency[0] if len(frequency)>1 else None,fft_peak_frequency_hz=float(frequency[peak]),fft_peak_amplitude=float(amplitude[peak]),fft_duration_s=float((len(t)-1)*dt))
        self.validation_banner.setText('FFT spectrum · detrend DC și fereastră Hann; amplitudinea este spectrală, nu măsurătoare eye.')
        self.ax._studio_limits=dict(x=tuple(self.ax.get_xlim()),y=tuple(self.ax.get_ylim()));self.update_metrics();style_figure(self.figure);self.toolbar.update();self.toolbar.push_current();self.canvas.draw_idle()

    def render(self):
        self.render_pending=False
        data=self.selected()
        if not data: self.draw_empty(); return
        self.refreshing=True
        try:
            if hasattr(self,"selector"):self.selector.disconnect_events()
            ax=self._axes(); self.marker_artists=[]
            self.last_points=None
            xs=TIME_SCALES[self.xunit.currentText()]; ys=VOLT_SCALES[self.yunit.currentText()]
            self.metrics={"name":data.name,"kind":data.kind,"point_count":int(data.t.size),
                          "offset_s":data.offset}
            if data.kind=="sparameter":
                self.render_sparameter(data);self.statusBar().showMessage(f"{data.name} | S-parameter | {len(data.t):,} puncte originale");return
            if self.mode.currentText()=="FFT spectrum":
                if data.kind!='waveform':raise ValueError('FFT spectrum necesită un waveform cronologic.')
                self.render_fft(data);self.statusBar().showMessage(f"{data.name} | FFT | {len(data.t):,} puncte originale");return
            if data.kind!="waveform":self.metrics.update(weighted_stats(data.v,data.w))
            self.update_clock_controls()
            recovery=self.clock_recovery_report()
            if 'error' in recovery:
                self.clock_summary.setText(recovery['error'])
                raise ValueError(recovery['error'])
            if 'measured_clock_hz' in recovery:
                summary=tr('{name}: {measured:.5f} MHz | referinta folosita {recovered:.5f} MHz | rata estimata x{ratio}: {rate:.6f} GT/s | nominal: {nominal:.6f} GT/s').format(
                    name=self.reference().name,measured=recovery['measured_clock_hz']/1e6,recovered=recovery['recovered_clock_hz']/1e6,
                    ratio=self.divisions.value(),rate=recovery['estimated_bit_rate_hz']/1e9,nominal=1/(self.ui.value()*1e-12)/1e9)
                if recovery['mode']==PLL_CLOCK:
                    summary+=tr(' | PLL custom fn {fn:.4f} MHz, zeta {zeta:.3f}, banda -3 dB {bw:.4f} MHz').format(fn=recovery['natural_frequency_hz']/1e6,zeta=recovery['damping'],bw=recovery['bandwidth_3db_hz']/1e6)
                    if not recovery['capture_contains_settling']:summary+=tr(' | captura mai scurta decat stabilizarea estimata')
                self.clock_summary.setText(summary)
                self.metrics['clock_reference_frequency_hz']=recovery['measured_clock_hz']
                self.metrics['clock_estimated_bit_rate_hz']=recovery['estimated_bit_rate_hz']
            else:self.clock_summary.setText(tr('PLL extern necesita waveform si o referinta externa selectata; nu se aplica histogramelor deja pliate.'))

            exact_eye=None
            active_eye_bounds=None
            raw_source=data.eye_source
            if self.mode.currentText()=="Eye diagram" and self.reference() is None:
                if data.kind=="waveform":
                    if raw_source is None:
                        raw_source=WaveformEyeSource(data.t,data.v,path=data.path)
                        data.eye_source=raw_source
                if raw_source is not None:
                    try:
                        exact_eye=raw_source.measure(self.ui.value()*1e-12,
                            self.eye_center.value()*1e-12-data.offset,self.vref.value(),self.eye_auto_measure.isChecked(),self.eye_interpolation.currentData())
                        for key in ("eye_center_s","eye_window_start_s","eye_window_end_s","eye_crossing_left_s","eye_crossing_right_s"):
                            if key in exact_eye:exact_eye[key]+=data.offset
                        if self.eye_auto_measure.isChecked():
                            for widget,key,scale in ((self.eye_center,"eye_center_s",1e12),(self.vref,"vref_v",1.)):
                                if key in exact_eye:
                                    blocked=widget.blockSignals(True);widget.setValue(exact_eye[key]*scale);widget.blockSignals(blocked)
                    except ValueError as exc:
                        self.metrics['eye_measurement_source']=str(exc)
                else:self.metrics['eye_measurement_source']=data.eye_source_status or "Population fara waveform original verificat; estimari limitate de binning."
            self.eye_interpolation.setEnabled(exact_eye is not None)
            self.vref.setEnabled(not (exact_eye is not None and self.eye_auto_measure.isChecked()))
            self.eye_center.setEnabled(not (exact_eye is not None and self.eye_auto_measure.isChecked()))
            model=self.characteristics.model.currentText()
            if data.kind=="waveform":
                reference=self.reference()
                key=(id(data),id(data.t),id(data.v),data.offset,self.vref.value(),self.ui.value(),model,
                     id(reference),id(reference.t) if reference else None,id(reference.v) if reference else None,
                     reference.offset if reference else None,self.divisions.value(),self.clock_auto.isChecked(),self.clock_threshold.value(),self.clock_hysteresis.value(),self.clock_model.currentText(),self.pll_fn.value(),self.pll_damping.value())
                if self._waveform_analysis is None or self._waveform_analysis[0]!=key:
                    values=waveform_characteristics(data,self.vref.value(),self.ui.value()*1e-12,
                        model,reference,self.divisions.value(),None if self.clock_auto.isChecked() else self.clock_threshold.value(),self.clock_hysteresis.value()/100,self.clock_pll_config())
                    self._waveform_analysis=(key,values)
                self.metrics.update(self._waveform_analysis[1])
            if model==MODELS[2] or self.mode.currentText()=="Eye diagram":
                self.metrics["configured_ui_s"]=self.ui.value()*1e-12
                self.metrics["configured_bit_rate_hz"]=1/self.metrics["configured_ui_s"]
            if self.mode.currentText()=="Semnal in timp":
                if data.kind!="waveform":
                    raise ValueError("Eye-grid nu contine ordinea temporala. Importa un waveform pentru afisarea in timp.")
                for s in self.signals:
                    if s.visible and s.kind=="waveform" and (self.overlay_channels or s is data):
                        t=s.t;v=s.v
                        if not self.auto_view.isChecked():
                            lo=(self.center.value()-5*self.tdiv.value())*1e-9-s.offset
                            hi=(self.center.value()+5*self.tdiv.value())*1e-9-s.offset
                            # Chronological source: a slice plus two boundary
                            # neighbours preserves line continuity without an N mask.
                            begin=max(0,int(np.searchsorted(t,lo,side="left"))-1)
                            end=min(len(t),int(np.searchsorted(t,hi,side="right"))+1)
                            t=t[begin:end];v=v[begin:end]
                        t,v=display_envelope(t,v)
                        if s.offset:t=t+s.offset
                        draw_waveform(ax,t/xs,v/ys,color=s.color,label=self.channel_label(s),width=s.line_width,
                                      glow=self.render_style.currentText()!="Celule exacte",
                                      show_samples=self.sample_points.isChecked() and len(t)<=5000,
                                      opacity=s.opacity,line_style=s.line_style)
                if self.signal_guides.isChecked():
                    low,high=np.percentile(data.v,[5,95]); minimum=float(np.min(data.v)); maximum=float(np.max(data.v))
                    ax.axhline(low/ys,color="#f4c95d",ls="--",lw=1,label="P5 / nivel jos",zorder=1)
                    ax.axhline(high/ys,color="#67d99b",ls="--",lw=1,label="P95 / nivel sus",zorder=1)
                    if minimum<low:
                        ax.axhline(minimum/ys,color="#ff5577",ls=":",lw=1.2,label=f"Undershoot min {minimum/ys:.4g} {self.yunit.currentText()}",zorder=1)
                    if maximum>high:
                        ax.axhline(maximum/ys,color="#ff9d5c",ls=":",lw=1.2,label=f"Overshoot max {maximum/ys:.4g} {self.yunit.currentText()}",zorder=1)
                self.last_points=(data.t if data.offset==0 else data.t+data.offset,data.v,data.w)
                legend=ax.legend(facecolor="#192435",edgecolor="#34485f",labelcolor="white",
                                 loc="upper right",fontsize=9)
                for handle in legend.legend_handles:handle.set_alpha(1.)
            else:
                clock=self.reference(); clock=None if clock is data else clock
                ui=self.ui.value()*1e-12
                cache_key=(id(data),data.offset,ui,id(clock),clock.offset if clock else 0.,
                           self.divisions.value(),self.clock_auto.isChecked(),self.clock_threshold.value(),self.clock_hysteresis.value(),self.clock_model.currentText(),self.pll_fn.value(),self.pll_damping.value(),
                           self.binx.value(),self.biny.value())
                if self.cached_eye is None or self.cached_eye[0]!=cache_key:
                    t,v,w=fold_points(data,ui,clock,self.divisions.value(),
                          None if self.clock_auto.isChecked() else self.clock_threshold.value(),self.clock_hysteresis.value()/100,self.clock_pll_config())
                    hist,xe,ye=eye_histogram(t,v,w,self.eye_bins(data,ui,clock),discrete=data.sample_step_s is None or data.kind=="eye")
                    self.cached_eye=(cache_key,t,v,w,hist,xe,ye)
                _,t,v,w,hist,xe,ye=self.cached_eye
                self.last_points=(t,v,w)
                if data.kind=="waveform" and clock is not None:
                    self.metrics["clock_reference_coverage_samples"]=int(len(t))
                    self.metrics["clock_reference_excluded_samples"]=int(len(data.t)-len(t))
                display_dx,display_dy=self.eye_display_shift(data)
                comparison=(self.render_style.currentText()!="Celule exacte" and
                            (self.eye_zero_time.isChecked() or self.eye_zero_voltage.isChecked() or data.eye_heatmap or
                            self.eye_colors.currentText()!="Densitati originale" and (data.fine_eye or self.overlay_channels and self.eye_overlay.isChecked())))
                def channel_layer(signal,h,x,y):
                    grid=self.visual_eye_grid(signal,h,x,y)
                    dx,dy=self.eye_display_shift(signal)
                    fine=signal.fine_eye
                    draw_channel_eye(ax,grid,color=signal.color,opacity=signal.opacity,fine=fine,
                        width=signal.line_width,line_style=signal.line_style,xscale=xs,yscale=ys,
                        time_offset=(signal.offset if signal.kind=="eye" else 0.)+dx,voltage_offset=dy,
                        log=self.log_density.isChecked(),contrast=self.contrast.value(),
                        heatmap=signal.eye_heatmap or self.eye_colors.currentText()=="Densitati originale",cmap=self.cmap.currentText())
                    return grid
                cb=None;main_grid=None
                if comparison:
                    main_grid=channel_layer(data,hist,xe,ye)
                    presentation=dict(note=("Selectie vizuala "+main_grid["transition_selection"]+"; faza clock originala, masuratori pe intregul semnal." if main_grid.get("transition_selection") else "Distributie completa: jitter si dispersie pastrate; netezire numai vizuala. Referintele zero sunt translatii de afisare, fara normalizarea amplitudinii. Masuratori pe date originale."))
                    if main_grid.get('persistence_info',{}).get('applied'):presentation['note']='Persistenta temporala limitata numai in desen; ambele sensuri ale tranzitiilor; clock si faza originale; masuratori pe captura intreaga.'
                    diagnostic=data.eye_cleanup and data.eye_cleanup_mode=='Model semnal/fundal' and data.eye_noise_action=='Harta clasificarii'
                    if data.eye_heatmap or self.eye_colors.currentText()=="Densitati originale" or diagnostic:
                        cb=self.figure.colorbar(ScalarMappable(norm=Normalize(0,1),cmap='RdYlGn' if diagnostic else self.cmap.currentText()),ax=ax,pad=.02,shrink=.94,aspect=28)
                        presentation['colorbar_label']='Probabilitate in model (nu BER)' if diagnostic else 'Intensitate relativa (vizuala)'
                        cb.ax.tick_params(colors='#cfdfef');cb.outline.set_edgecolor('#34485f')
                else:
                    image,presentation=draw_eye(ax,hist,xe,ye,xscale=xs,yscale=ys,
                        style=self.render_style.currentText(),sigma=self.smoothing.value(),
                        contrast=self.contrast.value(),log=self.log_density.isChecked(),cmap=self.eye_palette(data),
                        opacity=data.opacity,trace_display=data.eye_display,time_offset=data.offset if data.kind=="eye" else 0.,width=data.line_width,view_time_shift=display_dx,
                        display_grid=self.visual_eye_grid(data,hist,xe,ye) if data.eye_persistence_ns>0 or data.eye_transition_view!=DIRECTION_MODES[0] or data.eye_tone_enabled or data.eye_cleanup or data.eye_publication_quality or self.render_style.currentText()=="Densitate continua" or data.kind=="waveform" and self.render_style.currentText()=="Trase fine" else None)
                    cb=self.figure.colorbar(image,ax=ax,pad=.02,shrink=.94,aspect=28,
                                         extend="max" if presentation["clipped"] else "neither")
                    cb.set_label(tr(presentation["colorbar_label"]),color="#cfdfef",labelpad=10)
                    cb.outline.set_edgecolor("#34485f");cb.ax.tick_params(colors="#cfdfef")
                self.metrics.update(eye_metrics(hist,xe,ye,self.eye_center.value()*1e-12,
                                               self.vref.value(),self.occupancy.value(),
                                               period=ui if data.kind=="waveform" else None))
                self.metrics.update(eye_characteristics(hist,xe,ye,self.eye_center.value()*1e-12,
                                                       self.vref.value(),ui))
                if data.kind=="waveform" and exact_eye is None and self.metrics.get("eye_amplitude_v",0)>0:
                    self.metrics.update(eye_transition_times(data.t,data.v,
                        self.metrics["eye_level_zero_v"],self.metrics["eye_level_one_v"],ui))
                if exact_eye is not None:
                    # Clear histogram estimates before installing original-source
                    # measurements: a failed calculation must not leave stale rails.
                    for key in EYE_KEYS:self.metrics[key]=exact_eye.get(key)
                    self.metrics.update(exact_eye)
                for key in EYE_KEYS:self.metrics.setdefault(key,None)
                width=self.metrics.get("eye_width_observed_s")
                if width is not None:self.metrics["eye_width_percent"]=100*width/ui
                height=self.metrics.get("eye_height_observed_v");amplitude=self.metrics.get("eye_amplitude_v")
                if height is not None and amplitude and amplitude>0:
                    self.metrics["eye_opening_percent"]=100*height/amplitude
                def layer_label(signal):
                    form="persistenta" if signal.eye_heatmap else "densitate continua" if comparison and signal.fine_eye else "densitate"
                    if signal.kind=="waveform" and self.render_style.currentText() in ("Trase fine","Densitate continua"):form="trase cronologice (vizual)"
                    elif self.render_style.currentText()=="Densitate continua":form="densitate interpolata (vizual)"
                    elif signal.eye_cleanup and signal.eye_cleanup_mode in ("Fundal adaptiv","Trase selective","Model semnal/fundal") and self.render_style.currentText()!="Celule exacte":form=signal.eye_cleanup_mode.lower()+" (vizual)"
                    if signal.eye_tone_enabled and self.render_style.currentText()!="Celule exacte":form+=" / intensitate vizuala"
                    if signal.kind=='waveform' and signal.eye_transition_view!=DIRECTION_MODES[0] and self.render_style.currentText()!='Celule exacte':form+=' / '+signal.eye_transition_view+' (vizual)'
                    window=signal.eye_trace_cache.get('direction_grid',{}).get('persistence_info',{})
                    if signal.kind=='waveform' and signal.eye_persistence_ns>0 and window.get('applied') and self.render_style.currentText()!='Celule exacte':form+=f" / fereastra {window['actual_window_ns']:.3g} ns"
                    if signal.kind=='waveform' and self.reference() is not None and self.clock_pll_config() is not None:form+=' / PLL extern'
                    return self.channel_label(signal)+f" ({tr(form)}; {round(signal.opacity*100)}%)"
                main_color=data.color if comparison else colormaps[self.cmap.currentText()](.7)
                eye_handles=[Line2D([],[],color=main_color,lw=data.line_width,linestyle=data.line_style,label=layer_label(data))]
                eye_bounds=[(xe[0]+display_dx)/xs,(xe[-1]+display_dx)/xs,ye[0]/ys,ye[-1]/ys]
                if self.render_style.currentText() in ("Trase fine","Densitate continua") and data.eye_display is not None:
                    dx=data.eye_display["xe"]+data.offset+display_dx;dy=data.eye_display["ye"]
                    eye_bounds=[dx[0]/xs,dx[-1]/xs,dy[0]/ys,dy[-1]/ys]
                if main_grid is not None:
                    shift=(data.offset if data.kind=="eye" else 0.)+display_dx
                    low,high=self.visual_eye_voltage_bounds(main_grid)
                    eye_bounds=[(main_grid['xe'][0]+shift)/xs,(main_grid['xe'][-1]+shift)/xs,(low+display_dy)/ys,(high+display_dy)/ys]
                if data.kind=="eye" and data.initial_view.get("window_uis"):
                    window=data.initial_view["window_uis"]*data.initial_view["ui_ps"]*1e-12
                    start=data.initial_view.get("time_start_ps",0.)*1e-12+data.offset+display_dx
                    eye_bounds[:2]=[min(start/xs,eye_bounds[0]),max((start+window)/xs,eye_bounds[1])]
                if data.kind=='eye' and data.initial_view.get('eye_window_export'):
                    eye_bounds[:2]=[(data.initial_view[key]*1e-12+data.offset+display_dx)/xs for key in ('time_start_ps','time_stop_ps')]
                active_eye_bounds=tuple(eye_bounds)
                if self.overlay_channels and self.eye_overlay.isChecked():
                    for s in self.signals:
                        if s is data or not s.visible: continue
                        try:
                            ot,ov,ow=fold_points(s,ui,clock if clock is not s else None,self.divisions.value(),
                                     None if self.clock_auto.isChecked() else self.clock_threshold.value(),self.clock_hysteresis.value()/100,self.clock_pll_config())
                            bins=(self.binx.value(),self.biny.value())
                            other_clock=clock if clock is not s else None
                            oh,ox,oy=eye_histogram(ot,ov,ow,self.eye_bins(s,ui,other_clock,bins),discrete=s.sample_step_s is None or s.kind=="eye")
                            if comparison:
                                other_grid=channel_layer(s,oh,ox,oy)
                                odx,ody=self.eye_display_shift(s)
                                shift=(s.offset if s.kind=="eye" else 0.)+odx
                                ox=other_grid['xe']+shift
                                low,high=self.visual_eye_voltage_bounds(other_grid)
                                oy=np.array([low,high])+ody
                            else:
                                odx,ody=self.eye_display_shift(s)
                                draw_eye(ax,oh,ox,oy,xscale=xs,yscale=ys,
                                    style=self.render_style.currentText(),sigma=self.smoothing.value(),
                                    contrast=self.contrast.value(),log=self.log_density.isChecked(),
                                    cmap=self.eye_palette(s),opacity=s.opacity,trace_display=s.eye_display,time_offset=s.offset if s.kind=="eye" else 0.,width=s.line_width,view_time_shift=odx,
                                    display_grid=self.visual_eye_grid(s,oh,ox,oy) if s.eye_persistence_ns>0 or s.eye_transition_view!=DIRECTION_MODES[0] or s.eye_tone_enabled or s.eye_cleanup or s.eye_publication_quality or self.render_style.currentText()=="Densitate continua" or s.kind=="waveform" and self.render_style.currentText()=="Trase fine" else None)
                                ox=ox+odx
                            eye_bounds=[min(eye_bounds[0],ox[0]/xs),max(eye_bounds[1],ox[-1]/xs),
                                        min(eye_bounds[2],oy[0]/ys),max(eye_bounds[3],oy[-1]/ys)]
                            if not comparison and self.render_style.currentText()=="Trase fine" and s.eye_display is not None:
                                dx=s.eye_display["xe"]+s.offset+odx;dy=s.eye_display["ye"]
                                eye_bounds=[min(eye_bounds[0],dx[0]/xs),max(eye_bounds[1],dx[-1]/xs),
                                            min(eye_bounds[2],dy[0]/ys),max(eye_bounds[3],dy[-1]/ys)]
                            color=s.color if comparison else colormaps[self.cmap.currentText()](.7)
                            eye_handles.append(Line2D([],[],color=color,lw=s.line_width,linestyle=s.line_style,
                                                      label=layer_label(s)))
                        except ValueError as exc: self.log.appendPlainText(s.name+": "+str(exc))
                if not comparison:
                    # Keep original occupied support, including clipped source
                    # borders, visible outside the image. Manual limits below
                    # remain authoritative.
                    pad=(eye_bounds[3]-eye_bounds[2])*.035
                    eye_bounds[2]-=pad;eye_bounds[3]+=pad
                if data.kind=="eye":
                    warning=boundary_note(native_grid(data))
                    if warning:presentation["note"]+=" "+warning
                if data.eye_cleanup and self.render_style.currentText()!="Celule exacte":
                    presentation["note"]+=" Claritate vizuala activa ("+data.eye_cleanup_mode+"): populatiile slabe sunt atenuate; verificati originalul pentru jitter."
                    if data.eye_cleanup_mode=='Model semnal/fundal':
                        info=data.eye_clarity_cache.get('grid',{}).get('classification_info',{})
                        presentation['note']+=' Clasificare conditionata de model, nu identificare certa a zgomotului. Verde=benzi estimate, rosu=fundal estimat, gri=nedeterminat in harta.'
                        if not info.get('supported',False):presentation['note']+=' Model nedeterminat: datele raman vizibile.'
                        if data.eye_noise_action=='Ascunde' and info.get('above_threshold_population_fraction',1)==0 and info.get('undetermined_population_fraction',0)==0:
                            presentation['note']+=' Pragul ascunde toate punctele: reduceti pragul sau alegeti Original.'
                    if data.eye_cleanup_mode=="Trase selective":
                        presentation["note"]+=" Selectie dupa suport directional, fara netezirea populatiei native. Nu identifica sigur semnalul versus zgomot si poate ascunde evenimente reale."
                    if data.eye_cleanup_mode=="Fundal adaptiv":
                        presentation["note"]+=" Separare euristica a densitatilor, nu estimare fizica de zgomot; deschiderea vizuala nu este o masuratoare eye."
                if data.eye_publication_quality and comparison:
                    presentation["note"]+=" Calitate pentru articol: interpolare pe zona vizibila inainte de culoare; nu creste rezolutia masurarii."
                ax.set_xlim(eye_bounds[:2]);ax.set_ylim(eye_bounds[2:])
                display_notes=[]
                if data.kind=='waveform' and data.eye_persistence_ns>0 and self.render_style.currentText()!='Celule exacte':
                    window=data.eye_trace_cache.get('direction_grid',{}).get('persistence_info',{})
                    if window.get('applied'):
                        text=tr('Afisare: {window:.3g} ns din {source:.3g} us | masuratori: captura intreaga').format(window=window['actual_window_ns'],source=window['source_span_ns']/1000)
                        display_notes.append(text)
                finite_window=bool(display_notes)
                if self.show_density_notice.isChecked() and data.eye_tone_enabled and self.render_style.currentText()!='Celule exacte' and any(getattr(data,key)<100 for key in BAND_FIELDS):
                    display_notes.append(tr('Vizibilitate pe densitati modificata | masuratori complete'))
                if display_notes:
                    ax.text(.01,.02,'\n'.join(display_notes),transform=ax.transAxes,color='#e3ebff',fontsize=self.legend_font.value(),zorder=30,
                            bbox=dict(facecolor='#07101c',edgecolor='#7087a8',alpha=.9,pad=3)).set_gid('display_persistence_scope' if finite_window else 'density_visibility_scope')

                if cb is not None:cb.set_label(tr(presentation["colorbar_label"])+f" — CH{data.channel}",color="#cfdfef",labelpad=10)
                ax.legend(handles=eye_handles,facecolor="#192435",edgecolor="#34485f",
                          labelcolor="white",loc="upper right",fontsize=9)
                if self.mask_enabled.isChecked():
                    hit=np.zeros(len(t),dtype=bool); segment_hits=0; covered=True
                    for vertices in self.current_vertices():
                        result,inside=mask_metrics(t,v,w,vertices,continuous=data.kind=="waveform",ui=ui)
                        hit|=inside; segment_hits+=result["mask_segment_hits"]
                        covered=covered and result["mask_covered"]
                        tag_artist(ax.add_patch(Polygon(np.column_stack([(vertices[:,0]+display_dx)/xs,(vertices[:,1]+display_dy)/ys]),
                            closed=True,facecolor="#ff4060",edgecolor="#ff9faf",alpha=.28,lw=1.5)),"mask")
                    population=float(np.asarray(w)[hit].sum())
                    self.metrics.update(mask_population_hits=population,mask_segment_hits=segment_hits,
                        mask_status="INTERSECTII" if population or segment_hits else (
                            "FARA INTERSECTII OBSERVATE" if covered else "NEDETERMINAT: suport insuficient"),
                        mask_covered=covered,
                        mask_result_scope="Masca selectata, date finite; NU certificare de standard sau BER.")
                    if self.mask_polygons is None:
                        eh=self.metrics.get("eye_height_observed_v")
                        ew=self.metrics.get("eye_width_observed_s")
                        self.metrics["eye_height_margin_v"]=None if eh is None else eh-self.mask_height.value()*1e-3
                        self.metrics["eye_width_margin_s"]=None if ew is None else ew-self.mask_width.value()*1e-12
                        margins=[self.metrics["eye_height_margin_v"],self.metrics["eye_width_margin_s"]]
                        self.metrics["opening_limits_result"]=(
                            "SUB pragul selectat (observat)" if any(x is not None and x<0 for x in margins) else
                            "NEDETERMINAT" if any(x is None for x in margins) else
                            "PESTE pragurile selectate (observat; fara certificare)")
                    idx=np.flatnonzero(hit & (np.asarray(w)>0))
                    if idx.size:
                        idx=idx[::max(1,math.ceil(len(idx)/10000))]
                        tag_artist(ax.scatter((t[idx]+display_dx)/xs,(v[idx]+display_dy)/ys,s=8,c="#ff4565",alpha=.7,label="Mask hits"),"mask")
            ax.set_title(self.title.text()+" — "+data.name,color="#e7f3ff",fontsize=self.title_font.value(),pad=8 if self.embedded else 12)
            dx,dy=self.eye_display_shift(data)
            ax.set_xlabel(tr(self.xlabel.text())+" ["+self.xunit.currentText()+"]",color="#cfdfef",fontsize=self.xfont.value())
            ax.set_ylabel(tr(self.ylabel.text())+" ["+self.yunit.currentText()+"]",color="#cfdfef",fontsize=self.yfont.value())
            ax.tick_params(axis="x",labelsize=self.xfont.value()); ax.tick_params(axis="y",labelsize=self.yfont.value())
            if not self.auto_view.isChecked():
                ax.set_xlim((self.center.value()-5*self.tdiv.value())*1e-9/xs,
                            (self.center.value()+5*self.tdiv.value())*1e-9/xs)
            if not self.auto_y.isChecked():
                ax.set_ylim((self.ycenter.value()-5*self.vdiv.value())/ys,
                            (self.ycenter.value()+5*self.vdiv.value())/ys)
            for region in self.regions:
                x0,x1,y0,y1=region["bounds"]
                color=region.get("color",self.region_color);alpha=region.get("alpha",self.region_alpha.value()/100)
                tag_artist(ax.add_patch(Rectangle(((x0+dx)/xs,(y0+dy)/ys),(x1-x0)/xs,(y1-y0)/ys,
                                      facecolor=color,edgecolor=color,alpha=alpha)),"region")
                tag_artist(ax.text((x0+dx)/xs,(y1+dy)/ys,region["name"],color=color,fontsize=self.mfont.value()),"region")
            xlimits,ylimits=ax.get_xlim(),ax.get_ylim()
            configure_ticks(ax,self.axis_tick_steps,self.xunit.currentText(),self.yunit.currentText())
            self.selector=RectangleSelector(ax,self.add_region,useblit=True,button=[1],
                 minspanx=3,minspany=3,spancoords="pixels",interactive=False)
            self.selector.set_active(self.roi_mode.isChecked())
            ax.set_xlim(xlimits);ax.set_ylim(ylimits)
            self.draw_markers(); self.update_metrics()
            if self.mask_enabled.isChecked() and self.mode.currentText()=="Eye diagram":
                status=self.metrics.get("mask_status","NEDETERMINAT")
                color="#ff7e8e" if status=="INTERSECTII" else "#a6e1b8" if status.startswith("FARA") else "#ffcf81"
                self.validation_banner.setText(status+" | "+self.preset.currentText()+" | fara certificare de standard")
                self.validation_banner.setStyleSheet("color:"+color+";padding:6px;border:1px solid "+color+";")
                tag_artist(ax.text(.01,.99,tr("Verificare pe date nefiltrate; fara extrapolare BER"),transform=ax.transAxes,
                        color="#e7f3ff",fontsize=9,va="top",
                        bbox=dict(facecolor="#101722",alpha=.8,edgecolor="none")),"mask")
            else:
                self.validation_banner.setText(
                    (presentation["note"] if self.mode.currentText()=="Eye diagram" else
                     "Trase antialias • masuratori pe esantioanele originale.")+
                    " | Redare: "+self.render_style.currentText())
                self.validation_banner.setStyleSheet("color:#c6dfec;padding:6px;")
            self.ax._studio_limits=dict(x=tuple(self.ax.get_xlim()),y=tuple(self.ax.get_ylim()))
            if getattr(self,"_fit_active_only",False):
                if self.mode.currentText()=="Semnal in timp" and data.kind=="waveform":
                    t=np.asarray(data.t,dtype=float)+data.offset;v=np.asarray(data.v,dtype=float)
                    good=np.isfinite(t)&np.isfinite(v)
                    if np.any(good):
                        x0,x1=float(t[good].min()),float(t[good].max());y0,y1=float(v[good].min()),float(v[good].max())
                        xp=max((x1-x0)*.02,1e-15);yp=max((y1-y0)*.02,1e-12)
                        x0-=xp;x1+=xp;y0-=yp;y1+=yp
                        self.center.setValue((x0+x1)*.5e9);self.tdiv.setValue((x1-x0)*.1e9)
                        self.ycenter.setValue((y0+y1)*.5);self.vdiv.setValue((y1-y0)*.1)
                        self.auto_view.setChecked(False);self.auto_y.setChecked(False)
                        self.ax.set_xlim(x0/xs,x1/xs);self.ax.set_ylim(y0/ys,y1/ys)
                elif active_eye_bounds is not None:
                    x0,x1,y0,y1=active_eye_bounds
                    self.center.setValue((x0+x1)*xs*.5e9);self.tdiv.setValue((x1-x0)*xs*.1e9)
                    self.ycenter.setValue((y0+y1)*ys*.5);self.vdiv.setValue((y1-y0)*ys*.1)
                    self.auto_view.setChecked(False);self.auto_y.setChecked(False)
                    self.ax.set_xlim(x0,x1);self.ax.set_ylim(y0,y1)
                self.ax._studio_limits=dict(x=tuple(self.ax.get_xlim()),y=tuple(self.ax.get_ylim()))
                self._fit_active_only=False
            if self.ax.get_legend():
                for text in self.ax.get_legend().get_texts():
                    text.set_fontsize(self.legend_font.value())
                    for signal in self.signals:
                        if text.get_text().startswith(self.channel_label(signal)+' ('):
                            text._ss_clean_text=self.channel_label(signal);break
            style_figure(self.figure)
            from .plot_presentation import apply_screen
            apply_screen(self.figure,self.plot_presentation.values())
            self.toolbar.update(); self.toolbar.push_current(); self.canvas.draw_idle()
            self.statusBar().showMessage(f"{data.name} | {data.kind} | {len(data.t):,} puncte originale | zoomul nu reduce datele")
        except Exception as exc:
            self.metrics={"status":str(exc)}
            self.validation_banner.setText("Analiza indisponibila: "+str(exc))
            self.ax.text(.5,.5,str(exc),ha="center",va="center",wrap=True,color="#ffb35c",
                         transform=self.ax.transAxes,fontsize=12)
            self.update_metrics(); self.canvas.draw_idle()
        finally: self.refreshing=False

    def update_metrics(self):
        metrics=dict(self.metrics)
        if len(self.markers)>=2:
            a,b=self.markers[-2:]
            metrics.update(marker_delta_t_s=b["t"]-a["t"],marker_delta_v=b["v"]-a["v"])
        if self.last_points:
            t,v,w=self.last_points
            for region in self.regions:
                x0,x1,y0,y1=region["bounds"]
                keep=(t>=x0)&(t<=x1)&(v>=y0)&(v<=y1)
                stats=weighted_stats(v[keep],w[keep])
                for key,value in stats.items(): metrics[region["name"]+" / "+key]=value
        self.table_metrics=metrics
        self.refresh_table_views()

    def refresh_table_views(self):
        metrics=self.table_metrics
        for table in (self.metric_table,self.marker_table,self.characteristics.tree):style_table(table,self.table_font.value())
        priority=["mask_status","opening_limits_result","peak_to_peak_v","eye_height_observed_v",
                  "eye_height_3sigma_v","eye_width_3sigma_s","eye_width_observed_s","eye_height_margin_v","eye_width_margin_s","mask_population_hits",
                  "mask_segment_hits","rms_v","frequency_hz","rise_10_90_s","fall_10_90_s"]
        if self.mode.currentText()=="Eye diagram":priority=list(EYE_KEYS)
        elif self.selected() is not None and self.selected().kind=="sparameter":
            priority=["minimum_db","minimum_frequency_hz","maximum_db","maximum_frequency_hz",
                      "threshold_bandwidth_hz","insertion_loss_best_db","insertion_loss_worst_db",
                      "return_loss_worst_db","group_delay_median_s","limit_pass","limit_failed_points",
                      "limit_worst_margin_db","validation_warning_count"]
        ordered=[(key,metrics[key]) for key in priority if key in metrics]
        ordered += [(key,value) for key,value in metrics.items() if key not in priority]
        ordered=[(key,value) for key,value in ordered if self.table_preferences.accepts(key,value)]
        labels={"peak_to_peak_v":"Peak-to-peak","eye_height_observed_v":"Eye height observat",
                "eye_height_3sigma_v":"Eye height 3-sigma estimat","eye_width_3sigma_s":"Eye width 3-sigma estimat","eye_width_observed_s":"Eye width observat","mask_population_hits":"Populatie in masca",
                "mask_segment_hits":"Segmente intersectate","frequency_hz":"Frecventa fronturilor",
                "rise_10_90_s":"Rise time 10–90%","fall_10_90_s":"Fall time 90–10%",
                "eye_height_margin_v":"Marja verticala observata","eye_width_margin_s":"Marja orizontala observata"}
        labels.update({"minimum_db":"Minimum dB","minimum_frequency_hz":"Frecvența minimum",
                       "maximum_db":"Maximum dB","maximum_frequency_hz":"Frecvența maximum",
                       "threshold_bandwidth_hz":"Bandă la prag","insertion_loss_best_db":"Insertion loss minim",
                       "insertion_loss_worst_db":"Insertion loss maxim","return_loss_worst_db":"Return loss minim",
                       "group_delay_median_s":"Group delay median","limit_pass":"Limit line PASS/FAIL",
                       "limit_failed_points":"Puncte în afara limitelor","limit_worst_margin_db":"Marja minimă limit line",
                       "validation_warning_count":"Avertismente import"})
        labels.update(EYE_LABELS)
        self.metric_table.setRowCount(len(ordered))
        for i,(key,value) in enumerate(ordered):
            text="N/A (suport insuficient)" if unavailable(value) else f"{value:.9g}" if isinstance(value,float) else str(value)
            if not unavailable(value) and isinstance(value,(float,int)):
                if key.endswith("_s"):text=EngFormatter(unit="s",places=4)(value)
                elif key.endswith("_v"):text=EngFormatter(unit="V",places=4)(value)
                elif key.endswith("_hz"):text=EngFormatter(unit="Hz",places=4)(value)
                elif key.endswith("_percent"):text=f"{value:.4g} %"
            eye_text=format_eye_value(key,value,self.xunit.currentText(),self.yunit.currentText())
            if eye_text is not None:text=eye_text
            self.metric_table.setItem(i,0,Q.QTableWidgetItem(labels.get(key,key)))
            self.metric_table.setItem(i,1,Q.QTableWidgetItem(text))
        self.metric_table.fit_contents()
        self.characteristics.table_preferences=self.table_preferences
        if self.selected():
            self.characteristics.update_values(self.selected(),metrics,self.mode.currentText()=="Eye diagram",self.xunit.currentText(),self.yunit.currentText())
        self.metrics_changed.emit(metrics)

    def draw_markers(self):
        for artist in self.marker_artists:
            try: artist.remove()
            except (ValueError,NotImplementedError): pass
        self.marker_artists=[]
        xs=TIME_SCALES[self.xunit.currentText()]; ys=VOLT_SCALES[self.yunit.currentText()]
        dx,dy=self.eye_display_shift()
        marker_handles=[];marker_labels=[];self.marker_label_artists=[]
        for m in self.markers:
            x,y=(m["t"]+dx)/xs,(m["v"]+dy)/ys
            label=f"{m.get('name','Marker')} · {m['t']*1e9:.5g} ns, {m['v']:.5g} V"
            point=self.ax.scatter([x],[y],s=25,c="#f7df6f")
            self.marker_artists.extend([
                self.ax.axvline(x,color="#f7df6f",alpha=.6,lw=.7,ls="--"),
                self.ax.axhline(y,color="#f7df6f",alpha=.3,lw=.7,ls="--"),
                point])
            annotation=self.ax.annotate(m.get("name","Marker"),(x,y),xytext=m.get('label_offset',(6,8)),textcoords="offset points",
                                 color="#f7df6f",fontsize=self.mfont.value(),picker=True)
            self.marker_artists.append(annotation);self.marker_label_artists.append(annotation)
            if m.get('legend',False):
                marker_handles.append(Line2D([],[],marker='o',linestyle='None',color='#f7df6f'))
                marker_labels.append(label)
        for artist in self.marker_artists:tag_artist(artist,"marker")
        legend=self.ax.get_legend()
        if self.markers or getattr(self,'_marker_legend_labels',[]):
            old_labels=list(getattr(self,'_marker_legend_labels',[]))
            handles=list(legend.legend_handles) if legend else self.ax.get_legend_handles_labels()[0]
            labels=[item.get_text() for item in legend.get_texts()] if legend else self.ax.get_legend_handles_labels()[1]
            kept=[(h,l) for h,l in zip(handles,labels) if l not in old_labels]
            if legend:legend.remove()
            kept.extend(zip(marker_handles,marker_labels))
            self._marker_legend_labels=marker_labels
            if kept:self.ax.legend([h for h,_ in kept],[l for _,l in kept],facecolor="#192435",edgecolor="#34485f",labelcolor="white",loc="upper right",fontsize=9)
        if self.markers or getattr(self,'_marker_legend_labels',[]):
            from .plot_presentation import apply_screen
            apply_screen(self.figure,self.plot_presentation.values())

    def update_marker_table(self):
        self.marker_table.blockSignals(True); self.marker_table.setRowCount(len(self.markers))
        for i,m in enumerate(self.markers):
            for j,val in enumerate((m.get("name","Marker"),f"{m['t']*1e9:.12g}",f"{m['v']:.12g}")):
                self.marker_table.setItem(i,j,Q.QTableWidgetItem(val))
            item=Q.QTableWidgetItem();item.setFlags(QtCore.Qt.ItemIsEnabled|QtCore.Qt.ItemIsUserCheckable|QtCore.Qt.ItemIsSelectable)
            item.setCheckState(QtCore.Qt.Checked if m.get('legend',False) else QtCore.Qt.Unchecked);self.marker_table.setItem(i,3,item)
        self.marker_table.blockSignals(False); self.update_metrics()

    def edit_marker(self,row,col):
        if row>=len(self.markers):return
        try:
            m=self.markers[row]
            if col==0: m["name"]=self.marker_table.item(row,col).text()
            elif col==3:m['legend']=self.marker_table.item(row,col).checkState()==QtCore.Qt.Checked
            else:
                value=float(self.marker_table.item(row,col).text())
                if not math.isfinite(value): raise ValueError("Valoare nefinita.")
                m["t" if col==1 else "v"]=value*(1e-9 if col==1 else 1)
            self.draw_markers(); self.update_metrics(); self.canvas.draw_idle()
        except ValueError as exc: self.error(exc); self.update_marker_table()

    def remove_marker(self):
        row=self.marker_table.currentRow()
        if row>=0:
            self.markers.pop(row); self.update_marker_table(); self.draw_markers(); self.canvas.draw_idle()

    def toggle_marker(self,on):
        if on:self.roi_mode.setChecked(False)

    def toggle_roi(self,on):
        if on:self.marker_mode.setChecked(False)
        if hasattr(self,"selector"):self.selector.set_active(on)

    def press(self,event):
        if hasattr(self,'quick_tools') and (self.quick_tools.armed or self.quick_tools.drag):return
        if self.selected() is not None and self.selected().kind=='sparameter':return
        if event.inaxes is not getattr(self,"ax",None) or event.button!=1:return
        if self.roi_mode.isChecked():return
        if event.xdata is None:return
        renderer=self.canvas.get_renderer()
        for i,annotation in enumerate(getattr(self,'marker_label_artists',[])):
            try:hit=annotation.get_visible() and annotation.get_window_extent(renderer).expanded(1.25,1.4).contains(event.x,event.y)
            except (AttributeError,ValueError):hit=annotation.contains(event)[0]
            if hit:
                if self.toolbar.mode:
                    mode=getattr(self.toolbar.mode,'name','')
                    if mode=='PAN':self.toolbar.pan()
                    elif mode=='ZOOM':self.toolbar.zoom()
                self.dragging=i;self.dragging_label=True;self._marker_drag_pixel=(event.x,event.y);return
        if self.toolbar.mode:return
        dx,dy=self.eye_display_shift()
        for i,m in enumerate(self.markers):
            px,py=self.ax.transData.transform(((m["t"]+dx)/TIME_SCALES[self.xunit.currentText()],
                                              (m["v"]+dy)/VOLT_SCALES[self.yunit.currentText()]))
            if (px-event.x)**2+(py-event.y)**2<144:self.dragging=i;return
        if self.marker_mode.isChecked():
            self.markers.append(dict(name=f"M{len(self.markers)+1}",t=event.xdata*TIME_SCALES[self.xunit.currentText()]-dx,
                                     v=event.ydata*VOLT_SCALES[self.yunit.currentText()]-dy))
            self.update_marker_table(); self.draw_markers(); self.canvas.draw_idle()

    def motion(self,event):
        if self.dragging is None or event.inaxes is not self.ax:return
        m=self.markers[self.dragging]
        if self.dragging_label:
            oldx,oldy=self._marker_drag_pixel;offset=list(m.get('label_offset',(6,8)))
            offset[0]+=(event.x-oldx)*72/self.figure.dpi;offset[1]+=(event.y-oldy)*72/self.figure.dpi
            m['label_offset']=tuple(offset);self._marker_drag_pixel=(event.x,event.y)
            if self.dragging<len(self.marker_label_artists):
                self.marker_label_artists[self.dragging].set_position(m['label_offset'])
            self.canvas.draw_idle();return
        if event.xdata is None:return
        dx,dy=self.eye_display_shift()
        m.update(t=event.xdata*TIME_SCALES[self.xunit.currentText()]-dx,v=event.ydata*VOLT_SCALES[self.yunit.currentText()]-dy)
        self.draw_markers(); self.canvas.draw_idle()

    def release(self,_):
        if self.dragging is not None:self.dragging=None;self.dragging_label=False;self.update_marker_table()

    def scroll(self,event):
        if event.inaxes is not self.ax or event.xdata is None or event.ydata is None:return
        self.toolbar.push_current()
        scale=.8 if event.button=="up" else 1.25
        lo,hi=self.ax.get_xlim(); bottom,top=self.ax.get_ylim()
        self.ax.set_xlim(event.xdata+(lo-event.xdata)*scale,event.xdata+(hi-event.xdata)*scale)
        self.ax.set_ylim(event.ydata+(bottom-event.ydata)*scale,event.ydata+(top-event.ydata)*scale)
        self.toolbar.push_current()
        self.canvas.draw_idle()

    def add_region(self,start,end):
        if start.xdata is None or end.xdata is None:return
        xs=TIME_SCALES[self.xunit.currentText()]; ys=VOLT_SCALES[self.yunit.currentText()]
        dx,dy=self.eye_display_shift()
        x0,x1=sorted([start.xdata*xs-dx,end.xdata*xs-dx]); y0,y1=sorted([start.ydata*ys-dy,end.ydata*ys-dy])
        self.regions.append(dict(name=self.zone_name.text().strip() or f"Zona {len(self.regions)+1}",
                                 bounds=[x0,x1,y0,y1],color=self.region_color,alpha=self.region_alpha.value()/100))
        self.zone_name.setText(f"Zona {len(self.regions)+1}"); self.schedule()

    def clear_regions(self):
        self.regions=[]; self.schedule()

    def export_image(self):
        try:
            if self.render_timer.isActive() or self.render_pending:self.render_timer.stop();self.render()
            settings=ExportSettings.from_dict(asdict(self.export_settings))
            settings.dpi=self.dpi.value()
            dialog=ExportDialog(settings,self,screen_size=self.canvas.get_width_height(),report=self.export_report_context())
            if dialog.exec()!=Q.QDialog.Accepted:return
            settings=dialog.values();settings.validate()
            self.export_settings=settings
            self.dpi.setValue(settings.dpi)
            extension="jpg" if settings.format=="jpg" else settings.format
            filters={"png":"PNG (*.png)","jpg":"JPEG (*.jpg *.jpeg)","svg":"SVG (*.svg)","pdf":"PDF (*.pdf)"}
            path,_=Q.QFileDialog.getSaveFileName(self,"Export imagine",f"signal.{extension}",filters[settings.format])
            if not path:return
            if not Path(path).suffix:path+="."+extension
            if self.render_timer.isActive() or self.render_pending:self.render_timer.stop();self.render()
            export_figure(self.figure,path,settings,report=self.export_report_context())
            self.statusBar().showMessage(f"Salvat: {path} | {settings.width} x {settings.height} px | {settings.dpi} DPI")
        except Exception as exc:self.error(exc)

    def export_report_context(self):
        source=self.selected()
        legend=self.ax.get_legend();channels=[]
        if legend:
            for label in legend.get_texts():
                signal=next((s for s in self.signals if label.get_text().startswith(f'CH{s.channel} — ')),None)
                if signal:channels.append(dict(channel=signal.channel,name=signal.name,role=signal.role,
                                               opacity=signal.opacity,style='persistenta' if signal.eye_heatmap else self.render_style.currentText()))
        return dict(mode=self.mode.currentText(),channel_label=self.channel_label(source) if source else 'Niciun canal',
            channels=channels,
            metrics=self.metrics.copy(),markers=[m.copy() for m in self.markers],
            xunit=self.xunit.currentText(),yunit=self.yunit.currentText(),
            xscale=TIME_SCALES[self.xunit.currentText()],yscale=VOLT_SCALES[self.yunit.currentText()],
            display_shift=self.eye_display_shift(source),clock_recovery=self.clock_recovery_report())

    def write_json(self,path,obj):
        try:Path(path).write_text(json.dumps(safe_json(obj),indent=2,ensure_ascii=False,allow_nan=False),encoding="utf-8")
        except Exception as exc:self.error(exc)

    def report(self):
        self.save_active_view_state()
        return dict(tool="Signal Studio",app_version=__version__,generated_utc=datetime.now(timezone.utc).isoformat(),
              scope="Exploratory analysis; not standards certification",
              metrics=self.metrics,markers=self.markers,regions=self.regions,ber_settings=self.ber_settings,
              sources=[dict(path=s.path,name=s.name,kind=s.kind,offset_s=s.offset,note=s.note,
                            import_options=s.import_options,channel=s.channel,color=s.color,
                            opacity=s.opacity,role=s.role,line_style=s.line_style,line_width=s.line_width,fine_eye=s.fine_eye,eye_heatmap=s.eye_heatmap,
                            eye_cleanup=s.eye_cleanup,eye_cleanup_strength=s.eye_cleanup_strength,eye_resolution=s.eye_resolution,
                            eye_cleanup_mode=s.eye_cleanup_mode,eye_background=s.eye_background,
                            eye_publication_quality=s.eye_publication_quality,
                            display_window_info=s.eye_trace_cache.get('direction_grid',{}).get('persistence_info',{}) if s.eye_persistence_ns>0 else {},eye_persistence_ns=s.eye_persistence_ns,eye_persistence_position=s.eye_persistence_position,eye_transition_view=s.eye_transition_view,eye_tone_enabled=s.eye_tone_enabled,eye_tone_preserve=s.eye_tone_preserve,eye_tone_floor=s.eye_tone_floor,eye_tone_gamma=s.eye_tone_gamma,eye_tone_exposure=s.eye_tone_exposure,
                            **{field:getattr(s,field) for field in BAND_FIELDS},
                            eye_noise_action=s.eye_noise_action,eye_signal_threshold=s.eye_signal_threshold,eye_noise_opacity=s.eye_noise_opacity,eye_model_band_percent=s.eye_model_band_percent,classification_info=s.eye_probability_cache.get("info",{}) if s.eye_cleanup_mode=="Model semnal/fundal" else {},
                            display_voltage_reference_v=s.eye_reference_v if self.eye_zero_voltage.isChecked() else None,initial_view=s.initial_view,view_state=s.view_state) for s in self.signals],
              export_settings=asdict(self.export_settings),
              table_preferences=asdict(self.table_preferences),
              display_fonts=dict(x_pt=self.xfont.value(),y_pt=self.yfont.value(),legend_pt=self.legend_font.value(),
                                 marker_pt=self.mfont.value(),table_px=self.table_font.value()),
              measurement_model=self.characteristics.model.currentText(),
              measurement_scope="Full source; observed jitter only. Eye histogram is binned; no RJ/DJ separation or BER extrapolation.",
              display_references=dict(eye_time_shift_s=self.eye_time_shift_s,eye_centre_zero=self.eye_zero_time.isChecked(),voltage_midlevel_zero=self.eye_zero_voltage.isChecked(),
                  scope="Display translations only. Markers, regions, mask tests and numerical metrics use original coordinates."),
              ui_s=self.ui.value()*1e-12,clock_reference=self.reference().name if self.reference() else None,
              clock_recovery=self.clock_recovery_report(),
              clock_ui_divisions=self.divisions.value(),clock_threshold_auto=self.clock_auto.isChecked(),
              clock_threshold_v=self.clock_threshold.value(),clock_hysteresis_percent=self.clock_hysteresis.value(),mask_enabled=self.mask_enabled.isChecked(),
              mask_polygons=self.current_vertices() if self.mask_enabled.isChecked() else [],
              mask_custom=self.mask_polygons is not None,
              mask_geometry=dict(shape=self.shape.currentText(),width_ps=self.mask_width.value(),
                  height_mv=self.mask_height.value(),center_ps=self.mask_cx.value(),center_v=self.mask_cy.value(),
                  preset_index=self.preset.currentIndex()),
              mask_provenance=self.mask_provenance,test_context=self.test_context.text(),
              histogram_resolution=[self.binx.value(),self.biny.value()],
              eye_center_s=self.eye_center.value()*1e-12,vref_v=self.vref.value(),
              eye_auto_measure=self.eye_auto_measure.isChecked(),eye_interpolation=self.eye_interpolation.currentData(),
              occupancy_threshold=self.occupancy.value(),
              display_rendering=dict(style=self.render_style.currentText(),
                  persistence_sigma_px=self.smoothing.value(),contrast_percentile=self.contrast.value(),
                  waveform_width=self.line_width.value(),sample_points=self.sample_points.isChecked(),
                  measurements_use_unfiltered_data=True))

    def export_report(self):
        path,_=Q.QFileDialog.getSaveFileName(self,"Raport analiza","analiza.json","JSON (*.json)")
        if path:self.write_json(path,self.report())

    def save_session(self):
        path,_=Q.QFileDialog.getSaveFileName(self,"Salveaza sesiune","sesiune.json","JSON (*.json)")
        if not path:return
        self.write_json(path,self.session_payload())

    def session_payload(self):
        obj=self.report()
        obj["session"]=True; obj["mode"]=self.mode.currentText()
        obj["styles"]=dict(xunit=self.xunit.currentText(),yunit=self.yunit.currentText(),
            title=self.title.text(),xlabel=self.xlabel.text(),ylabel=self.ylabel.text(),
            xfont=self.xfont.value(),yfont=self.yfont.value(),mfont=self.mfont.value(),
            title_font=self.title_font.value(),legend_font=self.legend_font.value())
        obj['styles']['table_font']=self.table_font.value()
        obj['table_preferences']=asdict(self.table_preferences)
        obj["visibility"]=[s.visible for s in self.signals]
        obj["selected_index"]=self.list.currentRow()
        obj["clock_index"]=self.clock.currentData()
        obj["view"]=dict(presentation=self.plot_presentation.values(),auto=self.auto_view.isChecked(),center_ns=self.center.value(),
                        show_density_notice=self.show_density_notice.isChecked(),
                        time_div_ns=self.tdiv.value(),log_density=self.log_density.isChecked(),
                        overlay=self.eye_overlay.isChecked(),cmap=self.cmap.currentText(),
                        eye_time_shift_s=self.eye_time_shift_s,eye_colors=self.eye_colors.currentText(),eye_zero_time=self.eye_zero_time.isChecked(),eye_zero_voltage=self.eye_zero_voltage.isChecked(),auto_y=self.auto_y.isChecked(),
                        ycenter_v=self.ycenter.value(),volts_div=self.vdiv.value(),axis_tick_steps=self.axis_tick_steps.copy())
        obj["overlay_channels"]=self.overlay_channels
        for record,source in zip(obj['sources'],self.signals):
            record.update({key:value for key,value in vars(source).items() if key.startswith('sparam_') and key not in ('sparam_values','sparam_matrix','sparam_raw_values')})
            record['ab_cursors']=source.ab_cursors.copy()
        return obj

    def load_session(self):
        path,_=Q.QFileDialog.getOpenFileName(self,"Incarca sesiune","","JSON (*.json)")
        if not path:return
        try:
            obj=json.loads(Path(path).read_text())
            self.load_session_payload(obj)
        except Exception as exc:self.error(exc)

    def load_session_payload(self,obj):
        if not obj.get("session"):raise ValueError("Acesta nu este un fisier de sesiune.")
        if self.loading:raise ValueError("Asteapta finalizarea importului curent.")
        self.signals=[]; self._waveform_analysis=None; self.list.clear(); self.next_channel_id=1;self.applied_import_views.clear();self.update_clock_list()
        self.table_metrics={}
        self.pending_session=obj
        saved_ber=obj.get("ber_settings",{})
        self.ber_settings={str(key):dict(value) for key,value in saved_ber.items() if isinstance(value,dict)} if isinstance(saved_ber,dict) else {}
        self.markers=obj.get("markers",[]);self.regions=obj.get("regions",[])
        self.ui.setValue(obj.get("ui_s",400e-12)*1e12)
        self.mask_polygons=([np.array(p) for p in obj.get("mask_polygons",[])] or None
                           ) if obj.get("mask_custom",True) else None
        self.mask_provenance=obj.get("mask_provenance",{})
        self.mask_enabled.setChecked(obj.get("mask_enabled",False))
        styles=obj.get("styles",{})
        self.table_preferences=TablePreferences.from_dict(obj.get('table_preferences',{}))
        for key in ("xunit","yunit"):
            getattr(self,key).setCurrentText(styles.get(key,getattr(self,key).currentText()))
        for key in ("title","xlabel","ylabel"):getattr(self,key).setText(styles.get(key,getattr(self,key).text()))
        for key in ("xfont","yfont","mfont","title_font","legend_font","table_font"):getattr(self,key).setValue(styles.get(key,0 if key=='table_font' else getattr(self,key).value()))
        self.apply_table_preferences()
        for i,source in enumerate(obj.get("sources",[])):
            source=dict(source);source["visible"]=obj.get("visibility",[True]*len(obj["sources"]))[i]
            source.setdefault("line_width",obj.get("display_rendering",{}).get("waveform_width",1.25))
            self.load_path(source["path"],{**source.get("import_options",{}),'kind':source['kind']},source)
        self.update_marker_table()

    def restore_controls(self,obj):
        self.refreshing=True
        self.overlay_channels=obj.get("overlay_channels",True)
        self.characteristics.model.setCurrentText(obj.get("measurement_model",MODELS[0]))
        if self.signals:self.list.setCurrentRow(min(obj.get("selected_index",0),len(self.signals)-1))
        self.mode.setCurrentText(obj.get("mode","Eye diagram"))
        self.ui.setValue(obj.get("ui_s",400e-12)*1e12)
        self.divisions.setValue(obj.get("clock_ui_divisions",1))
        self.clock_auto.setChecked(obj.get("clock_threshold_auto",True))
        self.clock_threshold.setValue(obj.get("clock_threshold_v",0))
        self.clock_hysteresis.setValue(obj.get("clock_hysteresis_percent",0))
        recovery=obj.get('clock_recovery') or {}
        self.clock_model.setCurrentText(recovery.get('mode') if recovery.get('mode') in CLOCK_MODELS else RAW_CLOCK)
        for control,key,default,scale in ((self.pll_fn,'natural_frequency_hz',1.5e6,1e6),(self.pll_damping,'damping',.707,1.)):
            try:value=float(recovery.get(key,default))
            except (TypeError,ValueError):value=default
            control.setValue((value if np.isfinite(value) else default)/scale)
        idx=self.clock.findData(obj.get("clock_index",-1))
        self.clock.setCurrentIndex(max(0,idx))
        self.eye_center.setValue(obj.get("eye_center_s",0)*1e12)
        self.vref.setValue(obj.get("vref_v",0))
        self.eye_auto_measure.setChecked(obj.get("eye_auto_measure",False))
        self.eye_interpolation.setCurrentIndex(max(0,self.eye_interpolation.findData(obj.get("eye_interpolation","linear"))))
        self.occupancy.setValue(obj.get("occupancy_threshold",1))
        bins=obj.get("histogram_resolution",[512,256])
        self.binx.setValue(bins[0]);self.biny.setValue(bins[1])
        geometry=obj.get("mask_geometry",{})
        self.preset.blockSignals(True)
        self.preset.setCurrentIndex(min(geometry.get("preset_index",0),len(PRESETS)-1))
        self.preset.blockSignals(False)
        self.shape.setCurrentText(geometry.get("shape","diamond"))
        self.mask_width.setValue(geometry.get("width_ps",160))
        self.mask_height.setValue(geometry.get("height_mv",175))
        self.mask_cx.setValue(geometry.get("center_ps",self.eye_center.value()))
        self.mask_cy.setValue(geometry.get("center_v",self.vref.value()))
        self.test_context.setText(obj.get("test_context",""))
        self.mask_context.setText(self.mask_provenance.get("context","Masca din sesiune"))
        view=obj.get("view",{})
        self.plot_presentation.set_values(view.get('presentation',{}))
        ticks=view.get("axis_tick_steps",{})
        self.axis_tick_steps={key:float(ticks[key]) if isinstance(ticks.get(key),(int,float)) and math.isfinite(ticks[key]) and ticks[key]>=0 else 0.
                              for key in ("x_ns","y_v")}
        rendering=obj.get("display_rendering",{})
        self.render_style.setCurrentText(rendering.get("style","Trase fine"))
        self.smoothing.setValue(rendering.get("persistence_sigma_px",.65))
        self.contrast.setValue(rendering.get("contrast_percentile",99.5))
        self.line_width.setValue(self.selected().line_width if self.selected() else 1.25)
        self.sample_points.setChecked(rendering.get("sample_points",False))
        self.auto_view.setChecked(view.get("auto",True))
        self.center.setValue(view.get("center_ns",0));self.tdiv.setValue(view.get("time_div_ns",1))
        self.log_density.setChecked(view.get("log_density",True))
        self.eye_overlay.setChecked(view.get("overlay",False))
        saved_eye_colors=view.get("eye_colors",EYE_COLORS[0])
        self.eye_colors.setCurrentText("Comparatie clara CH" if saved_eye_colors=="Contururi CH" else saved_eye_colors)
        self.eye_time_shift_s=float(view.get('eye_time_shift_s',0.))
        if not np.isfinite(self.eye_time_shift_s):self.eye_time_shift_s=0.
        self.eye_zero_time.setChecked(view.get('eye_zero_time',False));self.eye_zero_voltage.setChecked(view.get('eye_zero_voltage',False))
        self.show_density_notice.setChecked(view.get('show_density_notice',True))
        self.auto_y.setChecked(view.get("auto_y",True))
        self.ycenter.setValue(view.get("ycenter_v",0));self.vdiv.setValue(view.get("volts_div",.1))
        self.cmap.setCurrentText(view.get("cmap","turbo"))
        self.export_settings=ExportSettings.from_dict(obj.get("export_settings",{}))
        self.export_settings.validate()
        self.dpi.setValue(self.export_settings.dpi)
        current=self.selected();self.population_generation_changed=False
        if current and current.initial_view.get("generation_sha256"):
            saved=next((s for s in obj.get("sources",[]) if s.get("channel")==current.channel),{})
            old=saved.get("initial_view",{})
            self.population_generation_changed=(old.get("generation_sha256")!=current.initial_view["generation_sha256"] or
                old.get("axis_mode")!=current.initial_view.get("axis_mode") or
                old.get("time_start_ps",0.)!=current.initial_view.get("time_start_ps",0.))
            if self.population_generation_changed:
                self.ui.setValue(current.initial_view["ui_ps"])
                self.eye_center.setValue(current.initial_view["eye_center_ps"])
                if self.mask_polygons is None:self.mask_cx.setValue(current.initial_view["eye_center_ps"])
        self.refreshing=False;self.cached_eye=None;self.schedule()

    def open_demo(self):
        folder=EXAMPLES_DIR
        if not folder.exists():
            self.error("Lipsesc exemplele. Ruleaza python -m scripts.make_examples.");return
        self.load_path(folder/"waveform_data.csv",dict(name="Data / exemplu",voltage_column="2"))
        self.load_path(folder/"waveform_data.csv",dict(name="Clock / exemplu",voltage_column="3"))
        self.load_path(folder/"eye_grid.csv",dict(kind="eye",name="Eye / exemplu"))

    def error(self,exc):
        self.log.appendPlainText("EROARE: "+str(exc))
        self.statusBar().showMessage(str(exc))
        Q.QMessageBox.warning(self,"Signal Studio",str(exc))

    def closeEvent(self,event):
        if getattr(self,"help_window",None) is not None:self.help_window.close()
        self.poll_timer.stop()
        self.render_timer.stop()
        self.loader.shutdown(wait=False,cancel_futures=True)
        super().closeEvent(event)


def main(smoke_test=False):
    from .runtime_diagnostics import start,mark
    start()
    from .desktop_identity import configure_desktop_identity,application_icon
    configure_desktop_identity()
    app=Q.QApplication(sys.argv)
    from .version import __version__
    app.setApplicationName('Signal Studio');app.setApplicationVersion(__version__)
    app.setOrganizationName('SignalStudio');app.setWindowIcon(application_icon())
    from .studio_workspace import StudioWorkspaceWindow
    mark('building workspace')
    studio=StudioWorkspaceWindow(Studio);mark('workspace built');studio.show()
    QtCore.QTimer.singleShot(0,lambda:mark('window event loop ready'))
    if not smoke_test:
        from .update_ui import UpdateController
        app.studio_updates=UpdateController(studio)
        QtCore.QTimer.singleShot(1000,app.studio_updates.startup)
        studio.productivity.menu.addAction('Actualizări aplicație…',app.studio_updates.show)
        studio.productivity.menu.addAction('Istoric versiuni / Ce este nou…',app.studio_updates.show_history)
    if smoke_test:QtCore.QTimer.singleShot(1500,app.quit)
    return app.exec()


if __name__=="__main__":
    raise SystemExit(main())
