"""Numerical analysis on complete SI data; no plotting decimation in measurements."""
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
import math
import sys
import numpy as np

from .convert_eye_csv_for_ansys import prepare_source
from .ansys_eye_import import load_ansys_columns
from .population_metadata import read_metadata
from .eye_trace_display import load_trace_display
from .eye_window import read_window_metadata
from .clock_recovery import recover_external_clock


@dataclass
class SignalData:
    name: str
    path: str
    kind: str
    t: np.ndarray
    v: np.ndarray
    w: np.ndarray
    offset: float = 0.0
    visible: bool = True
    note: str = ""
    color: str = ""
    import_options: dict = field(default_factory=dict)
    channel: int = 0
    opacity: float = 1.0
    role: str = "Nespecificat"
    line_style: str = "-"
    initial_view: dict = field(default_factory=dict)
    sample_step_s: float | None = None
    eye_display: dict | None = None
    fine_eye: bool = False
    eye_transition_view: str = "Toate tranzitiile"
    eye_persistence_ns: float = 0.
    eye_persistence_position: float = 50.
    eye_heatmap: bool = False
    eye_visual_grid: dict | None = None
    eye_reference_v: float | None = None
    eye_source: object | None = field(default=None,repr=False)
    eye_source_status: str = ""
    line_width: float = 1.25
    eye_cleanup: bool = False
    eye_cleanup_strength: float = 50.
    eye_resolution: int = 2
    eye_cleanup_mode: str = "Contur curat"
    eye_background: float = 20.
    eye_publication_quality: bool = False
    eye_noise_action: str = 'Estompeaza'
    eye_signal_threshold: float = .25
    eye_noise_opacity: float = .08
    eye_model_band_percent: float = 4.5
    view_state: dict = field(default_factory=dict,repr=False)
    eye_probability_cache: dict = field(default_factory=dict,repr=False,compare=False)
    eye_clarity_cache: dict = field(default_factory=dict,repr=False,compare=False)
    eye_trace_cache: dict = field(default_factory=dict,repr=False,compare=False)
    clock_recovery_cache: dict = field(default_factory=dict,repr=False,compare=False)
    eye_tone_enabled: bool = False
    eye_tone_preserve: bool = True
    eye_tone_floor: float = 2.
    eye_tone_gamma: float = .7
    eye_tone_exposure: float = 100.
    eye_band_rare: float = 100.
    eye_band_low: float = 100.
    eye_band_mid: float = 100.
    eye_band_high: float = 100.
    eye_band_peak: float = 100.
    # Optional fields used when a frequency-domain S-parameter is imported
    # into the same channel list as waveform and eye sources.
    sparam_values: object | None = field(default=None, repr=False, compare=False)
    sparam_matrix: object | None = field(default=None, repr=False, compare=False)
    sparam_raw_values: object | None = field(default=None, repr=False, compare=False)
    sparam_deembedding: dict = field(default_factory=dict)
    sparam_parameter: str = ""
    sparam_z0: float = 50.
    sparam_view: str = "Magnitudine (dB)"
    sparam_threshold_db: float = -20.
    sparam_limit_enabled: bool = False
    sparam_limit_lower_db: float = -40.
    sparam_limit_upper_db: float = 0.
    sparam_limit_lower_enabled: bool = True
    sparam_limit_upper_enabled: bool = False
    sparam_port_extension_enabled: bool = False
    sparam_port_extension_ps: float = 0.
    sparam_gate_enabled: bool = False
    sparam_gate_start_ns: float = 0.
    sparam_gate_stop_ns: float = 10.
    sparam_gate_window: str = 'rectangular'
    sparam_show_minimum: bool = True
    sparam_marker_enabled: bool = False
    sparam_marker_freq_ghz: float = 0.
    sparam_marker_style: str = "o"
    sparam_marker_size: float = 5.
    sparam_auto_x: bool = True
    sparam_auto_y: bool = True
    sparam_x_min_ghz: float = 0.
    sparam_x_max_ghz: float = 0.
    sparam_y_min: float = -50.
    sparam_y_max: float = 0.
    sparam_zone_enabled: bool = False
    sparam_zone_start_ghz: float = 0.
    sparam_zone_end_ghz: float = 0.
    sparam_zone_color: str = "#f5d76e"
    sparam_zone_alpha: float = .16
    sparam_zone_label: str = "Zonă evidențiată"
    sparam_grid_enabled: bool = True
    sparam_legend_enabled: bool = True
    sparam_x_step_ghz: float = 0.
    sparam_y_step: float = 0.
    sparam_minor_divisions: int = 2
    sparam_x_decimals: int = -1
    sparam_y_decimals: int = -1
    sparam_phase_unwrap: bool = True
    sparam_minimum_vertical: bool = True
    sparam_minimum_horizontal: bool = False
    sparam_minimum_annotation: bool = False
    sparam_minimum_legend: bool = True
    sparam_minimum_color: str = '#ff6b8a'
    sparam_threshold_enabled: bool = True
    sparam_threshold_legend: bool = True
    sparam_threshold_color: str = '#ffbd66'
    sparam_guide_width: float = 1.
    sparam_guide_style: str = '--'
    sparam_sample_markers: bool = False
    sparam_marker_stride: int = 1
    sparam_auto_label_layout: bool = True
    sparam_grid_minor: bool = False
    sparam_grid_alpha: float = .18
    sparam_grid_axes: str = 'Ambele'
    sparam_grid_style: str = '-'
    sparam_legend_position: str = 'Automat'
    sparam_legend_frame: bool = True
    sparam_legend_alpha: float = .9
    sparam_legend_columns: int = 1
    sparam_xlabel: str = ''
    sparam_curve_label: str = ''
    sparam_curve_legend: bool = True
    sparam_minimum_label: str = 'Minimum {frequency} GHz / {value} dB'
    sparam_threshold_label: str = 'Threshold {value} dB'
    sparam_imaginary_label: str = 'Imaginary'
    sparam_ylabel: str = ''
    sparam_title_source: bool = True
    sparam_markers: list = field(default_factory=list)
    sparam_zones: list = field(default_factory=list)
    sparam_guides: list = field(default_factory=list)
    sparam_texts: list = field(default_factory=list)
    ab_cursors: dict = field(default_factory=dict, repr=False)



