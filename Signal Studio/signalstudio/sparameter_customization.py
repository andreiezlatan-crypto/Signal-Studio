"""S-parameter axes, independent guides, and editable annotation collections."""
import copy
from contextlib import contextmanager
import re
import uuid
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets as Q
from matplotlib.ticker import AutoLocator, AutoMinorLocator, NullLocator, FormatStrFormatter
from .axis_scales import SafeStepLocator, ScaleSpinBox
from .appearance import palette, style_figure
from .export_settings import tag_artist as _tag_artist
from .sparameter import sparameter_metrics, validate_sparameter_data, sparameter_impedance, sparameter_time_domain, evaluate_limit_line, apply_port_extension, time_gate
from matplotlib.text import Text

POSITIONS={'Automat':'best','Sus dreapta':'upper right','Sus stânga':'upper left',
           'Jos dreapta':'lower right','Jos stânga':'lower left','Centru dreapta':'center right',
           'Centru stânga':'center left','Sus centru':'upper center','Jos centru':'lower center',
           'Dreapta, în exterior':'center left','Sub grafic':'upper center'}
COLLECTIONS={'Markere':'sparam_markers','Zone colorate':'sparam_zones','Linii de ghidaj':'sparam_guides','Texte':'sparam_texts'}


def tag_artist(artist,kind):
    _tag_artist(artist,kind)
    if isinstance(artist,Text):artist._ss_preserve_color=True


def build_controls(s, form):
    s.sparam_extra_controls={};s.sparam_extra_groups={key:[] for key in ('axes','minimum','grid','legend','labels','markers','zones')}
    def register(field, widget, group, kind):
        setattr(s,field,widget);s.sparam_extra_controls[field]=(widget,kind);s.sparam_extra_groups[group].append(field)
        if kind!='color':
            signal=widget.toggled if kind=='check' else widget.currentTextChanged if kind=='combo' else widget.editingFinished if kind=='text' else widget.valueChanged
            signal.connect(s.change_channel_style)
        return widget
    def number(field,label,group,value,lo,hi,decimals=3):
        box=ScaleSpinBox();box.setDecimals(decimals);box.setRange(lo,hi);box.setValue(value);box.setKeyboardTracking(False);form.addRow(label,box)
        return register(field,box,group,'number')
    def check(field,label,group,value):
        box=Q.QCheckBox(label);box.setChecked(value);form.addRow(box);return register(field,box,group,'check')
    def combo(field,label,group,values):
        box=Q.QComboBox();box.addItems(values);form.addRow(label,box);return register(field,box,group,'combo')
    def color(field,label,group,value):
        box=Q.QPushButton(label);box.setProperty('selectedColor',value);form.addRow(box)
        def choose():
            chosen=Q.QColorDialog.getColor(QtGui.QColor(box.property('selectedColor')),s,label)
            if chosen.isValid():box.setProperty('selectedColor',chosen.name());paint_color(box,chosen.name());s.change_channel_style()
        box.clicked.connect(choose);paint_color(box,value);return register(field,box,group,'color')
    for field,label in (('sparam_x_step_ghz','Pas X (GHz; 0 = automat)'),('sparam_y_step','Pas Y (dB / ° / coef.; 0 = automat)')):
        number(field,label,'axes',0,0,1e9,9).setToolTip('Controlează gradațiile, nu punctele sursei. Pașii care ar produce peste 250 de intervale sunt răriți pentru afișare.')
    number('sparam_minor_divisions','Subdiviziuni între gradații (0 = fără)','axes',2,0,10,0)
    number('sparam_x_decimals','Zecimale X (−1 = automat)','axes',-1,-1,9,0)
    number('sparam_y_decimals','Zecimale Y (−1 = automat)','axes',-1,-1,9,0)
    check('sparam_phase_unwrap','Fază continuă (unwrap)','axes',True)
    check('sparam_minimum_vertical','Linie verticală la minim','minimum',True)
    check('sparam_minimum_horizontal','Linie orizontală la minim','minimum',False)
    check('sparam_minimum_annotation','Etichetă lângă punctul minim','minimum',False)
    check('sparam_minimum_legend','Include minimul în legendă','legend',True)
    color('sparam_minimum_color','Culoarea minimului','minimum','#ff6b8a')
    check('sparam_threshold_enabled','Arată linia de prag (independent de minim)','minimum',True)
    check('sparam_threshold_legend','Include pragul în legendă','legend',True)
    color('sparam_threshold_color','Culoarea pragului','minimum','#ffbd66')
    check('sparam_limit_enabled','Activează limit line PASS/FAIL','minimum',False)
    check('sparam_limit_lower_enabled','Limită inferioară','minimum',True)
    number('sparam_limit_lower_db','Limită inferioară (dB)','minimum',-40,-300,100,2)
    check('sparam_limit_upper_enabled','Limită superioară','minimum',False)
    number('sparam_limit_upper_db','Limită superioară (dB)','minimum',0,-300,100,2)
    check('sparam_port_extension_enabled','Activează port extension scalar','axes',False)
    number('sparam_port_extension_ps','Port extension (ps)','axes',0,-1e9,1e9,3)
    check('sparam_gate_enabled','Activează time-gating','axes',False)
    number('sparam_gate_start_ns','Gate start (ns)','axes',0,-1e9,1e9,3)
    number('sparam_gate_stop_ns','Gate stop (ns)','axes',10,-1e9,1e9,3)
    combo('sparam_gate_window','Fereastră gate','axes',['rectangular','hann','tukey'])
    number('sparam_guide_width','Grosime ghidaje automate','minimum',1,.2,8,2)
    combo('sparam_guide_style','Stil ghidaje automate','minimum',['--',':','-','-.'])
    check('sparam_sample_markers','Simboluri periodice pe curbă','markers',False)
    check('sparam_auto_label_layout','Distribuie etichetele markerilor apropiați','markers',True)
    number('sparam_marker_stride','Simbol pe curbă la fiecare N puncte','markers',1,1,1000000,0)
    check('sparam_grid_minor','Grilă secundară','grid',False)
    number('sparam_grid_alpha','Opacitate grilă (0…1)','grid',.18,0,1,2)
    combo('sparam_grid_axes','Grilă pe axe','grid',['Ambele','Doar X','Doar Y'])
    combo('sparam_grid_style','Stil grilă','grid',['-',':','--','-.'])
    combo('sparam_legend_position','Poziție legendă','legend',list(POSITIONS))
    check('sparam_legend_frame','Chenar legendă','legend',True)
    number('sparam_legend_alpha','Opacitate fundal legendă (0…1)','legend',.9,0,1,2)
    number('sparam_legend_columns','Coloane legendă','legend',1,1,8,0)
    check('sparam_curve_legend','Include curba în legendă','legend',True)
    for field,label,default in (
        ('sparam_curve_label','Numele curbei (gol = parametrul S)',''),
        ('sparam_minimum_label','Text minim în legendă','Minimum {frequency} GHz / {value} dB'),
        ('sparam_threshold_label','Text prag în legendă','Threshold {value} dB'),
        ('sparam_imaginary_label','Text componentă imaginară','Imaginary')):
        box=Q.QLineEdit(default);form.addRow(label,box);register(field,box,'legend','text')
        box.setToolTip('Text liber, în orice limbă. {value} este valoarea numerică; {frequency} este frecvența minimului în GHz. Fără aceste expresii apare exact textul introdus.')
    for field,label in (('sparam_xlabel','Etichetă X (gol = automat)'),('sparam_ylabel','Etichetă Y (gol = automat)')):
        box=Q.QLineEdit();form.addRow(label,box);register(field,box,'labels','text')
    check('sparam_title_source','Adaugă numele sursei la titlu','labels',True)
    for attr,label,group,mode in (('sparam_add_marker','Adaugă markere prin click','markers','marker'),('sparam_draw_zone','Desenează zone prin drag','zones','zone')):
        button=Q.QPushButton(label);button.setCheckable(True);form.addRow(button);setattr(s,attr,button);s.sparam_extra_groups[group].append(attr)
        button.clicked.connect(lambda checked=False,m=mode:getattr(s,'sparam_interactions').set_mode(m if checked else None))
    button=Q.QPushButton('Gestionează markere, zone, ghidaje și texte…');button.clicked.connect(lambda:open_editor(s))
    form.addRow(button);s.sparam_annotations_button=button;s.sparam_extra_groups['markers'].append('sparam_annotations_button')
    button=Q.QPushButton('Gestionează zonele colorate…');button.clicked.connect(lambda:open_editor(s,'Zone colorate'))
    form.addRow(button);s.sparam_zones_editor=button;s.sparam_extra_groups['zones'].append('sparam_zones_editor')


