"""Build the 5-minute presentation (presentation/final_presentation.pptx) from results/summary.json and charts."""
import json, re
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

B = Path(__file__).resolve().parent.parent
R, FIG, OUT = B / "results", B / "results" / "fig", B / "presentation"
OUT.mkdir(exist_ok=True)
S = json.loads((R / "summary.json").read_text())
prep = (R / "prep.txt").read_text()
kept = int(re.search(r"kept ([\d,]+)", prep).group(1).replace(",", ""))
dropped = int(re.search(r"dropped ([\d,]+)", prep).group(1).replace(",", ""))
size_mb = int(re.search(r"input bytes (\d+)", prep).group(1)) / 1e6
tasks = sum(1 for _ in (B / "data" / "raw").glob("*/*.csv"))

INK, SUB, ACC, LIGHT = RGBColor(0x22, 0x22, 0x22), RGBColor(0x55, 0x55, 0x55), RGBColor(0x7d, 0x39, 0x54), RGBColor(0xF4, 0xEE, 0xF2)
FONT = "Helvetica Neue"

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BL = prs.slide_layouts[6]

def text(slide, x, y, w, h, lines, size=18, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=6):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame; tf.word_wrap = True
    tf.vertical_anchor = anchor
    for i, ln in enumerate(lines if isinstance(lines, list) else [lines]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align; p.space_after = Pt(spacing)
        segs = ln if isinstance(ln, list) else [(ln, bold, color)]
        for seg in segs:
            t, b, c = (seg + (False, color))[:3] if isinstance(seg, tuple) and len(seg) < 3 else seg
            r = p.add_run(); r.text = t; r.font.size = Pt(size); r.font.bold = b; r.font.color.rgb = c; r.font.name = FONT
    return tb

def header(slide, title, num):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.18), prs.slide_height); bar.fill.solid(); bar.fill.fore_color.rgb = ACC; bar.line.fill.background()
    text(slide, 0.6, 0.35, 12, 0.8, title, size=30, bold=True)
    text(slide, 12.2, 6.95, 1, 0.4, f"{num}", size=11, color=SUB, align=PP_ALIGN.RIGHT)

def bullets(slide, x, y, w, h, items, size=17):
    lines = [[("•  ", True, ACC), (it, False, INK)] for it in items]
    return text(slide, x, y, w, h, lines, size=size, spacing=10)

def pic(slide, path, x, y, w=None, h=None):
    if Path(path).exists():
        return slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)

def stat(slide, x, y, big, small):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(2.85), Inches(1.45))
    box.fill.solid(); box.fill.fore_color.rgb = LIGHT; box.line.fill.background(); box.adjustments[0] = 0.08
    text(slide, x + 0.15, y + 0.12, 2.6, 0.7, big, size=30, bold=True, color=ACC)
    text(slide, x + 0.15, y + 0.82, 2.6, 0.6, small, size=13, color=SUB)

n = 0
# 1 title
s = prs.slides.add_slide(BL); n += 1
bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.25)); bar.fill.solid(); bar.fill.fore_color.rgb = ACC; bar.line.fill.background()
text(s, 0.9, 2.1, 11.5, 2, "Analyzing Nationwide Apartment Sale Prices in Korea with Hadoop MapReduce", size=40, bold=True)
text(s, 0.9, 4.3, 11, 1, [f"{S['first_year']}–{S['last_year']} · {kept/1e6:.1f} million transactions · {S['districts']} districts"], size=20, color=SUB)
text(s, 0.9, 5.6, 11, 1, ["DCCS 410 Big Data Distributed Processing System · Final Project", "Haechan Jeong (2023270679)"], size=16, color=SUB)

