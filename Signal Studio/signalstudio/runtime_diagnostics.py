"""Lightweight startup timings and local crash traces, before GUI/scientific imports."""
import faulthandler
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import platform
import shutil
import sys
import threading
import time

_started=None
_fatal_file=None
_directory=None
_stages={}
_logger=logging.getLogger('signalstudio.runtime')


def log_directory():
    if os.environ.get('SIGNAL_STUDIO_LOG_DIR'):
        return Path(os.environ['SIGNAL_STUDIO_LOG_DIR']).expanduser()
    if sys.platform=='win32':
        return Path(os.environ.get('LOCALAPPDATA',Path.home()/'AppData/Local'))/'SignalStudio/logs'
    if sys.platform=='darwin':return Path.home()/'Library/Logs/SignalStudio'
    return Path.home()/'.local/state/SignalStudio/logs'


def prepare_environment():
    for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
        os.environ.setdefault(name,'2')
    if 'MPLCONFIGDIR' not in os.environ:
        if sys.platform=='win32':base=Path(os.environ.get('LOCALAPPDATA',Path.home()/'AppData/Local'))/'SignalStudio/cache'
        elif sys.platform=='darwin':base=Path.home()/'Library/Caches/SignalStudio'
        else:base=Path.home()/'.cache/SignalStudio'
        try:
            folder=base/'matplotlib';folder.mkdir(parents=True,exist_ok=True)
            # Reuse an existing font cache when migrating to the application
            # cache. Otherwise the first optimized launch would rescan all fonts.
            legacy=Path.home()/'.matplotlib' if sys.platform in ('win32','darwin') else Path(os.environ.get('XDG_CACHE_HOME',Path.home()/'.cache'))/'matplotlib'
            if legacy!=folder:
                for source in legacy.glob('fontlist-v*.json'):
                    destination=folder/source.name
                    if not destination.exists() and source.is_file() and source.stat().st_size<=8*1024*1024:
                        shutil.copy2(source,destination)
            os.environ['MPLCONFIGDIR']=str(folder)
        except OSError:pass


def start():
    global _started,_fatal_file,_directory
    if _started is not None:return _directory
    _started=time.perf_counter()
    prepare_environment()
    try:
        _directory=log_directory();_directory.mkdir(mode=0o700,parents=True,exist_ok=True)
        handler=RotatingFileHandler(_directory/'startup.log',maxBytes=2*1024*1024,backupCount=2,encoding='utf-8')
        handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
        _logger.setLevel(logging.INFO);_logger.addHandler(handler);_logger.propagate=False
        crash=_directory/'fatal-crash.log'
        if crash.exists() and crash.stat().st_size>2*1024*1024:
            crash.replace(_directory/'fatal-crash.previous.log')
        _fatal_file=crash.open('a',encoding='utf-8')
        faulthandler.enable(file=_fatal_file,all_threads=True)
    except (OSError,RuntimeError):
        # Diagnostics must never prevent the user from opening the application.
        pass
    previous=sys.excepthook
    def unhandled(kind,value,tb):
        _logger.critical('Unhandled Python exception',exc_info=(kind,value,tb))
        previous(kind,value,tb)
    sys.excepthook=unhandled
    thread_previous=threading.excepthook
    def thread_unhandled(args):
        _logger.critical('Unhandled worker exception',exc_info=(args.exc_type,args.exc_value,args.exc_traceback))
        thread_previous(args)
    threading.excepthook=thread_unhandled
    _logger.info('Python entry: version=%s system=%s arch=%s frozen=%s',platform.python_version(),platform.system(),platform.machine(),bool(getattr(sys,'frozen',False)))
    return _directory


def mark(stage):
    if _started is not None:
        elapsed=time.perf_counter()-_started;_stages[stage]=elapsed
        _logger.info('Startup %.3f s: %s',elapsed,stage)


def startup_timings():
    return dict(_stages)


def import_error():
    _logger.exception('Signal import failed')
