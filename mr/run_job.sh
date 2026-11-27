#!/bin/zsh
# 사용: run_job.sh <job번호> <입력 HDFS 경로> <출력 HDFS 경로> [reducer 수] [split MB]
F=~/ku-bigdata/final; source $F/hadoop-env.sh
J=$1; IN=$2; OUT=$3; R=${4:-2}; MAPS=${5:-2}
PY=/opt/homebrew/bin/python3
hdfs dfs -rm -r -f -skipTrash $OUT >/dev/null 2>&1
case $J in
 1) M=job1_mapper.py; RED="$PY sum_reducer.py --avg"; COMB="$PY sum_reducer.py";;
 2) M=job2_mapper.py; RED="$PY sum_reducer.py --avg"; COMB="$PY sum_reducer.py";;
 4) M=job1_mapper_imc.py; RED="$PY sum_reducer.py --avg"; COMB="";;
 3) M=job3_mapper.py; RED="$PY job3_reducer.py"; COMB="";;
esac
args=(-D mapreduce.job.name="apt-job$J" -D mapreduce.job.reduces=$R -D mapreduce.job.maps=$MAPS -D mapreduce.input.fileinputformat.split.minsize=1
      -files $F/mr/$M,$F/mr/sum_reducer.py,$F/mr/job3_reducer.py -mapper "$PY $M" -reducer "$RED" -input $IN -output $OUT)
[ -n "$COMB" ] && args+=(-combiner "$COMB")
s=$(date +%s)
hadoop jar $HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-*.jar "${args[@]}" 2>$F/mr/last_job.log
rc=$?; e=$(date +%s); echo "job$J rc=$rc time=$((e-s))s reducers=$R maps_req=$MAPS"
