"""Presentation-only rendering. Input histograms are never modified."""
from __future__ import annotations
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
from matplotlib.colors import LogNorm, Normalize, PowerNorm
from matplotlib import colormaps
from .eye_publication import PublicationEyeImage
from .eye_continuous import DistributionSampler
from .eye_tone import density_rgba
from .eye_exposure import population_reference
from .eye_probability import classified_rgba

STYLES=["Densitate continua","Trase fine","Fluent","Persistenta luminoasa","Celule exacte"]


def density_stroke(shown,width=1.25,*,reference_peak=None):
    """Cosmetic stroke weight on a density image; never modify its source grid.

    The default preserves existing rendering. Fractional dilation adds visual
    weight, while an intensity power narrows faint edges without dropping any
    occupied bins. Neither operation changes axes, populations or measurements.
    Exact-cell rendering deliberately bypasses this presentation transform.
    """
    ratio=float(width)/1.25
    if not np.isfinite(ratio) or ratio<=0:raise ValueError("Grosime invalida.")
    if ratio==1:return shown
    shown=np.asarray(shown,dtype=float)
    if ratio<1:
        peak=float(shown.max()) if reference_peak is None else float(reference_peak)
        return peak*np.power(shown/peak,1/ratio) if peak>0 else shown.copy()
    radius=min(3.,(ratio-1)*.65)
    whole=int(radius);fraction=radius-whole
    base=maximum_filter(shown,size=2*whole+1,mode="constant") if whole else shown
    if not fraction:return base.copy()
    expanded=maximum_filter(shown,size=2*whole+3,mode="constant")
    return (1-fraction)*base+fraction*expanded


