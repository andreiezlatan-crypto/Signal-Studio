"""Exact-decimal, disk-backed reading of LeCroy eye grids and three-column CSV.

No resampling, aggregation, zero suppression, amplitude scaling or float cast.
"""
import csv
from decimal import Decimal, InvalidOperation, Inexact, localcontext
from pathlib import Path


def number(text):
    value=str(text).strip().replace('\u2212','-').replace('D','E').replace('d','e')
    try:result=Decimal(value)
    except InvalidOperation:raise ValueError('Valoare numerica invalida: '+value[:80])
    if not result.is_finite() or len(result.as_tuple().digits)>128 or abs(result.adjusted())>1000:
        raise ValueError('Valoare nefinita sau precizie numerica nesuportata: '+value[:80])
    return result


def canonical(value):
    with localcontext() as context:
        context.prec=4096;context.traps[Inexact]=True
        return str(value.normalize()) if value else '0'


def integer(text):
    value=number(text)
    if value!=value.to_integral_value():raise ValueError('Dimensiune sau index neintreg in metadate.')
    return int(value)


def rows(path):
    with Path(path).open('r',encoding='utf-8-sig',newline='') as f:
        sample=f.read(8192);f.seek(0)
        try:delimiter=csv.Sniffer().sniff(sample,delimiters=',;\t|').delimiter
        except csv.Error:delimiter=','
        for row in csv.reader(f,delimiter=delimiter):
            if row and any(cell.strip() for cell in row):yield [c.strip() for c in row]


def inspect(path):
    headers=[];values=[];height=0;width=None;mode=None
    for row in rows(path):
        if mode is None and any('time_per_column' in c.lower() for c in row):mode='lecroy'
        if mode=='lecroy':
            if row[0].startswith('%'):headers.append(row)
            elif headers and len(values)<4:values.append(row)
            elif headers:
                if width is None:width=len(row)
                if len(row)!=width:raise ValueError('Randuri de matrice cu latimi diferite; nu se completeaza date lipsa.')
                height+=1
        elif mode is None:
            names=[c.lower() for c in row]
            if len(names)==3 and names in (["time_s","voltage_v","population"],["time [s]","voltage [v]","population"]):
                return dict(format='table',units=dict(time='s',voltage='V'))
    if mode!='lecroy' or len(values)!=4 or len(values[0])<4 or len(values[2])<4 or len(values[3])<3:
        raise ValueError('Sunt acceptate eye-grid LeCroy cu metadate sau Time_s,Voltage_V,Population. Nu se ghicesc unitatile.')
    dt,t0,dv,v0=[number(v) for v in values[0][:4]]
    nr,ro,nc,co=[integer(v) for v in values[2][:4]]
    totalc,totalr=[integer(v) for v in values[3][1:3]]
    if min(nr,nc,totalr,totalc)<1:raise ValueError('Dimensiuni nepozitive in metadate.')
    if (height,width)==(nr,nc):pass
    elif (height,width)==(totalr,totalc):ro=co=0
    else:raise ValueError('Dimensiunea datelor nu corespunde metadatelor; nu se taie sau adauga celule.')
    if min(height,width)<2 or not dt or not dv:raise ValueError('Grila necesita doua axe si pasi nenuli.')
    return dict(format='lecroy',dt=dt,t0=t0,dv=dv,v0=v0,nx=width,ny=height,ro=ro,co=co,
                units=dict(time='s',voltage='V'))


def import_into_database(path,connection):
    info=inspect(path);times=[];volts=[];tindex={};vindex={};count=zero=0;population=Decimal(0)
    def axis_id(value,axis,index):
        if value not in index:index[value]=len(axis);axis.append(value)
        return index[value]
    with localcontext() as context:
        context.prec=4096;context.traps[Inexact]=True
        connection.execute('CREATE TABLE cells(ti INTEGER,vi INTEGER,p TEXT NOT NULL,PRIMARY KEY(ti,vi)) WITHOUT ROWID')
        if info['format']=='lecroy':
            times=[info['t0']+(info['co']+i)*info['dt'] for i in range(info['nx'])]
            volts=[info['v0']+(info['ro']+i)*info['dv'] for i in range(info['ny'])]
            metadata=False;value_rows=0;vi=0
            for row in rows(path):
                if row[0].startswith('%'):metadata=True;continue
                if not metadata:continue
                if value_rows<4:value_rows+=1;continue
                batch=[]
                for ti,token in enumerate(row):
                    value=number(token)
                    if value<0:raise ValueError('Population negativ.')
                    batch.append((ti,vi,canonical(value)));count+=1;zero+=value==0;population+=value
                connection.executemany('INSERT INTO cells VALUES(?,?,?)',batch);vi+=1
        else:
            header=True;batch=[]
            for row in rows(path):
                if header:header=False;continue
                if len(row)!=3:raise ValueError('Fiecare rand trebuie sa aiba exact 3 coloane.')
                t,v,p=map(number,row)
                if p<0:raise ValueError('Population negativ.')
                ti=axis_id(t,times,tindex);vi=axis_id(v,volts,vindex)
                batch.append((ti,vi,canonical(p)));count+=1;zero+=p==0;population+=p
                if len(batch)>=8192:connection.executemany('INSERT INTO cells VALUES(?,?,?)',batch);batch=[]
            if batch:connection.executemany('INSERT INTO cells VALUES(?,?,?)',batch)
        connection.commit()
    if min(len(times),len(volts))<2 or count<=0:raise ValueError('Este necesara o grila eye, nu un waveform cu timpi unici.')
    return dict(info=info,times=times,volts=volts,rows=count,zero_rows=zero,population=canonical(population))
