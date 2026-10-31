"""Compare explicit isodensity lines with filled density: never BER contours."""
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
fig,axes=plt.subplots(2,3,figsize=(19,10),facecolor='#071522')
for row,n in enumerate(('rx','tx')):
 d=load_signal(next((root/n/(n.upper()+' DATA')).glob('*.CSV')));g=native_grid(d);raw=g['hist']
 for col,ax in enumerate(axes[row]):
  if col==0:
   clean=clarity_grid(g,85,1,'Fundal adaptiv',40);clean['publication_quality']=True
   draw_eye(ax,raw,g['xe'],g['ye'],display_grid=clean,xscale=1e-9,width=1)
  else:
   h=gaussian_filter(raw,(6 if col==1 else 9,.7 if col==1 else 1.0))
   xs=(g['xe'][:-1]+g['xe'][1:])*.5
   keep=(xs>=-.2e-9)&(xs<=2.2e-9);h=h[:,keep];xs=xs[keep]
   h=zoom(h,(1.5,10),order=3,grid_mode=False)
   x=np.linspace(xs[0],xs[-1],h.shape[1])*1e9;y=np.linspace((g['ye'][0]+g['ye'][1])*.5,(g['ye'][-2]+g['ye'][-1])*.5,h.shape[0])
   ref=np.percentile(h[h>0],99.5)
   levels=np.linspace(.2 if col==1 else .35,.98,26)*ref
   ax.contour(x,y,h,levels=levels,cmap='turbo',linewidths=.65,antialiased=True)
  ax.set_facecolor('#071522');ax.tick_params(colors='white');ax.set_xlim(0,2);ax.set_ylim(-.27,.42)
  ax.set_title(n.upper()+' '+['adaptiv anterior','izodensitate 20-98%','izodensitate 35-98%'][col],color='white')
fig.tight_layout();fig.savefig('teste/rezultate/claritate_eye/rx_contours_exploration.png',dpi=150)
