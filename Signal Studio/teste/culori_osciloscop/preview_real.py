from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from signalstudio.analysis_core import load_signal,fold_points
from signalstudio.eye_trace_display import build_folded_trace_display
from signalstudio.eye_publication import PublicationEyeImage
from signalstudio.eye_tone import density_rgba,SCOPE_PALETTE
from .reference_fading import density_rgba as previous_rgba
from matplotlib.colors import Normalize

def main():
 root=Path.home()/'Desktop/pcie';fig,axs=plt.subplots(2,2,figsize=(16,9),facecolor='#080808')
 for row,n in enumerate(('rx','tx')):
  suffix='00000' if n=='rx' else '00001'
  d=load_signal(root/n/f'C1--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
  c=load_signal(root/n/f'C2--Trace--00000.XMLper--{suffix}.txt',kind='waveform')
  phase,v,_=fold_points(d,125e-12,c,80);g=build_folded_trace_display(phase,v,ui=125e-12)
  h=g['hist'];positive=h[h>0];reference=np.percentile(positive,99.5);minimum=positive.min()
  for col,ax in enumerate(axs[row]):
   settings=dict(floor=.02,gamma=.7,exposure=1.,preserve=True)
   if col:
    mapper=lambda h,ref=reference,m=minimum: density_rgba(h,ref,settings,cmap=SCOPE_PALETTE,minimum_density=m)
   else:mapper=lambda h,ref=reference: previous_rgba(h,ref,settings,cmap='turbo')
   PublicationEyeImage(ax,h,extent=(0,125,g['ye'][0],g['ye'][-1]),mapper=mapper,cmap=SCOPE_PALETTE if col else 'turbo',norm=Normalize(0,1))
   ax.set_facecolor('#080808');ax.tick_params(colors='white');ax.set_title(n.upper()+[' — anterior: culoare + estompare',' — nou: densitate prin culoare'][col],color='white');ax.set_xlabel('ps (UI 125 ps, ipoteza)',color='white');ax.set_ylabel('V',color='white')
 fig.tight_layout();fig.savefig('teste/rezultate/culori_osciloscop/comparatie_spectrum_rx_tx.png',dpi=160)
if __name__=='__main__':main()
