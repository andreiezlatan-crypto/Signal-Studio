from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import LogNorm
from signalstudio.analysis_core import load_signal,fold_points
from signalstudio.eye_trace_display import build_trace_display

def main():
 root=Path.home()/'Desktop/pcie'
 fig,axs=plt.subplots(1,2,figsize=(15,5),facecolor='#080808')
 for ax,n in zip(axs,('rx','tx')):
  suffix='00000' if n=='rx' else '00001'
  d=load_signal(root/n/f'C1--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
  c=load_signal(root/n/f'C2--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
  ui=125e-12
  p,v,w=fold_points(d,ui,c,80)
  delta=np.remainder(np.diff(p),ui);t=np.r_[p[0],p[0]+np.cumsum(delta)]
  g=build_trace_display(t,v,ui_ps=125,window_uis=1,origin_ps=0,time_min_ps=0,eye_center_ps=62.5,width=2048,height=768)
  h=g['hist'];pos=h[h>0];rgba=plt.colormaps['turbo'](LogNorm(vmin=max(pos.min(),pos.max()*1e-5),vmax=np.percentile(pos,99.5),clip=True)(h));rgba[...,3]=np.clip(h/(pos.max()*.001),0,1)
  ax.set_facecolor('#080808');ax.imshow(rgba,origin='lower',aspect='auto',extent=(0,125,g['ye'][0],g['ye'][-1]),interpolation='bilinear');ax.tick_params(colors='white');ax.set_title(n.upper()+' C1 / clock C2, UI 125 ps (ipoteza)',color='white');ax.set_xlabel('ps',color='white')
 fig.tight_layout();fig.savefig('teste/rezultate/trase_waveform/ochi_cronologic_ipoteza.png',dpi=170)
if __name__=='__main__':main()