def draw_eye(ax,hist,xe,ye,*,xscale=1.,yscale=1.,style="Fluent",sigma=.65,
             contrast=99.5,log=True,cmap="turbo",opacity=1.0,trace_display=None,time_offset=0.,width=1.25,display_grid=None,view_time_shift=0.):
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
    visual_grid=display_grid is not None and style!="Celule exacte"
    clarity=visual_grid and display_grid.get("visual_clarity",False)
    publication=visual_grid and display_grid.get("publication_quality",False)
    clean_contour=clarity and display_grid.get("clean_contour",False)
    adaptive=clarity and display_grid.get("adaptive_background",False)
    selective=clarity and display_grid.get("selective_traces",False)
    classifier=visual_grid and display_grid.get("signal_probability") is not None
    if visual_grid:
        hist=display_grid['hist'];xe=display_grid['xe']+time_offset;ye=display_grid['ye']
        raw=np.asarray(hist);positive=raw[raw>0]
        if not positive.size:raise ValueError("Selectia nu pastreaza populatie vizibila; reduceti pragul sau debifati Claritate eye.")
        trace_display=None
    xe=np.asarray(xe)+view_time_shift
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
        shown=density_stroke(shown,width)
        artist=ax.imshow(np.ma.masked_where(shown<=0,shown),origin="lower",aspect="auto",
            extent=((dx[0]+time_offset+view_time_shift)/xscale,(dx[-1]+time_offset+view_time_shift)/xscale,dy[0]/yscale,dy[-1]/yscale),
            cmap=cmap,norm=norm,interpolation="bilinear",interpolation_stage="rgba",resample=True,
            alpha=opacity)
        return artist,dict(note="Trase fine: segmente liniare intre esantioane cronologice; "
            "masuratori si masca pe populatiile originale.",cosmetic_smoothing=False,
            clipped=bool(ceiling<nonzero.max()),colorbar_label="Densitate trase (vizuala)")
    population_min,population_max,percentile=population_reference(display_grid if visual_grid else None,positive)
    smoothed=not clarity and style=="Persistenta luminoasa" and sigma>0
    shown=gaussian_filter(raw.astype(float),sigma=sigma,mode="constant") if smoothed else raw
    # Filtering is restricted to the image. Metrics and mask tests keep raw data.
    lower=population_min*(.08 if smoothed else 1.)
    if clarity:lower=max(population_max*.002,percentile(5)*.5)
    if selective:lower=max(percentile(5),np.finfo(float).tiny)
    ceiling=population_max if style=="Celule exacte" else percentile(contrast)
    if selective:ceiling=percentile(min(contrast,95.))
    upper=ceiling
    if upper<=lower:
        lower=upper*.1
    upper=max(upper,np.nextafter(lower,np.inf))
    norm=LogNorm(vmin=lower,vmax=upper,clip=True) if log else Normalize(vmin=0,vmax=upper,clip=True)
    if adaptive:
        # Mild perceptual contrast on the residual. LogNorm would lift the
        # remaining low densities back into a bright, filled background.
        norm=PowerNorm(gamma=.6 if log else 1.,vmin=0,vmax=upper,clip=True)
    if style!="Celule exacte" and not publication:shown=density_stroke(shown,width,reference_peak=population_max if visual_grid and display_grid.get("source_exposure") is not None else None)
    masked=np.ma.masked_where(shown<lower if clarity else shown<=0,shown)
    if style=="Celule exacte":
        artist=ax.pcolormesh(xe/xscale,ye/yscale,masked,cmap=cmap,norm=norm,
                            shading="flat",rasterized=True,antialiased=False)
        note="Celule exacte; fara interpolare vizuala."
    else:
        if publication:
            peak=population_max
            palette=colormaps.get_cmap(cmap)
            # Dilation for wide strokes is spatial: apply it on native bins
            # so its physical width does not depend on export DPI or zoom.
            publication_density=density_stroke(shown,width) if width>1.25 else shown
            def mapper(density,probability=None):
                if width<1.25:density=density_stroke(density,width,reference_peak=peak)
                if display_grid.get("tone_settings"):
                    rgba=density_rgba(density,upper,display_grid["tone_settings"],cmap=cmap,minimum_density=population_min)
                    return classified_rgba(rgba,probability,display_grid["classification_settings"]) if probability is not None else rgba
                rgba=np.asarray(palette(norm(density)),dtype=np.float32)
                if clean_contour:rgba[...,3]=np.clip((density/peak-.006)/.025,0,1)
                else:rgba[...,3]=np.clip((density/peak-1e-6)/.001,0,1)
                if probability is not None:
                    if display_grid['classification_settings']['action']=='Harta clasificarii':rgba[...,3]=(density>population_min*.5)
                    rgba=classified_rgba(rgba,probability,display_grid['classification_settings'])
                return rgba
            artist=PublicationEyeImage(ax,publication_density,
                extent=(xe[0]/xscale,xe[-1]/xscale,ye[0]/yscale,ye[-1]/yscale),mapper=mapper,
                cmap=cmap,norm=Normalize(0,1) if clean_contour or display_grid.get("tone_settings") else norm,opacity=opacity,
                sampler=DistributionSampler(publication_density, display_grid.get("continuous_softness", .65)) if display_grid.get("continuous_density") else None,
                auxiliary=display_grid.get("signal_probability") if classifier and display_grid["classification_settings"]["action"]!="Original" else None)
        elif clean_contour:
            # Keep low density transparent instead of letting LogNorm revive
            # it; soft alpha avoids a hard, pixel-shaped masked boundary.
            rgba=np.asarray(colormaps.get_cmap(cmap)(norm(shown)),dtype=np.float32)
            peak=population_max
            rgba[...,3]=np.clip((shown/peak-.006)/.025,0,1)
            if classifier and display_grid["classification_settings"]["action"]!="Original":
                if display_grid['classification_settings']['action']=='Harta clasificarii':rgba[...,3]=(shown>population_min*.5)
                rgba=classified_rgba(rgba,display_grid['signal_probability'],display_grid['classification_settings'])
            artist=ax.imshow(rgba,origin="lower",aspect="auto",
                extent=(xe[0]/xscale,xe[-1]/xscale,ye[0]/yscale,ye[-1]/yscale),
                cmap=cmap,norm=Normalize(0,1),interpolation="bicubic",interpolation_stage="rgba",resample=True)
        else:
            artist=ax.imshow(masked,origin="lower",aspect="auto",
                extent=(xe[0]/xscale,xe[-1]/xscale,ye[0]/yscale,ye[-1]/yscale),
                cmap=cmap,norm=norm,interpolation="bilinear",interpolation_stage="rgba",resample=True)
        note=("Persistenta vizuala (filtrare cosmetica); " if smoothed else "Interpolare de culoare; ")
        note+="masuratori pe date nefiltrate."
        if clarity:note="Claritate vizuala: densitate filtrata / interpolata; masuratori pe original."
        if publication:note+=" Calitate pentru articol: interpolare pe zona vizibila inainte de culoare; nu creste rezolutia masurarii."
        if style=="Densitate continua":note+=" Densitate interpolata intre faze, exclusiv vizual; nu reconstituie trase cronologice."
        if visual_grid and display_grid.get("chronological_traces"):note="Trase din vecini cronologici ai waveform-ului; masuratori pe toate esantioanele originale."
        elif style=="Trase fine":note+=" Trase indisponibile: recreeaza Population din waveform; se afiseaza grila."
    if classifier and display_grid['classification_settings']['action']=='Harta clasificarii':
        artist.set_cmap('RdYlGn');artist.set_norm(Normalize(0,1))
    if visual_grid and display_grid.get("tone_settings"):
        note+=(" Densitate prin culoare; suportul rar nativ ramane vizibil." if display_grid["tone_settings"].get("preserve",True) else " Prag strict vizual: densitatile rare pot fi ascunse.")
        note+=" Metrologia ramane pe original."
    if visual_grid and display_grid.get("transition_selection"):note+=" Selectie numai vizuala: "+display_grid["transition_selection"]+"; masuratori pe intregul semnal."
    if visual_grid and display_grid.get("persistence_info",{}).get("applied"):note+=" Persistenta temporala limitata numai in afisare; valorile masurate sunt pentru captura intreaga."
    artist.set_alpha(opacity)
    return artist,dict(note=note,cosmetic_smoothing=smoothed or clarity,
                       clipped=bool(ceiling<float(positive.max())),
                       colorbar_label="Densitate selectata (vizual)" if visual_grid and display_grid.get("transition_selection") else "Intensitate relativa (vizuala)" if visual_grid and display_grid.get("tone_settings") else "Probabilitate in model (nu BER)" if classifier and display_grid["classification_settings"]["action"]=="Harta clasificarii" else "Intensitate relativa (vizuala)" if clean_contour else "Intensitate vizuala (filtrata)" if smoothed or clarity else "Populatie / celula")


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
