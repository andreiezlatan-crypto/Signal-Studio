"""Continuous density layers preserving measured spread; no synthetic peak tracks."""
import numpy as np
from scipy.ndimage import gaussian_filter
from matplotlib.colors import to_rgb
from matplotlib import colormaps
from .plot_rendering import density_stroke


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
    raw=grid['hist'];sigma=0 if grid.get("visual_clarity") else .85 if fine else .38
    shown=gaussian_filter(np.asarray(raw,dtype=float),sigma=sigma,mode='constant')
    positive=shown[shown>0]
    if not positive.size:raise ValueError("Canal fara populatie vizibila.")
    top=max(float(np.percentile(positive,contrast)),np.finfo(float).tiny)
    intensity=np.clip(shown/top,0,1)
    if log:intensity=np.log1p(99*intensity)/np.log(100.)
    intensity=density_stroke(intensity,width)
    if heatmap:rgba=np.asarray(colormaps[cmap](intensity),dtype=np.float32)
    else:
        rgba=np.empty((*shown.shape,4),dtype=np.float32);rgba[...,:3]=to_rgb(color)
    rgba[...,3]=intensity*opacity
    xe=grid['xe'];ye=grid['ye']
    image=ax.imshow(rgba,origin='lower',aspect='auto',interpolation='bicubic' if fine else 'bilinear',
        interpolation_stage='rgba',extent=((xe[0]+time_offset)/xscale,(xe[-1]+time_offset)/xscale,
                                         (ye[0]+voltage_offset)/yscale,(ye[-1]+voltage_offset)/yscale),
        resample=True,zorder=3)
    return image,None
