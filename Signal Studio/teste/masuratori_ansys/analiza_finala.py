"""Compare every canonical measurement on both supplied captures; no target fitting."""
from pathlib import Path
import csv,json
from signalstudio.analysis_core import load_signal, eye_histogram, eye_metrics, weighted_stats
from signalstudio.signal_characteristics import eye_characteristics
from signalstudio.population_source import link_population_source
from signalstudio.eye_measurements import EYE_FIELDS

REFERENCES={
 'WRITE':dict(EyeLevelZero=.3386,EyeLevelOne=1.4575,EyeAmplitude=1.1188,EyeHeight=.6760,EyeSignalToNoise=7.5799,
              EyeOpeningFactor=.8681,EyeWidth=2.3452e-9,EyeJitterP2P=.1400e-9,EyeJitterRMS=.0258e-9,
              EyeRiseTime=.5711e-9,EyeFallTime=.5895e-9,MinEyeWidth=2.3750e-9,MinEyeHeight=.9647),
 'READ':dict(EyeLevelZero=.0696,EyeLevelOne=1.6969,EyeAmplitude=1.6272,EyeHeight=1.2266,EyeSignalToNoise=12.1861,
             EyeOpeningFactor=.9179,EyeWidth=2.3444e-9,EyeJitterP2P=.1400e-9,EyeJitterRMS=.0259e-9,
             EyeRiseTime=.8041e-9,EyeFallTime=.8416e-9,MinEyeWidth=2.3750e-9,MinEyeHeight=1.4883)}
URL='https://ansyshelp.ansys.com/public/Views/Secured/Electronics/v261/en/Subsystems/Circuit/Content/Circuit/EyeMeasurements2DandCircuit.htm'


