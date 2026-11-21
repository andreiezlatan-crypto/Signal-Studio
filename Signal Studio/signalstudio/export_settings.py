"""Export customization with guaranteed restoration of the on-screen figure."""
from __future__ import annotations
from contextlib import contextmanager
from dataclasses import dataclass, fields
from pathlib import Path
import math
from matplotlib.text import Text
from matplotlib import rc_context, rcParams
from .export_report import report_layout
from .export_typography import export_legend, export_fonts


@dataclass
class ExportSettings:
    format: str = "png"
    background: str = "white"
    width: int = 1920
    height: int = 1080
    dpi: int = 300
    jpeg_quality: int = 95
    font_scale: int = 100
    legend: bool = True
    markers: bool = True
    regions: bool = True
    mask: bool = True
    grid: bool = True
    title: bool = True
    colorbar: bool = True
    info: bool = True
    legend_position: str = 'screen'
    legend_outside: bool = False
    measurements_table: bool = False
    markers_table: bool = False
    measurement_detail: str = "essential"
    measurement_keys: list[str] | None = None
    hide_unavailable: bool = True
    legend_fields: list[str] | None = None
    legend_channel_ids: list[int] | None = None
    axis_font_px: int = 0
    x_font_px: int = 0
    y_font_px: int = 0
    title_font_px: int = 0
    legend_font_px: int = 0
    marker_font_px: int = 0
    table_font_px: int = 0
    sidebar_percent: int = 31

    @classmethod
    def from_dict(cls,value):
        names={f.name for f in fields(cls)}
        return cls(**{k:v for k,v in value.items() if k in names})

    def validate(self):
        from .plot_presentation import POSITIONS
        if self.legend_position not in POSITIONS.values():raise ValueError('Poziție de legendă necunoscută.')
        if self.format not in ("png","jpg","svg","pdf"):
            raise ValueError("Format de export necunoscut.")
        if self.background not in ("screen","white","black","transparent","transparent_dark"):
            raise ValueError("Fundal de export necunoscut.")
        if self.measurement_detail not in ('essential','detailed','custom'):
            raise ValueError('Nivel de detaliu necunoscut pentru tabel.')
        for value,minimum,maximum,name in (
            (self.width,64,8192,"latime"),(self.height,64,8192,"inaltime"),
            (self.dpi,72,600,"DPI"),(self.jpeg_quality,1,100,"calitate JPEG"),
            (self.font_scale,25,300,"scara font")):
            if not isinstance(value,int) or not minimum<=value<=maximum:
                raise ValueError(f"Valoare invalida pentru {name}.")
        for key in ('axis_font_px','x_font_px','y_font_px','title_font_px','legend_font_px','marker_font_px','table_font_px'):
            value=getattr(self,key)
            if not isinstance(value,int) or not 0<=value<=96:raise ValueError('Fonturile explicite trebuie sa fie intre 0 si 96 px (0 = automat).')
        if not isinstance(self.sidebar_percent,int) or not 22<=self.sidebar_percent<=50:raise ValueError('Latimea tabelului trebuie sa fie intre 22 si 50%.')
        if self.legend_fields is not None and (not set(self.legend_fields)<= {'channel','name','role','style','opacity'} or self.legend and not self.legend_fields):
            raise ValueError('Alege cel putin un camp valid pentru legenda.')
        if self.legend_channel_ids is not None and not all(isinstance(v,int) and v>0 for v in self.legend_channel_ids):raise ValueError('Identificatori CH invalizi.')
        if self.measurement_detail=='custom':
            from .characteristics_panel import GROUPS
            keys={key for rows in GROUPS.values() for key,_,_ in rows}
            if not self.measurement_keys or not set(self.measurement_keys)<=keys:raise ValueError('Selecteaza caracteristicile pentru tabelul personalizat.')
        if self.format=="jpg" and self.background.startswith("transparent"):
            raise ValueError("JPEG nu accepta fundal transparent. Alege PNG sau un fundal alb/negru.")
        if (self.measurements_table or self.markers_table or self.legend and self.legend_outside) and (self.width<1000 or self.height<650):
            raise ValueError('Pentru grafic si panouri alege cel putin 1000 x 650 px; recomandat Full HD sau 4K.')


def tag_artist(artist,category):
    artist.set_gid(f"ss-{category}-{id(artist):x}")
    return artist


