"""Optional, read-only external test data; never part of application startup."""
from pathlib import Path
import os


def population(capture='WRITE'):
    desktop=Path.home()/'Desktop';root=Path(os.environ['SIGNAL_STUDIO_TEST_DATA']) if os.environ.get('SIGNAL_STUDIO_TEST_DATA') else None
    candidates=[]
    if root:candidates.append(root/f'{capture}_eye_population.csv')
    if capture=='WRITE':candidates.extend([desktop/'test '/ 'WRITE_eye_population.csv',desktop/'eroare parametrii masuratori/giovi/werite/write pop/WRITE_eye_population.csv'])
    else:candidates.append(desktop/'eroare parametrii masuratori/giovi/READ1_eye_population.csv')
    for folder in desktop.glob('Lecroy & Ansys*'):
        for relative in [f'Ansys/DDR/Dupa popularizare/{capture.title()}/{capture}_eye_population.csv',f'Ansys/Dupa popularizare/{capture.title()}/{capture}_eye_population.csv']:candidates.append(folder/relative)
    for path in candidates:
        if path.is_file():return path
    raise FileNotFoundError('Optional test data absent: '+capture+' Population; set SIGNAL_STUDIO_TEST_DATA.')


def waveform(capture='WRITE'):
    pop=population(capture)
    from signalstudio.population_metadata import read_metadata
    meta=read_metadata(pop)
    if meta and Path(meta.get('source','')).is_file():return Path(meta['source'])
    for parent in [pop.parent,*list(pop.parents)[:4]]:
        for relative in [f'{capture}.csv',f'Original/{capture}.csv',f'Ansys/DDR/Original/{capture}.csv']:
            path=parent/relative
            if path.is_file():return path
    raise FileNotFoundError('Optional original waveform absent: '+capture)
