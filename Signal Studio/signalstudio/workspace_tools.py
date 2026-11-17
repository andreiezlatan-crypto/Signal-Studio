"""Workspace recovery, productivity actions, and non-overwriting batch exports."""
from contextlib import ExitStack
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
import json
import tempfile
from PySide6 import QtCore, QtGui, QtWidgets as Q
from matplotlib.backends.backend_pdf import PdfPages
from .studio_theme import icon
from .analysis_compare import ComparisonDialog, comparison_figure
from .analysis_eye_compare import is_eye_comparison
from .style_presets import StyleDialog
from .export_settings import ExportSettings, export_figure, export_appearance


def atomic_json(path, payload):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    file=QtCore.QSaveFile(str(path))
    if not file.open(QtCore.QIODevice.WriteOnly):raise OSError(file.errorString())
    raw=json.dumps(payload,ensure_ascii=False,allow_nan=False,indent=2).encode('utf-8')
    if file.write(raw)!=len(raw) or not file.commit():raise OSError(file.errorString())


def export_batch(workspace, parent, panels, *, png=True, pdf=True, common_axes=False,
                 pair=None, view='Magnitudine (dB)', size=(1920,1080), dpi=180):
    if not panels or not (png or pdf):raise ValueError('Alege graficele și cel puțin un format.')
    if any(p.studio.selected() is None for p in panels):raise ValueError('Un grafic selectat nu are canal încărcat.')
    domains={('sp' if p.studio.selected().kind=='sparameter' else p.studio.mode.currentText()) for p in panels}
    if common_axes and len(domains)>1:raise ValueError('Scările comune necesită același tip de analiză pe graficele selectate.')
    # Validate comparisons before creating an output directory.
    comparisons=[]
    if pair is not None:
        eye=is_eye_comparison(*pair,workspace.active.studio)
        for mode in (('Suprapus','Separat') if eye else ('Suprapus','Separat','Diferență')):
            comparisons.append((mode,*comparison_figure(*pair,mode,view,eye=eye,
                ui_s=workspace.active.studio.ui.value()*1e-12)))
    folder=Path(tempfile.mkdtemp(prefix='SignalStudio_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_',dir=str(parent)))
    states={p.number:p.tools.history.snapshot() for p in panels}
    previous_busy={p.number:p.tools.history.busy for p in panels}
    settings=ExportSettings(width=size[0],height=size[1],dpi=dpi,background='white',format='png')
    manifest=dict(created_utc=datetime.now(timezone.utc).isoformat(),files=[],graphs=[],common_axes=common_axes)
    try:
        for p in panels:p.tools.history.busy=True
        if common_axes:
            ref=panels[0].studio
            for p in panels:
                if p.studio.selected().kind!='sparameter':
                    p.studio.xunit.setCurrentText(ref.xunit.currentText());p.studio.yunit.setCurrentText(ref.yunit.currentText())
                elif p.studio.selected().sparam_view!=ref.selected().sparam_view:
                    raise ValueError('Selectează aceeași mărime S-parameter pentru scări Y comune.')
                p.studio.render_timer.stop();p.studio.render()
            x=(min(p.studio.ax.get_xlim()[0] for p in panels),max(p.studio.ax.get_xlim()[1] for p in panels))
            y=(min(p.studio.ax.get_ylim()[0] for p in panels),max(p.studio.ax.get_ylim()[1] for p in panels))
            for p in panels:p.studio.ax.set_xlim(x,emit=False);p.studio.ax.set_ylim(y,emit=False)
        with ExitStack() as stack:
            pages=stack.enter_context(PdfPages(folder/'raport.pdf')) if pdf else None
            for p in panels:
                s=p.studio
                if not common_axes:s.render_timer.stop();s.render();s.ax.set_xlim(states[p.number]['limits'][0],emit=False);s.ax.set_ylim(states[p.number]['limits'][1],emit=False)
                p.tools.update_cursors()
                name=f'G{p.number}'
                if png:export_figure(s.figure,folder/(name+'.png'),settings);manifest['files'].append(name+'.png')
                if pages:
                    with export_appearance(s.figure,replace(settings,format='pdf')):pages.savefig(s.figure,dpi=dpi)
                source=s.selected();manifest['graphs'].append(dict(graph=p.number,channel=source.channel,name=source.name,
                    source=source.path,kind=source.kind,xlim=list(s.ax.get_xlim()),ylim=list(s.ax.get_ylim()),
                    xunit='GHz' if source.kind=='sparameter' else s.xunit.currentText(),yunit=source.sparam_view if source.kind=='sparameter' else s.yunit.currentText()))
                Q.QApplication.processEvents(QtCore.QEventLoop.ExcludeUserInputEvents)
            for mode,figure,result in comparisons:
                name={'Suprapus':'comparatie_suprapusa','Separat':'comparatie_separata','Diferență':'diferenta'}[mode]
                if png:export_figure(figure,folder/(name+'.png'),settings);manifest['files'].append(name+'.png')
                if pages:
                    with export_appearance(figure,replace(settings,format='pdf')):pages.savefig(figure,dpi=dpi)
            if comparisons:
                result=comparisons[0][2]
                manifest['comparison']=dict(a=pair[0].name,b=pair[1].name,view='Eye diagram' if result.get('kind')=='eye' else view if pair[0].kind=='sparameter' else 'Tensiune (V)',unit=result['unit'],rmse=result['rmse'],maximum=result['maximum'],bounds=result['bounds'],note=result['note'])
        if pdf:manifest['files'].append('raport.pdf')
        atomic_json(folder/'manifest.json',manifest)
        return folder
    except Exception as exc:
        atomic_json(folder/'export_incomplet.json',dict(error=str(exc),completed=manifest))
        raise RuntimeError(f'Export incomplet în {folder}: {exc}') from exc
    finally:
        for p in panels:
            try:p.tools.history.restore(states[p.number])
            finally:p.tools.history.busy=previous_busy[p.number]


