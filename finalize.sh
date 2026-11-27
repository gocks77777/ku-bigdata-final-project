#!/bin/zsh
# 수집이 끝나면 자동으로: 전체 파이프라인 → 그래프 → 슬라이드 → 보고서
F=~/ku-bigdata/final; cd $F
until grep -q "ALL DONE" collect/collect.log; do sleep 60; done
echo "[finalize] start $(date)"
source hadoop-env.sh
jps | grep -q NameNode || { hdfs --daemon start namenode; hdfs --daemon start datanode; yarn --daemon start resourcemanager; yarn --daemon start nodemanager; sleep 20; }
caffeinate -i ./run_all.sh > results/run_all.log 2>&1
.venv/bin/python analysis/build_slides.py
(cd presentation && soffice --headless --convert-to pdf final_presentation.pptx >/dev/null 2>&1)
.venv/bin/python analysis/build_report.py
echo "[finalize] done $(date)"
