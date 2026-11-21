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


def fit_export_labels(figure):
    # Hidden colorbars/manual report panels use a fixed layout. Explicit export
    # fonts can exceed its original margins, so measure real labels after sizing.
    from matplotlib.layout_engine import ConstrainedLayoutEngine,TightLayoutEngine
    if isinstance(figure.get_layout_engine(),(ConstrainedLayoutEngine,TightLayoutEngine)):return
    for _ in range(3):
        figure.canvas.draw();renderer=figure._get_renderer()
        axes=[ax for ax in figure.axes if ax.get_visible()]
        bounds=[ax.get_tightbbox(renderer) for ax in axes];bounds=[b for b in bounds if b is not None]
        if not bounds:return
        width,height=figure.bbox.width,figure.bbox.height;pad=8
        left=max(0,pad-min(b.x0 for b in bounds));right=max(0,max(b.x1 for b in bounds)-width+pad)
        bottom=max(0,pad-min(b.y0 for b in bounds));top=max(0,max(b.y1 for b in bounds)-height+pad)
        if max(left,right,bottom,top)<.5:return
        for ax in axes:
            p=ax.get_position();sx=max(.5,1-(left+right)/width);sy=max(.5,1-(bottom+top)/height)
            ax.set_position([p.x0*sx+left/width,p.y0*sy+bottom/height,p.width*sx,p.height*sy])


@contextmanager
def export_legend(figure,settings,report):
    if not settings.legend or settings.legend_fields is None and settings.legend_channel_ids is None:
        yield;return
    from .plot_presentation import main_axes
    saved=[]
    try:
        for index,ax in enumerate(main_axes(figure)):
            old=ax.get_legend()
            if old is None:continue
            grouped=(report or {}).get('channels_by_axes')
            metadata=grouped[index] if grouped is not None else (report or {}).get('channels',[])
            if not metadata:raise ValueError('Personalizarea legendei necesita canalele graficului. Foloseste Export din Signal Studio.')
            if len(metadata)!=len(old.legend_handles):raise ValueError('Canalele legendei s-au schimbat. Redeschide setarile de export.')
            handles=[];labels=[]
            for handle,label,channel in zip(old.legend_handles,old.get_texts(),metadata):
                if channel is not None and settings.legend_channel_ids is not None and channel['channel'] not in settings.legend_channel_ids:continue
                handles.append(handle);labels.append(channel_caption(channel,settings.legend_fields) if channel is not None and settings.legend_fields is not None else label.get_text())
            saved.append((ax,old))
            if handles:
                frame=old.get_frame()
                ax.legend(handles,labels,loc=old._loc,ncols=old._ncols,prop=old.prop,
                    bbox_to_anchor=old.get_bbox_to_anchor().transformed(ax.transAxes.inverted()),bbox_transform=ax.transAxes,
                    facecolor=frame.get_facecolor(),edgecolor=frame.get_edgecolor(),
                    framealpha=frame.get_alpha(),labelcolor=old.get_texts()[0].get_color())
            else:ax.legend_=None
        yield
    finally:
        for ax,old in reversed(saved):
            if ax.get_legend() is not None:ax.get_legend().remove()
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
        fit_export_labels(figure)
        yield
    finally:
        for axis,which,size in ticks:axis.set_tick_params(which=which,labelsize=size)
        for text,size in saved.items():text.set_fontsize(size)
