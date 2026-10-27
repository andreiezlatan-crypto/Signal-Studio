"""Verify a Population grid against its original waveform before linking metrics."""
from weakref import WeakValueDictionary
from threading import RLock
from functools import wraps
from pathlib import Path,PureWindowsPath
import numpy as np
from .analysis_core import load_signal
from .population_metadata import read_metadata, csv_digest
from .eye_waveform import WaveformEyeSource


def _weak_source_cache(function):
    _source_cache=WeakValueDictionary();_source_lock=RLock()
    @wraps(function)
    def cached(*args):
        with _source_lock:
            source=_source_cache.get(args)
            if source is None:
                source=function(*args);_source_cache[args]=source
            return source
    def clear():
        with _source_lock:_source_cache.clear()
    cached.cache_clear=clear
    return cached


@_weak_source_cache
def _verified(path,source_size,source_mtime,population_path,population_digest,metadata_mtime):
    meta=read_metadata(population_path)
    if meta is None or meta['generation_sha256']!=population_digest:raise ValueError('Metadate Population nevalide.')
    before=Path(path).stat();source_hash=csv_digest(path)
    if meta.get('source_sha256') and meta['source_sha256']!=source_hash:raise ValueError('Waveform-ul sursa a fost modificat.')
    opts=dict(meta.get('source_options') or {})
    for key in ('kind','name','eye_ui_ps'):opts.pop(key,None)
    raw=load_signal(path,kind='waveform',**opts)
    first=int(np.searchsorted(raw.t,raw.t[0]+meta.get('discard_initial_ns',0)*1e-9))
    t=raw.t[first:];v=raw.v[first:]
    if len(t)!=meta['used_samples']:raise ValueError('Numarul esantioanelor sursa nu corespunde Population.')
    data=load_signal(population_path)
    ui=meta['ui_ps']*1e-12;window=ui*meta['window_uis'];lower=meta['time_min_ps']*1e-12
    origin=meta['origin_ps']*1e-12;transition=meta['eye_center_ps']*1e-12-ui/2
    xe=np.linspace(lower,lower+window,meta['bins_x']+1);ye=np.linspace(float(v.min()),float(v.max()),meta['bins_y']+1)
    fx=(data.t-lower)/window*meta['bins_x'];fy=(data.v-ye[0])/(ye[-1]-ye[0])*meta['bins_y']
    ix=np.floor(fx).astype(int);iy=np.floor(fy).astype(int)
    if (np.any(ix<0) or np.any(ix>=meta['bins_x']) or np.any(iy<0) or np.any(iy>=meta['bins_y']) or
        np.any(np.abs(fx-ix-.5)>1e-6) or np.any(np.abs(fy-iy-.5)>1e-6)):
        raise ValueError('Coordonatele nu corespund centrelor grilei Population native.')
    h=np.zeros((meta['bins_y'],meta['bins_x']))
    np.add.at(h,(iy,ix),data.w)
    rebuilt=np.zeros_like(h,dtype=np.int64)
    for offset in range(0,len(t),250000):
        cycles=(t[offset:offset+250000]-origin+transition-lower)/window
        phase=(cycles-np.floor(cycles))*window+lower
        scaled=(phase-lower)/window*meta['bins_x'];rounded=np.rint(scaled)
        tolerance=32*np.finfo(float).eps*max(1.,float(np.max(np.abs(cycles))))*meta['bins_x']
        stable=np.abs(scaled-rounded)<=tolerance
        phase[stable]=xe[np.remainder(rounded[stable],meta['bins_x']).astype(np.int64)]
        counts,_,_=np.histogram2d(phase,v[offset:offset+250000],bins=(xe,ye));rebuilt+=counts.T.astype(np.int64)
    # Older generators did not snap phase-boundary roundoff. Compare their
    # original arithmetic as well; never accept merely a matching grand total.
    if not np.array_equal(h,rebuilt):
        rebuilt[:]=0
        for offset in range(0,len(t),250000):
            phase=(t[offset:offset+250000]-origin+transition-lower)%window+lower
            counts,_,_=np.histogram2d(phase,v[offset:offset+250000],bins=(xe,ye));rebuilt+=counts.T.astype(np.int64)
    if not np.array_equal(h,rebuilt):raise ValueError('Waveform-ul nu reconstruieste identic toate celulele Population.')
    after=Path(path).stat()
    if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError('Sursa s-a schimbat in timpul verificarii.')
    source=WaveformEyeSource(t,v,origin=origin,transition_x=transition,ui=ui,path=str(path),
        verification=f'Waveform verificat: toate celulele Population identice; SHA256 {source_hash}.')
    source.measure(ui,meta['eye_center_ps']*1e-12,float((v.min()+v.max())/2),True,"pchip")
    return source


def link_population_source(data):
    if data.kind!='eye':return data
    meta=read_metadata(data.path)
    if not meta or not meta.get('source'):return data
    raw_path=Path(meta['source']);name=PureWindowsPath(meta['source']).name if '\\' in meta['source'] else raw_path.name
    # Windows cannot resolve a macOS absolute path. Only try nearby originals,
    # and accept any candidate solely after full bin-by-bin verification.
    parent=Path(data.path).parent
    candidates=list(dict.fromkeys([raw_path,parent/name,parent.parent/name]))
    errors=[]
    for path in candidates:
        if not path.is_file() or path.resolve()==Path(data.path).resolve():continue
        try:
            stat=path.stat()
            data.eye_source=_verified(str(path.resolve()),stat.st_size,stat.st_mtime_ns,data.path,meta['generation_sha256'],Path(data.path).with_suffix('.population.json').stat().st_mtime_ns)
            data.note=data.note.replace('Histograma: ordinea temporala nu este disponibila.','Grila Population pentru afisare; waveform original verificat pentru masuratori, fara binning.')
            return data
        except (ValueError,KeyError,OSError,TypeError) as exc:errors.append(str(exc))
    data.eye_source_status='Waveform sursa neverificat: '+('; '.join(errors) if errors else 'fisierul original lipseste; se foloseste histograma.')
    data.note+=' '+data.eye_source_status
    return data
