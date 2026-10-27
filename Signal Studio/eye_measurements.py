"""Stable keys and canonical AEDT names/order for NRZ eye comparisons."""
EYE_FIELDS=(
 ('eye_level_zero_v','EyeLevelZero'),('eye_level_one_v','EyeLevelOne'),
 ('eye_amplitude_v','EyeAmplitude'),('eye_height_3sigma_v','EyeHeight'),
 ('eye_q_factor','EyeSignalToNoise'),('eye_opening_factor','EyeOpeningFactor'),
 ('eye_width_3sigma_s','EyeWidth'),('eye_hist_jitter_pp_s','EyeJitterP2P'),
 ('eye_hist_jitter_rms_s','EyeJitterRMS'),('eye_rise_20_80_s','EyeRiseTime'),
 ('eye_fall_80_20_s','EyeFallTime'),('eye_width_observed_s','MinEyeWidth'),
 ('eye_height_observed_v','MinEyeHeight'))
EYE_KEYS=tuple(key for key,_ in EYE_FIELDS)
EYE_LABELS=dict(EYE_FIELDS)


def ordered_metric_keys(metrics,eye_mode=False):
    if not eye_mode:return list(metrics)
    return [key for key in EYE_KEYS if key in metrics]+[key for key in metrics if key not in EYE_KEYS]


def format_eye_value(key,value,time_unit='ns',voltage_unit='V'):
    """Use explicit axis units so Ansys rows are directly comparable."""
    if key not in EYE_KEYS:return None
    import math
    import numbers
    if not isinstance(value,numbers.Real) or not math.isfinite(value):return 'N/A'
    if key.endswith('_s'):
        scale={'s':1.,'ms':1e-3,'us':1e-6,'ns':1e-9,'ps':1e-12}.get(time_unit)
        if scale is None:scale=1e-9;time_unit='ns'
        return f'{value/scale:.6f} {time_unit}'
    if key.endswith('_v'):
        scale={'V':1.,'mV':1e-3}.get(voltage_unit)
        if scale is None:scale=1.;voltage_unit='V'
        return f'{value/scale:.6f} {voltage_unit}'
    return f'{value:.6f}'
