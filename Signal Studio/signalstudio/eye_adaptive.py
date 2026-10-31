"""Heuristic display-background separation; never a physical noise estimate."""
import numpy as np
from scipy.ndimage import gaussian_filter,gaussian_filter1d


def column_threshold(values):
    """Otsu split of active density levels, not voltage/sample populations.

    Ignore empty export margins. No split is inferred from a constant column.
    A class split does not prove that the lower class is acquisition noise.
    """
    peak=float(values.max())
    if peak<=0:return 0.
    active=values[values>peak*.03]
    if active.size<2 or np.ptp(active)<=peak*1e-6:return 0.
    hist,edges=np.histogram(active,bins=64)
    levels=(edges[:-1]+edges[1:])*.5
    probabilities=hist.astype(float)/hist.sum()
    weight=np.cumsum(probabilities);moment=np.cumsum(probabilities*levels)
    denominator=weight*(1-weight)
    score=np.divide((moment[-1]*weight-moment)**2,denominator,
                    out=np.zeros_like(weight),where=denominator>1e-8)
    if not np.any(score>0):return 0.
    return float(levels[np.argmax(score)])


def adaptive_background(raw,strength,background):
    """Smooth population stripes, estimate/smooth a local split, soft-subtract.

    Kept distributions stay on their original X/Y coordinates. This can remove
    real rare events or parts of wide rails; validation always uses native data.
    No peaks are linked and no ideal eye or missing population is generated.
    """
    amount=strength/100
    sy=max(.35,(1+5*amount)*raw.shape[0]/1024)
    sx=max(.25,min(2.,(.35+.4*amount)*raw.shape[1]/512))
    local=gaussian_filter(raw,(sy,sx),mode='nearest') if amount else raw.copy()
    thresholds=np.array([column_threshold(col) for col in local.T],dtype=np.float32)
    thresholds=gaussian_filter1d(thresholds,2.,mode='nearest')
    # 40% is a conservative 60% subtraction of the estimated class split.
    # Increasing to 50-60% progressively removes more of the lower densities.
    shown=np.maximum(local-thresholds[None,:]*(background*.015),0)
    return shown
