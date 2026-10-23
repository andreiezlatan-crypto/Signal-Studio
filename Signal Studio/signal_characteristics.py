"""Observed characteristics; explicit timing models, no BER extrapolation."""
import numpy as np
from analysis_core import crossings, waveform_metrics, weighted_stats, SignalData, fold_points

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
                             clock=None, divisions=1, clock_threshold=None):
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
                try:phase,_,_=fold_points(edge_data,ui,clock,divisions,clock_threshold)
                except ValueError:phase=np.empty(0)
            else:phase=edges%ui
            spread=phase_spread(phase,np.ones(len(phase)),ui)
            if spread:
                result.update(ui_phase_jitter_pp_s=spread[0],ui_phase_jitter_rms_s=spread[1],
                              ui_phase_edges=int(len(phase)))
    result["timing_model"]=model
    return result


def eye_characteristics(hist,xe,ye,center,vref,ui=None):
    result={"eye_bin_time_s":float(np.max(np.diff(xe))),
            "eye_bin_voltage_v":float(np.max(np.diff(ye))),
            "eye_populated_cells":int(np.count_nonzero(hist)),
            "eye_total_population":float(hist.sum())}
    tx=(xe[:-1]+xe[1:])/2;vy=(ye[:-1]+ye[1:])/2
    if xe[0]<=center<=xe[-1]:
        col=min(hist.shape[1]-1,max(0,np.searchsorted(xe,center,side="right")-1))
        weights=hist[:,col];lo=vy<vref;hi=vy>=vref
        zero=distribution(vy[lo],weights[lo]);one=distribution(vy[hi],weights[hi])
        result["eye_center_population"]=float(weights.sum())
        if zero:result.update(eye_level_zero_v=zero[0],eye_noise_zero_rms_v=zero[1])
        if one:result.update(eye_level_one_v=one[0],eye_noise_one_rms_v=one[1])
        if zero and one:
            amplitude=one[0]-zero[0];noise=zero[1]+one[1]
            result.update(eye_amplitude_v=float(amplitude),eye_noise_sum_v=float(noise),
                          eye_q_factor=float(amplitude/noise) if noise>0 else None,
                          eye_height_3sigma_v=float(amplitude-3*noise))
    if ye[0]<=vref<=ye[-1]:
        row=min(hist.shape[0]-1,max(0,np.searchsorted(ye,vref,side="right")-1))
        weights=hist[row,:]
        result["eye_crossing_population"]=float(weights.sum())
        if ui and ui>0 and .9<=(xe[-1]-xe[0])/ui<=1.1:
            spread=phase_spread(tx,weights,ui)
            if spread:
                result.update(eye_hist_jitter_pp_s=spread[0],eye_hist_jitter_rms_s=spread[1])
    return result
