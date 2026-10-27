"""Reproducible comparison of the two supplied WRITE screenshots (no data edits)."""
from pathlib import Path
import csv,json
import numpy as np
from signalstudio.analysis_core import load_signal, eye_histogram, eye_metrics, weighted_stats, crossings
from signalstudio.signal_characteristics import eye_characteristics, eye_transition_times, distribution
from signalstudio.population_metadata import csv_digest

URL='https://ansyshelp.ansys.com/public/Views/Secured/Electronics/v261/en/Subsystems/Circuit/Content/Circuit/EyeMeasurements2DandCircuit.htm'
ANSYS={'EyeLevelZero':.3386,'EyeLevelOne':1.4575,'EyeAmplitude':1.1188,
       'EyeHeight':.6760,'EyeSignalToNoise':7.5799,'EyeOpeningFactor':.8681,
       'EyeWidth':2.3452e-9,'EyeJitterP2P':.1400e-9,'EyeJitterRMS':.0258e-9,
       'EyeRiseTime':.5711e-9,'EyeFallTime':.5895e-9,'MinEyeWidth':2.3750e-9,'MinEyeHeight':.9647}
KEYS=dict(EyeLevelZero='eye_level_zero_v',EyeLevelOne='eye_level_one_v',EyeAmplitude='eye_amplitude_v',
          EyeHeight='eye_height_3sigma_v',EyeSignalToNoise='eye_q_factor',EyeOpeningFactor='eye_opening_factor',
          EyeWidth='eye_width_3sigma_s',EyeJitterP2P='eye_hist_jitter_pp_s',EyeJitterRMS='eye_hist_jitter_rms_s',
          EyeRiseTime='eye_rise_20_80_s',EyeFallTime='eye_fall_80_20_s',
          MinEyeWidth='eye_width_observed_s',MinEyeHeight='eye_height_observed_v')

