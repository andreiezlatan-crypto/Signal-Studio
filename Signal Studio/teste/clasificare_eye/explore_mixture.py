"""Evaluate a constrained Gaussian+uniform display classifier on actual grids."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import LogNorm
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid

def classify(h,band=.035,k=4):
 rows,cols=h.shape;mass=h.sum(axis=0);active=mass>0
 weights=h.sum(axis=1);cdf=np.cumsum(weights)/weights.sum()
 lo,hi=np.searchsorted(cdf,[.002,.998]);hi=min(rows-1,hi+2);lo=max(0,lo-2)
 # Native rows binned only for fitting; posterior evaluated on every native row.
 group=max(1,int(np.ceil((hi-lo+1)/256)))
 a=h[lo:hi+1];pad=(-len(a))%group
 fit=np.pad(a,((0,pad),(0,0))).reshape(-1,group,cols).sum(axis=1).astype(float)
 y=(np.arange(len(fit))+.5)/len(fit);prob=fit/np.maximum(fit.sum(axis=0),1)[None,:]
 mu=np.zeros((k,cols))
 for j in range(cols):
  cumulative=np.cumsum(prob[:,j]);mu[:,j]=np.interp(np.linspace(.12,.88,k),cumulative,y) if cumulative[-1]>0 else .5
 sigma=np.full_like(mu,band);pi=np.full_like(mu,.5/k);bg=np.full(cols,.5)
 for iteration in range(45):
  z=(y[:,None,None]-mu[None,:,:])/sigma[None,:,:]
  g=np.exp(-.5*z*z)/(np.sqrt(2*np.pi)*sigma[None,:,:])*pi[None,:,:]
  den=g.sum(axis=1)+bg[None,:]+1e-15
  resp=g/den[:,None,:];cw=resp*prob[:,None,:]
  signal=cw.sum(axis=0)
  mu=(cw*y[:,None,None]).sum(axis=0)/np.maximum(signal,1e-12)
  sigma=np.sqrt((cw*(y[:,None,None]-mu[None,:,:])**2).sum(axis=0)/np.maximum(signal,1e-12))
  sigma=np.clip(sigma,.005,band);mu=np.clip(mu,0,1)
  bg=np.clip((prob*(bg[None,:]/den)).sum(axis=0),.08,.95)
  pi=signal/np.maximum(signal.sum(axis=0),1e-12)[None,:]*(1-bg)[None,:]
 yy=(np.arange(rows)-lo+.5)/(hi-lo+1)
 z=(yy[:,None,None]-mu[None,:,:])/sigma[None,:,:]
 sig=(np.exp(-.5*z*z)/(np.sqrt(2*np.pi)*sigma[None,:,:])*pi[None,:,:]).sum(axis=1)
 posterior=sig/(sig+bg[None,:]+1e-12)
 posterior[:lo]=0;posterior[hi+1:]=0;posterior[:,~active]=0
 return posterior.astype(np.float32)

def main():
 root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'
 fig,axes=plt.subplots(2,4,figsize=(23,10),facecolor='#071522')
 for row,n in enumerate(('rx','tx')):
  d=load_signal(next((root/n/(n.upper()+' DATA')).glob('*.CSV')));g=native_grid(d);h=g['hist']
  from signalstudio.eye_probability import fit_eye_probability
  p,_=fit_eye_probability(h,3.)
  positive=h[h>0];norm=LogNorm(vmin=max(1,np.percentile(positive,10)),vmax=np.percentile(positive,95),clip=True)
  for col,ax in enumerate(axes[row]):
   rgba=plt.colormaps['turbo'](norm(h));rgba[...,3]=(h>0)
   if col:
    threshold=[0,.20,.35,.50][col];gain=np.clip((p-threshold+.075)/.15,0,1)
    rgba[...,3]*=gain
   ax.imshow(rgba,origin='lower',aspect='auto',extent=(g['xe'][0]*1e9,g['xe'][-1]*1e9,g['ye'][0],g['ye'][-1]),interpolation='bicubic')
   ax.set_facecolor('#071522');ax.tick_params(colors='white');ax.set_xlim(0,2);ax.set_ylim(-.27,.42)
   ax.set_title(n.upper()+' '+['original','posterior .20','posterior .35','posterior .50'][col],color='white')
  print(n,'posterior occupied',np.percentile(p[h>0],[10,50,90,99]))
 fig.tight_layout();fig.savefig('teste/rezultate/clasificare_eye/mixture_exploration.png',dpi=130)
if __name__=='__main__':main()
