"""Comparison on a common domain, retaining original samples in the plots."""
import numpy as np
from dataclasses import replace
from pathlib import Path
from PySide6 import QtCore, QtWidgets as Q
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT
from .qt_safety import SafeFigureCanvasQTAgg
from .appearance import palette
from .analysis_eye_compare import is_eye_comparison, eye_comparison_figure
from .localization import LocalizedComboBox
from .configured_comparison import configured_inputs,snapshot,comparison_from_snapshots
from .sparameter import apply_port_extension


def source_series(source, view='Magnitudine (dB)', phase_unwrap=None):
    if source.kind == 'sparameter':
        if view in ('Smith Chart','Timp (IFFT)'):
            raise ValueError('Smith Chart și Timp (IFFT) sunt reprezentări derivate; comparația numerică folosește Magnitudine, Fază, Real sau Imaginar.')
        x = np.asarray(source.t, dtype=float)
        z = np.asarray(source.sparam_values)
        if getattr(source,'sparam_port_extension_enabled',False):
            import re
            match=re.search(r'S\s*([0-9]+)\s*([0-9]+)',getattr(source,'sparam_parameter','') or '')
            row,col=(int(match.group(1))-1,int(match.group(2))-1) if match else (1,0)
            z=apply_port_extension(x,z,float(source.sparam_port_extension_ps)*1e-12,row,col)
        if view == 'Fază (°)':
            unwrap=getattr(source,'sparam_phase_unwrap',True) if phase_unwrap is None else phase_unwrap
            y=(np.unwrap(np.angle(z)) if unwrap else np.angle(z))*180/np.pi
        elif view == 'Real': y = z.real
        elif view == 'Imaginar': y = z.imag
        else: y = 20 * np.log10(np.maximum(np.abs(z), 1e-15))
    elif source.kind == 'waveform':
        x, y = np.asarray(source.t, dtype=float) + source.offset, np.asarray(source.v, dtype=float)
    else:
        raise ValueError('Diferența numerică necesită waveform sau S-parameters; o histogramă eye este bidimensională.')
    good = np.isfinite(x) & np.isfinite(y)
    x, y = x[good], y[good]
    if len(x) < 2 or np.any(np.diff(x) <= 0):
        raise ValueError('Sunt necesare cel puțin două puncte finite, cu X strict crescător.')
    return x, y


def compare_sources(a, b, view='Magnitudine (dB)',bounds=None):
    if a.kind != b.kind: raise ValueError('Compară două surse din același domeniu.')
    if a.kind == 'sparameter' and a.sparam_parameter != b.sparam_parameter:
        raise ValueError('Alege același parametru pentru ambele surse, de exemplu S21 cu S21.')
    xa, ya = source_series(a, view,phase_unwrap=True); xb, yb = source_series(b, view,phase_unwrap=True)
    lo, hi = max(xa[0], xb[0]), min(xa[-1], xb[-1])
    if bounds is not None:lo,hi=max(lo,bounds[0]),min(hi,bounds[1])
    if lo >= hi: raise ValueError('Sursele nu au un interval X comun.')
    grid = np.union1d(xa[(xa >= lo) & (xa <= hi)], xb[(xb >= lo) & (xb <= hi)])
    grid = np.union1d(grid, [lo, hi])
    diff = np.interp(grid, xa, ya) - np.interp(grid, xb, yb)
    if a.kind == 'sparameter' and view == 'Fază (°)': diff = (diff + 180) % 360 - 180
    return dict(xa=xa, ya=ya, xb=xb, yb=yb, x=grid, difference=diff,
                bounds=(float(lo), float(hi)), rmse=float(np.sqrt(np.mean(diff**2))),
                maximum=float(np.max(np.abs(diff))), view=view,
                unit='V' if a.kind=='waveform' else ('dB' if view=='Magnitudine (dB)' else '°' if view=='Fază (°)' else 'coef.'),
                note='Diferență A − B; interpolare liniară numai în intervalul comun; fără extrapolare sau fit temporal.')