def unit_weights(count):
    """Read-only unit weights backed by one float, not N repeated floats."""
    return np.broadcast_to(np.array(1.,dtype=np.float64),(count,))


def time_axis_info(t):
    """Check ordering/sampling in bounded chunks instead of a full diff vector."""
    if len(t)<2:return True,None
    first=float(t[1]-t[0]);low=np.inf;high=-np.inf
    for start in range(0,len(t)-1,250000):
        dt=np.diff(t[start:min(len(t),start+250001)])
        low=min(low,float(dt.min()));high=max(high,float(dt.max()))
    ordered=bool(low>0 and math.isfinite(high))
    uniform=first if ordered and high-low<=first*1e-5 else None
    return ordered,uniform


def _all_units(weights):
    return all(np.all(weights[start:start+250000]==1) for start in range(0,len(weights),250000))

def load_signal(path, kind="auto", name=None, eye_ui_ps=None, eye_window_uis=None, eye_fit_all=False,
                eye_time_start_ps=None,eye_center_hint_ps=None,**options):
    requested_eye=kind=="ansys_eye"
    if kind not in ("auto","waveform","eye","ansys_eye"):raise ValueError("Interpretare necunoscuta.")
    if eye_ui_ps is not None and (not math.isfinite(eye_ui_ps) or eye_ui_ps<=0):raise ValueError("UI trebuie sa fie pozitiv, in ps.")
    if requested_eye:kind="auto"
    metadata=read_metadata(path) if kind in ("auto","eye") else None
    if metadata:
        kind="eye";eye_ui_ps=metadata["ui_ps"];eye_window_uis=metadata["window_uis"]
        eye_time_start_ps=metadata["time_min_ps"];eye_center_hint_ps=metadata["eye_center_ps"];eye_fit_all=True
    if eye_window_uis is None:eye_window_uis=1
    initial_view=dict(mode="Eye diagram",ui_ps=eye_ui_ps) if requested_eye or kind=="eye" and eye_ui_ps is not None else {}
    if kind=="eye" and eye_ui_ps is not None:
        if eye_window_uis not in (1,2):raise ValueError("Fereastra eye trebuie sa fie 1 sau 2 UI.")
        initial_view.update(window_uis=eye_window_uis,eye_center_ps=eye_ui_ps/2 if eye_center_hint_ps is None else eye_center_hint_ps,
                            time_start_ps=0. if eye_time_start_ps is None else eye_time_start_ps,fit_all=bool(eye_fit_all))
        if metadata:initial_view.update(generation_sha256=metadata["generation_sha256"],axis_mode=metadata["axis_mode"])
    fast=load_ansys_columns(path,options)
    if fast is not None:
        t,v=fast;ordered,step=time_axis_info(t)
        if kind=="auto":kind="waveform" if ordered or np.unique(t).size==t.size else "eye"
        if kind=="waveform" and not ordered:
            order=np.argsort(t,kind="stable");t,v=t[order],v[order]
            if np.any(np.diff(t)<=0):raise ValueError("Waveform-ul necesita timpi distincti.")
        note=("Ansys AEYEPROBE: tensiuni absolute; timp in secunde dupa conversia unitatii din antet. "
              "Pentru eye foloseste UI-ul configurat in Ansys.")
        return SignalData(name or Path(path).stem,str(Path(path).resolve()),kind,t,v,unit_weights(len(t)),
                          note=note,import_options=options.copy(),initial_view=initial_view,sample_step_s=step)
    mode, factory = prepare_source(Path(path), **options)
    points = np.fromiter((x for point in factory() for x in point), dtype=float)
    if not points.size or points.size % 3:
        raise ValueError("Fisier fara puncte valide.")
    points = points.reshape(-1, 3)
    if not np.isfinite(points).all() or (points[:,2] < 0).any():
        raise ValueError("Date nefinite sau populatie negativa.")
    t, v, w = points.T
    if metadata and metadata.get("csv_coordinates",metadata["axis_mode"])=="from_zero" and metadata["axis_mode"]=="central":
        lower=metadata["time_min_ps"]*1e-12;span=metadata["ui_ps"]*metadata["window_uis"]*1e-12
        t=np.remainder(t-lower,span)+lower
    if kind == "auto":
        kind = "eye" if mode in ("eye", "matrix") or np.unique(t).size != t.size or np.any(w != 1) else "waveform"
    window_settings=read_window_metadata(path) if kind=='eye' else None
    if window_settings:initial_view.update(window_settings)
    if kind == "waveform":
        ordered,_=time_axis_info(t)
        if not ordered:
            order=np.argsort(t,kind="stable");t,v,w=t[order],v[order],w[order]
            if not time_axis_info(t)[0]:
                raise ValueError("Waveform-ul necesita timpi distincti. Un eye-grid nu poate fi reconstruit ca waveform.")
    note = "Histograma: ordinea temporala nu este disponibila." if kind == "eye" else "Waveform cronologic."
    if window_settings:note+=' Decupaj X exact, fara scalarea timpului sau tensiunii. UI fizic neconfirmat; configureaza-l conform masurarii/simularii.'
    if metadata:note+=" UI si fereastra sunt preluate automat din metadatele CSV."
    display=load_trace_display(path,metadata)
    if display is not None:note+=" Trase fine disponibile (interpolare liniara numai vizuala)."
    if "_fast_" in str(path) or "_max_" in str(path):
        note += " Sursa pare redusa: masuratorile fine sunt limitate de rezolutie."
    result=SignalData(name or Path(path).stem, str(Path(path).resolve()), kind,
                      np.ascontiguousarray(t), np.ascontiguousarray(v), unit_weights(len(t)) if kind=="waveform" and _all_units(w) else np.ascontiguousarray(w), note=note, import_options=options.copy(),initial_view=initial_view,
                      eye_display=display,fine_eye=bool(window_settings),eye_heatmap=bool(window_settings))
    if window_settings:
        from .eye_appearance import apply
        apply(result,window_settings.get('appearance',{}))
    return result