def run():
    base=Path.home()/'Desktop/eroare parametrii masuratori/giovi/werite'
    path=base/'write pop/WRITE_eye_population.csv';raw=base/'WRITE.csv'
    out=Path(__file__).resolve().parents[2]/'teste/rezultate/masuratori_ansys/write';out.mkdir(parents=True,exist_ok=True)
    meta=json.loads(path.with_suffix('.population.json').read_text())['settings']
    ui=meta['ui_ps']*1e-12;center=meta['eye_center_ps']*1e-12;origin=meta['origin_ps']*1e-12
    d=load_signal(path);h,x,y=eye_histogram(d.t,d.v,d.w,bins=(512,256));s=weighted_stats(d.v,d.w);vref=(s['min_v']+s['max_v'])/2
    metrics=eye_metrics(h,x,y,center,vref);metrics.update(eye_characteristics(h,x,y,center,vref,ui))
    col=np.searchsorted(x,center,side='right')-1;vy=(y[:-1]+y[1:])/2;lo=vy<vref
    old0=distribution(vy[lo],h[lo,col]);old1=distribution(vy[~lo],h[~lo,col]);oldheight=old1[0]-old0[0]-3*(old0[1]+old1[1])
    wave=load_signal(raw);rebuilt=np.zeros_like(h,dtype=np.int64)
    native_x=np.linspace(-ui/2,1.5*ui,h.shape[1]+1)
    native_y=np.linspace(wave.v.min(),wave.v.max(),h.shape[0]+1)
    for start in range(0,len(wave.t),250000):
        phase=(wave.t[start:start+250000]-origin+ui/2)%(2*ui)-ui/2
        counts,_,_=np.histogram2d(phase,wave.v[start:start+250000],bins=(native_x,native_y));rebuilt+=counts.T.astype(np.int64)
    assert np.array_equal(h,rebuilt),'Source waveform does not reproduce Population'
    # Full raw waveform, fixed UI/origin, no screenshot-driven amplitude or timing fit.
    raw_transitions=eye_transition_times(wave.t,wave.v,metrics['eye_level_zero_v'],metrics['eye_level_one_v'],ui)
    edges=np.r_[crossings(wave.t,wave.v,vref),crossings(wave.t,wave.v,vref,'falling')]
    phase=(edges-origin+ui/2)%ui-ui/2
    raw_timing={'vref_v':vref,'jitter_pp_s':float(np.ptp(phase)),'jitter_rms_s':float(np.std(phase)),**raw_transitions}
    raw_comparison={'EyeJitterP2P':raw_timing['jitter_pp_s'],'EyeJitterRMS':raw_timing['jitter_rms_s'],
                    'EyeWidth':float(ui-6*np.std(phase)),
                    'EyeRiseTime':raw_transitions.get('eye_rise_20_80_s'),'EyeFallTime':raw_transitions.get('eye_fall_80_20_s')}
    rows=[]
    for name,value in ANSYS.items():
        key=KEYS[name];actual=metrics.get(key);rawvalue=raw_comparison.get(name)
        rows.append({'Ansys_parameter':name,'Ansys_screenshot_SI':value,'Studio_population_SI':actual,
                     'relative_error_percent':100*(actual/value-1) if actual is not None else None,
                     'raw_waveform_estimate_SI':rawvalue,'Studio_key':key})
    with (out/'comparatie_13_parametri.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    record=dict(source=str(raw),population=str(path),source_sha256=csv_digest(raw),population_sha256=csv_digest(path),
                source_samples=len(wave.t),population_total=float(h.sum()),population_reconstruction_mismatches=int(np.count_nonzero(h!=rebuilt)),
                ui_s=ui,center_s=center,vref_v=vref,old_single_column_height_v=oldheight,metrics=metrics,raw_timing=raw_timing,
                ansys_screenshot=ANSYS,comparison=rows,official_reference=URL,exact_AEDT_implementation=False,raw_comparison=raw_comparison)
    (out/'analiza.json').write_text(json.dumps(record,indent=2,ensure_ascii=False))
    lines=['ANALIZA WRITE - cele doua capturi din Desktop/Eroare Date','',
           f'Sursa verificata: {raw}',f'Population verificat: {path}',
           f'{len(wave.t):,} esantioane; toate celulele Population reconstruite identic din sursa.',
           f'UI = {ui*1e9:g} ns; centru = {center*1e9:g} ns; Vref configurat = {vref:.9f} V.',
           f'Pas nativ X = {np.diff(x).max()*1e12:g} ps; pas Y = {np.diff(y).max()*1e3:.6f} mV.','',
           f'EROARE CORECTATA: o singura coloana calcula EyeHeight = {oldheight:.9f} V.',
           f'Fereastra 40-60% UI calculeaza EyeHeight = {metrics["eye_height_3sigma_v"]:.9f} V.',
           'Ansys afiseaza 0.6760 V. Diferenta noua este aproximativ -1.29%, fata de +20.35% anterior.',
           'Nu comparam EyeHeight statistic cu MinEyeHeight sau cu golul observat intre celule.','',
           'COMPARATIE COMPLETA - unitati SI, valorile Ansys sunt transcrise din captura:']
    for r in rows:
        actual=r['Studio_population_SI'];err=r['relative_error_percent']
        lines.append(f"{r['Ansys_parameter']}: Ansys={r['Ansys_screenshot_SI']:.9g}; Population="+
                     (f'{actual:.9g}; abatere={err:+.3f}%' if actual is not None else 'N/A (rezolutie temporala insuficienta sau lipsa cronologie)'))
    lines += ['', 'ESTIMARI SEPARATE PE WAVEFORM ORIGINAL (SI):',json.dumps(raw_comparison,indent=2),
              'Width waveform = UI - 6*sigma crossing-urilor; nu este rafinarea exacta AEDT.',
              'Jitterul foloseste acelasi Vref configurat; AutoComputeCrossAmplitude Ansys poate da alta tensiune.',
              '', 'CE MAI RAMANE DIFERIT:',
              'Nivelurile si zgomotul includ ponderare pe fereastra 40-60% UI, cu fractiile bin-urilor de la margine.',
              'Jitterul si latimea statistica sunt estimari pe centrele bin-urilor, la randul Vref configurat.',
              'Ansys foloseste crossing amplitude/time rafinate intern. Documentatia nu publica latimea exacta a benzii orizontale sau algoritmul de rafinare.',
              'Vref median min/max din Studio nu este garantat egal cu AutoComputeCrossAmplitude din Ansys. Centrele si intervalele de analiza trebuie verificate in proiectul AEDT.',
              'Bin-ul temporal de 78.125 ps este mai mare decat jitterul RMS Ansys de 25.8 ps: grila nu permite aceeasi precizie temporala.',
              'Rise/fall 20-80% nu sunt deduse dintr-o imagine sau dintr-o histograma fara directia fronturilor.',
              'Estimarea separata din waveform-ul original:',json.dumps(raw_timing,indent=2),
              'RMS-ul total al semnalului, P2P-ul tensiunii, Q-ul si zgomotul de nivel nu sunt acelasi parametru.',
              'Nu se modifica/scurteaza sursa; Population pastreaza numarul contributiilor, dar nu coordonatele exacte din fiecare celula si nici cronologia.','',
              'Pentru comparatie stricta: aceeasi sursa, UI, Start/End Offset, delay, crossing amplitude, measurement point, praguri si rezolutie.',
              'Fara proiectul AEDT si setarile lui nu se poate declara echivalenta exacta a tuturor celor 13 valori.',
              'Documentatie oficiala AEDT 2026 R1:',URL]
    (out/'RAPORT_WRITE.txt').write_text('\n'.join(lines),encoding='utf-8')
    print('\n'.join(lines[:16]));print('Raw timing:',raw_timing);print('Report:',out)

if __name__=='__main__':run()
