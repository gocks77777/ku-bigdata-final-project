"""비교용: 하둡 없이 파이썬 한 프로세스로 Job 1과 같은 계산 (시도·월별 평균 ㎡당 가격)"""
import sys, time
from collections import defaultdict
t = time.time(); s = defaultdict(float); n = defaultdict(int)
for line in open(sys.argv[1], encoding="utf-8"):
    p = line.rstrip("\n").split("\t")
    k = f"{p[1]}|{p[3]}"; s[k] += float(p[6]); n[k] += 1
with open(sys.argv[2], "w", encoding="utf-8") as f:
    for k in sorted(s): f.write(f"{k}\t{s[k]/n[k]:.2f}\t{n[k]}\n")
print(f"plain python: {time.time()-t:.1f}s, {len(s)} keys", file=sys.stderr)
