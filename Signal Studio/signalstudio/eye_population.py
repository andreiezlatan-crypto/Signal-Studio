"""Build observed sample-count eye grids from chronological voltage samples."""
from pathlib import Path
import csv
import math
import os
import tempfile
import re
from decimal import Decimal, InvalidOperation
import numpy as np
from .analysis_core import load_signal, crossings, _all_units
from .population_metadata import save_metadata, csv_digest
from .eye_trace_display import build_trace_display, save_trace_display


def parse_ui_duration(text,default_unit="s"):
    units={"s":Decimal("1e12"),"ms":Decimal("1e9"),"us":Decimal("1e6"),"ns":Decimal("1e3"),"ps":Decimal(1),"fs":Decimal("1e-3")}
    value=str(text).strip().replace("µ","u").replace("μ","u").replace(",",".")
    match=re.fullmatch(r"([+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*(s|ms|us|ns|ps|fs)?",value)
    if not match or default_unit not in units:raise ValueError("Scrie o durata pozitiva, de exemplu 2.5e-9 s, 2.5 ns sau 2500 ps.")
    try:result=Decimal(match[1])*units[match[2] or default_unit]
    except InvalidOperation:raise ValueError("Durata UI invalida.")
    if not result.is_finite() or not Decimal("1e-9")<=result<=Decimal("1e12"):raise ValueError("UI trebuie sa fie intre 1e-9 si 1e12 ps.")
    return float(result)


def estimate_eye_origin(data,start,ui):
    """Locate a concentrated transition phase; never estimate or change the UI."""
    low,high=np.percentile(data.v[start:],[5,95]);threshold=float((low+high)/2)
    vector=0j;count=0
    for offset in range(start,len(data.t)-1,250000):
        edges=crossings(data.t[offset:offset+250001],data.v[offset:offset+250001],threshold,"both")
        vector+=np.exp(2j*np.pi*np.remainder(edges,ui)/ui).sum();count+=len(edges)
    concentration=float(abs(vector)/count) if count else 0.
    if count<8 or concentration<.7:return None,count,concentration
    origin=float((np.angle(vector)%(2*np.pi))*ui/(2*np.pi))
    return origin,count,concentration