class BatchDialog(Q.QDialog):
    def __init__(self, workspace):
        super().__init__(workspace);self.workspace=workspace;self.setWindowTitle('Export în lot');self.resize(500,500)
        layout=Q.QVBoxLayout(self);self.plots={}
        for p in workspace.panels:
            if p.studio.selected() is not None:
                check=Q.QCheckBox(f'G{p.number} · {p.studio.selected().name}');check.setChecked(p.number in workspace.base_numbers());layout.addWidget(check);self.plots[p.number]=check
        self.png=Q.QCheckBox('PNG separat pentru fiecare grafic');self.png.setChecked(True);layout.addWidget(self.png)
        self.pdf=Q.QCheckBox('Raport PDF cu toate paginile');self.pdf.setChecked(True);layout.addWidget(self.pdf)
        self.common=Q.QCheckBox('Aceleași scări X/Y pentru graficele compatibile');layout.addWidget(self.common)
        self.compare=Q.QCheckBox('Include comparația suprapusă, separată și diferența');layout.addWidget(self.compare)
        self.compare.setToolTip('Pentru eye se exportă comparația suprapusă și separată, fără diferență numerică de waveform.')
        self.sources=[s for s in workspace.active.studio.signals if s.kind in ('waveform','sparameter','eye')]
        form=Q.QFormLayout();layout.addLayout(form);self.a=Q.QComboBox();self.b=Q.QComboBox()
        for box in (self.a,self.b):
            for s in self.sources:box.addItem(s.name)
        self.b.setCurrentIndex(min(1,len(self.sources)-1));form.addRow('Comparație A',self.a);form.addRow('Comparație B',self.b)
        self.view=Q.QComboBox();self.view.addItems(['Magnitudine (dB)','Fază (°)','Real','Imaginar']);form.addRow('Mărime S-parameter',self.view)
        self.size=Q.QComboBox();self.size.addItems(['Full HD · 1920 × 1080','4K · 3840 × 2160']);form.addRow('Dimensiune',self.size)
        self.destination=Q.QLineEdit();self.destination.setPlaceholderText('Folderul în care va fi creat un subfolder nou');form.addRow('Destinație',self.destination)
        choose=Q.QPushButton('Alege folder…');choose.clicked.connect(self.choose);layout.addWidget(choose)
        self.message=Q.QLabel();self.message.setWordWrap(True);layout.addWidget(self.message)
        self.run=Q.QPushButton('Exportă lotul');self.run.setProperty('primary',True);self.run.clicked.connect(self.start);layout.addWidget(self.run)

    def choose(self):
        folder=Q.QFileDialog.getExistingDirectory(self,'Folder export')
        if folder:self.destination.setText(folder)

    def start(self):
        if not Path(self.destination.text()).is_dir() or not self.destination.text().strip():self.message.setText('Alege folderul destinație.');return
        pair=None
        if self.compare.isChecked():
            if min(self.a.currentIndex(),self.b.currentIndex())<0 or self.a.currentIndex()==self.b.currentIndex():self.message.setText('Alege două surse diferite.');return
            pair=(self.sources[self.a.currentIndex()],self.sources[self.b.currentIndex()])
        self.run.setEnabled(False);Q.QApplication.setOverrideCursor(QtCore.Qt.WaitCursor)
        self.workspace.productivity.busy=True
        try:
            folder=export_batch(self.workspace,self.destination.text(),[self.workspace.panel(n) for n,c in self.plots.items() if c.isChecked()],
                png=self.png.isChecked(),pdf=self.pdf.isChecked(),common_axes=self.common.isChecked(),pair=pair,view=self.view.currentText(),
                size=(3840,2160) if self.size.currentIndex() else (1920,1080))
            self.message.setText(f'Export finalizat:\n{folder}')
        except Exception as exc:self.message.setText(str(exc))
        finally:
            self.workspace.productivity.busy=False;self.run.setEnabled(True);Q.QApplication.restoreOverrideCursor()


