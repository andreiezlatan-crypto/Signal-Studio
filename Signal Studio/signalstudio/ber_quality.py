"""Measured eye statistics and conservative asymmetric Gaussian tail diagnostics.

Q-scale fits are conditional Gaussian-tail extrapolations on binned occupancy.
No vendor algorithm, independent bit count, confidence interval or counted BER
is inferred from occupancy. Fits use occupied native bins, not fabricated points.
"""
import numpy as np
from scipy.special import ndtri, log_ndtr
from .observed_bathtub import threshold_bathtub

REFERENCE='https://www.teledynelecroy.com/doc/understanding-sda-ii-jitter-calculation-methods'
WINDOWS=((.01,.10),(.02,.15),(.04,.22),(.08,.30))


def _tail_fit(x,w,direction,dx):
    positive=w>0;x=x[positive];w=w[positive]
    mass=float(w.sum());result=dict(accepted=False,occupied_bins=int(len(x)),candidates=[],reason='too_few_native_bins')
    if len(x)<8:return result
    # Mid-cell plotting positions, with population weights kept unmodified.
    probabilities=((np.cumsum(w[::-1])[::-1]-.5*w) if direction=='left' else (np.cumsum(w)-.5*w))/mass
    sign=1. if direction=='left' else -1.
    origin=float(np.dot(x,w)/mass);candidates=[]
    for low,high in WINDOWS:
        take=(probabilities>=low)&(probabilities<=high)
        if np.count_nonzero(take)<5:continue
        q=-ndtri(probabilities[take]);values=(x[take]-origin)/dx
        if np.ptp(q)<.35:continue
        slope,intercept=np.polyfit(q,values,1);sigma=float(sign*slope*dx)
        if sigma<=dx*.75:continue
        residual=values-(slope*q+intercept);denom=float(np.sum((values-values.mean())**2))
        r2=1-float(np.sum(residual**2))/denom if denom>0 else 0.
        candidates.append(dict(probability_window=[low,high],native_points=int(take.sum()),
            sigma_s=sigma,mu_s=float(origin+intercept*dx),r_squared=r2,
            residual_rms_bins=float(np.sqrt(np.mean(residual**2))),
            residual_rms_sigma=float(np.sqrt(np.mean(residual**2))*dx/sigma)))
    result['candidates']=candidates
    if len(candidates)<2:result['reason']='insufficient_tail_support';return result
    if any(c['r_squared']<.90 or c['residual_rms_sigma']>.35 for c in candidates):
        result['reason']='non_gaussian_or_quantized_tail';return result
    eligible=[c for c in candidates if c['r_squared']>=.95 and c['residual_rms_sigma']<=.20]
    if len(eligible)<2:result['reason']='non_gaussian_or_quantized_tail';return result
    sigmas=np.array([c['sigma_s'] for c in eligible]);stability=float(np.ptp(sigmas)/np.median(sigmas))
    result['sigma_window_spread_relative']=stability
    if stability>.10:result['reason']='unstable_fit_window';return result
    # Pick a representative stable fit rather than the most optimistic sigma.
    median=float(np.median(sigmas));best=min(eligible,key=lambda c:abs(c['sigma_s']-median))
    result.update(best);result['accepted']=True;result['reason']='stable_conditional_gaussian_tail'
    result['fitted_sigma_range_s']=[float(sigmas.min()),float(sigmas.max())]
    result['minimum_nonzero_tail_probability']=float(np.min(probabilities[probabilities>0]))
    return result


