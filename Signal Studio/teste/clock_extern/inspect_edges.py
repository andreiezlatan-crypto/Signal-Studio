from pathlib import Path
import numpy as np
from signalstudio.analysis_core import load_signal,crossings

def confirmed_edges(t,v,level,band):
 low=level-band;high=level+band
 down=np.flatnonzero((v[:-1]>low)&(v[1:]<=low))+1
 up=np.flatnonzero((v[:-1]<high)&(v[1:]>=high))+1
 mid=np.flatnonzero((v[:-1]<level)&(v[1:]>=level))
 candidates=crossings(t,v,level)
 accepted=[];armed=False;start=-1
 events=np.r_[down,up];kind=np.r_[np.zeros(len(down),bool),np.ones(len(up),bool)]
 for k in np.argsort(events):
  i=events[k]
  if not kind[k]:armed=True;start=i
  elif armed:
   j=np.searchsorted(mid,i,side='left')-1
   if j>=0 and mid[j]>=start-1:accepted.append(candidates[j])
   armed=False
 return np.array(accepted)

def main():
 for n in ('rx','tx'):
  root=Path.home()/'Desktop/pcie'/n;suffix='00000' if n=='rx' else '00001'
  c=load_signal(root/f'C2--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
  low,high=np.percentile(c.v,[5,95]);mid=(low+high)/2
  raw=crossings(c.t,c.v,mid)
  for name,edges in [('raw',raw),('hysteresis 10%',confirmed_edges(c.t,c.v,mid,(high-low)*.1))]:
   dt=np.diff(edges)*1e9
   print(n,name,'edges',len(edges),'period ns min/p1/p50/p99/max',np.percentile(dt,[0,1,50,99,100]),'short',dt[dt<8],flush=True)
if __name__=='__main__':main()
