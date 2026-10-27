"""Test a shape-preserving interpolation alternative; never fit reference values."""
from pathlib import Path
import numpy as np,json
from scipy.optimize import brentq
from signalstudio.analysis_core import load_signal


def pchip_crossings(t,v,level):
    idx=np.flatnonzero(((v[:-1]<level)&(v[1:]>=level))|((v[:-1]>level)&(v[1:]<=level)))
    idx=idx[(idx>0)&(idx<len(t)-2)]
    h0=t[idx]-t[idx-1];h1=t[idx+1]-t[idx];h2=t[idx+2]-t[idx+1]
    d0=(v[idx]-v[idx-1])/h0;d1=(v[idx+1]-v[idx])/h1;d2=(v[idx+2]-v[idx+1])/h2
    def derivative(a,b,ha,hb):
        keep=a*b>0;out=np.zeros(len(a));w1=2*hb+ha;w2=hb+2*ha
        out[keep]=(w1[keep]+w2[keep])/(w1[keep]/a[keep]+w2[keep]/b[keep]);return out
    m0=derivative(d0,d1,h0,h1)*h1;m1=derivative(d1,d2,h1,h2)*h1
    y0=v[idx];y1=v[idx+1];lo=np.zeros(len(idx));hi=np.ones(len(idx))
    rising=y1>y0
    for n in range(36):
        s=(lo+hi)/2;y=(2*s**3-3*s*s+1)*y0+(s**3-2*s*s+s)*m0+(-2*s**3+3*s*s)*y1+(s**3-s*s)*m1
        before=(y<level)==rising;lo=np.where(before,s,lo);hi=np.where(before,hi,s)
    return t[idx]+h1*(lo+hi)/2,rising

if __name__=='__main__':
    base=Path.home()/'Desktop/eroare parametrii masuratori/giovi'
    results=[]
    for name,raw,meta in [('WRITE',base/'werite/WRITE.csv',base/'werite/write pop/WRITE_eye_population.population.json'),('READ',base/'READ1.csv',base/'READ1_eye_population.population.json')]:
        d=load_signal(raw);m=json.loads(meta.read_text())['settings'];ui=m['ui_ps']*1e-12;origin=m['origin_ps']*1e-12
        def diff(voltage):
            t,rise=pchip_crossings(d.t,d.v,voltage);p=(t-origin+ui/2)%ui-ui/2
            return (p[rise].mean()-p[~rise].mean())/ui
        mid=(d.v.min()+d.v.max())/2;span=np.ptp(d.v)*.15
        root=brentq(diff,mid-span,mid+span,xtol=1e-10)
        edges,_=pchip_crossings(d.t,d.v,root);p=(edges-origin+ui/2)%ui-ui/2
        result=dict(name=name,voltage=float(root),rms_ps=float(p.std()*1e12),pp_ps=float(np.ptp(p)*1e12));print(result,flush=True);results.append(result)
    (Path('teste/rezultate/masuratori_ansys/iterations')/'pchip.json').write_text(json.dumps(results,indent=2))
