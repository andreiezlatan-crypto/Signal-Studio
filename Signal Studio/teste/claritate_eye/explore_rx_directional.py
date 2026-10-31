"""Directional support gating keeps native occupied bins; no intensity blur."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from signalstudio.eye_clarity import clarity_grid
from signalstudio.plot_rendering import draw_eye

def coherent_support(raw):
 rows,cols=raw.shape;support=np.zeros_like(raw)
 for slope in (0,1,2,4,8,12,16,24,32,-1,-2,-4,-8,-12,-16,-24,-32):
  total=np.zeros_like(raw);squares=np.zeros_like(raw)
  for k in (-2,-1,0,1,2):
   dy=k*slope;dx=k
   ya,yb=max(0,-dy),min(rows,rows-dy);xa,xb=max(0,-dx),min(cols,cols-dx)
   total[ya:yb,xa:xb]+=raw[ya+dy:yb+dy,xa+dx:xb+dx]
  support=np.maximum(support,total/5)
 return support
root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'
fig,axes=plt.subplots(2,4,figsize=(23,10),facecolor='#071522')
for row,n in enumerate(('rx','tx')):
 d=load_signal(next((root/n/(n.upper()+' DATA')).glob('*.CSV')));g=native_grid(d);raw=g['hist']
 support=coherent_support(raw)
 for col,ax in enumerate(axes[row]):
  if col==0:clean=clarity_grid(g,85,1,'Fundal adaptiv',40)
  else:
   baselines=[]
   for r,s in zip(raw.T,support.T):
    active=s[r>0];baselines.append(np.percentile(active,[0,40,60,75][col]) if len(active) else 0)
   floor=gaussian_filter1d(np.array(baselines),1.5)
   gate=np.clip((support-floor[None,:])/(floor[None,:]*.35+1e-5),0,1)
   h=raw*(gate>.25)
   clean=dict(g,hist=h,visual_clarity=True,clean_contour=True)
  clean['publication_quality']=True
  draw_eye(ax,raw,g['xe'],g['ye'],display_grid=clean,xscale=1e-9,width=1.0)
  ax.set_facecolor('#071522');ax.tick_params(colors='white');ax.set_xlim(0,2);ax.set_ylim(-.27,.42)
  ax.set_title(n.upper()+' '+['vechi difuz','coerent q40','coerent q60','coerent q75'][col],color='white')
fig.tight_layout();fig.savefig('teste/rezultate/claritate_eye/rx_directional_exploration.png',dpi=140)
