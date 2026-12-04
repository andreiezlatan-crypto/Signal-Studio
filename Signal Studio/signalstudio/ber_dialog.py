"""Interactive Gaussian eye BER estimates with explicit model provenance."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets as Q
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT
from .qt_safety import SafeFigureCanvasQTAgg
from .ber_analysis import EyeBERModel, SOURCE_URL, SCOPE
from .localization import LocalizedComboBox, tr
from .appearance import palette
from .export_settings import ExportSettings, export_figure
from .ui_controls import readable_forms
from .observed_bathtub import threshold_bathtub, automatic_reference
from .ber_quality import analyze_quality, target_measurements
from .ber_presentation import bathtub_model,observed_limits

MODES=['Bathtub BER estimat','Contur BER: timp / prag','Suprafata BER 3D','BER vs prag de tensiune','BER + RJ / DJ (Dual-Dirac)']


class BERDialog(Q.QDialog):
    def __init__(self,studio):
        super().__init__(studio);self.studio=studio;self.data=studio.selected()
        _,_,_,_,hist,xe,ye=studio.cached_eye
        if self.data.kind=='eye':
            from .eye_comparison import native_grid
            native=native_grid(self.data);hist=native['hist'];xe=native['xe']+self.data.offset;ye=native['ye']
        self.model=EyeBERModel(hist,xe,ye);self._surface=None;self.result=None;self.analysis_reference=None;self.analysis_ui_s=studio.ui.value()*1e-12;self._reference_key=None;self._quality_key=None;self.quality=None
        self.setWindowTitle('Analiza BER estimata — NRZ');self.resize(1180,800)
        outer=Q.QVBoxLayout(self)
        heading=Q.QLabel(f'CH{self.data.channel} — {self.data.name}');heading.setObjectName('sectionTitle');outer.addWidget(heading)
        self.note=note=Q.QLabel('Model NRZ / zgomot gaussian. BER estimat, nu erori numarate. Population nu reprezinta numarul de biti. Nu se deduce conformitatea unui standard.');note.setWordWrap(True);outer.addWidget(note)
        split=Q.QSplitter();outer.addWidget(split,1)
        scroll=Q.QScrollArea();scroll.setWidgetResizable(True);scroll.setMinimumWidth(285);scroll.setMaximumWidth(410)
        controls=Q.QWidget();left=Q.QVBoxLayout(controls);form=Q.QFormLayout();self.settings_form=form;left.addLayout(form)
        self.mode=LocalizedComboBox();self.mode.addItems(MODES);form.addRow('Grafic BER',self.mode)
        self.fields={};saved=studio.ber_settings.get(str(self.data.channel),{})
        centre=float(np.clip(studio.eye_center.value()*1e-12,xe[0],xe[-1]));ui=studio.ui.value()*1e-12
        zero=studio.metrics.get('eye_level_zero_v');one=studio.metrics.get('eye_level_one_v')
        separator=(zero+one)/2 if zero is not None and one is not None else (ye[0]+ye[-1])/2
        definitions=[('time_ns','Moment esantionare (ns)',centre/1e-9,xe[0]/1e-9,xe[-1]/1e-9,9),
            ('window_ui','Fereastra statistica (UI)',.04,0,.25,4),
            ('separator_v','Separator niveluri 0 / 1 (V)',separator,ye[0],ye[-1],8),
            ('threshold_v','Prag decizie RX (V)',separator,ye[0],ye[-1],8),
            ('p_one_percent','Probabilitate bit 1 (%)',50,.001,99.999,3),
            ('start_ns','Inceput grafic (ns)',max(xe[0],centre-ui/2)/1e-9,xe[0]/1e-9,xe[-1]/1e-9,9),
            ('stop_ns','Sfarsit grafic (ns)',min(xe[-1],centre+ui/2)/1e-9,xe[0]/1e-9,xe[-1]/1e-9,9)]
        for key,label,value,low,high,decimals in definitions:
            box=Q.QDoubleSpinBox();box.setDecimals(decimals);box.setRange(float(low),float(high));box.setKeyboardTracking(False)
            previous=saved.get(key,value)
            box.setValue(float(previous) if isinstance(previous,(int,float)) and np.isfinite(previous) else float(value))
            self.fields[key]=box;form.addRow(label,box)
        self.target=Q.QSpinBox();self.target.setRange(3,30);self.target.setValue(int(saved.get('target_exponent',12)));form.addRow('Tinta BER: 10^-N',self.target)
        self.mode.setCurrentIndex(max(0,min(len(MODES)-1,int(saved.get('mode',0)))))
        self.automatic=Q.QCheckBox('Configurare automata din date');self.automatic.setChecked(bool(saved.get('automatic',True)));form.addRow(self.automatic)
        recalculate=Q.QPushButton('Recalculeaza automat');recalculate.clicked.connect(self.recalculate);form.addRow(recalculate)
        self.bathtub_method=LocalizedComboBox();self.bathtub_method.addItems(['Date observate + model automat','Model gaussian vertical','Numai date observate'])
        self.bathtub_method.setCurrentIndex(int(saved.get('bathtub_method',0)));form.addRow('Metoda bathtub',self.bathtub_method)
        self.band_rows=Q.QSpinBox();self.band_rows.setRange(1,31);self.band_rows.setValue(int(saved.get('band_rows',3)));form.addRow('Banda prag (randuri native)',self.band_rows)
        self.allow_tail=Q.QCheckBox('Afiseaza modelul BER estimat');self.allow_tail.setChecked(bool(saved.get('allow_tail',True)));form.addRow(self.allow_tail)
        self.show_observed=Q.QCheckBox('Suprapune distributia observata');self.show_observed.setChecked(bool(saved.get('show_observed',True)));form.addRow(self.show_observed)
        self.edge_detail=Q.QCheckBox('Detalii margini (aceeasi scara X)');self.edge_detail.setChecked(False);self.edge_detail.hide()
        self.fields['separator_v'].setToolTip('Separa populatiile folosite pentru ajustarea nivelurilor. Ramane fix cand modifici pragul receptorului. Clasificarea nu cunoaste bitii transmisi.')
        self.fields['window_ui'].setToolTip('0 = coloana de histograma cea mai apropiata. O fereastra mai mare include variatia semnalului in timp, nu numai zgomotul.')
        from .jitter_ber_view import JitterBERPanel
        self.jitter_panel=JitterBERPanel(self,saved.get('jitter',{}));left.addWidget(self.jitter_panel)
        self.jitter_panel.setVisible(self.mode.currentIndex()==4)
        self.one_ui_button=one_ui=Q.QPushButton('Un UI in jurul esantionarii');one_ui.clicked.connect(self.one_ui);left.addWidget(one_ui)
        self.values=Q.QLabel();self.values.setWordWrap(True);self.values.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse);left.addWidget(self.values)
        self.status=Q.QLabel();self.status.setWordWrap(True);left.addWidget(self.status)
        self.explanation=explanation=Q.QLabel('Bathtub-ul foloseste ajustari gaussiene la fiecare moment, cu prag RX fix. Nu este extrapolare RJ/DJ. Conturul si suprafata 3D arata acelasi model in functie de timp si prag. Separarea nivelurilor si binning-ul pot introduce erori; pentru PAM4/PAM3 acest model nu este potrivit.');explanation.setWordWrap(True);left.addWidget(explanation)
        self.source_link=source=Q.QLabel(f'<a href="{SOURCE_URL}">Ansys: Gaussian BER estimation</a>');source.setOpenExternalLinks(True);left.addWidget(source);left.addStretch()
        scroll.setWidget(controls);split.addWidget(scroll)
        self.plot_tabs=Q.QTabWidget();split.addWidget(self.plot_tabs)
        plot=Q.QWidget();layout=Q.QVBoxLayout(plot);layout.setContentsMargins(0,0,0,0)
        self.figure=Figure(figsize=(8,6),layout='constrained');self.canvas=SafeFigureCanvasQTAgg(self.figure)
        layout.addWidget(NavigationToolbar2QT(self.canvas,self));layout.addWidget(self.canvas,1);self.plot_tabs.addTab(plot,'Grafic BER')
        self.quality_table=Q.QTreeWidget();self.quality_table.setHeaderLabels(['Masuratoare','Valoare','Interpretare']);self.quality_table.setWordWrap(True);self.quality_table.setTextElideMode(QtCore.Qt.ElideNone);self.quality_table.setColumnWidth(0,220);self.quality_table.setColumnWidth(1,160);self.quality_table.header().setStretchLastSection(True)
        self.plot_tabs.addTab(self.quality_table,'Masuratori / calitate');split.setSizes([310,850])
        buttons=Q.QHBoxLayout();outer.addLayout(buttons)
        self.export_png=Q.QPushButton('Export grafic BER PNG');self.export_png.clicked.connect(self.save_png);buttons.addWidget(self.export_png)
        self.export_json=Q.QPushButton('Export analiza BER JSON');self.export_json.clicked.connect(self.save_json);buttons.addWidget(self.export_json)
        help_button=Q.QPushButton('Ajutor BER / abrevieri');help_button.clicked.connect(self.show_ber_help);buttons.addWidget(help_button)
        self.help_shortcut=QtGui.QShortcut(QtGui.QKeySequence('F1'),self);self.help_shortcut.activated.connect(self.show_ber_help)
        buttons.addStretch();close=Q.QPushButton('Inchide');close.clicked.connect(self.accept);buttons.addWidget(close)
        self.timer=QtCore.QTimer(self);self.timer.setSingleShot(True);self.timer.setInterval(180);self.timer.timeout.connect(self.update_analysis)
        for box in self.fields.values():box.valueChanged.connect(self.schedule)
        self.allow_tail.toggled.connect(self.schedule)
        self.automatic.toggled.connect(self.update_mode)
        self.band_rows.valueChanged.connect(self.schedule);self.bathtub_method.currentIndexChanged.connect(self.schedule);self.edge_detail.toggled.connect(self.schedule);self.show_observed.toggled.connect(self.schedule)
        self.target.valueChanged.connect(self.schedule);self.mode.currentIndexChanged.connect(self.update_mode)
        self.finished.connect(self.remember);readable_forms(controls);self.update_mode()

    def show_ber_help(self):
        from .ber_help import BERHelpDialog
        dialog=BERHelpDialog(self)
        try:dialog.exec()
        finally:dialog.deleteLater()

    def settings(self):
        return {**{key:box.value() for key,box in self.fields.items()},'mode':self.mode.currentIndex(),'target_exponent':self.target.value(),'jitter':self.jitter_panel.settings(),'bathtub_method':self.bathtub_method.currentIndex(),'band_rows':self.band_rows.value(),'edge_detail':self.edge_detail.isChecked(),'show_observed':self.show_observed.isChecked(),'automatic':self.automatic.isChecked(),'allow_tail':self.allow_tail.isChecked()}

    def update_mode(self,*_):
        jitter=self.mode.currentIndex()==4;self.jitter_panel.setVisible(jitter);self.one_ui_button.setEnabled(not jitter)
        for key,box in self.fields.items():box.setEnabled(not jitter or key in ('threshold_v','time_ns'))
        self.bathtub_method.setEnabled(self.mode.currentIndex()==0);self.band_rows.setEnabled(self.mode.currentIndex() in (0,4));self.edge_detail.setEnabled(self.mode.currentIndex() in (0,4));self.show_observed.setEnabled(jitter)
        self.explanation.setVisible(not jitter);self.source_link.setVisible(not jitter)
        self.note.setText('Model temporal NRZ Dual-Dirac: RJ RMS + DJ delta-delta. Estimare sau parametri manuali; nu BER masurat.' if jitter else 'Model NRZ / zgomot gaussian. BER estimat, nu erori numarate. Population nu reprezinta numarul de biti. Nu se deduce conformitatea unui standard.')
        self.update_analysis()

    def quality_analysis(self):
        key=(self.analysis_ui_s,self.fields['time_ns'].value(),self.fields['threshold_v'].value(),self.band_rows.value())
        if self._quality_key!=key:
            self.quality=analyze_quality(self.model.hist,self.model.xe,self.model.ye,
                center_s=key[1]*1e-9,ui_s=key[0],threshold_v=key[2],band_rows=key[3]);self._quality_key=key
        return self.quality

    def populate_quality(self):
        if self.result is None:return
        try:q=self.quality_analysis()
        except ValueError as exc:
            self.quality_table.clear();Q.QTreeWidgetItem(self.quality_table,[tr('Diagnostic indisponibil'),'',tr(str(exc))]);return
        self.result['quality_analysis']=q
        self.quality_table.clear()
        def row(label,value,meaning):
            texts=[tr(label),str(value),tr(meaning)];item=Q.QTreeWidgetItem(self.quality_table,texts)
            height=24
            for col,text in enumerate(texts):
                item.setToolTip(col,text)
                width=max(180,self.quality_table.columnWidth(col)-16)
                rect=self.quality_table.fontMetrics().boundingRect(QtCore.QRect(0,0,width,1000),QtCore.Qt.TextWordWrap,text)
                height=max(height,rect.height()+10)
            item.setSizeHint(0,QtCore.QSize(0,height))
        row('Ce este afisat',tr('Model orientativ, nevalidat' if self.result.get('model_kind')=='exploratory_dual_dirac' else 'Date si model conditionat' if self.result.get('tail_model_available') else 'Date observate'),
            'Afisarea unui model nu schimba diagnosticul si nu confirma tinta BER.')
        row('Sursa analizei',self.data.name,'Date originale nefiltrate; semnalul importat nu este rescris.')
        row('Pas timp nativ',f"{q['time_step_s']/1e-12:.6g} ps",'Rezolutia grilei, nu precizia garantata a jitterului.')
        row('Pas tensiune nativ',f"{q['voltage_step_v']*1000:.6g} mV",'Rezolutia verticala a populatiei.')
        row('Populatie totala',f"{q['population_weight']:.7g}",'Ponderi sau vizite in celule; nu numar de biti independenti.')
        row('Banda de prag',f"{q['band_rows']} / {1000*(q['voltage_band_v'][1]-q['voltage_band_v'][0]):.5g} mV",'Randuri native si latimea efectiva; o banda mai larga poate amesteca efecte de slew-rate.')
        row('Deschidere observata 1–99%',f"{q['observed_opening_01_99_s']/1e-12:.6g} ps",'Distanta intre cuantilele interioare 99% stanga si 1% dreapta; nu EyeWidth la BER=1e-12.')
        row('Sensibilitate la banda',f"{100*q['maximum_band_sigma_change_relative']:.3g}%",'Schimbarea maxima a dispersiei observate la alte benzi de tensiune. Nu este interval de incredere.')
        for name,label in [('left','Stanga'),('right','Dreapta')]:
            side=q['sides'][name];tail=side['tail_fit']
            row(label+' — bin-uri ocupate',side['occupied_bins'],'Suport real in grila; nu sunt esantioane independente.')
            row(label+' — dispersie observata',f"{side['observed_rms_s']/1e-12:.6g} ps RMS",'Dispersia totala la prag; nu reprezinta componenta RJ separata.')
            row(label+' — peak-to-peak observat',f"{side['observed_peak_to_peak_s']/1e-12:.6g} ps",'Suportul celulelor ocupate, inclusiv latimea bin-urilor; depinde de captura.')
            row(label+' — latime 10–90%',f"{side['width_10_90_s']/1e-12:.6g} ps",'Latime robusta a distributiei observate la prag.')
            row(label+' — ajustare coada',tr('Stabila' if tail['accepted'] else 'Nesustinuta'),self.tail_reason(tail['reason']))
            if tail.get('accepted'):
                row(label+' — sigma coada',f"{tail['sigma_s']/1e-12:.6g} ps",'Latimea modelului gaussian al cozii; nu separare fizica exacta RJ.')
                row(label+' — R²',f"{tail['r_squared']:.5f}",'Potrivirea in scara Q; nu probabilitate de corectitudine.')
                row(label+' — variatie sigma',f"{100*tail['sigma_window_spread_relative']:.3g}%",'Variatie intre ferestrele de ajustare acceptate; nu interval de incredere.')
        row('Diagnostic ajustare cozi',tr('Conditionata de model' if q['tail_extrapolation_accepted'] else 'Oprita de diagnostic'),self.tail_reason(q['quality_status']))
        target=self.result.get('conditional_target')
        if target:
            row('Moment optim de citire (model)',f"{target['sampling_time_s']/1e-9:.7g} ns",'Punctul care minimizeaza eroarea in modelul acceptat, nu recuperare hardware de clock.')
            row('log10 BER minim (model)',f"{target['minimum_log10_ber']:.6g}",'Extrapolare conditionata de cozile gaussiene; nu rata numarata a erorilor.')
            row('Deschidere la tinta (model)',f"{target['opening_at_target_s']/1e-12:.6g} ps",'Intervalul de esantionare care satisface tinta numai in model; nu EyeWidth masurat.')
        fit=self.result.get('waveform_fit') or self.result.get('exploratory_fit')
        if fit and fit.get('cdf_max_residual') is not None:row('Abatere model Dual-Dirac',f"{fit['cdf_max_residual']:.5f}",'Diferenta maxima intre CDF model si distributia folosita la ajustare; mai mic este mai bine.')

    @staticmethod
    def tail_reason(reason):
        return {'too_few_native_bins':'Prea putine bin-uri native pentru cozi.',
            'insufficient_tail_support':'Suport insuficient pe mai multe ferestre ale cozii.',
            'non_gaussian_or_quantized_tail':'Coada negaussiana sau prea cuantizata.',
            'unstable_fit_window':'Parametrii variaza prea mult cu fereastra de ajustare.',
            'stable_conditional_gaussian_tail':'Ajustare stabila in ferestrele testate, numai sub ipoteza gaussiana.',
            'stable_tail_fit_under_gaussian_assumption':'Cozi stabile sub ipoteza gaussiana; extrapolarea nu este masurare BER.',
            'sensitive_to_voltage_band':'Rezultatul este prea sensibil la banda de tensiune.',
            'observed_only_insufficient_or_unstable_tails':'Cozile observate nu sustin validarea extrapolarii.'}.get(reason,reason)

    def observed_bathtub(self,density=.5):
        return threshold_bathtub(self.model.hist,self.model.xe,self.model.ye,
            center_s=self.fields['time_ns'].value()*1e-9,ui_s=self.analysis_ui_s,
            threshold_v=self.fields['threshold_v'].value(),band_rows=self.band_rows.value(),density=density)

    def draw_observed_bathtub(self,p,cfg,ui):
        observed=self.observed_bathtub();times=observed['time_s']/1e-9;logs=observed['log10_proxy']
        axes=[self.figure.add_subplot(111)]
        quality=self.quality_analysis();model=None;tail_curves=None;extrap_used=False;target_model=None
        limits=observed_limits(observed)
        if self.allow_tail.isChecked() and self.bathtub_method.currentIndex()==0:
            sample_times=np.linspace(max(self.model.xe[0],cfg['start_ns']*1e-9),min(self.model.xe[-1],cfg['stop_ns']*1e-9),2000)
            model=bathtub_model(self.model.hist,self.model.xe,self.model.ye,observed,quality,sample_times)
            tail_curves=model['curves']
            if tail_curves is not None and model['diagnostics_supported']:
                target_model=target_measurements(quality,-self.target.value())
        for ax in axes:
            ax.plot(times,logs,color=p['accent'],lw=1.7,marker='.',ms=2,label=tr('Populatie observata la prag (proxy)'),zorder=4)
            ax.set_xlabel(tr('Timp sursa (ns)'));ax.set_ylabel('log10('+tr('probabilitate estimata')+')')
            ax.set_facecolor(p['plot']);ax.tick_params(colors=p['text']);ax.xaxis.label.set_color(p['text']);ax.yaxis.label.set_color(p['text']);ax.grid(alpha=.15,color=p['grid'])
            floor=min(float(np.nanmin(logs))-.4,-1)
            if tail_curves is not None:
                supported=model['diagnostics_supported'];color='#ffb35c' if supported else '#b69cff'
                label=tr('Extrapolare gaussiana conditionata' if supported else 'Model orientativ Dual-Dirac (nevalidat)')
                ax.plot(sample_times/1e-9,tail_curves['total'],color=color,ls='--',lw=1.4,label=label,zorder=3)
                ax.axhline(-self.target.value(),color='#8594a7',ls=':',lw=.8,label=tr('Tinta ceruta, nu rezultat masurat')+f': 1e{-self.target.value()}')
                if target_model is not None:ax.axvline(target_model['sampling_time_s']/1e-9,color='#a791d3',lw=.8,ls=':')
                floor=-self.target.value()-2
                # Mark clipped predictions without drawing a fabricated flat BER
                # floor or a line joining the last observed events.
                clipped=tail_curves['total']<floor
                if np.any(clipped):
                    ax.fill_between(sample_times/1e-9,floor,floor+.35,where=clipped,color=color,alpha=.18)
                    mid=float(np.mean(sample_times[clipped]))/1e-9
                    ax.text(mid,floor+.45,tr('Model sub limita afisarii; nu BER=0'),ha='center',va='bottom',fontsize=8,color=p['muted'])
                extrap_used=bool(np.any(tail_curves['total']<min(point['log10_probability'] for point in limits)))
            for point in limits:
                x=point['time_s']/1e-9;value=point['log10_probability']
                ax.plot(x,value,marker='v',color=p['accent'],ms=5,zorder=5)
            if len(limits)==2:
                start,end=limits[0]['time_s']/1e-9,limits[1]['time_s']/1e-9
                if end>start:
                    ax.axvspan(start,end,color=p['muted'],alpha=.035,zorder=0)
                    message=tr('Zona fara populatie observata' if tail_curves is None else 'In aceasta zona: numai model, nu date observate')
                    ax.text((start+end)/2,.84,message,transform=ax.get_xaxis_transform(),ha='center',va='center',fontsize=8,color=p['muted'])
            ax.set_ylim(floor,0)
            ax.set_xlim(max(self.model.xe[0],cfg['start_ns']*1e-9)/1e-9,min(self.model.xe[-1],cfg['stop_ns']*1e-9)/1e-9)
            ax.legend(fontsize=8,facecolor=p['surface'],edgecolor=p['border'],labelcolor=p['text'],loc='lower left')
            for spine in ax.spines.values():spine.set_edgecolor(p['border'])
        title='Bathtub: date observate + model orientativ' if model and not model['diagnostics_supported'] and tail_curves is not None else 'Populatie observata si model de cozi' if tail_curves is not None else 'Bathtub: numai populatia observata'
        self.figure.suptitle(f'CH{self.data.channel} — {self.data.name}\n'+tr(title),color=p['text'],fontsize=11)
        self.figure.supxlabel(tr('Continuu = populatie observata; intrerupt = model estimat. Population nu este numarul de biti.'),color=p['muted'],fontsize=8)
        supported=bool(model and model['diagnostics_supported'])
        self.result=dict(scope=observed['method'],source=dict(path=self.data.path,name=self.data.name,channel=self.data.channel,smoothing=False,histogram_shape=list(self.model.hist.shape)),
            settings=cfg,ui_s=ui,measured_ber=None,independent_bit_count=None,log10_ber=None,
            conditional_target=target_model,tail_model_scope=model.get('scope') if model else None,
            tail_extrapolation_used=extrap_used,tail_model_available=tail_curves is not None,
            model_diagnostics_supported=supported,model_kind=model['kind'] if model else 'none',
            exploratory_fit=model['fit'] if model and not supported else None,quality_analysis=quality,
            observed_limits=limits,display_lower_log10=float(floor),
            extrapolated=None if tail_curves is None else dict(time_s=sample_times.tolist(),log10_ber=tail_curves['total'].tolist()),
            observed_threshold={key:value for key,value in observed.items() if key not in ('time_s','log10_proxy')},
            curves=dict(time_s=observed['time_s'].tolist(),log10_proxy=[float(v) if np.isfinite(v) else None for v in logs]))
        sides=observed['sides'];self.values.setText(tr('Dispersie orizontala observata')+f":\n{tr('Stanga')}: {sides[0]['sigma_s']/1e-12:.5g} ps RMS\n{tr('Dreapta')}: {sides[1]['sigma_s']/1e-12:.5g} ps RMS\n"+tr('Nu reprezinta RJ separat.')+'\n'+tr('Densitate tranzitii presupusa: 50%')+f"\n{tr('Populatie in banda')}: {sides[0]['population']:.6g} / {sides[1]['population']:.6g}")
        self.status.setText(tr('Distributie nativa nefiltrata. Curba este un proxy ponderat de populatie si slew-rate, nu BER numarat. Nu se prelungeste sub cozile observate. Pentru TIE si separare RJ/DJ este necesar waveform-ul original.'))
        if tail_curves is not None:
            self.status.setText(tr('Linia continua reprezinta populatia observata. Linia intrerupta este model estimat, nu masurare.'))
            if not supported:self.status.setText(self.status.text()+'\n'+tr('Model orientativ: diagnosticul NU sustine validarea cozilor. Nu confirma tinta BER.'))
        elif model and model.get('error'):self.status.setText(self.status.text()+'\n'+tr(model['error']))
        for point in limits:
            self.status.setText(self.status.text()+'\n'+tr('Limita populatiei observate')+f" ({tr('Stanga' if point['side']=='left' else 'Dreapta')}): ~{10**point['log10_probability']:.3g}")
        self.status.setText(self.status.text()+'\n'+tr(self.tail_reason(quality['quality_status'])))

    def recalculate(self):
        self._reference_key=None;self.jitter_panel._automatic_key=None
        self.update_analysis()

    def configure_automatic(self):
        if not self.automatic.isChecked():
            self.analysis_ui_s=self.studio.ui.value()*1e-12;self.analysis_reference=None;return
        key=(id(self.model.hist),self.studio.ui.value())
        if self._reference_key==key:return
        ref=automatic_reference(self.model.hist,self.model.xe,self.model.ye,
            hint_ui_s=self.studio.ui.value()*1e-12,hint_center_s=self.studio.eye_center.value()*1e-12)
        values=dict(time_ns=ref['center_s']/1e-9,threshold_v=ref['threshold_v'],separator_v=ref['threshold_v'],
            start_ns=max(self.model.xe[0],ref['center_s']-ref['ui_s'])/1e-9,
            stop_ns=min(self.model.xe[-1],ref['center_s']+ref['ui_s'])/1e-9,p_one_percent=50,window_ui=.04)
        for name,value in values.items():
            box=self.fields[name];box.blockSignals(True);box.setValue(value);box.blockSignals(False)
        self.band_rows.blockSignals(True);self.band_rows.setValue(ref['band_rows']);self.band_rows.blockSignals(False)
        ref['threshold_v']=self.fields['threshold_v'].value();ref['center_s']=self.fields['time_ns'].value()*1e-9
        self.analysis_reference=ref;self.analysis_ui_s=ref['ui_s'];self._reference_key=key

    def annotate_automatic(self):
        self.populate_quality()
        if not self.analysis_reference:return
        prefix=tr('Durata bitului folosita (UI)')+f': {self.analysis_ui_s/1e-12:.6g} ps\n'+tr('Prag receptor')+f": {self.fields['threshold_v'].value():.6g} V\n"
        self.values.setText(prefix+self.values.text())
        origin=tr('estimat geometric' if not self.analysis_reference['confirmed_ui'] else 'configurat')
        self.note.setText(self.note.text().split('\n')[0]+'\n'+tr('UI analiza')+f': {self.analysis_ui_s/1e-12:.6g} ps ('+origin+') — '+tr('prag')+f": {self.fields['threshold_v'].value():.6g} V")
        self.status.setText(self.status.text()+'\n'+tr('Densitate tranzitii 50%: ipoteza pentru date NRZ aleatoare, nu valoare masurata din eye.'))
        if not self.analysis_reference['confirmed_ui']:
            self.status.setText(self.status.text()+'\n'+tr('UI estimat geometric din fronturi; verifica-l cu rata de biti a emitatorului pentru comparatii exacte.'))
        if self.result is not None:self.result['analysis_reference']=dict(self.analysis_reference)

    def remember(self,*_):
        self.timer.stop();self.studio.ber_settings[str(self.data.channel)]=self.settings()

    def schedule(self,*_):self.timer.start()

    def one_ui(self):
        centre=self.fields['time_ns'].value();half=self.studio.ui.value()*1e-3/2
        self.fields['start_ns'].setValue(centre-half);self.fields['stop_ns'].setValue(centre+half)

    def update_analysis(self):
        self.timer.stop();self.result=None;self.export_png.setEnabled(False);self.export_json.setEnabled(False)
        self.figure.clear();p=palette(plot=True);self.figure.set_facecolor(p['plot'])
        try:self.configure_automatic()
        except ValueError as exc:
            self.show_analysis_error(str(exc),p);self.canvas.draw_idle();return
        cfg=self.settings();cfg['analysis_reference']=self.analysis_reference
        threshold=cfg['threshold_v'];prior=cfg['p_one_percent']/100
        ui=self.analysis_ui_s;window=cfg['window_ui']*ui
        observed_mode=self.mode.currentIndex()==0 and self.bathtub_method.currentIndex() in (0,2)
        self.edge_detail.setEnabled(observed_mode or self.mode.currentIndex()==4)
        self.target.setEnabled(not observed_mode or self.bathtub_method.currentIndex()==0 and self.allow_tail.isChecked())
        for key in ('window_ui','separator_v','p_one_percent'):self.fields[key].setEnabled(not observed_mode and self.mode.currentIndex()!=4)
        self.band_rows.setEnabled(observed_mode or self.mode.currentIndex()==4 and self.show_observed.isChecked())
        if self.mode.currentIndex()==0:
            self.explanation.setVisible(not observed_mode);self.source_link.setVisible(not observed_mode)
            self.note.setText('Date observate si model estimat sunt distincte. Modelul orientativ nu valideaza tinta BER.' if observed_mode else 'Model NRZ / zgomot gaussian. BER estimat, nu erori numarate. Population nu reprezinta numarul de biti. Nu se deduce conformitatea unui standard.')
        auto=self.automatic.isChecked()
        for box in self.fields.values():self.settings_form.setRowVisible(box,not auto)
        self.settings_form.setRowVisible(self.bathtub_method,self.mode.currentIndex()==0)
        self.settings_form.setRowVisible(self.band_rows,not auto and (observed_mode or self.mode.currentIndex()==4))
        self.settings_form.setRowVisible(self.show_observed,self.mode.currentIndex()==4)
        self.settings_form.setRowVisible(self.target,not observed_mode or self.bathtub_method.currentIndex()==0 and self.allow_tail.isChecked())
        self.settings_form.setRowVisible(self.allow_tail,observed_mode and self.bathtub_method.currentIndex()==0)
        self.one_ui_button.setVisible(not auto)
        if auto:
            for box in self.fields.values():box.setEnabled(False)
            self.band_rows.setEnabled(False)
        try:
            if self.mode.currentIndex()==0 and self.bathtub_method.currentIndex() in (0,2):
                if cfg['start_ns']>=cfg['stop_ns']:raise ValueError('Interval temporal BER invalid.')
                self.draw_observed_bathtub(p,cfg,ui);self.annotate_automatic()
                self.export_png.setEnabled(True);self.export_json.setEnabled(True);self.canvas.draw_idle();return
            if self.mode.currentIndex()==4:
                if self.automatic.isChecked():self.jitter_panel.ensure_automatic(ui)
                self.jitter_panel.draw(p,cfg,ui);self.annotate_automatic()
                self.export_png.setEnabled(True);self.export_json.setEnabled(True);self.canvas.draw_idle();return
            fit=self.model.fit(float(np.clip(cfg['time_ns']*1e-9,self.model.xe[0],self.model.xe[-1])),window,cfg['separator_v'])
            logber=float(self.model.evaluate(fit,threshold,prior))
            key=(cfg['start_ns'],cfg['stop_ns'],window,cfg['separator_v'],prior)
            if self._surface is None or self._surface[0]!=key:
                surface=self.model.surface(start_s=max(self.model.xe[0],cfg['start_ns']*1e-9),stop_s=min(self.model.xe[-1],cfg['stop_ns']*1e-9),
                    window_s=window,separator_v=cfg['separator_v'],p_one=prior)
                self._surface=(key,surface)
            surface=self._surface[1];logs=surface['log10_ber'];times=surface['time_s']/1e-9;volts=surface['threshold_v']
            if not np.isfinite(logs).any():raise ValueError('Dispersie insuficienta in intervalul graficului; modifica intervalul sau fereastra statistica.')
            mode=self.mode.currentIndex();target=-self.target.value()
            ax=self.figure.add_subplot(111,projection='3d' if mode==2 else None);ax.set_facecolor(p['plot'])
            if mode==0:
                bathtub=np.array([self.model.evaluate(item,threshold,prior) if item is not None else np.nan for item in surface['fits']])
                ax.plot(times,bathtub,color=p['accent'],lw=1.6,label=tr('BER gaussian la prag RX fix'))
                ax.axhline(target,color='#ffb35c',ls='--',label=f'BER = 1e{target}')
                ax.axvline(cfg['time_ns'],color=p['muted'],ls=':');ax.set_xlabel(tr('Timp sursa (ns)'));ax.set_ylabel(tr('log10(BER estimat)'));ax.legend(fontsize=9,facecolor=p['surface'],edgecolor=p['border'],labelcolor=p['text'])
            elif mode==1:
                filled=ax.pcolormesh(times,volts,np.ma.masked_invalid(logs),shading='auto',cmap='viridis',vmin=min(-15,target-3),vmax=0,rasterized=True)
                if np.nanmin(logs)<target<np.nanmax(logs):ax.contour(times,volts,logs,levels=[target],colors=['#ffb35c'],linewidths=1.4)
                ax.plot(cfg['time_ns'],threshold,'+',color='#ffb35c',ms=10)
                ax.set_xlabel(tr('Timp sursa (ns)'));ax.set_ylabel(tr('Prag RX (V)'))
                cb=self.figure.colorbar(filled,ax=ax,label=tr('log10(BER estimat)'));cb.ax.tick_params(colors=p['text']);cb.ax.yaxis.label.set_color(p['text'])
            elif mode==2:
                xx,yy=np.meshgrid(times,volts)
                rendered=np.maximum(logs,min(-20,target-6))
                ax.plot_surface(xx,yy,rendered,cmap='viridis',rstride=3,cstride=3,linewidth=0,antialiased=True,alpha=.95)
                if np.nanmin(logs)<target<np.nanmax(logs):ax.contour(xx,yy,logs,levels=[target],zdir='z',offset=target,colors=['#ffb35c'],linewidths=1.1)
                ax.set_xlabel(tr('Timp sursa (ns)'));ax.set_ylabel(tr('Prag RX (V)'));ax.set_zlabel(tr('log10(BER estimat)'));ax.zaxis.label.set_color(p['text'])
                for axis in (ax.xaxis,ax.yaxis,ax.zaxis):
                    axis.pane.set_facecolor(p['plot']);axis.pane.set_edgecolor(p['border'])
                ax.view_init(elev=28,azim=-125)
            else:
                curve=self.model.evaluate(fit,volts,prior)
                ax.plot(volts,curve,color=p['accent'],lw=1.6);ax.axhline(target,color='#ffb35c',ls='--');ax.axvline(threshold,color=p['muted'],ls=':')
                ax.set_xlabel(tr('Prag RX (V)'));ax.set_ylabel(tr('log10(BER estimat)'))
            self.figure.suptitle(f'CH{self.data.channel} — {self.data.name}',fontsize=11,color=p['text'])
            ax.set_title(tr(MODES[mode])+' — '+tr('Model gaussian NRZ'),fontsize=12,color=p['text'])
            ax.tick_params(colors=p['text']);ax.xaxis.label.set_color(p['text']);ax.yaxis.label.set_color(p['text'])
            if mode!=2:
                ax.grid(alpha=.15,color=p['grid'])
                for spine in ax.spines.values():spine.set_edgecolor(p['border'])
            self.figure.supxlabel(tr('ESTIMARE — fara numarare de erori / fara certificare'),fontsize=8,color=p['muted'])
            self.result=dict(scope=SCOPE,reference=SOURCE_URL,source=dict(path=self.data.path,name=self.data.name,channel=self.data.channel,
                kind=self.data.kind,histogram_shape=list(self.model.hist.shape),smoothing=False),ui_s=ui,settings=cfg,
                fit=fit,log10_ber=logber,measured_ber=None,independent_bit_count=None,
                gaussian_model_below_target=bool(logber<=target),invalid_phase_slices=sum(item is None for item in surface['fits']),
                plot_floor_log10=min(-20,target-6) if mode==2 else min(-15,target-3) if mode==1 else None)
            ber_text=f'{10.**logber:.3e}' if logber>-300 else f'10^({logber:.2f})'
            self.values.setText(tr('BER estimat')+f': {ber_text}\nlog10(BER): {logber:.4f}\nQ: {fit["q"]:.4f}\n'
                f'μ0: {fit["mu0_v"]:.6g} V  |  σ0: {fit["sigma0_v"]:.6g} V\nμ1: {fit["mu1_v"]:.6g} V  |  σ1: {fit["sigma1_v"]:.6g} V\n'
                +tr('Populatie in fereastra (nu biti)')+f': {fit["slice_population"]:.6g}\n'
                +tr('Fereastra efectiva (ns)')+f': {fit["window_actual_s"][0]/1e-9:.6g} … {fit["window_actual_s"][1]/1e-9:.6g}')
            messages=[tr('Model sub tinta BER') if logber<=target else tr('Model peste tinta BER')]
            messages+=[tr(item) for item in fit['warnings']]
            messages.append(tr('Ajustarea pe niveluri separate poate subestima suprapunerea cozilor. Nu este BER masurat.'))
            missing=self.result['invalid_phase_slices']
            if missing:messages.append(tr('Momente fara dispersie rezolvata')+f': {missing} / {len(surface["fits"])}')
            self.status.setText('\n'.join(messages));self.annotate_automatic();self.export_png.setEnabled(True);self.export_json.setEnabled(True)
        except (ValueError,FloatingPointError,RuntimeError) as exc:
            self.values.clear();self.status.setText(tr(str(exc)));self.show_analysis_error(str(exc),p)
        self.canvas.draw_idle()

    def show_analysis_error(self,message,p):
        self.result=None;self.values.clear();self.quality_table.clear();self.figure.clear();ax=self.figure.add_subplot(111);ax.set_facecolor(p['plot']);ax.set_axis_off()
        ax.text(.5,.6,tr('Analiza BER indisponibila momentan'),ha='center',va='center',transform=ax.transAxes,color=p['text'],fontsize=13)
        import textwrap
        ax.text(.5,.4,textwrap.fill(tr(message),72),ha='center',va='center',transform=ax.transAxes,color=p['muted'],fontsize=10)
        self.status.setText(tr(message));self.export_png.setEnabled(False);self.export_json.setEnabled(False)

    def save_png(self):
        if self.timer.isActive():self.update_analysis()
        if self.result is None:return
        path,_=Q.QFileDialog.getSaveFileName(self,'Export grafic BER','ber_estimat.png','PNG (*.png)')
        if path:
            try:export_figure(self.figure,path,ExportSettings(width=1920,height=1080,dpi=180,background='screen'))
            except Exception as exc:Q.QMessageBox.warning(self,'Export BER',str(exc))

    def report(self):
        if self.timer.isActive():self.update_analysis()
        if self.result is None:raise ValueError('Analiza BER indisponibila.')
        if self.mode.currentIndex()==4 or self.mode.currentIndex()==0 and self.bathtub_method.currentIndex() in (0,2):return self.result
        surface=self._surface[1]
        def numbers(array):return [float(item) if np.isfinite(item) else None for item in array]
        cfg=self.settings();prior=cfg['p_one_percent']/100
        return {**self.result,'bathtub':dict(time_s=numbers(surface['time_s']),
            log10_ber=[float(self.model.evaluate(item,cfg['threshold_v'],prior)) if item is not None else None for item in surface['fits']]),
            'map':dict(time_s=numbers(surface['time_s']),threshold_v=numbers(surface['threshold_v']),
                       log10_ber=[numbers(row) for row in surface['log10_ber']])}

    def save_json(self):
        try:report=self.report()
        except ValueError:return
        path,_=Q.QFileDialog.getSaveFileName(self,'Export analiza BER','ber_estimat.json','JSON (*.json)')
        if path:
            try:Path(path).write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
            except Exception as exc:Q.QMessageBox.warning(self,'Export BER',str(exc))