def crossings(t, v, level, edge="rising"):
    t, v = np.asarray(t), np.asarray(v)
    if edge=="rising":choose=(v[:-1]<level)&(v[1:]>=level)
    elif edge=="falling":choose=(v[:-1]>level)&(v[1:]<=level)
    else:choose=((v[:-1]<level)&(v[1:]>=level))|((v[:-1]>level)&(v[1:]<=level))
    idx = np.flatnonzero(choose)
    if not idx.size:
        return np.empty(0)
    return t[idx] + (level-v[idx]) * (t[idx+1]-t[idx])/(v[idx+1]-v[idx])


def clock_crossings(t,v,level,hysteresis=0.):
    """Qualify external rising edges without smoothing or moving timestamps.

    Arm below the lower level and confirm above the upper level. Retain the
    original interpolated central crossing of each confirmed excursion. Zero
    hysteresis reproduces the original threshold-only detector exactly.
    """
    if not math.isfinite(hysteresis) or not 0<=hysteresis<=.4:
        raise ValueError('Histerezisul clock trebuie sa fie intre 0 si 40%.')
    if hysteresis==0:return crossings(t,v,level)
    t=np.asarray(t);v=np.asarray(v)
    if len(v)<2:return np.empty(0)
    lo,hi=np.percentile(v,[5,95]);band=float(hi-lo)*hysteresis
    if band<=0:return np.empty(0)
    lower=level-band;upper=level+band
    down=np.flatnonzero((v[:-1]>lower)&(v[1:]<=lower))+1
    up=np.flatnonzero((v[:-1]<upper)&(v[1:]>=upper))+1
    mid=np.flatnonzero((v[:-1]<level)&(v[1:]>=level))
    raw=t[mid]+(level-v[mid])*(t[mid+1]-t[mid])/(v[mid+1]-v[mid])
    events=np.r_[down,up];kind=np.r_[np.zeros(len(down),bool),np.ones(len(up),bool)]
    accepted=[];armed=bool(v[0]<=lower);start=0
    for k in np.argsort(events):
        i=events[k]
        if not kind[k]:armed=True;start=i
        elif armed:
            j=np.searchsorted(mid,i,side='left')-1
            if j>=0 and mid[j]>=start-1:accepted.append(raw[j])
            armed=False
    return np.asarray(accepted,dtype=float)


