#!/bin/zsh
# 수집 반복 실행: 일일 한도에 걸리면 다음날 오전 9시에 다시 시작 (밤에는 돌리지 않음)
cd "$(dirname "$0")/.."
while true; do
  caffeinate -i .venv/bin/python -u collect/collect.py
  rc=$?
  [ $rc -eq 0 ] && { echo "ALL DONE $(date)"; break; }
  now=$(date +%s); next=$(date -v+1d -v9H -v0M -v0S +%s)
  [ $(date +%H) -lt 9 ] && next=$(date -v9H -v0M -v0S +%s)
  echo "quota/stop rc=$rc, sleep until $(date -r $next)"; while [ $(date +%s) -lt $next ]; do sleep 60; done
done
