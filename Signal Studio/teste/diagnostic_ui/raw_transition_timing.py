"""Check raw edge spacings; no clock reference, eye folding or UI rescaling."""
import json
from pathlib import Path
import shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from signalstudio.analysis_core import load_signal,clock_crossings


def main():
    out=Path.home()/'Desktop/Diagnostic_UI_Gen1_Gen3_2026-11-17'
    sources=json.loads((out/'rezultate.json').read_text())['sources']
    results={};datasets=[]
    for name in ('measured','simulated'):
        source=load_signal(sources[name]['path'],kind='waveform')
        threshold=float(np.percentile(source.v,[10,90]).mean())
        checks=[]
        for hysteresis in (.05,.1,.2):
            rising=clock_crossings(source.t,source.v,threshold,hysteresis)
            falling=clock_crossings(source.t,-source.v,-threshold,hysteresis)
            edges=np.sort(np.r_[rising,falling]);spacing=np.diff(edges)*1e12
            item=dict(hysteresis_fraction=hysteresis,transitions=len(edges),
                      interval_percentiles_ps=dict(zip(('p05','p25','p50','p75','p95'),np.percentile(spacing,[5,25,50,75,95]).tolist())))
            for ui in (125.,400.):
                residual=np.abs(spacing/ui-np.rint(spacing/ui))*ui
                item[f'candidate_{ui:g}ps']=dict(median_distance_to_integer_UI_ps=float(np.median(residual)),
                    fraction_intervals_within_25ps=float(np.mean(residual<=25)))
            checks.append(item)
            if hysteresis==.1:datasets.append((name,source,edges,spacing))
        results[name]=dict(path=sources[name]['path'],checks=checks)
    fig,axes=plt.subplots(2,2,figsize=(14,7),layout='constrained')
    for row,(name,source,edges,spacing) in enumerate(datasets):
        t0=float(source.t[len(source.t)//2]);stop=t0+4e-9
        mask=(source.t>=t0)&(source.t<=stop)
        axes[row,0].plot((source.t[mask]-t0)*1e9,source.v[mask],lw=1)
        subset=edges[(edges>=t0)&(edges<=stop)]
        for edge in subset:axes[row,0].axvline((edge-t0)*1e9,color='#e67c24',alpha=.3,lw=.7)
        axes[row,0].set(xlim=(0,4),xlabel='Original elapsed time [ns], translated to zero',ylabel='Voltage [V]',title=f'{name}: raw waveform, no folding')
        axes[row,1].hist(spacing,bins=np.arange(0,2010,10),weights=np.ones_like(spacing)/len(spacing),color='#2476a3')
        for value,color in ((125,'#b13b40'),(400,'#18944a')):
            axes[row,1].axvline(value,color=color,ls='--',label=f'{value} ps')
        axes[row,1].set(xlim=(0,2000),xlabel='Spacing of consecutive rising/falling edges [ps]',ylabel='Fraction of all intervals',title=f'{name}: edge spacing, 10% hysteresis')
        axes[row,1].legend()
        for ax in axes[row]:ax.grid(alpha=.2)
    fig.suptitle('Independent raw-time check — original sample times, no C2 and no eye reconstruction')
    fig.savefig(out/'05_fronturi_timp_brut.png',dpi=160);plt.close(fig)
    results['method']='Rising and falling midpoint crossings, linear interpolation, hysteresis 5%, 10%, 20%. Adjacent edge intervals in original seconds. Multiple-UI distances are descriptive only; unknown encoding, ISI and harmonics limit inference. The shortest interval or waveform appearance alone does not certify bit rate.'
    (out/'fronturi_timp_brut.json').write_text(json.dumps(results,indent=2))
    shutil.copy2(__file__,out/Path(__file__).name)
    print(json.dumps(results,indent=2))


if __name__=='__main__':main()
