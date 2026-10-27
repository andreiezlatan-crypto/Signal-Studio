"""Both user captures, all 13 metrics and timings; no reference values enter calculations."""
from pathlib import Path
from time import perf_counter
import csv,json
from signalstudio.analysis_core import load_signal
from signalstudio.population_source import link_population_source
from signalstudio.eye_measurements import EYE_FIELDS
from .analiza_finala import REFERENCES


def run():
 root=Path(__file__).resolve().parents[2];out=root/'teste/rezultate/masuratori_ansys/optimisation';out.mkdir(parents=True,exist_ok=True)
 base=Path.home()/'Desktop/eroare parametrii masuratori/giovi';rows=[];captures={}
 for name,path in [('WRITE',base/'werite/write pop/WRITE_eye_population.csv'),('READ',base/'READ1_eye_population.csv')]:
  data=link_population_source(load_signal(path));source=data.eye_source;assert source is not None,data.eye_source_status
  ui=data.initial_view['ui_ps']*1e-12;center=data.initial_view['eye_center_ps']*1e-12
  variants={};elapsed={}
  source.cache.clear()
  for method in ['linear','pchip']:
   start=perf_counter();variants[method]=source.measure(ui,center,.9,True,method);elapsed[method]=perf_counter()-start
   m=variants[method];print(name,method,'time',round(elapsed[method],3),'min height',m['eye_height_observed_v'],'jitter RMS/PP ps',m['eye_hist_jitter_rms_s']*1e12,m['eye_hist_jitter_pp_s']*1e12,flush=True)
  start=perf_counter();source.measure(ui,center,.9,True,'pchip');elapsed['cached_pchip']=perf_counter()-start
  captures[name]=dict(source=str(source.path),verification=source.verification,methods=variants,seconds=elapsed)
  for key,label in EYE_FIELDS:
   target=REFERENCES[name][label];scale=1e9 if key.endswith('_s') else 1.;unit='ns' if key.endswith('_s') else 'V' if key.endswith('_v') else 'ratio'
   a=variants['linear'].get(key);b=variants['pchip'].get(key)
   rows.append(dict(capture=name,parameter=label,unit=unit,Ansys=target*scale,
                    linear=a*scale if a is not None else None,pchip=b*scale if b is not None else None,
                    linear_error_percent=100*(a/target-1) if a is not None else None,
                    pchip_error_percent=100*(b/target-1) if b is not None else None))
 with (out/'comparatie_linear_pchip.csv').open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 (out/'analiza.json').write_text(json.dumps(dict(captures=captures,rows=rows),indent=2,ensure_ascii=False))
 lines=['SIGNAL STUDIO - OPTIMISATION INTERPOLATION','',
        'Comparatie independenta pe WRITE/READ. Nicio valoare Ansys nu intra in algoritm sau in alegerea pragului.',
        'PCHIP interpoleaza monoton fara overshoot; nu filtreaza datele, nu elimina puncte si nu reface informatia pierduta.',
        'Nivelurile/zgomotul raman calculate pe esantioanele originale 40-60% UI. Metoda de interpolare afecteaza crossing-urile si measurement point.',
        'Rezultatele native Ansys sunt referinte transcrise din capturi. Metoda interna AEDT nu este declarata reprodusa.','']
 for name in captures:
  lines.append(name)
  for r in rows:
   if r['capture']==name:lines.append(f"{r['parameter']:18} Ansys {r['Ansys']:.9g} {r['unit']}; linear {r['linear']:.9g} ({r['linear_error_percent']:+.4f}%); PCHIP {r['pchip']:.9g} ({r['pchip_error_percent']:+.4f}%)")
  lines.append('Durate (secunde): '+str(captures[name]['seconds']));lines.append('')
 lines+=['Limita ramasa: P2P foloseste prag exact, in timp ce Ansys descrie o histograma pe banda orizontala interna. Nu s-a ales o banda sau un factor de corectie pentru a obtine 140 ps.',
         'Sursa de definitii PCHIP: https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.PchipInterpolator.html',
         'Sursa AEDT: https://ansyshelp.ansys.com/public/Views/Secured/Electronics/v261/en/Subsystems/Circuit/Content/Circuit/EyeMeasurements2DandCircuit.htm']
 (out/'RAPORT_OPTIMIZARE.txt').write_text('\n'.join(lines),encoding='utf-8')
 print('Report:',out,flush=True)

if __name__=='__main__':run()