def comparison_figure(a, b, mode='Suprapus', view='Magnitudine (dB)', result=None, figure=None,
                      eye=False, ui_s=125e-12):
    if eye or is_eye_comparison(a, b):
        if figure is None: figure = Figure(figsize=(10, 6), dpi=120, layout='constrained')
        return eye_comparison_figure(a, b, mode, figure, ui_s)
    r = compare_sources(a, b, view) if result is None else result
    if figure is None:figure = Figure(figsize=(10, 6), dpi=120, layout='constrained')
    else:figure.clear();figure.set_layout_engine('constrained')
    colors = palette(plot=True); figure.set_facecolor(colors['plot'])
    scale, xlabel = (1e9, 'Frecvență (GHz)') if a.kind == 'sparameter' else (1e-9, 'Timp (ns)')
    ylabel = ('Fază (°)' if view == 'Fază (°)' else ('Magnitudine (dB)' if view == 'Magnitudine (dB)' else view)) if a.kind == 'sparameter' else 'Tensiune (V)'
    if mode == 'Separat':
        axes = figure.subplots(2, 1, sharex=True, sharey=True)
        pairs = zip(axes, ('xa', 'xb'), ('ya', 'yb'), (a, b), (0, 1))
        for ax, xkey, ykey, source, i in pairs:
            ax.plot(r[xkey] / scale, r[ykey], color=('#22a5bf', '#e68a35')[i],
                    lw=source.line_width, ls=source.line_style, label=source.name)
            ax.set_ylabel(ylabel); ax.legend()
    else:
        ax = figure.add_subplot(111); axes = [ax]
        if mode == 'Diferență':
            ax.plot(r['x'] / scale, r['difference'], color='#a277d7', lw=1.3)
            ax.axhline(0, color=colors['muted'], lw=.8, ls='--')
            ax.set_ylabel('Δ ' + ylabel); ax.set_title('A − B · interval comun')
        else:
            for xkey, ykey, source, color in (('xa', 'ya', a, '#22a5bf'), ('xb', 'yb', b, '#e68a35')):
                ax.plot(r[xkey] / scale, r[ykey], color=color, lw=source.line_width,
                        ls=source.line_style, label=source.name)
            ax.set_ylabel(ylabel); ax.legend()
    for ax in axes:
        ax.set_facecolor(colors['plot']); ax.tick_params(colors=colors['text'])
        ax.xaxis.label.set_color(colors['text']); ax.yaxis.label.set_color(colors['text']); ax.title.set_color(colors['text'])
        ax.set_xlim(r['bounds'][0] / scale, r['bounds'][1] / scale)
        ax.grid(alpha=.16, color=colors['grid'])
        for spine in ax.spines.values(): spine.set_color(colors['border'])
        legend = ax.get_legend()
        if legend:
            legend.get_frame().set_facecolor(colors['surface'])
            for text in legend.get_texts(): text.set_color(colors['text'])
    axes[-1].set_xlabel(xlabel)
    return figure, r


