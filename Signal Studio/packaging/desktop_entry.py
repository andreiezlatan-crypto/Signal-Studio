"""Entry point for native, self-contained desktop builds."""
import json
import multiprocessing
import os
from pathlib import Path
import sys

for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ.setdefault(name,'2')

if __name__=='__main__':
    multiprocessing.freeze_support()
    from signalstudio.signal_studio import main
    smoke='--self-test' in sys.argv
    result=main(smoke_test=smoke)
    if smoke and '--result' in sys.argv:
        from signalstudio.paths import DOCS_DIR,ASSETS_DIR
        from signalstudio.version import __version__
        from signalstudio.release_history import history
        import importlib.metadata
        payload=dict(version=__version__,history=len(history()),
            docs=(DOCS_DIR/'CHANGELOG.md').is_file(),languages=(ASSETS_DIR/'languages/en.json').is_file(),
            icons=all((ASSETS_DIR/'icons'/name).is_file() for name in ('signalstudio.png','signalstudio.ico','signalstudio.icns')),
            dependencies={name:importlib.metadata.version(name) for name in ('numpy','scipy','matplotlib','pillow','PySide6')})
        Path(sys.argv[sys.argv.index('--result')+1]).write_text(json.dumps(payload,indent=2),encoding='utf-8')
        assert payload['docs'] and payload['languages'] and payload['icons'] and payload['history']>0
    raise SystemExit(result)