# 2 goal & data
s = prs.slides.add_slide(BL); n += 1; header(s, "Goal and data", n)
bullets(s, 0.6, 1.4, 6.4, 4.8, [
    "Goal: see how apartment prices and sales changed by region and month, and which districts rose the most",
    "Data: Ministry of Land (MOLIT) apartment sale records, Open API on data.go.kr",
    f"One API call = one district × one month → {tasks:,} calls (252 districts × {S['months']} months)",
    f"Removed {dropped:,} cancelled or broken records",
])
stat(s, 7.5, 1.5, f"{kept/1e6:.2f}M", "transactions after cleaning")
stat(s, 10.5, 1.5, f"{tasks:,}", "API calls (XML → CSV)")
stat(s, 7.5, 3.2, f"{size_mb:.0f} MB", "input file on HDFS")
stat(s, 10.5, 3.2, f"{S['months']}", f"months ({S['first_year']}–{S['last_year']})")

# 3 pipeline
s = prs.slides.add_slide(BL); n += 1; header(s, "How I handled the data", n)
steps = [("Open API", "data.go.kr\nXML, 1,000 rows/page"), ("Python collector", "4 threads, resume,\n2 APIs for quota"), ("Clean + merge", "1 TSV file\n(price per m²)"),
         ("HDFS", "single-node cluster\nHadoop 3.5"), ("MapReduce", "Hadoop Streaming\n3 Python jobs"), ("Charts", "matplotlib")]
x = 0.6
for i, (t, d) in enumerate(steps):
    b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.9), Inches(1.85), Inches(1.6)); b.fill.solid()
    b.fill.fore_color.rgb = ACC if t in ("HDFS", "MapReduce") else LIGHT; b.line.fill.background()
    col = RGBColor(255, 255, 255) if t in ("HDFS", "MapReduce") else INK
    text(s, x + 0.08, 2.0, 1.7, 0.5, t, size=16, bold=True, color=col, align=PP_ALIGN.CENTER)
    text(s, x + 0.08, 2.55, 1.7, 0.9, d.split("\n"), size=12, color=col, align=PP_ALIGN.CENTER, spacing=2)
    if i < len(steps) - 1:
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 1.9), Inches(2.55), Inches(0.3), Inches(0.3)); a.fill.solid(); a.fill.fore_color.rgb = SUB; a.line.fill.background()
    x += 2.15
bullets(s, 0.6, 4.1, 12, 3, [
    "Job 1 · key = (province, month) → average price per m²   (combiner adds sums and counts)",
    "Job 2 · key = (district, month) → number of sales",
    f"Job 3 · key = district → average price in {S['first_year'] if S['first_year'] > 2016 else 2016} and 2025 → % change, then top / bottom 10",
], size=17)

# 4 job 1
s = prs.slides.add_slide(BL); n += 1; header(s, "Job 1 · Price per m² by region", n)
pic(s, FIG / "f1_price_trend.png", 0.5, 1.25, w=8.4)
bullets(s, 9.1, 1.5, 3.9, 5, [
    f"Nationwide: {S['nat_y0']:.1f} → {S['nat_y1']:.1f} million KRW/m² ({S['nat_chg']:+.0f}%, {S['first_year']}→{S['last_year']})",
    f"Seoul: {S['seoul_y0']:.1f} → {S['seoul_y1']:.1f} ({S['seoul_chg']:+.0f}%), highest month {S['seoul_peak']}",
    "Gap between Seoul and other regions keeps getting wider",
], size=16)

# 5 job 2
s = prs.slides.add_slide(BL); n += 1; header(s, "Job 2 · Number of sales", n)
pic(s, FIG / "f2_volume.png", 0.5, 1.25, w=8.4)
bullets(s, 9.1, 1.5, 3.9, 5, [
    f"Most active month: {S['peak_month']} ({S['peak_n']:,} sales)",
    f"Quietest month: {S['low_month']} ({S['low_n']:,} sales)",
    "Sales fell sharply when interest rates went up in 2022, then slowly came back",
], size=16)

# 6 job 3
s = prs.slides.add_slide(BL); n += 1; header(s, "Job 3 · Which districts changed the most", n)
pic(s, FIG / "f3_top10.png", 0.5, 1.25, w=8.6)
if S["top"]:
    bullets(s, 9.3, 1.5, 3.7, 5, [
        f"Biggest rise: {S['top'][0][0]} ({S['top'][0][1]:+.0f}%)",
        f"Smallest: {S['bottom'][0][0]} ({S['bottom'][0][1]:+.0f}%)",
        "Only districts with 30+ sales in both years, to avoid noisy averages",
    ], size=16)