def paint_color(button,color):
    button.setIcon(QtGui.QIcon(color_pixmap(color)));button.setProperty('selectedColor',color)


def color_pixmap(color):
    pixmap=QtGui.QPixmap(16,16);pixmap.fill(QtGui.QColor(color));return pixmap


def sync_controls(s,source):
    for field,(widget,kind) in s.sparam_extra_controls.items():
        value=getattr(source,field)
        if kind=='check':widget.setChecked(value)
        elif kind=='combo':widget.setCurrentText(value)
        elif kind=='text':widget.setText(value)
        elif kind=='color':paint_color(widget,value)
        else:widget.setValue(value)


def read_controls(s,source):
    for field,(widget,kind) in s.sparam_extra_controls.items():
        if kind=='check':value=widget.isChecked()
        elif kind=='combo':value=widget.currentText()
        elif kind=='text':value=widget.text()
        elif kind=='color':value=widget.property('selectedColor')
        else:value=int(widget.value()) if field in ('sparam_minor_divisions','sparam_x_decimals','sparam_y_decimals','sparam_legend_columns','sparam_marker_stride') else widget.value()
        setattr(source,field,value)


def plotted_values(source):
    z=np.asarray(source.sparam_values)
    if getattr(source,'sparam_port_extension_enabled',False):
        z=apply_port_extension(source.t,z,float(source.sparam_port_extension_ps)*1e-12,*_parameter_indices(source.sparam_parameter))
    if source.sparam_view=='Magnitudine (dB)':return 20*np.log10(np.maximum(np.abs(z),1e-15)),'Magnitudine (dB)'
    if source.sparam_view=='Fază (°)':return (np.unwrap(np.angle(z)) if source.sparam_phase_unwrap else np.angle(z))*180/np.pi,'Fază (°)'
    return z.real,'Coeficient complex'


def _parameter_indices(label):
    match=re.search(r'S\s*([0-9]+)\s*([0-9]+)',label or '')
    return (int(match.group(1))-1,int(match.group(2))-1) if match else (1,0)


def ticks_and_grid(ax,source):
    for axis,step,decimals in ((ax.xaxis,source.sparam_x_step_ghz,source.sparam_x_decimals),(ax.yaxis,source.sparam_y_step,source.sparam_y_decimals)):
        axis.set_major_locator(SafeStepLocator(step) if step>0 else AutoLocator())
        axis.set_minor_locator(AutoMinorLocator(source.sparam_minor_divisions) if source.sparam_minor_divisions>1 else NullLocator())
        if decimals>=0:axis.set_major_formatter(FormatStrFormatter('%.'+str(int(decimals))+'f'))
    ax.grid(False,which='both',axis='both')
    if source.sparam_grid_enabled:
        axis={'Ambele':'both','Doar X':'x','Doar Y':'y'}.get(source.sparam_grid_axes,'both')
        ax.grid(True,which='major',axis=axis,alpha=source.sparam_grid_alpha,ls=source.sparam_grid_style,color=palette(plot=True)['grid'])
        if source.sparam_grid_minor:ax.grid(True,which='minor',axis=axis,alpha=source.sparam_grid_alpha*.4,ls=source.sparam_grid_style,color=palette(plot=True)['grid'])


