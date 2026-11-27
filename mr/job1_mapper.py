#!/usr/bin/env python3
# Job 1 mapper: (시도, 월) -> ㎡당 가격
import sys
for line in sys.stdin:
    p = line.rstrip("\n").split("\t")
    if len(p) < 8: continue
    print(f"{p[1]}|{p[3]}\t{p[6]}\t1")
