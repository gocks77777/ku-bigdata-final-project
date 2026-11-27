#!/bin/zsh
# 전체 파이프라인: 전처리 → HDFS 업로드 → Job1~3 → 속도 실험 → 결과 내려받기 → 그래프
F=~/ku-bigdata/final; source $F/hadoop-env.sh; cd $F
mkdir -p results
.venv/bin/python mr/prep.py 2> results/prep.txt; cat results/prep.txt
ls -l data/trades.tsv | awk '{print "input bytes", $5}' >> results/prep.txt
hdfs dfs -mkdir -p /user/haechan/apt
s=$(date +%s); hdfs dfs -put -f data/trades.tsv /user/haechan/apt/; echo "hdfs put $(( $(date +%s)-s ))s" >> results/prep.txt
hdfs fsck /user/haechan/apt/trades.tsv -files -blocks 2>/dev/null | grep -E "Total blocks|Total size" >> results/prep.txt
: > results/timing.txt
for j in 1 2 3; do mr/run_job.sh $j /user/haechan/apt/trades.tsv /user/haechan/out/job$j 2 2 | tee -a results/timing.txt
  hdfs dfs -cat "/user/haechan/out/job$j/part-*" 2>/dev/null | sort > results/job$j.tsv; done
# 속도 실험: split 크기를 바꿔 mapper 수를 바꿈 (Job 1)
for mp in 1 2 4 8 16; do
  out=$(mr/run_job.sh 1 /user/haechan/apt/trades.tsv /user/haechan/out/speed 2 $mp)
  maps=$(grep -o "Launched map tasks=[0-9]*" mr/last_job.log | cut -d= -f2); echo "$out maps=$maps" | tee -a results/timing.txt
done
/opt/homebrew/bin/python3 mr/baseline.py data/trades.tsv results/baseline_job1.tsv 2>&1 | tee -a results/timing.txt
:
mr/scale_test.sh
.venv/bin/python analysis/plots.py > results/plots.txt 2>&1
