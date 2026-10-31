from pathlib import Path
from dataclasses import replace
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import Normalize
from signalstudio.analysis_core import load_signal,external_clock_reference,fold_points
from signalstudio.eye_trace_display import build_folded_trace_display
from signalstudio.eye_directions import falling_segments,transition_segments
from signalstudio.eye_publication import PublicationEyeImage
from signalstudio.eye_tone import density_rgba,SCOPE_PALETTE

def main():
 root=Path.home()/'Desktop/pcie/rx';out=Path('teste/rezultate/tranzitii_rx');out.mkdir(parents=True,exist_ok=True)
 d=load_signal(root/'C1--Trace--00000.XMLper--00000.txt',kind='waveform');c=load_signal(root/'C2--Trace--00000.XMLper--00000.txt',kind='waveform')
 config=dict(natural_frequency_hz=1.5e6,damping=.707);edges,_=external_clock_reference(c,None,.1,config)
 keep=(d.t>=edges[0])&(d.t<edges[-1]);t=d.t[keep]
 phase,v,_=fold_points(d,125e-12,c,80,None,.1,config)
 mask,info=falling_segments(t,v,125e-12)
 full=build_folded_trace_display(phase,v,ui=125e-12,source_times=t)
 fall=build_folded_trace_display(phase,v,ui=125e-12,source_times=t,segment_mask=mask)
 np.testing.assert_array_less(fall['hist'],full['hist']+1e-3)
 rising_mask,_=transition_segments(t,v,125e-12,'rising')
 rise=build_folded_trace_display(phase,v,ui=125e-12,source_times=t,segment_mask=rising_mask)
 settings=dict(floor=.02,gamma=.7,exposure=1,preserve=True)
 fig,axs=plt.subplots(1,3,figsize=(20,6),facecolor='#080808')
 for i,ax in enumerate(axs):
  for g,colour in ([(full,None)] if i==0 else [(rise,None)] if i==1 else [(fall,None)]):
   h=g['hist'];p=h[h>0];ref=float(np.percentile(p,99.5));minimum=float(p.min())
   mapper=lambda h,ref=ref,m=minimum,col=colour:density_rgba(h,ref,settings,cmap=SCOPE_PALETTE,color=col,minimum_density=m)
   PublicationEyeImage(ax,h,extent=(0,125,g['ye'][0]*1e3,g['ye'][-1]*1e3),mapper=mapper,cmap=SCOPE_PALETTE,norm=Normalize(0,1),zorder=5 if colour else 1)
  ax.set_facecolor('#080808');ax.tick_params(colors='white');ax.set_xlabel('Timp (ps)',color='white');ax.set_ylabel('Tensiune (mV)',color='white');ax.set_title(['RX — toate trasele','RX — doar 0→1 (afisare)','RX — doar 1→0 (afisare)'][i],color='white')
 fig.suptitle('Gen3, C2 extern + PLL custom. Fara realinierea fronturilor si fara stergerea datelor.',color='white')
 fig.text(.5,.015,'Selectie vizuala, fara mutarea fronturilor. Expunere relativa fiecarei vederi; masuratorile raman pe intregul semnal.',ha='center',color='#cbd4df')
 fig.tight_layout(rect=(0,.04,1,.95));fig.savefig(out/'RX_tranzitie_1_la_0.png',dpi=155)
 (out/'analiza.json').write_text(json.dumps(info,indent=2)+'\n');print(info)
if __name__=='__main__':main()
