"""Diagnostic of external C2 edge conditioning, NOT a validated PLL."""
from pathlib import Path
import json
import numpy as np
from scipy.ndimage import gaussian_filter1d
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import Normalize
from signalstudio.analysis_core import load_signal,crossings
from signalstudio.eye_trace_display import build_folded_trace_display
from signalstudio.eye_publication import PublicationEyeImage
from signalstudio.eye_tone import density_rgba,SCOPE_PALETTE

def external_phase(t,edges,ui,ratio=80,sigma_cycles=0):
 edges=np.asarray(edges,dtype=float)
 if len(edges)<3 or np.any(np.diff(edges)<=0):raise ValueError('Fronturi externe insuficiente sau neordonate.')
 if sigma_cycles:
  x=np.arange(len(edges),dtype=float);slope,intercept=np.polyfit(x,edges-edges[0],1)
  trend=edges[0]+intercept+slope*x
  edges=trend+gaussian_filter1d(edges-trend,sigma_cycles,mode='nearest')
 keep=(t>=edges[0])&(t<edges[-1])
 cycles=np.interp(t[keep],edges,np.arange(len(edges),dtype=float))
 return np.remainder(cycles*ratio,1)*ui,keep

def main():
 root=Path.home()/'Desktop/pcie';out=Path('teste/rezultate/clock_extern');out.mkdir(parents=True,exist_ok=True)
 fig,axs=plt.subplots(2,3,figsize=(20,9),facecolor='#080808');report={}
 for row,n in enumerate(('rx','tx')):
  suffix='00000' if n=='rx' else '00001'
  d=load_signal(root/n/f'C1--Trace--00000.XMLper--{suffix}.txt',kind='waveform');c=load_signal(root/n/f'C2--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
  edges=crossings(c.t,c.v,float(np.percentile(c.v,[5,95]).mean()))
  x=np.arange(len(edges),dtype=float);a,b=np.polyfit(x,edges-edges[0],1);residual=edges-(edges[0]+b+a*x)
  report[n]=dict(clock_MHz=1e-6/a,period_ps_median=float(np.median(np.diff(edges))*1e12),
    period_jitter_rms_ps=float(np.std(np.diff(edges))*1e12),reference='external C2 only; no timing derived from C1',ui_ps_assumed=125,ratio_assumed=80,
    warning='Gaussian conditioning of C2 edge residuals is a diagnostic, not a validated PLL or exact scope setup.')
  for col,sigma in enumerate((0,2,8)):
   phase,keep=external_phase(d.t,edges,125e-12,80,sigma)
   g=build_folded_trace_display(phase,d.v[keep],ui=125e-12);h=g['hist'];positive=h[h>0];ref=float(np.percentile(positive,99.5));minimum=float(positive.min())
   settings=dict(floor=.02,gamma=.7,exposure=1.,preserve=True)
   mapper=lambda a,ref=ref,m=minimum:density_rgba(a,ref,settings,cmap=SCOPE_PALETTE,minimum_density=m)
   ax=axs[row,col];PublicationEyeImage(ax,h,extent=(0,125,g['ye'][0],g['ye'][-1]),mapper=mapper,cmap=SCOPE_PALETTE,norm=Normalize(0,1))
   ax.set_facecolor('#080808');ax.tick_params(colors='white');ax.set_xlabel('ps (UI 125 ps / 80 UI pe clock: ipoteza)',color='white');ax.set_ylabel('V',color='white')
   ax.set_title(n.upper()+(' / fronturi C2 brute' if not sigma else f' / C2 conditionat, sigma {sigma} perioade'),color='white')
 fig.suptitle('Numai clock extern C2; conditionarea fronturilor este un diagnostic, nu PLL validat.',color='white')
 fig.tight_layout();fig.savefig(out/'comparatie_clock_extern.png',dpi=150)
 (out/'diagnostic_extern.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
