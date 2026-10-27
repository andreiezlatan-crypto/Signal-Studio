"""Exact piecewise-linear time moments; fixed references, no target fitting."""
from pathlib import Path
import json
import numpy as np
from signalstudio.analysis_core import load_signal


def moments(t,v,ui,origin,center,vref):
 sums=np.zeros((2,3))
 for k in range(0,len(t)-1,250000):
  t0=t[k:k+250000];t1=t[k+1:k+250001];v0=v[k:k+250000];v1=v[k+1:k+250001]
  if len(t0)!=len(t1):t0=t0[:-1];v0=v0[:-1]
  idx=np.floor((t0-origin-center+.1*ui)/ui)
  for advance in [0,1]:
   a=np.maximum(t0,origin+center-.1*ui+(idx+advance)*ui);b=np.minimum(t1,origin+center+.1*ui+(idx+advance)*ui)
   use=b>a
   if not use.any():continue
   aa=a[use];bb=b[use];tt=t0[use];end=t1[use];vv=v0[use];slope=(v1[use]-vv)/(end-tt)
   va=vv+slope*(aa-tt);vb=vv+slope*(bb-tt)
   for state in [0,1]:
    keep=(va<vref)&(vb<vref) if state==0 else (va>=vref)&(vb>=vref)
    if not keep.any():continue
    dt=bb[keep]-aa[keep];x=va[keep];y=vb[keep]
    sums[state]+=[dt.sum(),np.dot(dt,(x+y)/2),np.dot(dt,(x*x+x*y+y*y)/3)]
 mu=sums[:,1]/sums[:,0];sd=np.sqrt(np.maximum(0,sums[:,2]/sums[:,0]-mu*mu))
 return dict(level0=mu[0],level1=mu[1],sigma0=sd[0],sigma1=sd[1],height=mu[1]-mu[0]-3*sd.sum())

if __name__=='__main__':
 base=Path.home()/'Desktop/eroare parametrii masuratori/giovi'
 for name,raw,meta in [('WRITE',base/'werite/WRITE.csv',base/'werite/write pop/WRITE_eye_population.population.json'),('READ',base/'READ1.csv',base/'READ1_eye_population.population.json')]:
  d=load_signal(raw);s=json.loads(meta.read_text())['settings'];u=s['ui_ps']*1e-12;o=s['origin_ps']*1e-12
  print(name,moments(d.t,d.v,u,o,u/2,(d.v.min()+d.v.max())/2),flush=True)
