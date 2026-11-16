"""Persistent application appearance, separate from signal data and export styling."""
from dataclasses import dataclass, asdict, fields
from functools import lru_cache
import re
from PySide6 import QtCore,QtGui,QtWidgets as Q
from shiboken6 import isValid

THEMES={
    'blue':dict(window='#101722',surface='#152131',input='#192637',border='#34485f',text='#dce7f5',muted='#8da3bc',accent='#45cbd8',plot='#09131f',grid='#91aec8',icon='#b7c9df'),
    'white':dict(window='#f3f6fa',surface='#ffffff',input='#eaf0f6',border='#aebdce',text='#182b3c',muted='#4d6278',accent='#007d92',plot='#ffffff',grid='#74889c',icon='#314c65'),
    'black':dict(window='#080808',surface='#141414',input='#202020',border='#494949',text='#ededed',muted='#b0b0b0',accent='#50d8df',plot='#000000',grid='#a1a1a1',icon='#d0d0d0')}


@dataclass
class AppearanceSettings:
    theme:str='blue'
    font_px:int=12
    font_family:str=''
    icon_size:int=16
    compact:bool=False
    plot_theme:str='follow'
    grid_mode:str='full'
    grid_opacity:int=18

    @classmethod
    def from_dict(cls,data):
        obj=cls(**{key:value for key,value in data.items() if key in {f.name for f in fields(cls)}})
        obj.validate();return obj

    def validate(self):
        if not isinstance(self.font_family,str) or not isinstance(self.compact,bool):raise ValueError('Preferinte de aspect invalide.')
        if not all(type(value) is int for value in (self.font_px,self.icon_size,self.grid_opacity)):raise ValueError('Marimile trebuie sa fie numere intregi.')
        if self.theme not in THEMES or self.plot_theme not in ('follow',*THEMES):raise ValueError('Tema necunoscuta.')
        if self.grid_mode not in ('full','major','cross','none'):raise ValueError('Grila necunoscuta.')
        if not 10<=self.font_px<=20 or not 14<=self.icon_size<=28 or not 0<=self.grid_opacity<=100:
            raise ValueError('Dimensiune sau intensitate invalida.')


def current_appearance():
    app=Q.QApplication.instance()
    return app.studio_appearance if app and hasattr(app,'studio_appearance') else None


def palette(plot=False):
    manager=current_appearance();settings=manager.values if manager else AppearanceSettings()
    name=settings.plot_theme if plot and settings.plot_theme!='follow' else settings.theme
    return THEMES[name]


def themed_color(color,theme):
    if theme=='blue':return color
    p=THEMES[theme];c=QtGui.QColor(color)
    if not c.isValid():return color
    h,s,v,_=c.getHsvF()
    if .43<h<.6 and s>.35 and v>.5:return p['accent']
    if v<.12:return p['window']
    if v<.22:return p['surface']
    if v<.32:return p['input']
    if v<.55:return p['border']
    if s<.35:return p['text'] if v>.8 else p['muted']
    if theme=='white' and v>.7:
        # Keep warning/success hue while making text readable on light surfaces.
        return QtGui.QColor.fromHsvF(max(0,h),s,min(v,.53)).name()
    return color


def stylesheet(source,settings):
    if not source:return ''
    return _cached_stylesheet(source,settings.theme,settings.font_px,settings.compact)


@lru_cache(maxsize=256)
def _cached_stylesheet(source,theme,font_px,compact):
    settings=AppearanceSettings(theme=theme,font_px=font_px,compact=compact)
    result=re.sub(r'#[0-9a-fA-F]{6}\b',lambda m:themed_color(m.group(),settings.theme),source)
    result=re.sub(r'font-size:\s*([\d.]+)px',lambda m:f'font-size:{float(m[1])*settings.font_px/12:g}px',result)
    if settings.compact:
        result=re.sub(r'padding:8px 12px', 'padding:4px 8px',result)
        result=re.sub(r'padding:10px 9px','padding:6px 7px',result)
    if settings.theme=='white' and 'QMainWindow' in source:
        result+='''
QListWidget::item:selected,QTreeWidget::item:selected,QTableWidget::item:selected {color:#182b3c; background:#d5eaf0;}
QPushButton[primary="true"] {background:#007d92; color:#ffffff; border-color:#007d92;}
QPushButton:checked,QToolButton:checked {background:#d5eaf0; color:#182b3c;}
QComboBox QAbstractItemView {selection-color:#ffffff; selection-background-color:#007d92;}
'''
    if 'QMainWindow' in source:
        from .design_system import application_styles
        result += application_styles(settings)
    return result


