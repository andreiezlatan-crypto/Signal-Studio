from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from signalstudio.analysis_core import load_signal,fold_points
from signalstudio.eye_trace_display import build_folded_trace_display
from signalstudio.eye_tone import density_rgba,SCOPE_PALETTE

def main():
 root=Path.home()/'Desktop/pcie';fig,axs=plt.subplots(2,3,figsize=(19,9),facecolor='#080808')
 for row,n in enumerate(('rx','tx')):
  cache=Path('teste/rezultate/contrast_eye')/(n+'_trace.npz')
  if cache.exists():
   with np.load(cache) as a:h=a['hist'];ye=a['ye']
  else:
   suffix='00000' if n=='rx' else '00001'
   d=load_signal(root/n/f'C1--Trace--00000.XMLper--{suffix}.txt',kind='waveform');c=load_signal(root/n/f'C2--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
   phase,v,_=fold_points(d,125e-12,c,80);g=build_folded_trace_display(phase,v,ui=125e-12);h=g['hist'];ye=g['ye'];np.savez_compressed(cache,hist=h,ye=ye)
  positive=h[h>0];reference=np.percentile(positive,99.5);r=h/reference;knee=.006
  base=(np.log1p(8*np.minimum(r,1))/np.log(9)*(.25+.75*r/(r+knee)))**.7
  fine=gaussian_filter(h,(.65,.65));broad=gaussian_filter(h,(max(2,h.shape[0]*.025),max(2,h.shape[1]*.008)))
  detail=np.clip((fine-broad)/(broad+reference*.03),-1,1)*r/(r+.005)
  for col,ax in enumerate(axs[row]):
   strength=(0,.25,.5)[col];value=np.clip(base+strength*detail,0,1)
   rgba=plt.colormaps[SCOPE_PALETTE](value);rgba[...,3]=np.clip(h/(positive.min()*.25),0,1)
   ax.imshow(rgba,origin='lower',aspect='auto',extent=(0,125,ye[0],ye[-1]),interpolation='bilinear');ax.set_facecolor('#080808');ax.tick_params(colors='white');ax.set_title(n.upper()+f' / contrast local {strength}',color='white');ax.set_xlabel('ps (UI 125 ps, ipoteza)',color='white')
 fig.tight_layout();fig.savefig('teste/rezultate/contrast_eye/comparatie_local.png',dpi=150)
if __name__=='__main__':main()
