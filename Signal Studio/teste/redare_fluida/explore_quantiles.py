from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import LogNorm
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid

def reconstruct(g,qs=2048,nx=1200):
 h=g['hist'];x=(g['xe'][:-1]+g['xe'][1:])*.5;y=(g['ye'][:-1]+g['ye'][1:])*.5
 active=(x>=-.25e-9)&(x<=2.25e-9);x=x[active];h=h[:,active];mass=h.sum(axis=0)
 p=(np.arange(qs)+.5)/qs;cdf=np.cumsum(h,axis=0)/mass[None,:]
 q=np.array([np.interp(p,cdf[:,j],y) for j in range(len(x))]).T
 xx=np.linspace(0,2e-9,nx);qq=PchipInterpolator(x,q,axis=1)(xx)
 qq=np.maximum.accumulate(qq,axis=0)
 yy=(qq-g['ye'][0])/(g['ye'][-1]-g['ye'][0])*len(y)-.5
 low=np.floor(yy).astype(int);fraction=yy-low
 density=np.zeros((len(y),nx),dtype=np.float64)
 mm=PchipInterpolator(x,mass)(xx)/qs
 for index,weight in ((low,1-fraction),(low+1,fraction)):
  ids=np.clip(index,0,len(y)-1)*nx+np.arange(nx)[None,:]
  density+=np.bincount(ids.ravel(),weights=(weight*mm[None,:]).ravel(),minlength=density.size).reshape(density.shape)
 return gaussian_filter(density,(1.0,0)),xx,qq

def main():
 root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'
 fig,axs=plt.subplots(2,3,figsize=(21,10),facecolor='#071522')
 for row,n in enumerate(('rx','tx')):
  g=native_grid(load_signal(next((root/n/(n.upper()+' DATA')).glob('*.CSV'))));h=g['hist'];density,x,q=reconstruct(g)
  for col,ax in enumerate(axs[row]):
   ax.set_facecolor('#071522');ax.tick_params(colors='white')
   if col<2:
    z=h if col==0 else density
    vals=z[z>0];norm=LogNorm(vmin=1,vmax=np.percentile(vals,99.5),clip=True)
    rgba=plt.colormaps['turbo'](norm(z));rgba[...,3]=1-np.exp(-z/1.5)
    extent=(g['xe'][0]*1e9,g['xe'][-1]*1e9,g['ye'][0],g['ye'][-1]) if col==0 else (0,2,g['ye'][0],g['ye'][-1])
    ax.imshow(rgba,origin='lower',aspect='auto',extent=extent,interpolation='bicubic')
   else:
    for j in range(20,len(q)-20,14):ax.plot(x*1e9,q[j],lw=.5,color=plt.colormaps['turbo'](j/len(q)),alpha=.8,antialiased=True)
   ax.set_xlim(0,2);ax.set_ylim(-.27,.42);ax.set_title(n.upper()+' '+['native','transport densitate','cuantile'][col],color='white')
 fig.tight_layout();fig.savefig('teste/rezultate/redare_fluida/transport.png',dpi=140)
if __name__=='__main__':main()
