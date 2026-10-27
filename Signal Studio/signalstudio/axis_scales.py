"""Copy the displayed physical axes, without resampling or changing signal data."""
import math
import numpy as np
from PySide6 import QtWidgets as Q
from .localization import LocalizedComboBox
from matplotlib.ticker import MultipleLocator, MaxNLocator, AutoLocator, AutoMinorLocator

TIME={"s":1.,"ms":1e-3,"us":1e-6,"ns":1e-9,"ps":1e-12}
VOLT={"V":1.,"mV":1e-3}


class ScaleSpinBox(Q.QDoubleSpinBox):
    def textFromValue(self,value):
        text=super().textFromValue(value);decimal=self.locale().decimalPoint()
        return text.rstrip('0').rstrip(decimal) if decimal in text else text


class SafeStepLocator(MultipleLocator):
    def __init__(self,step):
        self.physical_step=step;super().__init__(step)

    def tick_values(self,vmin,vmax):
        if abs(vmax-vmin)/self.physical_step>250:
            return MaxNLocator(nbins=10).tick_values(vmin,vmax)
        return super().tick_values(vmin,vmax)


def configure_ticks(ax,steps,xunit,yunit):
    for axis,step,scale in ((ax.xaxis,steps["x_ns"],TIME[xunit]/1e-9),
                            (ax.yaxis,steps["y_v"],VOLT[yunit])):
        axis.set_major_locator(SafeStepLocator(step/scale) if step>0 else AutoLocator())
        axis.set_minor_locator(AutoMinorLocator(2))


def displayed_scales(studio):
    if studio.selected() is None:raise ValueError("Graficul nu are un semnal selectat.")
    ax=studio.ax;xs=TIME[studio.xunit.currentText()]/1e-9;ys=VOLT[studio.yunit.currentText()]
    def step(axis,scale):
        ticks=axis.get_majorticklocs()
        delta=np.diff(ticks)
        return float(np.median(delta)*scale) if len(delta) and np.isfinite(delta).all() else 0.
    return dict(xmin=ax.get_xlim()[0]*xs,xmax=ax.get_xlim()[1]*xs,
        ymin=ax.get_ylim()[0]*ys,ymax=ax.get_ylim()[1]*ys,
        xstep=step(ax.xaxis,xs),ystep=step(ax.yaxis,ys),
        xunit=studio.xunit.currentText(),yunit=studio.yunit.currentText(),ui_ps=studio.ui.value(),
        zero_time=studio.eye_zero_time.isChecked(),zero_voltage=studio.eye_zero_voltage.isChecked(),
        eye_analysis=dict(ui_ps=studio.ui.value(),eye_center_ps=studio.eye_center.value(),binx=studio.binx.value(),
            vref_v=studio.vref.value(),biny=studio.biny.value(),occupancy=studio.occupancy.value(),
            model=studio.characteristics.model.currentText(),clock_channel=studio.reference().channel if studio.reference() else None,
            divisions=studio.divisions.value(),clock_auto=studio.clock_auto.isChecked(),clock_threshold=studio.clock_threshold.value()))


def validate_scales(values,axes="xy"):
    for axis,limit in (("x",1e15),("y",1e9)):
        if axis not in axes:continue
        lo,hi,step=(values[axis+key] for key in ("min","max","step"))
        if not all(math.isfinite(v) for v in (lo,hi,step)) or not -limit<=lo<hi<=limit:
            raise ValueError(f"Axa {axis.upper()}: minimul trebuie sa fie mai mic decat maximul, in intervalul permis.")
        if step<0 or step>0 and (hi-lo)/step>250:
            raise ValueError(f"Axa {axis.upper()}: pas prea mic; foloseste maximum 250 de intervale sau 0 pentru automat.")
        if (hi-lo)/10<1e-9:
            raise ValueError(f"Axa {axis.upper()}: interval prea mic pentru comenzile de scara.")