# 7 performance
s = prs.slides.add_slide(BL); n += 1; header(s, "Speed: plain Python vs MapReduce", n)
pic(s, FIG / "f4_speed.png", 0.4, 1.3, w=6.2); pic(s, FIG / "f5_scale.png", 6.75, 1.3, w=6.2)
sc = S["scale"][-1] if S["scale"] else None
items = [f"On one laptop, Hadoop needs ~10 s just to start a job, so plain Python ({S['base_sec']:.1f} s) wins on {kept/1e6:.1f}M rows",
         "More mappers did not help: only 8 containers run at once, extra mappers add start-up time (Amdahl's law: the serial part limits speedup)"]
if sc:
    items.append(f"In-mapper combining cut map output from {int(sc['mapout']):,} to {int(sc['mapout_imc']):,} records and time {sc['hadoop']:.0f} s → {sc['hadoop_imc']:.0f} s at {sc['mrows']:.0f}M rows")
bullets(s, 0.6, 4.9, 12.2, 2.4, items, size=15)

# 8 challenges
s = prs.slides.add_slide(BL); n += 1; header(s, "Challenges and how I solved them", n)
rows = [("API limit: 10,000 calls per day", "Used two APIs (basic + detail) at the same time, saved each call as a file so the collector can stop and resume"),
        ("District codes changed (Gangwon, Jeonbuk, Bucheon)", "Tested old and new codes; the API returns full history under the new codes, so I used only the current 252 codes"),
        ("Cancelled deals in the data", f"Dropped records with a cancel flag or missing price/area ({dropped:,} rows)"),
        ("Could not set mapper count with split size", "Hadoop Streaming uses the old API → set mapreduce.job.maps instead"),
        ("MapReduce slower than one Python script", "Found start-up and shuffle cost; added in-mapper combining to shrink the shuffle")]
tbl = s.shapes.add_table(len(rows) + 1, 2, Inches(0.6), Inches(1.4), Inches(12.1), Inches(5)).table
tbl.columns[0].width = Inches(4.3); tbl.columns[1].width = Inches(7.8)
for j, h in enumerate(["Problem", "What I did"]):
    c = tbl.cell(0, j); c.text = h; c.fill.solid(); c.fill.fore_color.rgb = ACC
    for p in c.text_frame.paragraphs:
        for r in p.runs: r.font.size = Pt(15); r.font.bold = True; r.font.color.rgb = RGBColor(255, 255, 255); r.font.name = FONT
for i, (a, b2) in enumerate(rows, 1):
    for j, v in enumerate((a, b2)):
        c = tbl.cell(i, j); c.text = v; c.fill.solid(); c.fill.fore_color.rgb = LIGHT if i % 2 else RGBColor(255, 255, 255)
        for p in c.text_frame.paragraphs:
            for r in p.runs: r.font.size = Pt(14); r.font.color.rgb = INK; r.font.name = FONT; r.font.bold = (j == 0)

# 9 conclusion
s = prs.slides.add_slide(BL); n += 1; header(s, "What I learned", n)
bullets(s, 0.6, 1.5, 12, 5, [
    f"Collected and processed {kept/1e6:.1f} million real transactions with HDFS + MapReduce from start to end",
    f"Seoul prices rose {S['seoul_chg']:.0f}% while sales dropped sharply in {S['low_month']} — price and volume tell different stories",
    "MapReduce is not automatically faster: on one machine the fixed overhead dominates; it pays off when data does not fit on one machine",
    "Reducing what goes into the shuffle (combiner, in-mapper combining) mattered more than adding mappers",
], size=19)
text(s, 0.6, 6.3, 12, 0.6, "Code: GitHub link in the report", size=14, color=SUB)

prs.save(OUT / "final_presentation.pptx"); print("saved", OUT / "final_presentation.pptx", n, "slides")
