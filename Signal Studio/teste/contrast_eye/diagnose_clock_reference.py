"""Diagnostic only: demonstrate dependence on timing reference.

This local circular phase tracker is NOT a validated or standards CDR/PLL.
It tracks rapid timing variations and may remove real jitter. Never used by
Signal Studio metrology, imports, default rendering or exported Population.
"""
from pathlib import Path
import json
import numpy as np
from scipy.ndimage import gaussian_filter1d
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import Normalize
from signalstudio.analysis_core import load_signal,crossings,fold_points
from signalstudio.eye_trace_display import build_folded_trace_display
from signalstudio.eye_publication import PublicationEyeImage
from signalstudio.eye_tone import density_rgba,SCOPE_PALETTE


def diagnostic_local_phase(t,v,ui):
 level=float(np.percentile(v,[5,95]).mean());edges=crossings(t,v,level,'both')
 step=8*ui;bins=np.linspace(t[0],t[-1],int(np.ceil((t[-1]-t[0])/step))+1)
 z=np.exp(2j*np.pi*np.remainder(edges-t[0],ui)/ui)
 real=np.histogram(edges,bins,weights=z.real)[0];imag=np.histogram(edges,bins,weights=z.imag)[0]
 counts=np.histogram(edges,bins)[0]
 count=gaussian_filter1d(counts.astype(float),2.)
 avg=(gaussian_filter1d(real,2.)+1j*gaussian_filter1d(imag,2.))/np.maximum(count,1e-12)
 valid=(count>=1)&(abs(avg)>=.4)
 if valid.mean()<.9:raise ValueError('Referinta locala insuficient determinata; nu se construieste ochi diagnostic.')
 centers=(bins[:-1]+bins[1:])/2
 angle=np.unwrap(np.angle(avg[valid]));correction=np.interp(t,centers[valid],angle)*ui/(2*np.pi)
 phase=np.remainder(t-t[0]-correction,ui)
 return phase,dict(method='local circular phase tracking; diagnostic only, not validated CDR',
  ui_ps=ui*1e12,tracking_sigma_ns=2*step*1e9,valid_fraction=float(valid.mean()),
  median_local_concentration=float(np.median(abs(avg[valid]))),
  warning='Reference changes timing and can remove real jitter; not a noise filter or compliance measurement.')


def main():
 root=Path.home()/'Desktop/pcie';out=Path('teste/rezultate/contrast_eye');out.mkdir(parents=True,exist_ok=True)
 fig,axs=plt.subplots(2,2,figsize=(16,9),facecolor='#080808');report={}
 for row,n in enumerate(('rx','tx')):
  suffix='00000' if n=='rx' else '00001'
  d=load_signal(root/n/f'C1--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
  c=load_signal(root/n/f'C2--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
  original_t=d.t.copy();original_v=d.v.copy();ui=125e-12
  external,voltage,_=fold_points(d,ui,c,80);local,info=diagnostic_local_phase(d.t,d.v,ui);report[n]=info
  for col,(phase,v) in enumerate(((external,voltage),(local,d.v))):
   g=build_folded_trace_display(phase,v,ui=ui);h=g['hist'];positive=h[h>0]
   ref=float(np.percentile(positive,99.5));minimum=float(positive.min())
   settings=dict(floor=.02,gamma=.7,exposure=1.,preserve=True)
   mapper=lambda a,ref=ref,minimum=minimum: density_rgba(a,ref,settings,cmap=SCOPE_PALETTE,minimum_density=minimum)
   ax=axs[row,col];PublicationEyeImage(ax,h,extent=(0,125,g['ye'][0],g['ye'][-1]),mapper=mapper,cmap=SCOPE_PALETTE,norm=Normalize(0,1))
   ax.set_facecolor('#080808');ax.tick_params(colors='white');ax.set_xlabel('ps (UI 125 ps, ipoteza)',color='white');ax.set_ylabel('V',color='white')
   ax.set_title(n.upper()+[' / clock C2, raport 80:1 (ipoteza)',' / referinta locala din date — DIAGNOSTIC'][col],color='white')
  np.testing.assert_array_equal(d.t,original_t);np.testing.assert_array_equal(d.v,original_v)
 fig.suptitle('Se schimba referinta temporala, nu culorile. Varianta din dreapta poate elimina jitter real.',color='white',fontsize=13)
 fig.tight_layout();fig.savefig(out/'comparatie_referinta_clock.png',dpi=160)
 (out/'diagnostic_clock.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
