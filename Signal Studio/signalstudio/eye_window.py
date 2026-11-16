"""Exact column cropping of an accumulated eye. No folding, gain or time scaling."""
from pathlib import Path
import csv
import json
import math
import os
import tempfile
import numpy as np
from scipy.ndimage import gaussian_filter1d
from .population_metadata import csv_digest
from .eye_appearance import snapshot


def grid(data):
    if data.kind!='eye':raise ValueError('Decuparea necesita un eye-grid cu Population; pentru waveform foloseste Creare Population.')
    x,xi=np.unique(data.t,return_inverse=True);y,yi=np.unique(data.v,return_inverse=True)
    if len(x)<4 or len(y)<2 or len(x)*len(y)>8388608:raise ValueError('Grila insuficienta sau prea mare pentru selectia automata.')
    h=np.bincount(yi*len(x)+xi,weights=data.w,minlength=len(x)*len(y)).reshape(len(y),len(x))
    if not np.isfinite(h).all() or np.any(h<0) or not h.sum():raise ValueError('Populatie invalida sau nula.')
    return x,y,h


def suggest_window(data):
    from scipy.signal import find_peaks,correlate
    x,y,h=grid(data);dx=float(np.median(np.diff(x)))
    if not np.allclose(np.diff(x),dx,rtol=1e-6,atol=1e-24):raise ValueError('Grila X nu este uniforma. Introdu manual limitele decupajului.')
    support=np.flatnonzero(h.sum(axis=0)>0)
    if len(support)<16:raise ValueError('Prea putine coloane ocupate pentru estimarea repetitiei. Introdu limitele manual.')
    first,last=int(support[0]),int(support[-1]);weights=h.sum(axis=1);cdf=np.cumsum(weights)/weights.sum()
    lo,hi=np.interp([.1,.9],cdf,y);reference=(lo+hi)/2;band=max((hi-lo)*.1,float(np.median(np.diff(y)))*2)
    profile=h[np.abs(y-reference)<=band].sum(axis=0)/np.maximum(h.sum(axis=0),1)
    # Smoothing is used only to locate a window, never on the saved population.
    shown=gaussian_filter1d(profile,1);row=shown[first:last+1];centred=row-row.mean()
    corr=correlate(centred,centred,mode='full',method='fft')[len(row)-1:]
    if corr[0]<=0:raise ValueError('Nu se identifica o repetitie clara. Introdu limitele manual.')
    corr/=corr[0];peaks,_=find_peaks(corr[:len(row)//2],distance=3,prominence=.04)
    peaks=peaks[peaks>=4]
    candidates=peaks[corr[peaks]>=max(.55,float(corr[peaks].max())*.8)] if len(peaks) else []
    if not len(candidates):raise ValueError('Repetitia nu este suficient de clara. Introdu limitele manual.')
    lag=int(candidates[0]);crossings,_=find_peaks(shown,distance=max(2,int(lag*.7)),prominence=max(.01,float(np.ptp(row))*.2))
    starts=[int(i) for i in crossings if first<=i and i+lag-1<=last]
    if not starts:raise ValueError('Nu exista un ochi complet intre limitele grilei.')
    start=min(starts,key=lambda i:abs(i+(lag-1)/2-(first+last)/2))
    return dict(xmin_s=float(x[start]-dx/2),xmax_s=float(x[start+lag-1]+dx/2),
                geometric_period_s=lag*dx,period_columns=lag,correlation=float(corr[lag]),
                reference_v=float(reference),source_step_s=dx,
                timing_note='Perioada geometrica a imaginii, nu UI fizic confirmat. Nu modifica rata de date sau calibrarea timpului.')


def crop_eye(data,destination,*,xmin_s,xmax_s,centre_zero=True):
    destination=Path(destination).resolve();source=Path(data.path).resolve()
    if destination==source:raise ValueError('Decupajul trebuie salvat separat de sursa.')
    if destination.exists() or destination.with_suffix('.eye-window.json').exists():raise ValueError('Destinatia sau metadatele exista deja. Alege alt nume pentru a pastra fisierele anterioare.')
    if not all(math.isfinite(v) for v in (xmin_s,xmax_s)) or xmin_s>=xmax_s:raise ValueError('Limitele X sunt invalide.')
    x,y,h=grid(data);keep=(x>=xmin_s)&(x<xmax_s)
    if keep.sum()<2:raise ValueError('Intervalul trebuie sa contina cel putin doua coloane reale.')
    selected=x[keep];counts=h[:,keep];step=float(np.median(np.diff(x)))
    bounds=(float(selected[0]-step/2),float(selected[-1]+step/2));shift=(bounds[0]+bounds[1])/2 if centre_zero else 0.
    total=float(counts.sum())
    if total<=0:raise ValueError('Fereastra selectata nu contine populatie.')
    report=dict(schema='signal-studio-eye-window',version=1,source_path=str(source),source_sha256=csv_digest(source),
                operation='crop_native_columns',appearance=snapshot(data),source_columns=len(x),selected_columns=int(keep.sum()),voltage_rows=len(y),
                source_population=float(h.sum()),selected_population=total,excluded_population=float(h.sum()-total),
                source_xmin_s=bounds[0],source_xmax_s=bounds[1],time_translation_s=-shift,time_scale=1.,voltage_scale=1.,
                display=dict(time_min_s=bounds[0]-shift,time_max_s=bounds[1]-shift,eye_center_s=(bounds[0]+bounds[1])/2-shift),
                physical_ui_s=None,
                note='Fereastra selectata din histograma; nu o captura cronologica scurtata. Valorile Population din fereastra sunt pastrate; restul ramane in sursa originala. UI trebuie confirmat separat.')
    temporary=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',newline='',dir=destination.parent,prefix='.eye_crop_',suffix='.tmp',delete=False) as f:
            temporary=Path(f.name);writer=csv.writer(f);writer.writerow(('Time_s','Voltage_V','Population'))
            for col,time in enumerate(selected-shift):
                for row,voltage in enumerate(y):writer.writerow((format(time,'.17g'),format(voltage,'.17g'),format(counts[row,col],'.17g')))
        os.link(temporary,destination);temporary.unlink();temporary=None
        report['csv_sha256']=csv_digest(destination)
        destination.with_suffix('.eye-window.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    finally:
        if temporary is not None:temporary.unlink(missing_ok=True)
    return report


def read_window_metadata(path):
    path=Path(path);sidecar=path.with_suffix('.eye-window.json')
    if not sidecar.is_file() or sidecar.stat().st_size>262144:return None
    try:
        report=json.loads(sidecar.read_text(encoding='utf-8'));display=report['display']
        if report.get('schema')!='signal-studio-eye-window' or report.get('version')!=1 or report.get('csv_sha256')!=csv_digest(path):return None
        lo,hi,centre=(display[k] for k in ('time_min_s','time_max_s','eye_center_s'))
        if not all(isinstance(v,(int,float)) and math.isfinite(v) for v in (lo,hi,centre)) or not lo<centre<hi:return None
        return dict(mode='Eye diagram',eye_center_ps=centre*1e12,time_start_ps=lo*1e12,time_stop_ps=hi*1e12,
                    eye_window_export=True,window_sha256=report['csv_sha256'],
                    appearance=report.get('appearance',{}),
                    window_parent=dict(path=report.get('source_path',''),sha256=report.get('source_sha256',''),translation_s=report.get('time_translation_s',0.)))
    except (OSError,ValueError,KeyError,TypeError):return None
