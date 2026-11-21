"""Reuse configured chart rendering without reimporting files or refolding eyes."""
import copy
from dataclasses import dataclass
import numpy as np
from PySide6 import QtCore,QtWidgets as Q
from matplotlib.collections import QuadMesh,PathCollection,LineCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon,Rectangle
from matplotlib.text import Annotation
from .eye_publication import PublicationEyeImage
from .appearance import palette

TIME={'s':1.,'ms':1e-3,'us':1e-6,'ns':1e-9,'ps':1e-12}
VOLT={'V':1.,'mV':1e-3}


def _value(widget):
    if isinstance(widget,Q.QComboBox):return widget.currentText()
    if isinstance(widget,(Q.QAbstractSpinBox,Q.QSlider)) and hasattr(widget,'value'):return widget.value()
    if isinstance(widget,Q.QLineEdit):return widget.text()
    if isinstance(widget,Q.QCheckBox):return widget.isChecked()


def capture_channel_state(studio):
    controls={name:_value(widget) for name,widget in vars(studio).items()
              if name not in ('clock','settings_search') and isinstance(widget,Q.QWidget) and _value(widget) is not None}
    reference=studio.reference()
    attributes={name:copy.deepcopy(getattr(studio,name)) for name in
                ('markers','regions','region_color','eye_time_shift_s','axis_tick_steps','mask_provenance')}
    attributes['mask_polygons']=None if studio.mask_polygons is None else [np.asarray(p).tolist() for p in studio.mask_polygons]
    return dict(controls=controls,attributes=attributes,clock_channel=reference.channel if reference else None,
                limits=[list(studio.ax.get_xlim()),list(studio.ax.get_ylim())])


def restore_channel_state(studio,state):
    for name,value in state.get('controls',{}).items():
        widget=getattr(studio,name,None)
        if widget is None:continue
        blocker=QtCore.QSignalBlocker(widget)
        if isinstance(widget,Q.QComboBox):widget.setCurrentText(value)
        elif isinstance(widget,(Q.QAbstractSpinBox,Q.QSlider)):widget.setValue(value)
        elif isinstance(widget,Q.QLineEdit):widget.setText(value)
        elif isinstance(widget,Q.QCheckBox):widget.setChecked(value)
        del blocker
    for name,value in state.get('attributes',{}).items():
        if name not in ('markers','regions','region_color','eye_time_shift_s','axis_tick_steps','mask_provenance','mask_polygons'):continue
        if name=='mask_polygons' and value is not None:value=[np.asarray(p,dtype=float) for p in value]
        setattr(studio,name,copy.deepcopy(value))
    channel=state.get('clock_channel')
    index=next((i for i,s in enumerate(studio.signals) if s.channel==channel),-1)
    blocker=QtCore.QSignalBlocker(studio.clock);studio.clock.setCurrentIndex(max(0,studio.clock.findData(index)));del blocker


@dataclass
class ConfiguredInput:
    studio: object
    source: object
    label: str


def configured_inputs(workspace):
    active=workspace.active
    entries=[];seen=set()
    def add(panel,source):
        if source is None or source.kind not in ('eye','waveform','sparameter'):return
        key=(id(panel.studio),source.channel)
        if key in seen:return
        seen.add(key);entries.append(ConfiguredInput(panel.studio,source,f'G{getattr(panel,"number",1)} · CH{source.channel} · {source.name}'))
    add(active,active.studio.selected())
    visible=workspace.base_numbers() if hasattr(workspace,'base_numbers') else []
    for panel in getattr(workspace,'panels',[]):
        if panel is not active and (panel.number in visible or panel.user_selected):add(panel,panel.studio.selected())
    for source in active.studio.signals:add(active,source)
    return entries


