"""raw CSV(지역·월별 파일 3만 개)를 하나의 탭 구분 입력 파일로 합친다.
열: sgg  sido  sigungu  yyyymm  price_manwon  area_m2  price_per_m2(만원)  build_year
해제된 거래(cdealType 값 있음)와 금액·면적이 비어 있는 행은 뺀다."""
import csv, sys
from pathlib import Path
BASE = Path(__file__).resolve().parent.parent
names = {r["sgg"]: (r["sido"], r["name"]) for r in csv.DictReader(open(BASE / "lawd_codes_active.csv", encoding="utf-8"))}
out = open(BASE / "data" / "trades.tsv", "w", encoding="utf-8")
kept = dropped = 0
for f in sorted((BASE / "data" / "raw").glob("*/*.csv")):
    sgg = f.stem; ym = f.parent.name
    sido, name = names.get(sgg, ("?", "?"))
    for r in csv.DictReader(open(f, encoding="utf-8")):
        try:
            price = int(r["dealAmount"].replace(",", "")); area = float(r["excluUseAr"])
        except ValueError:
            dropped += 1; continue
        if r["cdealType"].strip() or area <= 0:
            dropped += 1; continue
        out.write(f"{sgg}\t{sido}\t{name}\t{ym}\t{price}\t{area:.2f}\t{price/area:.2f}\t{r['buildYear']}\n"); kept += 1
print(f"kept {kept:,} dropped {dropped:,}", file=sys.stderr)
