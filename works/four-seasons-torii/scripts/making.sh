#!/bin/bash
# usage: making.sh PYTHON 制作過程の連番 四季本編の連番   制作過程版を書き出す(先に render.sh で本編の連番を描いておく)。中断しても同じコマンドで再開できる
set -e; cd "$(dirname "$0")"; P=$1; O=$2; mkdir -p "$O"
$P making.py view "$O" 1080 1920 8 84 458 1; $P making.py rig "$O" 552 690 8 546 672 1; $P making.py look "$O" 720 1280 8 420 536 1
$P mk_video.py "$O" "$3" mk_silent.mp4; [ -f mk_sound.wav ] || $P mk_sound.py mk_sound
ffmpeg -v error -y -i mk_silent.mp4 -i mk_sound.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -t 28 -movflags +faststart four_seasons_making.mp4; echo FINISHED