def external_clock_reference(clock, threshold=None, hysteresis=0., pll=None):
    """One cached reference, shared by folding, rendering and phase statistics."""
    level=float(np.percentile(clock.v,[5,95]).mean()) if threshold is None else float(threshold)
    parameters=None if pll is None else (float(pll.get('natural_frequency_hz',1.5e6)),float(pll.get('damping',.707)))
    key=(id(clock.t),id(clock.v),clock.offset,level,hysteresis,parameters)
    cache=clock.clock_recovery_cache
    if cache.get('key')==key:return cache['edges'],cache['info']
    edges=clock_crossings(clock.t+clock.offset,clock.v,level,hysteresis)
    reference,info=recover_external_clock(edges,pll)
    clock.clock_recovery_cache={'key':key,'edges':reference,'info':info}
    return reference,info


def weighted_stats(v, w=None):
    """Stable weighted moments with O(chunk) temporary memory, full source."""
    values=np.asarray(v).reshape(-1)
    weights=None if w is None else np.broadcast_to(np.asarray(w),values.shape)
    constant=None
    if weights is not None and weights.size and weights.strides==(0,):constant=float(weights[0])
    if constant is not None and (not math.isfinite(constant) or constant<=0):return {}
    total=0.;mean=0.;m2=0.;minimum=np.inf;maximum=-np.inf
    for start in range(0,len(values),250000):
        x=values[start:start+250000]
        if weights is None or constant is not None:
            valid=np.isfinite(x)
            if not valid.all():x=x[valid]
            if not len(x):continue
            population=float(len(x))*(constant if constant is not None else 1.)
            local_mean=float(np.mean(x,dtype=np.float64))
            dev=np.subtract(x,local_mean,dtype=np.float64)
            local_m2=float(np.dot(dev,dev))*(constant if constant is not None else 1.)
        else:
            wt=weights[start:start+250000];valid=np.isfinite(x)&np.isfinite(wt)&(wt>0)
            if not valid.all():x=x[valid];wt=wt[valid]
            if not len(x):continue
            x=np.asarray(x,dtype=np.float64);wt=np.asarray(wt,dtype=np.float64)
            population=float(np.sum(wt,dtype=np.float64))
            local_mean=float(np.dot(x,wt)/population)
            dev=np.subtract(x,local_mean,dtype=np.float64)
            local_m2=float(np.dot(dev*wt,dev))
        combined=total+population;delta=local_mean-mean
        mean+=delta*population/combined;m2+=local_m2+delta*delta*total*population/combined;total=combined
        minimum=min(minimum,float(x.min()));maximum=max(maximum,float(x.max()))
    if not total:return {}
    std=math.sqrt(max(0.,m2/total))
    return dict(min_v=minimum,max_v=maximum,peak_to_peak_v=maximum-minimum,
                mean_v=mean,rms_v=math.hypot(mean,std),std_v=std,population=total)


