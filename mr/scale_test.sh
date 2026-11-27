#!/bin/zsh
# 데이터 크기를 1·4·16배로 늘려 일반 파이썬, Hadoop Job 1(기본), Job 1(in-mapper combining) 시간을 비교
F=~/ku-bigdata/final; source $F/hadoop-env.sh; cd $F
: > results/scale.txt
for k in 1 4 16; do
  hdfs dfs -rm -r -f -skipTrash /user/haechan/scale >/dev/null 2>&1; hdfs dfs -mkdir -p /user/haechan/scale
  for i in $(seq 1 $k); do hdfs dfs -cp /user/haechan/apt/trades.tsv /user/haechan/scale/part$i.tsv 2>/dev/null; done
  t1=$(mr/run_job.sh 1 /user/haechan/scale /user/haechan/out/scale 2 2 | grep -o "time=[0-9]*" | cut -d= -f2)
  maps=$(grep -o "Launched map tasks=[0-9]*" mr/last_job.log | cut -d= -f2); mo1=$(grep -o "Map output records=[0-9]*" mr/last_job.log | cut -d= -f2)
  t4=$(mr/run_job.sh 4 /user/haechan/scale /user/haechan/out/scale 2 2 | grep -o "time=[0-9]*" | cut -d= -f2)
  mo4=$(grep -o "Map output records=[0-9]*" mr/last_job.log | cut -d= -f2)
  rm -f data/scale.tsv; for i in $(seq 1 $k); do cat data/trades.tsv >> data/scale.tsv; done
  pt=$(/opt/homebrew/bin/python3 mr/baseline.py data/scale.tsv /dev/null 2>&1 | grep -o "[0-9.]*s" | head -1 | tr -d s)
  echo "scale=$k rows=$(( $(wc -l < data/trades.tsv) * k )) maps=$maps hadoop=$t1 hadoop_imc=$t4 python=$pt mapout=$mo1 mapout_imc=$mo4" | tee -a results/scale.txt
done
rm -f data/scale.tsv; hdfs dfs -rm -r -f -skipTrash /user/haechan/scale >/dev/null 2>&1
