# -*- coding: utf-8 -*-
"""Dependency-free AEDT 2026 import, compatible with IronPython 2.7."""
import hashlib
import io
import json
import os
import traceback


def file_digest(path):
    value=hashlib.sha256()
    with open(path,'rb') as f:
        while True:
            block=f.read(1048576)
            if not block:break
            value.update(block)
    return value.hexdigest()


def validate_bundle(folder,mode):
    with io.open(os.path.join(folder,'manifest.json'),'r',encoding='utf-8') as f:manifest=json.load(f)
    if manifest.get('schema')!='ansys-eye-lossless-v1':raise ValueError('Manifest necunoscut.')
    if mode not in ('link','copy','first_block'):raise ValueError('Mod necunoscut.')
    if manifest['checked_cells']!=manifest['rows'] or manifest['master_sha256']!=manifest['block_reassembly_sha256']:
        raise ValueError('Verificarea fara pierderi nu este completa.')
    info=manifest['blocks'][0] if mode=='first_block' else dict(file=manifest['master_file'],sha256=manifest['master_sha256'],rows=manifest['rows'])
    relative=info['file'].replace('\\','/')
    if relative.startswith('/') or '..' in relative.split('/') or ':' in relative:raise ValueError('Cale de date invalida.')
    path=os.path.join(folder,*relative.split('/'))
    if file_digest(path)!=info['sha256']:raise ValueError('Fisierul a fost modificat dupa verificare.')
    return path,manifest,info['rows']


def run(desktop,folder,mode='link'):
    log_path=os.path.join(folder,'IMPORT_LOG_'+mode+'.txt')
    def log(message):
        if not isinstance(message,type(u'')):message=message.decode('utf-8','replace')
        with io.open(log_path,'a',encoding='utf-8') as f:f.write(message+u'\n')
    log(u'--- Pornire %s ---'%mode)
    try:
        path,manifest,count=validate_bundle(folder,mode)
        log(u'Fisier verificat: %s; %s randuri. Nicio reducere de celule.'%(path,count))
        project=desktop.NewProject()
        design_name='TestDoarUnBloc' if mode=='first_block' else 'EyeIntegralFaraPierderi'
        project.InsertDesign('Circuit Design',design_name,'NexximLNA','')
        design=project.SetActiveDesign(design_name)
        link=mode=='link'
        log(u'Proiect separat creat. Incepe ImportData; Link=%s; Sweep=2; Cols=3; Real=3.'%link)
        design.ImportData(['NAME:DataFormat','DataTableFormat:=',[
            'HeaderRows:=',1,'RowsToRead:=',-1,'ColumnSep:=',1,
            'DataType:=','real','Sweep:=',2,'Cols:=',3,'Real:=',3]],path,link)
        log(u'ImportData a revenit. Pentru Link, citirea efectiva poate avea loc abia la postprocesare.')
        note='TEST PARTIAL: doar primul bloc, nu intregul eye.' if mode=='first_block' else 'Tabel integral; nicio celula eliminata.'
        desktop.AddMessage('','',0,note+' Vezi Analysis si GHID_IMPORT.txt. Salveaza proiectul daca importul este corect.')
        return project
    except Exception:
        log(traceback.format_exc());raise
