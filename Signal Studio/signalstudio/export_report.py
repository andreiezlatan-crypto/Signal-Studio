"""Temporary export-only report panels. Numerical measurements are never recomputed."""
from contextlib import contextmanager
import math
import textwrap
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import EngFormatter
from matplotlib.text import Text
from matplotlib.transforms import ScaledTranslation
from .localization import tr
from .eye_measurements import EYE_FIELDS, EYE_KEYS, format_eye_value


EYE=list(EYE_FIELDS)
EYE_EXTRA=[('eye_opening_percent','Deschidere verticala'),('eye_width_percent','Eye width / UI'),
           ('eye_noise_zero_rms_v','Zgomot nivel 0 RMS'),('eye_noise_one_rms_v','Zgomot nivel 1 RMS'),
           ('eye_q_factor','Factor Q estimat'),('eye_bin_time_s','Rezolutie hist. X'),
           ('eye_bin_voltage_v','Rezolutie hist. Y'),('eye_total_population','Populatie eye')]
EYE_EXTRA=[(key,label) for key,label in EYE_EXTRA if key not in EYE_KEYS]
WAVE=[('peak_to_peak_v','Tensiune peak-to-peak'),('min_v','Minim'),('max_v','Maxim'),
      ('mean_v','Medie'),('rms_v','RMS'),('frequency_hz','Frecventa fronturilor'),
      ('period_jitter_pp_s','Jitter perioada P2P'),('period_jitter_rms_s','Jitter perioada RMS'),
      ('rise_10_90_s','Rise time 10–90%'),('fall_10_90_s','Fall time 90–10%')]


def formatted(key,value):
    if value is None or isinstance(value,float) and not math.isfinite(value):return 'N/A'
    if isinstance(value,(float,int)):
        for suffix,unit in (('_s','s'),('_v','V'),('_hz','Hz')):
            if key.endswith(suffix):return EngFormatter(unit=unit,places=3)(value)
        if key.endswith('_percent'):return f'{value:.4g} %'
        return f'{value:.7g}'
    return str(value)


def measurement_rows(report,detail,keys=None,hide_unavailable=False):
    if report.get('comparison_reports'):
        return [(part['label']+' · '+label,value) for part in report['comparison_reports']
                for label,value in measurement_rows(part,detail,keys,hide_unavailable)]
    metrics=report.get('metrics',{});eye=report.get('mode')=='Eye diagram'
    fields=EYE+(EYE_EXTRA if detail=='detailed' else []) if eye else WAVE
    if detail=='custom':
        from .characteristics_panel import GROUPS
        labels={key:label for rows in GROUPS.values() for key,label,_ in rows}
        fields=[(key,labels[key]) for key in (keys or []) if key in labels]
    result=[(tr(label),format_eye_value(key,metrics.get(key),report.get("xunit","ns"),report.get("yunit","V")) or formatted(key,metrics.get(key))) for key,label in fields]
    if hide_unavailable:result=[row for row in result if row[1]!='N/A']
    return result


def marker_rows(report):
    dx,dy=report.get('display_shift',(0.,0.));xs=report.get('xscale',1.);ys=report.get('yscale',1.)
    return [(str(marker.get('name','Marker')),f"{(marker['t']+dx)/xs:.7g}",f"{(marker['v']+dy)/ys:.7g}")
            for marker in report.get('markers',[])]


def wrap(text,width,font_px):
    return textwrap.fill(str(text),width=max(8,int(width/(font_px*.56))),break_long_words=True,break_on_hyphens=False)


