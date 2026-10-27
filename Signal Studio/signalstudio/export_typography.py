"""Export-only legend content and explicit font sizes in final image pixels."""
from contextlib import contextmanager
from matplotlib.text import Text
from .localization import tr

LEGEND_FIELDS=[('channel','Identificator CH'),('name','Nume semnal'),('role','Tip semnal'),('style','Mod redare'),('opacity','Opacitate')]


def channel_caption(channel,selected):
    parts=[]
    for key,_ in LEGEND_FIELDS:
        if key not in selected:continue
        if key=='channel':parts.append(f"CH{channel['channel']}")
        elif key=='opacity':parts.append(f"{channel.get('opacity',1)*100:g}%")
        elif channel.get(key):parts.append(tr(str(channel[key])))
    return ' · '.join(parts)


@contextmanager
def export_legend(figure,settings,report):
    if not settings.legend or settings.legend_fields is None and settings.legend_channel_ids is None:
        yield;return
    if not figure.axes or not figure.axes[0].get_legend():yield;return
    ax=figure.axes[0];old=ax.get_legend();metadata=(report or {}).get('channels',[])
    if not metadata:raise ValueError('Personalizarea legendei necesita canalele graficului. Foloseste Export din Signal Studio.')
    if len(metadata)!=len(old.legend_handles):raise ValueError('Canalele legendei s-au schimbat. Redeschide setarile de export.')
    handles=[];labels=[]
    for handle,label,channel in zip(old.legend_handles,old.get_texts(),metadata):
        if settings.legend_channel_ids is not None and channel['channel'] not in settings.legend_channel_ids:continue
        handles.append(handle);labels.append(channel_caption(channel,settings.legend_fields) if settings.legend_fields is not None else label.get_text())
    new=None
    try:
        if handles:
            frame=old.get_frame()
            new=ax.legend(handles,labels,loc=old._loc,ncols=old._ncols,prop=old.prop,
                          bbox_to_anchor=old.get_bbox_to_anchor().transformed(ax.transAxes.inverted()),bbox_transform=ax.transAxes,
                          facecolor=frame.get_facecolor(),edgecolor=frame.get_edgecolor(),
                          framealpha=frame.get_alpha(),labelcolor=old.get_texts()[0].get_color())
        else:ax.legend_=None
        yield
    finally:
        if new is not None:new.remove()
        ax.legend_=old


@contextmanager
def export_fonts(figure,settings):
    saved={};ticks=[]
    def change(text,pixels):
        if pixels:
            saved.setdefault(text,text.get_fontsize());text.set_fontsize(pixels*72/settings.dpi)
    try:
        for ax in figure.axes:
            if ax.get_label().startswith('ss-export-panel'):continue
            for text in (ax.title,ax._left_title,ax._right_title):change(text,settings.title_font_px)
            for axis in (ax.xaxis,ax.yaxis):
                pixels=(settings.x_font_px if axis is ax.xaxis else settings.y_font_px) or settings.axis_font_px
                if pixels:
                    for which in ('major','minor'):
                        current=axis.get_major_ticks() if which=='major' else axis.get_minor_ticks()
                        if current:
                            ticks.append((axis,which,current[0].label1.get_fontsize()))
                change(axis.label,pixels);change(axis.get_offset_text(),pixels)
                for tick in [*axis.get_major_ticks(),*axis.get_minor_ticks()]:
                    change(tick.label1,pixels);change(tick.label2,pixels)
                if pixels:axis.set_tick_params(which='both',labelsize=pixels*72/settings.dpi)
            legend=ax.get_legend()
            if legend:
                for text in legend.get_texts():change(text,settings.legend_font_px)
            for text in ax.findobj(match=Text):
                if (text.get_gid() or '').startswith(('ss-marker-','ss-region-')):change(text,settings.marker_font_px)
        yield
    finally:
        for axis,which,size in ticks:axis.set_tick_params(which=which,labelsize=size)
        for text,size in saved.items():text.set_fontsize(size)
