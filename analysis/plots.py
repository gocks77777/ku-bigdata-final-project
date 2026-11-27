"""Make charts and summary numbers from the MapReduce outputs (results/job*.tsv, timing.txt, scale.txt)."""
import json, re
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path(__file__).resolve().parent.parent / "results"
FIG = R / "fig"; FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "AppleGothic", "axes.unicode_minus": False, "figure.dpi": 160,
                     "axes.spines.top": False, "axes.spines.right": False, "font.size": 11})
EN = {"서울특별시": "Seoul", "세종특별자치시": "Sejong", "경기도": "Gyeonggi", "부산광역시": "Busan", "대구광역시": "Daegu",
      "인천광역시": "Incheon", "대전광역시": "Daejeon", "광주광역시": "Gwangju", "울산광역시": "Ulsan"}
C = {"Seoul": "#7d3954", "Sejong": "#d08c2a", "Gyeonggi": "#3a6e8f", "Busan": "#5b8c4a", "Daegu": "#8a7bb0"}

def split_key(df, cols):
    return df.join(df["key"].str.split("|", expand=True).set_axis(cols, axis=1))

# ---- Job 1: average price per m2 by (province, month) ----
j1 = split_key(pd.read_csv(R / "job1.tsv", sep="\t", names=["key", "ppm2", "n"]), ["sido", "ym"])
j1["date"] = pd.to_datetime(j1["ym"], format="%Y%m")
j1["m"] = j1["ppm2"] / 100                                  # 만원/m2 -> million KRW per m2
pv = j1.pivot(index="date", columns="sido", values="m").sort_index()
j1["s"] = j1["m"] * j1["n"]
nat = j1.groupby("date").agg(s=("s", "sum"), n=("n", "sum")); nat["m"] = nat.s / nat.n

fig, ax = plt.subplots(figsize=(10, 4.8))
for ko, en in EN.items():
    if en in C and ko in pv:
        ax.plot(pv.index, pv[ko], color=C[en], lw=2, label=en)
ax.plot(nat.index, nat.m, color="#222", lw=2.4, ls="--", label="Nationwide")
ax.set(ylabel="Avg price (million KRW per m²)", title="Average apartment price per m² by month (Job 1)")
ax.legend(frameon=False, ncol=3); fig.tight_layout(); fig.savefig(FIG / "f1_price_trend.png"); plt.close(fig)

# ---- Job 2: number of sales by (district, month) ----
j2 = split_key(pd.read_csv(R / "job2.tsv", sep="\t", names=["key", "avg", "n"]), ["region", "ym"])
j2["date"] = pd.to_datetime(j2["ym"], format="%Y%m")
j2["sido"] = j2["region"].str.split(" ").str[0]
tot = j2.groupby("date")["n"].sum()
seoul = j2[j2.sido == "서울특별시"].groupby("date")["n"].sum()
fig, ax = plt.subplots(figsize=(10, 4.4))
ax.bar(tot.index, tot.values, width=25, color="#c9bcc8", label="Nationwide")
ax.bar(seoul.index, seoul.values, width=25, color="#7d3954", label="Seoul")
mx, mn = tot.idxmax(), tot.idxmin()
ax.annotate(f"Peak {mx:%b %Y}\n{tot.max():,} sales", (mx, tot.max()), xytext=(12, -8), textcoords="offset points", fontsize=9)
ax.annotate(f"Lowest {mn:%b %Y}\n{tot.min():,} sales", (mn, tot.min()), xytext=(6, 30), textcoords="offset points", fontsize=9)
ax.set(ylabel="Number of sales", title="Monthly apartment sales (Job 2)"); ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(FIG / "f2_volume.png"); plt.close(fig)

# ---- Job 3: change from first year to last year by district ----
j3 = pd.read_csv(R / "job3.tsv", sep="\t", names=["region", "p0", "p1", "chg", "n0", "n1"])
j3["chg"] = pd.to_numeric(j3["chg"], errors="coerce"); j3 = j3.dropna(subset=["chg"])
top, bot = j3.nlargest(10, "chg"), j3.nsmallest(10, "chg")
if len(j3):
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.8))
    for ax, d, c, t in [(axs[0], top[::-1], "#7d3954", "Top 10 rise"), (axs[1], bot[::-1], "#3a6e8f", "Bottom 10")]:
        ax.barh(d.region, d.chg, color=c); ax.set_title(t); ax.set_xlabel("Change in avg price per m², 2016 → 2025 (%)")
        for y, v in enumerate(d.chg): ax.text(v, y, f" {v:.0f}%", va="center", fontsize=9)
    fig.suptitle("Districts with the biggest and smallest change (Job 3, ≥30 sales in both years)")
    fig.tight_layout(); fig.savefig(FIG / "f3_top10.png"); plt.close(fig)