class AppearanceManager(QtCore.QObject):
    changed=QtCore.Signal()
    def __init__(self,app):
        super().__init__(app);self.store=QtCore.QSettings('SignalStudio','SignalStudio');self.pending=False;self.busy=False
        self.generation=0
        import json
        try:self.values=AppearanceSettings.from_dict(json.loads(self.store.value('interface/appearance','{}')))
        except (ValueError,TypeError):self.values=AppearanceSettings()
        app.installEventFilter(self)

    def set_values(self,values,persist=True):
        import json
        values.validate();self.values=values;self.generation+=1
        if persist:self.store.setValue('interface/appearance',json.dumps(asdict(values)));self.store.sync()
        self.apply_all();self.changed.emit()

    def eventFilter(self,obj,event):
        if not self.busy and event.type() in (QtCore.QEvent.Show,QtCore.QEvent.Polish) and isinstance(obj,Q.QWidget):
            state=getattr(obj,'_studio_theme_css',None)
            if getattr(obj,'_studio_appearance_generation',-1)==self.generation and state and obj.styleSheet()==state[1]:return False
            if not self.pending:self.pending=True;QtCore.QTimer.singleShot(0,self.apply_all)
        return False

    def apply_palette(self):
        app=Q.QApplication.instance();p=THEMES[self.values.theme];pal=app.palette()
        for role,key in [('Window','window'),('WindowText','text'),('Base','input'),('AlternateBase','surface'),('Text','text'),
                         ('Button','surface'),('ButtonText','text'),('Highlight','accent'),('HighlightedText','window'),('ToolTipBase','surface'),('ToolTipText','text')]:
            pal.setColor(getattr(QtGui.QPalette,role),QtGui.QColor(p[key]))
        pal.setColor(QtGui.QPalette.Disabled,QtGui.QPalette.Text,QtGui.QColor(p['muted']))
        pal.setColor(QtGui.QPalette.HighlightedText,QtGui.QColor('#ffffff'))
        if pal!=app.palette():app.setPalette(pal)
        font=app.font()
        font.setFamily(self.values.font_family or QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.GeneralFont).family())
        font.setPixelSize(self.values.font_px)
        if font!=app.font():app.setFont(font)

    def apply_all(self):
        if self.busy:return
        from .studio_theme import ICON_REGISTRY, icon
        self.pending=False;self.busy=True
        try:
            self.apply_palette()
            for window in Q.QApplication.topLevelWidgets():
                try:objects=[window,*window.findChildren(QtCore.QObject)]
                except RuntimeError:continue
                for obj in objects:
                    if not isValid(obj):continue
                    if isinstance(obj,Q.QWidget):
                        state=getattr(obj,'_studio_theme_css',None);actual=obj.styleSheet()
                        source,previous=state if state else (actual,actual)
                        if actual!=previous:source=actual
                        transformed=stylesheet(source,self.values)
                        fixed_font=obj.property('studio_fixed_font_px')
                        if fixed_font:transformed=re.sub(r'font-size:\s*[\d.]+px',f'font-size:{fixed_font}px',transformed)
                        obj._studio_theme_css=(source,transformed)
                        if actual!=transformed:obj.setStyleSheet(transformed)
                        obj._studio_appearance_generation=self.generation
                    if isinstance(obj,(Q.QAbstractButton,QtGui.QAction)):
                        metadata=ICON_REGISTRY.get(obj.icon().cacheKey())
                        if metadata:
                            old=getattr(obj,'_studio_icon_style',None)
                            style=(self.values.theme,self.values.icon_size,metadata)
                            if old!=style:
                                name,color,size=metadata;obj.setIcon(icon(name,color,self.values.icon_size));obj._studio_icon_style=style
                    if isinstance(obj,(Q.QAbstractButton,Q.QToolBar)) and not obj.iconSize()==QtCore.QSize(self.values.icon_size,self.values.icon_size):
                        obj.setIconSize(QtCore.QSize(self.values.icon_size,self.values.icon_size))
                    if isinstance(obj,Q.QTableWidget):
                        height=max(23,round((obj.property('studio_fixed_font_px') or self.values.font_px)*1.8))
                        if obj.verticalHeader().defaultSectionSize()!=height:obj.verticalHeader().setDefaultSectionSize(height)
        finally:self.busy=False


def install_appearance():
    app=Q.QApplication.instance()
    if not hasattr(app,'studio_appearance'):app.studio_appearance=AppearanceManager(app)
    return app.studio_appearance


def style_figure(figure):
    """Style only the axes/labels/grid. Channel samples, colours and ranges are untouched."""
    manager=current_appearance();settings=manager.values if manager else AppearanceSettings();p=palette(plot=True)
    figure.set_facecolor(p['window'])
    for number,ax in enumerate(figure.axes):
        ax.set_facecolor(p['plot']);ax.tick_params(which='both',colors=p['text'])
        for spine in ax.spines.values():spine.set_edgecolor(p['border'])
        for text in (ax.title,ax.xaxis.label,ax.yaxis.label):text.set_color(p['text'])
        legend=ax.get_legend()
        if legend:
            legend.get_frame().set_facecolor(p['surface']);legend.get_frame().set_edgecolor(p['border'])
            for text in legend.get_texts():text.set_color(p['text'])
        if number:continue
        for artist in list(ax.lines):
            if (artist.get_gid() or '').startswith('ss-grid-cross'):artist.remove()
        for axis in (ax.xaxis,ax.yaxis):
            for which,visible,alpha in [('major',settings.grid_mode in ('full','major'),settings.grid_opacity/100),
                                        ('minor',settings.grid_mode=='full',settings.grid_opacity/330)]:
                if visible:axis.grid(True,which=which,color=p['grid'],alpha=alpha)
                else:axis.grid(False,which=which)
        if settings.grid_mode=='cross':
            for artist in (ax.axvline(0,color=p['grid'],alpha=settings.grid_opacity/100,lw=.8),ax.axhline(0,color=p['grid'],alpha=settings.grid_opacity/100,lw=.8)):
                artist.set_gid('ss-grid-cross')
