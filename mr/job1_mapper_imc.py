#!/usr/bin/env python3
# Job 1 mapper (in-mapper combining): 레코드마다 내보내지 않고
# mapper 안에서 (시도, 월)별 합계·개수를 모아 마지막에 한 번만 내보낸다 → shuffle 데이터가 거의 없어짐
import sys
from collections import defaultdict
s = defaultdict(float); n = defaultdict(int)
for line in sys.stdin:
    p = line.rstrip("\n").split("\t")
    if len(p) < 8: continue
    k = f"{p[1]}|{p[3]}"; s[k] += float(p[6]); n[k] += 1
for k in s:
    print(f"{k}\t{s[k]:.4f}\t{n[k]}")
