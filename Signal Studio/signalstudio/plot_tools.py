"""Per-plot quick controls, reversible presentation history and snapped A/B cursors."""
import copy
import math
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets as Q
from .studio_theme import icon
from .axis_scales import ScaleSpinBox
from .analysis_compare import source_series

TIME = {'s':1., 'ms':1e-3, 'us':1e-6, 'ns':1e-9, 'ps':1e-12}
VOLT = {'V':1., 'mV':1e-3}


def widget_value(widget):
    if isinstance(widget, Q.QComboBox): return widget.currentText()
    if isinstance(widget, (Q.QAbstractSpinBox, Q.QSlider)) and hasattr(widget, 'value'): return widget.value()
    if isinstance(widget, Q.QLineEdit): return widget.text()
    if isinstance(widget, Q.QCheckBox): return widget.isChecked()
    return None


def set_widget_value(widget, value):
    if isinstance(widget, Q.QComboBox): widget.setCurrentText(value)
    elif isinstance(widget, (Q.QAbstractSpinBox, Q.QSlider)): widget.setValue(value)
    elif isinstance(widget, Q.QLineEdit): widget.setText(value)
    elif isinstance(widget, Q.QCheckBox): widget.setChecked(value)


class PlotHistory(QtCore.QObject):
    changed = QtCore.Signal()
    def __init__(self, studio):
        super().__init__(studio); self.studio = studio; self.busy = False
        self.entries = {}; self.current_key = None
        self.timer = QtCore.QTimer(self); self.timer.setSingleShot(True); self.timer.timeout.connect(self.commit)
        self.controls = {name:w for name,w in vars(studio).items() if name!='settings_search' and isinstance(w,Q.QWidget) and widget_value(w) is not None}
        for widget in self.controls.values():
            signal = widget.currentIndexChanged if isinstance(widget,Q.QComboBox) else widget.editingFinished if isinstance(widget,Q.QLineEdit) else widget.toggled if isinstance(widget,Q.QCheckBox) else widget.valueChanged
            signal.connect(self.queue)
        studio.list.currentRowChanged.connect(self.select)
        studio.source_added.connect(self.select)
        studio.canvas.mpl_connect('button_release_event', lambda e:self.queue())
        studio.canvas.mpl_connect('scroll_event', lambda e:self.queue())
        studio.canvas.mpl_connect('draw_event', self.drawn)
        self.last_axes = None

    def select(self, *_):
        self.timer.stop(); source = self.studio.selected()
        if source is not None and not hasattr(source,'_history_token'):source._history_token=object()
        self.current_key = source._history_token if source is not None else None
        if self.current_key is not None and self.current_key not in self.entries:
            self.entries[self.current_key] = dict(states=[], index=-1)
            QtCore.QTimer.singleShot(0, self.commit)
        self.changed.emit()

    def drawn(self, *_):
        ax = self.studio.ax
        if ax is not self.last_axes:
            self.last_axes = ax
            ax.callbacks.connect('xlim_changed', self.queue)
            ax.callbacks.connect('ylim_changed', self.queue)
        item=self.entries.get(self.current_key)
        source=self.studio.selected()
        if item and len(item['states'])==1 and not self.timer.isActive() and source is not None and self.studio.metrics.get('name')==source.name:
            item['states'][0]=self.snapshot()

    def queue(self, *_):
        if not self.busy and not self.studio.refreshing and self.studio.selected() is not None:
            self.timer.start(300)
            self.changed.emit()

    def snapshot(self):
        s = self.studio; source = s.selected()
        data = {k:v for k,v in vars(source).items() if isinstance(v,(str,int,float,bool,type(None))) and k not in ('name','path','kind','note')}
        data['ab_cursors'] = copy.deepcopy(source.ab_cursors)
        for field in ('sparam_markers','sparam_zones','sparam_guides','sparam_texts'):data[field]=copy.deepcopy(getattr(source,field))
        return dict(controls={k:widget_value(w) for k,w in self.controls.items()}, data=data,
                    markers=copy.deepcopy(s.markers), regions=copy.deepcopy(s.regions),
                    shift=s.eye_time_shift_s, ticks=dict(s.axis_tick_steps), overlay=s.overlay_channels,
                    region_color=s.region_color, limits=[list(s.ax.get_xlim()),list(s.ax.get_ylim())])

    def commit(self):
        self.timer.stop(); source = self.studio.selected()
        if self.busy or source is None or self.studio.loading: return
        if not hasattr(source,'_history_token'):self.select();return
        key = source._history_token
        if key != self.current_key: self.select(); return
        item = self.entries.setdefault(key, dict(states=[],index=-1)); state = self.snapshot()
        if item['index'] >= 0 and state == item['states'][item['index']]: return
        item['states'] = item['states'][:item['index']+1] + [state]
        item['states'] = item['states'][-80:]; item['index'] = len(item['states'])-1
        self.changed.emit()

    def restore(self, state):
        s = self.studio; source = s.selected()
        if source is None: return
        previous = self.busy; self.busy = True; s.render_timer.stop(); s.refreshing = True
        blockers = [QtCore.QSignalBlocker(w) for w in self.controls.values()]
        try:
            for k,v in state['data'].items(): setattr(source,k,copy.deepcopy(v))
            for k,v in state['controls'].items(): set_widget_value(self.controls[k],v)
            s.markers=copy.deepcopy(state['markers']); s.regions=copy.deepcopy(state['regions'])
            s.eye_time_shift_s=state['shift']; s.axis_tick_steps=dict(state['ticks']); s.overlay_channels=state['overlay']
            s.region_color=state['region_color']; s.cached_eye=None
        finally:
            del blockers; s.refreshing=False
        try:
            s.sync_channel_controls(source); s.render()
            s.ax.set_xlim(state['limits'][0],emit=False); s.ax.set_ylim(state['limits'][1],emit=False)
            s.update_marker_table(); s.quick_tools.update_cursors(); s.canvas.draw_idle()
        finally: self.busy=previous

    def move(self, step):
        self.commit(); item = self.entries.get(self.current_key)
        if item is None: return
        target = item['index'] + step
        if 0 <= target < len(item['states']):
            item['index']=target; self.restore(item['states'][target])
            item['states'][target]=self.snapshot(); self.changed.emit()

    def can_move(self, step):
        item=self.entries.get(self.current_key)
        return bool(item and 0 <= item['index']+step < len(item['states']))


