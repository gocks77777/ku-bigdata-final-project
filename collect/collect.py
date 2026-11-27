"""
국토교통부 아파트 매매 실거래가 수집기
- 대상: 전국 시군구(lawd_codes.csv) x 2016-01 ~ 2025-12
- 결과: data/raw/<YYYYMM>/<LAWD>.csv  (작업 하나 = 지역 하나의 한 달)
- 두 API(기본/상세)의 일일 호출 한도(각 10,000건)를 번갈아 사용
- 이미 받은 파일은 건너뛰므로 중간에 끊겨도 다시 실행하면 이어서 받음
- 두 API 모두 한도를 넘으면 종료 코드 3으로 끝남 (run.sh가 다음날 다시 실행)
"""
import csv, os, sys, time, threading
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent.parent
KEY = (BASE / ".servicekey").read_text().strip()
RAW = BASE / "data" / "raw"
ENDPOINTS = [
    "https://apis.data.go.kr/1613000/RTMSDataSvcAptTrade/getRTMSDataSvcAptTrade",
    "https://apis.data.go.kr/1613000/RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev",
]
FIELDS = ["sggCd", "umdNm", "aptNm", "jibun", "excluUseAr", "dealYear", "dealMonth", "dealDay",
          "dealAmount", "floor", "buildYear", "dealingGbn", "cdealType", "cdealDay"]

exhausted = [False] * len(ENDPOINTS)
lock = threading.Lock()
stats = {"calls": 0, "rows": 0, "done": 0}


class QuotaExceeded(Exception):
    pass


def call(ep_idx, lawd, ym, page):
    params = {"serviceKey": KEY, "LAWD_CD": lawd, "DEAL_YMD": ym, "numOfRows": 1000, "pageNo": page}
    for attempt in range(5):
        try:
            r = requests.get(ENDPOINTS[ep_idx], params=params, timeout=40)
            text = r.text
        except requests.RequestException:
            time.sleep(3 * (attempt + 1)); continue
        with lock:
            stats["calls"] += 1
        if "LIMITED_NUMBER_OF_SERVICE_REQUESTS" in text or "<returnReasonCode>22<" in text:
            raise QuotaExceeded()
        try:
            root = ET.fromstring(text)
        except ET.ParseError:
            time.sleep(3 * (attempt + 1)); continue
        code = root.findtext("header/resultCode")
        if code not in ("000", "00"):
            time.sleep(3 * (attempt + 1)); continue
        total = int(root.findtext("body/totalCount") or 0)
        items = [{f: (it.findtext(f) or "").strip() for f in FIELDS} for it in root.iter("item")]
        return total, items
    raise RuntimeError(f"failed {lawd} {ym} p{page}")


def fetch(lawd, ym):
    out = RAW / ym / f"{lawd}.csv"
    if out.exists():
        return "skip"
    while True:
        with lock:
            choices = [i for i, x in enumerate(exhausted) if not x]
        if not choices:
            return "quota"
        ep = choices[hash((lawd, ym)) % len(choices)]
        try:
            rows, page = [], 1
            while True:
                total, items = call(ep, lawd, ym, page)
                rows += items
                if len(rows) >= total or not items:
                    break
                page += 1
            break
        except QuotaExceeded:
            with lock:
                if not exhausted[ep]:
                    exhausted[ep] = True
                    print(f"[{time.strftime('%H:%M:%S')}] endpoint {ep} daily quota reached", flush=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    tmp.rename(out)
    with lock:
        stats["rows"] += len(rows); stats["done"] += 1
        if stats["done"] % 200 == 0:
            print(f"[{time.strftime('%H:%M:%S')}] done {stats['done']} calls {stats['calls']} rows {stats['rows']:,}", flush=True)
    return "ok"


def main():
    codes = [l.split(",")[0] for l in (BASE / "lawd_codes_active.csv").read_text().splitlines()[1:]]
    months = [f"{y}{m:02d}" for y in range(2025, 2015, -1) for m in range(12, 0, -1)]  # 최근 달부터
    tasks = [(c, ym) for ym in months for c in codes]
    todo = [t for t in tasks if not (RAW / t[1] / f"{t[0]}.csv").exists()]
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] tasks {len(tasks)} remaining {len(todo)}", flush=True)
    results = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for r in ex.map(lambda t: fetch(*t), todo):
            results.append(r)
    left = sum(1 for t in tasks if not (RAW / t[1] / f"{t[0]}.csv").exists())
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] finished run: calls {stats['calls']} rows {stats['rows']:,} remaining {left}", flush=True)
    sys.exit(0 if left == 0 else 3)


if __name__ == "__main__":
    main()
