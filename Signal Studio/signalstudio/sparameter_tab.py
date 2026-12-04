"""Touchstone/S-parameter interpretation tab."""
from pathlib import Path
import json
import threading
import time
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets as Q
from .qt_safety import SafeFigureCanvasQTAgg
from matplotlib.figure import Figure
from .sparameter import load_sparameter_file,minmax_display_indices,visible_display_indices,frequency_order,validate_sparameter_data,batch_sparameter_metrics


class _SParameterLoadSignals(QtCore.QObject):
    completed=QtCore.Signal(int,object)
    failed=QtCore.Signal(int,str)
    progress=QtCore.Signal(int,int,int)
    aborted=QtCore.Signal(int)


class _SParameterLoadJob(QtCore.QRunnable):
    def __init__(self,token,path):
        super().__init__();self.token=token;self.path=path;self.signals=_SParameterLoadSignals();self.cancelled=threading.Event()

    def cancel(self):self.cancelled.set()

    @QtCore.Slot()
    def run(self):
        try:self.signals.completed.emit(self.token,load_sparameter_file(self.path,self.cancelled,lambda done,total:self.signals.progress.emit(self.token,done,total)))
        except InterruptedError:self.signals.aborted.emit(self.token)
        except Exception as exc:self.signals.failed.emit(self.token,str(exc))


