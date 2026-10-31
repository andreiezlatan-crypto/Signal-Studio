"""Observed characteristics; explicit timing models, no BER extrapolation."""
import numpy as np
from .analysis_core import crossings, waveform_metrics, weighted_stats, SignalData, fold_points

MODELS=["General / fara model", "Clock / periodic", "Date NRZ (UI configurat)"]


def distribution(values, weights):
    keep=np.asarray(weights)>0
    x=np.asarray(values)[keep];w=np.asarray(weights)[keep]
    if not x.size:return None
    mean=float(np.average(x,weights=w))
    return mean,float(np.sqrt(np.average((x-mean)**2,weights=w)))


def phase_spread(phase, weights, ui):
    """Circular phase statistics, only when a single concentrated crossing exists."""
    keep=np.asarray(weights)>0
    p=np.asarray(phase)[keep];w=np.asarray(weights)[keep]
    if len(p)<2 or ui<=0:return None
    z=np.average(np.exp(2j*np.pi*p/ui),weights=w)
    if abs(z)<.7:return None
    center=np.angle(z)*ui/(2*np.pi)
    residual=(p-center+ui/2)%ui-ui/2
    if np.ptp(residual)>=ui/2:return None
    return float(np.ptp(residual)),distribution(residual,w)[1]


def waveform_characteristics(data, threshold=0., ui=None, model=MODELS[0],
                             clock=None, divisions=1, clock_threshold=None, clock_hysteresis=0., clock_pll=None):
    result=waveform_metrics(data,threshold)
    t,v=data.t,data.v
    # Capture metadata is available even for a DC or very short waveform.
    result.update(samples=int(len(t)),threshold_v=float(threshold),
                  duration_s=float(t[-1]-t[0]) if len(t)>1 else 0.,
                  ac_rms_v=result.get("std_v"),
                  mean_abs_v=float(np.mean(np.abs(v))),
                  crest_factor=float(np.max(np.abs(v))/result["rms_v"]) if result.get("rms_v",0)>0 else None)
    if len(t)<2:return result
    dt=np.diff(t)
    result.update(sample_step_min_s=float(dt.min()),sample_step_max_s=float(dt.max()),
                  sample_step_median_s=float(np.median(dt)),sample_rate_median_hz=float(1/np.median(dt)))
    rising=crossings(t,v,threshold);falling=crossings(t,v,threshold,"falling")
    result.update(rising_edges=int(len(rising)),falling_edges=int(len(falling)))
    if len(rising)>1:
        intervals=np.diff(rising)
        result.update(period_min_s=float(intervals.min()),period_max_s=float(intervals.max()),
                      period_mean_s=float(intervals.mean()))
        if len(intervals)<2:
            result.pop("period_jitter_pp_s",None);result.pop("period_jitter_rms_s",None)
        if len(intervals)>1:
            cc=np.diff(intervals)
            result.update(cycle_jitter_pp_s=float(np.ptp(cc)),cycle_jitter_rms_s=float(np.std(cc)),
                          cycle_jitter_peak_s=float(np.max(np.abs(cc))))
        if model==MODELS[1] and len(rising)>=3:
            n=np.arange(len(rising),dtype=float);n-=n.mean()
            relative=rising-rising[0]
            period=float(np.dot(n,relative)/np.dot(n,n))
            error=relative-(relative.mean()+period*n)
            result.update(tie_fitted_pp_s=float(np.ptp(error)),tie_fitted_rms_s=float(np.std(error)),
                          fitted_clock_period_s=period,fitted_clock_frequency_hz=1/period,
                          tie_edges=int(len(rising)))
    for name,starts,ends in (("positive",rising,falling),("negative",falling,rising)):
        idx=np.searchsorted(ends,starts,side="right");valid=idx<len(ends)
        starts=starts[valid];idx=idx[valid]
        if starts.size:
            widths=ends[idx]-starts
            # Keep only immediately adjacent opposite edges.
            next_start=np.searchsorted(starts,ends[idx],side="right")-1
            widths=widths[next_start==np.arange(len(starts))]
            if widths.size:
                result.update({name+"_pulse_median_s":float(np.median(widths)),
                               name+"_pulse_min_s":float(widths.min()),name+"_pulse_max_s":float(widths.max())})
    if t[-1]>t[0]:
        a,b=v[:-1],v[1:]
        fraction=np.where((a>=threshold)&(b>=threshold),1.,0.)
        cross=(a<threshold)&(b>=threshold)|(a>threshold)&(b<=threshold)
        split=np.zeros(len(a));np.divide(threshold-a,b-a,out=split,where=cross)
        fraction[cross]=np.where(b[cross]>a[cross],1-split[cross],split[cross])
        result["time_high_percent"]=float(100*np.dot(dt,fraction)/(t[-1]-t[0]))
    if model==MODELS[2] and ui and ui>0:
        edges=np.sort(np.concatenate([rising,falling]))+data.offset
        if len(edges)>=3:
            if clock is not None and clock is not data:
                edge_data=SignalData("edges","","waveform",edges,np.zeros(len(edges)),np.ones(len(edges)))
                try:phase,_,_=fold_points(edge_data,ui,clock,divisions,clock_threshold,clock_hysteresis,clock_pll)
                except ValueError:phase=np.empty(0)
            else:phase=edges%ui
            spread=phase_spread(phase,np.ones(len(phase)),ui)
            if spread:
                result.update(ui_phase_jitter_pp_s=spread[0],ui_phase_jitter_rms_s=spread[1],
                              ui_phase_edges=int(len(phase)))
    result["timing_model"]=model
    return result


