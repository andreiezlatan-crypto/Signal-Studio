"""Reversible eye-density tone mapping; never a physical noise classifier.

Suppresses low relative densities after renderer sampling. Original population,
chronological samples and all measurements are intentionally untouched.
"""
import numpy as np
from matplotlib import colormaps
from matplotlib.colors import to_rgb, LinearSegmentedColormap

SCOPE_PALETTE="Spectrum osciloscop"
BAND_FIELDS=('eye_band_rare','eye_band_low','eye_band_mid','eye_band_high','eye_band_peak')
BAND_CENTERS=(.12,.40,.64,.85,1.)
if SCOPE_PALETTE not in colormaps:
    colormaps.register(LinearSegmentedColormap.from_list(SCOPE_PALETTE, [
        (0.,"#7726cf"),(.13,"#4125ef"),(.30,"#1464ff"),(.46,"#00caff"),
        (.60,"#00edb0"),(.73,"#55f000"),(.85,"#edff00"),(.93,"#ff9500"),(1.,"#ff2020")], N=1024))


def settings_for(data):
    return dict(floor=data.eye_tone_floor/100., gamma=data.eye_tone_gamma,
                exposure=data.eye_tone_exposure/100., preserve=data.eye_tone_preserve,
                band_opacities=[getattr(data,key)/100. for key in BAND_FIELDS]) if data.eye_tone_enabled else None


def band_visibility(intensity, opacities):
    """Continuous opacity envelope on the displayed palette coordinate, not RGB masks."""
    levels=np.asarray(opacities,dtype=float)
    if levels.shape!=(5,) or not np.isfinite(levels).all():raise ValueError('Sunt necesare cinci opacitati finite.')
    source=np.asarray(intensity).ravel();result=np.empty(source.shape,dtype=np.float32)
    levels=np.clip(levels,0,1)
    # Keep interpolation temporaries small even for publication-sized exports.
    for start in range(0,len(source),262144):
        stop=start+262144;result[start:stop]=np.interp(source[start:stop],BAND_CENTERS,levels)
    return result.reshape(np.shape(intensity))


def attach(data, grid):
    settings=settings_for(data)
    return dict(grid, publication_quality=True, tone_settings=settings) if settings else grid


def density_rgba(density, reference, settings, *, cmap='turbo', color=None, minimum_density=None):
    relative=np.maximum(np.asarray(density,dtype=np.float32),0)/max(float(reference),np.finfo(np.float32).tiny)
    floor=float(np.clip(settings['floor'],0,.3))
    gamma=float(np.clip(settings['gamma'],.3,3.))
    exposure=float(np.clip(settings['exposure'],.1,3.))
    preserve=settings.get('preserve',True)
    if preserve:
        # Low occupancy is not proof of noise: fast/rare transitions naturally
        # carry fewer counts than rails. Compress colour separately from alpha
        # and fade continuously, never reject all counts below a global floor.
        knee=max(.001,.3*floor)
        chroma=np.log1p(8*np.minimum(relative,1))/np.log(9.)
        remaining=chroma*(.25+.75*relative/(relative+knee))
    else:
        remaining=np.clip((relative-floor)/(1-floor),0,1)
    intensity=np.clip(exposure*remaining**gamma,0,1)
    if color is None:rgba=np.asarray(colormaps.get_cmap(cmap)(intensity),dtype=np.float32)
    else:
        rgba=np.empty((*density.shape,4),dtype=np.float32);rgba[...,:3]=to_rgb(color)
    # Smooth alpha near the rejection floor prevents hard, pixel-shaped edges.
    if preserve:
        if color is None:
            # A scope uses hue to show occupancy. Do not multiply that colour
            # by a second density-dependent opacity: rare transitions would be
            # dimmed twice. Alpha only antialiases the native support boundary.
            native_min=reference*1e-5 if minimum_density is None else float(minimum_density)
            boundary=max(native_min*.25,np.finfo(np.float32).tiny)
            edge=np.clip(np.asarray(density)/boundary,0,1)
            rgba[...,3]=edge*edge*(3-2*edge)
        else:
            # A single-colour overlay still needs density-dependent alpha,
            # otherwise one channel completely covers another.
            knee=max(.001,.3*floor)
            rgba[...,3]=np.sqrt(relative/(relative+knee))
    else:
        alpha=np.clip((relative-floor)/max(.08,2*floor),0,1)
        rgba[...,3]=alpha*alpha*(3-2*alpha)
    bands=settings.get('band_opacities')
    if bands is not None and any(value!=1. for value in bands):
        rgba[...,3]*=band_visibility(intensity,bands)
    return rgba
