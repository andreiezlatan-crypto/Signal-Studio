"""Finite chronological display persistence; analysis always retains its source.

The interval is determined by duration/position, never by searching for the
widest eye. All transition directions and original clock phases are retained.
"""
import numpy as np


def persistence_segments(times,duration_ns,position_percent=50.):
    times=np.asarray(times)
    if len(times)<3 or not np.isfinite(times).all() or np.any(np.diff(times)<=0):raise ValueError('Persistenta necesita timpi cronologici.')
    if not np.isfinite(duration_ns) or duration_ns<0 or not np.isfinite(position_percent) or not 0<=position_percent<=100:
        raise ValueError('Durata/pozitie persistenta invalida.')
    span=float(times[-1]-times[0]);width=min(duration_ns*1e-9,span)
    applied=duration_ns>0 and width<span
    start=float(times[0]+(span-width)*position_percent/100) if applied else float(times[0])
    stop=start+width if applied else float(times[-1])
    mask=(times[:-1]>=start)&(times[1:]<=stop)
    if mask.sum()<2:raise ValueError('Interval de persistenta prea scurt. Mareste durata sau foloseste 0 pentru toata captura.')
    indices=np.flatnonzero(mask)
    actual_start=float(times[indices[0]]);actual_stop=float(times[indices[-1]+1])
    return mask,dict(applied=bool(applied),configured_ns=float(duration_ns),position_percent=float(position_percent),
                     start_s=actual_start,stop_s=actual_stop,actual_window_ns=(actual_stop-actual_start)*1e9,
                     source_span_ns=span*1e9,selected_pairs=int(mask.sum()),
                     scope='Display interval only; both transition directions; measurements use full original source')
