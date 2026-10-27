"""Isolated macOS/Linux peak-RAM comparison on the real original WRITE export."""
from pathlib import Path
import json,subprocess,sys,time,resource
import numpy as np
from signalstudio.analysis_core import load_signal,weighted_stats
from signalstudio.ansys_eye_import import ansys_header
from signalstudio.convert_eye_csv_for_ansys import open_text


def baseline(path):
    sep,line,headers=ansys_header(path)
    # This case's original export has Time [us], AEYEPROBE(...) [V].
    assert 'us' in headers[0] and '[V]' in headers[1]
    with open_text(Path(path)) as handle:
        values=np.loadtxt(handle,delimiter=sep,skiprows=line,usecols=(0,1),ndmin=2,quotechar='"')
    assert values.size and np.isfinite(values).all()
    t=values[:,0]*1e-6;v=values[:,1]*1.;del values
    delta=np.diff(t);assert np.all(delta>0);step=float(delta[0]) if delta.max()-delta.min()<=delta[0]*1e-5 else None;w=np.ones(len(t));del delta
    # Reproduction of the previous full-vector statistics path.
    keep=np.isfinite(v)&np.isfinite(w)&(w>0);x=v[keep];weights=w[keep];total=weights.sum();mean=np.average(x,weights=weights)
    result=dict(min_v=float(x.min()),max_v=float(x.max()),peak_to_peak_v=float(np.ptp(x)),mean_v=float(mean),
                rms_v=float(np.sqrt(np.average(x*x,weights=weights))),std_v=float(np.sqrt(np.average((x-mean)**2,weights=weights))),population=float(total))
    return len(t),result,int(t.nbytes+v.nbytes+w.nbytes)


def child(mode,path):
    start=time.perf_counter()
    if mode=='baseline':count,stats,storage=baseline(path)
    else:
        data=load_signal(path,kind='waveform');count=len(data.t);stats=weighted_stats(data.v,data.w)
        storage=int(data.t.nbytes+data.v.nbytes+(8 if data.w.strides==(0,) else data.w.nbytes))
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1024**2 if sys.platform=='darwin' else 1024)
    print(json.dumps(dict(mode=mode,samples=count,statistics=stats,payload_mib=storage/1024**2,peak_rss_mib=peak,seconds=time.perf_counter()-start)))


def main():
    if len(sys.argv)>1:child(sys.argv[1],sys.argv[2]);return
    root=Path(__file__).resolve().parents[2];path=__import__('teste.data_sources',fromlist=['waveform']).waveform('WRITE')
    records={}
    for mode in ['baseline','optimized']:
        run=subprocess.run([sys.executable,'-m','teste.performanta.profile_memory',mode,str(path)],cwd=root,capture_output=True,text=True,check=True)
        records[mode]=json.loads(run.stdout.strip().splitlines()[-1]);print(mode,records[mode],flush=True)
    a,b=records['baseline'],records['optimized'];assert a['samples']==b['samples']==8388576
    for key in a['statistics']:np.testing.assert_allclose(a['statistics'][key],b['statistics'][key],rtol=1e-12,atol=1e-14)
    records['peak_reduction_percent']=100*(1-b['peak_rss_mib']/a['peak_rss_mib'])
    out=root/'teste/rezultate/performanta';out.mkdir(parents=True,exist_ok=True)
    (out/'memorie_WRITE.json').write_text(json.dumps(records,indent=2))
    (out/'RAPORT_MEMORIE.txt').write_text(f"WRITE original: {a['samples']:,} puncte float64, statistici echivalente (rtol=1e-12).\n"
        f"Peak RSS import + statistici, proces separat, acelasi fisier si aceleasi biblioteci:\n"
        f"Inainte: {a['peak_rss_mib']:.1f} MiB; dupa: {b['peak_rss_mib']:.1f} MiB; reducere {records['peak_reduction_percent']:.1f}%.\n"
        f"Durata: {a['seconds']:.3f} s -> {b['seconds']:.3f} s. Payload: {a['payload_mib']:.1f} -> {b['payload_mib']:.1f} MiB.\n"
        "Acesta este importul/statisticile unui fisier, nu memoria totala a interfetei. RSS include interpreterul si bibliotecile.\n"
        "Nu se elimina puncte si nu se reduce precizia numerica. Ponderile constante folosesc o vedere broadcast, statisticile temporare sunt pe blocuri, timpul/tensiunea impart bufferul numeric importat.\n")
    print('Peak RAM reduction:',records['peak_reduction_percent'],flush=True)

if __name__=='__main__':main()
