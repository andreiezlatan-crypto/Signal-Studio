"""Bounded presentation-only eye filtering. Native grids never change."""
import numpy as np
from scipy.ndimage import gaussian_filter, median_filter, zoom

from .eye_adaptive import adaptive_background
from .eye_selective import selective_traces

CLARITY_MODES=("Densitate filtrata","Contur curat","Fundal adaptiv","Trase selective","Model semnal/fundal")
MAX_PIXELS = 2_100_000


def clarity_grid(grid, strength=50., scale=2, mode="Densitate filtrata", background=20., *, filter_context=None,classification=None,classification_info=None,classification_settings=None):
    """Suppress weak/local speckle, retain full coordinates, interpolate pixels.

    This is a visual emphasis of dense transitions, NOT a denoised acquisition.
    Sparse jitter/noise populations can be attenuated: metrology must use raw.
    Pixel-edge alignment is preserved when changing raster dimensions.
    """
    strength=float(strength); scale=int(scale)
    if not np.isfinite(strength) or not 0<=strength<=100 or scale not in (1,2,3):
        raise ValueError("Invalid eye clarity settings")
    background=float(background)
    if mode not in CLARITY_MODES or not np.isfinite(background) or not 0<=background<=70:
        raise ValueError("Invalid eye contour settings")
    raw=np.asarray(grid['hist'], dtype=np.float32)
    if raw.ndim!=2 or not np.isfinite(raw).all() or (raw<0).any():
        raise ValueError("Invalid eye population")
    filter_raw=filter_context[0] if filter_context is not None else raw
    amount=strength/100
    if mode=="Model semnal/fundal":
        shown=filter_raw.copy()
        if classification is None:
            from .eye_probability import fit_eye_probability
            classification,classification_info=fit_eye_probability(filter_raw)
        if classification_settings is None:classification_settings=dict(action='Estompeaza',threshold=.25,opacity=.08)
    elif mode=="Trase selective":
        shown=selective_traces(filter_raw,strength,background)
    elif mode=="Fundal adaptiv":
        shown=adaptive_background(filter_raw,strength,background)
    elif mode=="Contur curat":
        # A native RX column has 1024 voltage bins but only ~50 time bins
        # across the user's 2 ns zoom. Isotropic subpixel filtering leaves
        # horizontal population stripes. Smooth in physical grid proportion,
        # then remove a column-local floor BEFORE logarithmic colour mapping.
        sy=max(.35,(1+9*amount)*filter_raw.shape[0]/1024)
        sx=max(.25,min(2.,(.35+.65*amount)*filter_raw.shape[1]/512))
        local=gaussian_filter(filter_raw,(sy,sx),mode='nearest') if amount else filter_raw.copy()
        reference=gaussian_filter(np.percentile(local,99,axis=0).astype(np.float32),2.,mode='nearest')
        shown=np.maximum(local-reference[None,:]*(background/100),0)
    elif amount:
        local=gaussian_filter(filter_raw, (.65+amount,.45+.45*amount), mode='nearest')
        robust=median_filter(filter_raw, size=3, mode='nearest')
        shown=(1-.45*amount)*local+.45*amount*robust
        # Column-local reference follows changes in transition density; no
        # global count cutoff that would remove all low-population columns.
        reference=np.percentile(shown, 99, axis=0).astype(np.float32)
        reference=gaussian_filter(reference, 2., mode='nearest')
        floor=reference[None,:]*(.30*amount)
        gain=np.divide(shown, shown+floor, out=np.zeros_like(shown), where=(shown+floor)>0)
        shown*=gain**(1+2*amount)
    else:
        shown=filter_raw.copy()
    exposure=None
    if filter_context is not None:
        reference=shown[shown>0]
        if reference.size:exposure=np.percentile(reference,np.arange(10001)/100)
        shown=np.ascontiguousarray(shown[:,filter_context[1]])
        if classification is not None:classification=np.ascontiguousarray(classification[:,filter_context[1]])
    if classification is not None:
        info=dict(classification_info or {})
        total=float(raw.sum(dtype=float))
        if total>0:
            info['above_threshold_population_fraction']=float(raw[classification>=classification_settings['threshold']].sum(dtype=float)/total)
            info['undetermined_population_fraction']=float(raw[classification<0].sum(dtype=float)/total)
    factor=min(float(scale), max(1., np.sqrt(MAX_PIXELS/raw.size)))
    if factor>1:
        shape=np.maximum(1,np.floor(np.array(raw.shape)*factor).astype(int))
        shown=zoom(shown, shape/np.array(raw.shape), order=3,
                   mode='nearest', grid_mode=True, output=np.float32)
        # Spline interpolation can overshoot; do not introduce negative counts
        # or artificial peaks outside the native population range.
        np.clip(shown,0,float(raw.max()),out=shown)
        shown[shown<float(raw.max())*1e-5]=0
        if classification is not None:
            classification=zoom(classification,shape/np.array(raw.shape),order=1,mode='nearest',grid_mode=True,output=np.float32)
            np.clip(classification,-1,1,out=classification)
    result=dict(hist=shown,
        xe=np.linspace(grid['xe'][0],grid['xe'][-1],shown.shape[1]+1),
        ye=np.linspace(grid['ye'][0],grid['ye'][-1],shown.shape[0]+1),
        visual_clarity=True,clean_contour=mode in ('Contur curat','Fundal adaptiv','Trase selective','Model semnal/fundal'),
        selective_traces=mode in ('Trase selective','Model semnal/fundal'),
        adaptive_background=mode=='Fundal adaptiv')
    if classification is not None:
        result.update(signal_probability=classification,classification_info=info,classification_settings=classification_settings)
    if exposure is not None:result['source_exposure']=exposure
    occupied=np.flatnonzero(np.any(raw>0,axis=1))
    if occupied.size:
        lo=grid['ye'][occupied[0]];hi=grid['ye'][occupied[-1]+1]
        pad=(hi-lo)*.035
        result['occupied_y_bounds']=(lo-pad,hi+pad)
    return result


