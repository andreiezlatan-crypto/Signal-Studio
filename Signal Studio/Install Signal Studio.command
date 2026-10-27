#!/bin/sh
cd -- "$(dirname -- "$0")" || exit 1
echo 'Signal Studio - dependency installer'
studio_setup_python=''
for studio_candidate in python3.13 python3.12 python3.14 python3; do
    if command -v "$studio_candidate" >/dev/null 2>&1 && "$studio_candidate" -c 'import sys; assert (3,12) <= sys.version_info[:2] < (3,15) and sys.maxsize > 2**32' >/dev/null 2>&1; then
        studio_setup_python="$studio_candidate"
        break
    fi
done
if [ -z "$studio_setup_python" ]; then
    echo 'Install Python 3.13 64-bit from https://www.python.org/downloads/ and run this installer again.'
    read -r studio_close
    exit 1
fi
"$studio_setup_python" scripts/setup_env.py
studio_setup_result=$?
echo 'Press Enter to close.'
read -r studio_close
exit "$studio_setup_result"
