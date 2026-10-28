"""Bounded presentation-only eye filtering. Native grids never change."""
import numpy as np
from scipy.ndimage import gaussian_filter, median_filter, zoom

MAX_PIXELS = 2_100_000


def clarity_grid(grid, strength=50., scale=2):
    """Suppress weak/local speckle, retain full coordinates, interpolate pixels.

    This is a visual emphasis of dense transitions, NOT a denoised acquisition.
    Sparse jitter/noise populations can be attenuated: metrology must use raw.
    Pixel-edge alignment is preserved when changing raster dimensions.
    """
    strength=float(strength); scale=int(scale)
    if not np.isfinite(strength) or not 0<=strength<=100 or scale not in (1,2,3):
        raise ValueError("Invalid eye clarity settings")
    raw=np.asarray(grid['hist'], dtype=np.float32)
    if raw.ndim!=2 or not np.isfinite(raw).all() or (raw<0).any():
        raise ValueError("Invalid eye population")
    amount=strength/100
    if amount:
        local=gaussian_filter(raw, (.65+amount,.45+.45*amount), mode='nearest')
        robust=median_filter(raw, size=3, mode='nearest')
        shown=(1-.45*amount)*local+.45*amount*robust
        # Column-local reference follows changes in transition density; no
        # global count cutoff that would remove all low-population columns.
        reference=np.percentile(shown, 99, axis=0).astype(np.float32)
        reference=gaussian_filter(reference, 2., mode='nearest')
        floor=reference[None,:]*(.30*amount)
        gain=np.divide(shown, shown+floor, out=np.zeros_like(shown), where=(shown+floor)>0)
        shown*=gain**(1+2*amount)
    else:
        shown=raw.copy()
    factor=min(float(scale), max(1., np.sqrt(MAX_PIXELS/raw.size)))
    if factor>1:
        shape=np.maximum(1,np.floor(np.array(raw.shape)*factor).astype(int))
        shown=zoom(shown, shape/np.array(raw.shape), order=3,
                   mode='nearest', grid_mode=True, output=np.float32)
        # Spline interpolation can overshoot; do not introduce negative counts
        # or artificial peaks outside the native population range.
        np.clip(shown,0,float(raw.max()),out=shown)
        shown[shown<float(raw.max())*1e-5]=0
    result=dict(hist=shown,
        xe=np.linspace(grid['xe'][0],grid['xe'][-1],shown.shape[1]+1),
        ye=np.linspace(grid['ye'][0],grid['ye'][-1],shown.shape[0]+1),
        visual_clarity=True)
    occupied=np.flatnonzero(np.any(raw>0,axis=1))
    if occupied.size:
        lo=grid['ye'][occupied[0]];hi=grid['ye'][occupied[-1]+1]
        pad=(hi-lo)*.035
        result['occupied_y_bounds']=(lo-pad,hi+pad)
    return result


def presentation_grid(signal, grid):
    if not signal.eye_cleanup:return grid
    # One bounded image per channel; switching settings replaces it. Source
    # reference prevents stale id reuse. Nothing enters sessions or raw exports.
    cache=signal.eye_clarity_cache
    key=(float(signal.eye_cleanup_strength),int(signal.eye_resolution))
    if cache.get('source') is grid and cache.get('key')==key:return cache['grid']
    rendered=clarity_grid(grid,*key)
    signal.eye_clarity_cache=dict(source=grid,key=key,grid=rendered)
    return rendered


def boundary_note(grid):
    raw=grid['hist']
    edges=[]
    if np.any(raw[0]>0):edges.append("inferioara")
    if np.any(raw[-1]>0):edges.append("superioara")
    if not edges:return ""
    return ("Populatie la limita "+" / ".join(edges)+
            " a sursei: posibila taiere in export. Extindeti domeniul vertical pe osciloscop si reexportati; datele lipsa nu sunt reconstruite.")
