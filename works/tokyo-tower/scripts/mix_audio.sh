#!/bin/bash
# BGMと効果音を作って重ねる。usage: mix_audio.sh <出力.wav> [--x1.5] [--hold=秒]   曲だけ・効果音だけの wav も隣に残す（_bgm, _sfx）
set -e; cd "$(dirname "$0")"; case "$1" in "") echo "使い方: mix_audio.sh <出力.wav>（絶対パス）"; exit 2;; esac
b="${1%.wav}"; python3 bgm.py "${b}_bgm.wav" "${@:2}" & p=$!; python3 sfx_soft.py "${b}_sfx.wav" --bgm "${@:2}"; wait $p
ffmpeg -v error -y -i "${b}_bgm.wav" -i "${b}_sfx.wav" -filter_complex "[0]volume=-4dB[a];[1]volume=-3dB[b];[a][b]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=14" -ar 48000 "$1"
