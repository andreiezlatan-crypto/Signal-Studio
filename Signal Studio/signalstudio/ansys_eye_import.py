"""Recognize chronological AEYEPROBE exports without treating voltage as density."""
import csv
import math
from pathlib import Path
import numpy as np
from .convert_eye_csv_for_ansys import open_text, detect_delimiter, _kind, _column, _scale, TIME_UNITS, VOLT_UNITS


def ansys_header(path,delimiter="auto"):
    path=Path(path);sep=detect_delimiter(path) if delimiter=="auto" else delimiter
    with open_text(path) as f:
        reader=csv.reader(f,delimiter=sep)
        for _,row in zip(range(40),reader):
            if row and any("aeyeprobe(" in h.casefold() for h in row) and "time" in [_kind(h) for h in row]:
                return sep,reader.line_num,[h.strip() for h in row]
    return None


def load_ansys_columns(path,options):
    """Bounded header inspection + numeric loader; no millions of Python string rows."""
    if options.get("input_format","auto") not in ("auto","table"):return None
    if options.get("population_column") not in (None,"","none"):return None
    header=ansys_header(path,options.get("delimiter","auto"))
    if header is None:return None
    sep,line,headers=header
    if sep!="," or options.get("decimal","auto") not in ("auto","."):return None
    if any(_kind(h)=="population" for h in headers):return None
    selected=[]
    for field,kind in (("time_column","time"),("voltage_column","voltage")):
        explicit=_column(options.get(field),headers,kind)
        if explicit is not None:selected.append(explicit);continue
        candidates=[i for i,h in enumerate(headers) if _kind(h)==kind or kind=="voltage" and "aeyeprobe(" in h.casefold()]
        if len(candidates)!=1:raise ValueError("Mai multe canale Ansys: selecteaza explicit coloana de tensiune.")
        selected.append(candidates[0])
    ti,vi=selected
    if ti==vi or min(ti,vi)<0 or max(ti,vi)>=len(headers):raise ValueError("Coloanele timp/tensiune trebuie sa existe si sa fie distincte.")
    scales=[]
    for name,col,units,scale_name in (("time_unit",ti,TIME_UNITS,"time_scale"),("volt_unit",vi,VOLT_UNITS,"volt_scale")):
        unit=options.get(name,"auto");multiplier=options.get(scale_name,1.)
        if unit not in ("auto",*units) or not math.isfinite(multiplier) or multiplier<=0:raise ValueError("Unitati sau multiplicatori invalizi.")
        scales.append(_scale(unit,headers[col],units,multiplier))
    with open_text(Path(path)) as f:
        values=np.loadtxt(f,delimiter=sep,skiprows=line,usecols=(ti,vi),ndmin=2,quotechar='"')
    if not values.size or not np.isfinite(values).all():raise ValueError("Export Ansys gol sau cu valori nefinite.")
    values[:,0]*=scales[0];values[:,1]*=scales[1]
    return values[:,0],values[:,1]
