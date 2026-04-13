#!/bin/bash
# LocalTranscribe launcher — for Automator or direct use

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Use venv if available
if [ -f ".venv/bin/python3" ]; then
    exec .venv/bin/python3 main.py
else
    exec python3 main.py
fi
