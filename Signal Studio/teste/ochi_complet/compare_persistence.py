from pathlib import Path
from dataclasses import replace
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import Normalize
from signalstudio.analysis_core import load_signal,external_clock_reference,fold_points
from signalstudio.eye_trace_display import build_folded_trace_display
from signalstudio.eye_publication import PublicationEyeImage
from signalstudio.eye_tone import density_rgba,SCOPE_PALETTE

def main():
 root=Path.home()/'Desktop/pcie/rx'
 d=load_signal(root/'C1--Trace--00000.XMLper--00000.txt',kind='waveform');c=load_signal(root/'C2--Trace--00000.XMLper--00000.txt',kind='waveform')
 pll=dict(natural_frequency_hz=1.5e6,damping=.707)
 edges,_=external_clock_reference(c,None,.1,pll)
 center=(edges[0]+edges[-1])/2
 fig,axs=plt.subplots(1,3,figsize=(21,6),facecolor='#080808')
 all_limits=(float(d.v.min()*1e3),float(d.v.max()*1e3))
 for col,ns in enumerate((None,256,64)):
  mask=np.ones(len(d.t),bool) if ns is None else abs(d.t-center)<=ns*.5e-9
  selected=replace(d,t=d.t[mask],v=d.v[mask],w=d.w[mask])
  phase,v,_=fold_points(selected,125e-12,c,80,None,.1,pll)
  g=build_folded_trace_display(phase,v,ui=125e-12);h=g['hist'];positive=h[h>0];reference=float(np.percentile(positive,99.5));minimum=float(positive.min())
  mapper=lambda a,r=reference,m=minimum:density_rgba(a,r,dict(floor=.02,gamma=.7,exposure=1,preserve=True),cmap=SCOPE_PALETTE,minimum_density=m)
  ax=axs[col];PublicationEyeImage(ax,h,extent=(0,125,g['ye'][0]*1e3,g['ye'][-1]*1e3),mapper=mapper,cmap=SCOPE_PALETTE,norm=Normalize(0,1))
  ax.set_xlim(0,125);ax.set_ylim(all_limits);ax.set_facecolor('#080808');ax.tick_params(colors='white');ax.set_xlabel('Faza fata de C2 (ps)',color='white');ax.set_ylabel('mV',color='white')
  ax.set_title('RX / '+('toata captura (~5 us)' if ns is None else f'interval CENTRAL fix {ns} ns'),color='white')
 fig.suptitle('Ambele tranzitii, acelasi C2 + PLL; fereastra centrala predeterminata, fara realiniere. Expunere relativa fiecarei vederi.',color='white')
 fig.tight_layout();fig.savefig('teste/rezultate/ochi_complet/RX_persistenta_comparatie.png',dpi=155)
if __name__=='__main__':main()
