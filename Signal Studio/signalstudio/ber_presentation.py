"""Separate observed occupancy, supported tail fits and exploratory model previews.

A model preview never upgrades a failed diagnostic or creates measured events.
"""
import numpy as np
from .ber_quality import extrapolated_bathtub
from .jitter_ber import estimate_eye_grid,log_jitter_sf


def bathtub_model(hist,xe,ye,observed,quality,times):
    if quality['tail_extrapolation_accepted']:
        curves=extrapolated_bathtub(quality,times)
        return dict(kind='conditional_gaussian_tails',diagnostics_supported=True,
            scope='Conditional Gaussian tails supported by the configured diagnostics; not measured BER',
            curves=curves,fit=None,error=None)
    reference=dict(center_s=observed['center_s'],ui_s=observed['ui_s'],threshold_v=observed['threshold_v'],
        band_rows=observed['band_rows'])
    try:fit=estimate_eye_grid(hist,xe,ye,reference)
    except (ValueError,RuntimeError,FloatingPointError) as exc:
        return dict(kind='unavailable',diagnostics_supported=False,curves=None,fit=None,error=str(exc))
    # The fitted common timing offset is kept, not discarded to force symmetry
    # around the user-selected geometric centre.
    centre=observed['center_s']+fit['fitted_center_s'];offset=np.asarray(times)-centre
    rj=fit['rj_rms_s'];dj=fit['dj_delta_delta_s'];ui=observed['ui_s'];density=observed['transition_density']
    left=np.log(density)+log_jitter_sf(ui/2+offset,rj,dj)
    right=np.log(density)+log_jitter_sf(ui/2-offset,rj,dj)
    return dict(kind='exploratory_dual_dirac',diagnostics_supported=False,
        scope='Exploratory occupancy-fitted Dual-Dirac preview; rejected tail diagnostics remain rejected; not validated BER',
        curves=dict(total=np.logaddexp(left,right)/np.log(10.),left=left/np.log(10.),right=right/np.log(10.)),
        fit=fit,error=None)


def observed_limits(observed):
    times=np.asarray(observed['time_s']);logs=np.asarray(observed['log10_proxy']);centre=observed['center_s']
    result=[]
    for direction in ('left','right'):
        valid=np.isfinite(logs)&(times<centre if direction=='left' else times>centre)
        idx=np.flatnonzero(valid)
        if not len(idx):continue
        end=int(idx[-1] if direction=='left' else idx[0])
        result.append(dict(side=direction,time_s=float(times[end]),log10_probability=float(logs[end])))
    return result
