#!/bin/bash
# 本番の連番を書き出す。書き出し済みのコマは飛ばすので、止まっても同じコマンドで再開できる
#   （なし）  夕景版   1〜600コマ      -> data/reel_hq2
#   night     夜景版   新しいのは 1〜48, 567〜684 -> data/reel_night   49〜566 は夕景版へのリンク
#   climb     道路→塔をのぼる版  新しいのは 1〜48, 567〜910 -> data/reel_road   49〜566 は夕景版へのリンク
#   preview   夕景版を12コマおきに（本番の前に流れを確かめる）
# 見た目を変えた後は、古いコマが混ざらないように出力先(OUT)も変えること
cd "$(dirname "$0")/.." || exit 1
case "$1" in night) OUT=data/reel_night;; climb) OUT=data/reel_road;; ""|preview) OUT=data/reel_hq2;; *) echo "使い方: render_reel.sh [preview|night|climb]"; exit 2;; esac
mkdir -p "$OUT"
B="/Applications/Blender 5.2.app/Contents/MacOS/Blender"
run() { echo "start $*"; "$B" --background --factory-startup --python-exit-code 1 --python scripts/timelapse.py -- --no-save --dir="$PWD/$OUT" --size=1080x1920 --samples=24 "$@" 2>&1 | grep -E "^\[.*(f [0-9]|total|rendered)|Error|中止"; [ "${PIPESTATUS[0]}" = 0 ] || { echo "FAILED $*"; exit 1; }; }
reuse() { for f in $(seq 49 566); do n=$(printf %04d "$f").png; [ -f "data/reel_hq2/$n" ] || { echo "先に夕景版が要る: data/reel_hq2/$n"; exit 1; }; [ -e "$OUT/$n" ] || ln -s "../reel_hq2/$n" "$OUT/$n"; done; }
if [ "$1" = preview ]; then run --range=1-600 --step=12
elif [ "$1" = night ]; then reuse; for a in 1-48 567-625 626-684; do run --cut=night --range=$a; done
elif [ "$1" = climb ]; then reuse; for a in 1-48 567-652 653-738 739-824 825-910; do run --cut=night --climb --range=$a; done
else for a in 1 101 201 301 401 501; do run --range=$a-$((a + 99)); done; fi
echo "DONE $(ls "$OUT"/*.png | wc -l) frames"