def analyze_quality(hist,xe,ye,*,center_s,ui_s,threshold_v,band_rows=5):
    h=np.asarray(hist);xe=np.asarray(xe);ye=np.asarray(ye)
    observed=threshold_bathtub(h,xe,ye,center_s=center_s,ui_s=ui_s,threshold_v=threshold_v,band_rows=band_rows)
    x=(xe[:-1]+xe[1:])/2;y=(ye[:-1]+ye[1:])/2
    low,high=observed['voltage_band_v'];profile=np.sum(h[(y>=low)&(y<high)],axis=0,dtype=float)
    dx=float(np.median(np.diff(xe)));dy=float(np.median(np.diff(ye)))
    result=dict(method='Native-bin measurements plus inner-tail Q-scale diagnostics; occupancy is not TIE',
        reference=REFERENCE,histogram_shape=list(h.shape),time_step_s=dx,voltage_step_v=dy,
        population_weight=float(np.sum(h,dtype=float)),band_rows=observed['band_rows'],
        voltage_band_v=observed['voltage_band_v'],center_s=float(center_s),ui_s=float(ui_s),threshold_v=float(threshold_v),
        independent_bit_count=None,confidence_interval=None,tail_extrapolation_accepted=False,sides={},
        diagnostic_criteria=dict(minimum_occupied_bins=8,minimum_points_per_window=5,minimum_stable_windows=2,
            minimum_q_span=.35,minimum_r_squared=.95,maximum_residual_sigma=.20,maximum_sigma_window_spread=.10,
            minimum_sigma_in_time_bins=.75,maximum_band_sigma_change=.30,reject_window_r_squared_below=.90,reject_window_residual_sigma_above=.35,probability_windows=WINDOWS))
    for name,a,b in [('left',center_s-ui_s,center_s),('right',center_s,center_s+ui_s)]:
        take=(x>=a)&(x<b);xx=x[take];w=profile[take];mass=float(w.sum());keep=w>0
        q=np.interp([.01,.1,.5,.9,.99],(np.cumsum(w[keep])-.5*w[keep])/mass,xx[keep])
        origin=float(np.dot(xx,w)/mass)
        side=dict(population_weight=mass,occupied_bins=int(keep.sum()),median_s=float(q[2]),
            observed_rms_s=float(np.sqrt(np.dot((xx-origin)**2,w)/mass)),observed_peak_to_peak_s=float(xx[keep][-1]-xx[keep][0]+dx),
            percentile_01_s=float(q[0]),percentile_99_s=float(q[-1]),
            width_10_90_s=float(q[3]-q[1]),
            support_s=[float(xx[keep][0]-dx/2),float(xx[keep][-1]+dx/2)],
            tail_fit=_tail_fit(xx,w,name,dx))
        result['sides'][name]=side
    left=result['sides']['left'];right=result['sides']['right']
    result['median_edge_spacing_s']=right['median_s']-left['median_s']
    result['observed_opening_01_99_s']=max(0.,right['percentile_01_s']-left['percentile_99_s'])
    result['tail_extrapolation_accepted']=all(side['tail_fit']['accepted'] for side in (left,right))
    if result['tail_extrapolation_accepted'] and left['tail_fit']['mu_s']>=right['tail_fit']['mu_s']:
        result['tail_extrapolation_accepted']=False
    # Sensitivity uses separate raw voltage bands; it is a diagnostic, not a CI.
    variations=[]
    for rows in sorted(set([max(1,band_rows-2),min(31,band_rows+4)])):
        try:
            other=threshold_bathtub(h,xe,ye,center_s=center_s,ui_s=ui_s,threshold_v=threshold_v,band_rows=rows)
            variations.append(dict(rows=rows,sigma_left_s=other['sides'][0]['sigma_s'],sigma_right_s=other['sides'][1]['sigma_s']))
        except ValueError:pass
    result['band_sensitivity']=variations
    base=observed['sides'];changes=[]
    for other in variations:
        for i,key in enumerate(('sigma_left_s','sigma_right_s')):
            if base[i]['sigma_s']>0:changes.append(abs(other[key]/base[i]['sigma_s']-1))
    result['maximum_band_sigma_change_relative']=float(max(changes,default=0.))
    if result['maximum_band_sigma_change_relative']>.30:
        result['tail_extrapolation_accepted']=False;result['quality_status']='sensitive_to_voltage_band'
    elif result['tail_extrapolation_accepted']:result['quality_status']='stable_tail_fit_under_gaussian_assumption'
    else:result['quality_status']='observed_only_insufficient_or_unstable_tails'
    return result


def extrapolated_bathtub(quality,time_s,density=.5):
    """Stable per-side log probabilities; only if both diagnostics permit a model."""
    if not quality['tail_extrapolation_accepted']:raise ValueError('Extrapolarea nu este sustinuta de calitatea cozilor observate.')
    t=np.asarray(time_s,dtype=float)
    left=quality['sides']['left']['tail_fit'];right=quality['sides']['right']['tail_fit']
    if not 0<density<=1:raise ValueError('Densitate tranzitii invalida.')
    ll=np.log(density)+log_ndtr((left['mu_s']-t)/left['sigma_s'])
    rr=np.log(density)+log_ndtr((t-right['mu_s'])/right['sigma_s'])
    return dict(total=np.logaddexp(ll,rr)/np.log(10.),left=ll/np.log(10.),right=rr/np.log(10.))


def target_measurements(quality,target_log10,density=.5):
    """Conditional optimum and timing opening, computed from the accepted model."""
    from scipy.optimize import minimize_scalar,brentq
    if not quality['tail_extrapolation_accepted']:return None
    left=quality['sides']['left']['tail_fit']['mu_s'];right=quality['sides']['right']['tail_fit']['mu_s']
    span=right-left
    if not span>0:return None
    def probability(u):return float(extrapolated_bathtub(quality,left+u*span,density)['total'])
    optimum=minimize_scalar(probability,bounds=(0,1),method='bounded',options={'xatol':1e-12})
    u=float(optimum.x);minimum=probability(u)
    result=dict(sampling_time_s=float(left+u*span),minimum_log10_ber=minimum,target_log10=float(target_log10),
        opening_at_target_s=0.,left_target_time_s=None,right_target_time_s=None,
        scope='Conditional Gaussian inner-tail model only; not counted BER or compliance')
    if minimum<target_log10 and probability(0)>target_log10 and probability(1)>target_log10:
        a=brentq(lambda x:probability(x)-target_log10,0,u,xtol=1e-12)
        b=brentq(lambda x:probability(x)-target_log10,u,1,xtol=1e-12)
        result.update(opening_at_target_s=float((b-a)*span),left_target_time_s=float(left+a*span),right_target_time_s=float(left+b*span))
    return result
