#!/usr/bin/env python3
# Job 3 reducer: 시군구별 2016 평균, 2025 평균, 변화율(%)
import sys
cur, acc = None, {}
def flush():
    if cur is None: return
    a, b = acc.get("2016"), acc.get("2025")
    if a and b and a[1] >= 30 and b[1] >= 30:          # 거래가 너무 적은 지역은 제외
        x, y = a[0]/a[1], b[0]/b[1]
        print(f"{cur}\t{x:.1f}\t{y:.1f}\t{(y/x-1)*100:.1f}\t{a[1]}\t{b[1]}")
for line in sys.stdin:
    k, y, v = line.rstrip("\n").split("\t")
    if k != cur:
        flush(); cur, acc = k, {}
    s = acc.setdefault(y, [0.0, 0]); s[0] += float(v); s[1] += 1
flush()