def snapshot(entry):
    from .signal_studio import Studio
    original=entry.studio;selected=entry.source is original.selected()
    if selected and not original.overlay_channels:
        if original.render_timer.isActive() or original.render_pending or original.metrics.get('name')!=entry.source.name:
            original.render_timer.stop();original.render()
        if 'status' in original.metrics:raise ValueError(str(original.metrics['status']))
        return _record(original,entry,entry.source)
    saved=capture_channel_state(original) if selected else entry.source.view_state.get('configured',{})
    clone=Studio();clone.set_render_suspended(True)
    clone.figure.set_size_inches(original.figure.get_size_inches(),forward=False)
    clone.canvas.resize(original.canvas.size())
    try:
        # Share immutable sample arrays, keep mutable metadata and caches separate.
        for source in original.signals:
            data=copy.copy(source)
            for key,value in vars(source).items():
                if isinstance(value,dict):setattr(data,key,dict(value) if key.endswith('_cache') or key=='eye_visual_grid' else copy.deepcopy(value))
                elif isinstance(value,list):setattr(data,key,copy.deepcopy(value))
            if isinstance(data.eye_visual_grid,dict):data.eye_visual_grid=dict(data.eye_visual_grid)
            clone.add_signal(data)
        index=next((i for i,s in enumerate(clone.signals) if s.channel==entry.source.channel),None)
        if index is None:raise ValueError('Canalul nu mai este încărcat. Redeschide comparația.')
        clone.list.setCurrentRow(index);data=clone.selected()
        clone.refreshing=True
        if saved:restore_channel_state(clone,saved)
        else:
            # Older sessions still retain per-channel UI, ranges and eye shifts.
            restore_channel_state(clone,capture_channel_state(original))
            clone.restore_channel_view_state(data)
        clone.overlay_channels=False;clone.eye_overlay.setChecked(False)
        clone.sync_channel_controls(data);clone.refreshing=False
        clone.render_timer.stop();clone.render()
        if 'status' in clone.metrics:raise ValueError(entry.label+': '+str(clone.metrics['status']))
        if saved.get('limits'):
            clone.ax.set_xlim(saved['limits'][0]);clone.ax.set_ylim(saved['limits'][1])
        clone.canvas.draw()
        return _record(clone,entry,data)
    finally:clone.close();clone.deleteLater()


def _record(studio,entry,data):
    domain='frequency' if data.kind=='sparameter' else 'eye' if studio.mode.currentText()=='Eye diagram' else 'time'
    bars=[]
    for ax in studio.figure.axes:
        bar=getattr(ax,'_colorbar',None)
        if bar is not None:bars.append(dict(norm=copy.copy(bar.norm),cmap=bar.cmap,label=ax.get_ylabel()))
    for item in getattr(studio.figure,'_ss_hidden_colorbars',[]):
        if studio.ax in item['parents']:
            bars.append(dict(norm=copy.copy(item['mappable'].norm),cmap=item['mappable'].get_cmap(),label=item['label']))
    return dict(axes=studio.ax,source=data,label=entry.label,domain=domain,colorbars=bars,
                xunit='GHz' if domain=='frequency' else studio.xunit.currentText(),
                yunit=data.sparam_view if domain=='frequency' else studio.yunit.currentText(),
                ui_ps=studio.ui.value(),metrics=dict(studio.metrics),clock=studio.clock_recovery_report(),report=studio.export_report_context())


def _transform(source,target,transform):
    if transform is source.transAxes:return target.transAxes,'axes'
    if transform is source.get_xaxis_transform():return target.get_xaxis_transform(),'xaxis'
    if transform is source.get_yaxis_transform():return target.get_yaxis_transform(),'yaxis'
    return target.transData,'data'


