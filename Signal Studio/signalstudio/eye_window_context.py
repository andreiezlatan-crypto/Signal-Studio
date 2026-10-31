"""Verified parent histogram supplies filter neighbourhood outside a crop.

Only rendering uses this context. The cropped population and its measurements
remain native. Cache holds one bounded parent grid, not full waveform arrays.
"""
from functools import lru_cache
from pathlib import Path
import numpy as np
from .population_metadata import csv_digest


@lru_cache(maxsize=1)
def _parent_grid(path,digest,mtime,size):
    if csv_digest(Path(path))!=digest:return None
    from .analysis_core import load_signal
    from .eye_comparison import native_grid
    parent=load_signal(path,kind='eye')
    return native_grid(parent)


def verified_context(signal,grid):
    record=signal.initial_view.get('window_parent')
    if not isinstance(record,dict):return None
    try:
        path=Path(record['path']).resolve()
        if path==Path(signal.path).resolve():return None
        stat=path.stat()
        parent=_parent_grid(str(path),record['sha256'],stat.st_mtime_ns,stat.st_size)
        if parent is None or parent['hist'].shape[0]!=grid['hist'].shape[0]:return None
        if not np.allclose(parent['ye'],grid['ye'],rtol=1e-10,atol=1e-15):return None
        x=(grid['xe'][:-1]+grid['xe'][1:])/2-float(record['translation_s'])
        px=(parent['xe'][:-1]+parent['xe'][1:])/2;step=float(px[1]-px[0])
        indices=np.rint((x-px[0])/step).astype(int)
        if indices[0]<0 or indices[-1]>=len(px) or not np.all(np.diff(indices)==1):return None
        if not np.allclose(x,px[indices],rtol=0,atol=abs(step)*1e-6+1e-24):return None
        start,stop=int(indices[0]),int(indices[-1]+1)
        # A matching filename/digest alone is insufficient: verify actual bins.
        if not np.array_equal(parent['hist'][:,start:stop],grid['hist']):return None
        return parent['hist'],slice(start,stop)
    except (OSError,ValueError,KeyError,TypeError,IndexError):return None
