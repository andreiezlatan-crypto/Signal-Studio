"""Independent comparison of aperture/parity/crossing definitions; never fit screenshot targets."""
from pathlib import Path
import json
import numpy as np
from scipy.optimize import brentq
from signalstudio.analysis_core import load_signal, crossings


def run():
 base=Path.home()/'Desktop/eroare parametrii masuratori/giovi'
 out=Path(__file__).resolve().parents[2]/'teste/rezultate/masuratori_ansys/iterations';out.mkdir(parents=True,exist_ok=True)
 result=[]
 for name,raw,meta in [('WRITE',base/'werite/WRITE.csv',base/'werite/write pop/WRITE_eye_population.population.json'),('READ',base/'READ1.csv',base/'READ1_eye_population.population.json')]:
  s=json.loads(meta.read_text())['settings'];ui=s['ui_ps']*1e-12;origin=s['origin_ps']*1e-12
  d=load_signal(raw);vref=(d.v.min()+d.v.max())/2
  def phases(level,direction):
   e=crossings(d.t,d.v,level,direction);return (e-origin+ui/2)%ui-ui/2
  def difference(level):return phases(level,'rising').mean()-phases(level,'falling').mean()
  margin=np.ptp(d.v)*.15
  root=brentq(difference,vref-margin,vref+margin,xtol=1e-11)
  shift=np.r_[phases(root,'rising'),phases(root,'falling')].mean()
  print(name,'midV',vref,'crossingV',root,'crossingShiftPs',shift*1e12,flush=True)
  folded=(d.t-origin)%(2*ui)
  cases=[]
  for label,delta in [('configured',0.),('crossing_mean',shift)]:
   for mode,period in [('all_UI',ui),('even',2*ui),('odd',2*ui)]:
    center=ui/2+delta+(ui if mode=='odd' else 0.)
    phase=(folded-center+period/2)%period-period/2
    take=np.abs(phase)<=.1*ui;vv=d.v[take];lo=vv[vv<root];hi=vv[vv>=root]
    amp=hi.mean()-lo.mean();noise=hi.std()+lo.std()
    r=dict(mode=mode,reference=label,level0=float(lo.mean()),level1=float(hi.mean()),sigma0=float(lo.std()),sigma1=float(hi.std()),height=float(amp-3*noise),snr=float(amp/noise),opening=float(1-noise/amp))
    cases.append(r);print(r,flush=True)
  pp=np.r_[phases(root,'rising'),phases(root,'falling')];print('timing at root rms/pp ps',pp.std()*1e12,np.ptp(pp)*1e12,flush=True)
  result.append(dict(name=name,origin=origin,ui=ui,vref=vref,crossing=root,shift=shift,cases=cases,root_jitter_rms_s=float(pp.std()),root_jitter_pp_s=float(np.ptp(pp))))
 (out/'aperture_parity.json').write_text(json.dumps(result,indent=2))

if __name__=='__main__':run()
