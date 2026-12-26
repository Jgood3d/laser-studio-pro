#!/bin/sh
# Stencil Studio alone, in the browser: run from the folder that contains stencil_studio/.
cd "$(dirname "$0")/.."
python3 -m pip install -r stencil_studio/requirements-linux.txt
python3 -m stencil_studio
