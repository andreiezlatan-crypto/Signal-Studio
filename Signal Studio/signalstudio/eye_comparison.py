"""Continuous density layers preserving measured spread; no synthetic peak tracks."""
import numpy as np
from scipy.ndimage import gaussian_filter
from matplotlib.colors import to_rgb
from matplotlib import colormaps
from .plot_rendering import density_stroke
from .eye_publication import PublicationEyeImage
from .eye_continuous import DistributionSampler
from .eye_tone import density_rgba
from .eye_exposure import population_reference
from .eye_probability import classified_rgba
from matplotlib.colors import Normalize, LogNorm


def _edges(centres):
    middle=(centres[:-1]+centres[1:])/2
    return np.r_[centres[0]-(centres[1]-centres[0])/2,middle,
                 centres[-1]+(centres[-1]-centres[-2])/2]


def native_grid(data):
    if data.eye_visual_grid is not None:return data.eye_visual_grid
    x,xi=np.unique(data.t,return_inverse=True);y,yi=np.unique(data.v,return_inverse=True)
    if len(x)<2 or len(y)<2:raise ValueError("Grila eye necesita cel putin doua coordonate pe fiecare axa.")
    if len(x)*len(y)<=4194304 and np.allclose(np.diff(x),np.median(np.diff(x)),rtol=1e-5,atol=1e-24) and np.allclose(np.diff(y),np.median(np.diff(y)),rtol=1e-5,atol=1e-15):
        h=np.bincount(yi*len(x)+xi,weights=data.w,minlength=len(x)*len(y)).reshape(len(y),len(x))
        xe=_edges(x);ye=_edges(y)
    else:
        h,xe,ye=np.histogram2d(data.t,data.v,bins=(min(2048,len(x)),min(1024,len(y))),weights=data.w);h=h.T
    data.eye_visual_grid=dict(hist=h.astype(np.float32),xe=xe,ye=ye)
    return data.eye_visual_grid


def draw_channel_eye(ax,grid,*,color,opacity=1.,fine=False,width=1.25,line_style='-',
                     xscale=1.,yscale=1.,time_offset=0.,voltage_offset=0.,
                     log=True,contrast=99.5,heatmap=False,cmap='turbo'):
    # Render the entire distribution; never extract or join density maxima.
    raw=grid['hist'];sigma=0 if (grid.get("visual_clarity") or grid.get("continuous_density") or grid.get("chronological_traces")) else .85 if fine else .38
    shown=gaussian_filter(np.asarray(raw,dtype=float),sigma=sigma,mode='constant')
    positive=shown[shown>0]
    if not positive.size:raise ValueError("Canal fara populatie vizibila.")
    population_min,population_max,percentile=population_reference(grid,positive)
    top=max(percentile(contrast),np.finfo(float).tiny)
    contour=grid.get("clean_contour",False)
    adaptive=grid.get("adaptive_background",False)
    selective=grid.get("selective_traces",False)
    bottom=percentile(5) if selective else 0.
    if selective:top=max(percentile(min(contrast,95.)),np.finfo(float).tiny)
    selective_norm=(LogNorm(vmin=bottom,vmax=max(top,bottom*1.001),clip=True) if log else Normalize(0,top,clip=True)) if selective else None
    classifier=grid.get('signal_probability') is not None
    if grid.get('publication_quality'):
        palette=colormaps[cmap];peak=population_max
        publication_density=density_stroke(shown,width) if width>1.25 else shown
        def mapper(density,probability=None):
            if contour and width<1.25:density=density_stroke(density,width,reference_peak=peak)
            if grid.get("tone_settings"):
                rgba=density_rgba(density,top,grid["tone_settings"],cmap=cmap,color=None if heatmap else color,minimum_density=population_min)
                return classified_rgba(rgba,probability,grid["classification_settings"]) if probability is not None else rgba
            intensity=np.clip(density/top,0,1)
            if log:intensity=intensity**.6 if adaptive else np.log1p(99*intensity)/np.log(100.)
            if not contour and width<1.25:intensity=density_stroke(intensity,width)
            if selective:
                intensity=np.asarray(selective_norm(density))
            if heatmap:rgba=np.asarray(palette(intensity),dtype=np.float32)
            else:
                rgba=np.empty((*density.shape,4),dtype=np.float32);rgba[...,:3]=to_rgb(color)
            rgba[...,3]=np.clip((density/top-.006)/.025,0,1) if contour else intensity
            if probability is not None:
                if grid['classification_settings']['action']=='Harta clasificarii':rgba[...,3]=(density>population_min*.5)
                rgba=classified_rgba(rgba,probability,grid['classification_settings'])
            return rgba
        xe=grid['xe'];ye=grid['ye']
        extent=((xe[0]+time_offset)/xscale,(xe[-1]+time_offset)/xscale,
                (ye[0]+voltage_offset)/yscale,(ye[-1]+voltage_offset)/yscale)
        return PublicationEyeImage(ax,publication_density,extent=extent,mapper=mapper,cmap=cmap,
                                   norm=Normalize(0,1),opacity=opacity,zorder=3,sampler=DistributionSampler(publication_density, grid.get("continuous_softness", .65)) if grid.get("continuous_density") else None,auxiliary=grid.get('signal_probability') if classifier and grid['classification_settings']['action']!='Original' else None),None
    if contour:shown=density_stroke(shown,width,reference_peak=population_max)
    intensity=np.clip(shown/top,0,1)
    if log:intensity=intensity**.6 if adaptive else np.log1p(99*intensity)/np.log(100.)
    if not contour:intensity=density_stroke(intensity,width)
    if selective:
        intensity=np.asarray(selective_norm(shown))
    if heatmap:rgba=np.asarray(colormaps[cmap](intensity),dtype=np.float32)
    else:
        rgba=np.empty((*shown.shape,4),dtype=np.float32);rgba[...,:3]=to_rgb(color)
    rgba[...,3]=(np.clip((shown/top-.006)/.025,0,1) if contour else intensity)*opacity
    if classifier and grid['classification_settings']['action']!='Original':
        if grid['classification_settings']['action']=='Harta clasificarii':rgba[...,3]=(shown>population_min*.5)*opacity
        rgba=classified_rgba(rgba,grid['signal_probability'],grid['classification_settings'])
    xe=grid['xe'];ye=grid['ye']
    image=ax.imshow(rgba,origin='lower',aspect='auto',interpolation='bicubic' if fine or contour else 'bilinear',
        interpolation_stage='rgba',extent=((xe[0]+time_offset)/xscale,(xe[-1]+time_offset)/xscale,
                                         (ye[0]+voltage_offset)/yscale,(ye[-1]+voltage_offset)/yscale),
        resample=True,zorder=3)
    return image,None