def waveform_metrics(data, threshold=None):
    result = weighted_stats(data.v)
    if len(data.t) < 3:
        return result
    low, high = np.percentile(data.v, [5,95])
    if high <= low:
        return result
    level = (low+high)/2 if threshold is None else threshold
    rising = crossings(data.t, data.v, level)
    falling = crossings(data.t, data.v, level, "falling")
    result.update(samples=int(data.t.size), duration_s=float(data.t[-1]-data.t[0]),
                  sample_step_median_s=float(np.median(np.diff(data.t))), threshold_v=float(level),
                  rising_edges=int(rising.size), falling_edges=int(falling.size),
                  low_level_p5_v=float(low),high_level_p95_v=float(high),
                  amplitude_p95_p5_v=float(high-low),
                  overshoot_p95_percent=float(max(0,data.v.max()-high)/(high-low)*100),
                  undershoot_p5_percent=float(max(0,low-data.v.min())/(high-low)*100))
    if rising.size > 1:
        periods = np.diff(rising)
        period = np.median(periods)
        result.update(period_median_s=float(period), frequency_hz=float(1/period),
                      period_jitter_rms_s=float(np.std(periods)),
                      period_jitter_pp_s=float(np.ptp(periods)))
        idx=np.searchsorted(falling,rising,side="right")
        valid=idx<falling.size
        widths=falling[idx[valid]]-rising[valid]
        widths=widths[(widths>0)&(widths<period)]
        if widths.size:
            result["duty_cycle_percent"]=float(100*np.median(widths)/period)
    # Rise/fall 10-90% use paired monotonic threshold crossings within one edge.
    for prefix, direction in (("rise","rising"),("fall","falling")):
        a = low + (0.1 if direction=="rising" else 0.9)*(high-low)
        b = low + (0.9 if direction=="rising" else 0.1)*(high-low)
        starts = crossings(data.t,data.v,a,direction)
        ends = crossings(data.t,data.v,b,direction)
        idx=np.searchsorted(starts,ends)-1
        valid=idx>=0
        begin=starts[idx[valid]]
        end=ends[valid]
        opposite=crossings(data.t,data.v,(a+b)/2,
                           "falling" if direction=="rising" else "rising")
        interruptions=np.searchsorted(opposite,end)-np.searchsorted(opposite,begin,side="right")
        values=(end-begin)[interruptions==0]
        if values.size:
            result[prefix+"_10_90_s"]=float(np.median(values))
    return result


