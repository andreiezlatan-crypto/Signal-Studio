"""Presentation-only rendering. Input histograms are never modified."""
from __future__ import annotations
import numpy as np
from scipy.ndimage import gaussian_filter
from matplotlib.colors import LogNorm, Normalize

STYLES=["Trase fine","Fluent","Persistenta luminoasa","Celule exacte"]


def draw_eye(ax,hist,xe,ye,*,xscale=1.,yscale=1.,style="Fluent",sigma=.65,
             contrast=99.5,log=True,cmap="turbo",opacity=1.0,trace_display=None,time_offset=0.):
    if style not in STYLES:
        raise ValueError("Stil de afisare necunoscut.")
    raw=np.asarray(hist)
    if not np.isfinite(raw).all() or (raw<0).any():
        raise ValueError("Histograma invalida pentru afisare.")
    if not 0<=sigma<=3 or not 50<=contrast<=100:
        raise ValueError("Netezire sau contrast in afara intervalului.")
    positive=raw[raw>0]
    if not positive.size:
        raise ValueError("Histograma fara populatie.")
    if style=="Trase fine" and trace_display is not None:
        # A separate image of chronological line segments, NEVER the histogram
        # passed to eye metrics or mask validation. A subpixel antialias only.
        shown=gaussian_filter(trace_display["hist"],sigma=.38,mode=("constant","wrap"))
        nonzero=shown[shown>0]
        ceiling=float(np.percentile(nonzero,contrast))
        lower=max(float(nonzero.max())*1e-5,float(nonzero.min()))
        upper=max(ceiling,np.nextafter(lower,np.inf))
        norm=LogNorm(vmin=lower,vmax=upper,clip=True) if log else Normalize(vmin=0,vmax=upper,clip=True)
        dx=trace_display["xe"];dy=trace_display["ye"]
        artist=ax.imshow(np.ma.masked_where(shown<=0,shown),origin="lower",aspect="auto",
            extent=((dx[0]+time_offset)/xscale,(dx[-1]+time_offset)/xscale,dy[0]/yscale,dy[-1]/yscale),
            cmap=cmap,norm=norm,interpolation="bilinear",interpolation_stage="rgba",resample=True,
            alpha=opacity)
        return artist,dict(note="Trase fine: segmente liniare intre esantioane cronologice; "
            "masuratori si masca pe populatiile originale.",cosmetic_smoothing=False,
            clipped=bool(ceiling<nonzero.max()),colorbar_label="Densitate trase (vizuala)")
    smoothed=style=="Persistenta luminoasa" and sigma>0
    shown=gaussian_filter(raw.astype(float),sigma=sigma,mode="constant") if smoothed else raw
    # Filtering is restricted to the image. Metrics and mask tests keep raw data.
    lower=float(positive.min())*(.08 if smoothed else 1.)
    ceiling=float(positive.max()) if style=="Celule exacte" else float(np.percentile(positive,contrast))
    upper=ceiling
    if upper<=lower:
        lower=upper*.1
    upper=max(upper,np.nextafter(lower,np.inf))
    norm=LogNorm(vmin=lower,vmax=upper,clip=True) if log else Normalize(vmin=0,vmax=upper,clip=True)
    masked=np.ma.masked_where(shown<=0,shown)
    if style=="Celule exacte":
        artist=ax.pcolormesh(xe/xscale,ye/yscale,masked,cmap=cmap,norm=norm,
                            shading="flat",rasterized=True,antialiased=False)
        note="Celule exacte; fara interpolare vizuala."
    else:
        artist=ax.imshow(masked,origin="lower",aspect="auto",
            extent=(xe[0]/xscale,xe[-1]/xscale,ye[0]/yscale,ye[-1]/yscale),
            cmap=cmap,norm=norm,interpolation="bilinear",interpolation_stage="rgba",resample=True)
        note=("Persistenta vizuala (filtrare cosmetica); " if smoothed else "Interpolare de culoare; ")
        note+="masuratori pe date nefiltrate."
        if style=="Trase fine":note+=" Trase indisponibile: recreeaza Population din waveform; se afiseaza grila."
    artist.set_alpha(opacity)
    return artist,dict(note=note,cosmetic_smoothing=smoothed,
                       clipped=bool(ceiling<float(positive.max())),
                       colorbar_label="Intensitate vizuala (filtrata)" if smoothed else "Populatie / celula")


def draw_waveform(ax,t,v,*,color,label,width=1.25,glow=False,show_samples=False,
                  opacity=1.0,line_style="-"):
    if glow:
        ax.plot(t,v,color=color,lw=width+4,alpha=.055*opacity,antialiased=True,linestyle=line_style,
                solid_capstyle="round",solid_joinstyle="round",label="_nolegend_",zorder=2)
        ax.plot(t,v,color=color,lw=width+2,alpha=.11*opacity,antialiased=True,linestyle=line_style,
                solid_capstyle="round",solid_joinstyle="round",label="_nolegend_",zorder=2)
    return ax.plot(t,v,color=color,lw=width,alpha=opacity,antialiased=True,linestyle=line_style,
                   solid_capstyle="round",solid_joinstyle="round",label=label,zorder=3,
                   marker="." if show_samples else None,markersize=3.5)
