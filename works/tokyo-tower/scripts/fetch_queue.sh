#!/bin/zsh
# data/queue.txt を近い順に4並列で取得。途中で切れたタイルは続きから再開する。合計280MBで打ち切り。
cd "${0:A:h}/.."
one(){ url=${1%%$'\t'*}; f=${1##*$'\t'}; [[ -f $f ]] && return
  (( $(du -sk data | cut -f1) > 280000 )) && { echo "cap reached: $f"; return }
  for i in {1..12}; do
    curl -sS -f -A generic-client/1.0 --connect-timeout 15 --speed-limit 200 --speed-time 30 -C - -o $f.part "$url" 2>/dev/null && { mv $f.part $f; echo "ok $f"; return }
    sleep 2; done; echo "FAIL $f" }
if [[ $1 == one ]]; then one "$2"; else tr '\n' '\0' < data/queue.txt | xargs -0 -n1 -P4 "$0" one; echo "finished"; fi