def align_first_edge(data, reference, threshold=None, ref_threshold=None, ref_hysteresis=0.):
    if data.kind != "waveform" or reference.kind != "waveform":
        raise ValueError("Sincronizarea necesita doua waveform-uri, nu histograme.")
    a = crossings(data.t+data.offset,data.v,
                  (np.percentile(data.v,5)+np.percentile(data.v,95))/2 if threshold is None else threshold)
    b = clock_crossings(reference.t+reference.offset,reference.v,
                  (np.percentile(reference.v,5)+np.percentile(reference.v,95))/2 if ref_threshold is None else ref_threshold,ref_hysteresis)
    if not a.size or not b.size:
        raise ValueError("Nu am gasit fronturi crescatoare la pragurile selectate.")
    return float(b[0]-a[0])


def align_signal_start_to_zero(data, threshold=None, hysteresis=.1):
    """Return a display offset that places the first detected waveform edge at t=0."""
    t=np.asarray(data.t,dtype=float)+float(data.offset)
    v=np.asarray(data.v,dtype=float)
    if t.size<2 or v.size!=t.size:
        raise ValueError("Waveform insuficient pentru detectarea inceputului.")
    low,high=np.percentile(v,[5,95])
    if not np.isfinite([low,high]).all() or high<=low:return -float(t[0])
    level=float((low+high)/2 if threshold is None else threshold)
    band=max(0.,float(hysteresis))*(high-low)
    lower,upper=level-band,level+band
    state=-1 if v[0]<=lower else 1 if v[0]>=upper else 0
    for i in range(1,len(v)):
        value=float(v[i])
        if state<0 and value>=upper or state>0 and value<=lower:
            denom=float(v[i]-v[i-1])
            edge=float(t[i-1]) if denom==0 else float(t[i-1]+(level-v[i-1])*(t[i]-t[i-1])/denom)
            return -edge
        if state==0:
            if value<=lower:state=-1
            elif value>=upper:state=1
    return -float(t[0])


def fold_points(data, ui, clock=None, divisions=1, clock_threshold=None, clock_hysteresis=0., clock_pll=None):
    if data.kind == "eye":
        return data.t+data.offset, data.v, data.w
    if not math.isfinite(ui) or ui <= 0:
        raise ValueError("Pentru eye din waveform seteaza un UI pozitiv.")
    t=data.t if data.offset==0 else data.t+data.offset
    if clock is None:
        if clock_pll is not None:raise ValueError("PLL extern necesita un canal Clock / referinta selectat.")
        return np.mod(t,ui), data.v, data.w
    if clock.kind != "waveform":
        raise ValueError("Clock-ul trebuie sa fie waveform.")
    level=(np.percentile(clock.v,5)+np.percentile(clock.v,95))/2 if clock_threshold is None else clock_threshold
    edges,_=external_clock_reference(clock,level,clock_hysteresis,clock_pll)
    if len(edges)<2:
        raise ValueError("Clock-ul necesita cel putin doua fronturi crescatoare.")
    if not isinstance(divisions,int) or divisions<1:
        raise ValueError("UI per perioada de clock trebuie sa fie intreg pozitiv.")
    starts=np.concatenate([edges[:-1]+(edges[1:]-edges[:-1])*k/divisions
                           for k in range(divisions)]+[edges[-1:]])
    starts.sort()
    keep=(t>=starts[0])&(t<starts[-1])
    if not keep.any():
        raise ValueError("Semnalul nu se suprapune in timp cu referinta clock.")
    idx=np.searchsorted(starts,t[keep],side="right")-1
    # Edge-referenced phase removes clock wander; it is not standards CDR.
    phase=(t[keep]-starts[idx])/(starts[idx+1]-starts[idx])*ui
    return phase,data.v[keep],data.w[keep]


