"""Small, validated presentation snapshot for exact eye-window copies."""
import math
import re
from .eye_tone import BAND_FIELDS

BOOL_FIELDS=('fine_eye','eye_heatmap','eye_cleanup','eye_publication_quality','eye_tone_enabled','eye_tone_preserve')
LIMITS={'eye_persistence_ns':(0.,1e12),'eye_persistence_position':(0.,100.),'eye_tone_floor':(0.,30.),'eye_tone_gamma':(.3,3.),'eye_tone_exposure':(10.,300.),'opacity':(0.,1.),'line_width':(.3,5.),'eye_cleanup_strength':(0.,100.),
        'eye_background':(0.,70.),'eye_resolution':(1,3),'eye_signal_threshold':(.01,.99),'eye_noise_opacity':(0.,1.),'eye_model_band_percent':(.5,12.)}
LIMITS.update({field:(0.,100.) for field in BAND_FIELDS})
FIELDS=(*BOOL_FIELDS,*LIMITS,'color','line_style','eye_cleanup_mode','eye_noise_action','eye_transition_view')


def snapshot(data):
    return {name:getattr(data,name) for name in FIELDS}


def apply(data,settings):
    if not isinstance(settings,dict):return
    from .eye_clarity import CLARITY_MODES
    from .eye_directions import DIRECTION_MODES
    if settings.get("eye_transition_view") in DIRECTION_MODES:data.eye_transition_view=settings["eye_transition_view"]
    for name in BOOL_FIELDS:
        if isinstance(settings.get(name),bool):setattr(data,name,settings[name])
    for name,(lo,hi) in LIMITS.items():
        value=settings.get(name)
        if isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value):
            value=max(lo,min(hi,value));setattr(data,name,int(value) if name=='eye_resolution' else float(value))
    color=settings.get('color')
    if isinstance(color,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',color):data.color=color
    if settings.get('line_style') in ('-','--',':','-.'):data.line_style=settings['line_style']
    if settings.get('eye_cleanup_mode') in CLARITY_MODES:data.eye_cleanup_mode=settings['eye_cleanup_mode']
