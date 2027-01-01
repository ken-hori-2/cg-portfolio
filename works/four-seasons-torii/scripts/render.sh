#!/bin/bash
# usage: render.sh PYTHON FRAMES_DIR season...   (描画済みのコマは飛ばすので、中断しても同じコマンドで再開できる)
cd "$(dirname "$0")"; P=$1; O=$2; shift 2
for s in "$@"; do case $s in winter) r="-8 92";; spring) r="76 176";; summer) r="160 260";; autumn) r="244 344";; esac
$P seasons.py $s $O 720 1280 8 $r 1 2>&1 | grep -E --line-buffered "^FRAME|Error:"; done
