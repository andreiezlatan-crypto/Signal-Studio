#!/bin/sh
# One entry point: reuse a compatible Python, or install a private runtime.
studio_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit 1
cd -- "$studio_root" || exit 1
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
# Do not inherit Python paths from Ansys or another virtual environment.
unset PYTHONHOME PYTHONPATH
studio_python=''
if [ "${SIGNAL_STUDIO_MANAGED_PYTHON:-0}" != 1 ]; then
for studio_candidate in "$studio_root/.venv/bin/python" python3.13 python3.12 python3.14 python3; do
    studio_candidate_path=$(command -v "$studio_candidate" 2>/dev/null) || continue
    if [ "$studio_candidate_path" = /usr/bin/python3 ] && [ -x /usr/bin/xcode-select ] && ! /usr/bin/xcode-select -p >/dev/null 2>&1; then continue; fi
    if "$studio_candidate" -c 'import sys; assert (3,12)<=sys.version_info[:2]<(3,15) and sys.maxsize>2**32' >/dev/null 2>&1; then
        studio_python=$studio_candidate
        break
    fi
done
fi
if [ -z "$studio_python" ]; then
    echo 'Preparing private Python 3.13 (no administrator rights required)...'
    export UV_UNMANAGED_INSTALL="$studio_root/runtime/bootstrap/bin"
    export UV_PYTHON_INSTALL_DIR="$studio_root/runtime/python"
    export UV_PYTHON_INSTALL_BIN=false UV_NO_MODIFY_PATH=1
    export UV_CACHE_DIR="$studio_root/runtime/cache/uv"
    mkdir -p "$studio_root/runtime/bootstrap" || exit 1
    studio_uv="$UV_UNMANAGED_INSTALL/uv"
    if [ ! -x "$studio_uv" ]; then
        curl --fail --location --retry 2 --output "$studio_root/runtime/bootstrap/install_uv.sh" https://astral.sh/uv/install.sh || exit 1
        sh "$studio_root/runtime/bootstrap/install_uv.sh" || exit 1
    fi
    "$studio_uv" python install 3.13 || exit 1
    studio_python=$("$studio_uv" python find --managed-python --system 3.13) || exit 1
fi
"$studio_python" "$studio_root/scripts/start.py" "$@"
studio_result=$?
if [ "$studio_result" -ne 0 ]; then
    echo 'Startup failed. See runtime/logs/startup.log and docs/INSTALL.md.'
    if [ -t 0 ]; then printf 'Press Enter to close.'; read -r studio_close; fi
fi
exit "$studio_result"
