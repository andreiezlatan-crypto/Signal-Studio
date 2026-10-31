from pathlib import Path
import numpy as np
from scipy.ndimage import binary_propagation
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import LogNorm
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from .explore_mixture import classify

def main():
 root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'
 fig,axes=plt.subplots(2,4,figsize=(23,10),facecolor='#071522')
 for row,n in enumerate(('rx','tx')):
  d=load_signal(next((root/n/(n.upper()+' DATA')).glob('*.CSV')));g=native_grid(d);h=g['hist'];p=classify(h)
  vals=h[h>0];norm=LogNorm(vmin=max(1,np.percentile(vals,5)),vmax=np.percentile(vals,95),clip=True)
  for col,ax in enumerate(axes[row]):
   rgba=plt.colormaps['turbo'](norm(h));rgba[...,3]=(h>0)
   if col==1:rgba[...,3]*=np.clip((p-.2)/.1,0,1)
   if col>1:
    low=.15 if col==2 else .25
    keep=binary_propagation((p>.6)&(h>0),mask=(p>low)&(h>0),structure=np.ones((3,3)))
    rgba[...,3]*=keep
   ax.imshow(rgba,origin='lower',aspect='auto',extent=(g['xe'][0]*1e9,g['xe'][-1]*1e9,g['ye'][0],g['ye'][-1]),interpolation='bicubic')
   ax.set_facecolor('#071522');ax.tick_params(colors='white');ax.set_xlim(0,2);ax.set_ylim(-.27,.42)
   ax.set_title(n.upper()+' '+['original','P .20-.30','histerezis .15-.60','histerezis .25-.60'][col],color='white')
 fig.tight_layout();fig.savefig('teste/rezultate/clasificare_eye/hysteresis_exploration.png',dpi=130)
if __name__=='__main__':main()
