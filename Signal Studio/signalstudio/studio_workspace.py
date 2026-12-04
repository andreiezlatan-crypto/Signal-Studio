"""Resizable multi-plot workspace and integrated converter, all native Qt."""
from dataclasses import replace
from pathlib import Path
import copy
import json
import math
import sys
from PySide6 import QtCore, QtGui, QtWidgets as Q
from .localization import LocalizedComboBox, tr
from .ansys_converter import AnsysConverter
from .population_tab import PopulationTab
from .ansys_lossless_tab import AnsysLosslessTab
from .sparameter_tab import SParameterTab
from .characteristics_panel import GROUPS, format_value
from .studio_theme import STYLESHEET, setup_native_theme, icon
from .table_view import style_table, MeasurementTable
from .eye_measurements import ordered_metric_keys
from .version import __version__

COMPACT="""
QToolBar {padding:2px; spacing:2px; border-radius:9px;}
QToolBar QToolButton {padding:4px; border-radius:6px;}
QToolBar QLabel {font-size:10px; padding:0 3px;}
QWidget#graphPanel {border:1px solid #30475e; border-radius:10px;}
QWidget#graphPanel[active="true"] {border:1px solid #4bbccb;}
QToolButton {padding:4px; border:0; border-radius:6px; background:#1a2c3e; color:#c7dfea;}
QToolButton:hover {background:#2b485d;}
QToolButton:checked {background:#1b5a6c;}
QDockWidget::title {background:#1b3043; padding:6px; border-radius:7px;}
"""
LAYOUTS=["1 grafic","2 coloane","2 randuri","3 coloane","3 randuri","1 + 2"]
LAYOUT_COUNTS={"1 grafic":1,"2 coloane":2,"2 randuri":2,"3 coloane":3,"3 randuri":3,"1 + 2":3}
LABELS={key:label for rows in GROUPS.values() for key,label,_ in rows}
DEFINITIONS={key:note for rows in GROUPS.values() for key,_,note in rows}


class DragHandle(Q.QToolButton):
    def __init__(self,panel):
        super().__init__(panel);self.panel=panel;self.setIcon(icon("pan",size=16))
        self.setToolTip("Trage acest maner peste alt grafic pentru a schimba pozitiile")
        if sys.platform != 'darwin': self.setCursor(QtCore.Qt.OpenHandCursor)
        self.origin=None

    def mousePressEvent(self,event):
        self.origin=event.position().toPoint();super().mousePressEvent(event)

    def mouseMoveEvent(self,event):
        if self.origin is not None and event.buttons()&QtCore.Qt.LeftButton and (event.position().toPoint()-self.origin).manhattanLength()>=Q.QApplication.startDragDistance():
            drag=QtGui.QDrag(self);mime=QtCore.QMimeData()
            mime.setData("application/x-signal-studio-plot",str(self.panel.number).encode())
            drag.setMimeData(mime);drag.exec(QtCore.Qt.MoveAction);self.origin=None
        else:super().mouseMoveEvent(event)


