"""Effective Dual-Dirac timing model, distinct from voltage-Gaussian eye BER.

RJ is the common Gaussian sigma; DJ(delta-delta) is separation of two equally
weighted impulses, not a measurement of true bounded DJ or a causal partition.
"""
import numpy as np
from scipy.special import log_ndtr, ndtri, ndtri_exp, ndtr
from scipy.optimize import brentq, least_squares

REFERENCE='https://helpfiles.keysight.com/scopes/FlexDCA-UG/Content/Topics/Jitter-Mode/Theory/d_jitter_algorithm.htm'
SCOPE=('Effective Dual-Dirac model: equal-weight impulses convolved with Gaussian RJ. '
       'Timing-only NRZ, fixed ideal-UI reference; no CDR or voltage-noise contribution. '
       'Shaded areas are target-dependent jitter budgets, not exclusive RJ/DJ populations. '
       'Not measured BER, true bounded DJ, standards-specific separation or compliance.')


def _validate(rj,dj):
    if not np.isfinite([rj,dj]).all() or rj<=0 or dj<0:
        raise ValueError('Introdu RJ RMS > 0 si DJ delta-delta >= 0, sau estimeaza din waveform.')


def log_jitter_sf(t,rj,dj):
    _validate(rj,dj)
    t=np.asarray(t,dtype=float)
    return np.logaddexp(log_ndtr((-t-dj/2)/rj),log_ndtr((-t+dj/2)/rj))-np.log(2.)


def bathtub_log10(offset_s,ui_s,rj_s,dj_s,transition_density=.5):
    if not np.isfinite([ui_s,transition_density]).all() or ui_s<=0 or not 0<transition_density<=1:
        raise ValueError('UI sau densitate tranzitii invalida.')
    x=np.asarray(offset_s,dtype=float)
    if not np.isfinite(x).all():raise ValueError('Coordonate temporale invalide.')
    return (np.log(transition_density)+np.logaddexp(log_jitter_sf(ui_s/2+x,rj_s,dj_s),
                                                  log_jitter_sf(ui_s/2-x,rj_s,dj_s)))/np.log(10.)


def target_budget(rj_s,dj_s,target_log10,transition_density=.5):
    _validate(rj_s,dj_s)
    if not np.isfinite([target_log10,transition_density]).all() or not 0<transition_density<=1 or not target_log10<np.log10(transition_density):
        raise ValueError('Tinta BER trebuie sa fie sub densitatea tranzitiilor.')
    # Exact central-error quantile: BER(center) = 2*rho*survival(UI/2).
    logtail=target_log10*np.log(10)-np.log(2*transition_density)
    q=float(-ndtri_exp(logtail));upper=dj_s/2+q*rj_s
    # Scale the root variable to avoid an absolute seconds tolerance swallowing ps.
    radius=float(brentq(lambda z:float(log_jitter_sf(z*upper,rj_s,dj_s))-logtail,0,1,xtol=1e-13))*upper
    return dict(rj_rms_s=float(rj_s),dj_delta_delta_s=float(dj_s),
                tj_at_target_s=2*radius,rj_budget_each_side_s=radius-dj_s/2,
                target_log10=float(target_log10),transition_density=float(transition_density))


def fit_dual_dirac(tie_s,weights=None):
    """Unweighted chronological crossing errors; full empirical quantile fit.

    No claim of spectral RJ separation. The fit can allocate correlated/noise
    effects to effective RJ; sigma and separation are poorly identifiable when
    the two components overlap. Original samples are never modified/decimated.
    """
    tie=np.asarray(tie_s,dtype=float)
    probs=np.linspace(.001,.999,199)
    if weights is None:
        if tie.ndim!=1 or len(tie)<1000 or not np.isfinite(tie).all():
            raise ValueError('Estimarea RJ/DJ necesita minimum 1000 crossing-uri finite din waveform.')
        scale=float(np.std(tie));mean=float(np.mean(tie));quantile_values=np.quantile(tie,probs)
    else:
        weights=np.asarray(weights,dtype=float)
        if tie.ndim!=1 or tie.shape!=weights.shape or not np.isfinite(tie).all() or not np.isfinite(weights).all() or np.any(weights<0):raise ValueError('Distributie ponderata invalida.')
        positive=weights>0;tie=tie[positive];weights=weights[positive]
        if len(np.unique(tie))<8 or not weights.sum()>0:raise ValueError('Dispersie insuficienta pentru ajustarea automata a modelului eye.')
        mass=float(weights.sum());mean=float(np.dot(tie,weights)/mass)
        scale=float(np.sqrt(np.dot((tie-mean)**2,weights)/mass))
        order=np.argsort(tie);tie=tie[order];weights=weights[order]
        cdf=(np.cumsum(weights)-.5*weights)/mass
        quantile_values=np.interp(probs,cdf,tie)
    if not scale>0:raise ValueError('Dispersie temporala nerezolvata; nu se deduce RJ=0.')
    quantiles=(quantile_values-mean)/scale
    scores=ndtri(probs)
    def residual(params):
        c,a,s=params
        p=.5*ndtr((quantiles-c-a)/s)+.5*ndtr((quantiles-c+a)/s)
        return ndtri(np.clip(p,1e-12,1-1e-12))-scores
    candidates=[]
    for a in (.05,.6,.95):
        candidates.append(least_squares(residual,[0,a,np.sqrt(1-a*a)],bounds=([-2,0,.001],[2,3,3]),max_nfev=300))
    best=min(candidates,key=lambda fit:float(np.dot(fit.fun,fit.fun)))
    c,a,s=best.x
    if not best.success:raise ValueError('Ajustarea Dual-Dirac nu a convergat.')
    if s<=.00101:raise ValueError('RJ sub rezolutia ajustarii; extrapolarea nu este disponibila.')
    # Penalise a spurious split when an ordinary Gaussian explains quantiles as well.
    pure_error=float(np.mean((quantiles-scores)**2));fit_error=float(np.mean(best.fun**2))
    warnings=[]
    if pure_error<=fit_error*1.05 or a<.08:
        a=0.;s=1.;c=0.;warnings.append('DJ nerezolvat fata de modelul gaussian; DJ delta-delta afisat 0 este o limita a ajustarii, nu absenta demonstrata a DJ.')
    p=.5*ndtr((quantiles-c-a)/s)+.5*ndtr((quantiles-c+a)/s)
    discrepancy=float(np.max(np.abs(p-probs)))
    if discrepancy>.035:warnings.append('Distributia observata nu este bine descrisa de Dual-Dirac; extrapolarea poate fi eronata.')
    if weights is None and len(tie)<10000:warnings.append('Numar redus de crossing-uri pentru estimarea cozilor; valorile BER mici sunt extrapolari.')
    if weights is not None:warnings.append('Ajustare din populatia eye, ponderata de slew-rate si limitata de binning; nu este separare RJ/DJ masurata pe TIE.')
    if a<s:warnings.append('Componente suprapuse: separarea RJ/DJ este slab identificabila.')
    return dict(rj_rms_s=float(s*scale),dj_delta_delta_s=float(2*a*scale),
                fitted_center_s=float(mean+c*scale),crossings=int(len(tie)) if weights is None else None,
                observed_jitter_rms_s=scale,observed_jitter_pp_s=float(np.ptp(tie)),
                cdf_max_residual=discrepancy,warnings=warnings,
                method='Equal-weight, equal-sigma Dual-Dirac empirical-quantile fit; ideal UI, no CDR',
                reference=REFERENCE)


