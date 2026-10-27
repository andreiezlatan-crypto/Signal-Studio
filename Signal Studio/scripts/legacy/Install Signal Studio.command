#!/bin/sh
studio_root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd) || exit 1
exec sh "$studio_root/Start Signal Studio.command" --setup-only "$@"