class PlotTools(QtCore.QObject):
    def __init__(self, panel):
        super().__init__(panel); self.panel=panel; self.studio=panel.studio
        s=self.studio; self.history=PlotHistory(s); self.syncing=False; self.armed=None; self.drag=None
        self.artists=[]; self.last_axes=None
        self.series_cache=None
        self.bar=Q.QToolBar('Comenzi rapide'); self.bar.setIconSize(QtCore.QSize(16,16)); self.bar.setMovable(False)
        self.bar.setObjectName('plotQuickBar')
        panel.layout().insertWidget(1,self.bar)
        self.xunit=Q.QComboBox(); self.xunit.addItems(TIME); self.xunit.setToolTip('Unitatea axei X')
        self.yunit=Q.QComboBox(); self.yunit.addItems(VOLT); self.yunit.setToolTip('Unitatea axei Y')
        self.spview=Q.QComboBox(); self.spview.addItems(['Magnitudine (dB)','Fază (°)','Real / Imaginare','Smith Chart','Timp (IFFT)'])
        for box in (self.xunit,self.yunit,self.spview): self.bar.addWidget(box)
        self.xunit.currentTextChanged.connect(lambda value:self.change_unit('xunit',value))
        self.yunit.currentTextChanged.connect(lambda value:self.change_unit('yunit',value))
        self.spview.currentTextChanged.connect(lambda value:self.change_unit('sparam_view',value))
        self.width=ScaleSpinBox(); self.width.setRange(.3,5); self.width.setDecimals(2); self.width.setSingleStep(.1)
        self.width.setPrefix('Linie '); self.width.setToolTip('Grosimea liniei · canalul activ'); self.width.setMaximumWidth(115)
        self.bar.addWidget(self.width); self.width.valueChanged.connect(self.change_width)
        self.bar.addAction(icon('palette'),'Culoare',s.choose_channel_color)
        self.limits_action=self.bar.addAction(icon('axes'),'Limite…',self.show_limits)
        self.bar.widgetForAction(self.limits_action).setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self.bar.addAction(icon('reset'),'Încadrează',s.reset_view)
        self.bar.addSeparator()
        self.a_action=self.bar.addAction('A',lambda:self.arm('A'))
        self.b_action=self.bar.addAction('B',lambda:self.arm('B'))
        for action in (self.a_action,self.b_action): action.setCheckable(True); action.setToolTip('Click pe curbă pentru cursor; apoi trage cursorul pentru deplasare.')
        self.bar.addAction(icon('trash'),'Șterge A/B',self.clear_cursors)
        from .sparameter_customization import open_editor
        self.annotations_action=self.bar.addAction(icon('marker'),'Adnotări…',lambda:open_editor(s))
        self.bar.widgetForAction(self.annotations_action).setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self.readout=Q.QLabel(); self.readout.setWordWrap(True); self.readout.setObjectName('muted')
        panel.layout().insertWidget(2,self.readout); self.readout.hide()
        self.history.changed.connect(self.sync)
        s.list.currentRowChanged.connect(self.sync); s.source_added.connect(self.sync)
        s.metrics_changed.connect(self.sync)
        for control in (s.xunit,s.yunit,s.sparam_view): control.currentTextChanged.connect(self.sync)
        s.line_width.valueChanged.connect(self.sync)
        s.canvas.mpl_connect('button_press_event',self.press)
        s.canvas.mpl_connect('motion_notify_event',self.motion)
        s.canvas.mpl_connect('button_release_event',self.release)
        s.canvas.mpl_connect('draw_event',self.drawn)
        self.sync()

    def change_unit(self, attr, value):
        if not self.syncing: getattr(self.studio,attr).setCurrentText(value)

    def change_width(self, value):
        if not self.syncing: self.studio.line_width.setValue(value)

    def sync(self, *_):
        self.syncing=True; s=self.studio; source=s.selected(); sp=source is not None and source.kind=='sparameter'
        for box,value in ((self.xunit,s.xunit.currentText()),(self.yunit,s.yunit.currentText()),(self.spview,s.sparam_view.currentText())): box.setCurrentText(value)
        # Toolbar widgets are controlled through their QWidgetActions.
        for action in self.bar.actions():
            widget=self.bar.widgetForAction(action)
            if widget in (self.xunit,self.yunit): action.setVisible(not sp)
            elif widget is self.spview: action.setVisible(sp)
        self.width.setValue(s.line_width.value()); self.bar.setEnabled(source is not None)
        self.annotations_action.setVisible(sp)
        cursors_allowed=source is not None and (source.kind=='sparameter' and source.sparam_view not in ('Smith Chart','Timp (IFFT)') or (source.kind=='waveform' and s.mode.currentText()=='Semnal in timp'))
        for action in (self.a_action,self.b_action): action.setEnabled(cursors_allowed)
        if not cursors_allowed: self.armed=None; self.a_action.setChecked(False); self.b_action.setChecked(False)
        self.syncing=False
        self.update_cursors()

    def series(self):
        source=self.studio.selected()
        view=source.sparam_view if source.kind=='sparameter' else ''
        if view=='Real / Imaginare':view='Real'
        key=(id(source),id(source.t),id(source.v),id(source.sparam_values),source.offset,view,source.sparam_phase_unwrap)
        if self.series_cache is None or self.series_cache[0]!=key:self.series_cache=(key,source_series(source,view))
        return self.series_cache[1]

    def limits(self):
        return dict(xmin=self.studio.ax.get_xlim()[0],xmax=self.studio.ax.get_xlim()[1],ymin=self.studio.ax.get_ylim()[0],ymax=self.studio.ax.get_ylim()[1])

    def apply_limits(self, values):
        if not all(math.isfinite(v) for v in values.values()) or values['xmin']>=values['xmax'] or values['ymin']>=values['ymax']:
            raise ValueError('Limitele trebuie să fie finite, cu minimul mai mic decât maximul.')
        s=self.studio; self.history.commit(); source=s.selected()
        if source is None: return
        if any(values.get(key,0)<0 for key in ('xstep','ystep')):raise ValueError('Pasul trebuie să fie pozitiv sau 0 pentru automat.')
        if source.kind=='sparameter':
            for key in ('xmin','xmax','ymin','ymax'):
                box=getattr(s,'sparam_'+key[0]+'_'+key[1:])
                if not box.minimum()<=values[key]<=box.maximum():raise ValueError(f'{key}: interval permis {box.minimum():g} … {box.maximum():g}.')
            s.refreshing=True
            try:
                s.sparam_auto_x.setChecked(False); s.sparam_auto_y.setChecked(False)
                if 'xstep' in values:s.sparam_x_step_ghz.setValue(values['xstep'])
                if 'ystep' in values:s.sparam_y_step.setValue(values['ystep'])
                for key in ('xmin','xmax','ymin','ymax'):
                    getattr(s,'sparam_'+key[0]+'_'+key[1:]).setValue(values[key])
            finally: s.refreshing=False
            s.change_channel_style(); s.render_timer.stop(); s.render()
        else:
            if 'xstep' in values:s.axis_tick_steps['x_ns']=values['xstep']*TIME[s.xunit.currentText()]/1e-9
            if 'ystep' in values:s.axis_tick_steps['y_v']=values['ystep']*VOLT[s.yunit.currentText()]
            if 'xstep' in values or 'ystep' in values:s.render_timer.stop();s.render()
            s.auto_view.setChecked(False); s.auto_y.setChecked(False)
            s.ax.set_xlim(values['xmin'],values['xmax']); s.ax.set_ylim(values['ymin'],values['ymax'])
            s.canvas.draw_idle()
        self.history.commit()

    def show_limits(self):
        dialog=Q.QDialog(self.panel); dialog.setWindowTitle('Limite · graficul activ'); form=Q.QFormLayout(dialog)
        fields={}
        initial=self.limits();source=self.studio.selected()
        sp=source is not None and source.kind=='sparameter'
        xu='GHz' if sp else self.studio.xunit.currentText()
        yu=('dB' if source.sparam_view=='Magnitudine (dB)' else '°' if source.sparam_view=='Fază (°)' else 'coef.') if sp else self.studio.yunit.currentText()
        if sp:initial.update(xstep=source.sparam_x_step_ghz,ystep=source.sparam_y_step)
        labels={'xmin':f'X minim ({xu})','xmax':f'X maxim ({xu})','ymin':f'Y minim ({yu})','ymax':f'Y maxim ({yu})','xstep':f'Pas X ({xu}; 0 = automat)','ystep':f'Pas Y ({yu}; 0 = automat)'}
        for key,value in initial.items():
            box=ScaleSpinBox(); box.setRange(0 if key.endswith('step') else -1e15,1e15); box.setDecimals(12); box.setValue(value); fields[key]=box; form.addRow(labels[key],box)
        buttons=Q.QDialogButtonBox(Q.QDialogButtonBox.Apply|Q.QDialogButtonBox.Close); form.addRow(buttons)
        def apply():
            try:self.apply_limits({k:b.value() for k,b in fields.items()})
            except ValueError as exc:Q.QMessageBox.warning(dialog,'Limite',str(exc))
        buttons.button(Q.QDialogButtonBox.Apply).clicked.connect(apply); buttons.rejected.connect(dialog.reject); dialog.exec()

    def arm(self, name):
        armed=name if self.armed!=name else None
        if hasattr(self.studio,'sparam_interactions'):self.studio.sparam_interactions.set_mode(None)
        self.armed=armed
        self.a_action.setChecked(self.armed=='A'); self.b_action.setChecked(self.armed=='B')
        self.studio.marker_mode.setChecked(False); self.studio.roi_mode.setChecked(False)

    def set_cursor(self, name, displayed_x):
        s=self.studio; source=s.selected()
        if source is None: return
        if source.kind=='waveform' and s.mode.currentText()!='Semnal in timp': return
        view=source.sparam_view if source.kind=='sparameter' else ''
        if view=='Real / Imaginare': view='Real'
        x,y=self.series(); scale=1e9 if source.kind=='sparameter' else TIME[s.xunit.currentText()]
        index=int(np.searchsorted(x,displayed_x*scale)); index=min(len(x)-1,max(0,index))
        if index and abs(x[index-1]-displayed_x*scale)<abs(x[index]-displayed_x*scale):index-=1
        source.ab_cursors[name]=dict(index=index)
        self.update_cursors(); s.canvas.draw_idle()

    def update_cursors(self):
        if getattr(self,'updating_cursors',False):return
        self.updating_cursors=True
        s=self.studio;refreshing=s.refreshing;s.refreshing=True
        auto_x=s.ax.get_autoscalex_on();auto_y=s.ax.get_autoscaley_on()
        s.ax.set_autoscalex_on(False);s.ax.set_autoscaley_on(False)
        try:self.draw_cursors()
        finally:
            s.ax.set_autoscalex_on(auto_x);s.ax.set_autoscaley_on(auto_y)
            s.refreshing=refreshing;self.updating_cursors=False

    def draw_cursors(self):
        s=self.studio; source=s.selected()
        for artist in self.artists:
            try:artist.remove()
            except (ValueError,NotImplementedError):pass
        self.artists=[]
        if source is None or source.kind=='eye' or (source.kind=='sparameter' and source.sparam_view in ('Smith Chart','Timp (IFFT)')) or (source.kind=='waveform' and s.mode.currentText()!='Semnal in timp'):
            self.readout.hide(); return
        try:
            view=source.sparam_view if source.kind=='sparameter' else ''
            if view=='Real / Imaginare':view='Real'
            x,y=self.series()
        except ValueError:self.readout.hide();return
        xs=1e9 if source.kind=='sparameter' else TIME[s.xunit.currentText()]
        ys=1. if source.kind=='sparameter' else VOLT[s.yunit.currentText()]
        points={}
        for name,info in source.ab_cursors.items():
            if name not in ('A','B'):continue
            index=min(len(x)-1,max(0,int(info['index']))); px,py=float(x[index]/xs),float(y[index]/ys);points[name]=(px,py)
            color='#e8a23c' if name=='A' else '#ae83e9'
            self.artists.extend([s.ax.axvline(px,color=color,lw=1,ls='--'),s.ax.scatter([px],[py],s=32,c=color,zorder=12),
                                 s.ax.annotate(name,(px,py),xytext=(6,8),textcoords='offset points',color=color,fontsize=s.mfont.value())])
        for artist in self.artists:artist.set_gid('ss-marker-ab')
        xu='GHz' if source.kind=='sparameter' else s.xunit.currentText()
        yu=('dB' if view=='Magnitudine (dB)' else '°' if view=='Fază (°)' else 'coef.') if source.kind=='sparameter' else s.yunit.currentText()
        text='   ·   '.join(f'{name}: {p[0]:.6g} {xu}, {p[1]:.6g} {yu}' for name,p in points.items())
        if 'A' in points and 'B' in points:
            text+=f"   |   ΔX={points['B'][0]-points['A'][0]:.6g} {xu}   ΔY={points['B'][1]-points['A'][1]:.6g} {yu}"
        self.readout.setText(text);self.readout.setVisible(bool(text))

    def drawn(self, *_):
        if self.last_axes is not self.studio.ax:
            self.last_axes=self.studio.ax; self.update_cursors()
            if self.artists:self.studio.canvas.draw_idle()

    def press(self,event):
        s=self.studio
        if event.inaxes is not s.ax or event.button!=1 or event.xdata is None or s.toolbar.mode:return
        if self.armed:
            self.history.commit();self.set_cursor(self.armed,event.xdata);self.armed=None
            self.a_action.setChecked(False);self.b_action.setChecked(False);self.history.commit();return
        interactions=getattr(s,'sparam_interactions',None)
        if interactions and (interactions.drag is not None or interactions.start is not None or interactions.mode is not None):return
        source=s.selected()
        if source is not None:
            for name,info in source.ab_cursors.items():
                try:
                    x,_=self.series()
                    scale=1e9 if source.kind=='sparameter' else TIME[s.xunit.currentText()]
                    pixel=s.ax.transData.transform((x[int(info['index'])]/scale,event.ydata))[0]
                    if abs(pixel-event.x)<8:self.history.commit();self.drag=name;return
                except (ValueError,IndexError):pass

    def motion(self,event):
        if self.drag and event.inaxes is self.studio.ax and event.xdata is not None:self.set_cursor(self.drag,event.xdata)

    def release(self,event):
        if self.drag:self.drag=None;self.history.commit()

    def clear_cursors(self):
        source=self.studio.selected()
        if source is not None:
            self.history.commit();source.ab_cursors={};self.update_cursors();self.studio.canvas.draw_idle();self.history.commit()
