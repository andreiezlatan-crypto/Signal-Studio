from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from signalstudio.analysis_core import load_signal,fold_points
from signalstudio.eye_trace_display import build_folded_trace_display
from signalstudio.plot_rendering import draw_eye

def main():
 root=Path.home()/'Desktop/pcie';fig,axs=plt.subplots(2,3,figsize=(19,9),facecolor='#080808')
 for row,n in enumerate(('rx','tx')):
  suffix='00000' if n=='rx' else '00001'
  d=load_signal(root/n/f'C1--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
  c=load_signal(root/n/f'C2--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
  phase,v,_=fold_points(d,125e-12,c,80)
  g=build_folded_trace_display(phase,v,ui=125e-12)
  for col,ax in enumerate(axs[row]):
   grid=dict(g,publication_quality=True)
   if col:grid['tone_settings']=dict(floor=.02,gamma=.7,exposure=1.,preserve=col==2)
   draw_eye(ax,g['hist'],g['xe'],g['ye'],xscale=1e-12,style='Densitate continua',display_grid=grid)
   ax.set_facecolor('#080808');ax.tick_params(colors='white');ax.set_title(n.upper()+[' — original',' — prag vechi (pierde tranzitii)',' — tranzitii slabe pastrate'][col],color='white');ax.set_xlabel('ps (UI 125 ps, ipoteza)',color='white');ax.set_ylabel('V',color='white')
 fig.tight_layout();fig.savefig('teste/rezultate/intensitate_eye/tranzitii_pastrate_rx_tx.png',dpi=160)
if __name__=='__main__':main()
