"""Entry point for native, self-contained desktop builds."""
import json
import multiprocessing
import os
from pathlib import Path
import sys

for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ.setdefault(name,'2')

if __name__=='__main__':
    multiprocessing.freeze_support()
    from signalstudio.runtime_diagnostics import start,mark
    start()
    from signalstudio.signal_studio import main
    mark('analysis imports complete')
    smoke='--self-test' in sys.argv
    result=main(smoke_test=smoke)
    if smoke and '--result' in sys.argv:
        from signalstudio.paths import DOCS_DIR,ASSETS_DIR
        from signalstudio.version import __version__
        from signalstudio.release_history import history
        from signalstudio.runtime_diagnostics import startup_timings
        from signalstudio.clock_recovery import recover_external_clock
        import numpy as np
        clock,_=recover_external_clock(np.arange(32,dtype=float)*1e-9,
            dict(natural_frequency_hz=1.5e6,damping=.707))
        import importlib.metadata
        payload=dict(version=__version__,history=len(history()),
            startup_timings=startup_timings(),
            scientific_check=bool(len(clock)==32 and np.isfinite(clock).all()),
            docs=(DOCS_DIR/'CHANGELOG.md').is_file(),languages=(ASSETS_DIR/'languages/en.json').is_file(),
            icons=all((ASSETS_DIR/'icons'/name).is_file() for name in ('signalstudio.png','signalstudio.ico','signalstudio.icns')),
            dependencies={name:importlib.metadata.version(name) for name in ('numpy','scipy','matplotlib','pillow','PySide6')})
        Path(sys.argv[sys.argv.index('--result')+1]).write_text(json.dumps(payload,indent=2),encoding='utf-8')
        assert payload['docs'] and payload['languages'] and payload['icons'] and payload['scientific_check'] and payload['history']>0
    raise SystemExit(result)
