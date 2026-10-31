from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import Normalize
from signalstudio.analysis_core import load_signal,crossings,clock_crossings,fold_points
from signalstudio.eye_trace_display import build_folded_trace_display
from signalstudio.eye_publication import PublicationEyeImage
from signalstudio.eye_tone import density_rgba,SCOPE_PALETTE

def main():
 root=Path.home()/'Desktop/pcie';out=Path('teste/rezultate/clock_extern');fig,axs=plt.subplots(2,2,figsize=(16,9),facecolor='#080808');report={}
 for row,n in enumerate(('rx','tx')):
  suffix='00000' if n=='rx' else '00001'
  d=load_signal(root/n/f'C1--Trace--00000.XMLper--{suffix}.txt',kind='waveform');c=load_signal(root/n/f'C2--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
  before=(d.t.copy(),d.v.copy(),c.t.copy(),c.v.copy());level=float(np.percentile(c.v,[5,95]).mean())
  report[n]={}
  for col,fraction in enumerate((0,.1)):
   edges=clock_crossings(c.t,c.v,level,fraction);interval=np.diff(edges)
   report[n][str(fraction)]=dict(edges=len(edges),short_intervals_below_8ns=int((interval<8e-9).sum()),median_period_ns=float(np.median(interval)*1e9),min_period_ns=float(interval.min()*1e9),period_rms_ps=float(interval.std()*1e12))
   if col:
    raw=crossings(c.t,c.v,level);assert all(x in raw for x in edges)
    assert not (interval<8e-9).any()
   phase,v,_=fold_points(d,125e-12,c,80,None,fraction)
   g=build_folded_trace_display(phase,v,ui=125e-12);h=g['hist'];p=h[h>0];ref=float(np.percentile(p,99.5));minimum=float(p.min())
   settings=dict(floor=.02,gamma=.7,exposure=1.,preserve=True)
   mapper=lambda a,ref=ref,m=minimum:density_rgba(a,ref,settings,cmap=SCOPE_PALETTE,minimum_density=m)
   ax=axs[row,col];PublicationEyeImage(ax,h,extent=(0,125,g['ye'][0],g['ye'][-1]),mapper=mapper,cmap=SCOPE_PALETTE,norm=Normalize(0,1))
   ax.set_facecolor('#080808');ax.tick_params(colors='white');ax.set_title(n.upper()+[' / C2: detector vechi',' / C2: fronturi confirmate 10%'][col],color='white');ax.set_xlabel('ps (UI 125 ps / 80 UI pe clock: ipoteza)',color='white');ax.set_ylabel('V',color='white')
  for a,b in zip(before,(d.t,d.v,c.t,c.v)):np.testing.assert_array_equal(a,b)
 fig.suptitle('Clock extern pastrat. Corectia detectorului nu garanteaza deschiderea ochiului.',color='white')
 fig.tight_layout();fig.savefig(out/'fronturi_confirmate_rx_tx.png',dpi=150)
 (out/'verificare_histerezis.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