class WorkspaceTools(QtCore.QObject):
    def __init__(self, workspace, directory=None):
        super().__init__(workspace);self.workspace=workspace;self.busy=False
        self.test_directory=None
        if directory is None and Q.QApplication.platformName()=='offscreen':
            self.test_directory=tempfile.TemporaryDirectory(prefix='signalstudio_recovery_test_');directory=self.test_directory.name
        self.directory=Path(directory) if directory else Path(QtCore.QStandardPaths.writableLocation(QtCore.QStandardPaths.AppLocalDataLocation))/'SignalStudio'/'recovery'
        self.path=self.directory/'ultima_sesiune.json';self.last_saved=None
        self.store=QtCore.QSettings('SignalStudio','SignalStudio');self.dialogs=[]
        self.menu=Q.QMenu('Instrumente',workspace)
        button=Q.QToolButton();button.setText('Instrumente');button.setIcon(icon('preferences'));button.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        button.setPopupMode(Q.QToolButton.InstantPopup);button.setMenu(self.menu)
        before=next((a for a in workspace.toolbar.actions() if workspace.toolbar.widgetForAction(a) is workspace.layout_choice),None)
        tools_action=workspace.toolbar.insertWidget(before,button)
        self.undo=self.menu.addAction('Anulează modificarea',lambda:self.history_move(-1));self.undo.setShortcuts([QtGui.QKeySequence.Undo,QtGui.QKeySequence('Ctrl+Z')]);workspace.addAction(self.undo)
        self.redo=self.menu.addAction('Refă modificarea',lambda:self.history_move(1));self.redo.setShortcuts([QtGui.QKeySequence.Redo,QtGui.QKeySequence('Ctrl+Shift+Z')]);workspace.addAction(self.redo)
        self.undo.setIcon(icon('back'));self.redo.setIcon(icon('forward'))
        self.undo.setToolTip('Anulează modificarea · graficul și canalul activ · Cmd/Ctrl+Z')
        self.redo.setToolTip('Refă modificarea · graficul și canalul activ · Cmd/Ctrl+Shift+Z')
        workspace.toolbar.insertAction(tools_action,self.undo);workspace.toolbar.insertAction(tools_action,self.redo)
        self.menu.addSeparator()
        self.menu.addAction(icon('overlay'),'Măsurat vs. simulat…',lambda:self.show(ComparisonDialog(workspace)))
        self.menu.addAction(icon('palette'),'Preseturi personale…',lambda:self.show(StyleDialog(workspace)))
        self.menu.addAction(icon('palette'),'Copiază aspectul între grafice…',lambda:self.show(StyleDialog(workspace,True)))
        self.menu.addAction(icon('export'),'Export în lot…',lambda:self.show(BatchDialog(workspace)))
        self.quick=self.menu.addAction('Bara rapidă pe grafice');self.quick.setCheckable(True);self.quick.setChecked(True)
        self.quick.toggled.connect(lambda on:[p.tools.bar.setVisible(on) for p in workspace.panels])
        self.menu.addSeparator()
        self.menu.addAction(workspace.help_action)
        self.menu.addAction(workspace.preferences_action)
        self.menu.addAction('Deschide logurile aplicației',self.open_logs)
        self.recover_action=self.menu.addAction('Reia ultima sesiune salvată automat…',self.recover)
        self.recent=self.menu.addMenu('Sesiuni recente');self.recent.aboutToShow.connect(self.fill_recent)
        self.status=Q.QLabel('Salvare automată · 45 s');self.status.setObjectName('muted');workspace.statusBar().addPermanentWidget(self.status)
        self.banner=Q.QToolBar('Recuperare sesiune');self.banner.setObjectName('sessionRecoveryBar');self.banner.setMovable(False);workspace.addToolBar(QtCore.Qt.BottomToolBarArea,self.banner)
        self.banner.addWidget(Q.QLabel('Este disponibilă o sesiune salvată automat.  '));self.banner.addAction('Reia sesiunea',self.recover);self.banner.addAction('Închide notificarea',self.banner.hide)
        self.banner.setVisible(self.path.is_file());self.recover_action.setEnabled(self.path.is_file())
        self.timer=QtCore.QTimer(self);self.timer.setInterval(45000);self.timer.timeout.connect(self.autosave);self.timer.start()
        for p in workspace.panels:p.tools.history.changed.connect(self.update_actions)
        self.menu.aboutToShow.connect(self.update_actions)
        self.update_actions()

    def show(self,dialog):
        dialog.setAttribute(QtCore.Qt.WA_DeleteOnClose);self.dialogs.append(dialog)
        dialog.destroyed.connect(lambda *_:self.dialogs.remove(dialog) if dialog in self.dialogs else None);dialog.show()

    def open_logs(self):
        from .runtime_diagnostics import log_directory
        try:
            folder=log_directory();folder.mkdir(parents=True,exist_ok=True)
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(folder)))
        except OSError as error:Q.QMessageBox.warning(self.workspace,'Loguri aplicație',str(error))

    def update_actions(self):
        panel=self.workspace.active
        self.undo.setEnabled(panel is not None and (panel.tools.history.can_move(-1) or panel.tools.history.timer.isActive()));self.redo.setEnabled(panel is not None and panel.tools.history.can_move(1))

    def history_move(self,step):
        if self.workspace.active:self.workspace.active.tools.history.move(step);self.update_actions()

    def autosave(self):
        w=self.workspace
        if self.busy or w.restoring or any(p.studio.loading for p in w.panels) or not any(p.studio.signals for p in w.panels):return False
        try:
            payload=w.session_payload()
            from .signal_studio import safe_json
            payload=safe_json(payload);encoded=json.dumps(payload,sort_keys=True,allow_nan=False)
            if encoded==self.last_saved:return False
            atomic_json(self.path,dict(saved_utc=datetime.now(timezone.utc).isoformat(),session=payload))
            self.last_saved=encoded;self.status.setText('Salvat automat · '+datetime.now().strftime('%H:%M'))
            self.recover_action.setEnabled(True);return True
        except Exception as exc:
            self.status.setText('Salvarea automată a eșuat');self.status.setToolTip(str(exc));return False

    def recover(self):
        w=self.workspace
        if any(p.studio.signals for p in w.panels) and Q.QMessageBox.question(w,'Reia sesiunea','Înlocuiești sesiunea curentă cu cea salvată automat?')!=Q.QMessageBox.Yes:return
        try:
            payload=json.loads(self.path.read_text(encoding='utf-8'))['session']
            missing=sorted({s['path'] for p in payload.get('workspace',{}).get('panels',[]) for s in p['session'].get('sources',[]) if not Path(s['path']).is_file()})
            if missing:raise ValueError('Fișierele originale nu mai sunt disponibile:\n'+'\n'.join(missing))
            w.load_payload(payload);self.banner.hide()
        except Exception as exc:Q.QMessageBox.warning(w,'Recuperare',str(exc))

    def record_recent(self,path):
        paths=self.store.value('workspace/recent',[])
        if not isinstance(paths,list):paths=[]
        path=str(Path(path).resolve());self.store.setValue('workspace/recent',[path]+[p for p in paths if p!=path][:9]);self.store.sync()

    def fill_recent(self):
        self.recent.clear();paths=self.store.value('workspace/recent',[])
        for path in paths if isinstance(paths,list) else []:
            action=self.recent.addAction(Path(path).name);action.setToolTip(path);action.setEnabled(Path(path).is_file())
            action.triggered.connect(lambda checked=False,p=path:self.open_recent(p))
        if not self.recent.actions():self.recent.addAction('Nicio sesiune recentă').setEnabled(False)

    def open_recent(self,path):
        try:self.workspace.load_payload(json.loads(Path(path).read_text(encoding='utf-8')));self.record_recent(path)
        except Exception as exc:Q.QMessageBox.warning(self.workspace,'Sesiune',str(exc))

    def shutdown(self):
        self.timer.stop();self.autosave()
        for dialog in list(self.dialogs):dialog.close()
