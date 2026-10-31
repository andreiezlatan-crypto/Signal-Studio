from pathlib import Path
import numpy as np
from signalstudio.analysis_core import load_signal,crossings

def main():
 for n in ('rx','tx'):
  root=Path.home()/'Desktop/pcie'/n;suffix='00000' if n=='rx' else '00001'
  d=load_signal(root/f'C1--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
  edge=crossings(d.t,d.v,np.percentile(d.v,[5,95]).mean(),'both');ui=125e-12
  for block in (64,256,1024):
   count=len(edge)//block;times=edge[:count*block].reshape(count,block)
   z=np.exp(2j*np.pi*(times-edge[0])/ui).mean(axis=1)
   phase=np.unwrap(np.angle(z))*ui/(2*np.pi)
   print(n,'block',block,'median local coherence',np.median(abs(z)),'phase drift p2p ps',np.ptp(phase)*1e12,flush=True)
if __name__=='__main__':main()
