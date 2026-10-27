import os
for _name in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ.setdefault(_name,"2")
from .signal_studio import main

if __name__ == "__main__":
    raise SystemExit(main())
