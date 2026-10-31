"""Select native population bins by directional support, without density blur.

This is a visual selection, NOT identification of true bits versus noise. It
never changes a retained population, adds occupied bins, or connects trajectories.
"""
import numpy as np
from scipy.ndimage import gaussian_filter1d


def directional_support(raw):
    rows,cols=raw.shape
    # Slopes are native-bin offsets, independent of total window width.
    # Cropping columns must not rescale the detector or change its angles.
    slopes=sorted({0,*[max(-64,min(64,sign*s))
                      for s in (1,2,4,8,12,16,24,32,48,64) for sign in (-1,1)]})
    margin=2*max(abs(s) for s in slopes)
    padded=np.pad(raw,((margin,margin),(2,2)),mode='constant')
    support=np.zeros_like(raw)
    directions=[(s,1) for s in slopes]+[(1,0)]
    for dy_step,dx_step in directions:
        total=np.zeros_like(raw);low=np.full_like(raw,np.inf);high=np.zeros_like(raw)
        for k in (-2,-1,0,1,2):
            part=padded[margin+k*dy_step:margin+k*dy_step+rows,2+k*dx_step:2+k*dx_step+cols]
            total+=part;np.minimum(low,part,out=low);np.maximum(high,part,out=high)
        # Trim both extremes: one bright isolated pixel must not create support.
        np.maximum(support,(total-low-high)/3,out=support)
    return support


def selective_traces(raw,strength,background):
    if strength<=0 or background<=0:return raw.copy()
    support=directional_support(raw)
    floor=np.zeros(raw.shape[1],dtype=np.float32)
    for i,(counts,column) in enumerate(zip(raw.T,support.T)):
        active=column[counts>0]
        if active.size:floor[i]=np.percentile(active,background)
    floor=gaussian_filter1d(floor,1.,mode='nearest')*(1+.10*strength/100)
    # A flat/nonseparable distribution is not an eye: do not invent a hole.
    ceiling=np.max(support,axis=0)
    floor=np.where(ceiling<=floor*(1+1e-6),0,floor)
    keep=(support>=floor[None,:]) & (support>0) & (raw>0)
    return np.where(keep,raw,0).astype(np.float32,copy=False)
