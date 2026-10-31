"""Evaluate adaptive histogram thresholds on real RX/TX, no source changes."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,gaussian_filter1d
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from signalstudio.eye_clarity import clarity_grid
from signalstudio.plot_rendering import draw_eye

def threshold(vals):
 vals=vals[vals>vals.max()*.03]
 if len(vals)<2:return 0.
 hist,edges=np.histogram(vals,bins=64)
 centres=(edges[:-1]+edges[1:])/2;p=hist/hist.sum();w=np.cumsum(p);m=np.cumsum(p*centres)
 score=np.divide((m[-1]*w-m)**2,w*(1-w),out=np.zeros_like(w),where=(w*(1-w))>1e-8)
 return centres[np.argmax(score)]
root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'
fig,axes=plt.subplots(2,4,figsize=(22,10),facecolor='#101722')
for row,n in enumerate(('rx','tx')):
 d=load_signal(next((root/n/(n.upper()+' DATA')).glob('*.CSV')));g=native_grid(d);raw=g['hist']
 local=gaussian_filter(raw,(5.5,.7),mode='nearest')
 floors=gaussian_filter1d(np.array([threshold(col) for col in local.T]),2)
 print(n,'floors',np.percentile(floors,[10,50,90]))
 for col,ax in enumerate(axes[row]):
  if col==0:clean=clarity_grid(g,85,1,'Densitate filtrata',25)
  else:
   h=np.maximum(local-floors[None,:]*[0,.6,.8,1.0][col],0)
   clean=dict(g,hist=h.astype(np.float32),visual_clarity=True,clean_contour=True)
  clean['publication_quality']=True
  draw_eye(ax,raw,g['xe'],g['ye'],display_grid=clean,xscale=1e-9,width=1.0,log=col==0)
  ax.set_facecolor('#101722');ax.tick_params(colors='white');ax.set_xlim(0,2);ax.set_ylim(-.27,.42)
  ax.set_title(n.upper()+' '+['anterior','adaptiv 60%','adaptiv 80%','adaptiv 100%'][col],color='white')
fig.tight_layout();fig.savefig('teste/rezultate/claritate_eye/rx_adaptive_exploration.png',dpi=125)
