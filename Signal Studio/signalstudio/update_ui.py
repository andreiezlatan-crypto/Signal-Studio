"""Nonblocking release checks, install handoff and version-history dialogs."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import queue
import subprocess
import sys
import threading
from PySide6 import QtCore, QtGui, QtWidgets as Q
from .release_history import history, version_tuple, release_notes
from .update_service import Release, RELEASES_URL, check_latest, download_release, verify_download, install_command
from .version import __version__
from .github_credentials import read_token,credential,validate_token
from .localization import LocalizedComboBox


class HistoryDialog(Q.QDialog):
    def __init__(self, parent=None, since=None):
        super().__init__(parent); self.setWindowTitle('Ce este nou / Istoric versiuni'); self.resize(980, 680)
        layout=Q.QVBoxLayout(self)
        heading=Q.QLabel('Signal Studio '+__version__); heading.setObjectName('brandTitle'); layout.addWidget(heading)
        layout.addWidget(Q.QLabel('Funcții, îmbunătățiri și corecții documentate pentru fiecare versiune.'))
        self.search=Q.QLineEdit(); self.search.setPlaceholderText('Caută versiune sau schimbare…'); layout.addWidget(self.search)
        splitter=Q.QSplitter(); layout.addWidget(splitter,1)
        self.versions=Q.QListWidget(); self.versions.setMinimumWidth(175); splitter.addWidget(self.versions)
        self.text=Q.QTextBrowser(); self.text.setOpenExternalLinks(True); splitter.addWidget(self.text); splitter.setStretchFactor(1,1)
        self.entries=[e for e in history() if version_tuple(e['version'])<=version_tuple(__version__)]
        if since:
            unseen=[e for e in self.entries if version_tuple(e['version'])>version_tuple(since)]
            if unseen:self.text.setMarkdown('\n\n'.join(release_notes(e['version']) for e in unseen))
        for entry in self.entries:self.versions.addItem(entry['version']+' · '+entry['date'])
        self.versions.currentRowChanged.connect(self.show_entry)
        self.search.textChanged.connect(self.filter)
        if not since and self.entries:self.versions.setCurrentRow(0)
        close=Q.QPushButton('Continuă'); close.clicked.connect(self.accept); layout.addWidget(close)

    def show_entry(self,index):
        if index>=0:self.text.setMarkdown(release_notes(self.entries[index]['version']))

    def filter(self,text):
        visible=[]
        for i,entry in enumerate(self.entries):
            hidden=text.casefold() not in (entry['version']+' '+entry['body']).casefold()
            self.versions.item(i).setHidden(hidden)
            if not hidden:visible.append(i)
        if visible:
            if self.versions.currentRow() not in visible:self.versions.setCurrentRow(visible[0])
        else:self.text.setPlainText('Nu există versiuni care corespund căutării.')


class UpdateController(QtCore.QObject):
    changed=QtCore.Signal()

    def __init__(self, workspace, settings=None, cache=None):
        super().__init__(workspace); self.workspace=workspace
        self.settings=settings or QtCore.QSettings('SignalStudio','SignalStudio')
        self.cache=Path(cache or QtCore.QStandardPaths.writableLocation(QtCore.QStandardPaths.CacheLocation))/'updates'
        self.executor=ThreadPoolExecutor(max_workers=1,thread_name_prefix='SignalStudioUpdates')
        self.cancelled=threading.Event(); self.events=queue.Queue(); self.future=None; self.operation=''
        self.release=None; self.downloaded=None; self.status='Signal Studio '+__version__; self.dialog=None; self.history_dialog=None
        self.token=None
        self.timer=QtCore.QTimer(self); self.timer.setInterval(250); self.timer.timeout.connect(self.poll)
        Q.QApplication.instance().aboutToQuit.connect(self.shutdown)

    @property
    def busy(self):return self.future is not None

    def mode(self):return self.settings.value('updates/mode','notify')

    def startup(self):
        pending=self.settings.value('updates/pending','')
        if pending:
            try:
                payload=json.loads(pending); release=Release(**payload['release'])
                if version_tuple(release.version)>version_tuple(__version__):
                    path=Path(payload['path']).resolve()
                    if not path.is_relative_to(self.cache.resolve()):raise ValueError('Cale update invalidă.')
                    verify_download(path,release); self.release=release; self.downloaded=path
                    self.status='Actualizare pregătită: '+release.version
                    if self.mode()=='install' and not any(p.studio.signals for p in self.workspace.panels):
                        self.install(); return
                else:self.settings.remove('updates/pending')
            except (ValueError,OSError,KeyError,TypeError):self.settings.remove('updates/pending')
        last=self.settings.value('updates/last_seen','')
        try: newer=not last or version_tuple(__version__)>version_tuple(last)
        except ValueError:newer=True; last=''
        if newer:
            self.history_dialog=HistoryDialog(self.workspace,since=last or None)
            self.history_dialog.accepted.connect(lambda:self.settings.setValue('updates/last_seen',__version__))
            self.history_dialog.show()
        if self.settings.value('updates/check_start',True,type=bool):self.check()

    def show_history(self):
        self.history_dialog=HistoryDialog(self.workspace); self.history_dialog.show()

    def show(self):
        if self.dialog is None:self.dialog=UpdateDialog(self,self.workspace)
        self.dialog.show(); self.dialog.raise_(); self.dialog.activateWindow()

    def check(self):
        if self.busy:return
        self.operation='check'; self.status='Se verifică GitHub Releases…'
        self.future=self.executor.submit(self.authenticated_check); self.timer.start(); self.changed.emit()

    def authenticated_check(self):
        token=self.token or read_token()
        return check_latest(__version__,token=token,private=True),token

    def authorize(self,token,remember=True):
        if self.busy:return
        try:self.token=validate_token(token)
        except ValueError as error:self.status=str(error);self.changed.emit();return
        self.operation='check';self.status='Se verifică accesul la repository-ul privat…'
        def work():
            if remember:credential('write',self.token)
            return self.authenticated_check()
        self.future=self.executor.submit(work);self.timer.start();self.changed.emit()

    def disconnect(self):
        if self.busy:return
        self.operation='disconnect';self.token=None;self.status='Se șterge autentificarea locală…'
        self.future=self.executor.submit(credential,'delete');self.timer.start();self.changed.emit()

    def download(self):
        if self.busy or self.release is None:return
        self.operation='download'; self.status='Se descarcă actualizarea…'
        def progress(done,total):self.events.put(f'Descărcare: {done*100/total:.0f}%')
        self.future=self.executor.submit(download_release,self.release,self.cache,progress=progress,cancelled=self.cancelled,token=self.token)
        self.timer.start(); self.changed.emit()

    def poll(self):
        while not self.events.empty():self.status=self.events.get_nowait(); self.changed.emit()
        if self.future is None or not self.future.done():return
        future=self.future; self.future=None; self.timer.stop()
        try:
            value=future.result()
            if self.operation=='disconnect':
                self.status='Autentificarea GitHub a fost eliminată de pe acest calculator.'
                self.release=None;self.downloaded=None;self.settings.remove('updates/pending')
            elif self.operation=='check':
                value,self.token=value
                if self.release is None or value is None or value.version!=self.release.version:self.downloaded=None
                self.release=value
                if value is None:
                    self.status='Nu există o versiune publicată mai nouă decât '+__version__
                else:
                    self.status='Versiune nouă disponibilă: '+value.version
                    if not value.name:self.status+=' · Nu există încă un installer verificabil pentru acest sistem. Deschide GitHub Releases.'
                    self.show()
                    if value.name and self.downloaded is None and self.mode() in ('download','install'):self.download()
            else:
                self.downloaded=value
                self.settings.setValue('updates/pending',json.dumps(dict(path=str(value),release=self.release.payload())))
                self.settings.sync()
                self.status='Actualizare '+self.release.version+' verificată. Instalează și repornește sau continuă lucrul.'
                if self.mode()=='install':self.status+=' Se va instala la următoarea pornire.'
        except Exception as error:self.status='Actualizarea nu a reușit: '+str(error)
        self.changed.emit()

    def install(self):
        if self.busy or self.downloaded is None or self.release is None:return
        try:
            loaded=any(p.studio.signals for p in self.workspace.panels)
            if loaded and not self.workspace.productivity.autosave():
                raise RuntimeError('Sesiunea nu a putut fi păstrată. Salvează sesiunea înainte de update.')
            command=install_command(self.downloaded,self.release,self.cache)
            kwargs=dict(stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            if sys.platform=='win32':kwargs['creationflags']=subprocess.DETACHED_PROCESS|subprocess.CREATE_NEW_PROCESS_GROUP
            else:kwargs['start_new_session']=True
            subprocess.Popen(command,**kwargs)
            self.workspace.close()
        except Exception as error:
            self.status='Instalarea nu a pornit: '+str(error); self.show(); self.changed.emit()

    def shutdown(self):
        self.timer.stop(); self.cancelled.set(); self.executor.shutdown(wait=False,cancel_futures=True)


class UpdateDialog(Q.QDialog):
    def __init__(self,controller,parent=None):
        super().__init__(parent); self.controller=controller; self.setWindowTitle('Actualizări Signal Studio'); self.resize(760,610)
        layout=Q.QVBoxLayout(self); layout.addWidget(Q.QLabel('Versiune instalată: '+__version__))
        self.status=Q.QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        auth=Q.QGroupBox('Acces la repository privat');form=Q.QVBoxLayout(auth);layout.addWidget(auth)
        help_text=Q.QLabel('Fiecare utilizator folosește propriul cont autorizat și un token cu acces de citire la repository. Tokenul nu este inclus în installer și nu se salvează în sesiuni.')
        help_text.setWordWrap(True);form.addWidget(help_text)
        auth_row=Q.QHBoxLayout();form.addLayout(auth_row)
        self.token=Q.QLineEdit();self.token.setEchoMode(Q.QLineEdit.Password);self.token.setPlaceholderText('Token GitHub personal');auth_row.addWidget(self.token,1)
        self.connect=Q.QPushButton('Conectează');auth_row.addWidget(self.connect)
        self.disconnect=Q.QPushButton('Deconectează');auth_row.addWidget(self.disconnect)
        self.remember=Q.QCheckBox('Păstrează în Keychain / Windows Credential Manager');self.remember.setChecked(True);form.addWidget(self.remember)
        self.connect.clicked.connect(self.authorize);self.disconnect.clicked.connect(controller.disconnect)
        self.start=Q.QCheckBox('Verifică actualizările la pornire')
        self.start.setChecked(controller.settings.value('updates/check_start',True,type=bool)); layout.addWidget(self.start)
        self.start.toggled.connect(lambda on:controller.settings.setValue('updates/check_start',on))
        self.mode=LocalizedComboBox()
        for label,value in [('Doar notificare','notify'),('Descarcă automat','download'),('Descarcă și instalează la următoarea pornire','install')]:self.mode.addItem(label,value)
        self.mode.setCurrentIndex(max(0,self.mode.findData(controller.mode()))); layout.addWidget(self.mode)
        self.mode.currentIndexChanged.connect(lambda:controller.settings.setValue('updates/mode',self.mode.currentData()))
        self.notes=Q.QTextBrowser(); self.notes.setOpenExternalLinks(True); layout.addWidget(self.notes,1)
        row=Q.QHBoxLayout(); layout.addLayout(row)
        self.check=Q.QPushButton('Verifică acum'); self.check.clicked.connect(controller.check); row.addWidget(self.check)
        self.download=Q.QPushButton('Descarcă'); self.download.clicked.connect(controller.download); row.addWidget(self.download)
        self.install=Q.QPushButton('Instalează și repornește'); self.install.clicked.connect(controller.install); row.addWidget(self.install)
        releases=Q.QPushButton('GitHub Releases'); releases.clicked.connect(lambda:QtGui.QDesktopServices.openUrl(QtCore.QUrl(RELEASES_URL))); row.addWidget(releases)
        history_button=Q.QPushButton('Istoric complet'); history_button.clicked.connect(controller.show_history); layout.addWidget(history_button)
        close=Q.QPushButton('Închide'); close.clicked.connect(self.hide); layout.addWidget(close)
        controller.changed.connect(self.refresh); self.refresh()

    def refresh(self):
        c=self.controller; self.status.setText(c.status); self.check.setEnabled(not c.busy)
        self.connect.setEnabled(not c.busy);self.disconnect.setEnabled(not c.busy)
        self.download.setEnabled(not c.busy and c.release is not None and bool(c.release.name))
        self.install.setEnabled(not c.busy and c.downloaded is not None and c.release is not None)
        self.notes.setMarkdown(c.release.notes if c.release else 'Actualizările sunt preluate din release-urile stabile ale repository-ului privat. Accesul este acordat de proprietar conturilor GitHub invitate.')

    def authorize(self):
        token=self.token.text();self.token.clear()
        self.controller.authorize(token,self.remember.isChecked())
