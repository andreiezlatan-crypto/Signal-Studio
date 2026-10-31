from pathlib import Path
import time
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from signalstudio.plot_rendering import draw_eye

def main():
 root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'
 fig,axs=plt.subplots(2,2,figsize=(14,9),facecolor='#071522')
 for row,name in enumerate(('rx','tx')):
  data=load_signal(next((root/name/(name.upper()+' DATA')).glob('*.CSV')));g=native_grid(data)
  for col,style in enumerate(('Fluent','Densitate continua')):
   ax=axs[row,col];ax.set_facecolor('#071522');ax.tick_params(colors='white')
   display=dict(g,publication_quality=True,continuous_density=True) if col else None
   draw_eye(ax,g['hist'],g['xe'],g['ye'],xscale=1e-9,style=style,display_grid=display)
   ax.set_xlim(0,2);ax.set_ylim(-.27,.42)
   ax.set_title(name.upper()+' — '+style,color='white');ax.set_xlabel('ns',color='white')
 fig.tight_layout();start=time.perf_counter()
 fig.savefig('teste/rezultate/redare_fluida/redare_comparatie.png',dpi=150)
 print('Render export seconds:',round(time.perf_counter()-start,2))
if __name__=='__main__':main()