def draw_annotations(s,source,freq,y):
    ax=s.ax
    indices=np.flatnonzero(np.isfinite(freq)&np.isfinite(y));finite_freq=freq[indices]
    ordered=bool(np.all(np.diff(finite_freq)>=0))
    xspan=max(float(np.ptp(finite_freq)),1e-12) if len(indices) else 1.
    yspan=max(float(np.ptp(y[indices])),1e-12) if len(indices) else 1.
    s._sparam_marker_positions={}
    s._sparam_marker_labels={}
    def tagged(artist,kind):tag_artist(artist,kind);return artist
    def label(item,x=None,value=None):
        if not item.get('legend',False):return '_nolegend_'
        name=item.get('name','')
        if x is not None and value is not None:
            unit={'Magnitudine (dB)':'dB','Fază (°)':'°','Real / Imaginare':'coef.'}.get(source.sparam_view,'')
            return f"{name} · {x:.6g} GHz, {value:.6g} {unit}".rstrip()
        return name
    markers=list(source.sparam_markers)
    label_anchors=[]
    if source.sparam_marker_enabled:
        markers.insert(0,dict(x=source.sparam_marker_freq_ghz,name='Marker rapid',color='#f5d76e',size=source.sparam_marker_size,symbol=source.sparam_marker_style,vertical=True,label=True,values=True,visible=True))
    for item in markers:
        if not item.get('visible',True):continue
        if not len(indices):continue
        requested=float(item['x'])
        if ordered:
            position=min(len(indices)-1,int(np.searchsorted(finite_freq,requested)))
            if position and abs(finite_freq[position-1]-requested)<abs(finite_freq[position]-requested):position-=1
        else:position=int(np.argmin(np.abs(finite_freq-requested)))
        index=int(indices[position]);x,v=float(freq[index]),float(y[index]);color=item.get('color','#f5d76e');width=item.get('width',1.)
        s._sparam_marker_positions[item.get('id',id(item))]=(x,v)
        tagged(ax.scatter([x],[v],s=item.get('size',6)**2,c=color,marker=item.get('symbol','o'),zorder=8,label=label(item,x,v)),'marker')
        if item.get('vertical',False):tagged(ax.axvline(x,color=color,lw=width,ls=item.get('style',':')),'marker')
        if item.get('horizontal',False):tagged(ax.axhline(v,color=color,lw=width,ls=item.get('style',':')),'marker')
        if item.get('label',True):
            text=item.get('name','M')+(f'\n{x:.6g} GHz / {v:.6g}' if item.get('values',True) else '')
            dx,dy=item.get('dx',8),item.get('dy',8)
            if source.sparam_auto_label_layout and item.get('auto_position',True):
                nearby=sum(abs(px-x)<.05*xspan and abs(py-v)<.15*yspan for px,py in label_anchors)
                if nearby:dx,dy=(8,8+34*nearby) if nearby%2 else (-12,-25-34*(nearby//2))
            label_anchors.append((x,v))
            annotation=tagged(ax.annotate(text,(x,v),xytext=(dx,dy),ha='right' if dx<0 else 'left',textcoords='offset points',fontsize=item.get('font',s.mfont.value()),color=color,annotation_clip=True,picker=True),'marker')
            s._sparam_marker_labels[item.get('id',id(item))]=annotation
    zones=list(source.sparam_zones)
    if source.sparam_zone_enabled:zones.insert(0,dict(x=source.sparam_zone_start_ghz,x2=source.sparam_zone_end_ghz,kind='Bandă X',name=source.sparam_zone_label,color=source.sparam_zone_color,alpha=source.sparam_zone_alpha,legend=True))
    for item in zones:
        if not item.get('visible',True):continue
        color=item.get('color','#f5d76e');alpha=item.get('alpha',.16);kind=item.get('kind','Bandă X')
        x0,x1=sorted((item.get('x',0),item.get('x2',1)));y0,y1=sorted((item.get('y',0),item.get('y2',1)))
        if kind=='Bandă Y':artist=ax.axhspan(y0,y1,color=color,alpha=alpha,label=label(item))
        elif kind=='Dreptunghi':
            from matplotlib.patches import Rectangle
            artist=Rectangle((x0,y0),x1-x0,y1-y0,facecolor=color,alpha=alpha,label=label(item));ax.add_patch(artist)
        else:artist=ax.axvspan(x0,x1,color=color,alpha=alpha,label=label(item))
        artist.set_zorder(0);tagged(artist,'region')
    for item in source.sparam_guides:
        if not item.get('visible',True):continue
        method=ax.axvline if item.get('kind')=='Verticală' else ax.axhline
        tagged(method(item.get('x',0) if item.get('kind')=='Verticală' else item.get('y',0),color=item.get('color','#b28ae0'),ls=item.get('style','--'),lw=item.get('width',1),label=label(item)),'marker')
    for item in source.sparam_texts:
        if item.get('visible',True):tagged(ax.text(item.get('x',0),item.get('y',0),item.get('name','Notă'),color=item.get('color','#b28ae0'),fontsize=item.get('font',s.mfont.value()),rotation=item.get('rotation',0),clip_on=True),'marker')


def legend_text(template,value,frequency=None):
    text=template.replace('{value}',f'{value:.6g}')
    if frequency is not None:text=text.replace('{frequency}',f'{frequency:.6g}')
    return text if text.strip() else '_nolegend_'


def _source_values(source):
    values=np.asarray(source.sparam_values,dtype=complex)
    row,col=_parameter_indices(source.sparam_parameter)
    if getattr(source,'sparam_port_extension_enabled',False):
        values=apply_port_extension(np.asarray(source.t,dtype=float),values,
                                    float(source.sparam_port_extension_ps)*1e-12,row,col)
    return values


def _curve_label(source, suffix=''):
    """Use the channel name in legends; an explicit custom label still wins."""
    label=source.sparam_curve_label.strip() if isinstance(source.sparam_curve_label,str) else ''
    label=label or source.name or source.sparam_parameter
    return f'{label}{suffix}'


def render(s,source,overlay_sources=()):
    ax=s.ax;freq=np.asarray(source.t,dtype=float)/1e9;y,ylabel=plotted_values(source)
    finite=np.isfinite(freq)&np.isfinite(y)
    if not np.any(finite):raise ValueError('Nu există puncte S-parameter finite.')
    source_frequency_hz=np.asarray(source.t,dtype=float)
    source_values=_source_values(source)
    row,col=_parameter_indices(source.sparam_parameter)
    if getattr(source,'sparam_port_extension_enabled',False):
        source_values=apply_port_extension(source_frequency_hz,source_values,float(source.sparam_port_extension_ps)*1e-12,row,col)
    diagnostics=validate_sparameter_data(source_frequency_hz,source_values.reshape(-1,1,1))
    marker=source.sparam_marker_style if source.sparam_sample_markers else None
    curve_label=_curve_label(source) if source.sparam_curve_legend else '_nolegend_'
    if source.sparam_view not in ('Smith Chart','Timp (IFFT)'):
        ax.plot(freq,y,color=source.color,lw=source.line_width,ls=source.line_style,alpha=source.opacity,marker=marker,markersize=source.sparam_marker_size,markevery=max(1,source.sparam_marker_stride),label=curve_label)
        if source.sparam_view=='Real / Imaginare':
            imag=source_values.imag;ax.plot(freq,imag,color='#ff9d5c',lw=source.line_width,ls=source.line_style,alpha=source.opacity,label=_curve_label(source,' · '+source.sparam_imaginary_label) if source.sparam_curve_legend else '_nolegend_')
        for other in overlay_sources:
            other_freq=np.asarray(other.t,dtype=float)/1e9
            other_values=_source_values(other)
            other_y,_=plotted_values(other)
            valid=np.isfinite(other_freq)&np.isfinite(other_y)
            if not np.any(valid):continue
            other_label=_curve_label(other) if other.sparam_curve_legend else '_nolegend_'
            ax.plot(other_freq[valid],other_y[valid],color=other.color,lw=other.line_width,ls=other.line_style,alpha=other.opacity,marker=other.sparam_marker_style if other.sparam_sample_markers else None,markersize=other.sparam_marker_size,markevery=max(1,other.sparam_marker_stride),label=other_label)
            if source.sparam_view=='Real / Imaginare':
                ax.plot(other_freq[valid],other_values.imag[valid],color=other.color,lw=other.line_width,ls=':',alpha=other.opacity,label=_curve_label(other,' · '+other.sparam_imaginary_label) if other.sparam_curve_legend else '_nolegend_')
        ax.relim();ax.autoscale_view();curve_ylim=ax.get_ylim()
    if source.sparam_view=='Timp (IFFT)':
        transformed=sparameter_time_domain(source_frequency_hz,source_values,window='hann')
        response_complex=transformed['response'];gate_info=None
        if source.sparam_gate_enabled:
            response_complex,gate_info=time_gate(transformed['time_s'],response_complex,source.sparam_gate_start_ns*1e-9,source.sparam_gate_stop_ns*1e-9,source.sparam_gate_window)
        time_ns=transformed['time_s']*1e9;response=response_complex.real
        ax.plot(time_ns,response,color=source.color,lw=source.line_width,ls=source.line_style,alpha=source.opacity,label=_curve_label(source,' · band-pass IFFT'))
        for other in overlay_sources:
            transformed_other=sparameter_time_domain(np.asarray(other.t,dtype=float),_source_values(other),window='hann')
            response_other=transformed_other['response']
            if other.sparam_gate_enabled:
                response_other,_=time_gate(transformed_other['time_s'],response_other,other.sparam_gate_start_ns*1e-9,other.sparam_gate_stop_ns*1e-9,other.sparam_gate_window)
            ax.plot(transformed_other['time_s']*1e9,response_other.real,color=other.color,lw=other.line_width,ls=other.line_style,alpha=other.opacity,label=_curve_label(other,' · band-pass IFFT'))
        ax.set_xlabel('Timp (ns)',fontsize=s.xfont.value());ax.set_ylabel('Răspuns real (coeficient)',fontsize=s.yfont.value());ax.set_title(s.title.text()+(' — '+source.name if source.sparam_title_source else ''),fontsize=s.title_font.value())
        if source.sparam_grid_enabled:ax.grid(True,which='both',alpha=.25)
        if source.sparam_legend_enabled:ax.legend(loc='best',fontsize=s.legend_font.value())
        s.metrics.update(name=source.name,kind='sparameter',point_count=len(source_frequency_hz),time_transform='band-pass IFFT',time_window='hann',time_resolution_s=transformed['time_s'][1]-transformed['time_s'][0],time_bandwidth_hz=transformed['bandwidth_hz'],time_frequency_start_hz=transformed['source_frequency_start_hz'],time_frequency_stop_hz=transformed['source_frequency_stop_hz'],time_gate=gate_info,validation_valid=diagnostics['valid'],validation_warning_count=diagnostics['warning_count'],validation_warnings='; '.join(diagnostics['warnings']),offset_s=0.)
        s.validation_banner.setText(('Timp (IFFT) · time-gating activ' if gate_info else 'Timp (IFFT)')+' · transformare band-pass; fără punct DC nu reprezintă un TDR low-pass complet')
        s.ax._studio_limits=dict(x=tuple(ax.get_xlim()),y=tuple(ax.get_ylim()));s.update_metrics();style_figure(s.figure);s.toolbar.update();s.toolbar.push_current();s.canvas.draw_idle();return
    if source.sparam_view=='Smith Chart':
        z0=float(getattr(source,'sparam_z0',50.));impedance,admittance=sparameter_impedance(source_values,z0)
        theta=np.linspace(0,2*np.pi,361)
        grid_color=palette(plot=True)['grid']
        ax.plot(np.cos(theta),np.sin(theta),color=grid_color,lw=.9)
        for resistance in (0,.2,.5,1,2,5):
            z=resistance+1j*np.linspace(-20,20,1200);gamma=(z-1)/(z+1);ax.plot(gamma.real,gamma.imag,color=grid_color,lw=.45,alpha=.65)
        for reactance in (-5,-2,-1,-.5,0,.5,1,2,5):
            z=np.linspace(0,8,1200)+1j*reactance;gamma=(z-1)/(z+1);ax.plot(gamma.real,gamma.imag,color=grid_color,lw=.45,alpha=.65)
        ax.plot(source_values.real,source_values.imag,color=source.color,lw=source.line_width,ls=source.line_style,alpha=source.opacity,label=_curve_label(source))
        for other in overlay_sources:
            other_values=_source_values(other)
            ax.plot(other_values.real,other_values.imag,color=other.color,lw=other.line_width,ls=other.line_style,alpha=other.opacity,label=_curve_label(other))
        ax.axhline(0,color=grid_color,lw=.5);ax.axvline(0,color=grid_color,lw=.5)
        ax.set_xlim(-1.05,1.05);ax.set_ylim(-1.05,1.05);ax.set_aspect('equal',adjustable='box')
        ax.set_xlabel('Re(Γ)',fontsize=s.xfont.value());ax.set_ylabel('Im(Γ)',fontsize=s.yfont.value());ax.set_title(s.title.text()+(' — '+source.name if source.sparam_title_source else ''),fontsize=s.title_font.value())
        ax.grid(False)
        if source.sparam_legend_enabled:ax.legend(loc='best',fontsize=s.legend_font.value())
        finite_impedance=np.isfinite(impedance.real)&np.isfinite(impedance.imag)
        s.metrics.update(name=source.name,kind='sparameter',point_count=len(freq),smith_chart=True,smith_z0=z0,smith_finite_points=int(np.count_nonzero(finite_impedance)),offset_s=0.,validation_valid=diagnostics['valid'],validation_warning_count=diagnostics['warning_count'],validation_warnings='; '.join(diagnostics['warnings']))
        s.validation_banner.setText(f'Smith Chart · Γ, impedanță normalizată la Z0={z0:g} Ω; pentru S11/S22 interpretarea este directă')
        s.ax._studio_limits=dict(x=tuple(ax.get_xlim()),y=tuple(ax.get_ylim()));s.update_metrics();style_figure(s.figure);s.toolbar.update();s.toolbar.push_current();s.canvas.draw_idle();return
    try:
        metrics=sparameter_metrics(source_frequency_hz,source_values,row=row,col=col,threshold_db=source.sparam_threshold_db)
        metrics.update(
            validation_valid=diagnostics['valid'],
            validation_warning_count=diagnostics['warning_count'],
            validation_warnings='; '.join(diagnostics['warnings']),
            frequency_order=diagnostics['frequency_order'],
        )
        s.metrics.update(metrics)
    except ValueError as exc:
        s.metrics.update(validation_valid=False,validation_warning_count=1,validation_warnings=str(exc))
    if source.sparam_view=='Magnitudine (dB)':
        index=int(np.nanargmin(np.where(finite,y,np.nan)));minimum=float(y[index]);x=float(freq[index])
        s.metrics.update(sparameter_minimum_db=minimum,sparameter_minimum_frequency_hz=x*1e9,sparameter_threshold_db=source.sparam_threshold_db)
        if source.sparam_show_minimum:
            color=source.sparam_minimum_color;label=legend_text(source.sparam_minimum_label,minimum,x) if source.sparam_minimum_legend else '_nolegend_'
            tag_artist(ax.scatter([x],[minimum],s=source.sparam_marker_size**2,c=color,zorder=9,label=label),'marker')
            if source.sparam_minimum_vertical:tag_artist(ax.axvline(x,color=color,ls=source.sparam_guide_style,lw=source.sparam_guide_width),'marker')
            if source.sparam_minimum_horizontal:tag_artist(ax.axhline(minimum,color=color,ls=source.sparam_guide_style,lw=source.sparam_guide_width),'marker')
            if source.sparam_minimum_annotation:tag_artist(ax.annotate(f'{x:.6g} GHz\n{minimum:.6g} dB',(x,minimum),xytext=(-12,-25),ha='right',va='top',textcoords='offset points',fontsize=s.mfont.value(),color=color),'marker')
        if source.sparam_threshold_enabled:
            label=legend_text(source.sparam_threshold_label,source.sparam_threshold_db) if source.sparam_threshold_legend else '_nolegend_'
            tag_artist(ax.axhline(source.sparam_threshold_db,color=source.sparam_threshold_color,ls=source.sparam_guide_style,lw=source.sparam_guide_width,label=label),'marker')
        if source.sparam_limit_enabled and (source.sparam_limit_lower_enabled or source.sparam_limit_upper_enabled):
            lower=source.sparam_limit_lower_db if source.sparam_limit_lower_enabled else None
            upper=source.sparam_limit_upper_db if source.sparam_limit_upper_enabled else None
            result=evaluate_limit_line(source_frequency_hz,y,lower=lower,upper=upper)
            s.metrics.update(limit_pass=result['pass_'],limit_failed_points=result['failed_points'],limit_total_points=result['total_points'],limit_worst_margin_db=result['worst_margin_db'],limit_fail_segments=result['segments'])
            limit_color='#78e08f' if result['pass_'] else '#ff6b6b'
            if lower is not None:tag_artist(ax.axhline(lower,color=limit_color,ls='-.',lw=source.sparam_guide_width,label=f'Limit low {lower:g} dB'),'marker')
            if upper is not None:tag_artist(ax.axhline(upper,color=limit_color,ls='-.',lw=source.sparam_guide_width,label=f'Limit high {upper:g} dB'),'marker')
            for segment in result['segments']:
                ax.axvspan(segment['start_hz']/1e9,segment['stop_hz']/1e9,color='#ff4d6d',alpha=.12,zorder=0)
        elif source.sparam_limit_enabled:
            s.metrics.update(limit_pass=None,limit_failed_points=None,limit_total_points=None,limit_worst_margin_db=None,limit_fail_segments=[])
    draw_annotations(s,source,freq,y)
    ax.set_xlim((float(freq[finite].min()),float(freq[finite].max())) if source.sparam_auto_x else (source.sparam_x_min_ghz,source.sparam_x_max_ghz))
    ax.set_ylim(curve_ylim if source.sparam_auto_y else (source.sparam_y_min,source.sparam_y_max))
    ax.set_xlabel(source.sparam_xlabel or 'Frecvență (GHz)',fontsize=s.xfont.value());ax.set_ylabel(source.sparam_ylabel or ylabel,fontsize=s.yfont.value())
    ax.tick_params(axis='x',labelsize=s.xfont.value());ax.tick_params(axis='y',labelsize=s.yfont.value())
    ax.set_title(s.title.text()+(' — '+source.name if source.sparam_title_source else ''),fontsize=s.title_font.value())
    if source.sparam_legend_enabled and ax.get_legend_handles_labels()[0]:
        extra={'bbox_to_anchor':(1.02,.5)} if source.sparam_legend_position=='Dreapta, în exterior' else {'bbox_to_anchor':(.5,-.17)} if source.sparam_legend_position=='Sub grafic' else {}
        ax.legend(loc=POSITIONS.get(source.sparam_legend_position,'best'),frameon=source.sparam_legend_frame,framealpha=source.sparam_legend_alpha,ncol=source.sparam_legend_columns,fontsize=s.legend_font.value(),**extra)
    s.validation_banner.setText('S-parameter · setări independente pentru canalul selectat')
    s.ax._studio_limits=dict(x=tuple(ax.get_xlim()),y=tuple(ax.get_ylim()))
    s.metrics.update(name=source.name,kind='sparameter',point_count=len(freq),offset_s=0.)
    s.update_metrics();style_figure(s.figure);ticks_and_grid(ax,source)
    s.toolbar.update();s.toolbar.push_current();s.canvas.draw_idle()


@contextmanager
def edit_source(s):
    tools=getattr(s,'quick_tools',None)
    if tools:tools.history.commit()
    yield s.selected()
    s.render_timer.stop();s.render()
    if tools:tools.history.commit()


def new_item(kind,source):
    mid=(float(source.t[0])+float(source.t[-1]))/2e9
    return dict(id=uuid.uuid4().hex,name='M'+str(len(source.sparam_markers)+1) if kind=='Markere' else 'Zonă' if kind=='Zone colorate' else 'Ghidaj' if kind=='Linii de ghidaj' else 'Notă',
        x=mid,x2=mid+.1,y=0.,y2=1.,kind='Bandă X' if kind=='Zone colorate' else 'Verticală',
        color='#f5b84c',visible=True,label=True,values=True,legend=False,size=6.,font=10.,
        width=1.,style='--',symbol='o',alpha=.18,vertical=True,horizontal=False,dx=8.,dy=8.,rotation=0.,auto_position=True)


def open_editor(s,kind=None):
    if s.selected() is None or s.selected().kind!='sparameter':return
    dialog=AnnotationEditor(s)
    if kind:dialog.kind.setCurrentText(kind)
    dialog.exec()


class AnnotationEditor(Q.QDialog):
    def __init__(self,s):
        super().__init__(s);self.studio=s;self.source=s.selected();self.setWindowTitle('Adnotări S-parameter · '+self.source.name);self.resize(790,560)
        layout=Q.QVBoxLayout(self);self.kind=Q.QComboBox();self.kind.addItems(COLLECTIONS);layout.addWidget(self.kind)
        self.table=Q.QTableWidget(0,4);self.table.setHorizontalHeaderLabels(['Vizibil','Nume','Poziție / interval','Culoare']);self.table.horizontalHeader().setStretchLastSection(True);self.table.setSelectionBehavior(Q.QAbstractItemView.SelectRows);self.table.setSelectionMode(Q.QAbstractItemView.ExtendedSelection);self.table.setEditTriggers(Q.QAbstractItemView.NoEditTriggers);layout.addWidget(self.table,1)
        header=self.table.horizontalHeader();header.setStretchLastSection(False)
        for col in (0,3):header.setSectionResizeMode(col,Q.QHeaderView.ResizeToContents)
        for col in (1,2):header.setSectionResizeMode(col,Q.QHeaderView.Stretch)
        row=Q.QHBoxLayout();layout.addLayout(row)
        for label,method in (('Adaugă…',self.add),('Editează…',self.edit),('Duplică',self.duplicate),('Șterge selecția',self.remove)):
            button=Q.QPushButton(label);button.clicked.connect(method);row.addWidget(button)
        hint=Q.QLabel('Fără limită fixă de adnotări. Selectează mai multe rânduri pentru ștergere. Pentru markere, „Editează…” schimbă numele și poziția etichetei; eticheta se poate trage direct pe grafic. Bifează „Include în legendă” pentru nume și coordonatele X/Y.');hint.setWordWrap(True);layout.addWidget(hint)
        self.kind.currentIndexChanged.connect(self.refresh);self.table.cellDoubleClicked.connect(lambda *_:self.edit());self.table.itemChanged.connect(self.visibility);self.refresh()

    def items(self):return getattr(self.source,COLLECTIONS[self.kind.currentText()])

    def valid(self):return self.studio.selected() is self.source

    def refresh(self,*_):
        self.table.blockSignals(True);self.table.setRowCount(len(self.items()))
        for row,item in enumerate(self.items()):
            visible=Q.QTableWidgetItem();visible.setFlags(QtCore.Qt.ItemIsEnabled|QtCore.Qt.ItemIsSelectable|QtCore.Qt.ItemIsUserCheckable);visible.setCheckState(QtCore.Qt.Checked if item.get('visible',True) else QtCore.Qt.Unchecked);self.table.setItem(row,0,visible)
            for col,value in enumerate((item.get('name',''),f"X={item.get('x',0):g}   Y={item.get('y',0):g}"+(f" → {item.get('x2',0):g} / {item.get('y2',0):g}" if self.kind.currentText()=='Zone colorate' else ''),item.get('color','')),1):self.table.setItem(row,col,Q.QTableWidgetItem(str(value)))
        self.table.blockSignals(False)

    def visibility(self,item):
        if item.column()!=0 or not self.valid():return
        with edit_source(self.studio):self.items()[item.row()]['visible']=item.checkState()==QtCore.Qt.Checked

    def configure(self,item):
        dialog=Q.QDialog(self);dialog.setWindowTitle('Adnotare · '+self.kind.currentText());outer=Q.QVBoxLayout(dialog)
        scroll=Q.QScrollArea();scroll.setWidgetResizable(True);body=Q.QWidget();form=Q.QFormLayout(body);scroll.setWidget(body);outer.addWidget(scroll);dialog.resize(490,650)
        fields={};kind=self.kind.currentText()
        def text(key,label):
            widget=Q.QLineEdit(str(item.get(key,'')));form.addRow(label,widget);fields[key]=widget
        def number(key,label,lo=-1e9,hi=1e9):
            widget=ScaleSpinBox();widget.setRange(lo,hi);widget.setDecimals(6);widget.setValue(item.get(key,0));form.addRow(label,widget);fields[key]=widget
        def check(key,label):
            widget=Q.QCheckBox(label);widget.setChecked(item.get(key,False));form.addRow(widget);fields[key]=widget
        def combo(key,label,values):
            widget=Q.QComboBox();widget.addItems(values);widget.setCurrentText(item.get(key,values[0]));form.addRow(label,widget);fields[key]=widget
        text('name','Nume / text');check('visible','Vizibil')
        if kind=='Zone colorate':combo('kind','Formă',['Bandă X','Bandă Y','Dreptunghi'])
        elif kind=='Linii de ghidaj':combo('kind','Orientare',['Verticală','Orizontală'])
        number('x','X / frecvență (GHz)',0,1e6)
        if kind!='Markere':number('y','Y (unitatea afișată)')
        if kind=='Zone colorate':number('x2','X final (GHz)',0,1e6);number('y2','Y final');number('alpha','Opacitate (0…1)',0,1)
        if kind=='Markere':
            combo('symbol','Simbol',['o','s','^','v','D','x','+','*','.']);number('size','Mărime simbol',1,50)
            check('vertical','Ghidaj vertical');check('horizontal','Ghidaj orizontal');check('label','Arată eticheta');check('values','Include coordonatele în etichetă')
            check('auto_position','Distribuire automată a etichetei')
            number('dx','Deplasare etichetă X (puncte)',-500,500);number('dy','Deplasare etichetă Y (puncte)',-500,500)
        if kind in ('Markere','Linii de ghidaj'):number('width','Grosime ghidaj',.1,12);combo('style','Stil ghidaj',['--',':','-','-.'])
        if kind in ('Markere','Texte'):number('font','Font etichetă',6,72)
        if kind=='Texte':number('rotation','Rotire text (°)',-180,180)
        if kind!='Texte':check('legend','Include în legendă')
        color=Q.QPushButton('Culoare…');paint_color(color,item.get('color','#f5b84c'));form.addRow(color)
        def choose():
            value=Q.QColorDialog.getColor(QtGui.QColor(color.property('selectedColor')),dialog)
            if value.isValid():paint_color(color,value.name())
        color.clicked.connect(choose);message=Q.QLabel();message.setWordWrap(True);outer.addWidget(message)
        buttons=Q.QDialogButtonBox(Q.QDialogButtonBox.Ok|Q.QDialogButtonBox.Cancel);outer.addWidget(buttons);buttons.rejected.connect(dialog.reject)
        result=copy.deepcopy(item)
        def accept():
            for key,widget in fields.items():result[key]=widget.isChecked() if isinstance(widget,Q.QCheckBox) else widget.currentText() if isinstance(widget,Q.QComboBox) else widget.value() if isinstance(widget,Q.QDoubleSpinBox) else widget.text()
            if kind=='Zone colorate' and ((result['kind']!='Bandă Y' and result['x']==result['x2']) or (result['kind']!='Bandă X' and result['y']==result['y2'])):message.setText('Zona trebuie să aibă un interval nenul.');return
            result['color']=color.property('selectedColor');dialog.accept()
        buttons.accepted.connect(accept)
        return result if dialog.exec()==Q.QDialog.Accepted else None

    def add(self):
        if not self.valid():return
        result=self.configure(new_item(self.kind.currentText(),self.source))
        if result is not None:
            with edit_source(self.studio):self.items().append(result)
            self.refresh()

    def edit(self):
        row=self.table.currentRow()
        if row<0 or not self.valid():return
        result=self.configure(self.items()[row])
        if result is not None:
            with edit_source(self.studio):self.items()[row]=result
            self.refresh()

    def duplicate(self):
        row=self.table.currentRow()
        if row<0 or not self.valid():return
        with edit_source(self.studio):
            item=copy.deepcopy(self.items()[row]);item['id']=uuid.uuid4().hex;item['name']+=' · copie';self.items().append(item)
        self.refresh()

    def remove(self):
        rows=sorted({i.row() for i in self.table.selectedIndexes()},reverse=True)
        if not rows or not self.valid():return
        with edit_source(self.studio):
            for row in rows:self.items().pop(row)
        self.refresh()


class CanvasInteractions:
    def __init__(self,s):
        self.studio=s;self.mode=None;self.start=None;self.drag=None;self.drag_label=False;self.preview=None;self.press_axes=None
        s.canvas.mpl_connect('button_press_event',self.press);s.canvas.mpl_connect('button_release_event',self.release)
        s.canvas.mpl_connect('motion_notify_event',self.motion)
        s.list.currentRowChanged.connect(lambda *_:self.set_mode(None))

    def set_mode(self,mode):
        self.remove_preview();self.start=None;self.drag=None;self.drag_label=False
        self.mode=mode;self.studio.sparam_add_marker.setChecked(mode=='marker');self.studio.sparam_draw_zone.setChecked(mode=='zone')
        tools=getattr(self.studio,'quick_tools',None)
        if tools:tools.armed=None;tools.a_action.setChecked(False);tools.b_action.setChecked(False)

    def press(self,event):
        s=self.studio;source=s.selected();tools=getattr(s,'quick_tools',None)
        if source is None or source.kind!='sparameter' or event.inaxes is not s.ax or event.button!=1 or event.xdata is None:return
        if tools and (tools.armed or tools.drag):return
        self.press_axes=s.ax
        if self.mode=='marker':
            if s.toolbar.mode:return
            with edit_source(s):
                item=new_item('Markere',source);item['x']=float(event.xdata);source.sparam_markers.append(item)
            return
        if self.mode=='zone':
            if s.toolbar.mode:return
            self.start=(float(event.xdata),float(event.ydata));return
        renderer=s.canvas.get_renderer()
        for i,item in enumerate(source.sparam_markers):
            if not item.get('visible',True) or not item.get('label',True):continue
            annotation=getattr(s,'_sparam_marker_labels',{}).get(item.get('id',id(item)))
            if annotation is None:continue
            try:hit=annotation.get_window_extent(renderer).expanded(1.25,1.4).contains(event.x,event.y)
            except (AttributeError,ValueError):hit=annotation.contains(event)[0]
            if hit:
                if s.toolbar.mode:
                    mode=getattr(s.toolbar.mode,'name','')
                    if mode=='PAN':s.toolbar.pan()
                    elif mode=='ZOOM':s.toolbar.zoom()
                if tools:tools.history.commit()
                self.drag=i;self.drag_label=True;self.label_drag_pixel=(event.x,event.y)
                self.label_drag_offset=tuple(map(float,annotation.get_position()))
                return
        if s.toolbar.mode:return
        for i,item in enumerate(source.sparam_markers):
            if not item.get('visible',True):continue
            point=getattr(s,'_sparam_marker_positions',{}).get(item.get('id',id(item)))
            if point is None:continue
            pixel=s.ax.transData.transform((point[0],event.ydata))[0]
            if abs(pixel-event.x)<8:self.drag=i;return

    def remove_preview(self):
        if self.preview is not None:
            try:self.preview.remove()
            except ValueError:pass
        self.preview=None

    def motion(self,event):
        s=self.studio
        if (self.start is None and self.drag is None) or s.ax is not self.press_axes:return
        if self.drag_label:
            source=s.selected()
            if source is None or self.drag is None or self.drag>=len(source.sparam_markers):return
            item=source.sparam_markers[self.drag]
            dx=self.label_drag_offset[0]+(event.x-self.label_drag_pixel[0])*72/s.figure.dpi
            dy=self.label_drag_offset[1]+(event.y-self.label_drag_pixel[1])*72/s.figure.dpi
            item['dx']=dx;item['dy']=dy;item['auto_position']=False
            annotation=getattr(s,'_sparam_marker_labels',{}).get(item.get('id',id(item)))
            if annotation is not None:annotation.set_position((dx,dy));annotation.set_ha('right' if dx<0 else 'left')
            s.canvas.draw_idle();return
        if event.inaxes is not s.ax or event.xdata is None:return
        refreshing=s.refreshing;s.refreshing=True
        try:
            if self.start is not None:
                x0,x1=sorted((self.start[0],event.xdata))
                if self.preview is None:self.preview=s.ax.axvspan(x0,x1,color='#f5b84c',alpha=.2,zorder=0)
                else:self.preview.set_x(x0);self.preview.set_width(x1-x0)
            elif self.preview is None:self.preview=s.ax.axvline(event.xdata,color='#f5b84c',lw=1,ls=':')
            else:self.preview.set_xdata([event.xdata,event.xdata])
            s.canvas.draw_idle()
        finally:s.refreshing=refreshing

    def release(self,event):
        s=self.studio;source=s.selected()
        self.remove_preview()
        if source is None or source.kind!='sparameter':self.start=None;self.drag=None;return
        if self.drag_label:
            tools=getattr(s,'quick_tools',None)
            if tools:tools.history.commit()
            self.start=None;self.drag=None;self.drag_label=False
            s.canvas.draw_idle();return
        if event.inaxes is s.ax and event.xdata is not None:
            if self.start is not None and abs(event.xdata-self.start[0])>1e-12:
                with edit_source(s):
                    item=new_item('Zone colorate',source);item.update(x=min(self.start[0],event.xdata),x2=max(self.start[0],event.xdata));source.sparam_zones.append(item)
            elif self.drag is not None and self.drag<len(source.sparam_markers):
                with edit_source(s):source.sparam_markers[self.drag]['x']=float(event.xdata)
        self.start=None;self.drag=None;self.drag_label=False