def _copy_axes(source,target,fx,fy,dx=0.):
    artists=[]
    for image in source.images:
        extent=np.asarray(image.get_extent())*np.array([fx,fx,fy,fy])
        extent[:2]+=dx
        if isinstance(image,PublicationEyeImage):
            artist=PublicationEyeImage(target,image.density,extent=extent,mapper=image.mapper,
                cmap=image.get_cmap(),norm=copy.copy(image.norm),opacity=image.get_alpha(),zorder=image.get_zorder(),
                auxiliary=image.auxiliary,sampler=image.sampler)
        else:
            artist=target.imshow(image.get_array(),extent=extent,origin=image.origin,aspect='auto',
                cmap=image.get_cmap(),norm=copy.copy(image.norm),alpha=image.get_alpha(),
                interpolation=image.get_interpolation(),interpolation_stage='rgba',zorder=image.get_zorder())
        artist.set_gid(image.get_gid());artists.append(artist)
    for line in source.lines:
        if not line.get_visible():continue
        transform,kind=_transform(source,target,line.get_transform())
        x=np.asarray(line.get_xdata(),dtype=float);y=np.asarray(line.get_ydata(),dtype=float)
        artist=Line2D(x*fx+dx if kind in ('data','xaxis') else x,y*(fy if kind in ('data','yaxis') else 1),
            color=line.get_color(),lw=line.get_linewidth(),ls=line.get_linestyle(),alpha=line.get_alpha(),
            marker=line.get_marker(),markersize=line.get_markersize(),markevery=line.get_markevery(),
            markerfacecolor=line.get_markerfacecolor(),markeredgecolor=line.get_markeredgecolor(),markeredgewidth=line.get_markeredgewidth(),
            label=line.get_label(),zorder=line.get_zorder(),transform=transform)
        artist.set_gid(line.get_gid());target.add_line(artist);artists.append(artist)
    for collection in source.collections:
        if not collection.get_visible():continue
        if isinstance(collection,QuadMesh):
            coords=collection.get_coordinates();h=collection.get_array()
            artist=target.pcolormesh(coords[...,0]*fx+dx,coords[...,1]*fy,h,
                cmap=collection.get_cmap(),norm=copy.copy(collection.norm),alpha=collection.get_alpha(),shading='flat')
        elif isinstance(collection,LineCollection):
            artist=LineCollection([np.asarray(s)*[fx,fy]+[dx,0] for s in collection.get_segments()],
                colors=collection.get_colors(),linewidths=collection.get_linewidths(),alpha=collection.get_alpha())
            target.add_collection(artist)
        elif isinstance(collection,PathCollection):
            points=collection.get_offsets();artist=target.scatter(points[:,0]*fx+dx,points[:,1]*fy,
                s=collection.get_sizes(),c=collection.get_facecolors(),alpha=collection.get_alpha(),linewidths=collection.get_linewidths())
        else:continue
        artist.set_gid(collection.get_gid());artist.set_zorder(collection.get_zorder());artists.append(artist)
    for patch in source.patches:
        if not patch.get_visible():continue
        points=source.transData.inverted().transform(patch.get_transform().transform(patch.get_path().vertices))*[fx,fy]
        points[:,0]+=dx
        artist=Polygon(points,closed=True,facecolor=patch.get_facecolor(),edgecolor=patch.get_edgecolor(),
            alpha=patch.get_alpha(),lw=patch.get_linewidth(),ls=patch.get_linestyle(),zorder=patch.get_zorder())
        artist.set_gid(patch.get_gid());target.add_patch(artist);artists.append(artist)
    for text in source.texts:
        if not text.get_visible() and (text.get_gid() or '') not in ('display_persistence_scope','density_visibility_scope'):continue
        if isinstance(text,Annotation):
            xy=np.asarray(text.xy)*[fx,fy]+[dx,0] if text.xycoords=='data' else text.xy
            position=np.asarray(text.get_position())*[fx,fy]+[dx,0] if text.anncoords=='data' else text.get_position()
            artist=target.annotate(text.get_text(),xy,xytext=position,xycoords=text.xycoords,textcoords=text.anncoords,
                arrowprops=copy.deepcopy(text.arrowprops),fontproperties=copy.copy(text.get_fontproperties()),color=text.get_color())
        else:
            transform,kind=_transform(source,target,text.get_transform());x,y=text.get_position()
            artist=target.text(x*fx+dx if kind in ('data','xaxis') else x,y*(fy if kind in ('data','yaxis') else 1),text.get_text(),
                transform=transform,fontproperties=copy.copy(text.get_fontproperties()),color=text.get_color(),
                ha=text.get_ha(),va=text.get_va(),rotation=text.get_rotation(),alpha=text.get_alpha())
        box=text.get_bbox_patch()
        artist.set_gid(text.get_gid())
        if isinstance(artist,Annotation) and (artist.get_gid() or '').startswith('ss-marker'):
            artist.draggable(use_blit=False)
        if hasattr(text,'_ss_clean_text'):artist._ss_clean_text=text._ss_clean_text
        if hasattr(text,'_ss_full_text'):artist._ss_full_text=text._ss_full_text
        if box is not None:artist.set_bbox(dict(boxstyle=copy.copy(box.get_boxstyle()),facecolor=box.get_facecolor(),edgecolor=box.get_edgecolor(),alpha=box.get_alpha()))
        artists.append(artist)
    clip=Rectangle((source.get_xlim()[0]*fx+dx,source.get_ylim()[0]*fy),np.diff(source.get_xlim())[0]*fx,np.diff(source.get_ylim())[0]*fy,transform=target.transData)
    for artist in artists:
        artist.set_clip_path(clip)
        artist.set_clip_box(target.bbox)


