"""Compare previous and refined renderers with identical colours and axes."""
from pathlib import Path
from teste.redare_fluida import reference_splat as old
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import LogNorm
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from signalstudio.eye_continuous import DistributionSampler

def main():
 root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'
 fig,axs=plt.subplots(2,3,figsize=(18,9),facecolor='#071522')
 for row,name in enumerate(('rx','tx')):
  g=native_grid(load_signal(next((root/name/(name.upper()+' DATA')).glob('*.CSV'))));h=g['hist']
  extent=(g['xe'][0]*1e9,g['xe'][-1]*1e9,g['ye'][0],g['ye'][-1])
  norm=LogNorm(vmin=h[h>0].min(),vmax=np.percentile(h[h>0],99.5),clip=True)
  for col,sampler in enumerate((old.DistributionSampler(h),DistributionSampler(h),DistributionSampler(h,1.5))):
   density,ex=sampler(h,extent,(0,2,-.27,.42),(1100,700))
   rgba=plt.colormaps['turbo'](norm(density));rgba[...,3]=np.clip((density/h.max()-1e-6)/.001,0,1)
   ax=axs[row,col];ax.set_facecolor('#071522');ax.tick_params(colors='white')
   ax.imshow(rgba,origin='lower',aspect='auto',extent=ex,interpolation='bilinear')
   ax.set_title(name.upper()+' / '+['Anterior','Nou: finete 0.65','Nou: finete 1.5'][col],color='white');ax.set_xlabel('ns',color='white')
 fig.tight_layout();fig.savefig('teste/rezultate/redare_fluida/rafinare_comparatie.png',dpi=160)
if __name__=='__main__':main()
