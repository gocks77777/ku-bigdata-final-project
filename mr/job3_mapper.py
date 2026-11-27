#!/usr/bin/env python3
# Job 3 mapper: 시군구별로 첫해(2016)와 마지막 해(2025)의 ㎡당 가격만 보냄
import sys
for line in sys.stdin:
    p = line.rstrip("\n").split("\t")
    if len(p) < 8: continue
    y = p[3][:4]
    if y in ("2016", "2025"):
        print(f"{p[1]} {p[2]}\t{y}\t{p[6]}")