def estimate_waveform(t,v,ui_s,threshold_v,interpolation='pchip'):
    from .waveform_interpolation import WaveformInterpolator
    from .eye_waveform import phase_stats
    if not np.isfinite([ui_s,threshold_v]).all() or ui_s<=0:raise ValueError('UI sau prag invalid.')
    t=np.asarray(t);v=np.asarray(v)
    if len(t)!=len(v) or len(t)<3 or not np.isfinite(t).all() or not np.isfinite(v).all() or np.any(np.diff(t)<=0):
        raise ValueError('RJ/DJ necesita un waveform cronologic valid, nu celule Population.')
    curve=WaveformInterpolator(t,v,interpolation,max_gap=ui_s);curve.prepare_band(threshold_v,threshold_v)
    edges=np.sort(np.r_[curve.crossings(threshold_v),curve.crossings(threshold_v,'falling')])
    spread=phase_stats(edges,ui_s,float(t[0]))
    if spread is None:raise ValueError('Fazele crossing-urilor nu sunt concentrate; verifica UI. Nu se aplica CDR automat.')
    ideal_index=np.rint((edges-float(t[0])-spread[1])/ui_s)
    if np.any(np.diff(ideal_index)==0):
        raise ValueError('Crossing-uri repetate in acelasi UI: ringing sau UI nepotrivit. Separarea RJ/DJ automata este indisponibila.')
    result=fit_dual_dirac(spread[0]);result.update(ui_s=float(ui_s),threshold_v=float(threshold_v),interpolation=interpolation,
        samples=int(len(t)),phase_origin_s=float(t[0]+spread[1]),source='chronological waveform')
    centred=spread[0]-result['fitted_center_s']
    ordered=np.sort(centred);quantiles=np.unique(np.quantile(ordered,np.linspace(0,1,1025)))
    result['observed_tie']=dict(offset_s=quantiles.tolist(),cdf=(np.searchsorted(ordered,quantiles,side='right')/len(ordered)).tolist(),crossings=int(len(ordered)),method='Full crossing population CDF evaluated at quantiles; no tail extrapolation')
    return result


def estimate_eye_grid(hist,xe,ye,reference):
    """Automatic effective model on occupancy, explicitly not measured TIE RJ/DJ."""
    from .observed_bathtub import threshold_bathtub
    center=reference['center_s'];ui=reference['ui_s'];threshold=reference['threshold_v']
    observed=threshold_bathtub(hist,xe,ye,center_s=center,ui_s=ui,threshold_v=threshold,band_rows=reference['band_rows'])
    y=(ye[:-1]+ye[1:])/2;x=(xe[:-1]+xe[1:])/2
    low,high=observed['voltage_band_v'];profile=np.sum(np.asarray(hist)[(y>=low)&(y<high)],axis=0,dtype=float)
    positions=[];weights=[]
    for a,b,edge in [(center-ui,center,center-ui/2),(center,center+ui,center+ui/2)]:
        take=(x>=a)&(x<b)&(profile>0)
        positions.extend((x[take]-edge).tolist());weights.extend(profile[take].tolist())
    fit=fit_dual_dirac(np.asarray(positions),np.asarray(weights))
    resolution=float(np.median(np.diff(xe)))
    if fit['rj_rms_s']<resolution/2:raise ValueError('RJ este sub rezolutia temporala a grilei; curba observata ramane disponibila.')
    fit.update(ui_s=float(ui),threshold_v=float(threshold),source='eye occupancy proxy',
        method='Weighted equal-sigma Dual-Dirac fit of native threshold occupancy; not TIE',
        bin_resolution_s=resolution,band_rows=reference['band_rows'],population_weight=float(np.sum(weights)),
        analysis_reference=dict(reference))
    return fit
