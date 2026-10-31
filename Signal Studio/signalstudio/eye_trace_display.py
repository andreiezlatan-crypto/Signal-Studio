"""Display-only linear trace density, independent of observed sample counts.

Segments use chronological neighbours, including clipped periodic wraps. No
trajectory is ever inferred from an unordered population histogram.
"""
from pathlib import Path
import os
import tempfile
import numpy as np
from .population_metadata import csv_digest


def build_trace_display(t,v,*,ui_ps,window_uis,origin_ps,time_min_ps,
                        eye_center_ps,width=2048,height=768,segment_mask=None):
    t=np.asarray(t);v=np.asarray(v)
    if len(t)<2 or len(t)!=len(v):raise ValueError("Waveform insuficient pentru trase.")
    if not np.isfinite(t).all() or not np.isfinite(v).all() or np.any(np.diff(t)<=0):
        raise ValueError("Trasele necesita esantioane finite, strict cronologice.")
    if not 16<=width<=4096 or not 16<=height<=1024:raise ValueError("Rezolutie vizuala invalida.")
    if segment_mask is not None:
        segment_mask=np.asarray(segment_mask,dtype=bool)
        if segment_mask.shape!=(len(t)-1,):raise ValueError('Masca segmentelor nu corespunde waveform-ului.')
    span=ui_ps*window_uis*1e-12;lower=time_min_ps*1e-12
    if span<=0:raise ValueError("UI invalid.")
    vmin=float(v.min());vmax=float(v.max())
    if vmax<=vmin:raise ValueError("Semnal constant.")
    origin=origin_ps*1e-12;transition=(eye_center_ps-ui_ps/2)*1e-12
    # Sample at subpixel arc-length intervals. This joins samples without
    # thickening a coarse cell or creating cubic interpolation overshoot.
    grid=np.zeros((height,width),dtype=np.float64)
    typical=float(np.median(np.diff(t[:min(len(t),100001)])))
    for start in range(0,len(t)-1,8192):
        end=min(start+8192,len(t)-1)
        dt=t[start+1:end+1]-t[start:end]
        valid=(dt<=min(4*typical,span/2))
        if segment_mask is not None:valid&=segment_mask[start:end]
        if not valid.any():continue
        a=t[start:end][valid];va=v[start:end][valid];vb=v[start+1:end+1][valid]
        dx=dt[valid]/span*width
        x=np.remainder(a-origin+transition-lower,span)/span*width
        y=(va-vmin)/(vmax-vmin)*(height-1)
        dy=(vb-va)/(vmax-vmin)*(height-1)
        steps=np.maximum(1,np.ceil(np.maximum(dx,np.abs(dy))*1.5).astype(int))
        k=np.arange(int(steps.max()))[None,:]
        keep=k<steps[:,None];fraction=(k+.5)/steps[:,None]
        xi=np.floor(x[:,None]+fraction*dx[:,None]).astype(np.int64)%width
        yi=np.clip(np.rint(y[:,None]+fraction*dy[:,None]).astype(np.int64),0,height-1)
        indices=(yi*width+xi)[keep]
        weights=np.broadcast_to(1./steps[:,None],keep.shape)[keep]
        grid+=np.bincount(indices,weights=weights,minlength=width*height).reshape(grid.shape)
    half_pixel=(vmax-vmin)/(height-1)/2
    return dict(hist=grid.astype(np.float32),xe=np.linspace(lower,lower+span,width+1),
                ye=np.linspace(vmin-half_pixel,vmax+half_pixel,height+1),method="linear_chronological_segments_v1")


def save_trace_display(path,display):
    target=Path(path).with_suffix(".population.display.npz");temporary=None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent,prefix=".eye_display_",suffix=".tmp",delete=False) as f:
            temporary=Path(f.name)
            np.savez_compressed(f,hist=display["hist"],xe=display["xe"],ye=display["ye"])
        os.replace(temporary,target);temporary=None
    finally:
        if temporary is not None:temporary.unlink(missing_ok=True)
    return dict(file=target.name,sha256=csv_digest(target),method=display["method"])


def load_trace_display(path,metadata):
    if not metadata or not isinstance(metadata.get("trace_display"),dict):return None
    info=metadata["trace_display"]
    try:
        name=info["file"]
        if Path(name).name!=name or info.get("method")!="linear_chronological_segments_v1":return None
        target=Path(path).parent/name
        if target.stat().st_size>33554432 or csv_digest(target)!=info["sha256"]:return None
        with np.load(target,allow_pickle=False) as archive:
            h=archive["hist"];xe=archive["xe"];ye=archive["ye"]
        if h.ndim!=2 or not 16<=h.shape[0]<=1024 or not 16<=h.shape[1]<=4096:return None
        if xe.shape!=(h.shape[1]+1,) or ye.shape!=(h.shape[0]+1,):return None
        if any(not np.isfinite(a).all() for a in (h,xe,ye)) or (h<0).any() or h.max()<=0:return None
        if np.any(np.diff(xe)<=0) or np.any(np.diff(ye)<=0):return None
        expected=np.array([metadata["time_min_ps"],metadata["time_max_ps"]])*1e-12
        if not np.allclose(xe[[0,-1]],expected,rtol=1e-9,atol=1e-24):return None
        return dict(hist=h,xe=xe,ye=ye,method=info["method"])
    except (OSError,ValueError,KeyError,TypeError):return None


def build_folded_trace_display(phase, voltage, *, ui, source_times=None, width=2048, height=768,segment_mask=None):
    """Rasterize chronological neighbours after the configured clock folding.

    A histogram cannot supply this ordering. Short backward phase wraps are
    unwrapped; unresolved jumps/gaps are separated by skipped synthetic spans.
    The temporary unwrapped coordinate is exclusively a display coordinate.
    """
    phase=np.asarray(phase,dtype=float);voltage=np.asarray(voltage)
    if ui<=0 or not np.isfinite(ui) or len(phase)<2 or len(phase)!=len(voltage):
        raise ValueError('Faze cronologice insuficiente pentru trase eye.')
    delta=np.remainder(np.diff(phase),ui)
    valid=(delta>0)&(delta<ui/2)
    if source_times is not None:
        dt=np.diff(source_times)
        if len(dt)!=len(delta):raise ValueError('Timpii sursa nu corespund fazelor.')
        typical=float(np.median(dt[dt>0])) if np.any(dt>0) else 0.
        valid&=(dt>0)&(dt<=4*typical)
    increments=np.where(valid,delta,delta+10*ui)
    unwrapped=np.r_[phase[0],phase[0]+np.cumsum(increments)]
    result=build_trace_display(unwrapped,voltage,ui_ps=ui*1e12,window_uis=1,
        origin_ps=0.,time_min_ps=0.,eye_center_ps=ui*.5e12,width=width,height=height,segment_mask=segment_mask)
    result['chronological_traces']=True
    return result
