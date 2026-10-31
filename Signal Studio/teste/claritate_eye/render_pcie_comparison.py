"""Render the supplied real acquisitions without modifying the CSV files."""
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
    fig,axs=plt.subplots(2,2,figsize=(16,9),facecolor='#101722')
    for row,name in enumerate(('rx','tx')):
        d=load_signal(next((root/name/(name.upper()+' DATA')).glob('*.CSV')));g=native_grid(d)
        for col in range(2):
            ax=axs[row,col];ax.set_facecolor('#101722');ax.tick_params(colors='white')
            ax.set_title(name.upper()+(' filtrul anterior / grosime 0,60' if not col else ' Contur curat / preset nou'),color='white')
            draw_eye(ax,g['hist'],g['xe'],g['ye'],xscale=1e-9,style='Persistenta luminoasa',
                     display_grid=clarity_grid(g,85 if col else 100,2,mode='Contur curat' if col else 'Densitate filtrata',background=25),width=.6)
            ax.set_xlim(0,2);ax.set_ylim(-.27,.43)
            ax.set_xlabel('ns',color='white');ax.set_ylabel('V',color='white')
    fig.tight_layout()
    out=Path(__file__).resolve().parents[1]/'rezultate'/'claritate_eye';out.mkdir(parents=True,exist_ok=True)
    fig.savefig(out/'pcie_contur_curat.png',dpi=140);plt.close(fig)
if __name__=='__main__':main()
