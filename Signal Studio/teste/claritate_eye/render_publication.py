"""Real RX comparison and standalone article-ready PNG/PDF examples."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from signalstudio.eye_clarity import clarity_grid
from signalstudio.plot_rendering import draw_eye

def main():
 root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe/rx/RX DATA'
 d=load_signal(next(root.glob('*.CSV')));g=native_grid(d)
 out=Path(__file__).resolve().parents[1]/'rezultate'/'claritate_eye';out.mkdir(parents=True,exist_ok=True)
 fig,axes=plt.subplots(1,2,figsize=(16,6),facecolor='#101722')
 for i,ax in enumerate(axes):
  clean=clarity_grid(g,85,1 if i else 2,'Contur curat',25)
  if i:clean['publication_quality']=True
  ax.set_facecolor('#101722');ax.tick_params(colors='white')
  draw_eye(ax,g['hist'],g['xe'],g['ye'],xscale=1e-9,display_grid=clean,width=.6)
  ax.set_xlim(0,2);ax.set_ylim(-.27,.4)
  ax.set_title('Calitate pentru articol' if i else 'Redare anterioara / finete 2x',color='white')
  ax.set_xlabel('Time (ns)',color='white');ax.set_ylabel('Voltage (V)',color='white')
 fig.tight_layout();fig.savefig(out/'comparatie_calitate_articol.png',dpi=160);plt.close(fig)
 fig,ax=plt.subplots(figsize=(8,4.8))
 clean=clarity_grid(g,85,1,'Contur curat',25);clean['publication_quality']=True
 draw_eye(ax,g['hist'],g['xe'],g['ye'],xscale=1e-9,display_grid=clean,width=.6)
 ax.set_xlim(0,2);ax.set_ylim(-.27,.4);ax.set_xlabel('Time (ns)');ax.set_ylabel('Voltage (V)')
 fig.tight_layout();fig.savefig(out/'pcie_rx_articol_600dpi.png',dpi=600)
 fig.savefig(out/'pcie_rx_articol.pdf',dpi=600);plt.close(fig)

if __name__=='__main__':main()
