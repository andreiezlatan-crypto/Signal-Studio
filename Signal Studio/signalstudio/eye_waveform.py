"""NRZ eye measurements on original, chronological SI samples.

No screenshot constants, no display smoothing, no resampling/decimation. Voltage
statistics count all original samples in the middle 20% of each UI. Timing uses
explicit linear or shape-preserving PCHIP interpolation. This explicit method is not AEDT's private
horizontal-strip/refinement algorithm.
"""
from dataclasses import dataclass,field
import threading
import numpy as np
from .signal_characteristics import eye_transition_times
from .waveform_interpolation import WaveformInterpolator


def phase_stats(edges,ui,origin):
    if len(edges)<2:return None
    vector=np.mean(np.exp(2j*np.pi*np.remainder(edges-origin,ui)/ui))
    if abs(vector)<.7:return None
    middle=np.angle(vector)*ui/(2*np.pi)
    residual=(edges-origin-middle+ui/2)%ui-ui/2
    if np.ptp(residual)>=ui/2:return None
    # The circular mean only chooses the unwrap branch. AEDT-style histogram
    # moments need the arithmetic mean of that concentrated distribution.
    shift=float(residual.mean())
    return residual-shift,middle+shift


def auto_crossing(t,v,ui,origin,curve=None):
    """Find the intersection of mean rising/falling phase curves.

    Independent NRZ estimator, not a reproduction of AEDT's internal algorithm.
    Bracket by the observed amplitude; retain manual/midrange on failure. Never
    adjust references using an external result or minimise jitter to fit one.
    """
    from scipy.optimize import brentq
    low,high=float(v.min()),float(v.max());mid=(low+high)/2
    if high<=low:return mid,False
    if curve is None:curve=WaveformInterpolator(t,v,max_gap=ui)
    curve.prepare_band(mid-.15*(high-low),mid+.15*(high-low))
    def difference(level):
        r=phase_stats(curve.crossings(level),ui,origin)
        f=phase_stats(curve.crossings(level,'falling'),ui,origin)
        if r is None or f is None:raise ValueError('Faze crossing dispersate; verifica UI.')
        # Unwrap both means around the initial transition phase.
        return float((r[1]-f[1]+ui/2)%ui-ui/2)/ui
    a=mid-.15*(high-low);b=mid+.15*(high-low)
    try:
        return float(brentq(difference,a,b,xtol=max((high-low)*1e-10,1e-14))),True
    except (ValueError,RuntimeError):return mid,False


