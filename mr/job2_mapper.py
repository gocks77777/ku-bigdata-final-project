#!/usr/bin/env python3
# Job 2 mapper: (시군구, 월) -> 거래 1건
import sys
for line in sys.stdin:
    p = line.rstrip("\n").split("\t")
    if len(p) < 8: continue
    print(f"{p[1]} {p[2]}|{p[3]}\t1\t1")
