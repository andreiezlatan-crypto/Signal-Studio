"""Dual-Dirac view and explicit, optional waveform estimation for BERDialog."""
import threading
import numpy as np
from PySide6 import QtCore, QtWidgets as Q
from .localization import tr
from .jitter_ber import bathtub_log10, target_budget, estimate_waveform, estimate_eye_grid, REFERENCE, SCOPE


class JitterBERPanel(Q.QGroupBox):
    completed=QtCore.Signal(object,object)

    def __init__(self,dialog,saved):
        super().__init__('RJ / DJ — model temporal');self.dialog=dialog;self.fit=None;self.revision=0;self.busy=False;self._automatic_key=None;self.last_error=None
        form=Q.QFormLayout(self);self.boxes={}
        saved=saved if isinstance(saved,dict) else {}
        for key,label,value,low,high in [('rj_ps','Jitter aleator (RJ), deviatie standard (ps)',0,0,1e12),('dj_ps','Jitter determinist echivalent\n(DJ delta-delta), ps',0,0,1e12),('density_percent','Probabilitate schimbare bit (%)',50,1,100)]:
            box=Q.QDoubleSpinBox();box.setDecimals(7 if key!='density_percent' else 2);box.setRange(low,high);box.setKeyboardTracking(False)
            old=saved.get(key,value);box.setValue(float(old) if isinstance(old,(float,int)) and np.isfinite(old) else value)
            form.addRow(label,box);self.boxes[key]=box;box.valueChanged.connect(lambda _value,key=key:self.edited(key))
        self.boxes['rj_ps'].setToolTip('Random jitter: deviatia standard gaussiana (RMS). Cozile RJ nu au o limita fixa; banda albastra depinde de tinta BER.')
        self.boxes['dj_ps'].setToolTip('Deterministic jitter delta-delta: separarea impulsurilor modelului, nu valoarea fizica exacta a tuturor componentelor DJ.')
        self.boxes['density_percent'].setToolTip('Probabilitatea unei tranzitii pe UI. 50% este o ipoteza pentru date NRZ aleatoare echilibrate, nu o valoare dedusa din Population.')
        self.fit=saved.get('fit') if isinstance(saved.get('fit'),dict) else None
        self.stale=bool(saved.get('stale',False))
        self.auto=Q.QPushButton('Estimeaza RJ/DJ din waveform');self.auto.clicked.connect(self.estimate);form.addRow(self.auto)
        self.message=Q.QLabel();self.message.setWordWrap(True);form.addRow(self.message)
        note=Q.QLabel('DJ delta-delta este separarea efectiva a impulsurilor modelului. RJ este sigma gaussiana, nu jitter peak-to-peak. Benzile colorate arata bugetul la tinta BER; nu clasifica exclusiv evenimentele in RJ sau DJ.');note.setWordWrap(True);form.addRow(note)
        link=Q.QLabel(f'<a href="{REFERENCE}">Dual-Dirac / RJ / DJ — Keysight</a>');link.setOpenExternalLinks(True);link.setWordWrap(True);form.addRow(link)
        source=self.source();self.auto.setEnabled(source is not None)
        if source is None:
            self.message.setText(tr('Waveform original absent: in modul automat se estimeaza un model efectiv din histograma eye, nu TIE.'))
            self.auto.hide()
        self.completed.connect(self.finished)

    def source(self):
        data=self.dialog.data
        return data if data.kind=='waveform' else data.eye_source

    def settings(self):
        return {**{key:box.value() for key,box in self.boxes.items()},'fit':self.fit,'stale':self.stale}

    def edited(self,key):
        if key in ('rj_ps','dj_ps'):self.revision+=1;self.fit=None;self.stale=False
        self.dialog.schedule()

    def estimate(self):
        if self.busy:return
        source=self.source();studio=self.dialog.studio
        if source is None:return
        if studio.clock.currentData() not in (-1,None):
            self.message.setText(tr('Estimarea foloseste referinta UI ideala, fara CDR extern. Dezactiveaza clock-ul extern sau introdu RJ/DJ masurate manual.'));return
        ui=self.dialog.analysis_ui_s;threshold=self.dialog.fields['threshold_v'].value()
        if getattr(source,'ui',None) is not None and not np.isclose(source.ui,ui,rtol=1e-9,atol=0):
            self.message.setText(tr('UI difera de waveform-ul verificat pentru Population; regenereaza Population.'));return
        method=studio.metrics.get('eye_interpolation','pchip')
        if method not in ('linear','pchip'):method='pchip'
        revision=self.revision;key=(ui,threshold);self.busy=True;self.auto.setEnabled(False)
        self.message.setText(tr('Calculez crossing-uri si ajustarea Dual-Dirac in fundal...'))
        def work():
            try:
                result=estimate_waveform(source.t,source.v,ui,threshold,method)
                result['path']=str(getattr(source,'path',self.dialog.data.path));payload=(revision,key,result);error=None
            except Exception as exc:payload=None;error=str(exc)
            try:self.completed.emit(payload,error)
            except RuntimeError:pass  # Dialog may have been closed while processing.
        threading.Thread(target=work,name='jitter-dual-dirac',daemon=True).start()

    def finished(self,payload,error):
        self.busy=False;self.auto.setEnabled(self.source() is not None)
        if error:self.last_error=error;self.message.setText(tr(error));self.dialog.update_analysis();return
        revision,key,result=payload
        if revision!=self.revision or key!=(self.dialog.analysis_ui_s,self.dialog.fields['threshold_v'].value()):
            self.message.setText(tr('Setarile s-au schimbat in timpul calculului. Reia estimarea RJ/DJ.'));return
        for name,value in [('rj_ps',result['rj_rms_s']/1e-12),('dj_ps',result['dj_delta_delta_s']/1e-12)]:
            box=self.boxes[name];box.blockSignals(True);box.setValue(value);box.blockSignals(False)
        self.fit=result;self.stale=False;self.dialog.update_analysis()
        self.message.setText(tr('Estimare din waveform original; referinta UI ideala, fara CDR.'))

    def ensure_automatic(self,ui):
        ref=self.dialog.analysis_reference
        density_box=self.boxes['density_percent'];density_box.blockSignals(True);density_box.setValue(50);density_box.blockSignals(False)
        key=(ui,self.dialog.fields['threshold_v'].value(),self.dialog.fields['time_ns'].value(),self.dialog.band_rows.value())
        for box in self.boxes.values():box.setEnabled(False)
        if self.source() is not None:
            if self._automatic_key!=key:
                self._automatic_key=key;self.last_error=None;self.fit=None;self.estimate()
            if self.busy:raise ValueError('Calculez automat jitterul din waveform. Graficul apare la finalizarea analizei.')
            if self.last_error:raise ValueError(self.last_error)
            if self.fit is not None:return
        elif self._automatic_key!=key or self.fit is None:
            fit=estimate_eye_grid(self.dialog.model.hist,self.dialog.model.xe,self.dialog.model.ye,ref)
            for name,value in [('rj_ps',fit['rj_rms_s']/1e-12),('dj_ps',fit['dj_delta_delta_s']/1e-12),('density_percent',50)]:
                box=self.boxes[name];box.blockSignals(True);box.setValue(value);box.blockSignals(False)
            self.fit=fit;self.stale=False;self._automatic_key=key
            self.message.setText(tr('Calcul automat din histograma eye. Parametrii sunt estimati; nu este masurare TIE.'))
        if self.fit is None:raise ValueError('Date insuficiente pentru estimarea automata RJ/DJ.')

    def draw(self,p,cfg,ui):
        rj=self.boxes['rj_ps'].value()*1e-12;dj=self.boxes['dj_ps'].value()*1e-12
        density=self.boxes['density_percent'].value()/100;target=-self.dialog.target.value()
        fit=self.fit
        if fit is not None and (not np.isclose(fit.get('rj_rms_s',-1),rj,rtol=0,atol=5.1e-20) or
                               not np.isclose(fit.get('dj_delta_delta_s',-1),dj,rtol=0,atol=5.1e-20) or
                               fit.get('ui_s')!=ui or fit.get('threshold_v')!=cfg['threshold_v']):
            self.fit=fit=None;self.stale=True
        if self.stale:raise ValueError('Estimarea RJ/DJ nu mai corespunde pragului/UI. Reia estimarea sau modifica explicit parametrii manuali.')
        cfg['jitter']=self.settings()
        for box in self.boxes.values():box.setEnabled(not self.dialog.automatic.isChecked())
        budget=target_budget(rj,dj,target,density);radius=budget['tj_at_target_s']/2
        observed=None;observed_kind=None;observed_error=None
        if self.dialog.show_observed.isChecked():
            if fit and fit.get('observed_tie'):
                record=fit['observed_tie'];xx=np.asarray(record['offset_s']);cdf=np.asarray(record['cdf'])
                positions=np.r_[-ui/2+xx,ui/2+xx]
                probs=np.r_[density*(1-cdf),density*cdf]
                valid=probs>0;observed=dict(offset_s=positions[valid],log10_proxy=np.log10(probs[valid]))
                observed_kind='chronological crossing CDF, finite population, no extrapolation'
            else:
                try:
                    record=self.dialog.observed_bathtub(density)
                    observed=dict(offset_s=record['time_s']-cfg['time_ns']*1e-9,log10_proxy=record['log10_proxy'])
                    observed_kind=record['method']
                except ValueError as exc:observed_error=str(exc)
        fig=self.dialog.figure
        ax=fig.add_subplot(211);pdfax=fig.add_subplot(212);bathtub_axes=[ax]
        local=radius+4*rj
        offsets=np.unique(np.r_[np.linspace(-.65*ui,.65*ui,1200),
            np.linspace(-ui/2-local,-ui/2+local,800),np.linspace(ui/2-local,ui/2+local,800)])
        offsets=offsets[(offsets>=-.65*ui)&(offsets<=.65*ui)]
        model_shift=fit['fitted_center_s'] if fit and fit.get('source')=='eye occupancy proxy' else 0.
        total=bathtub_log10(offsets-model_shift,ui,rj,dj,density);random=bathtub_log10(offsets-model_shift,ui,rj,0,density)
        for i,axes in enumerate(bathtub_axes):
            axes.plot(offsets/1e-12,total,color='#b69cff',lw=1.8,label=tr('BER total: RJ + DJ (Dual-Dirac)'))
            axes.plot(offsets/1e-12,random,color='#46dbe9',lw=1.3,ls='--',label=tr('Referinta: doar RJ, DJ=0'))
            if observed is not None:
                # Separate branches; never connect across the unobserved central gap.
                for branch,sign in enumerate((-1,1)):
                    take=observed['offset_s']*sign>0
                    axes.plot(observed['offset_s'][take]/1e-12,observed['log10_proxy'][take],color='#ffcf74',lw=1.3,marker='.',ms=2,
                        label=tr('TIE observat, fara extrapolare' if fit and fit.get('observed_tie') else 'Populatie la prag (proxy, nu TIE)') if branch==0 else '_nolegend_')
            axes.axhline(target,color='#ffb35c',ls=':',label=f'BER = 1e{target}')
            axes.axvline(-ui/2/1e-12,color=p['muted'],ls=':',alpha=.6);axes.axvline(ui/2/1e-12,color=p['muted'],ls=':',alpha=.6)
            axes.set_xlabel(tr('Deplasare fata de centrul eye (ps)'));axes.set_ylabel(tr('log10(BER estimat)'))
            axes.set_ylim(max(float(np.min(total))-2,target-8),.1)
        x=np.linspace(-radius-2*rj,radius+2*rj,1600)/1e-12;sigma=rj/1e-12;half=dj/2/1e-12
        pdf=(np.exp(-.5*((x-half)/sigma)**2)+np.exp(-.5*((x+half)/sigma)**2))/(2*sigma*np.sqrt(2*np.pi))
        pdfax.plot(x,pdf,color=p['text'],lw=1.4,label=tr('Densitatea probabilitatii jitterului (PDF, model)'))
        pdfax.axvspan(-half,half,color='#ffae56',alpha=.3,label=tr('Buget DJ delta-delta'))
        for index,(low,high) in enumerate([(-radius/1e-12,-half),(half,radius/1e-12)]):
            pdfax.axvspan(low,high,color='#46dbe9',alpha=.2,label=tr('Extensie RJ la tinta BER') if index==0 else '_nolegend_')
        for point in (-half,half):pdfax.axvline(point,color='#ffae56',ls='--',lw=1.1)
        pdfax.set_xlabel(tr('Abatere temporala a fronturilor (ps)'));pdfax.set_ylabel(tr('Densitate (1/ps)'))
        for axes in (*bathtub_axes,pdfax):
            axes.set_facecolor(p['plot']);axes.tick_params(colors=p['text']);axes.grid(alpha=.15,color=p['grid'])
            axes.xaxis.label.set_color(p['text']);axes.yaxis.label.set_color(p['text'])
            for spine in axes.spines.values():spine.set_edgecolor(p['border'])
            axes.legend(fontsize=8,facecolor=p['surface'],edgecolor=p['border'],labelcolor=p['text'])
        fig.suptitle(f'CH{self.dialog.data.channel} — {self.dialog.data.name}\n'+tr('BER + RJ / DJ (Dual-Dirac)'),color=p['text'],fontsize=11)
        pdfax.set_title(f'RJ RMS = {rj/1e-12:.5g} ps  |  DJ δδ = {dj/1e-12:.5g} ps  |  TJ @ 1e{target} = {2*radius/1e-12:.5g} ps',fontsize=9,color=p['text'])
        fig.supxlabel(tr('Benzi = buget la tinta BER, nu zone exclusive; RJ are cozi nelimitate.')+'\n'+tr('Estimare automata din histograma eye; nu este masurare TIE.' if fit and fit.get('source')=='eye occupancy proxy' else 'Parametri estimati din waveform original' if fit else 'Parametri manuali de model; nu sunt masurati din Population.'),color=p['muted'],fontsize=8)
        centre_log=float(bathtub_log10(-model_shift,ui,rj,dj,density));opening=ui-budget['tj_at_target_s']
        self.dialog.result=dict(scope=SCOPE,reference=REFERENCE,source=dict(path=self.dialog.data.path,name=self.dialog.data.name,channel=self.dialog.data.channel),
            settings=cfg,ui_s=float(ui),jitter_model=budget,model_center_shift_s=float(model_shift),plot_lower_log10=max(float(np.min(total))-2,target-8),parameter_origin=('eye occupancy model estimate' if fit.get('source')=='eye occupancy proxy' else 'waveform quantile fit') if fit else 'manual model parameters',
            waveform_fit=fit,measured_ber=None,log10_ber=centre_log,eye_opening_at_target_s=float(max(0,opening)),
            signed_eye_margin_s=float(opening),independent_bit_count=None,
            observed_kind=observed_kind,observed_overlay=None if observed is None else dict(offset_s=observed['offset_s'].tolist(),log10_proxy=[float(v) if np.isfinite(v) else None for v in observed['log10_proxy']]),
            curves=dict(offset_s=offsets.tolist(),log10_ber_total=total.tolist(),log10_ber_rj_only=random.tolist()),
            regions=dict(dj_s=[-dj/2,dj/2],rj_left_s=[-radius,-dj/2],rj_right_s=[dj/2,radius],exclusive_causal_regions=False))
        self.dialog.values.setText(f'RJ RMS: {rj/1e-12:.6g} ps\nDJ δδ: {dj/1e-12:.6g} ps\nTJ @ 1e{target}: {2*radius/1e-12:.6g} ps\n'
            +tr('Extensie RJ / parte')+f': {budget["rj_budget_each_side_s"]/1e-12:.6g} ps\n'
            +tr('Deschidere eye la tinta')+f': {max(0,opening)/1e-12:.6g} ps\nlog10(BER @ centru): {centre_log:.4f}')
        messages=[tr('Estimare automata din histograma eye; nu este masurare TIE.') if fit and fit.get('source')=='eye occupancy proxy' else tr('Parametri estimati din waveform original') if fit else tr('Parametri manuali de model; nu sunt masurati din Population.')]
        if observed_error:messages.append(tr(observed_error))
        if observed_kind and not (fit and fit.get('observed_tie')):messages.append(tr('Suprapunerea aurie este populatie la prag, ponderata de slew-rate, nu TIE sau BER numarat.'))
        if fit:messages.extend(tr(item) for item in fit.get('warnings',[]))
        if opening<=0:messages.append(tr('Eye inchis la tinta BER in acest model.'))
        messages.append(tr('Acesta este un model temporal. Nu include zgomotul de tensiune sau toate efectele receptorului.'))
        self.dialog.status.setText('\n'.join(messages))
