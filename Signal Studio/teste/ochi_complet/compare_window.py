from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import Normalize
from signalstudio.analysis_core import load_signal,fold_points
from signalstudio.eye_trace_display import build_folded_trace_display
from signalstudio.eye_publication import PublicationEyeImage
from signalstudio.eye_tone import density_rgba,SCOPE_PALETTE

def main():
 root=Path.home()/'Desktop/pcie/rx'
 d=load_signal(root/'C1--Trace--00000.XMLper--00000.txt',kind='waveform');c=load_signal(root/'C2--Trace--00000.XMLper--00000.txt',kind='waveform')
 p,v,_=fold_points(d,125e-12,c,80,None,.1,dict(natural_frequency_hz=1.5e6,damping=.707))
 g=build_folded_trace_display(p,v,ui=125e-12);h=g['hist'];positive=h[h>0];reference=float(np.percentile(positive,99.5));minimum=float(positive.min())
 fig,axs=plt.subplots(1,2,figsize=(18,6),facecolor='#080808')
 for col,ax in enumerate(axs):
  shown=h if not col else np.tile(h,(1,3));extent=(0,125,g['ye'][0]*1e3,g['ye'][-1]*1e3) if not col else (-125,250,g['ye'][0]*1e3,g['ye'][-1]*1e3)
  mapper=lambda a:density_rgba(a,reference,dict(floor=.02,gamma=.7,exposure=1,preserve=True),cmap=SCOPE_PALETTE,minimum_density=minimum)
  PublicationEyeImage(ax,shown,extent=extent,mapper=mapper,cmap=SCOPE_PALETTE,norm=Normalize(0,1))
  ax.set_facecolor('#080808');ax.tick_params(colors='white');ax.set_ylabel('mV',color='white');ax.set_xlabel('Faza fata de C2 (ps)',color='white')
  ax.set_xlim((0,125) if not col else (-62.5,187.5))
  ax.set_title(['RX / fereastra 1 UI','RX / ochi complet: fereastra 2 UI'][col],color='white')
 fig.suptitle('Aceleasi date, aceleasi culori, acelasi clock extern + PLL custom. Repetare periodica numai in desen.',color='white')
 fig.tight_layout();fig.savefig('teste/rezultate/ochi_complet/RX_1UI_vs_2UI.png',dpi=160)
if __name__=='__main__':main()
