"""Historic 1.2.1 single-column comparison (not current production statistics).

Reproduce the user's Ansys/Studio discrepancy without changing input files."""
from pathlib import Path
import csv
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from scipy.optimize import brentq
from signalstudio.analysis_core import load_signal, eye_histogram, eye_metrics, crossings, weighted_stats
from signalstudio.signal_characteristics import eye_characteristics
from signalstudio.population_metadata import csv_digest

SOURCE_URL='https://ansyshelp.ansys.com/public/Views/Secured/Electronics/v261/en/Subsystems/Circuit/Content/Circuit/EyeMeasurements2DandCircuit.htm'


def run():
    root=Path(__file__).resolve().parents[2];base=Path.home()/'Desktop/eroare parametrii masuratori/giovi'
    out=root/'teste/rezultate/masuratori_ansys/giovi';out.mkdir(parents=True,exist_ok=True)
    waveform_path=base/'READ1.csv';population_path=base/'READ1_eye_population.csv'
    hashes={p.name:csv_digest(p) for p in (waveform_path,population_path)}
    meta=json.loads(population_path.with_suffix('.population.json').read_text())['settings']
    ui=meta['ui_ps']*1e-12;centre=meta['eye_center_ps']*1e-12;origin=meta['origin_ps']*1e-12
    data=load_signal(population_path);stats=weighted_stats(data.v,data.w);vref=(stats['min_v']+stats['max_v'])/2
    legacy,oldx,oldy=np.histogram2d(data.t,data.v,bins=(64,256),weights=data.w);legacy=legacy.T
    h,xe,ye=eye_histogram(data.t,data.v,data.w,bins=(512,256));before=eye_metrics(legacy,oldx,oldy,centre,vref)
    after=eye_metrics(h,xe,ye,centre,vref);before.update(eye_characteristics(legacy,oldx,oldy,centre,vref,None))
    after.update(eye_characteristics(h,xe,ye,centre,vref,None))
    waveform=load_signal(waveform_path);rebuilt=np.zeros_like(h,dtype=np.int64)
    original_edges_x=np.linspace(-ui/2,1.5*ui,65);original_edges_y=np.linspace(waveform.v.min(),waveform.v.max(),257)
    for offset in range(0,len(waveform.t),250000):
        phase=(waveform.t[offset:offset+250000]-origin+ui/2)%(2*ui)-ui/2
        counts,_,_=np.histogram2d(phase,waveform.v[offset:offset+250000],bins=(original_edges_x,original_edges_y))
        rebuilt+=counts.T.astype(np.int64)
    mismatches=int(np.count_nonzero(rebuilt!=h));assert mismatches==0
    assert int(h.sum())==len(waveform.t)==meta['source_samples']
    # Independent chronological midpoint check; not a claim to clone AEDT's histogram implementation.
    midpoint_times=origin+ui/2+np.arange(int((waveform.t[-1]-origin-ui/2)/ui)+1)*ui
    midpoint_values=np.interp(midpoint_times,waveform.t,waveform.v)
    zeros=midpoint_values[midpoint_values<vref];ones=midpoint_values[midpoint_values>=vref]
    interpolated_minimum=float(ones.min()-zeros.max())
    # Quantify threshold sensitivity with the existing chronological linear crossing detector.
    threshold_checks=[]
    def crossing_phase(level,direction):
        edges=crossings(waveform.t,waveform.v,level,direction)
        return (edges-origin+ui/2)%ui-ui/2
    def edge_family_difference(level):return crossing_phase(level,'rising').mean()-crossing_phase(level,'falling').mean()
    margin=stats['peak_to_peak_v']*.15
    independent_crossing=brentq(edge_family_difference,vref-margin,vref+margin,xtol=1e-10)
    for threshold in (vref,independent_crossing):
        edges=np.r_[crossings(waveform.t,waveform.v,threshold,'rising'),crossings(waveform.t,waveform.v,threshold,'falling')]
        residual=(edges-origin+ui/2)%ui-ui/2
        threshold_checks.append(dict(vref_v=threshold,edges=len(edges),jitter_rms_s=float(residual.std()),jitter_pp_s=float(np.ptp(residual)),width_3sigma_s=float(ui-6*residual.std())))
    # Values transcribed from the supplied screenshot; displayed rounding is retained.
    ansys=dict(EyeLevelZero=.0696,EyeLevelOne=1.6969,EyeAmplitude=1.6272,EyeHeight=1.2266,
               EyeSignalToNoise=12.1861,EyeOpeningFactor=.9179,EyeWidth=2.3444e-9,
               EyeJitterP2P=.1400e-9,EyeJitterRMS=.0259e-9,EyeRiseTime=.8041e-9,EyeFallTime=.8416e-9,
               MinEyeWidth=2.3750e-9,MinEyeHeight=1.4883)
    rows=[('Deschidere verticala observata','MinEyeHeight','V',ansys['MinEyeHeight'],before['eye_height_observed_v'],after['eye_height_observed_v']),
          ('Estimare verticala 3-sigma, coloana centrala','EyeHeight','V',ansys['EyeHeight'],before['eye_height_3sigma_v'],after['eye_height_3sigma_v']),
          ('Deschidere orizontala observata','MinEyeWidth','ns',ansys['MinEyeWidth']*1e9,before['eye_width_observed_s']*1e9,after['eye_width_observed_s']*1e9)]
    with (out/'comparatie.csv').open('w',newline='',encoding='utf-8') as stream:
        writer=csv.writer(stream);writer.writerow(('Metoda Studio','Referinta Ansys aproximativ comparabila','Unitate','Ansys imagine','Studio inainte','Studio dupa','Delta dupa','Delta dupa %'))
        for label,reference,unit,ref,old,new in rows:writer.writerow((label,reference,unit,ref,old,new,new-ref,100*(new-ref)/ref))
    report=dict(case='giovi READ1',source_files_sha256=hashes,source_points=len(waveform.t),population_sum=int(h.sum()),
                rebuilt_cells_mismatching=mismatches,ui_s=ui,eye_center_s=centre,vref_v=vref,
                original_sample_step_s=meta['sample_step_ps']*1e-12,grid_dx_before_s=float(np.max(np.diff(oldx))),
                grid_dx_after_s=float(np.max(np.diff(xe))),grid_dy_after_v=float(np.max(np.diff(ye))),
                before=before,after=after,ansys_screenshot=ansys,
                chronological_midpoint_min_height_v=interpolated_minimum,threshold_sensitivity=threshold_checks,
                independent_crossing_method='Root of rising/falling mean phase difference, using chronological linear crossings; not native AEDT auto-crossing.',
                reference_documentation=SOURCE_URL,exact_aedt_algorithm_reproduced=False)
    assert all(csv_digest(base/name)==digest for name,digest in hashes.items())
    (out/'analiza.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    fig=plt.figure(figsize=(14,8),layout='constrained');grid=fig.add_gridspec(2,2,width_ratios=(1.8,1.))
    ax=fig.add_subplot(grid[:,0]);positive=h[h>0]
    ax.imshow(np.ma.masked_less_equal(h,0),origin='lower',aspect='auto',extent=((xe[0]-centre)*1e9,(xe[-1]-centre)*1e9,ye[0],ye[-1]),
              cmap='turbo',norm=LogNorm(1,max(2,float(np.percentile(positive,99.5)))),interpolation='nearest')
    ax.axvline(0,color='#182a3b',lw=1);ax.axhline(vref,color='#182a3b',lw=1,ls='--')
    ax.set(xlabel='Timp fata de centrul ales [ns]',ylabel='Tensiune originala [V]',title='Grila nativa: 64 x 256; toate cele 8.388.576 de contributii')
    height=fig.add_subplot(grid[0,1]);height.bar(['Ansys\nMinEyeHeight','Studio vechi\nobservat','Studio corectat\nobservat'],[r for r in (ansys['MinEyeHeight'],before['eye_height_observed_v'],after['eye_height_observed_v'])],color=['#64788c','#e9a24e','#28a9ae'])
    height.axhline(ansys['EyeHeight'],color='#a53e62',ls='--',label='Ansys EyeHeight statistic: 1.2266 V')
    height.set(ylabel='V',title='Inaltime minima si inaltime statistica sunt masuratori diferite');height.legend(fontsize=8)
    width=fig.add_subplot(grid[1,1]);width.bar(['Ansys\nMinEyeWidth','Studio vechi\nobservat','Studio corectat\nobservat'],[ansys['MinEyeWidth']*1e9,before['eye_width_observed_s']*1e9,after['eye_width_observed_s']*1e9],color=['#64788c','#e9a24e','#28a9ae'])
    width.axhline(ansys['EyeWidth']*1e9,color='#a53e62',ls='--',label='Ansys EyeWidth statistic: 2.3444 ns');width.set(ylabel='ns',title='Rezolutie X nativa: 78.125 ps');width.legend(fontsize=8)
    for plot in (height,width):plot.grid(axis='y',alpha=.2);plot.set_axisbelow(True)
    fig.savefig(out/'explicatie_diferente.png',dpi=160);plt.close(fig)
    text=f'''ANALIZA READ1 / GIOVI — ANSYS VS SIGNAL STUDIO

Concluzie: diferenta mare de inaltime vine in principal din definitii
diferite. A existat si o eroare reala de geometrie a bin-urilor, corectata.
Datele originale nu au fost modificate.

1. VERIFICAREA DATELOR
READ1.csv: {len(waveform.t):,} esantioane, pas 78.125 ps.
Population: 64 x 256 celule, suma {int(h.sum()):,}.
Am reconstruit Population din waveform folosind UI=2500 ps, originea si
limitele din metadate. Celule diferite: {mismatches}. Comparatie exacta.
Nu lipsesc contributii la numarare. Histograma ramane insa o reprezentare
agregata: nu pastreaza pozitia exacta in bin si nici ordinea fiecarui esantion.
Fisierul waveform pastreaza aceste informatii; nu trebuie inlocuit cu grila.
Amprentele SHA256 ale ambelor CSV-uri sunt neschimbate dupa analiza.

2. CE ARATA CELE DOUA IMAGINI
Ansys: EyeHeight=1.2266 V, dar MinEyeHeight=1.4883 V.
Studio vechi: Eye height observat={before['eye_height_observed_v']:.9f} V.
Comparam deschiderea observata cu MinEyeHeight, nu cu EyeHeight statistic.
Ansys documenteaza EyeHeight ca diferenta nivelurilor minus 3*(sigma0+sigma1)
pe o fereastra centrala 40-60%; EyeWidth statistic scade rezerve 3-sigma
din fiecare parte. MinEyeHeight/MinEyeWidth sunt alte caracteristici.

Studio are deja o estimare 3-sigma pe o singura coloana centrala. Dupa fix
este {after['eye_height_3sigma_v']:.9f} V, fata de 1.2266 V in Ansys: diferenta
{100*(after['eye_height_3sigma_v']/ansys['EyeHeight']-1):.3f}%. Metodele nu sunt identice: o coloana vs fereastra de timp,
rotunjire in bin-uri si parametrii automati Ansys. Nu pretindem paritate exacta.
Estimarea 3-sigma a fost adusa langa deschiderea observata in tabelul graficului.

3. EROAREA CORECTATA
Coordonatele CSV-ului sunt centre de celule. Codul anterior le folosea
ca limite exterioare pentru o noua histograma. Astfel, pasul X devenea
{np.max(np.diff(oldx))*1e12:.9f} ps in loc de {np.max(np.diff(xe))*1e12:.9f} ps. Pasul Y era de asemenea micsorat.
Afisarea fina si masuratorile puteau folosi geometrii usor diferite.
Acum histograma de analiza respecta limitele native. Daca reduci numarul
de bin-uri, grupeaza vecinii pastrand aceleasi limite si populatia.

Rezultate dupa corectie:
- Eye height observat: {after['eye_height_observed_v']:.9f} V; Ansys MinEyeHeight: 1.4883 V.
  Delta: {(after['eye_height_observed_v']-ansys['MinEyeHeight'])*1e3:.6f} mV. Un bin Y: {np.max(np.diff(ye))*1e3:.6f} mV.
- Eye width observat: {after['eye_width_observed_s']*1e9:.9f} ns; anterior: {before['eye_width_observed_s']*1e9:.9f} ns.
  Ansys MinEyeWidth: 2.3750 ns. Delta: {(after['eye_width_observed_s']-ansys['MinEyeWidth'])*1e12:.6f} ps.
  Delta este sub un bin X (78.125 ps).
  Ansys EyeWidth statistic=2.3444 ns este numeric apropiat de valoarea
  corectata, dar aceasta apropiere nu transforma masuratorile in aceeasi metoda.
- Control independent: interpolarea liniara a waveform-ului la mijlocul
  ochiului da o deschidere minima {interpolated_minimum:.9f} V, apropiata de MinEyeHeight.

4. ALTE CAUZE CARE TREBUIE EGALATE LA COMPARATIE
UI este corect in metadate: 2500 ps. Fereastra este 2 UI=5 ns.
Studio masoara la centru={centre*1e9:.9f} ns, Vref={vref:.9f} V si ocupare minima=1.
Referinta zero din imagine translateaza desenul; nu inmulteste tensiunile.
In Ansys trebuie verificate AutoComputeCrossAmplitude, valoarea crossing
amplitude, AutoComputeEyeMeasurementPoint, delay, start/end offset si
intervalul analizat. Aceste proprietati nu sunt vizibile in imaginile primite.
La un front inclinat, Vref schimba dispersia temporala. Analiza.json include
un control la doua praguri, nu o alegere a pragului ca sa fortam rezultatul.
Histograma de 78.125 ps nu poate recupera direct precizia unui jitter
RMS de 25.9 ps. Cresterea artificiala a numarului de bin-uri nu adauga informatie.

5. CUM FACI COMPARATIA ACUM
Repornește Signal Studio. Reimporta CSV-ul Population si pastreaza sidecar-urile.
Compara Eye height observat cu MinEyeHeight; vezi separat Eye height
3-sigma estimat. Compara metode identice la aceleasi praguri si centre.
Pentru timing fin, pastreaza si waveform-ul original; o grila Population
nu poate fi echivalata cu toate calculele native AEDT din captura originala.
Pentru echivalenta statistica exacta mai sunt necesare proprietatile
raportului Ansys si aceleasi reguli de histogramare/interpolare.

Sursa definitiilor Ansys 2026 R1:
{SOURCE_URL}

comparatie.csv — tabel numeric. analiza.json — context si verificari.
explicatie_diferente.png — imagine de diagnostic. Niciun rezultat nu a
fost ajustat printr-un factor de scalare pentru a imita cifrele din imagine.
'''
    (out/'RAPORT_ANALIZA_GIOVI.txt').write_text(text,encoding='utf-8')
    print('GIOVI ANALYSIS OK:',out,flush=True)
    print('Before:',before['eye_height_observed_v'],before['eye_width_observed_s'],flush=True)
    print('After:',after['eye_height_observed_v'],after['eye_width_observed_s'],'3sigma:',after['eye_height_3sigma_v'],flush=True)


if __name__=='__main__':run()