class SParameterTab(Q.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent); self.data=None; self.base_summary=""; self.line_color="#35c9dc"; self.secondary_color="#ff9d5c"
        self._load_generation=0;self._load_job=None;self._load_pool=QtCore.QThreadPool(self);self._load_pool.setMaxThreadCount(1)
        # Keep only the last parsed file. Reopening a large Touchstone/CSV should
        # be instant, without retaining an unbounded collection of numpy arrays.
        self._load_cache=None
        self._preferences=QtCore.QSettings('SignalStudio','SignalStudio')
        root=Q.QVBoxLayout(self)
        controls=Q.QHBoxLayout(); root.addLayout(controls)
        self.open_button=Q.QPushButton("Încarcă Touchstone (.sNp)"); controls.addWidget(self.open_button)
        self.batch_button=Q.QPushButton("Raport batch"); self.batch_button.setToolTip('Compară mai multe fișiere S-parameter și exportă metricile'); controls.addWidget(self.batch_button)
        self.recent_button=Q.QToolButton();self.recent_button.setText('Recente');self.recent_button.setPopupMode(Q.QToolButton.InstantPopup)
        self.recent_menu=Q.QMenu(self.recent_button);self.recent_menu.aboutToShow.connect(self._fill_recent_files);self.recent_button.setMenu(self.recent_menu);controls.addWidget(self.recent_button)
        self.parameter=Q.QComboBox(); controls.addWidget(self.parameter)
        self.view=Q.QComboBox(); self.view.addItems(["Magnitudine (dB)","Fază (°)","Real / Imaginare","Smith Chart","Timp (IFFT)"]); controls.addWidget(self.view)
        self.guide=Q.QCheckBox("Ghidaj minim / prag"); self.guide.setChecked(True); controls.addWidget(self.guide)
        self.threshold=Q.QDoubleSpinBox(); self.threshold.setRange(-300,100); self.threshold.setValue(-20); self.threshold.setSuffix(" dB"); controls.addWidget(self.threshold)
        controls.addStretch()
        style=Q.QGroupBox("Personalizare grafic activ")
        style_form=Q.QFormLayout(style)
        self.line_width=self._spin(0.25,10,1.5,0.25," px"); style_form.addRow("Grosime linie",self.line_width)
        colours=Q.QHBoxLayout(); self.line_button=self._color_button("Linie",self.line_color); self.secondary_button=self._color_button("A doua linie",self.secondary_color); colours.addWidget(self.line_button); colours.addWidget(self.secondary_button); colours.addStretch(); style_form.addRow("Culori",colours)
        axes=Q.QHBoxLayout(); self.x_auto=Q.QCheckBox("X automat"); self.x_auto.setChecked(True); self.x_min=self._spin(-1e6,1e6,0,0.1," GHz"); self.x_max=self._spin(-1e6,1e6,0,0.1," GHz"); axes.addWidget(self.x_auto); axes.addWidget(Q.QLabel("min")); axes.addWidget(self.x_min); axes.addWidget(Q.QLabel("max")); axes.addWidget(self.x_max); style_form.addRow("Limite X",axes)
        yaxes=Q.QHBoxLayout(); self.y_auto=Q.QCheckBox("Y automat"); self.y_auto.setChecked(True); self.y_min=self._spin(-1000,1000,-50,1," dB"); self.y_max=self._spin(-1000,1000,0,1," dB"); yaxes.addWidget(self.y_auto); yaxes.addWidget(Q.QLabel("min")); yaxes.addWidget(self.y_min); yaxes.addWidget(Q.QLabel("max")); yaxes.addWidget(self.y_max); style_form.addRow("Limite Y",yaxes)
        fonts=Q.QHBoxLayout(); self.axis_font=self._spin(6,40,10,1," pt"); self.legend_font=self._spin(6,40,9,1," pt"); self.title_font=self._spin(6,40,12,1," pt"); fonts.addWidget(Q.QLabel("axe")); fonts.addWidget(self.axis_font); fonts.addWidget(Q.QLabel("legendă")); fonts.addWidget(self.legend_font); fonts.addWidget(Q.QLabel("titlu")); fonts.addWidget(self.title_font); fonts.addStretch(); style_form.addRow("Fonturi",fonts)
        self.reset_style=Q.QPushButton("Reset stil"); style_form.addRow("",self.reset_style)
        line_options=Q.QHBoxLayout(); self.line_style=Q.QComboBox(); self.line_style.addItems(["linie continuă","-- întreruptă",": punctată","-. alternată"]); line_options.addWidget(self.line_style); self.show_markers=Q.QCheckBox("markere pe linie"); line_options.addWidget(self.show_markers); self.marker_style=Q.QComboBox(); self.marker_style.addItems(["o cerc","s pătrat","^ triunghi","x X",". punct"]); line_options.addWidget(self.marker_style); self.marker_size=self._spin(1,16,3,0.5," pt"); line_options.addWidget(self.marker_size); line_options.addStretch(); style_form.addRow("Stil linie",line_options)
        view_options=Q.QHBoxLayout(); self.show_cursor=Q.QCheckBox("marker la frecvență"); self.cursor_freq=self._spin(0,1e6,0,0.1," GHz"); view_options.addWidget(self.show_cursor); view_options.addWidget(self.cursor_freq); self.show_grid=Q.QCheckBox("grilă"); self.show_grid.setChecked(True); view_options.addWidget(self.show_grid); self.show_legend=Q.QCheckBox("legendă"); self.show_legend.setChecked(True); view_options.addWidget(self.show_legend); view_options.addStretch(); style_form.addRow("Markere și afișare",view_options)
        root.addWidget(style)
        self.summary=Q.QLabel("Încarcă un fișier .s1p/.s2p/.sNp pentru interpretare."); root.addWidget(self.summary)
        self.load_status=Q.QLabel('');root.addWidget(self.load_status)
        self.progress=Q.QProgressBar();self.progress.setRange(0,0);self.progress.setTextVisible(False);self.progress.setMaximumHeight(8);self.progress.hide();root.addWidget(self.progress)
        self.figure=Figure(figsize=(10,6),layout="constrained"); self.canvas=SafeFigureCanvasQTAgg(self.figure); root.addWidget(self.canvas,1)
        self._display_axes=None;self._display_series=[];self._frequency_cache=(None,0)
        self._render_timer=QtCore.QTimer(self);self._render_timer.setSingleShot(True);self._render_timer.setInterval(70);self._render_timer.timeout.connect(self.render)
        self._visible_timer=QtCore.QTimer(self);self._visible_timer.setSingleShot(True);self._visible_timer.setInterval(24);self._visible_timer.timeout.connect(self._refresh_visible_series)
        self.canvas.mpl_connect('resize_event',self._queue_visible_refresh)
        self._restore_plot_preferences()
        self.open_button.clicked.connect(self.open_file); self.batch_button.clicked.connect(self.batch_report); self.parameter.currentIndexChanged.connect(self.schedule_render)
        self.cancel_button=Q.QPushButton('Anulează importul');self.cancel_button.setEnabled(False);self.cancel_button.hide();controls.insertWidget(2,self.cancel_button);self.cancel_button.clicked.connect(self.cancel_load)
        self.view.currentIndexChanged.connect(self.schedule_render); self.guide.toggled.connect(self.schedule_render); self.threshold.valueChanged.connect(self.schedule_render)
        for control in (self.line_width,self.x_min,self.x_max,self.y_min,self.y_max,self.axis_font,self.legend_font,self.title_font): control.valueChanged.connect(self.schedule_render)
        for control in (self.line_style,self.show_markers,self.marker_style,self.marker_size,self.show_cursor,self.cursor_freq,self.show_grid,self.show_legend):
            (control.currentIndexChanged if isinstance(control,Q.QComboBox) else control.toggled if isinstance(control,Q.QCheckBox) else control.valueChanged).connect(self.schedule_render)
        self.x_auto.toggled.connect(self.schedule_render); self.y_auto.toggled.connect(self.schedule_render); self.line_button.clicked.connect(lambda:self.choose_color(False)); self.secondary_button.clicked.connect(lambda:self.choose_color(True)); self.reset_style.clicked.connect(self.reset_plot_style)

    @staticmethod
    def _spin(minimum, maximum, value, step, suffix):
        box=Q.QDoubleSpinBox(); box.setRange(minimum,maximum); box.setDecimals(2 if step<1 else 0); box.setSingleStep(step); box.setValue(value); box.setSuffix(suffix); box.setKeyboardTracking(False); return box

    def _color_button(self, text, color):
        button=Q.QPushButton(text); button.setStyleSheet(f"background:{color}; color:#06111b; font-weight:600;"); return button

    def choose_color(self, secondary):
        current=self.secondary_color if secondary else self.line_color
        color=Q.QColorDialog.getColor(QtGui.QColor(current),self,"Alege culoarea liniei")
        if not color.isValid(): return
        value=color.name()
        if secondary: self.secondary_color=value; self.secondary_button.setStyleSheet(f"background:{value}; color:#06111b; font-weight:600;")
        else: self.line_color=value; self.line_button.setStyleSheet(f"background:{value}; color:#06111b; font-weight:600;")
        self.schedule_render()

    def reset_plot_style(self):
        self.line_width.setValue(1.5); self.x_auto.setChecked(True); self.x_min.setValue(0);self.x_max.setValue(0);self.y_auto.setChecked(True);self.y_min.setValue(-50);self.y_max.setValue(0); self.axis_font.setValue(10); self.legend_font.setValue(9); self.title_font.setValue(12); self.line_style.setCurrentIndex(0); self.show_markers.setChecked(False); self.marker_style.setCurrentIndex(0); self.marker_size.setValue(3); self.show_cursor.setChecked(False);self.cursor_freq.setValue(0); self.show_grid.setChecked(True); self.show_legend.setChecked(True)
        self.line_color="#35c9dc"; self.secondary_color="#ff9d5c"; self.line_button.setStyleSheet(f"background:{self.line_color}; color:#06111b; font-weight:600;"); self.secondary_button.setStyleSheet(f"background:{self.secondary_color}; color:#06111b; font-weight:600;"); self._render_timer.stop();self.render()

    def schedule_render(self,*_):
        self._render_timer.start()

    def _restore_plot_preferences(self):
        store=self._preferences;store.beginGroup('sparameterPlot')
        for key,control,kind in (
            ('view',self.view,'index'),('guide',self.guide,'checked'),('threshold',self.threshold,'value'),('line_width',self.line_width,'value'),
            ('x_auto',self.x_auto,'checked'),('x_min',self.x_min,'value'),('x_max',self.x_max,'value'),('y_auto',self.y_auto,'checked'),
            ('y_min',self.y_min,'value'),('y_max',self.y_max,'value'),('axis_font',self.axis_font,'value'),('legend_font',self.legend_font,'value'),
            ('title_font',self.title_font,'value'),('line_style',self.line_style,'index'),('show_markers',self.show_markers,'checked'),
            ('marker_style',self.marker_style,'index'),('marker_size',self.marker_size,'value'),('show_cursor',self.show_cursor,'checked'),
            ('cursor_freq',self.cursor_freq,'value'),('show_grid',self.show_grid,'checked'),('show_legend',self.show_legend,'checked')):
            if store.contains(key):getattr(control,{'index':'setCurrentIndex','checked':'setChecked','value':'setValue'}[kind])(store.value(key,type=int if kind=='index' else bool if kind=='checked' else float))
        self.line_color=store.value('line_color',self.line_color);self.secondary_color=store.value('secondary_color',self.secondary_color)
        self.line_button.setStyleSheet(f"background:{self.line_color}; color:#06111b; font-weight:600;");self.secondary_button.setStyleSheet(f"background:{self.secondary_color}; color:#06111b; font-weight:600;")
        store.endGroup()

    def _save_plot_preferences(self):
        store=self._preferences;store.beginGroup('sparameterPlot')
        for key,control,kind in (
            ('view',self.view,'currentIndex'),('guide',self.guide,'isChecked'),('threshold',self.threshold,'value'),('line_width',self.line_width,'value'),
            ('x_auto',self.x_auto,'isChecked'),('x_min',self.x_min,'value'),('x_max',self.x_max,'value'),('y_auto',self.y_auto,'isChecked'),
            ('y_min',self.y_min,'value'),('y_max',self.y_max,'value'),('axis_font',self.axis_font,'value'),('legend_font',self.legend_font,'value'),
            ('title_font',self.title_font,'value'),('line_style',self.line_style,'currentIndex'),('show_markers',self.show_markers,'isChecked'),
            ('marker_style',self.marker_style,'currentIndex'),('marker_size',self.marker_size,'value'),('show_cursor',self.show_cursor,'isChecked'),
            ('cursor_freq',self.cursor_freq,'value'),('show_grid',self.show_grid,'isChecked'),('show_legend',self.show_legend,'isChecked')):
            store.setValue(key,getattr(control,kind)())
        store.setValue('line_color',self.line_color);store.setValue('secondary_color',self.secondary_color);store.endGroup()

    def open_file(self):
        start=self._preferences.value('sparameterPlot/last_directory',str(Path.home()))
        path,_=Q.QFileDialog.getOpenFileName(self,"Încarcă S-parameters",start,"Touchstone/CSV (*.s*p *.S*P *.csv);;Toate (*)")
        if not path:return
        self.load_path(path)

    def batch_report(self):
        paths,_=Q.QFileDialog.getOpenFileNames(self,'Raport batch S-parameters',str(Path.home()),'Touchstone/CSV (*.s*p *.S*P *.csv);;Toate (*)')
        if not paths:return
        parameter=self.parameter.currentData() or (1,0)
        try:
            records=batch_sparameter_metrics(paths,parameter=parameter,threshold_db=self.threshold.value())
            destination,_=Q.QFileDialog.getSaveFileName(self,'Salvează raport batch','sparameter_batch_report.json','JSON (*.json)')
            if not destination:return
            payload=dict(tool='Signal Studio',kind='sparameter-batch',parameter=f'S{parameter[0]+1}{parameter[1]+1}',threshold_db=self.threshold.value(),records=records)
            Path(destination).write_text(json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False,default=lambda value:value.tolist() if hasattr(value,'tolist') else str(value))+'\n',encoding='utf-8')
            self.load_status.setText(f'Raport batch salvat: {Path(destination).name} · {len(records)} fișiere')
        except Exception as exc:
            Q.QMessageBox.warning(self,'Raport batch S-parameters',str(exc))

    def _fill_recent_files(self):
        self.recent_menu.clear();paths=self._preferences.value('sparameterPlot/recent_files',[])
        if isinstance(paths,str):paths=[paths]
        for path in paths:
            action=self.recent_menu.addAction(Path(path).name);action.setToolTip(path);action.setEnabled(Path(path).is_file())
            action.triggered.connect(lambda checked=False,p=path:self.load_path(p))
        if not paths:self.recent_menu.addAction('Niciun fișier recent').setEnabled(False)
        self.recent_menu.addSeparator();clear=self.recent_menu.addAction('Șterge lista');clear.triggered.connect(self._clear_recent_files)

    def _record_recent_file(self,path):
        full=str(Path(path).resolve());paths=self._preferences.value('sparameterPlot/recent_files',[])
        if isinstance(paths,str):paths=[paths]
        paths=[full]+[item for item in paths if item!=full and Path(item).is_file()]
        self._preferences.setValue('sparameterPlot/recent_files',paths[:8]);self._preferences.setValue('sparameterPlot/last_directory',str(Path(full).parent));self._preferences.sync()

    def _clear_recent_files(self):
        self._preferences.remove('sparameterPlot/recent_files');self.recent_menu.clear();self._fill_recent_files()

    def load_path(self, path):
        if self._load_job is not None:self._load_job.cancel()
        self._load_generation+=1;token=self._load_generation
        resolved=str(Path(path).resolve())
        try:
            stat=Path(resolved).stat();signature=(resolved,stat.st_mtime_ns,stat.st_size)
        except OSError:
            signature=(resolved,None,None)
        if self._load_cache is not None and self._load_cache[0]==signature:
            # A previous background job may still be winding down after a
            # cancel.  The cached object is already complete, so it must not
            # be mistaken for that cancelled job in _load_completed.
            self._load_job=None
            self.load_status.setText(f"Se redeschide din cache: {Path(path).name}…")
            QtCore.QTimer.singleShot(0,lambda:self._load_completed(token,self._load_cache[1]))
            return
        started=time.perf_counter()
        self.open_button.setEnabled(False);self.recent_button.setEnabled(False);self.cancel_button.setEnabled(True);self.cancel_button.show();self.progress.setRange(0,100);self.progress.setValue(0);self.progress.show();self.load_status.setText(f"Se citește {Path(path).name}… Graficul anterior rămâne disponibil.")
        job=_SParameterLoadJob(token,resolved);job.signals.completed.connect(lambda t,data:self._load_completed(t,data,signature,started));job.signals.failed.connect(self._load_failed);job.signals.progress.connect(self._load_progress);job.signals.aborted.connect(self._load_aborted);self._load_job=job;self._load_pool.start(job)

    def cancel_load(self):
        if self._load_job is None:return
        self._load_job.cancel();self.cancel_button.setEnabled(False);self.load_status.setText('Se anulează importul…')

    @QtCore.Slot(int,int,int)
    def _load_progress(self,token,done,total):
        if token!=self._load_generation:return
        self.progress.setRange(0,100);self.progress.setValue(100 if total<=0 else min(100,int(done*100/total)))

    @QtCore.Slot(int,object)
    def _load_completed(self,token,data,signature=None,started=None):
        if token!=self._load_generation:return
        if self._load_job is not None and self._load_job.cancelled.is_set():self._load_aborted(token);return
        self._load_job=None;self.open_button.setEnabled(True);self.recent_button.setEnabled(True);self.cancel_button.hide();self.progress.hide();self.data=data;self.parameter.clear();self._record_recent_file(data.path)
        if signature is not None:self._load_cache=(signature,data)
        elapsed=f" · {time.perf_counter()-started:.2f} s" if started is not None else " · cache"
        self.load_status.setText(f"Gata{elapsed}")
        for row,col in data.available_parameters:self.parameter.addItem(data.label(row,col),(row,col))
        detected=", ".join(data.label(row,col) for row,col in data.available_parameters)
        self.base_summary=f"{Path(data.path).name} · {len(data.frequency_hz)} puncte · {data.nports} porturi · Z0={data.z0:g} Ω · format {data.data_format.upper()} · detectate: {detected}"
        validation=validate_sparameter_data(data.frequency_hz,data.values)
        if validation['warnings']:
            self.base_summary += " · ⚠ " + "; ".join(validation['warnings'])
        self.cursor_freq.setRange(float(np.min(data.frequency_hz)/1e9),float(np.max(data.frequency_hz)/1e9));self.cursor_freq.setValue(float(np.min(data.frequency_hz)/1e9))
        self.summary.setText(self.base_summary);self.render()

    @QtCore.Slot(int,str)
    def _load_failed(self,token,message):
        if token!=self._load_generation:return
        self._load_job=None;self.open_button.setEnabled(True);self.recent_button.setEnabled(True);self.cancel_button.hide();self.load_status.clear();self.progress.hide()
        self.summary.setText(self.base_summary or 'Fișierul nu a putut fi încărcat.')
        Q.QMessageBox.warning(self,'S-parameters',message)

    @QtCore.Slot(int)
    def _load_aborted(self,token):
        if token!=self._load_generation:return
        self._load_job=None;self.open_button.setEnabled(True);self.recent_button.setEnabled(True);self.cancel_button.hide();self.cancel_button.setEnabled(True);self.progress.hide();self.load_status.clear()
        self.summary.setText(self.base_summary or 'Importul a fost anulat. Alege un fișier pentru a începe.')

    def render(self):
        self._render_timer.stop();self._save_plot_preferences()
        if self.data is None or self.parameter.currentData() is None:return
        self.figure.clear(); ax=self.figure.add_subplot(111); row,col=self.parameter.currentData()
        self._display_axes=ax;self._display_series=[]
        freq=self.data.frequency_hz; values=self.data.values[:,row,col]; mode=self.view.currentIndex()
        max_points=max(2000,min(12000,int(max(1,self.canvas.width())*4)))
        line_style=["-","--",":","-."][self.line_style.currentIndex()]; marker=["o","s","^","x","."][self.marker_style.currentIndex()] if self.show_markers.isChecked() else None
        def draw_series(y,**kwargs):
            indices=minmax_display_indices(y,max_points=max_points);display_freq=freq[indices]/1e9;display_y=y[indices]
            line,=ax.plot(display_freq,display_y,markevery=max(1,len(display_freq)//45),**kwargs);self._display_series.append((line,y));return line
        if mode==0:
            y=20*np.log10(np.maximum(np.abs(values),1e-15));draw_series(y,color=self.line_color,lw=self.line_width.value(),ls=line_style,marker=marker,markersize=self.marker_size.value(),label=self.parameter.currentText()+" magnitude")
            if self.guide.isChecked():
                level=self.threshold.value(); ax.axhline(level,color="#ffbd66",ls="--",lw=1,label=f"prag {level:g} dB")
                index=int(np.argmin(y)); ax.axvline(freq[index]/1e9,color="#ff6b8a",ls=":",lw=1,label=f"min {freq[index]/1e9:g} GHz / {y[index]:.3g} dB")
                ax.scatter([freq[index]/1e9],[y[index]],color="#ff6b8a",zorder=5)
                self.summary.setText(self.base_summary+f" · minim {freq[index]/1e9:g} GHz: {y[index]:.3g} dB")
            ax.set_ylabel("Magnitude (dB)")
        elif mode==1:
            y=np.unwrap(np.angle(values))*180/np.pi;draw_series(y,color=self.line_color,lw=self.line_width.value(),ls=line_style,marker=marker,markersize=self.marker_size.value(),label=self.parameter.currentText()+" phase"); ax.set_ylabel("Fază (°)")
        else:
            y=values.real;draw_series(y,label="Real",color=self.line_color,lw=self.line_width.value(),ls=line_style,marker=marker,markersize=self.marker_size.value());draw_series(values.imag,label="Imaginar",color=self.secondary_color,lw=self.line_width.value(),ls=line_style,marker=marker,markersize=self.marker_size.value()); ax.set_ylabel("Coeficient complex")
        if self.show_cursor.isChecked() and len(freq):
            idx=int(np.argmin(np.abs(freq/1e9-self.cursor_freq.value()))); cursor_y=float(y[idx]) if np.ndim(y)==1 else 0.; ax.axvline(freq[idx]/1e9,color="#f5d76e",ls=":",lw=1.2,label=f"marker {freq[idx]/1e9:g} GHz"); ax.scatter([freq[idx]/1e9],[cursor_y],s=42,color="#f5d76e",edgecolors="#1a1a1a",zorder=8); ax.annotate(f"{freq[idx]/1e9:g} GHz\n{cursor_y:.3g}",(freq[idx]/1e9,cursor_y),xytext=(8,8),textcoords="offset points",fontsize=max(7,self.axis_font.value()-1),color="#f5d76e")
        ax.set_xlabel("Frecvență (GHz)",fontsize=self.axis_font.value()); ax.tick_params(axis="both",labelsize=self.axis_font.value())
        ax.set_title(self.parameter.currentText(),fontsize=self.title_font.value())
        if self.show_grid.isChecked(): ax.grid(True,which="both",alpha=.25)
        if self.show_legend.isChecked(): ax.legend(loc="best",fontsize=self.legend_font.value())
        if self.x_auto.isChecked(): ax.set_xlim(float(freq[0]/1e9),float(freq[-1]/1e9))
        else: ax.set_xlim(self.x_min.value(),self.x_max.value())
        if not self.y_auto.isChecked(): ax.set_ylim(self.y_min.value(),self.y_max.value())
        ax.callbacks.connect('xlim_changed',self._queue_visible_refresh);self._refresh_visible_series()
        self.canvas.draw_idle()

    def _queue_visible_refresh(self,*_):
        if self._display_axes is not None and self._display_series:self._visible_timer.start()

    def _refresh_visible_series(self):
        self._visible_timer.stop()
        ax=self._display_axes
        if ax is None or not self._display_series or self.data is None:return
        frequency=self.data.frequency_hz;left,right=ax.get_xlim();series=[values for _line,values in self._display_series]
        key=id(frequency)
        if self._frequency_cache[0]!=key:self._frequency_cache=(key,frequency_order(frequency))
        max_points=max(2000,min(12000,int(max(1,self.canvas.width())*4)))
        try:indices=visible_display_indices(frequency,*series,limits=(left*1e9,right*1e9),max_points=max_points,order=self._frequency_cache[1])
        except (ValueError,TypeError):return
        x=frequency[indices]/1e9
        for line,values in self._display_series:line.set_data(x,values[indices])
        self.canvas.draw_idle()