def apply_scales(studio,values,*,auto_x=False,auto_y=False,copy_units=False,copy_ui=False,axes="xy",analysis=None):
    validate_scales(values,axes)
    if 'x' not in axes:copy_ui=False
    if analysis and 'x' in axes:values=dict(values,ui_ps=analysis['ui_ps']);copy_ui=True
    if copy_ui and (not math.isfinite(values["ui_ps"]) or values["ui_ps"]<=0):raise ValueError("UI invalid.")
    data=studio.selected()
    native_ui=data.initial_view.get('ui_ps') if data is not None and data.initial_view.get('generation_sha256') else None
    if copy_ui and data is not None and data.kind=="eye" and native_ui and not math.isclose(native_ui,values["ui_ps"],rel_tol=1e-9):
        raise ValueError("Acest Population a fost generat cu alt UI. Regenereaza-l din waveform; poti copia separat scara X/Y.")
    if copy_units and (values["xunit"] not in TIME or values["yunit"] not in VOLT):raise ValueError("Unitati necunoscute.")
    clock_index=-1
    if analysis and 'x' in axes and analysis['clock_channel'] is not None:
        clock_index=next((i for i,s in enumerate(studio.signals) if s.channel==analysis['clock_channel'] and s.kind=='waveform'),None)
        if clock_index is None:raise ValueError("Canalul clock al sursei nu este incarcat in graficul destinatie.")
    untouched={axis:getattr(studio.ax,f'get_{axis}lim')() for axis in "xy" if axis not in axes}
    was_refreshing=studio.refreshing;studio.refreshing=True
    try:
        if "x" in axes:
            if 'zero_time' in values:studio.eye_zero_time.setChecked(values['zero_time'])
            studio.center.setValue((values["xmin"]+values["xmax"])/2)
            studio.tdiv.setValue((values["xmax"]-values["xmin"])/10)
            studio.auto_view.setChecked(auto_x);studio.axis_tick_steps['x_ns']=values['xstep']
        if "y" in axes:
            if 'zero_voltage' in values:studio.eye_zero_voltage.setChecked(values['zero_voltage'])
            studio.ycenter.setValue((values["ymin"]+values["ymax"])/2)
            studio.vdiv.setValue((values["ymax"]-values["ymin"])/10)
            studio.auto_y.setChecked(auto_y);studio.axis_tick_steps['y_v']=values['ystep']
        if copy_units:
            if 'x' in axes:studio.xunit.setCurrentText(values["xunit"])
            if 'y' in axes:studio.yunit.setCurrentText(values["yunit"])
        if copy_ui:studio.ui.setValue(values["ui_ps"])
        if analysis:
            if 'x' in axes:
                studio.eye_center.setValue(analysis['eye_center_ps']);studio.binx.setValue(analysis['binx'])
                studio.clock.setCurrentIndex(studio.clock.findData(clock_index));studio.divisions.setValue(analysis['divisions'])
                studio.clock_auto.setChecked(analysis['clock_auto']);studio.clock_threshold.setValue(analysis['clock_threshold'])
            if 'y' in axes:
                studio.vref.setValue(analysis['vref_v']);studio.biny.setValue(analysis['biny']);studio.occupancy.setValue(analysis['occupancy'])
            if 'x' in axes and 'y' in axes:studio.characteristics.model.setCurrentText(analysis['model'])
    finally:studio.refreshing=was_refreshing
    studio.render_timer.stop();studio.render()
    for axis,limits in untouched.items():getattr(studio.ax,f'set_{axis}lim')(limits,emit=False)
    if untouched:studio.canvas.draw_idle()