def eye_characteristics(hist,xe,ye,center,vref,ui=None):
    """NRZ histogram estimates using the published AEDT vertical aperture.

    Partial columns contribute by overlap (piecewise uniform within each cell).
    Native sampling/binning and AEDT's undocumented crossing refinement remain
    sources of uncertainty. Never use display smoothing or a target screenshot.
    """
    hist=np.asarray(hist,dtype=float);xe=np.asarray(xe);ye=np.asarray(ye)
    result={"eye_bin_time_s":float(np.max(np.diff(xe))),
            "eye_bin_voltage_v":float(np.max(np.diff(ye))),
            "eye_populated_cells":int(np.count_nonzero(hist)),
            "eye_total_population":float(hist.sum()),
            "eye_statistics_method":"Histograma nativa; fereastra 40-60% UI; Vref si centru configurate. Estimare, fara rafinarea interna AEDT.",
            "eye_rise_20_80_s":None,"eye_fall_80_20_s":None,
            "eye_transition_status":"Histograma nu pastreaza ordinea fronturilor; pentru rise/fall 20-80% este necesar waveform cronologic."}
    tx=(xe[:-1]+xe[1:])/2;vy=(ye[:-1]+ye[1:])/2
    if xe[0]<=center<=xe[-1]:
        col=min(hist.shape[1]-1,max(0,np.searchsorted(xe,center,side="right")-1))
        result["eye_center_population"]=float(hist[:,col].sum())
        if ui is not None and np.isfinite(ui) and ui>0:
            left,right=center-.1*ui,center+.1*ui
            result.update(eye_window_start_s=float(left),eye_window_end_s=float(right))
            if left>=xe[0] and right<=xe[-1]:
                fraction=np.maximum(0.,np.minimum(xe[1:],right)-np.maximum(xe[:-1],left))/np.diff(xe)
                weights=hist@fraction
            else:
                weights=np.zeros(len(vy))
                result["eye_statistics_method"]="Fereastra 40-60% UI nu este complet acoperita; nivelurile statistice nu sunt calculate."
        else:
            weights=hist[:,col]
            result["eye_statistics_method"]="Estimare punctuala la centru; UI lipsa, fara fereastra 40-60%."
        result["eye_window_population"]=float(weights.sum())
        lo=vy<vref;hi=vy>=vref
        zero=distribution(vy[lo],weights[lo]);one=distribution(vy[hi],weights[hi])
        if zero:result.update(eye_level_zero_v=zero[0],eye_noise_zero_rms_v=zero[1])
        if one:result.update(eye_level_one_v=one[0],eye_noise_one_rms_v=one[1])
        if zero and one:
            amplitude=one[0]-zero[0];noise=zero[1]+one[1]
            result.update(eye_amplitude_v=float(amplitude),eye_noise_sum_v=float(noise),
                          eye_q_factor=float(amplitude/noise) if noise>0 else None,
                          eye_height_3sigma_v=float(amplitude-3*noise),
                          eye_opening_factor=float((amplitude-noise)/amplitude) if amplitude>0 else None)
    if ye[0]<=vref<=ye[-1]:
        row=min(hist.shape[0]-1,max(0,np.searchsorted(ye,vref,side="right")-1))
        weights=hist[row,:]
        result["eye_crossing_population"]=float(weights.sum())
        if ui and np.isfinite(ui) and ui>0:
            span=xe[-1]-xe[0]
            if .9<=span/ui<=1.1:
                spread=phase_spread(tx,weights,ui)
                if spread:
                    result.update(eye_hist_jitter_pp_s=spread[0],eye_hist_jitter_rms_s=spread[1],
                                  eye_width_3sigma_s=float(ui-6*spread[1]))
            elif span>=1.5*ui:
                # Separate the two actual crossings surrounding the configured eye.
                # Cropped/incomplete or diffuse clusters are not silently extrapolated.
                groups=[]
                for expected in (center-ui/2,center+ui/2):
                    a,b=expected-ui/4,expected+ui/4
                    if a<xe[0] or b>xe[-1]:break
                    keep=(tx>=a)&(tx<b)&(weights>0)
                    if not np.any(keep):break
                    values=tx[keep];w=weights[keep];mean,sigma=distribution(values,w)
                    groups.append((values,w,mean,sigma))
                if len(groups)==2:
                    l,r=groups
                    separation=r[2]-l[2]
                    if .5*ui<separation<1.5*ui:
                        residual=np.r_[l[0]-l[2],r[0]-r[2]];w=np.r_[l[1],r[1]]
                        rms=distribution(residual,w)[1]
                        result.update(eye_hist_jitter_pp_s=float(np.ptp(residual)),
                                      eye_hist_jitter_rms_s=float(rms),
                                      eye_width_3sigma_s=float(separation-3*(l[3]+r[3])),
                                      eye_crossing_left_s=float(l[2]),eye_crossing_right_s=float(r[2]))
    rms=result.get("eye_hist_jitter_rms_s")
    if rms is not None:
        if rms<result["eye_bin_time_s"]/2:
            # Concentration in one or two cells can falsely suggest almost zero
            # jitter. The original within-cell crossing coordinates are lost.
            result.update(eye_hist_jitter_pp_s=None,eye_hist_jitter_rms_s=None,eye_width_3sigma_s=None,
                          eye_timing_status="Rezolutie X insuficienta: dispersia centrelor bin-urilor este sub jumatate de bin. Pentru jitter si width 3-sigma foloseste waveform-ul original; netezirea nu recupereaza timpii.")
        else:
            result["eye_timing_status"]="Estimare pe centrele bin-urilor la Vref; incertitudine temporala de ordinul unui bin, fara rafinarea AEDT."
    else:
        result["eye_timing_status"]="Crossing-uri complete/concentrate indisponibile la Vref si UI configurate."
    return result


