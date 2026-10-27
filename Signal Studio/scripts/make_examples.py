"""Reproducible synthetic examples, not standard compliance measurements."""
from pathlib import Path
import numpy as np

def make_examples(folder=None):
    folder=Path(folder or Path(__file__).resolve().parent.parent/"examples")
    folder.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(42)
    ui=400e-12
    t=np.arange(0,400*ui,ui/100)
    bits=rng.choice([-1.,1.],401)
    phase=(t/ui)%1
    indexes=np.minimum((t/ui).astype(int),399)
    raw=bits[indexes]
    # Smooth switching with a discrete RC response, plus reproducible noise.
    from scipy.signal import lfilter
    v=lfilter([.2],[1,-.8],raw)*.35+rng.normal(0,.008,len(t))
    clock=np.sin(2*np.pi*t/(2*ui))*.45
    dq2=np.interp(t-25e-12,t,v,left=v[0])+rng.normal(0,.004,len(t))
    np.savetxt(folder/"waveform_data.csv",np.column_stack([t,v,clock,dq2]),delimiter=",",
               header="Time_s,Data_V,Clock_V,DQ1_V",comments="")
    # Eye accumulated over one UI; zero cells retained.
    h,xe,ye=np.histogram2d(np.mod(t,ui),v,bins=(180,160))
    x=(xe[:-1]+xe[1:])/2;y=(ye[:-1]+ye[1:])/2
    xx,yy=np.meshgrid(x,y,indexing="ij")
    np.savetxt(folder/"eye_grid.csv",np.column_stack([xx.ravel(),yy.ravel(),h.ravel()]),
               delimiter=",",header="Time_s,Voltage_V,Population",comments="")
    return folder

if __name__=="__main__":
    print(make_examples())