def comparison_from_snapshots(a,b,mode,figure,common=False,align=False,normalize_ui=False,normalize_window=False,time_reference=None):
    if a['domain']!=b['domain']:raise ValueError('Alege două grafice configurate cu același tip de analiză (Eye / Semnal / S-parameter).')
    if a['domain']=='frequency' and (a['yunit']!=b['yunit'] or a['source'].sparam_parameter!=b['source'].sparam_parameter):
        raise ValueError('Alege același parametru S și aceeași mărime pe ambele grafice.')
    if normalize_ui:
        if a['domain']!='eye':raise ValueError('Axa în UI este disponibilă doar pentru eye diagram.')
        if any(not np.isfinite(r['ui_ps']) or r['ui_ps']<=0 for r in (a,b)):
            raise ValueError('Configurează o durată UI pozitivă și corectă pentru fiecare eye diagram.')
    if normalize_window:
        if a['domain']!='eye' or normalize_ui:raise ValueError('Alege o singură normalizare a axei eye.')
        if any(not np.isfinite(r['axes'].get_xlim()).all() or np.diff(r['axes'].get_xlim())[0]<=0 for r in (a,b)):
            raise ValueError('Fereastra eye trebuie să aibă o durată pozitivă.')
    reference_index=None
    stretch=[1.,1.]
    if time_reference is not None:
        if time_reference not in ('A','B') or a['domain'] not in ('eye','time') or normalize_ui or normalize_window or mode=='Diferență':
            raise ValueError('Maparea artificială necesită două grafice temporale și o referință A sau B, în afișare separată sau suprapusă.')
        reference_index=0 if time_reference=='A' else 1
        spans=[np.diff(r['axes'].get_xlim())[0]*TIME[r['xunit']] for r in (a,b)]
        if any(not np.isfinite(r['axes'].get_xlim()).all() or not np.isfinite(span) or span<=0 for r,span in zip((a,b),spans)):
            raise ValueError('Maparea necesită două intervale temporale finite, cu durată pozitivă.')
        stretch[1-reference_index]=spans[reference_index]/spans[1-reference_index]
    figure.clear();figure.set_layout_engine('constrained');figure.set_facecolor(palette(plot=True)['plot'])
    axes=list(figure.subplots(2,1)) if mode=='Separat' else [figure.add_subplot(111)]
    xunit='%' if normalize_window else 'UI' if normalize_ui else (a,b)[reference_index]['xunit'] if reference_index is not None else a['xunit']
    def factors(record):
        if a['domain']=='frequency':return (1.,1.)
        xscale=np.diff(record['axes'].get_xlim())[0]*TIME[record['xunit']]/100 if normalize_window else record['ui_ps']*1e-12 if normalize_ui else TIME[xunit]
        index=0 if record is a else 1
        return TIME[record['xunit']]/xscale*stretch[index],VOLT[record['yunit']]/VOLT[a['yunit']]
    shifts=[-r['axes'].get_xlim()[0]*factors(r)[0] for r in (a,b)] if normalize_window else [0.,a['axes'].get_xlim()[0]*factors(a)[0]-b['axes'].get_xlim()[0]*factors(b)[0] if align and mode!='Separat' else 0.]
    if reference_index is not None:
        reference=(a,b)[reference_index]
        shifts=[reference['axes'].get_xlim()[0]-r['axes'].get_xlim()[0]*factors(r)[0] for r in (a,b)]
    for i,record in enumerate((a,b)):
        ax=axes[i] if mode=='Separat' else axes[0];src=record['axes'];fx,fy=factors(record)
        _copy_axes(src,ax,fx,fy,shifts[i])
        base=a if common or mode!='Separat' else record;bx,by=factors(base);base_ax=base['axes']
        ax.set_xlim((0,100) if normalize_window else np.asarray(base_ax.get_xlim())*bx);ax.set_ylim(np.asarray(base_ax.get_ylim())*by)
        if reference_index is not None:ax.set_xlim(reference['axes'].get_xlim())
        labels=record if mode=='Separat' else a;style_ax=labels['axes']
        ax.set_facecolor(style_ax.get_facecolor());ax.tick_params(labelsize=style_ax.xaxis.get_ticklabels()[0].get_fontsize() if style_ax.xaxis.get_ticklabels() else 9)
        xlabel=style_ax.get_xlabel().replace('['+labels['xunit']+']','['+xunit+']')
        if normalize_ui and '[UI]' not in xlabel:xlabel='Time [UI]'
        if normalize_window:xlabel='Window position [%]'
        ylabel=style_ax.get_ylabel().replace('['+labels['yunit']+']','['+a['yunit']+']')
        ax.set_xlabel(xlabel,fontproperties=copy.copy(style_ax.xaxis.label.get_fontproperties()))
        ax.set_ylabel(ylabel,fontproperties=copy.copy(style_ax.yaxis.label.get_fontproperties()))
        ax.set_title(style_ax.get_title(),fontproperties=copy.copy(style_ax.title.get_fontproperties()))
        from matplotlib.ticker import MultipleLocator,AutoMinorLocator
        for axis,base_axis,factor in ((ax.xaxis,base_ax.xaxis,bx),(ax.yaxis,base_ax.yaxis,by)):
            if reference_index is not None and axis is ax.xaxis:
                axis.set_major_locator(copy.copy(reference['axes'].xaxis.get_major_locator()))
                axis.set_minor_locator(copy.copy(reference['axes'].xaxis.get_minor_locator()))
                axis.set_major_formatter(copy.copy(reference['axes'].xaxis.get_major_formatter()))
            elif normalize_window and axis is ax.xaxis:
                axis.set_major_locator(MultipleLocator(20));axis.set_minor_locator(AutoMinorLocator())
            elif factor==1:
                axis.set_major_locator(copy.copy(base_axis.get_major_locator()))
                axis.set_minor_locator(copy.copy(base_axis.get_minor_locator()))
                axis.set_major_formatter(copy.copy(base_axis.get_major_formatter()))
            else:
                ticks=base_axis.get_ticklocs();steps=np.diff(ticks)
                if len(steps) and np.allclose(steps,steps[0]):axis.set_major_locator(MultipleLocator(abs(steps[0]*factor)))
                axis.set_minor_locator(AutoMinorLocator())
        for name,gridlines in (('x',style_ax.get_xgridlines()),('y',style_ax.get_ygridlines())):
            visible=any(line.get_visible() for line in gridlines)
            ax.grid(visible,axis=name)
            if visible:
                line=next(line for line in gridlines if line.get_visible())
                ax.grid(True,axis=name,color=line.get_color(),alpha=line.get_alpha(),linestyle=line.get_linestyle(),linewidth=line.get_linewidth())
        if mode=='Separat':
            original=src.get_legend()
            handles,labels=(list(original.legend_handles),[text.get_text() for text in original.get_texts()]) if original else src.get_legend_handles_labels()
            if handles:
                legend=ax.legend(handles=handles,labels=labels,fontsize=9,loc=original._loc if original else 'upper right')
                if original:
                    for old,new in zip(original.get_texts(),legend.get_texts()):
                        if hasattr(old,'_ss_clean_text'):new._ss_clean_text=old._ss_clean_text
                        if hasattr(old,'_ss_full_text'):new._ss_full_text=old._ss_full_text
            for bar in record['colorbars']:
                from matplotlib.cm import ScalarMappable
                figure.colorbar(ScalarMappable(norm=copy.copy(bar['norm']),cmap=bar['cmap']),ax=ax,label=bar['label'])
    if mode!='Separat':
        if not common:
            x=[np.asarray(r['axes'].get_xlim())*factors(r)[0]+shift for r,shift in zip((a,b),shifts)]
            y=[np.asarray(r['axes'].get_ylim())*factors(r)[1] for r in (a,b)]
            axes[0].set_xlim(min(v[0] for v in x),max(v[1] for v in x));axes[0].set_ylim(min(v[0] for v in y),max(v[1] for v in y))
        handles=[Line2D([],[],color=r['source'].color or c,lw=2,label=r['label']) for r,c in zip((a,b),('#22a5bf','#e68a35'))]
        labels=[r['label'] for r in (a,b)]
        for index,(record,color) in enumerate(zip((a,b),('#22a5bf','#e68a35'))):
            report=record.get('report',{});dx,dy=report.get('display_shift',(0,0));fx,fy=factors(record)
            for marker in report.get('markers',[]):
                if not marker.get('legend',False):continue
                tx=(marker['t']+dx)/report.get('xscale',1)*fx+shifts[index]
                vy=(marker['v']+dy)/report.get('yscale',1)*fy
                label=f"{record['label']} · {marker.get('name','Marker')} · {tx:.5g} {xunit}, {vy:.5g} {a['yunit']}"
                handles.append(Line2D([],[],marker='o',linestyle='None',color=color));labels.append(label)
        axes[0].legend(handles=handles,labels=labels)
    from .appearance import style_figure
    style_figure(figure)
    layers=[dict(peak_to_peak=r['metrics'].get('peak_to_peak_v',0.)) for r in (a,b)]
    note='Setările graficelor sunt păstrate: UI, clock/PLL, interval, aliniere, culori și redare. Numai unitățile sunt convertite; amplitudinile nu sunt normalizate.'
    for ax in axes:
        ax.xaxis.label._ss_clean_text=ax.get_xlabel()
        ax.yaxis.label._ss_clean_text=ax.get_ylabel()
    if normalize_ui:
        note=f'Axa X normalizată separat în UI: A · 1 UI = {a["ui_ps"]:g} ps; B · 1 UI = {b["ui_ps"]:g} ps. Duratele fizice diferă; datele, plierea eye și amplitudinile sunt păstrate.'
        for i,ax in enumerate(axes):
            description=f'1 UI = {(a,b)[i]["ui_ps"]:g} ps' if mode=='Separat' else f'A: 1 UI = {a["ui_ps"]:g} ps · B: 1 UI = {b["ui_ps"]:g} ps'
            ax.set_xlabel(ax.get_xlabel()+' · '+description)
    if normalize_window:
        durations=[f'{np.diff(r["axes"].get_xlim())[0]:g} {r["xunit"]}' for r in (a,b)]
        note=f'Fiecare fereastră este afișată de la 0 la 100%: A = {durations[0]}; B = {durations[1]}. Aceeași lățime vizuală, nu aceeași durată fizică. Datele, plierea eye și amplitudinile sunt păstrate.'
        for i,ax in enumerate(axes):
            description=f'Window = {durations[i]}' if mode=='Separat' else f'A = {durations[0]} · B = {durations[1]}'
            ax.set_xlabel(ax.get_xlabel()+' · '+description)
    mapping=None
    if reference_index is not None:
        target_index=1-reference_index;target=(a,b)[target_index]
        target_letter=('A','B')[target_index]
        mapping=dict(reference=time_reference,target=target_letter,scale_factor=stretch[target_index],
            offset=shifts[target_index],display_unit=xunit,
            original_bounds=list(target['axes'].get_xlim()),original_unit=target['xunit'],
            reference_bounds=list(reference['axes'].get_xlim()),reference_unit=reference['xunit'])
        note=f'Mapare temporală ARTIFICIALĂ {target_letter} → {time_reference}: factor ×{stretch[target_index]:.6g}; deplasare {shifts[target_index]:.6g} {xunit}. Intervalul vizibil este întins/comprimat și aliniat după referință. Datele originale, UI-ul de analiză și amplitudinile rămân neschimbate.'
        for i,ax in enumerate(axes):
            description=f'Artificial {target_letter}→{time_reference} ×{stretch[target_index]:.6g}' if mode!='Separat' or i==target_index else f'Reference {time_reference}'
            ax.set_xlabel(ax.get_xlabel()+' · '+description)
        if a['domain']=='time':note+=' RMSE pe timp fizic nu se calculează în această afișare artificială.'
    if shifts[1] and not normalize_window and reference_index is None:note+=f' B translatat vizual cu {shifts[1]:.6g} {xunit}; durata ferestrei este păstrată.'
    result=dict(transforms=[dict(fx=factors(r)[0],fy=factors(r)[1],dx=shift) for r,shift in zip((a,b),shifts)],kind='eye' if a['domain']=='eye' else 'configured',domain=a['domain'],layers=layers,rmse=None,maximum=None,
        unit=a['yunit'] if a['domain']=='frequency' else 'V',bounds=tuple(axes[0].get_xlim()),note=note,xunit=xunit,normalized_ui=normalize_ui,normalized_window=normalize_window,time_mapping=mapping,
        configured=[dict(label=r['label'],ui_ps=r['ui_ps'],xunit=r['xunit'],yunit=r['yunit'],
            xlim=list(r['axes'].get_xlim()),ylim=list(r['axes'].get_ylim()),clock=r['clock']) for r in (a,b)])
    if a['domain']!='eye' and reference_index is None:
        from .analysis_compare import compare_sources
        scales=[1e9 if r['domain']=='frequency' else TIME[r['xunit']] for r in (a,b)]
        bounds=(max(r['axes'].get_xlim()[0]*s for r,s in zip((a,b),scales)),min(r['axes'].get_xlim()[1]*s for r,s in zip((a,b),scales)))
        try:
            if a['domain']=='frequency' and a['yunit'] not in ('Magnitudine (dB)','Fază (°)','Real','Imaginar'):raise ValueError('Mărime numerică multiplă.')
            numeric=compare_sources(a['source'],b['source'],a['yunit'] if a['domain']=='frequency' else 'Magnitudine (dB)',bounds=bounds)
            result.update(rmse=numeric['rmse'],maximum=numeric['maximum'],unit=numeric['unit'])
            result['note']+=' RMSE pe esantioanele originale din intervalul vizibil comun.'
        except ValueError:result['note']+=' Fara interval numeric comun; RMSE indisponibil.'
    return figure,result
