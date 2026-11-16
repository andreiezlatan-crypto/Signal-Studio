import os
for _name in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ.setdefault(_name,"2")
from .runtime_diagnostics import start,mark
start()
from .signal_studio import main
mark('analysis imports complete')

if __name__ == "__main__":
    raise SystemExit(main())
