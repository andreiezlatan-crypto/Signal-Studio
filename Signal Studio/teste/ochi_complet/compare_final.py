from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import Normalize
from signalstudio.analysis_core import load_signal,external_clock_reference,fold_points
from signalstudio.eye_trace_display import build_folded_trace_display
from signalstudio.eye_persistence import persistence_segments
from signalstudio.eye_publication import PublicationEyeImage
from signalstudio.eye_tone import density_rgba,SCOPE_PALETTE

def main():
 root=Path.home()/'Desktop/pcie/rx'
 d=load_signal(root/'C1--Trace--00000.XMLper--00000.txt',kind='waveform');c=load_signal(root/'C2--Trace--00000.XMLper--00000.txt',kind='waveform')
 config=dict(natural_frequency_hz=1.5e6,damping=.707);edges,_=external_clock_reference(c,None,.1,config)
 times=d.t[(d.t>=edges[0])&(d.t<edges[-1])]
 phase,v,_=fold_points(d,125e-12,c,80,None,.1,config)
 mask,info=persistence_segments(times,256,50)
 grids=[build_folded_trace_display(phase,v,ui=125e-12,source_times=times,segment_mask=m) for m in (None,mask)]
 fig,axs=plt.subplots(1,2,figsize=(17,6),facecolor='#080808')
 for col,(ax,g) in enumerate(zip(axs,grids)):
  h=g['hist'];p=h[h>0];ref=float(np.percentile(p,99.5));minimum=float(p.min())
  mapper=lambda a,r=ref,m=minimum:density_rgba(a,r,dict(floor=.02,gamma=.7,exposure=1,preserve=True),cmap=SCOPE_PALETTE,minimum_density=m)
  PublicationEyeImage(ax,h,extent=(0,125,g['ye'][0]*1e3,g['ye'][-1]*1e3),mapper=mapper,cmap=SCOPE_PALETTE,norm=Normalize(0,1))
  ax.set_facecolor('#080808');ax.tick_params(colors='white');ax.set_xlabel('Faza fata de C2 (ps)',color='white');ax.set_ylabel('Tensiune (mV)',color='white')
  ax.set_title(['RX / intreaga captura (~5 us)','RX / ochi complet, interval central 256 ns'][col],color='white');ax.set_xlim(0,125);ax.set_ylim(grids[0]['ye'][0]*1e3,grids[0]['ye'][-1]*1e3)
 fig.suptitle('Ambele tranzitii impreuna. Acelasi clock extern + PLL custom; fara realinierea fronturilor.',color='white',fontsize=15)
 fig.text(.5,.015,'Dreapta: fereastra temporala fixa, nu intreaga achizitie. Expunere relativa vederii; masuratorile programului raman pe captura intreaga.',ha='center',color='#d3d9e6',fontsize=10)
 fig.tight_layout(rect=(0,.04,1,.94));fig.savefig('teste/rezultate/ochi_complet/RX_ochi_complet_comparatie.png',dpi=160)
 print(info)
if __name__=='__main__':main()
