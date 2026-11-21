"""Shared clean-plot controls, independent of measurements and signal processing."""
from contextlib import contextmanager
from dataclasses import replace
from PySide6 import QtCore,QtWidgets as Q
from .localization import LocalizedComboBox

POSITIONS={'Păstrează poziția':'screen','Dreapta sus':'upper right','Stânga sus':'upper left',
           'Dreapta jos':'lower right','Stânga jos':'lower left','Sus, centru':'upper center',
           'Jos, centru':'lower center','Automat':'best'}
PRESETS={
    'Curat: grafic și axe':dict(legend=False,title=False,colorbar=False,info=False),
    'Cu legendă fixă':dict(legend=True,title=False,colorbar=False,info=False,legend_position='upper right'),
    'Cu bară de culori':dict(legend=False,title=False,colorbar=True,info=False),
    'Complet':dict(legend=True,title=True,colorbar=True,info=True,legend_position='upper right')}
FIELDS=('legend','title','colorbar','info','legend_position')


class PresentationControls(Q.QWidget):
    changed=QtCore.Signal()
    def __init__(self,parent=None):
        super().__init__(parent);form=Q.QFormLayout(self);form.setContentsMargins(0,0,0,0)
        self.preset=LocalizedComboBox();self.preset.addItems(['Personalizat',*PRESETS]);form.addRow('Preset prezentare',self.preset)
        self.checks={}
        row=Q.QWidget();grid=Q.QGridLayout(row);grid.setContentsMargins(0,0,0,0)
        for i,(key,label) in enumerate((('legend','Legendă'),('title','Titlu'),('colorbar','Bară de culori'),('info','Note de procesare'))):
            box=Q.QCheckBox(label);box.setChecked(True);grid.addWidget(box,i//2,i%2);self.checks[key]=box
            box.toggled.connect(self.modified)
        form.addRow(row)
        self.position=LocalizedComboBox()
        for label,value in POSITIONS.items():self.position.addItem(label,value)
        self.position.setCurrentIndex(self.position.findData('screen'));form.addRow('Poziție legendă',self.position)
        self.position.currentIndexChanged.connect(self.modified)
        self.preset.currentTextChanged.connect(self.apply_preset)

    def modified(self,*_):
        blocker=QtCore.QSignalBlocker(self.preset);self.preset.setCurrentIndex(0);del blocker
        self.changed.emit()

    def apply_preset(self,name):
        if name in PRESETS:self.set_values(PRESETS[name]);self.changed.emit()

    def values(self):
        return dict(**{key:box.isChecked() for key,box in self.checks.items()},legend_position=self.position.currentData())

    def set_values(self,values):
        for key,box in self.checks.items():
            if key in values:
                blocker=QtCore.QSignalBlocker(box);box.setChecked(values[key]);del blocker
        if 'legend_position' in values:
            blocker=QtCore.QSignalBlocker(self.position)
            self.position.setCurrentIndex(max(0,self.position.findData(values['legend_position'])));del blocker


def presentation_settings(values):
    from .export_settings import ExportSettings
    return replace(ExportSettings(),**values)


def is_info(artist):
    return (artist.get_gid() or '') in ('display_persistence_scope','density_visibility_scope','processing_notice')


def main_axes(figure):
    return [ax for ax in figure.axes if getattr(ax,'_colorbar',None) is None and not ax.get_label().startswith('ss-export-panel')]


def apply_axes(ax,settings):
    for title in (ax.title,ax._left_title,ax._right_title):title.set_visible(settings.title)
    for text in ax.texts:
        if is_info(text):text.set_visible(settings.info)
    for axis in (ax.xaxis,ax.yaxis):
        if hasattr(axis.label,'_ss_clean_text'):
            if not hasattr(axis.label,'_ss_full_text'):axis.label._ss_full_text=axis.label.get_text()
            axis.label.set_text(axis.label._ss_full_text if settings.info else axis.label._ss_clean_text)
    legend=ax.get_legend()
    if legend:
        legend.set_visible(settings.legend)
        for text in legend.get_texts():
            if hasattr(text,'_ss_clean_text'):
                if not hasattr(text,'_ss_full_text'):text._ss_full_text=text.get_text()
                text.set_text(text._ss_full_text if settings.info else text._ss_clean_text)
        if settings.legend_position!='screen':
            legend.set_bbox_to_anchor(None);legend.set_loc(settings.legend_position)


def apply_screen(figure,values):
    settings=presentation_settings(values)
    figure._ss_hidden_colorbars=[item for item in getattr(figure,'_ss_hidden_colorbars',[]) if all(ax in figure.axes for ax in item['parents'])]
    if not settings.colorbar:
        for ax in list(figure.axes):
            bar=getattr(ax,'_colorbar',None)
            if bar is not None:
                figure._ss_hidden_colorbars.append(dict(mappable=bar.mappable,parents=list(ax._colorbar_info['parents']),label=ax.get_ylabel()))
                bar.remove()
    for ax in main_axes(figure):apply_axes(ax,settings)


@contextmanager
def export_presentation(figure,settings):
    """Restore labels, legend anchors, colorbar space and layout even on failure."""
    saved=[];engine=figure.get_layout_engine()
    positions={ax:(ax.get_position().frozen(),ax.get_in_layout(),ax.get_subplotspec()) for ax in figure.axes}
    for ax in main_axes(figure):
        legend=ax.get_legend()
        saved.append((ax,[t.get_visible() for t in (ax.title,ax._left_title,ax._right_title)],
            ax.get_xlabel(),ax.get_ylabel(),[(text,text.get_visible()) for text in ax.texts],
            None if legend is None else (legend,legend.get_visible(),legend._loc,legend._bbox_to_anchor,[(t,t.get_text()) for t in legend.get_texts()])))
    hidden=[];created=[]
    try:
        if settings.colorbar:
            for item in getattr(figure,'_ss_hidden_colorbars',[]):
                if all(ax in figure.axes for ax in item['parents']):
                    created.append(figure.colorbar(item['mappable'],ax=item['parents'],label=item['label'],pad=.02))
        for ax in main_axes(figure):apply_axes(ax,settings)
        if not settings.colorbar:
            bars=[ax for ax in figure.axes if getattr(ax,'_colorbar',None) is not None]
            if bars:
                figure.canvas.draw();figure.set_layout_engine('none')
                for bar in bars:
                    hidden.append((bar,bar.get_visible(),bar.get_in_layout()))
                    bar.set_visible(False);bar.set_in_layout(False)
                    for parent in getattr(bar,'_colorbar_info',{}).get('parents',[]):
                        p=parent.get_position();b=bar.get_position()
                        parent.set_position([p.x0,p.y0,max(p.x1,b.x1)-p.x0,p.height])
        yield
    finally:
        for bar in created:bar.remove()
        for ax,titles,xlabel,ylabel,texts,legend in saved:
            for text,visible in zip((ax.title,ax._left_title,ax._right_title),titles):text.set_visible(visible)
            ax.set_xlabel(xlabel);ax.set_ylabel(ylabel)
            for text,visible in texts:text.set_visible(visible)
            if legend:
                obj,visible,loc,anchor,labels=legend;obj.set_visible(visible);obj.set_loc(loc);obj._bbox_to_anchor=anchor
                for text,label in labels:text.set_text(label)
        for bar,visible,in_layout in hidden:bar.set_visible(visible);bar.set_in_layout(in_layout)
        for ax,(position,in_layout,spec) in positions.items():
            if spec is not None:ax.set_subplotspec(spec)
            ax.set_position(position,which='both');ax.set_in_layout(in_layout)
        figure.set_layout_engine(engine)