def run():
 root=Path(__file__).resolve().parents[2];out=root/'teste/rezultate/masuratori_ansys/final';out.mkdir(parents=True,exist_ok=True)
 base=Path.home()/'Desktop/eroare parametrii masuratori/giovi'
 records={};rows=[]
 for name,p in [('WRITE',base/'werite/write pop/WRITE_eye_population.csv'),('READ',base/'READ1_eye_population.csv')]:
  d=link_population_source(load_signal(p));assert d.eye_source is not None,d.eye_source_status
  ui=d.initial_view['ui_ps']*1e-12;center=d.initial_view['eye_center_ps']*1e-12
  s=weighted_stats(d.v,d.w);vref=(s['min_v']+s['max_v'])/2
  h,x,y=eye_histogram(d.t,d.v,d.w);old=eye_metrics(h,x,y,center,vref);old.update(eye_characteristics(h,x,y,center,vref,ui))
  manual=d.eye_source.measure(ui,center,vref,False);auto=d.eye_source.measure(ui,center,vref,True)
  records[name]=dict(source=str(p),verification=d.eye_source.verification,ui_s=ui,
                     ansys_screenshot=REFERENCES[name],histogram=old,original_manual=manual,original_auto=auto)
  for key,label in EYE_FIELDS:
   native=REFERENCES[name][label];actual=auto.get(key);unit='ns' if key.endswith('_s') else 'V' if key.endswith('_v') else 'ratio';scale=1e9 if unit=='ns' else 1.
   rows.append(dict(capture=name,parameter=label,unit=unit,Ansys=native*scale,
                    Studio_original=actual*scale if actual is not None else None,
                    delta=(actual-native)*scale if actual is not None else None,
                    relative_percent=100*(actual/native-1) if actual is not None else None,
                    percent_of_eye_amplitude=100*(actual-native)/REFERENCES[name]['EyeAmplitude'] if actual is not None and unit=='V' else None,
                    Studio_histogram=old.get(key)*scale if old.get(key) is not None else None))
  print(name,'MinEyeHeight',auto['eye_height_observed_v'],'MinEyeWidth ns',auto['eye_width_observed_s']*1e9,'EyeWidth ns',auto['eye_width_3sigma_s']*1e9,flush=True)
 with (out/'comparatie_13_parametri_WRITE_READ.csv').open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 (out/'analiza.json').write_text(json.dumps(dict(reference=URL,captures=records,rows=rows),indent=2,ensure_ascii=False))
 lines=['SIGNAL STUDIO 1.3.2 - ANALIZA WRITE SI READ','',
        'Aceeasi ordine si aceleasi nume ca Add All Eye Measurements din Ansys.',
        'EyeHeight este deschiderea STATISTICA 3-sigma. MinEyeHeight este deschiderea MINIMA. Nu sunt interschimbabile.',
        'EyeWidth este latimea STATISTICA 3-sigma. MinEyeWidth este deschiderea MINIMA la crossing amplitude.','',
        'CORECTII IMPLEMENTATE:',
        '- Metricele ocupa primele randuri ale tabelelor Eye; P2P/RMS general nu mai apar deasupra lor.',
        '- Originalul cronologic se leaga automat numai daca reconstruieste identic fiecare celula Population.',
        '- Hashul SHA256 si sursa sunt consemnate; surse lipsa sau necompatibile nu sunt folosite.',
        '- Masuratorile folosesc toate esantioanele originale si toate UI-urile, fara binning/decimare sau netezire vizuala.',
        '- Referinte automate: intersectia fazelor medii rising/falling, apoi centrul UI. Metoda NRZ proprie, NU algoritmul privat Ansys.',
        '- Mod manual separat pentru Vref/measurement point. Setarile manuale si limitele axelor sunt pastrate.',
        '- MinEyeHeight interpoleaza fiecare measurement point; MinEyeWidth foloseste extremele crossing-urilor originale.',
        '- Formulele statistice folosesc fereastra 40-60% UI si momente numerice stabile.','',
        'COMPARATIE - Ansys din capturile utilizatorului, nu valori folosite la ajustarea algoritmului:']
 for name in records:
  lines += ['',name,records[name]['verification']]
  for r in rows:
   if r['capture']!=name:continue
   lines.append(f"{r['parameter']:18} Ansys={r['Ansys']:.9g} {r['unit']}; Studio={r['Studio_original']:.9g}; delta={r['delta']:+.9g}; abatere={r['relative_percent']:+.3f}%")
 lines += ['', 'ITERATII SI CONTROALE INDEPENDENTE:',
           '1. Histograma originala: reproduce erorile de cuantizare si separa MinEyeHeight de EyeHeight.',
           '2. Waveform la referinte manuale: separa pierderea prin binning de influenta Vref/centrului.',
           '3. Waveform la crossing automat: corecteaza jitterul si latimea fara nicio valoare-tinta din capturi.',
           '4. Integrarea continua 40-60% si interpolarea PCHIP au fost investigate separat in ../iterations/.',
           '   Nu au eliminat diferenta EyeJitterP2P; nu alegem un model sau parametri pentru a copia numerele Ansys.',
           '', 'LIMITA RAMASA - NU DECLARAM CONCORDANTA TOTALA:',
           'EyeJitterP2P ramane diferit: metoda noastra foloseste crossing la prag exact, Ansys foloseste o histograma pe o banda orizontala ingusta.',
           'Documentatia AEDT nu publica integral rafinarea crossing amplitude/time sau latimea interna a benzii.',
           'Exportul graficului AEYEPROBE nu include histogramele interne si setarile complete ale tabelului de masuratori.',
           'Nu exista suficiente informatii in CSV pentru a demonstra ca tabelul AEDT si calculele noastre folosesc acelasi estimator si exact aceeasi esantionare.',
           'Diferenta nu trebuie mascata printr-un factor de corectie, alegerea altui Vref ca sa coincida sau inlocuirea numerelor calculate cu cele din captura.',
           'La LevelZero aproape de zero, compara si delta in volti/raportata la amplitudine: un procent relativ mare poate reprezenta doar cativa mV.',
           'Pentru audit strict: exporta si Legend cu caracteristicile native si setarile raportului, verifica UI, delay, Start/End Offset, crossing si measurement point.',
           '', 'Referinta oficiala AEDT:',URL]
 (out/'RAPORT_FINAL_WRITE_READ.txt').write_text('\n'.join(lines),encoding='utf-8')
 print('Raport:',out,flush=True)

if __name__=='__main__':run()