def presentation_grid(signal, grid):
    if not signal.eye_cleanup:
        return dict(grid,publication_quality=True) if signal.eye_publication_quality else grid
    # One bounded image per channel; switching settings replaces it. Source
    # reference prevents stale id reuse. Nothing enters sessions or raw exports.
    cache=signal.eye_clarity_cache
    key=(float(signal.eye_cleanup_strength),int(signal.eye_resolution),signal.eye_cleanup_mode,float(signal.eye_background),bool(signal.eye_publication_quality),signal.eye_noise_action,float(signal.eye_signal_threshold),float(signal.eye_noise_opacity),float(signal.eye_model_band_percent))
    if cache.get('source') is grid and cache.get('key')==key:return cache['grid']
    # Publication sampling happens per viewport at screen/export size; do not
    # spend the image budget upscaling invisible parts of the full grid first.
    args=(key[0],1 if key[4] else key[1],key[2],key[3])
    from .eye_window_context import verified_context
    context=verified_context(signal,grid)
    model={}
    if signal.eye_cleanup_mode=='Model semnal/fundal':
        from .eye_probability import fit_eye_probability
        source=context[0] if context is not None else grid['hist']
        fitted=signal.eye_probability_cache
        if fitted.get('source') is not source or fitted.get('band')!=signal.eye_model_band_percent:
            posterior,info=fit_eye_probability(source,signal.eye_model_band_percent)
            fitted=dict(source=source,band=signal.eye_model_band_percent,posterior=posterior,info=info)
            signal.eye_probability_cache=fitted
        model=dict(classification=fitted['posterior'],classification_info=fitted['info'],
            classification_settings=dict(action=signal.eye_noise_action,threshold=signal.eye_signal_threshold,opacity=signal.eye_noise_opacity))
    rendered=clarity_grid(grid,*args,filter_context=context,**model)
    if key[4]:rendered['publication_quality']=True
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