def create_population(source,destination,*,ui_ps,bins_x=256,bins_y=256,origin_ps=0.,
                      discard_initial_ns=0.,include_empty=True,respect_sampling=True,options=None,progress=None,
                      window_uis=1,auto_center=False,axis_mode="from_zero"):
    source=Path(source).resolve();destination=Path(destination).resolve()
    if source==destination or destination.exists() and os.path.samefile(source,destination):
        raise ValueError("Destinatia trebuie sa fie diferita de sursa.")
    for value,label in ((ui_ps,"UI"),(origin_ps,"Origine faza"),(discard_initial_ns,"Durata ignorata")):
        if not math.isfinite(value):raise ValueError(f"{label}: valoare nefinita.")
    if ui_ps<=0:raise ValueError("Introdu UI-ul din Ansys, in ps.")
    if type(window_uis) is not int or window_uis not in (1,2):raise ValueError("Fereastra eye trebuie sa fie 1 UI sau 2 UI.")
    if axis_mode not in ("central","from_zero"):raise ValueError("Aranjament temporal necunoscut.")
    if discard_initial_ns<0:raise ValueError("Durata initiala ignorata trebuie sa fie pozitiva sau zero.")
    if any(not isinstance(n,int) or not 2<=n<=2048 for n in (bins_x,bins_y)):
        raise ValueError("Rezolutia grilei trebuie sa fie intre 2 si 2048 celule pe axa.")
    def update(message):
        if progress:progress(message)
    update("Se citeste waveform-ul...")
    opts=dict(options or {})
    for key in ("kind","name","eye_ui_ps"):opts.pop(key,None)
    data=load_signal(source,kind="waveform",**opts)
    if not _all_units(data.w):raise ValueError("Aceasta functie necesita waveform cronologic, fara populatii deja agregate.")
    if len(data.t)<2:raise ValueError("Sunt necesare cel putin doua esantioane.")
    ui=ui_ps*1e-12;origin=origin_ps*1e-12
    start=int(np.searchsorted(data.t,data.t[0]+discard_initial_ns*1e-9,side="left"))
    used=len(data.t)-start
    if used<2:raise ValueError("Intervalul ignorat elimina toate esantioanele utile.")
    vmin=float(data.v[start:].min());vmax=float(data.v[start:].max())
    if vmin==vmax:raise ValueError("Semnalul este constant in intervalul ales; nu exista deschidere eye de reconstruit.")
    requested_origin=origin_ps;center_applied=False;center_edges=0;center_concentration=None
    center_note="Origine manuala."
    if auto_center:
        update("Se aliniaza automat fronturile pentru un eye complet...")
        estimated,center_edges,center_concentration=estimate_eye_origin(data,start,ui)
        if estimated is not None:
            origin=estimated;origin_ps=origin*1e12;center_applied=True
            center_note="Fronturi aliniate la marginile UI; deschiderea eye este in centrul fiecarui UI."
        else:center_note="Auto-centrarea nu este sigura: prea putine fronturi sau faze dispersate. S-a folosit originea manuala; verifica UI."
    window=ui*window_uis
    lower=-ui/2 if axis_mode=="central" else 0.
    eye_center=(window-ui)/2 if axis_mode=="central" else ui/2
    transition_x=eye_center-ui/2
    requested_x=bins_x
    if respect_sampling and data.sample_step_s:
        if ui<data.sample_step_s:raise ValueError("UI-ul este mai mic decat pasul de esantionare. Verifica UI si unitatile sursa.")
        bins_x=min(bins_x,max(2,int(round(window/data.sample_step_s))))
    xedges=np.linspace(lower,lower+window,bins_x+1);yedges=np.linspace(vmin,vmax,bins_y+1)
    hist=np.zeros((bins_x,bins_y),dtype=np.int64)
    update(f"Se numara {used:,} esantioane in grila {bins_x} x {bins_y}...")
    # Work in chunks so long captures do not require multiple full phase arrays.
    for offset in range(start,len(data.t),250000):
        times=data.t[offset:offset+250000];volts=data.v[offset:offset+250000]
        cycles=(times-origin+transition_x-lower)/window
        phase=(cycles-np.floor(cycles))*window+lower
        # Make half-open cell assignment stable at floating point boundaries.
        scaled=(phase-lower)/window*bins_x;rounded=np.rint(scaled)
        tolerance=32*np.finfo(float).eps*max(1.,float(np.max(np.abs(cycles))))*bins_x
        stable=np.abs(scaled-rounded)<=tolerance
        phase[stable]=xedges[np.remainder(rounded[stable],bins_x).astype(np.int64)]
        counts,_,_=np.histogram2d(phase,volts,bins=(xedges,yedges))
        hist+=counts.astype(np.int64)
    total=int(hist.sum())
    if total!=used:raise ValueError("Verificarea populatiei a esuat: nu au fost pastrate toate esantioanele.")
    xc=(xedges[:-1]+xedges[1:])/2;yc=(yedges[:-1]+yedges[1:])/2
    update("Se salveaza CSV-ul cu Population...")
    temporary=None;rows=0
    try:
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",newline="",dir=destination.parent,
                                         prefix=".population_",suffix=".tmp",delete=False) as f:
            temporary=Path(f.name);writer=csv.writer(f)
            writer.writerow(("Time_s","Voltage_V","Population"))
            for i,time in enumerate(xc):
                for j,voltage in enumerate(yc):
                    count=int(hist[i,j])
                    if include_empty or count:
                        writer.writerow((format(float(time),".17g"),format(float(voltage),".17g"),count));rows+=1
        os.replace(temporary,destination);temporary=None
    finally:
        if temporary is not None:temporary.unlink(missing_ok=True)
    result=dict(path=str(destination),source=str(source),source_sha256=csv_digest(source),source_options=opts,ui_ps=ui_ps,origin_ps=origin_ps,
                axis_mode=axis_mode,csv_coordinates=axis_mode,time_min_ps=lower*1e12,time_max_ps=(lower+window)*1e12,
                eye_center_ps=eye_center*1e12,
                requested_origin_ps=requested_origin,window_uis=window_uis,window_ps=ui_ps*window_uis,
                auto_center_requested=auto_center,auto_center_applied=center_applied,auto_center_edges=center_edges,
                auto_center_concentration=center_concentration,auto_center_note=center_note,
                discard_initial_ns=discard_initial_ns,source_samples=len(data.t),used_samples=used,
                ignored_samples=start,population_total=total,bins_x_requested=requested_x,bins_x=bins_x,
                bins_y=bins_y,rows=rows,nonzero_cells=int(np.count_nonzero(hist)),
                sample_step_ps=data.sample_step_s*1e12 if data.sample_step_s else None,
                include_empty=include_empty,method="observed_sample_counts",interpolation=False)
    update("Se construiesc trasele fine (numai pentru afisare)...")
    display=build_trace_display(data.t[start:],data.v[start:],ui_ps=ui_ps,window_uis=window_uis,
        origin_ps=origin_ps,time_min_ps=lower*1e12,eye_center_ps=eye_center*1e12)
    result["trace_display"]=save_trace_display(destination,display)
    result["metadata_path"]=save_metadata(destination,result)
    return result
