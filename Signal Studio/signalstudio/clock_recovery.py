"""External-clock Type-II second-order linearized PLL model.

Closed-loop phase transfer H(s)=(2*zeta*wn*s+wn**2)/(s**2+2*zeta*wn*s+wn**2).
Causal bilinear realization on the external edge-index grid. Initialization uses
only the external median period and its first edge; no C1 timing is consulted.
This is a custom software reference, not an instrument or PCIe compliance model.
"""
import numpy as np

RAW_CLOCK='Fronturi externe (fara PLL)'
PLL_CLOCK='PLL extern ordin II (Type II)'
CLOCK_MODELS=(RAW_CLOCK,PLL_CLOCK)


def recover_external_clock(edges, config=None):
    edges=np.asarray(edges,dtype=float)
    if len(edges)<2 or not np.isfinite(edges).all() or np.any(np.diff(edges)<=0):
        raise ValueError('Clock extern insuficient sau cu timpi neordonati.')
    intervals=np.diff(edges);period=float(np.median(intervals))
    info=dict(source='external clock only',mode=RAW_CLOCK,input_edges=len(edges),
              measured_clock_hz=1/period,recovered_clock_hz=(len(edges)-1)/(edges[-1]-edges[0]),median_period_s=period,
              input_period_jitter_rms_s=float(np.std(intervals)))
    if config is None:return edges,info
    fn=float(config.get('natural_frequency_hz',1.5e6));zeta=float(config.get('damping',.707))
    if not np.isfinite(fn) or fn<=0 or not np.isfinite(zeta) or not .2<=zeta<=5:
        raise ValueError('PLL: frecventa naturala pozitiva si amortizare intre 0,2 si 5.')
    ratio=np.sqrt(1+2*zeta*zeta+np.sqrt((1+2*zeta*zeta)**2+1))
    bandwidth=float(fn*ratio)
    if bandwidth>=.1/period:
        raise ValueError('PLL: banda -3 dB trebuie sa fie sub 10% din frecventa clock-ului extern. Redu fn sau amortizarea.')
    if len(edges)<8 or np.any((intervals<.5*period)|(intervals>1.5*period)):
        raise ValueError('PLL: clock extern cu fronturi lipsa/duble sau captura prea scurta. Verifica pragul si histerezisul; nu se inventeaza cicluri.')
    wn=2*np.pi*fn
    from scipy.signal import cont2discrete,lfilter
    b,a,_=cont2discrete(([2*zeta*wn,wn*wn],[1,2*zeta*wn,wn*wn]),period,method='bilinear')
    # Subtract the linear carrier for numerical precision. Only phase residuals
    # pass through the PLL; raw edge arrays remain untouched.
    relative=edges-edges[0];carrier=np.arange(len(edges),dtype=float)*period
    residual=relative-carrier
    tracked=lfilter(b.ravel(),a,residual)
    recovered=edges[0]+carrier+tracked
    if np.any(np.diff(recovered)<=0):raise ValueError('PLL nu produce o referinta monotona; verifica parametrii.')
    settling=float(8/(zeta*wn))
    info.update(mode=PLL_CLOCK,recovered_clock_hz=float((len(recovered)-1)/(recovered[-1]-recovered[0])),natural_frequency_hz=fn,damping=zeta,
                bandwidth_3db_hz=bandwidth,settling_time_s=settling,
                capture_contains_settling=bool(edges[-1]-edges[0]>settling),
                output_period_jitter_rms_s=float(np.std(np.diff(recovered))),
                scope='Custom linearized PLL, no PCIe/instrument equivalence claimed; settling samples retained')
    return recovered,info