class GraphPanel(Q.QWidget):
    def __init__(self,studio_factory,number,workspace):
        super().__init__();self.workspace=workspace;self.number=number;self.user_selected=False;self.initial_channel_assigned=number==1
        self.setProperty("help_query","Spatiu de lucru")
        self.setObjectName("graphPanel");self.setAcceptDrops(True);self.setMinimumSize(220,200)
        layout=Q.QVBoxLayout(self);layout.setContentsMargins(7,7,7,7);layout.setSpacing(6)
        header_host=Q.QWidget();header_host.setObjectName('graphPanelHeader')
        self.header=Q.QHBoxLayout(header_host);self.header.setContentsMargins(2,2,2,2);self.header.setSpacing(5);layout.addWidget(header_host)
        self.header.addWidget(DragHandle(self))
        self.badge=Q.QPushButton(f"G{number}");self.badge.setObjectName('graphBadge');self.badge.setMaximumWidth(56)
        self.badge.clicked.connect(lambda:workspace.activate(self));self.header.addWidget(self.badge)
        self.channel=LocalizedComboBox();self.channel.setMinimumWidth(65)
        self.channel.setPlaceholderText(tr('Niciun canal încărcat'));self.channel.setEnabled(False)
        self.channel.setToolTip("Canalul principal al acestui grafic; selectia si masuratorile sunt independente")
        self.channel.setSizePolicy(Q.QSizePolicy.Expanding,Q.QSizePolicy.Fixed);self.header.addWidget(self.channel,1)
        self.mode=LocalizedComboBox();self.mode.addItems(["Timp","Eye"]);self.mode.setMinimumWidth(96)
        self.mode.setMinimumContentsLength(5);self.mode.setSizeAdjustPolicy(Q.QComboBox.AdjustToContents)
        self.mode.setToolTip("Afisare in timp sau eye diagram pentru acest grafic");self.header.addWidget(self.mode)
        def tool(glyph,tip,callback,checkable=False):
            button=Q.QToolButton();button.setIcon(icon(glyph,size=16));button.setIconSize(QtCore.QSize(16,16))
            button.setToolTip(tip);button.setCheckable(checkable);button.clicked.connect(callback);self.header.addWidget(button);return button
        self.overlay=tool("overlay","Suprapune canalele bifate in acest grafic",self.change_overlay,True)
        self.overlay.setChecked(False)
        self.details_button=tool("report","Caracteristici complete, markere si jurnal pentru acest grafic",self.show_details)
        self.table_options_button=tool('table','Fonturi si continut tabel',lambda:self.studio.show_table_settings())
        self.scales_button=tool("axes","Scari comune: copiaza timpul/tensiunea din alt grafic sau seteaza Min, Max, Pas",lambda:self.studio.show_axis_scales())
        tool("export","Exporta acest grafic",self.export_plot)
        tool("maximize","Maximizeaza acest grafic / revino la grila",lambda:workspace.maximize_panel(self))
        self.close_button=tool("close","Inchide acest panou; canalul si configuratia raman disponibile",lambda:workspace.close_panel(self))
        self.split=Q.QSplitter(QtCore.Qt.Vertical);self.split.setChildrenCollapsible(False);layout.addWidget(self.split,1)
        self.studio=studio_factory(embedded=True);self.studio.setWindowFlags(QtCore.Qt.Widget)
        self.studio.axis_sources_provider=lambda:workspace.axis_sources(self)
        self.studio.axis_scales_title=f"G{number} — Scari comune / Min, Max, Pas"
        self.studio.setStyleSheet(STYLESHEET+COMPACT);self.studio.toolbar.setIconSize(QtCore.QSize(16,16))
        self.studio.help_shortcut.setEnabled(False)
        self.studio.overlay_channels=self.overlay.isChecked()
        self.studio.eye_overlay.setChecked(self.overlay.isChecked())
        self.studio.setMinimumSize(200,100);self.split.addWidget(self.studio)
        self.table=MeasurementTable(0,2);self.table.setHorizontalHeaderLabels([f"Masuratori G{number}","Valoare"])
        self.table.setAlternatingRowColors(True);self.table.setShowGrid(False)
        self.table.setMinimumHeight(65);self.table.setMinimumWidth(150)
        self.table.setProperty("help_query","Tabele pe grafice")
        self.table.setEditTriggers(Q.QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True);self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(23);self.split.addWidget(self.table);self.split.setSizes([650,260])
        self.channel.currentIndexChanged.connect(self.change_channel);self.mode.currentTextChanged.connect(self.change_mode)
        self.studio.list.currentRowChanged.connect(self.sync_header)
        self.studio.mode.currentTextChanged.connect(self.sync_mode)
        self.studio.metrics_changed.connect(self.update_metrics)
        self.studio.eye_overlay.toggled.connect(self.sync_eye_overlay)
        self.details_dialog=None
        from .plot_tools import PlotTools
        self.tools=PlotTools(self);self.studio.quick_tools=self.tools

    def refresh_channels(self):
        selected=self.studio.selected();channel=selected.channel if selected else None
        self.channel.blockSignals(True);self.channel.clear()
        for source in self.studio.signals:self.channel.addItem(self.studio.channel_label(source),source.channel)
        self.channel.setCurrentIndex(self.channel.findData(channel));self.channel.blockSignals(False)
        self.channel.setEnabled(bool(self.studio.signals))

    def sync_header(self,*_):
        self.refresh_channels();self.sync_mode()

    def sync_mode(self,*_):
        self.mode.blockSignals(True)
        source=self.studio.selected();sp=source is not None and source.kind=='sparameter'
        items=['S-param'] if sp else ['Timp','Eye','FFT']
        if [self.mode.itemText(i) for i in range(self.mode.count())]!=items:self.mode.clear();self.mode.addItems(items)
        self.mode.setCurrentText('S-param' if sp else "Eye" if self.studio.mode.currentText()=="Eye diagram" else "FFT" if self.studio.mode.currentText()=="FFT spectrum" else "Timp")
        self.mode.setEnabled(not sp)
        self.mode.blockSignals(False)

    def change_channel(self,*_):
        self.workspace.activate(self);self.user_selected=True
        channel=self.channel.currentData()
        for i,source in enumerate(self.studio.signals):
            if source.channel==channel:self.studio.list.setCurrentRow(i);break

    def change_mode(self,text):
        self.workspace.activate(self)
        self.studio.mode.setCurrentText("Eye diagram" if text=="Eye" else "FFT spectrum" if text=="FFT" else "Semnal in timp")

    def change_overlay(self,checked):
        self.workspace.activate(self);self.studio.overlay_channels=checked
        self.studio.eye_overlay.setChecked(checked);self.studio.schedule()

    def sync_eye_overlay(self,checked):
        if self.studio.mode.currentText()=="Eye diagram":
            self.overlay.setChecked(checked);self.studio.overlay_channels=checked

    def update_metrics(self,metrics):
        first=["peak_to_peak_v","rms_v","frequency_hz","period_jitter_pp_s","period_jitter_rms_s",
               "eye_height_observed_v","eye_height_3sigma_v","eye_width_3sigma_s","eye_width_observed_s","eye_hist_jitter_pp_s","mask_status"]
        keys=(ordered_metric_keys(metrics,True) if self.studio.mode.currentText()=="Eye diagram" else
              [key for key in first if key in metrics]+[key for key in metrics if key not in first])
        keys=[key for key in keys if self.studio.table_preferences.accepts(key,metrics[key])]
        style_table(self.table,self.studio.table_font.value())
        scroll=self.table.verticalScrollBar().value();self.table.setRowCount(len(keys))
        for row,key in enumerate(keys):
            label=Q.QTableWidgetItem(LABELS.get(key,key));label.setToolTip(DEFINITIONS.get(key,key))
            self.table.setItem(row,0,label);self.table.setItem(row,1,Q.QTableWidgetItem(format_value(key,metrics[key],self.studio.xunit.currentText(),self.studio.yunit.currentText())))
        self.table.fit_contents()
        self.table.verticalScrollBar().setValue(scroll)

    def show_details(self):
        self.workspace.activate(self)
        if self.details_dialog is None:
            dialog=Q.QDialog(self.studio);dialog.setWindowTitle(f"G{self.number} — Caracteristici si markere")
            dialog.resize(1000,620);Q.QVBoxLayout(dialog).addWidget(self.studio.details)
            self.details_dialog=dialog
        self.studio.details.show();self.details_dialog.show();self.details_dialog.raise_()

    def export_plot(self):
        self.workspace.activate(self);self.studio.export_image()

    def dragEnterEvent(self,event):
        if event.mimeData().hasFormat("application/x-signal-studio-plot"):event.acceptProposedAction()

    def dropEvent(self,event):
        try:source=int(bytes(event.mimeData().data("application/x-signal-studio-plot")).decode())
        except (ValueError,UnicodeError):return
        self.workspace.swap_panels(source,self.number);event.acceptProposedAction()


