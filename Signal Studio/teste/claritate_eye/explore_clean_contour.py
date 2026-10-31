"""Compare display filters on a zoom matching the supplied screenshot."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, zoom
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from signalstudio.eye_clarity import clarity_grid
from signalstudio.plot_rendering import draw_eye

root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'
fig,axs=plt.subplots(2,3,figsize=(18,9),facecolor='#101722')
for row,name in enumerate(('rx','tx')):
 d=load_signal(next((root/name/(name.upper()+' DATA')).glob('*.CSV')));g=native_grid(d)
 for col in range(3):
  ax=axs[row,col];ax.set_facecolor('#101722');ax.tick_params(colors='white')
  if col==0:clean=clarity_grid(g,100,2)
  else:
   raw=g['hist'];shown=gaussian_filter(raw,(6 if col==1 else 10,.65 if col==1 else 1.),mode='nearest')
   ref=gaussian_filter(np.percentile(shown,99,axis=0),2.)[None,:]
   floor=ref*(.16 if col==1 else .28)
   shown=np.maximum(shown-floor,0)
   shown=gaussian_filter(shown,(.5,.3),mode='nearest')
   up=zoom(shown,2,order=1,grid_mode=True,mode='nearest')
   clean=dict(hist=up,xe=g['xe'],ye=g['ye'])
  draw_eye(ax,g['hist'],g['xe'],g['ye'],xscale=1e-9,style='Persistenta luminoasa',display_grid=clean,width=.6 if col==0 else 1.25)
  ax.set_xlim(0,2);ax.set_ylim(-.27,.43);ax.set_title(name.upper()+(' previous / width .6' if col==0 else ' clean '+str(col)),color='white')
fig.tight_layout();fig.savefig('teste/rezultate/claritate_eye/contour_exploration.png',dpi=130)
