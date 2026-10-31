"""Same capture, clock coverage, colour calibration and axes; PLL only changes."""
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
from signalstudio.eye_publication import PublicationEyeImage
from signalstudio.eye_tone import density_rgba,SCOPE_PALETTE


def main():
 root=Path.home()/'Desktop/pcie';out=Path('teste/rezultate/pll_extern');out.mkdir(parents=True,exist_ok=True)
 pll=dict(natural_frequency_hz=1.5e6,damping=.707)
 fig,axs=plt.subplots(2,2,figsize=(17,10),facecolor='#080808');report={}
 for row,name in enumerate(('rx','tx')):
  suffix='00000' if name=='rx' else '00001'
  d=load_signal(root/name/f'C1--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
  c=load_signal(root/name/f'C2--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
  originals=(d.t.copy(),d.v.copy(),c.t.copy(),c.v.copy())
  raw,raw_info=external_clock_reference(c,None,.1,None)
  recovered,pll_info=external_clock_reference(c,None,.1,pll)
  lo=max(raw[0],recovered[0]);hi=min(raw[-1],recovered[-1])
  keep=(d.t>=lo)&(d.t<hi)
  shared=replace(d,t=d.t[keep],v=d.v[keep],w=d.w[keep])
  grids=[]
  for config in (None,pll):
   phase,v,_=fold_points(shared,125e-12,c,80,None,.1,config)
   np.testing.assert_array_equal(v,shared.v)
   grids.append(build_folded_trace_display(phase,v,ui=125e-12))
  h0=grids[0]['hist'];positive=h0[h0>0]
  reference=float(np.percentile(positive,99.5));minimum=float(positive.min())
  settings=dict(floor=.02,gamma=.7,exposure=1.,preserve=True)
  for col,(ax,g) in enumerate(zip(axs[row],grids)):
   mapper=lambda h,ref=reference,m=minimum: density_rgba(h,ref,settings,cmap=SCOPE_PALETTE,minimum_density=m)
   PublicationEyeImage(ax,g['hist'],extent=(0,125,g['ye'][0]*1e3,g['ye'][-1]*1e3),mapper=mapper,cmap=SCOPE_PALETTE,norm=Normalize(0,1))
   ax.set_facecolor('#080808');ax.tick_params(colors='white');ax.set_ylabel('Tensiune (mV)',color='white');ax.set_xlabel('Timp (ps)',color='white')
   ax.set_title(name.upper()+(' — C2 extern, fara PLL' if not col else ' — C2 extern + PLL Type II\nfn = 1,5 MHz; zeta = 0,707'),color='white',fontsize=14)
   ax.set_xlim(0,125);ax.set_ylim(grids[0]['ye'][0]*1e3,grids[0]['ye'][-1]*1e3)
  for before,after in zip(originals,(d.t,d.v,c.t,c.v)):np.testing.assert_array_equal(before,after)
  report[name]=dict(common_data_samples=int(keep.sum()),full_source_samples=len(d.t),common_start_s=float(lo),common_stop_s=float(hi),
     ui_ps=125,ui_per_clock=80,hysteresis_percent=10,colour_reference_shared=reference,
     raw_clock=raw_info,external_pll=pll_info,scope='Only external C2 recovery model changes; same voltage samples and exposure. Custom PLL, no instrument equivalence claimed.')
 fig.suptitle('PCIe Gen3 — comparatie pe aceleasi date, aceleasi culori si aceleasi scari',color='white',fontsize=17,y=.985)
 fig.text(.5,.012,'Clock extern C2 in ambele variante. PLL custom; parametrii osciloscopului nu sunt confirmati. Pornirea buclei este inclusa.',ha='center',color='#cbd4df',fontsize=11)
 fig.tight_layout(rect=(0,.035,1,.95));fig.savefig(out/'comparatie_fara_PLL_vs_PLL_extern_RX_TX.png',dpi=160)
 (out/'comparatie_verificare.json').write_text(json.dumps(report,indent=2)+'\n')
 print('Comparison saved: identical source samples, clock coverage, colours and axes; sources unchanged.')
if __name__=='__main__':main()
