"""Retain full-source density exposure when viewing an exact crop."""
import numpy as np


def population_reference(grid,positive):
    table=grid.get('source_exposure') if grid is not None else None
    if table is None:return float(positive.min()),float(positive.max()),lambda q:float(np.percentile(positive,q))
    return float(table[0]),float(table[-1]),lambda q:float(table[int(round(q*100))])