@contextmanager
def report_layout(figure,settings,report=None):
    right=settings.measurements_table or settings.legend and settings.legend_outside and figure.axes and figure.axes[0].get_legend() is not None
    bottom=settings.markers_table
    if not right and not bottom:
        yield;return
    if (settings.measurements_table or bottom) and report is None:
        raise ValueError('Tabelele necesita contextul semnalului. Foloseste Export din Signal Studio.')
    report=report or {};original_axes=[ax for ax in figure.axes if ax.get_visible()]
    if not original_axes:raise ValueError('Nu exista un grafic pentru export.')
    main=original_axes[0];engine=figure.get_layout_engine();current=figure.gca()
    positions={ax:ax.get_position().frozen() for ax in original_axes}
    legends=[];fonts=[];added=[];tick_styles=[];label_pads=[];title_offsets=[]
    width,height=settings.width,settings.height
    scale=min(width/1920,height/1080)*settings.font_scale/100
    font_px=settings.table_font_px/.9 if settings.table_font_px else max(11.,(15 if settings.measurement_detail=='detailed' else 18)*scale)
    font_pt=font_px*72/settings.dpi
    legend_px=settings.legend_font_px or font_px*.92
    margin=max(14.,width*.018);gap=max(18.,width*.018)
    sidebar=width*settings.sidebar_percent/100 if right else 0.
    marker_data=marker_rows(report) if bottom else []
    row_height=font_px*1.65
    footer_height=max(100*scale,(len(marker_data)+3.7)*row_height) if bottom else 0.
    if footer_height>height*.43:raise ValueError('Prea multi markeri pentru aceasta inaltime. Mareste inaltimea exportului sau micsoreaza fonturile.')
    x_px=settings.x_font_px or settings.axis_font_px or font_px*1.15
    y_px=settings.y_font_px or settings.axis_font_px or font_px*1.15
    left=margin+max(55.,y_px*3.8);base=margin+footer_height+max(font_px*3.6 if bottom else font_px*3.,x_px*4.8)
    top=height-max(52.,(settings.title_font_px or font_px*1.5)*2.2)
    colorbar_space=y_px*4. if any(getattr(ax,'_colorbar',None) is not None for ax in original_axes) else 0.
    graph_right=width-margin-sidebar-(gap if right else 0)-colorbar_space
    if graph_right-left<300*scale or top-base<180*scale:
        raise ValueError('Dimensiunile sunt prea mici pentru grafic si tabele. Alege Full HD/4K sau mareste inaltimea.')
    screen_light=settings.background=='screen' and sum(figure.get_facecolor()[:3])/3>.6
    light=settings.background in ('white','transparent') or screen_light
    foreground='#162432' if light else '#e5eef6'
    panel_bg='none' if settings.background.startswith('transparent') else '#f3f6fa' if light else '#142130'
    if settings.background=='screen' and not light and max(figure.get_facecolor()[:3])-min(figure.get_facecolor()[:3])<.01:panel_bg='#141414'
    border='#c4d1df' if light else '#3b5168'
    def panel(rect):
        ax=figure.add_axes([rect[0]/width,rect[1]/height,rect[2]/width,rect[3]/height],label=f'ss-export-panel-{len(added)}')
        added.append(ax);ax.set_axis_off()
        ax.add_patch(FancyBboxPatch((0,0),1,1,boxstyle='round,pad=0.008,rounding_size=0.018',
            transform=ax.transAxes,facecolor=panel_bg,edgecolor=border,lw=.7,clip_on=False))
        return ax
    def text(ax,x,y,value,*,size=1.,weight='normal',ha='left',va='top',color=foreground):
        return ax.text(x,y,tr(value),transform=ax.transAxes,fontsize=font_pt*size,fontweight=weight,
                       color=color,ha=ha,va=va,linespacing=1.3)
    try:
        figure.set_layout_engine('none')
        # Preserve font ratios, but adapt the plot to the report's pixel dimensions.
        largest=max(main.xaxis.label.get_fontsize(),main.yaxis.label.get_fontsize(),main.title.get_fontsize(),1)
        factor=min(1.,font_pt*1.25/largest)
        for ax in original_axes:
            for axis in (ax.xaxis,ax.yaxis):
                label_pads.append((axis,axis.labelpad));axis.labelpad*=factor
                for which in ('major','minor'):
                    ticks=axis.get_major_ticks() if which=='major' else axis.get_minor_ticks()
                    if not ticks:continue
                    tick=ticks[0];old=axis.get_tick_params(which=which).copy()
                    old.update(length=tick.tick1line.get_markersize(),width=tick.tick1line.get_markeredgewidth(),
                               pad=tick.get_pad(),labelsize=tick.label1.get_fontsize())
                    tick_styles.append((axis,which,old))
            titles=[ax.title,ax._left_title,ax._right_title]
            title_offsets.append((ax,ax.titleOffsetTrans,[(title,title.get_transform()) for title in titles]))
            pad=ax.titleOffsetTrans.transform((0,0))[1]/figure.dpi*72
            ax.titleOffsetTrans=ScaledTranslation(0,pad*factor/72,figure.dpi_scale_trans)
            for title in titles:title.set_transform(ax.transAxes+ax.titleOffsetTrans)
            for item in ax.findobj(match=Text):
                fonts.append((item,item.get_fontsize()));item.set_fontsize(item.get_fontsize()*factor)
        for axis,which,old in tick_styles:
            axis.set_tick_params(which=which,length=old['length']*factor,width=max(.25,old['width']*factor),
                                 pad=old['pad']*factor,labelsize=old['labelsize']*factor)
        x0=min(p.x0 for p in positions.values());y0=min(p.y0 for p in positions.values())
        x1=max(p.x1 for p in positions.values());y1=max(p.y1 for p in positions.values())
        for ax,p in positions.items():
            ax.set_position([(left+(p.x0-x0)/(x1-x0)*(graph_right-left))/width,
                             (base+(p.y0-y0)/(y1-y0)*(top-base))/height,
                             p.width/(x1-x0)*(graph_right-left)/width,p.height/(y1-y0)*(top-base)/height])
        labels=[];handles=[]
        for ax in original_axes:
            legend=ax.get_legend()
            if legend and settings.legend and settings.legend_outside:
                labels.extend(t.get_text() for t in legend.get_texts());handles.extend(legend.legend_handles)
                legends.append((legend,legend.get_visible()));legend.set_visible(False)
        if right:
            rect=(width-margin-sidebar,base,sidebar,top-base)
            side=panel(rect);available=rect[3];y=.97;inset=.045
            if labels:
                text(side,inset,y,'LEGENDA CANALE',size=1.05,weight='bold');y-=row_height*1.4/available
                for handle,label in zip(handles,labels):
                    wrapped=wrap(label,sidebar*.83,legend_px)
                    # Use actual proxy color from the on-screen legend.
                    color=handle.get_color() if hasattr(handle,'get_color') else foreground
                    side.plot([inset,inset+.055],[y-.009,y-.009],transform=side.transAxes,color=color,lw=2.2,clip_on=False)
                    text(side,inset+.075,y,wrapped,size=legend_px/font_px)
                    y-=(wrapped.count('\n')+1)*legend_px*1.4/available+.012
                    if y<.05:raise ValueError('Legenda nu incape. Mareste inaltimea exportului sau redu fonturile.')
                y-=row_height*.55/available
            if settings.measurements_table:
                text(side,inset,y,'CARACTERISTICI SEMNAL',size=1.05,weight='bold');y-=row_height*1.4/available
                identity=wrap(report.get('channel_label','Canal selectat'),sidebar*.91,font_px*.9)
                text(side,inset,y,identity,size=.9);y-=(identity.count('\n')+1)*font_px*1.35/available+.025
                rows=measurement_rows(report,settings.measurement_detail,settings.measurement_keys,settings.hide_unavailable)
                for label,value in rows:
                    label=wrap(label,sidebar*.55,font_px*.9);value=wrap(value,sidebar*.32,font_px*.9)
                    used=max(label.count('\n'),value.count('\n'))+1
                    if y-used*font_px*1.4/available<.095:
                        raise ValueError('Tabelul de caracteristici nu incape. Alege valori esentiale, mareste inaltimea sau redu fonturile.')
                    text(side,inset,y,label,size=.9);text(side,.955,y,value,size=.9,ha='right')
                    y-=max(row_height,used*font_px*1.4)/available
                note='Masuratori pe date originale.\nN/A = indisponibil; jitter observat / binning.'
                if report.get('metrics',{}).get('eye_source_samples'):
                    note=('Masuratori pe waveform original.\nPCHIP; crossing la prag exact.' if report['metrics'].get('eye_interpolation')=='pchip' else
                          'Masuratori pe waveform original.\nLiniar; crossing la prag exact.')
                text(side,inset,.065,note,size=.7)
        if bottom:
            foot=panel((margin,margin,width-2*margin,footer_height));fw=width-2*margin;fh=footer_height
            text(foot,.018,.91,'MARKERI — coordonate pe axele exportate',weight='bold',size=1.02)
            y=.91-row_height*1.5/fh
            for x,label in ((.02,'Nume'),(.64,'X ('+report.get('xunit','s')+')'),(.94,'Y ('+report.get('yunit','V')+')')):
                text(foot,x,y,label,weight='bold',ha='left' if x==.02 else 'right',size=.9)
            y-=row_height/fh
            if not marker_data:text(foot,.02,y,'Niciun marker definit.',size=.9)
            for name,xvalue,yvalue in marker_data:
                name=wrap(name,fw*.5,font_px*.9)
                used=name.count('\n')+1
                if y-used*font_px*1.4/fh<.02:raise ValueError('Numele markerilor nu incap. Mareste inaltimea exportului sau redu fonturile.')
                text(foot,.02,y,name,size=.9);text(foot,.64,y,xvalue,ha='right',size=.9);text(foot,.94,y,yvalue,ha='right',size=.9)
                y-=max(row_height,used*font_px*1.4)/fh
        yield
    finally:
        for ax in added:ax.remove()
        for legend,visible in legends:legend.set_visible(visible)
        for axis,which,old in tick_styles:axis.set_tick_params(which=which,**old)
        for axis,pad in label_pads:axis.labelpad=pad
        for ax,offset,titles in title_offsets:
            ax.titleOffsetTrans=offset
            for title,transform in titles:title.set_transform(transform)
        for item,size in fonts:item.set_fontsize(size)
        for ax,p in positions.items():ax.set_position(p,which='both')
        figure.set_layout_engine(engine)
        if current in figure.axes:figure.sca(current)