class ActivationFilter(QtCore.QObject):
    def __init__(self,workspace):super().__init__(workspace);self.workspace=workspace
    def eventFilter(self,widget,event):
        if event.type() in (QtCore.QEvent.MouseButtonPress,QtCore.QEvent.FocusIn,QtCore.QEvent.Wheel) and isinstance(widget,Q.QWidget):
            while widget is not None:
                if isinstance(widget,GraphPanel):
                    if widget.workspace is self.workspace:self.workspace.activate(widget)
                    break
                widget=widget.parentWidget()
        return False


class StudioWorkspaceWindow(Q.QMainWindow):
    def __init__(self,studio_factory,tools_directory=None):
        super().__init__();setup_native_theme();self.setStyleSheet(STYLESHEET+COMPACT)
        self.setWindowTitle(f"Signal Studio {__version__} — Signal Analysis Workspace");self.resize(1540,980)
        from .desktop_identity import application_icon
        self.setWindowIcon(application_icon())
        self.syncing=False;self.restoring=False;self.active=None;self.order=[1,2,3];self.maximized=None;self.focus_mode=False
        self.layout_sizes={};self.grid_maximized=False;self.current_grid_mode=LAYOUTS[0]
        self.closed=set()
        self.panels=[GraphPanel(studio_factory,i+1,self) for i in range(3)]
        self.toolbar=Q.QToolBar("Signal Studio");self.toolbar.setObjectName("workspaceToolbar")
        self.toolbar.setIconSize(QtCore.QSize(16,16));self.addToolBar(self.toolbar)
        self.toolbar.setMovable(False)
        brand=Q.QLabel('Signal Studio');brand.setObjectName('workspaceBrand')
        self.toolbar.addWidget(brand);self.toolbar.addSeparator()
        self.graph_actions=[]
        for glyph,label,callback in (("import","Importa",self.import_source),
                ("demo","Exemple",lambda:self.active.studio.open_demo()),("export","Export",lambda:self.active.export_plot()),
                ("ansys","Ansys",self.use_lossless_source),
                ("report","Raport",self.export_report),("save","Salveaza",self.save_session),("open","Deschide",self.load_session)):
            action=self.toolbar.addAction(icon(glyph,size=16),label,callback)
            if label=='Importa':self.toolbar.widgetForAction(action).setProperty('primary',True)
            if label in ("Exemple","Export","Raport","Ansys"):self.graph_actions.append(action)
            self.toolbar.widgetForAction(action).setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self.toolbar.addSeparator();self.layout_choice=LocalizedComboBox();self.layout_choice.addItems(LAYOUTS)
        self.layout_choice.setToolTip("Unul, doua sau trei grafice independente, cu separatoare redimensionabile")
        self.toolbar.addWidget(self.layout_choice)
        self.panels_menu=Q.QToolButton();self.panels_menu.setText("Panouri");self.panels_menu.setIcon(icon("layout",size=16))
        self.panels_menu.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon);self.panels_menu.setPopupMode(Q.QToolButton.InstantPopup)
        menu=Q.QMenu(self.panels_menu)
        for number in (1,2,3):menu.addAction(f"Arata / redeschide G{number}",lambda checked=False,n=number:self.show_panel(n))
        self.panels_menu.setMenu(menu);self.toolbar.addWidget(self.panels_menu)
        self.settings_action=self.toolbar.addAction(icon("settings",size=16),"Setari")
        self.settings_action.setCheckable(True);self.settings_action.setChecked(True)
        self.tables_action=self.toolbar.addAction(icon("table",size=16),"Tabele")
        self.tables_action.setCheckable(True);self.tables_action.setChecked(True)
        self.focus_action=self.toolbar.addAction(icon("maximize",size=16),"Doar grafice")
        self.focus_action.setCheckable(True);self.focus_action.setShortcut("F11")
        for action in (self.settings_action,self.tables_action,self.focus_action):
            self.toolbar.widgetForAction(action).setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self.help_action=QtGui.QAction(icon('help',size=16),'Ajutor',self)
        self.help_action.setToolTip('Ajutor · F1')
        self.help_action.triggered.connect(self.context_help)
        self.preferences_action=QtGui.QAction(icon('preferences',size=16),'Setări aplicație',self)
        self.preferences_action.triggered.connect(self.show_preferences)
        preference_keys=[QtGui.QKeySequence(QtGui.QKeySequence.Preferences),QtGui.QKeySequence('Ctrl+,')]
        self.preferences_action.setShortcuts(list({key.toString():key for key in preference_keys if not key.isEmpty()}.values()))
        self.preferences_action.setToolTip('Setări aplicație · temă, fonturi, limbă și versiune · Cmd/Ctrl+,')
        self.addAction(self.preferences_action)
        self.tabs=Q.QTabWidget();self.tabs.setObjectName('workspaceTabs');self.setCentralWidget(self.tabs)
        self.preferences_button=Q.QToolButton();self.preferences_button.setObjectName('applicationPreferencesButton')
        self.preferences_button.setDefaultAction(self.preferences_action)
        self.preferences_button.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        if sys.platform != 'darwin': self.preferences_button.setCursor(QtCore.Qt.PointingHandCursor)
        self.help_button=Q.QToolButton();self.help_button.setObjectName('applicationHelpButton')
        self.help_button.setDefaultAction(self.help_action)
        self.help_button.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        if sys.platform != 'darwin': self.help_button.setCursor(QtCore.Qt.PointingHandCursor)
        self.header_actions=Q.QWidget();header_layout=Q.QHBoxLayout(self.header_actions)
        header_layout.setContentsMargins(0,0,0,0);header_layout.setSpacing(4)
        header_layout.addWidget(self.help_button);header_layout.addWidget(self.preferences_button)
        self.tabs.setCornerWidget(self.header_actions,QtCore.Qt.TopRightCorner)
        self.analysis=Q.QWidget();analysis_layout=Q.QVBoxLayout(self.analysis);analysis_layout.setContentsMargins(0,0,0,0)
        self.analysis_stack=Q.QStackedWidget();analysis_layout.addWidget(self.analysis_stack)
        self.graph_page=Q.QWidget();self.grid_layout=Q.QVBoxLayout(self.graph_page);self.grid_layout.setContentsMargins(10,6,10,8);self.analysis_stack.addWidget(self.graph_page)
        self.tabs.addTab(self.analysis,"Grafice & analiza")
        self.converter=AnsysConverter(self);self.tabs.addTab(self.converter,"Convertor Ansys")
        self.population=PopulationTab(self);self.tabs.addTab(self.population,"Creare Population")
        self.lossless=AnsysLosslessTab(lambda:self.active.studio.signals if self.active else [],self)
        self.tabs.addTab(self.lossless,'Export Ansys integral');self.tabs.setUsesScrollButtons(True)
        for index,glyph in enumerate(('signal','ansys','eye','export')):self.tabs.setTabIcon(index,icon(glyph,size=16))
        self.sparameters=SParameterTab(self);self.analysis_stack.addWidget(self.sparameters)
        self.lossless.request_active_source.connect(self.use_lossless_source)
        self.lossless.request_help.connect(lambda:self.active.studio.show_help(topic='Export Ansys integral'))
        self.population.request_active_source.connect(self.use_population_source)
        self.population.open_in_analysis.connect(self.open_population)
        self.converter.request_active_source.connect(self.use_active_source)
        self.converter.open_in_analysis.connect(self.open_converted)
        self.settings_dock=Q.QDockWidget("Setari grafic activ",self);self.settings_dock.setObjectName("settingsDock")
        self.settings_dock.setMinimumWidth(480)
        self.settings_dock.setAllowedAreas(QtCore.Qt.LeftDockWidgetArea|QtCore.Qt.RightDockWidgetArea)
        self.settings_stack=Q.QStackedWidget();self.settings_dock.setWidget(self.settings_stack)
        self.addDockWidget(QtCore.Qt.LeftDockWidgetArea,self.settings_dock)
        for panel in self.panels:
            self.settings_stack.addWidget(panel.studio.settings_widget)
            panel.studio.settings_widget.setVisible(panel.number==1)
            panel.studio.source_added.connect(lambda source,p=panel:self.distribute_source(p,source))
            panel.studio.source_removed.connect(lambda channel,p=panel:self.distribute_removal(p,channel))
            panel.studio.source_renamed.connect(lambda channel,name,p=panel:self.distribute_rename(p,channel,name))
        self.grid_root=None;self.layout_choice.currentTextChanged.connect(self.change_layout)
        self.settings_action.toggled.connect(lambda visible:self.settings_dock.setVisible(visible and self.tabs.currentIndex()==0 and not self.focus_mode))
        self.settings_dock.visibilityChanged.connect(self.sync_settings_action)
        self.tables_action.toggled.connect(self.set_tables_visible)
        self.focus_action.toggled.connect(self.set_focus_mode)
        self.tabs.currentChanged.connect(self.tab_changed);self.analysis_stack.currentChanged.connect(self.analysis_mode_changed)
        self.help_shortcut=QtGui.QShortcut(QtGui.QKeySequence("F1"),self)
        self.help_shortcut.activated.connect(self.context_help)
        self.settings_search_shortcut=QtGui.QShortcut(QtGui.QKeySequence('Ctrl+K'),self)
        self.settings_search_shortcut.activated.connect(self.focus_settings_search)
        self.escape_shortcut=QtGui.QShortcut(QtGui.QKeySequence("Escape"),self)
        self.escape_shortcut.activated.connect(lambda:self.focus_action.setChecked(False) if self.focus_mode else self.restore_maximized())
        self.activation_filter=ActivationFilter(self);Q.QApplication.instance().installEventFilter(self.activation_filter)
        self.rebuild_grid();self.activate(self.panels[0]);self.resizeDocks([self.settings_dock],[500],QtCore.Qt.Horizontal)
        self.restore_timer=QtCore.QTimer(self);self.restore_timer.timeout.connect(self.finish_restore)
        self.status_timer=QtCore.QTimer(self);self.status_timer.timeout.connect(self.update_status);self.status_timer.start(300)
        from .workspace_tools import WorkspaceTools
        self.productivity=WorkspaceTools(self,tools_directory)

    def analysis_mode_changed(self,index):
        sparameters=index==1
        self.settings_dock.setVisible(not sparameters and self.tabs.currentIndex()==0 and self.settings_action.isChecked() and not self.focus_mode)
        self.layout_choice.setEnabled(not sparameters and self.tabs.currentIndex()==0)
        self.panels_menu.setEnabled(not sparameters and self.tabs.currentIndex()==0)
        for action in self.graph_actions: action.setEnabled(not sparameters and self.tabs.currentIndex()==0)
        self.focus_action.setEnabled(not sparameters and self.tabs.currentIndex()==0)

    def show_sparameter_analysis(self,path=None):
        self.tabs.setCurrentIndex(0);self.analysis_stack.setCurrentWidget(self.sparameters)
        if path:self.sparameters.load_path(path)

    def show_waveform_analysis(self):
        self.analysis_stack.setCurrentWidget(self.graph_page);self.analysis_mode_changed(0)

    def show_preferences(self):
        from .app_settings import AppSettingsDialog
        dialog=AppSettingsDialog(self);dialog.exec()

    def focus_settings_search(self):
        self.tabs.setCurrentIndex(0);self.focus_action.setChecked(False);self.settings_action.setChecked(True)
        self.active.studio.settings_search.setFocus();self.active.studio.settings_search.selectAll()

    def panel(self,number):return next(p for p in self.panels if p.number==number)

    def axis_sources(self,target):
        return [(f"G{n} — {self.panel(n).studio.channel_label(self.panel(n).studio.selected())}",self.panel(n).studio)
                for n in self.base_numbers() if n!=target.number and self.panel(n).studio.selected() is not None]

    def activate(self,panel):
        if self.active is panel:return
        previous=self.active;self.active=panel
        if hasattr(self,"settings_stack"):
            self.settings_stack.setCurrentWidget(panel.studio.settings_widget)
            self.settings_dock.setWindowTitle(f"Setari G{panel.number} — grafic activ")
        for p in (previous,panel):
            if p is not None:
                p.setProperty("active",p is panel);p.style().unpolish(p);p.style().polish(p)
        if hasattr(self,'productivity'):self.productivity.update_actions()

    def sync_settings_action(self,visible):
        if self.tabs.currentIndex()==0 and not self.focus_mode:
            self.settings_action.blockSignals(True);self.settings_action.setChecked(visible);self.settings_action.blockSignals(False)

    def base_numbers(self):
        return [n for n in self.order if n not in self.closed][:LAYOUT_COUNTS[self.layout_choice.currentText()]]

    def change_layout(self,*_):
        self.maximized=None
        needed=LAYOUT_COUNTS[self.layout_choice.currentText()]
        for number in self.order:
            if len([n for n in self.order if n not in self.closed])>=needed:break
            self.closed.discard(number)
        self.rebuild_grid()

    def close_panel(self,panel):
        numbers=self.base_numbers()
        if panel.number not in numbers:return
        if len(numbers)==1:
            self.statusBar().showMessage("Pastreaza cel putin un grafic deschis. Poti schimba canalul din antet.")
            return
        vertical=self.layout_choice.currentText() in ("2 randuri","3 randuri")
        self.closed.add(panel.number);self.maximized=None
        if panel.details_dialog:panel.details_dialog.close()
        mode="1 grafic" if len(numbers)==2 else "2 randuri" if vertical else "2 coloane"
        self.layout_choice.blockSignals(True);self.layout_choice.setCurrentText(mode);self.layout_choice.blockSignals(False)
        self.rebuild_grid()

    def show_panel(self,number):
        numbers=self.base_numbers()
        if number not in numbers:
            numbers.append(number);self.closed.discard(number)
            self.order=numbers+[n for n in self.order if n not in numbers]
            vertical=self.layout_choice.currentText() in ("2 randuri","3 randuri")
            mode=("2 randuri" if vertical else "2 coloane") if len(numbers)==2 else ("3 randuri" if vertical else "3 coloane")
            self.layout_choice.blockSignals(True);self.layout_choice.setCurrentText(mode);self.layout_choice.blockSignals(False)
        self.maximized=None;self.rebuild_grid();self.activate(self.panel(number))

    def rebuild_grid(self,*_):
        if self.grid_root is not None and not self.grid_maximized:
            sizes=self.grid_root.sizes()
            if any(sizes):
                self.layout_sizes[self.current_grid_mode]=dict(main=sizes,
                    right=self.grid_root.widget(1).sizes() if self.current_grid_mode=="1 + 2" and self.grid_root.count()==2 else None)
        for panel in self.panels:panel.setParent(self.graph_page);panel.hide()
        if self.grid_root is not None:
            self.grid_layout.removeWidget(self.grid_root);self.grid_root.deleteLater()
        mode=self.layout_choice.currentText()
        numbers=[self.maximized] if self.maximized else self.base_numbers()
        root=Q.QSplitter(QtCore.Qt.Vertical if mode in ("2 randuri","3 randuri") else QtCore.Qt.Horizontal)
        root.setChildrenCollapsible(False)
        self.grid_root=root;self.grid_layout.addWidget(root)
        if len(numbers)==3 and mode=="1 + 2":
            root.addWidget(self.panel(numbers[0]));right=Q.QSplitter(QtCore.Qt.Vertical);right.setChildrenCollapsible(False);root.addWidget(right)
            for n in numbers[1:]:right.addWidget(self.panel(n))
            right.setSizes([500,500]);root.setSizes([600,600])
        else:
            for n in numbers:root.addWidget(self.panel(n))
            root.setSizes([500]*len(numbers))
        for n in numbers:self.panel(n).show()
        root.show();self.grid_layout.activate()
        saved=self.layout_sizes.get(mode) if not self.maximized else None
        if saved:
            if saved.get("main"):root.setSizes(saved["main"])
            if saved.get("right") and mode=="1 + 2" and root.count()==2:root.widget(1).setSizes(saved["right"])
        self.current_grid_mode=mode;self.grid_maximized=self.maximized is not None
        for panel in self.panels:panel.studio.set_render_suspended(panel.number not in numbers or self.tabs.currentIndex()!=0)
        if self.active and self.active.number not in numbers:self.activate(self.panel(numbers[0]))

    def maximize_panel(self,panel):
        self.maximized=None if self.maximized==panel.number else panel.number
        self.rebuild_grid();self.activate(panel)

    def restore_maximized(self):
        if self.maximized is not None:self.maximized=None;self.rebuild_grid()

    def swap_panels(self,source,target):
        if source==target or source not in self.order or target not in self.order:return
        a,b=self.order.index(source),self.order.index(target);self.order[a],self.order[b]=self.order[b],self.order[a]
        self.rebuild_grid()

    def set_tables_visible(self,visible):
        for panel in self.panels:panel.table.setVisible(visible)

    def set_focus_mode(self,enabled):
        if enabled:
            self.focus_previous=(self.settings_action.isChecked(),self.tables_action.isChecked())
            self.focus_mode=True;self.settings_dock.hide();self.set_tables_visible(False)
        else:
            self.focus_mode=False
            settings,tables=getattr(self,"focus_previous",(True,True))
            self.settings_dock.setVisible(settings and self.tabs.currentIndex()==0);self.set_tables_visible(tables)
        self.settings_action.setEnabled(not enabled);self.tables_action.setEnabled(not enabled)

    def update_status(self):
        if self.tabs.currentIndex()==1:self.statusBar().showMessage(self.converter.status.text())
        elif self.tabs.currentIndex()==2:self.statusBar().showMessage(self.population.status.text())
        elif self.tabs.currentIndex()==3:self.statusBar().showMessage(self.lossless.status.text())
        elif self.tabs.currentIndex()==0 and self.analysis_stack.currentWidget() is self.sparameters:self.statusBar().showMessage("Interpretare Touchstone / S-parameters")
        else:self.statusBar().showMessage(f"G{self.active.number} | "+self.active.studio.statusBar().currentMessage())

    def tab_changed(self,index):
        numbers=[self.maximized] if self.maximized else self.base_numbers()
        for panel in self.panels:panel.studio.set_render_suspended(index!=0 or panel.number not in numbers)
        if index==3:
            self.lossless.refresh_sources()
            if not self.lossless.source.text() and self.active.studio.selected():self.lossless.set_from_signal(self.active.studio.selected())
        self.analysis_mode_changed(self.analysis_stack.currentIndex()) if index==0 else None
        self.settings_dock.setVisible(index==0 and self.analysis_stack.currentWidget() is not self.sparameters and self.settings_action.isChecked() and not self.focus_mode)
        self.layout_choice.setEnabled(index==0 and self.analysis_stack.currentWidget() is not self.sparameters)
        self.panels_menu.setEnabled(index==0 and self.analysis_stack.currentWidget() is not self.sparameters)
        for action in self.graph_actions:action.setEnabled(index==0 and self.analysis_stack.currentWidget() is not self.sparameters)
        for action in (self.settings_action,self.tables_action):action.setEnabled(index==0 and not self.focus_mode)
        self.focus_action.setEnabled(index==0 and self.analysis_stack.currentWidget() is not self.sparameters)

    def import_source(self):
        if self.tabs.currentIndex()==1:self.converter.pick_source()
        elif self.tabs.currentIndex()==2:self.population.editor.pick_source()
        elif self.tabs.currentIndex()==3:self.lossless.pick_source()
        else:
            if self.analysis_stack.currentWidget() is self.sparameters:self.sparameters.open_file()
            else:self.auto_import_analysis()

    def auto_import_analysis(self):
        paths,_=Q.QFileDialog.getOpenFileNames(self,"Importă în Grafice & analiză","","Date (*.csv *.CSV *.tsv *.txt *.s*p *.S*P);;Toate (*)")
        if not paths:return
        from .signal_studio import ImportDialog
        for path in paths:
            try:
                from .sparameter import is_sparameter_file
                if is_sparameter_file(path):
                    self.show_waveform_analysis();self.tabs.setCurrentIndex(0);self.active.studio.load_path(path);continue
            except Exception:
                pass
            try:
                dialog=ImportDialog(path,self.active.studio)
                if dialog.exec()==Q.QDialog.Accepted:self.active.studio.load_path(path,dialog.options())
            except Exception as exc:
                self.active.studio.error(exc)

    def distribute_source(self,origin,source):
        origin.refresh_channels()
        if self.syncing or self.restoring:return
        self.syncing=True
        try:
            for panel in self.panels:
                if panel is origin:continue
                if any(s.channel==source.channel for s in panel.studio.signals):continue
                old=panel.studio.list.currentRow()
                previous=panel.studio.session_payload() if old>=0 and (panel.user_selected or panel.initial_channel_assigned) else None
                panel.studio.add_signal(replace(source,import_options=source.import_options.copy(),view_state=copy.deepcopy(source.view_state),ab_cursors=copy.deepcopy(source.ab_cursors),
                    sparam_markers=copy.deepcopy(source.sparam_markers),sparam_zones=copy.deepcopy(source.sparam_zones),sparam_guides=copy.deepcopy(source.sparam_guides),sparam_texts=copy.deepcopy(source.sparam_texts)))
                if previous:
                    panel.studio.restore_controls(previous)
                    panel.studio.applied_import_views.discard(source.channel)
                else:
                    panel.studio.list.setCurrentRow(min(panel.number-1,len(panel.studio.signals)-1))
                    panel.initial_channel_assigned=len(panel.studio.signals)>=panel.number
                panel.refresh_channels()
        finally:self.syncing=False

    def distribute_removal(self,origin,channel):
        if self.syncing or self.restoring:return
        self.syncing=True
        try:
            for panel in self.panels:
                if panel is not origin:
                    panel.studio.remove_channel(channel)
                panel.refresh_channels()
        finally:self.syncing=False

    def distribute_rename(self,origin,channel,name):
        for panel in self.panels:
            if panel is not origin:
                for i,s in enumerate(panel.studio.signals):
                    if s.channel==channel:s.name=name;panel.studio.refresh_channel_item(i)
                panel.studio.update_clock_list();panel.studio.schedule()
            panel.refresh_channels()

    def use_active_source(self):
        source=self.active.studio.selected()
        if source:self.converter.set_source(source.path,dict(source.import_options,kind=source.kind))
        else:self.converter.status.setText("Selecteaza mai intai un canal in analiza sau alege un CSV.")

    def open_converted(self,path):
        kind="eye" if self.converter.source_kind=="eye" or (self.converter.stats or {}).get("format") in ("eye","matrix") else "auto"
        self.tabs.setCurrentIndex(0);self.active.studio.load_path(path,dict(kind=kind))

    def use_population_source(self):
        source=self.active.studio.selected()
        if source:self.population.set_source(source.path,source.import_options)
        else:self.population.status.setText("Selecteaza un canal waveform in analiza sau alege WRITE.csv.")

    def use_lossless_source(self):
        self.lossless.refresh_sources();source=self.active.studio.selected()
        if source:self.lossless.set_from_signal(source)
        else:self.lossless.status.setText('Selecteaza un canal eye din analiza sau alege fisierul original.')
        self.tabs.setCurrentIndex(3)

    def open_population(self,path,ui_ps):
        result=self.population.last_result or {};window=result.get("window_uis",1)
        self.tabs.setCurrentIndex(0);self.active.studio.load_path(path,dict(kind="eye",eye_ui_ps=ui_ps,
            eye_window_uis=window,eye_fit_all=True,eye_time_start_ps=result.get("time_min_ps"),
            eye_center_hint_ps=result.get("eye_center_ps")))

    def context_help(self):
        if self.tabs.currentIndex()==1:self.active.studio.show_help(topic="convertor")
        elif self.tabs.currentIndex()==2:self.active.studio.show_help(topic="Creare Population")
        elif self.tabs.currentIndex()==3:self.active.studio.show_help(topic='Export Ansys integral')
        elif self.tabs.currentIndex()==0 and self.analysis_stack.currentWidget() is self.sparameters:self.statusBar().showMessage('Fișier S-parameter detectat automat. Alege S21/S12 și stilul graficului.')
        else:self.active.studio.show_help(context=True)

    def session_payload(self):
        self.flush_renderers()
        payload=self.active.studio.session_payload()
        payload["workspace"]={"version":1,"layout":self.layout_choice.currentText(),"order":list(self.order),
            "closed":sorted(self.closed),
            "active":self.active.number,"maximized":self.maximized,
            "settings":self.focus_previous[0] if self.focus_mode else self.settings_action.isChecked(),
            "tables":self.focus_previous[1] if self.focus_mode else self.tables_action.isChecked(),
            "window_state":bytes(self.saveState().toBase64()).decode(),
            "converter":self.converter.settings_payload(),"tab":self.tabs.currentIndex(),
            "population":self.population.settings_payload(),
            "lossless_export":self.lossless.settings_payload(),
            "splitters":self.grid_root.sizes(),
            "layout_sizes":copy.deepcopy(self.layout_sizes),
            "right_splitter":self.grid_root.widget(1).sizes() if self.layout_choice.currentText()=="1 + 2" and self.grid_root.count()==2 else None,
            "panels":[dict(number=p.number,session=p.studio.session_payload(),sizes=p.split.sizes(),
                limits=dict(x=list(p.studio.ax.get_xlim()),y=list(p.studio.ax.get_ylim()))) for p in self.panels]}
        for panel in self.panels:
            if panel.studio.render_suspended:panel.studio.set_render_suspended(True)
        return payload

    def save_session(self):
        path,_=Q.QFileDialog.getSaveFileName(self,"Salveaza spatiul de lucru","workspace.json","JSON (*.json)")
        if path:
            try:
                from .workspace_tools import atomic_json
                from .signal_studio import safe_json
                atomic_json(path,safe_json(self.session_payload()));self.productivity.record_recent(path)
            except Exception as exc:self.active.studio.error(exc)

    def load_session(self):
        path,_=Q.QFileDialog.getOpenFileName(self,"Deschide sesiune / spatiu de lucru","","JSON (*.json)")
        if not path:return
        try:self.load_payload(json.loads(Path(path).read_text()));self.productivity.record_recent(path)
        except Exception as exc:self.active.studio.error(exc)

    def load_payload(self,payload):
        if any(p.studio.loading for p in self.panels):raise ValueError("Asteapta importurile curente.")
        if not payload.get("session"):raise ValueError("Fisierul nu este o sesiune Signal Studio.")
        state=payload.get("workspace") or {}
        sessions={p["number"]:p for p in state.get("panels",[]) if p.get("number") in (1,2,3)}
        if any(not info.get("session",{}).get("session") for info in sessions.values()):raise ValueError("Configuratie de grafic invalida.")
        self.focus_action.setChecked(False)
        self.restoring=True;self.restore_state=state
        for panel in self.panels:
            info=sessions.get(panel.number,{"session":copy.deepcopy(payload)})
            panel.studio.load_session_payload(copy.deepcopy(info["session"]))
            panel.user_selected=True
        self.restore_timer.start(80)

    def finish_restore(self):
        if any(p.studio.loading or p.studio.pending_session for p in self.panels):return
        self.restore_timer.stop();state=self.restore_state;self.restoring=False
        order=state.get("order",[1,2,3]);self.order=order if sorted(order)==[1,2,3] else [1,2,3]
        self.closed={n for n in state.get("closed",[]) if n in (1,2,3)}
        if len(self.closed)==3:self.closed.discard(self.order[0])
        self.layout_sizes=copy.deepcopy(state.get("layout_sizes",{}))
        self.maximized=state.get("maximized") if state.get("maximized") in (1,2,3) else None
        mode=state.get("layout",LAYOUTS[0]);self.layout_choice.blockSignals(True)
        self.layout_choice.setCurrentText(mode if mode in LAYOUTS else LAYOUTS[0]);self.layout_choice.blockSignals(False)
        self.rebuild_grid()
        if state.get("window_state"):self.restoreState(QtCore.QByteArray.fromBase64(state["window_state"].encode()))
        self.settings_action.setChecked(state.get("settings",True));self.tables_action.setChecked(state.get("tables",True))
        for info in state.get("panels",[]):
            if info.get("number") in (1,2,3):self.panel(info["number"]).split.setSizes(info.get("sizes",[750,150]))
        if state.get("splitters"):self.grid_root.setSizes(state["splitters"])
        if state.get("right_splitter") and self.layout_choice.currentText()=="1 + 2" and self.grid_root.count()==2:
            self.grid_root.widget(1).setSizes(state["right_splitter"])
        for panel in self.panels:
            panel.refresh_channels();panel.sync_mode();panel.overlay.setChecked(panel.studio.overlay_channels)
            panel.studio.render_timer.stop();panel.studio.render()
        for info in state.get("panels",[]):
            if info.get("number") not in (1,2,3):continue
            studio=self.panel(info["number"]).studio;limits=info.get("limits",{})
            if getattr(studio,"population_generation_changed",False):continue
            for axis in ("x","y"):
                values=limits.get(axis)
                if isinstance(values,list) and len(values)==2 and all(isinstance(v,(int,float)) and math.isfinite(v) for v in values) and values[0]<values[1]:
                    current=getattr(studio.ax,'get_'+axis+'lim')()
                    same=all(math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-12) for a,b in zip(current,values))
                    # A different saved viewport is a legacy native zoom; adopt it
                    # as manual. Restoring an unchanged auto-fit does not lock it.
                    getattr(studio.ax,"set_"+axis+"lim")(values,emit=not same)
            studio.toolbar.update();studio.toolbar.push_current();studio.canvas.draw_idle()
        active=state.get("active",1)
        visible=[self.maximized] if self.maximized else self.base_numbers()
        self.activate(self.panel(active if active in visible else visible[0]))
        self.converter.restore_settings(state.get("converter",{}))
        self.population.restore_settings(state.get("population",{}))
        self.lossless.restore_settings(state.get('lossless_export',{}))
        self.tabs.setCurrentIndex(state.get("tab") if state.get("tab") in (0,1,2,3,4) else 0);self.tab_changed(self.tabs.currentIndex())

    def export_report(self):
        path,_=Q.QFileDialog.getSaveFileName(self,"Raportul celor trei grafice","analiza_workspace.json","JSON (*.json)")
        if path:
            self.flush_renderers()
            self.active.studio.write_json(path,dict(tool="Signal Studio",active=self.active.number,
                plots=[dict(graph=p.number,report=p.studio.report()) for p in self.panels]))
            for panel in self.panels:
                if panel.studio.render_suspended:panel.studio.set_render_suspended(True)

    def flush_renderers(self):
        for panel in self.panels:
            if panel.studio.render_timer.isActive() or panel.studio.render_pending:
                panel.studio.render_timer.stop();panel.studio.render()

    def closeEvent(self,event):
        if hasattr(self,'productivity'):self.productivity.shutdown()
        for p in self.panels:p.tools.history.timer.stop()
        self.restore_timer.stop();self.status_timer.stop();self.converter.shutdown();self.population.shutdown();self.lossless.shutdown()
        Q.QApplication.instance().removeEventFilter(self.activation_filter)
        for panel in self.panels:
            if panel.details_dialog:panel.details_dialog.close()
            panel.studio.close()
        super().closeEvent(event)
