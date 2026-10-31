"""Reversible eye-density tone mapping; never a physical noise classifier.

Suppresses low relative densities after renderer sampling. Original population,
chronological samples and all measurements are intentionally untouched.
"""
import numpy as np
from matplotlib import colormaps
from matplotlib.colors import to_rgb


def settings_for(data):
    return dict(floor=data.eye_tone_floor/100., gamma=data.eye_tone_gamma,
                exposure=data.eye_tone_exposure/100., preserve=data.eye_tone_preserve) if data.eye_tone_enabled else None


def attach(data, grid):
    settings=settings_for(data)
    return dict(grid, publication_quality=True, tone_settings=settings) if settings else grid


def density_rgba(density, reference, settings, *, cmap='turbo', color=None):
    relative=np.maximum(np.asarray(density,dtype=np.float32),0)/max(float(reference),np.finfo(np.float32).tiny)
    floor=float(np.clip(settings['floor'],0,.3))
    gamma=float(np.clip(settings['gamma'],.3,3.))
    exposure=float(np.clip(settings['exposure'],.1,3.))
    preserve=settings.get('preserve',True)
    if preserve:
        # Low occupancy is not proof of noise: fast/rare transitions naturally
        # carry fewer counts than rails. Compress colour separately from alpha
        # and fade continuously, never reject all counts below a global floor.
        remaining=np.log1p(8*np.minimum(relative,1))/np.log(9.)
    else:
        remaining=np.clip((relative-floor)/(1-floor),0,1)
    intensity=np.clip(exposure*remaining**gamma,0,1)
    if color is None:rgba=np.asarray(colormaps.get_cmap(cmap)(intensity),dtype=np.float32)
    else:
        rgba=np.empty((*density.shape,4),dtype=np.float32);rgba[...,:3]=to_rgb(color)
    # Smooth alpha near the rejection floor prevents hard, pixel-shaped edges.
    if preserve:
        knee=max(.001,.3*floor)
        rgba[...,3]=np.divide(relative,relative+knee)
    else:
        alpha=np.clip((relative-floor)/max(.08,2*floor),0,1)
        rgba[...,3]=alpha*alpha*(3-2*alpha)
    return rgba