class AxisScalesDialog(Q.QDialog):
    def __init__(self,studio,parent=None,sources=(),title="Scari manuale"):
        super().__init__(parent or studio);self.studio=studio;self.sources=list(sources)
        self.setWindowTitle(title);self.resize(620,760);self.setProperty("help_query","Scari comune")
        outer=Q.QVBoxLayout(self);scroll=Q.QScrollArea();scroll.setWidgetResizable(True)
        host=Q.QWidget();layout=Q.QVBoxLayout(host);scroll.setWidget(host);outer.addWidget(scroll,1)
        intro=Q.QLabel("Compara semnalele pe aceleasi limite de timp si tensiune. Valorile de mai jos sunt in ns si V, indiferent de unitatile afisate pe grafic.")
        intro.setWordWrap(True);layout.addWidget(intro)
        self.pending_units=None;self.pending_ui=None;self.pending_analysis=None;self.pending_references={}
        self.dirty_axes=set()
        group=Q.QGroupBox("Copiaza dintr-un alt grafic afisat");form=Q.QFormLayout(group);layout.addWidget(group)
        self.source=LocalizedComboBox()
        for label,source in self.sources:self.source.addItem(label,source)
        form.addRow("Grafic sursa",self.source)
        self.copy_x=Q.QCheckBox("Timp X");self.copy_x.setChecked(True)
        self.copy_y=Q.QCheckBox("Tensiune Y");self.copy_y.setChecked(True)
        row=Q.QHBoxLayout();row.addWidget(self.copy_x);row.addWidget(self.copy_y);form.addRow(row)
        self.copy_units=Q.QCheckBox("Preia si unitatile de afisare");self.copy_units.setChecked(True);form.addRow(self.copy_units)
        self.copy_ui=Q.QCheckBox("Preia si UI (schimba plierea waveform-ului si analiza eye)");form.addRow(self.copy_ui)
        self.copy_analysis=Q.QCheckBox("Preia si configuratia analizei eye pe axele alese");form.addRow(self.copy_analysis)
        detail=Q.QLabel("X: UI, centru eye, binning X si clock. Y: Vref, binning Y si prag de ocupare. X+Y preia si modelul de analiza. Fara aceasta optiune copiezi numai scara.")
        detail.setWordWrap(True);form.addRow(detail)
        self.copy_button=Q.QPushButton("Preia scara vizibila, inclusiv zoom-ul");self.copy_button.clicked.connect(self.take_source);form.addRow(self.copy_button)
        quick=Q.QHBoxLayout()
        for text,axes in (("Preia doar X","x"),("Preia doar Y","y"),("Preia X + Y","xy")):
            button=Q.QPushButton(text);button.clicked.connect(lambda _,a=axes:self.take_axes(a));quick.addWidget(button)
        form.addRow(quick)
        group.setEnabled(bool(self.sources))
        self.fields={}
        for axis,label,unit,limit in (("x","Timp X","ns",1e15),("y","Tensiune Y","V",1e9)):
            box=Q.QGroupBox(f"{label} — interval manual");f=Q.QFormLayout(box);layout.addWidget(box)
            auto=Q.QCheckBox("Incadrare automata");setattr(self,"auto_"+axis,auto);f.addRow(auto)
            auto.toggled.connect(lambda _,a=axis:self.dirty_axes.add(a))
            for key,caption in (("min","Minim"),("max","Maxim"),("step","Pas gradatii (0 = automat)")):
                control=ScaleSpinBox();control.setDecimals(12);control.setRange(0 if key=="step" else -limit,limit)
                control.setKeyboardTracking(False);control.setSingleStep(.1 if axis=="y" else 1.)
                control.setMinimumWidth(230);f.addRow(f"{caption} ({unit})",control);self.fields[axis+key]=control
                control.valueChanged.connect(lambda _,a=axis:self.dirty_axes.add(a))
                if key!="step":control.valueChanged.connect(lambda _,a=auto:a.setChecked(False))
            presets=LocalizedComboBox();presets.addItem('Pas rapid — alege',None)
            for step in (0.,.01,.025,.05,.1,.25,.5,1.,2.,2.5,5.,10.):
                presets.addItem('Automat' if step==0 else f'{step:g} {unit}',step)
            f.addRow('Preset pas gradatii',presets)
            presets.currentIndexChanged.connect(lambda _,box=presets,a=axis:self.fields[a+'step'].setValue(box.currentData()) if box.currentData() is not None else None)
            setattr(self,axis+'_step_preset',presets)
        self.message=Q.QLabel();self.message.setWordWrap(True);layout.addWidget(self.message)
        note=Q.QLabel("Pasul controleaza gradatiile/grila, nu esantionarea sursei. Copierea scarii nu modifica tensiunile, offsetul canalului sau datele. Pentru aspect comparabil, foloseste panouri de dimensiuni egale.")
        note.setWordWrap(True);layout.addWidget(note)
        buttons=Q.QDialogButtonBox(Q.QDialogButtonBox.Apply|Q.QDialogButtonBox.Close);outer.addWidget(buttons)
        buttons.button(Q.QDialogButtonBox.Apply).clicked.connect(self.apply_values)
        buttons.button(Q.QDialogButtonBox.Apply).setText("Aplica")
        buttons.button(Q.QDialogButtonBox.Close).setText("Inchide")
        buttons.rejected.connect(self.reject)
        self.populate(displayed_scales(studio))
        # Keep the existing range mode; zero denotes an automatic tick step.
        self.fields['xstep'].setValue(studio.axis_tick_steps['x_ns'])
        self.fields['ystep'].setValue(studio.axis_tick_steps['y_v'])
        self.auto_x.setChecked(studio.auto_view.isChecked());self.auto_y.setChecked(studio.auto_y.isChecked())
        self.dirty_axes.clear()

    def populate(self,values,axes="xy"):
        for axis in axes:
            for key in ("min","max","step"):
                field=self.fields[axis+key];field.blockSignals(True);field.setValue(values[axis+key]);field.blockSignals(False)
            getattr(self,"auto_"+axis).setChecked(False)

    def take_source(self):
        source=self.source.currentData()
        if source is None:return
        axes=("x" if self.copy_x.isChecked() else "")+("y" if self.copy_y.isChecked() else "")
        if not axes:self.message.setText("Alege Timp X si/sau Tensiune Y.");return
        values=displayed_scales(source);self.populate(values,axes);self.dirty_axes=set(axes)
        self.pending_units={key:values[key] if axis in axes else self.studio.xunit.currentText() if axis=="x" else self.studio.yunit.currentText()
                            for axis,key in (("x","xunit"),("y","yunit"))} if self.copy_units.isChecked() else None
        self.pending_ui=values["ui_ps"] if self.copy_ui.isChecked() and 'x' in axes else None
        self.pending_analysis=values['eye_analysis'] if self.copy_analysis.isChecked() else None
        self.pending_references={key:values[key] for key in ('zero_time','zero_voltage')}
        self.message.setText("Scara a fost preluata. Apasa Aplica pentru acest grafic.")

    def take_axes(self,axes):
        self.copy_x.setChecked('x' in axes);self.copy_y.setChecked('y' in axes);self.take_source()

    def apply_values(self):
        values={key:control.value() for key,control in self.fields.items()}
        values.update(self.pending_references)
        if self.pending_units:values.update(self.pending_units)
        if self.pending_ui is not None:values['ui_ps']=self.pending_ui
        try:
            apply_scales(self.studio,values,auto_x=self.auto_x.isChecked(),auto_y=self.auto_y.isChecked(),
                copy_units=bool(self.pending_units) and self.copy_units.isChecked(),
                copy_ui=self.pending_ui is not None and self.copy_ui.isChecked(),axes=self.dirty_axes,
                analysis=self.pending_analysis if self.copy_analysis.isChecked() else None)
        except ValueError as exc:self.message.setText(str(exc));return False
        self.dirty_axes.clear()
        self.message.setText("Scara aplicata. Amplitudinile si esantioanele originale sunt pastrate.");return True