# ---- speed: number of mappers ----
tm = (R / "timing.txt").read_text()
rows = [(int(m.group(2)), int(m.group(1))) for m in re.finditer(r"job1 rc=0 time=(\d+)s reducers=\d+ maps_req=\d+ maps=(\d+)", tm)]
base = re.search(r"plain python: ([\d.]+)s", tm)
if rows:
    sp = pd.DataFrame(rows, columns=["maps", "sec"]).groupby("maps", as_index=False).sec.min()
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.plot(sp.maps, sp.sec, marker="o", color="#7d3954", lw=2, label="Hadoop MapReduce (Job 1)")
    for _, r in sp.iterrows(): ax.annotate(f"{r.sec}s", (r.maps, r.sec), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=9)
    if base: ax.axhline(float(base.group(1)), color="#555", ls="--", label=f"Plain Python, 1 process ({float(base.group(1)):.1f}s)")
    ax.set(xlabel="Number of mappers", ylabel="Time (s)", title="Job 1 time vs number of mappers", ylim=(0, None))
    ax.legend(frameon=False); fig.tight_layout(); fig.savefig(FIG / "f4_speed.png"); plt.close(fig)
    sp.to_csv(R / "speed.csv", index=False)

# ---- speed: data size ----
sc = R / "scale.txt"; scale = None
if sc.exists() and sc.read_text().strip():
    rws = [dict(kv.split("=") for kv in l.split()) for l in sc.read_text().splitlines() if l.startswith("scale=")]
    scale = pd.DataFrame(rws).astype(float); scale["mrows"] = scale["rows"] / 1e6
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    for col, c, lab in [("python", "#555", "Plain Python (1 process)"), ("hadoop", "#d9a3a2", "Hadoop Job 1 (basic)"),
                        ("hadoop_imc", "#7d3954", "Hadoop Job 1 (in-mapper combining)")]:
        ax.plot(scale.mrows, scale[col], marker="o", color=c, lw=2, label=lab)
        for _, r in scale.iterrows(): ax.annotate(f"{r[col]:.0f}s", (r.mrows, r[col]), xytext=(4, 4), textcoords="offset points", fontsize=8)
    ax.set(xlabel="Rows processed (millions)", ylabel="Time (s)", title="Time vs data size (data copied 1×, 4×, 16×)")
    ax.legend(frameon=False); fig.tight_layout(); fig.savefig(FIG / "f5_scale.png"); plt.close(fig)
    scale.to_csv(R / "scale.csv", index=False)

# ---- summary numbers for slides / report ----
yr = j1.assign(y=j1.date.dt.year).groupby(["sido", "y"]).apply(lambda g: (g.m * g.n).sum() / g.n.sum(), include_groups=False).unstack()
ny = nat.assign(y=nat.index.year).groupby("y").apply(lambda g: g.s.sum() / g.n.sum(), include_groups=False)
y0, y1 = int(ny.index.min()), int(ny.index.max())
summ = {
    "rows": int(nat.n.sum()), "months": int(len(nat)), "districts": int(j2.region.nunique()), "first_year": y0, "last_year": y1,
    "nat_y0": round(float(ny[y0]), 2), "nat_y1": round(float(ny[y1]), 2), "nat_chg": round(float((ny[y1] / ny[y0] - 1) * 100), 1),
    "seoul_y0": round(float(yr.loc["서울특별시", y0]), 2), "seoul_y1": round(float(yr.loc["서울특별시", y1]), 2),
    "seoul_chg": round(float((yr.loc["서울특별시", y1] / yr.loc["서울특별시", y0] - 1) * 100), 1),
    "seoul_peak": f"{pv['서울특별시'].idxmax():%b %Y}", "seoul_peak_val": round(float(pv['서울특별시'].max()), 2),
    "peak_month": f"{mx:%b %Y}", "peak_n": int(tot.max()), "low_month": f"{mn:%b %Y}", "low_n": int(tot.min()),
    "top": top[["region", "chg"]].values.tolist(), "bottom": bot[["region", "chg"]].values.tolist(),
    "base_sec": float(base.group(1)) if base else None,
    "speed": sp.values.tolist() if rows else [], "scale": scale.to_dict("records") if scale is not None else [],
}
(R / "summary.json").write_text(json.dumps(summ, ensure_ascii=False, indent=1))
print(json.dumps({k: v for k, v in summ.items() if k not in ("top", "bottom", "scale", "speed")}, ensure_ascii=False))
print("TOP", summ["top"][:5]); print("BOTTOM", summ["bottom"][:5])
