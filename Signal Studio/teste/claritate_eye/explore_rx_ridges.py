"""Compare sharp, structure-based filters without broad density smoothing."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from signalstudio.plot_rendering import draw_eye

def ridges(raw):
 z=2*np.sqrt(raw+.375);out=np.zeros_like(raw)
 for sy,sx in ((.7,.45),(1.2,.55),(2.,.7)):
  xx=gaussian_filter(z,(sy,sx),order=(0,2))*sx*sx
  yy=gaussian_filter(z,(sy,sx),order=(2,0))*sy*sy
  xy=gaussian_filter(z,(sy,sx),order=(1,1))*sx*sy
  d=np.sqrt((xx-yy)**2+4*xy**2)
  a=(xx+yy-d)/2;b=(xx+yy+d)/2
  largest=np.where(np.abs(a)>np.abs(b),a,b);small=np.where(np.abs(a)>np.abs(b),b,a)
  ratio=np.abs(small)/(np.abs(largest)+1e-8)
  response=np.maximum(-largest,0)*np.exp(-ratio**2/(2*.45**2))
  out=np.maximum(out,response)
 ref=np.percentile(out[out>0],99.5)
 return raw*np.clip(out/(ref*.45),0,1)**1.5
root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'
fig,axes=plt.subplots(2,4,figsize=(23,10),facecolor='#101722')
for row,n in enumerate(('rx','tx')):
 d=load_signal(next((root/n/(n.upper()+' DATA')).glob('*.CSV')));g=native_grid(d);raw=g['hist']
 for col,ax in enumerate(axes[row]):
  if col==0:h=raw
  elif col==1:h=ridges(raw)
  else:
   local=gaussian_filter(raw,(.4,.25))
   vals=local[local>0];floor=np.percentile(vals,50)
   if col==2:h=np.maximum(local-floor,0)
   else:h=np.maximum(local-floor-1.5*np.sqrt(floor),0)
  clean=dict(g,hist=h,visual_clarity=True,clean_contour=True,publication_quality=True)
  draw_eye(ax,raw,g['xe'],g['ye'],display_grid=clean,xscale=1e-9,width=1.25)
  ax.set_facecolor('#101722');ax.tick_params(colors='white');ax.set_xlim(0,2);ax.set_ylim(-.27,.42)
  ax.set_title(n.upper()+' '+['original','coerenta Hessian','prag median','prag semnificatie'][col],color='white')
fig.tight_layout();fig.savefig('teste/rezultate/claritate_eye/rx_ridges_exploration.png',dpi=125)