def eye_transition_times(t,v,level_zero,level_one,ui,crossing_fn=None):
    """Chronological 20/80 threshold crossings, mean time of complete edges.

    This is an explicit interpolated-waveform estimate, not AEDT histogram
    refinement. Incomplete excursions and edges longer than one UI are excluded.
    """
    result={}
    find_crossings=crossing_fn or crossings
    if not level_one>level_zero or not ui>0:return result
    low=level_zero+.2*(level_one-level_zero);high=level_zero+.8*(level_one-level_zero)
    for key,start,end,direction in (("eye_rise_20_80_s",low,high,"rising"),
                                    ("eye_fall_80_20_s",high,low,"falling")):
        starts=find_crossings(t,v,start,direction);ends=find_crossings(t,v,end,direction)
        indices=np.searchsorted(ends,starts,side="right");valid=indices<len(ends)
        starts=starts[valid];indices=indices[valid]
        if len(starts):
            durations=ends[indices]-starts
            # Only the last start before a completion belongs to that edge.
            unique=np.r_[indices[1:]!=indices[:-1],True]
            reverse=find_crossings(t,v,start,"falling" if direction=="rising" else "rising")
            reverse_idx=np.searchsorted(reverse,starts,side="right")
            next_reverse=np.full(len(starts),np.inf)
            keep=reverse_idx<len(reverse);next_reverse[keep]=reverse[reverse_idx[keep]]
            durations=durations[unique&(durations<=ui)&(ends[indices]<=next_reverse)]
            if len(durations):result[key]=float(durations.mean())
    result["eye_transition_status"]="Waveform cronologic; medie crossing-uri interpolate 20-80%, fara histogramele interne AEDT."
    return result