def measure_waveform_eye(t,v,ui,*,origin=0.,center=None,vref=None,auto=True,interpolation="linear"):
    t=np.asarray(t);v=np.asarray(v)
    if len(t)<3 or len(t)!=len(v) or not np.isfinite(ui) or ui<=0:
        raise ValueError('Waveform/UI insuficiente pentru masuratori eye.')
    # Source loading validates monotonic timestamps and finite samples.
    if not np.isfinite(t).all() or not np.isfinite(v).all() or np.any(np.diff(t)<=0):
        raise ValueError('Waveform-ul trebuie sa fie finit si strict cronologic.')
    if (t[-1]-t[0])/ui>4*len(t):raise ValueError('UI prea mic fata de rezolutia temporala a waveform-ului.')
    curve=WaveformInterpolator(t,v,interpolation,max_gap=ui)
    status='Referinte manuale.';converged=False
    if auto:
        vref,converged=auto_crossing(t,v,ui,origin,curve)
        status='Crossing automat: intersectia fazelor medii rising/falling.' if converged else 'Crossing automat indisponibil; Vref min/max, verifica UI.'
    elif vref is None:vref=float((v.min()+v.max())/2)
    rising=curve.crossings(vref);falling=curve.crossings(vref,'falling')
    edges=np.sort(np.r_[rising,falling]);spread=phase_stats(edges,ui,origin)
    result=dict(eye_rise_20_80_s=None,eye_fall_80_20_s=None,
                eye_hist_jitter_pp_s=None,eye_hist_jitter_rms_s=None,eye_width_3sigma_s=None,
                eye_width_observed_s=None,eye_height_observed_v=None,
                eye_statistics_method='Waveform original, fara binning: esantioane din 40-60% UI; crossing-uri interpolate liniar. Nu este algoritmul intern AEDT.',
                eye_reference_status=status,eye_crossing_amplitude_v=float(vref),
                eye_source_samples=int(len(t)),eye_crossing_edges=int(len(edges)),eye_interpolation=interpolation)
    if interpolation=='pchip':
        result['eye_statistics_method']='Waveform original: esantioane 40-60% UI; crossing si measurement point PCHIP, fara overshoot. Nu este algoritmul intern AEDT.'
    if spread is None:
        result['eye_timing_status']='Fazele crossing-urilor nu sunt concentrate; verifica UI si sincronizarea.'
        return result
    residual,phase=spread
    if center is None:center=ui/2
    if auto:
        # Select the opening nearest the configured centre, without changing UI.
        center+=(phase+ui/2-center+ui/2)%ui-ui/2
    result.update(eye_center_s=float(center),vref_v=float(vref),
                  eye_window_start_s=float(center-.1*ui),eye_window_end_s=float(center+.1*ui),
                  eye_hist_jitter_pp_s=float(np.ptp(residual)),eye_hist_jitter_rms_s=float(np.std(residual)),
                  eye_width_3sigma_s=float(ui-6*np.std(residual)),
                  eye_width_observed_s=float(max(0.,ui-np.ptp(residual))),
                  eye_timing_status='Crossing-uri interpolate pe esantioanele originale; fara cuantizarea Population. Banda orizontala = prag exact (latime zero).')
    if interpolation=='pchip':result['eye_timing_status']='Crossing-uri PCHIP pe esantioanele originale; prag exact (banda zero). Interpolarea nu recupereaza informatia lipsa din export.'
    # A standard NRZ eye pools every UI, not alternate even/odd bit subsets.
    moments=np.zeros((2,3));minimum=[-np.inf,np.inf];selected=0
    for start in range(0,len(t),250000):
        tt=t[start:start+250000];vv=v[start:start+250000]
        rel=(tt-origin-center+ui/2)%ui-ui/2
        window=vv[np.abs(rel)<=.1*ui]
        selected+=len(window)
        for state,values in enumerate((window[window<vref],window[window>=vref])):
            if len(values):
                count=len(values);mean=float(values.mean());dev=values-mean;m2=float(np.dot(dev,dev))
                old_count,old_mean,old_m2=moments[state];total=old_count+count;delta=mean-old_mean
                moments[state]=[total,old_mean+delta*count/total,old_m2+m2+delta*delta*old_count*count/total]
    if np.all(moments[:,0]>0):
        mean=moments[:,1];sigma=np.sqrt(np.maximum(0,moments[:,2]/moments[:,0]))
        amplitude=float(mean[1]-mean[0]);noise=float(sigma.sum())
        result.update(eye_level_zero_v=float(mean[0]),eye_level_one_v=float(mean[1]),
                      eye_noise_zero_rms_v=float(sigma[0]),eye_noise_one_rms_v=float(sigma[1]),
                      eye_amplitude_v=amplitude,eye_height_3sigma_v=float(amplitude-3*noise),
                      eye_noise_sum_v=noise,eye_q_factor=float(amplitude/noise) if noise>0 else None,
                      eye_opening_factor=float(1-noise/amplitude) if amplitude>0 else None,
                      eye_window_population=int(selected))
        curve.prepare_band(float(mean[0])+.2*amplitude,float(mean[0])+.8*amplitude)
        result.update(eye_transition_times(t,v,float(mean[0]),float(mean[1]),ui,
            crossing_fn=lambda tt,vv,level,edge="rising":curve.crossings(level,edge)))
        if interpolation=="pchip":result["eye_transition_status"]="Waveform cronologic; medie crossing-uri 20-80% PCHIP, fara histogramele interne AEDT."
    # Interpolate at each actual measurement instant, never at a bin centre.
    first=int(np.ceil((t[0]-origin-center)/ui));last=int(np.floor((t[-1]-origin-center)/ui))
    for offset in range(first,last+1,250000):
        queries=origin+center+np.arange(offset,min(offset+250000,last+1))*ui
        values=curve.evaluate(queries);zero=values[values<vref];one=values[values>=vref]
        if len(zero):minimum[0]=max(minimum[0],float(zero.max()))
        if len(one):minimum[1]=min(minimum[1],float(one.min()))
    if np.isfinite(minimum).all():result['eye_height_observed_v']=float(max(0.,minimum[1]-minimum[0]))
    result['eye_crossing_left_s']=float(center-ui/2)
    result['eye_crossing_right_s']=float(center+ui/2)
    return result


@dataclass
class WaveformEyeSource:
    t:np.ndarray
    v:np.ndarray
    origin:float=0.
    transition_x:float=0.
    ui:float|None=None
    path:str=''
    verification:str='Waveform cronologic incarcat direct.'
    cache:dict=field(default_factory=dict)
    lock:object=field(default_factory=threading.RLock,repr=False)

    def measure(self,ui,center,vref,auto=True,interpolation="linear"):
        if self.ui is not None and not np.isclose(ui,self.ui,rtol=1e-9,atol=0.):
            raise ValueError('UI difera de cel folosit la Population; regenereaza grila pentru alt UI.')
        # Convert plot coordinates to source phase coordinates; display shifts
        # and channel offsets are applied by the caller, never to source arrays.
        phase_center=center-self.transition_x
        key=(float(ui),float(phase_center) if not auto else None,float(vref) if not auto else None,bool(auto),interpolation)
        with self.lock:
            if key not in self.cache:
                value=measure_waveform_eye(self.t,self.v,ui,origin=self.origin,center=phase_center,vref=vref,auto=auto,interpolation=interpolation)
                # Keep automatic centres in the same visible periodic opening.
                self.cache[key]=value
                if len(self.cache)>8:self.cache.pop(next(iter(self.cache)))
            out=dict(self.cache[key])
        if auto and out.get('eye_center_s') is not None:
            target=phase_center
            delta=round((target-out['eye_center_s'])/ui)*ui
        else:delta=0.
        for key in ('eye_center_s','eye_window_start_s','eye_window_end_s','eye_crossing_left_s','eye_crossing_right_s'):
            if key in out:out[key]+=self.transition_x+delta
        out['eye_measurement_source']=self.verification+' '+self.path
        return out
