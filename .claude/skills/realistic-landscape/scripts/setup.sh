#!/usr/bin/env bash
# Blender(bpy)をvenvに用意する。usage: setup.sh VENV_DIR   (要: pypi, python3.13系はbpy 5.xに対応)
set -euo pipefail
V="${1:?venv dir}"; [ -x "$V/bin/python" ] || python3 -m venv "$V"
"$V/bin/python" -c "import bpy" 2>/dev/null || "$V/bin/pip" install -q bpy pillow
"$V/bin/python" -c "import bpy,PIL;print('Blender',bpy.app.version_string,'OK')" | tail -1