@contextmanager
def export_appearance(figure,settings):
    """Change presentation temporarily; every changed property is rolled back."""
    settings.validate()
    original_size=figure.get_size_inches().copy()
    original_dpi=figure.dpi
    changes=[]
    axes_state=[]
    def change(obj,prop,value):
        getter=getattr(obj,"get_"+prop)
        changes.append((obj,prop,getter()))
        getattr(obj,"set_"+prop)(value)
    transparent=settings.background.startswith("transparent")
    white=settings.background in ("white","transparent")
    foreground="#162432" if white else "#e5eef6"
    background="none" if transparent else "#ffffff" if white else "#000000"
    gridcolor="#536679" if white else "#617b92"
    try:
        figure.canvas.draw()  # Ensure labels/ticks/legends exist before snapshot.
        figure.set_size_inches(settings.width/settings.dpi,settings.height/settings.dpi,forward=False)
        if settings.background!="screen":
            change(figure,"facecolor",background)
            change(figure,"edgecolor",background)
        for ax in figure.axes:
            ticks=[(axis,which,axis.get_tick_params(which=which).copy())
                   for axis in (ax.xaxis,ax.yaxis) for which in ("major","minor")]
            for axis,which,values in ticks:
                available=axis.get_major_ticks() if which=="major" else axis.get_minor_ticks()
                available=available or axis.get_major_ticks()
                color=available[0].tick1line.get_color() if available else rcParams[axis.axis_name+"tick.color"]
                label=available[0].label1.get_color() if available else color
                values.setdefault("color",color)
                values.setdefault("labelcolor",label)
            axes_state.append((ax,ax.get_position().frozen(),ax.get_xlim(),ax.get_ylim(),ax.get_in_layout(),ticks))
            if settings.background!="screen":
                change(ax,"facecolor",background)
                for spine in ax.spines.values():change(spine,"edgecolor",gridcolor)
                for axis in (ax.xaxis,ax.yaxis):
                    axis.set_tick_params(which="both",colors=foreground)
            for axis in (ax.xaxis,ax.yaxis):
                for tick in [*axis.get_major_ticks(),*axis.get_minor_ticks()]:
                    if settings.background!="screen":change(tick.gridline,"color",gridcolor)
                    if not settings.grid:change(tick.gridline,"visible",False)
            legend=ax.get_legend()
            if legend:
                if not settings.legend:change(legend,"visible",False)
                if settings.background!="screen":
                    change(legend.get_frame(),"facecolor",background)
                    change(legend.get_frame(),"edgecolor",gridcolor)
        for text in figure.findobj(match=Text):
            if settings.background!="screen":
                if not getattr(text,'_ss_preserve_color',False):change(text,"color",foreground)
                bbox=text.get_bbox_patch()
                if bbox is not None:
                    change(bbox,"facecolor",background)
                    change(bbox,"edgecolor","none")
            change(text,"fontsize",text.get_fontsize()*settings.font_scale/100)
        for artist in figure.findobj():
            gid=artist.get_gid() or ""
            for category,include in (("marker",settings.markers),("region",settings.regions),("mask",settings.mask),("grid",settings.grid)):
                if gid.startswith(f"ss-{category}-") and not include:
                    change(artist,"visible",False)
        yield
    finally:
        for obj,prop,value in reversed(changes):
            getattr(obj,"set_"+prop)(value)
        for ax,position,xlim,ylim,in_layout,ticks in axes_state:
            for axis,which,values in ticks:
                axis.set_tick_params(which=which,**values)
            ax.set_position(position,which="both")
            ax.set_in_layout(in_layout)
            ax.set_xlim(xlim,emit=False);ax.set_ylim(ylim,emit=False)
        figure.set_size_inches(original_size,forward=False)
        figure.set_dpi(original_dpi)


def export_figure(figure,path,settings,report=None):
    settings.validate()
    path=Path(path)
    allowed={"png":(".png",),"jpg":(".jpg",".jpeg"),"svg":(".svg",),"pdf":(".pdf",)}[settings.format]
    if path.suffix.lower() not in allowed:
        raise ValueError(f"Extensia trebuie sa fie {allowed[0]} pentru formatul ales.")
    kwargs=dict(dpi=settings.dpi,format="jpeg" if settings.format=="jpg" else settings.format,
                transparent=settings.background.startswith("transparent"))
    if settings.format=="jpg":
        kwargs["pil_kwargs"]=dict(quality=settings.jpeg_quality,optimize=True)
    try:
        with rc_context({"savefig.bbox":None}):
            from .plot_presentation import export_presentation
            with export_presentation(figure,settings),export_appearance(figure,settings):
                with export_legend(figure,settings,report):
                    with report_layout(figure,settings,report):
                        with export_fonts(figure,settings):
                            figure.savefig(path,facecolor=figure.get_facecolor(),edgecolor=figure.get_edgecolor(),**kwargs)
    finally:
        figure.canvas.draw_idle()
