import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from signalstudio.eye_tone import SCOPE_PALETTE

def main():
 fig,axs=plt.subplots(2,4,figsize=(23,9),facecolor='#080808')
 for row,n in enumerate(('rx','tx')):
  with np.load('teste/rezultate/contrast_eye/'+n+'_trace.npz') as a:h=a['hist'];ye=a['ye']
  reference=np.percentile(h[h>0],99.5);r=h/reference;knee=.006
  rowref=np.percentile(h,99,axis=1)[:,None]
  local=np.minimum(h/np.maximum(rowref,reference*.04),1)
  background=np.percentile(h,25,axis=1)[:,None]
  residual=np.clip((h-background*.8)/np.maximum(rowref-background*.8,reference*.04),0,1)
  for col,ax in enumerate(axs[row]):
   rr=(r,.35*r+.65*local,.1*r+.9*local,.15*r+.85*residual)[col]
   val=(np.log1p(8*np.minimum(rr,1))/np.log(9)*(.25+.75*rr/(rr+knee)))**.7
   rgba=plt.colormaps[SCOPE_PALETTE](val);rgba[...,3]=np.clip(h/(h[h>0].min()*.25),0,1)
   ax.imshow(rgba,origin='lower',aspect='auto',extent=(0,125,ye[0],ye[-1]),interpolation='bilinear');ax.set_facecolor('#080808');ax.tick_params(colors='white');ax.set_title(n.upper()+[' / global',' / pe tensiune 65%',' / pe tensiune 90%',' / contrast pe tensiune'][col],color='white');ax.set_xlabel('ps (UI 125 ps, ipoteza)',color='white')
 fig.tight_layout();fig.savefig('teste/rezultate/contrast_eye/conditional.png',dpi=145)
if __name__=='__main__':main()
