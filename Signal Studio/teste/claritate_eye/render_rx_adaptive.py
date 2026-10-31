"""Review the actual RX correction next to the unchanged TX reference."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from signalstudio.eye_clarity import clarity_grid
from signalstudio.plot_rendering import draw_eye

def main():
 root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'
 fig,axes=plt.subplots(1,3,figsize=(19,6),facecolor='#101722')
 for i,ax in enumerate(axes):
  n='tx' if i==2 else 'rx';d=load_signal(next((root/n/(n.upper()+' DATA')).glob('*.CSV')));g=native_grid(d)
  clean=clarity_grid(g,85,1,'Trase selective' if i==1 else 'Fundal adaptiv' if i==0 else 'Densitate filtrata',40 if i<2 else 20)
  clean['publication_quality']=True
  draw_eye(ax,g['hist'],g['xe'],g['ye'],display_grid=clean,xscale=1e-9,width=1 if i==0 else 1.25)
  ax.set_facecolor('#101722');ax.tick_params(colors='white');ax.set_xlim(0,2);ax.set_ylim(-.27,.42)
  ax.set_title(['RX - filtrul anterior (difuz)','RX - selectie, fara blur','TX - referinta'][i],color='white')
  ax.set_xlabel('Time (ns)',color='white');ax.set_ylabel('Voltage (V)',color='white')
 fig.tight_layout();out=Path(__file__).resolve().parents[1]/'rezultate'/'claritate_eye'
 fig.savefig(out/'rx_trase_selective_comparatie.png',dpi=170);plt.close(fig)

if __name__=='__main__':main()
