from pathlib import Path
import numpy as np
from scipy.optimize import minimize_scalar
from signalstudio.analysis_core import load_signal,crossings,fold_points

def main():
 for n in ('rx','tx'):
  root=Path.home()/'Desktop/pcie'/n;suffix='00000' if n=='rx' else '00001'
  d=load_signal(root/f'C1--Trace--00000.XMLper--{suffix}.txt',kind='waveform');c=load_signal(root/f'C2--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
  level=np.percentile(d.v,[5,95]).mean();edges=crossings(d.t,d.v,level,'both')
  ce=crossings(c.t,c.v,np.percentile(c.v,[5,95]).mean())
  def concentration(ui):return abs(np.exp(2j*np.pi*(edges-edges[0])/ui).mean())
  grid=np.linspace(124e-12,126e-12,1601);cs=np.array([concentration(ui) for ui in grid]);k=int(cs.argmax());result=minimize_scalar(lambda ui:-concentration(ui*1e-12),bounds=(grid[max(0,k-1)]*1e12,grid[min(len(grid)-1,k+1)]*1e12),method='bounded',options={'xatol':1e-9})
  p,v,_=fold_points(d,125e-12,c,80);mask=(v[:-1]-level)*(v[1:]-level)<0
  z=np.exp(2j*np.pi*p[:-1][mask]/125e-12).mean()
  print(n,'best UI ps',result.x,'concentration',-result.fun,'at125',concentration(125e-12),'clock ps',np.median(np.diff(ce))*1e12,'edge clockfold concentration',abs(z),flush=True)
if __name__=='__main__':main()
