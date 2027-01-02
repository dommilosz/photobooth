#!/bin/bash
# Starts the booth full screen and without a desktop. Used by the systemd service.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-eglfs}"
export QT_QPA_EGLFS_HIDECURSOR=1
export QT_QPA_FB_HIDECURSOR=1
export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
# Written to the journal at once, not when a buffer is full.
export PYTHONUNBUFFERED=1
# Photos are big blocks of memory that come and go. With these limits they are given back
# at once, and the booth stays below 350 MB after any number of sessions.
export MALLOC_ARENA_MAX=2
export MALLOC_MMAP_THRESHOLD_=1048576
export MALLOC_TRIM_THRESHOLD_=16777216
cd "$ROOT" || exit 1
exec python3 -m photobooth.main "$@"