def eye_histogram(t,v,w,bins=(512,256),discrete=True):
    positive=np.asarray(w)>0
    if not positive.any():
        raise ValueError("Eye-grid fara populatie nenula.")
    tx=np.asarray(t); vy=np.asarray(v); weights=np.asarray(w)
    if np.ptp(tx)<=0 or np.ptp(vy)<=0:
        raise ValueError("Eye-ul necesita cel putin doua coordonate distincte pe fiecare axa.")
    # Never upsample discrete grid axes into artificial empty histogram bins.
    if discrete:
        ux=np.unique(tx);uy=np.unique(vy)
        bins=(min(bins[0],len(ux)),min(bins[1],len(uy)))
        if len(ux)>1 and len(uy)>1 and len(ux)*len(uy)<=8388608 and \
                np.allclose(np.diff(ux),np.median(np.diff(ux)),rtol=1e-5,atol=1e-24) and \
                np.allclose(np.diff(uy),np.median(np.diff(uy)),rtol=1e-5,atol=1e-15):
            # Imported grid coordinates are CELL CENTRES, not outer edges.
            # Retain their physical bounds; fewer bins merge native neighbours.
            def edges(centres,count):
                middle=(centres[:-1]+centres[1:])/2
                native=np.r_[centres[0]-(centres[1]-centres[0])/2,middle,
                             centres[-1]+(centres[-1]-centres[-2])/2]
                return native[np.linspace(0,len(centres),int(count)+1,dtype=int)]
            hist,xe,ye=np.histogram2d(tx,vy,bins=(edges(ux,bins[0]),edges(uy,bins[1])),weights=weights)
            return hist.T,xe,ye
    hist,xe,ye=np.histogram2d(tx,vy,bins=bins,weights=weights)
    return hist.T,xe,ye


def eye_metrics(hist, xe, ye, center, vref=0.0, occupancy=1.0, period=None):
    """Observed opening only: gap at center/Vref, no BER extrapolation."""
    if not (xe[0]<=center<=xe[-1] and ye[0]<=vref<=ye[-1]):
        return {"eye_status":"Centrul sau Vref este in afara datelor."}
    col=min(len(xe)-2,max(0,np.searchsorted(xe,center,side="right")-1))
    row=min(len(ye)-2,max(0,np.searchsorted(ye,vref,side="right")-1))
    threshold=max(float(occupancy),np.finfo(float).tiny)
    occupied=hist>=threshold
    height=width=None
    if occupied[row,col]:
        height=width=0.0
    else:
        below=np.flatnonzero(occupied[:row,col])
        above=np.flatnonzero(occupied[row+1:,col])+row+1
        if below.size and above.size:
            height=max(0.0,float(ye[above[0]]-ye[below[-1]+1]))
        left=np.flatnonzero(occupied[row,:col])
        right=np.flatnonzero(occupied[row,col+1:])+col+1
        if left.size and right.size:
            width=max(0.0,float(xe[right[0]]-xe[left[-1]+1]))
        elif period is not None and np.any(occupied[row]):
            # A folded waveform is periodic: the next transition may lie just
            # beyond one displayed UI. Only use this for explicitly folded data.
            positions=np.flatnonzero(occupied[row])
            lower=xe[left[-1]+1] if left.size else xe[positions[-1]+1]-period
            upper=xe[right[0]] if right.size else xe[positions[0]]+period
            width=max(0.0,min(float(period),float(upper-lower)))
    return dict(eye_height_observed_v=height,eye_width_observed_s=width,
                eye_center_s=float(center),vref_v=float(vref),
                histogram_bins_x=hist.shape[1],histogram_bins_y=hist.shape[0],
                occupancy_threshold=float(occupancy),
                eye_status="Deschidere observata la rezolutia histogramei; fara estimare BER.")


def polygon_vertices(shape,width,height,center=0.,vref=0.):
    if width<=0 or height<=0 or not all(map(math.isfinite,[width,height,center,vref])):
        raise ValueError("Masca necesita latime si inaltime pozitive, finite.")
    if shape=="diamond":
        return np.array([[center-width/2,vref],[center,vref+height/2],
                         [center+width/2,vref],[center,vref-height/2]])
    return np.array([[center-width/2,vref-height/2],[center+width/2,vref-height/2],
                     [center+width/2,vref+height/2],[center-width/2,vref+height/2]])


