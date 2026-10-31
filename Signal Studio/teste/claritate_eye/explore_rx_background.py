"""Compare RX background separation on the supplied PCIe populations."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,grey_opening
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from signalstudio.eye_clarity import clarity_grid
from signalstudio.plot_rendering import draw_eye

root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'
fig,axes=plt.subplots(2,4,figsize=(22,10),facecolor='#101722')
for row,n in enumerate(('rx','tx')):
 d=load_signal(next((root/n/(n.upper()+' DATA')).glob('*.CSV')));g=native_grid(d);raw=g['hist']
 for col,ax in enumerate(axes[row]):
  if col<2:
   clean=clarity_grid(g,85,1,'Densitate filtrata' if col==0 else 'Contur curat',25)
  else:
   local=gaussian_filter(raw,(4.5,.65),mode='nearest')
   if col==2:base=grey_opening(local,size=(151,1),mode='nearest')
   else:
    base=np.zeros_like(local)
    for i in range(local.shape[1]):
     vals=local[:,i];active=vals[vals>.03*vals.max()]
     if len(active):base[:,i]=np.percentile(active,50)
    base=gaussian_filter(base,(0,2),mode='nearest')
   h=np.maximum(local-base*.95,0)
   clean=dict(g,hist=h,visual_clarity=True,clean_contour=True)
  clean['publication_quality']=True
  draw_eye(ax,raw,g['xe'],g['ye'],display_grid=clean,xscale=1e-9,width=.8)
  ax.set_facecolor('#101722');ax.tick_params(colors='white');ax.set_xlim(0,2);ax.set_ylim(-.27,.42)
  ax.set_title(n.upper()+' '+['anterior','contur curat','fond local morfologic','fond median coloana'][col],color='white')
fig.tight_layout();fig.savefig('teste/rezultate/claritate_eye/rx_background_exploration.png',dpi=125)
