#!/usr/bin/env bash
set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

if [ -d "$SCRIPT_DIR/venv" ]; then
    PYTHON_BIN="$SCRIPT_DIR/venv/bin/python3"
else
    PYTHON_BIN="python3"
fi

if [ -d "$SCRIPT_DIR/.deps/usr/lib/x86_64-linux-gnu" ]; then
    export LD_LIBRARY_PATH="$SCRIPT_DIR/.deps/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH"
fi

export PYTHONPATH="$SCRIPT_DIR:$PYTHONPATH"

exec "$PYTHON_BIN" "$SCRIPT_DIR/src/main.py" "$@"
