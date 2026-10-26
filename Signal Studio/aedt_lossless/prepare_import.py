"""Prepare and verify all eye cells, without reducing any input information."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
from .lossless_grid import import_into_database,number,canonical

ROOT=Path(__file__).resolve().parent


def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()


def runner(mode):
    return '''# -*- coding: utf-8 -*-
# Ansys Electronics Desktop 2026: Tools > Run Script.
import os
import sys
import __main__
folder = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, folder)
desktop = globals().get('oDesktop', getattr(__main__, 'oDesktop', None))
if desktop is None:
    import ScriptEnv
    ScriptEnv.Initialize('Ansoft.ElectronicsDesktop')
    desktop = globals().get('oDesktop', getattr(__main__, 'oDesktop', None))
if desktop is None:
    raise RuntimeError('Ruleaza scriptul din Ansys: Tools > Run Script.')
from aedt_native import run
run(desktop, folder, %r)
'''%mode


def verify_table(path,db,source):
    """Independent readback: compare every coordinate and population, not just sums."""
    ti={v:i for i,v in enumerate(source['times'])};vi={v:i for i,v in enumerate(source['volts'])}
    db.execute('CREATE TABLE checked(ti INTEGER,vi INTEGER,p TEXT NOT NULL,PRIMARY KEY(ti,vi)) WITHOUT ROWID')
    count=0;batch=[]
    with Path(path).open(encoding='utf-8',newline='') as f:
        reader=csv.reader(f,delimiter='\t')
        if next(reader)!=['Time_s','Voltage_V','Population']:raise ValueError('Antet invalid la verificare.')
        for row in reader:
            if len(row)!=3:raise ValueError('Rand exportat invalid.')
            t,v,p=map(number,row)
            if t not in ti or v not in vi:raise ValueError('Coordonata modificata in export.')
            batch.append((ti[t],vi[v],canonical(p)));count+=1
            if len(batch)>=8192:db.executemany('INSERT INTO checked VALUES(?,?,?)',batch);batch=[]
    if batch:db.executemany('INSERT INTO checked VALUES(?,?,?)',batch)
    missing=db.execute('SELECT count(*) FROM cells c LEFT JOIN checked q USING(ti,vi) WHERE q.p IS NULL OR c.p!=q.p').fetchone()[0]
    if missing or count!=source['rows']:raise ValueError('Verificarea celula cu celula a esuat.')
    db.execute('DROP TABLE checked');db.commit()
    return count


def prepare_bundle(source,destination,block_columns=16,progress=print):
    source=Path(source).resolve();destination=Path(destination).resolve()
    if destination.exists():raise ValueError('Folderul rezultat exista deja. Alege un nume nou; nu se suprascriu date.')
    if type(block_columns) is not int or block_columns<1:raise ValueError('Numarul de coloane per bloc trebuie sa fie pozitiv.')
    destination.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix='.lossless_',dir=destination.parent));db=None
    try:
        initial_hash=digest(source)
        progress('Se citesc toate celulele, cu aritmetica zecimala exacta...')
        db=sqlite3.connect(str(stage/'.verification.sqlite'))
        data=import_into_database(source,db)
        axes_x=sorted(enumerate(data['times']),key=lambda pair:pair[1]);axes_y=sorted(enumerate(data['volts']),key=lambda pair:pair[1])
        ytexts={i:canonical(v) for i,v in axes_y};yorder={i:n for n,(i,v) in enumerate(axes_y)}
        blocks_dir=stage/'blocuri';blocks_dir.mkdir();blocks=[];part=None;part_stream=None
        master=stage/'eye_integral.tab'
        progress('Se scrie tabelul integral, ordonat timp -> tensiune; inclusiv toate zerourile...')
        with master.open('w',encoding='utf-8',newline='') as f:
            writer=csv.writer(f,delimiter='\t',lineterminator='\n');writer.writerow(('Time_s','Voltage_V','Population'))
            try:
                for ordinal,(ti,t) in enumerate(axes_x):
                    if ordinal%block_columns==0:
                        if part_stream is not None:part_stream.close()
                        part=blocks_dir/('bloc_%04d.tab'%(len(blocks)+1))
                        part_stream=part.open('w',encoding='utf-8',newline='')
                        part_writer=csv.writer(part_stream,delimiter='\t',lineterminator='\n');part_writer.writerow(('Time_s','Voltage_V','Population'))
                        blocks.append(dict(file='blocuri/'+part.name,rows=0,time_min_s=canonical(t)))
                    cells=list(db.execute('SELECT vi,p FROM cells WHERE ti=?',(ti,)))
                    cells.sort(key=lambda pair:yorder[pair[0]])
                    for vi,p in cells:
                        row=(canonical(t),ytexts[vi],p);writer.writerow(row);part_writer.writerow(row);blocks[-1]['rows']+=1
                    blocks[-1]['time_max_s']=canonical(t)
            finally:
                if part_stream is not None:part_stream.close()
        progress('Se verifica fiecare celula exportata fata de sursa...')
        checked=verify_table(master,db,data)
        # Independent block concatenation must match the master byte for byte.
        joined=hashlib.sha256();joined.update(b'Time_s\tVoltage_V\tPopulation\n')
        for part in blocks:
            path=stage/part['file'];part['sha256']=digest(path)
            with path.open('rb') as f:
                f.readline()
                for raw in f:joined.update(raw)
        if joined.hexdigest()!=digest(master):raise ValueError('Blocurile nu reconstruiesc exact tabelul integral.')
        shutil.copy2(source,stage/('sursa_originala'+source.suffix))
        if digest(source)!=initial_hash or digest(stage/('sursa_originala'+source.suffix))!=initial_hash:
            raise ValueError('Sursa a fost modificata in timpul conversiei.')
        manifest=dict(schema='ansys-eye-lossless-v1',source_name=source.name,source_sha256=initial_hash,
            source_copy='sursa_originala'+source.suffix,rows=data['rows'],zero_rows=data['zero_rows'],nx=len(axes_x),ny=len(axes_y),
            population=data['population'],master_file=master.name,master_sha256=digest(master),
            blocks=blocks,checked_cells=checked,block_reassembly_sha256=joined.hexdigest(),
            zero_suppression=False,aggregation=False,resampling=False,normalization=False,
            numeric_format='exact decimal values; no float conversion',units=dict(time='s',voltage='V'),
            native_aedt_validation='not executed by preparation tool')
        (stage/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        for name,mode in (('IMPORTA_INTEGRAL_LINK.py','link'),('IMPORTA_INTEGRAL_COPY.py','copy'),('TEST_DOAR_PRIMUL_BLOC.py','first_block')):
            (stage/name).write_text(runner(mode),encoding='utf-8')
        for name in ('aedt_native.py','GHID_IMPORT.txt'):shutil.copy2(ROOT/name,stage/name)
        (stage/'VERIFICARE_FARA_PIERDERI.txt').write_text(
            'Celule originale: %s\nCelule verificate individual: %s\nCelule zero pastrate: %s\nSuma Population: %s\n'
            'Grila: %s x %s\nSHA-256 integral: %s\nSHA-256 blocuri reunite: %s\n'
            'Sursa originala este inclusa byte cu byte. Nicio agregare, rotunjire, normalizare sau eliminare de celule.\n'
            'Importul efectiv in AEDT 2026 trebuie verificat pe Windows.\n'%
            (data['rows'],checked,data['zero_rows'],data['population'],len(axes_x),len(axes_y),manifest['master_sha256'],joined.hexdigest()),encoding='utf-8')
        db.close();db=None;(stage/'.verification.sqlite').unlink()
        os.rename(stage,destination);progress('Gata: '+str(destination));return manifest
    finally:
        if db is not None:db.close()
        if stage.exists():shutil.rmtree(stage)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('destination',type=Path)
    parser.add_argument('--block-columns',type=int,default=16);args=parser.parse_args()
    try:prepare_bundle(args.source,args.destination,args.block_columns)
    except (ValueError,OSError,sqlite3.Error,ArithmeticError) as exc:parser.exit(1,str(exc)+'\n')


if __name__=='__main__':main()
