#!/bin/sh
cd -- "$(dirname -- "$0")" || exit 1
if [ ! -x '.venv/bin/python' ]; then
    sh './Install Signal Studio.command' || exit 1
fi
exec ".venv/bin/python" "signal_studio.py"