class ComparisonDialog(Q.QDialog):
    def __init__(self, workspace):
        super().__init__(workspace); self.workspace = workspace
        self.setWindowTitle('Măsurat vs. simulat'); self.resize(1080, 800)
        layout = Q.QVBoxLayout(self); row = Q.QHBoxLayout(); layout.addLayout(row)
        self.a, self.b, self.mode, self.view = [LocalizedComboBox() for _ in range(4)]
        self.studio = workspace.active.studio
        self.contexts=configured_inputs(workspace) if hasattr(workspace,'panels') else []
        self.snapshots={}
        self.sources = [entry.source for entry in self.contexts] if self.contexts else [s for s in self.studio.signals if s.kind in ('waveform', 'sparameter', 'eye')]
        for box in (self.a, self.b):
            for i,source in enumerate(self.sources): box.addItem(self.contexts[i].label if self.contexts else f'CH{source.channel} · {source.name}')
        for label, box in (('A · măsurat', self.a), ('B · simulat', self.b), ('Afișare', self.mode), ('Mărime', self.view)):
            row.addWidget(Q.QLabel(label)); row.addWidget(box, 1)
        self.mode.addItems(['Suprapus', 'Separat', 'Diferență'])
        self.view.addItems(['Magnitudine (dB)', 'Fază (°)', 'Real', 'Imaginar'])
        self.a.setCurrentIndex(next((i for i,s in enumerate(self.sources) if s.role == 'Masurat'), 0))
        self.b.setCurrentIndex(next((i for i,s in enumerate(self.sources) if s.role == 'Simulat'), min(1,len(self.sources)-1)))
        configured_row=Q.QGridLayout();layout.addLayout(configured_row)
        self.keep_settings=Q.QCheckBox('Păstrează setările din aplicație');self.keep_settings.setChecked(bool(self.contexts));self.keep_settings.setEnabled(bool(self.contexts));configured_row.addWidget(self.keep_settings,0,0)
        self.common_axes=Q.QCheckBox('Scări comune după graficul A');configured_row.addWidget(self.common_axes,0,1)
        self.align_windows=Q.QCheckBox('Aliniază începutul ferestrelor');configured_row.addWidget(self.align_windows,0,2)
        axis_options=Q.QHBoxLayout();configured_row.addLayout(axis_options,1,0,1,2)
        axis_options.addWidget(Q.QLabel('Axa X'))
        self.xaxis_mode=LocalizedComboBox();self.xaxis_mode.addItems(['Timp real','UI','Fereastră (%)','A pe axa B (artificial)','B pe axa A (artificial)']);axis_options.addWidget(self.xaxis_mode,1)
        self.xaxis_mode.setToolTip('A pe axa B: întinde/comprimă vizual intervalul lui A după B. B pe axa A: transformarea inversă. Datele și amplitudinile rămân neschimbate. UI și Fereastră (%) sunt disponibile pentru eye diagram.')
        self.reload=Q.QPushButton('Preia din nou setările');self.reload.clicked.connect(self.reload_settings);configured_row.addWidget(self.reload,1,2)
        self.raw_options=Q.QWidget();options = Q.QHBoxLayout(self.raw_options);options.setContentsMargins(0,0,0,0);layout.addWidget(self.raw_options)
        self.eye_mode = Q.QCheckBox('Compară ca eye diagram')
        self.eye_mode.setChecked(self.studio.mode.currentText() == 'Eye diagram')
        options.addWidget(self.eye_mode)
        options.addWidget(Q.QLabel('UI pentru waveform (ps)'))
        self.eye_ui = Q.QDoubleSpinBox(); self.eye_ui.setDecimals(4); self.eye_ui.setRange(.0001, 1e9)
        self.eye_ui.setValue(self.studio.ui.value()); self.eye_ui.setKeyboardTracking(False)
        options.addWidget(self.eye_ui); options.addStretch()
        self.canvas = SafeFigureCanvasQTAgg(Figure()); layout.addWidget(NavigationToolbar2QT(self.canvas, self)); layout.addWidget(self.canvas, 1)
        self.figure=self.canvas.figure
        from .plot_presentation import PresentationControls
        self.presentation=PresentationControls(self);self.presentation.set_values(dict(legend_position='upper right'))
        layout.insertWidget(2,self.presentation);self.presentation.changed.connect(self.refresh)
        self.export_settings=getattr(workspace,'_comparison_export_settings',replace(self.studio.export_settings,width=1920,height=1440,legend_fields=None,legend_channel_ids=None,measurements_table=False,markers_table=False)) if hasattr(self.studio,'export_settings') else None
        self.summary = Q.QLabel(); self.summary.setWordWrap(True); layout.addWidget(self.summary)
        self.export = Q.QPushButton('Exportă această comparație…'); self.export.clicked.connect(self.save)
        layout.addWidget(self.export)
        for box in (self.a, self.b, self.mode, self.view): box.currentIndexChanged.connect(self.refresh)
        self.eye_mode.toggled.connect(self.refresh); self.eye_ui.valueChanged.connect(self.refresh)
        self.keep_settings.toggled.connect(self.refresh);self.common_axes.toggled.connect(self.refresh)
        self.align_windows.toggled.connect(self.refresh)
        self.xaxis_mode.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def reload_settings(self):
        self.snapshots.clear();self.refresh()

    def refresh(self, *_):
        try:
            if min(self.a.currentIndex(), self.b.currentIndex()) < 0: raise ValueError('Încarcă două surse pentru comparație.')
            a, b = self.sources[self.a.currentIndex()], self.sources[self.b.currentIndex()]
            if a is b: raise ValueError('Alege două canale diferite.')
            native_eye = a.kind == 'eye' or b.kind == 'eye'
            configured=self.keep_settings.isChecked() and bool(self.contexts)
            self.raw_options.setVisible(not configured)
            prepared=[]
            if configured:
                for index in (self.a.currentIndex(),self.b.currentIndex()):
                    if index not in self.snapshots:self.snapshots[index]=snapshot(self.contexts[index])
                    prepared.append(self.snapshots[index])
                native_eye=any(record['domain']=='eye' for record in prepared)
            self.prepared=prepared
            compatible = all(s.kind in ('eye', 'waveform') for s in (a, b))
            if native_eye or not compatible:
                blocker = QtCore.QSignalBlocker(self.eye_mode)
                self.eye_mode.setChecked(native_eye and compatible); del blocker
            self.eye_mode.setEnabled(not configured and compatible and not native_eye)
            eye = self.eye_mode.isChecked() or native_eye
            self.view.setEnabled(not configured and not eye and a.kind == 'sparameter')
            self.eye_ui.setEnabled(not configured and eye and any(s.kind == 'waveform' for s in (a, b)))
            self.common_axes.setEnabled(configured);self.reload.setEnabled(configured)
            self.xaxis_mode.setEnabled(configured and all(r['domain'] in ('eye','time') for r in prepared))
            for index in (1,2):self.xaxis_mode.model().item(index).setEnabled(native_eye)
            if not native_eye and self.xaxis_mode.currentIndex() in (1,2):
                blocker=QtCore.QSignalBlocker(self.xaxis_mode);self.xaxis_mode.setCurrentIndex(0);del blocker
            normalize=self.xaxis_mode.currentText() if self.xaxis_mode.isEnabled() else 'Timp real'
            reference={'A pe axa B (artificial)':'B','B pe axa A (artificial)':'A'}.get(normalize)
            self.align_windows.setEnabled(configured and self.mode.currentText()=='Suprapus' and normalize!='Fereastră (%)' and reference is None)
            item = self.mode.model().item(2); item.setEnabled(not eye and reference is None)
            if (eye or reference is not None) and self.mode.currentText() == 'Diferență':
                blocker = QtCore.QSignalBlocker(self.mode); self.mode.setCurrentIndex(0); del blocker
            if configured and self.mode.currentText()!='Diferență':
                figure,self.result=comparison_from_snapshots(*prepared,self.mode.currentText(),self.canvas.figure,self.common_axes.isChecked(),self.align_windows.isEnabled() and self.align_windows.isChecked(),normalize_ui=normalize=='UI',normalize_window=normalize=='Fereastră (%)',time_reference=reference)
            else:
                figure, self.result = comparison_figure(a, b, self.mode.currentText(), self.view.currentText(),
                    figure=self.canvas.figure, eye=eye, ui_s=self.eye_ui.value()*1e-12)
            from .plot_presentation import apply_screen
            apply_screen(self.figure,self.presentation.values())
            self.canvas.draw_idle(); self.export.setEnabled(True)
            if self.result.get('domain')=='frequency':
                error=self.result['rmse']
                self.summary.setText((f'RMSE: {error:.6g} {self.result["unit"]}\n' if error is not None else '')+self.result['note'])
            elif self.result.get('kind') in ('eye','configured'):
                av, bv = [layer['peak_to_peak'] for layer in self.result['layers']]
                self.summary.setText(f'A: {a.name} · Vpp = {av:.6g} V | B: {b.name} · Vpp = {bv:.6g} V\n{self.result["note"]}')
            else:
                self.summary.setText(f"RMSE: {self.result['rmse']:.6g} {self.result['unit']} · |Δ|max: {self.result['maximum']:.6g} {self.result['unit']}\n{self.result['note']}")
        except ValueError as exc:
            self.canvas.figure.clear(); self.canvas.draw_idle(); self.result = None
            self.summary.setText(str(exc)); self.export.setEnabled(False)

    def save(self):
        from .export_dialog import ExportDialog
        from .export_settings import ExportSettings,export_figure
        try:
            settings=replace(self.export_settings or ExportSettings(),**self.presentation.values())
            dialog=ExportDialog(settings,self,screen_size=self.canvas.get_width_height(),report=self.export_report_context())
            if dialog.exec()!=Q.QDialog.Accepted:return
            self.export_settings=dialog.values();self.workspace._comparison_export_settings=self.export_settings
            extension='jpg' if self.export_settings.format=='jpg' else self.export_settings.format
            filters={'png':'PNG (*.png)','jpg':'JPEG (*.jpg *.jpeg)','pdf':'PDF (*.pdf)','svg':'SVG (*.svg)'}
            path,_=Q.QFileDialog.getSaveFileName(self,'Exportă comparația','comparatie.'+extension,filters[self.export_settings.format])
            if path:
                if not Path(path).suffix:path+='.'+extension
                export_figure(self.figure,path,self.export_settings,self.export_report_context())
        except Exception as exc:Q.QMessageBox.warning(self,'Export',str(exc))

    def prepare_export(self):self.canvas.draw()

    def show_help(self,**kwargs):self.studio.show_help(**kwargs)

    def export_report_context(self):
        from .plot_presentation import main_axes
        channels=[];reports=[];markers=[]
        for index,source in enumerate((self.sources[self.a.currentIndex()],self.sources[self.b.currentIndex()])):
            channel=dict(channel=source.channel,name=source.name,role=source.role,opacity=source.opacity,style='')
            channels.append(channel)
            record=self.prepared[index] if getattr(self,'prepared',None) else {}
            report=dict(record.get('report',{}));report.setdefault('metrics',record.get('metrics',{}))
            report.setdefault('mode','Eye diagram' if self.result.get('kind')=='eye' else 'Semnal in timp')
            report['label']='AB'[index];reports.append(report)
            transform=self.result.get('transforms',[dict(fx=1,fy=1,dx=0)]*2)[index]
            for marker in report.get('markers',[]):
                dx,dy=report.get('display_shift',(0,0))
                markers.append(dict(name='AB'[index]+': '+marker['name'],
                    t=(marker['t']+dx)/report.get('xscale',1)*transform['fx']+transform['dx'],
                    v=(marker['v']+dy)/report.get('yscale',1)*transform['fy']))
        metadata=[]
        for index,ax in enumerate(main_axes(self.figure)):
            legend=ax.get_legend();candidates=[channels[index]] if self.mode.currentText()=='Separat' else channels
            labels=legend.get_texts() if legend else []
            metadata.append([next((c for c in sorted(candidates,key=lambda c:len(c['name']),reverse=True) if c['name'] in text.get_text()),None) for text in labels])
        return dict(channels=channels,channels_by_axes=metadata,comparison_reports=reports,metrics={},markers=markers,
            channel_label='A: '+channels[0]['name']+' | B: '+channels[1]['name'],
            xunit=self.result.get('xunit','GHz' if self.sources[self.a.currentIndex()].kind=='sparameter' else 'ns'),yunit=self.prepared[0]['yunit'] if getattr(self,'prepared',None) else self.result.get('unit','V'),
            xscale=1,yscale=1,display_shift=(0,0),mode='Eye diagram' if self.result.get('kind')=='eye' else 'Semnal in timp')
