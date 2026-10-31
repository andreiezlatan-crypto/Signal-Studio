from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import LogNorm
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from signalstudio.eye_publication import PublicationEyeImage

def main():
 root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe'
 fig,axs=plt.subplots(2,4,figsize=(23,10),facecolor='#071522')
 for row,n in enumerate(('rx','tx')):
  d=load_signal(next((root/'Lecroy/PCIe'/n/(n.upper()+' DATA')).glob('*.CSV')));g=native_grid(d);h=g['hist']
  for col,ax in enumerate(axs[row]):
   sy,sx=(0,0) if col==0 else (3,.5) if col==1 else (6,.7)
   shown=gaussian_filter(h,(sy,sx),mode='nearest') if col<3 else np.expm1(gaussian_filter(np.log1p(h),(6,.7),mode='nearest'))
   pos=shown[h>0];norm=LogNorm(vmin=1,vmax=np.percentile(pos,99.5),clip=True)
   def mapper(density,norm=norm):
    rgba=plt.colormaps['turbo'](norm(density)).astype(np.float32)
    rgba[...,3]=(1-np.exp(-density/2))**1.6
    return rgba
   PublicationEyeImage(ax,shown,extent=(g['xe'][0]*1e9,g['xe'][-1]*1e9,g['ye'][0],g['ye'][-1]),mapper=mapper,cmap='turbo',norm=norm)
   ax.set_facecolor('#071522');ax.tick_params(colors='white');ax.set_xlim(0,2);ax.set_ylim(-.27,.42)
   ax.set_title(n.upper()+' '+['native','densitate usoara','densitate continua','log-densitate continua'][col],color='white')
 fig.tight_layout();fig.savefig('teste/rezultate/redare_fluida/comparatie_metode.png',dpi=140)
if __name__=='__main__':main()