def polygon_contains(t,v,vertices):
    vertices=np.asarray(vertices,dtype=float)
    if vertices.ndim!=2 or vertices.shape[1]!=2 or len(vertices)<3 or not np.isfinite(vertices).all():
        raise ValueError("Masca necesita minimum 3 varfuri finite [timp_s,tensiune_V].")
    origin=vertices.min(axis=0); scale=np.ptp(vertices,axis=0)
    if (scale<=0).any():
        raise ValueError("Masca trebuie sa aiba arie nenula.")
    p=(vertices-origin)/scale
    area=np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))
    if abs(area)<1e-14:
        raise ValueError("Masca degenerata sau auto-intersectata (arie nula).")
    x=(np.asarray(t)-origin[0])/scale[0]; y=(np.asarray(v)-origin[1])/scale[1]
    inside=np.zeros(x.shape,dtype=bool); boundary=inside.copy()
    for a,b in zip(p,np.roll(p,-1,axis=0)):
        dx,dy=b-a
        cross=(x-a[0])*dy-(y-a[1])*dx
        dot=(x-a[0])*dx+(y-a[1])*dy
        boundary |= (np.abs(cross)<=1e-12)&(dot>=-1e-12)&(dot<=dx*dx+dy*dy+1e-12)
        if dy:
            inside ^= ((a[1]>y)!=(b[1]>y)) & (x<(b[0]-a[0])*(y-a[1])/dy+a[0])
    return inside|boundary


def mask_metrics(t,v,w,vertices,continuous=False,ui=None):
    inside=polygon_contains(t,v,vertices)
    weights=np.asarray(w)
    hits=float(weights[inside].sum()); total=float(weights.sum())
    segments=0
    if continuous and len(t)>1:
        # Segment intersection detects a trace crossing a mask between samples.
        vertices=np.asarray(vertices)
        scale=np.ptp(vertices,axis=0); origin=vertices.min(axis=0)
        a=np.column_stack([t,v]); a=(a-origin)/scale
        p,q=a[:-1],a[1:]
        valid=np.ones(len(p),dtype=bool)
        if ui:
            valid &= np.abs(np.diff(t))<ui/2
        crossed=np.zeros(len(p),dtype=bool)
        for r,s in zip((vertices-origin)/scale,np.roll((vertices-origin)/scale,-1,axis=0)):
            d=q-p; e=s-r; den=d[:,0]*e[1]-d[:,1]*e[0]
            rp=r-p
            use=np.abs(den)>1e-15
            u=np.zeros_like(den); z=u.copy()
            u[use]=(rp[use,0]*e[1]-rp[use,1]*e[0])/den[use]
            z[use]=(rp[use,0]*d[use,1]-rp[use,1]*d[use,0])/den[use]
            crossed|=use&(u>=0)&(u<=1)&(z>=0)&(z<=1)&valid
        segments=int(crossed.sum())
    vertices=np.asarray(vertices)
    supported=weights>0
    covered=bool(supported.any() and
        np.min(t[supported])<=vertices[:,0].min() and np.max(t[supported])>=vertices[:,0].max() and
        np.min(v[supported])<=vertices[:,1].min() and np.max(v[supported])>=vertices[:,1].max())
    status="INTERSECTII" if hits>0 or segments else (
        "FARA INTERSECTII OBSERVATE" if covered else "NEDETERMINAT: masca depaseste suportul datelor")
    return dict(mask_status=status,mask_covered=covered,
                mask_population_hits=hits,mask_segment_hits=segments,
                mask_cell_fraction=float(hits/total) if total else None,
                mask_note="Fractie ponderata de celule/esantioane, NU BER; nu certifica standardul."),inside


def display_envelope(t,v,max_points=80000):
    """Reduce rendering only, retaining block extrema."""
    if len(t)<=max_points:
        return t,v
    size=math.ceil(len(t)/(max_points//2))
    xs=[]; ys=[]
    for i in range(0,len(t),size):
        values=v[i:i+size]
        indexes=sorted({i+int(np.argmin(values)),i+int(np.argmax(values))})
        xs.extend(t[indexes]); ys.extend(v[indexes])
    return np.asarray(xs),np.asarray(ys)
