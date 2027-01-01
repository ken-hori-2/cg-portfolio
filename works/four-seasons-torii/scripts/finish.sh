#!/bin/bash
# usage: finish.sh FRAMES_DIR   連番 → 字幕あり/なしの動画 → 音を重ねて four_seasons_walk.mp4
set -e; cd "$(dirname "$0")"; python3 assemble.py "$1" video; [ -f sound.wav ] || python3 sound.py sound
ffmpeg -v error -y -i video.mp4 -i sound.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -t 14 -movflags +faststart four_seasons_walk.mp4
ffmpeg -v error -y -i video_clean.mp4 -c copy -movflags +faststart four_seasons_walk_clean.mp4; echo FINISHED
