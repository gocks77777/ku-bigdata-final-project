#!/usr/bin/env python3
# 공용 reducer/combiner: key별 (합계, 개수)를 더함. --avg면 평균까지 출력
import sys
avg = "--avg" in sys.argv
cur, s, n = None, 0.0, 0
def flush():
    if cur is None: return
    print(f"{cur}\t{s/n:.2f}\t{n}" if avg else f"{cur}\t{s:.2f}\t{n}")
for line in sys.stdin:
    k, v, c = line.rstrip("\n").split("\t")
    if k != cur:
        flush(); cur, s, n = k, 0.0, 0
    s += float(v); n += int(c)
flush()
