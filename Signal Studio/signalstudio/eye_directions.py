"""Locate real descending sample pairs near measured falling transitions.

This is an optional display selection. It never aligns transitions to each
other and cannot recover chronological order from a population histogram.
"""
import numpy as np


DIRECTION_MODES=("Toate tranzitiile","Doar 1→0","Doar 0→1")


def transition_segments(t,v,ui,direction="falling"):
    if direction not in ("falling","rising"):raise ValueError("Directie de tranzitie necunoscuta.")
    t=np.asarray(t);v=np.asarray(v)
    if len(t)<3 or len(t)!=len(v) or ui<=0 or not np.isfinite(ui):
        raise ValueError('Waveform/UI insuficiente pentru identificarea tranzitiilor.')
    if not np.isfinite(t).all() or not np.isfinite(v).all() or np.any(np.diff(t)<=0):
        raise ValueError('Tranzitiile necesita timpi cronologici si valori finite.')
    low,high=np.percentile(v,[5,95]);level=float((low+high)/2)
    rising=(v[:-1]<level)&(v[1:]>=level)
    falling=(v[:-1]>level)&(v[1:]<=level)
    idx=np.flatnonzero(rising|falling)
    if not len(idx):return np.zeros(len(t)-1,bool),dict(falling_edges=0,rising_edges=0,threshold_v=level,selected_pairs=0)
    edges=t[idx]+(level-v[idx])*(t[idx+1]-t[idx])/(v[idx+1]-v[idx])
    middle=t[:-1]+np.diff(t)/2
    insertion=np.searchsorted(edges,middle)
    left=np.clip(insertion-1,0,len(edges)-1);right=np.clip(insertion,0,len(edges)-1)
    nearest=np.where(abs(middle-edges[left])<=abs(middle-edges[right]),left,right)
    # Keep only actual downward pairs in the transition body; stable levels and
    # the opposite slope remain visible in the unmodified full-density layer.
    inside=(np.maximum(v[:-1],v[1:])>=low+.1*(high-low))&(np.minimum(v[:-1],v[1:])<=high-.1*(high-low))
    wanted=falling if direction=='falling' else rising
    slope=(v[1:]<v[:-1]) if direction=='falling' else (v[1:]>v[:-1])
    mask=wanted[idx[nearest]]&(abs(middle-edges[nearest])<=.45*ui)&slope&inside
    return mask,dict(falling_edges=int(falling.sum()),rising_edges=int(rising.sum()),threshold_v=level,selected_pairs=int(mask.sum()))


def falling_segments(t,v,ui):
    return transition_segments(t,v,ui,'falling')
