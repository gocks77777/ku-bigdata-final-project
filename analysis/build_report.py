"""Build the final report (report/Final_Report_정해찬_2023270679.pdf) from results/summary.json and charts."""
import json, re, subprocess, os
from pathlib import Path

B = Path(__file__).resolve().parent.parent
R, FIG, OUT = B / "results", B / "results" / "fig", B / "report"
OUT.mkdir(exist_ok=True)
S = json.loads((R / "summary.json").read_text())
prep = (R / "prep.txt").read_text()
kept = int(re.search(r"kept ([\d,]+)", prep).group(1).replace(",", ""))
dropped = int(re.search(r"dropped ([\d,]+)", prep).group(1).replace(",", ""))
size_mb = int(re.search(r"input bytes (\d+)", prep).group(1)) / 1e6
tasks = sum(1 for _ in (B / "data" / "raw").glob("*/*.csv"))
GITHUB = os.environ.get("GITHUB_URL", "https://github.com/gocks77777/ku-bigdata-final-project")
sc = S["scale"][-1] if S["scale"] else None

def img(name, cap, w=100):
    p = FIG / name
    return f'<figure><img src="file://{p}" style="width:{w}%"><figcaption>{cap}</figcaption></figure>' if p.exists() else ""

top = "".join(f"<li>{r} ({c:+.0f}%)</li>" for r, c in S["top"][:5])
bot = "".join(f"<li>{r} ({c:+.0f}%)</li>" for r, c in S["bottom"][:5])
scale_rows = "".join(f"<tr><td>{d['scale']:.0f}×</td><td>{d['mrows']:.1f}M</td><td>{d['python']:.1f}</td><td>{d['hadoop']:.0f}</td><td>{d['hadoop_imc']:.0f}</td><td>{int(d['mapout']):,} → {int(d['mapout_imc']):,}</td></tr>" for d in S["scale"])

html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@page{{size:A4;margin:16mm 17mm}}
body{{font-family:"Helvetica Neue",Helvetica,Arial,sans-serif;font-size:10.5pt;line-height:1.5;color:#111;margin:0}}
h1{{font-size:17pt;margin:0 0 4px;line-height:1.25}} .meta{{color:#555;font-size:10pt;margin-bottom:14px}}
h2{{font-size:12.5pt;margin:16px 0 6px;border-bottom:1px solid #ddd;padding-bottom:2px}}
h3{{font-size:11pt;margin:10px 0 4px}}
p{{margin:0 0 7px}} ul{{margin:0 0 7px;padding-left:20px}} li{{margin:2px 0}}
table{{border-collapse:collapse;width:100%;font-size:9.5pt;margin:4px 0 8px}} th,td{{border-bottom:1px solid #e3e3e3;padding:4px 6px;text-align:left;vertical-align:top}} th{{background:#f4eef2}} td:first-child{{white-space:nowrap}} h2,h3{{break-after:avoid}}
figure{{margin:6px 0 10px;text-align:center;break-inside:avoid}} figcaption{{font-size:9pt;color:#555}}
code{{font-size:9pt;background:#f5f5f5;padding:0 3px}}
</style></head><body>
<h1>Analyzing Nationwide Apartment Sale Prices in Korea with Hadoop MapReduce</h1>
<div class="meta">Final Project Report · DCCS 410 · Student: 정해찬 Haechan Jeong (2023270679) · Code: {GITHUB}</div>

<h2>1. Project objectives</h2>
<p>I wanted to see how apartment prices in Korea changed over time and by region, using real transaction records instead of news headlines. The data is the apartment sale records that the Ministry of Land, Infrastructure and Transport (MOLIT) opens on data.go.kr. Every reported sale has the district, date, price, floor area and building year. My goals were:</p>
<ul><li>Find how the average price per m² changed by region and month (Job 1).</li>
<li>Compare the number of sales by region and month, and find when the market was active or quiet (Job 2).</li>
<li>Find which districts rose or fell the most between {S['first_year'] if S['first_year'] > 2016 else 2016} and {S['last_year']} (Job 3).</li>
<li>Compare a plain Python script and MapReduce, and explain the result with what we learned about overhead and Amdahl's law.</li></ul>

<h2>2. Project summary</h2>
<h3>2.1 Data collection</h3>
<p>The Open API returns one district and one month per request, as XML with up to 1,000 rows per page. I wrote a Python collector (<code>collect/collect.py</code>) that loops over 252 district codes × {S['months']} months = <b>{tasks:,} requests</b>. The developer key allows only 10,000 calls per day, so the collector uses the basic API and the detail API at the same time (each has its own limit), runs 4 threads, saves each request as its own CSV file, and simply skips files that already exist. This made it possible to stop when the limit was reached and resume the next morning.</p>
<p>Some district codes changed during the period (Gangwon and Jeonbuk became special self-governing provinces, Bucheon's districts were split again). I tested old and new codes and found that the API returns the full history under the new codes, so I used only the 252 current codes ({S['districts']} of them had apartment sales) to avoid double counting.</p>
<h3>2.2 Cleaning and HDFS</h3>
<p><code>mr/prep.py</code> merges all files into one tab-separated file (district, province, name, month, price, area, price per m², building year). I removed {dropped:,} records that were cancelled after the contract or had a broken price or area, leaving <b>{kept:,} transactions ({size_mb:.0f} MB)</b>. The file was uploaded to HDFS on a single-node Hadoop 3.5 cluster (NameNode, DataNode, ResourceManager, NodeManager) that I set up on my laptop.</p>
<h3>2.3 MapReduce jobs (Hadoop Streaming, Python)</h3>
<table><tr><th>Job</th><th>Map output key → value</th><th>Reduce</th></tr>
<tr><td>Job 1</td><td>(province, month) → price per m², 1</td><td>sum / count = average (same script used as combiner)</td></tr>
<tr><td>Job 2</td><td>(district, month) → 1</td><td>number of sales (with combiner)</td></tr>
<tr><td>Job 3</td><td>district → (year, price per m²), only first and last year</td><td>average for each year, % change; districts with fewer than 30 sales in a year are skipped</td></tr></table>

<h3>2.4 Results</h3>
{img("f1_price_trend.png", "Figure 1. Average price per m² by month (Job 1)")}
<p>Nationwide, the average price per m² went from {S['nat_y0']:.2f} to {S['nat_y1']:.2f} million KRW ({S['nat_chg']:+.0f}%) between {S['first_year']} and {S['last_year']}. Seoul went from {S['seoul_y0']:.2f} to {S['seoul_y1']:.2f} million KRW ({S['seoul_chg']:+.0f}%) and its highest month was {S['seoul_peak']} ({S['seoul_peak_val']:.1f} million KRW/m²). The other regions moved much less, so the gap between Seoul and the rest grew.</p>
{img("f2_volume.png", "Figure 2. Monthly number of sales (Job 2)")}
<p>The number of sales moved much more than prices. The busiest month was {S['peak_month']} with {S['peak_n']:,} sales and the quietest was {S['low_month']} with only {S['low_n']:,}. Sales dropped sharply in 2022 when interest rates went up, even though prices in Seoul did not fall nearly as much.</p>
{img("f3_top10.png", "Figure 3. Districts with the biggest and smallest change (Job 3)")}
{"<p>Largest rises:</p><ul>" + top + "</ul><p>Smallest changes:</p><ul>" + bot + "</ul>" if S["top"] else ""}

<h3>2.5 Speed: plain Python vs MapReduce</h3>
{img("f4_speed.png", "Figure 4. Job 1 time vs number of mappers", 70)}
<p>On {kept/1e6:.1f} million rows, a plain Python script that does the same work as Job 1 took {S['base_sec']:.1f} s, while Hadoop Job 1 took {min(x[1] for x in S['speed']):.0f}–{max(x[1] for x in S['speed']):.0f} s in the mapper test (Figure 4). Most of the Hadoop time is fixed cost: starting the job, starting a JVM for each task, and the shuffle. Adding mappers did not help either: my NodeManager can run about 8 containers at once, so more mappers just add more start-up cost. This is Amdahl's law in practice: the serial part (start-up and scheduling) limits the speedup no matter how many mappers I add.</p>
{img("f5_scale.png", "Figure 5. Time vs data size (data copied 1×, 4×, 16×)", 70)}
{"<table><tr><th>Copies</th><th>Rows</th><th>Python (s)</th><th>Hadoop basic (s)</th><th>Hadoop + in-mapper combining (s)</th><th>Map output records</th></tr>" + scale_rows + "</table>" if scale_rows else ""}
{f"<p>To see what happens with more data, I copied the input file up to 16 times ({sc['mrows']:.0f} million rows). This was a separate run, so the 1× times differ a little from Figure 4. The basic Job 1 sends one record per transaction into the shuffle, so I rewrote the mapper to add up sums and counts inside the mapper and emit them once at the end (in-mapper combining). Map output went from {int(sc['mapout']):,} to {int(sc['mapout_imc']):,} records and the job time went from {sc['hadoop']:.0f} s to {sc['hadoop_imc']:.0f} s. On the original 1× data, in-mapper combining was even a little slower ({S['scale'][0]['hadoop_imc']:.0f} s vs {S['scale'][0]['hadoop']:.0f} s), because the shuffle was already small and the extra work did not pay off. Plain Python ({sc['python']:.0f} s) was still faster on one laptop, because the data still fits on one machine. The advantage of MapReduce would appear when the data is spread over many machines.</p>" if sc else ""}

<h2>3. Challenges</h2>
<ul><li><b>Daily API limit.</b> 10,000 calls per day was not enough for {tasks:,} requests. I used two APIs with separate limits and made the collector resumable.</li>
<li><b>Changed district codes.</b> Solved by testing old and new codes against the API and using only current codes.</li>
<li><b>Cancelled deals.</b> Removed using the cancel flag.</li>
<li><b>Number of mappers.</b> Setting the split size did not change the number of mappers, because Hadoop Streaming uses the old MapReduce API. Setting <code>mapreduce.job.maps</code> worked.</li>
<li><b>Python 3.15 crash.</b> pandas crashed with a segmentation fault on Python 3.15, so I made the environment again with Python 3.14.</li></ul>

<h2>4. Project timeline (actual)</h2>
<table><tr><th>Date</th><th>Planned</th><th>What actually happened</th></tr>
<tr><td>Oct 21</td><td>Proposal</td><td>Submitted</td></tr>
<tr><td>Oct 27 – Nov 16</td><td>API key, collect all data, upload to HDFS</td><td>Delayed because of other coursework</td></tr>
<tr><td>Nov 26</td><td>—</td><td>Got the API key, wrote the collector, set up Hadoop 3.5 (HDFS + YARN), wrote Jobs 1–3, collected about 20,000 requests</td></tr>
<tr><td>Nov 27</td><td>—</td><td>Finished collection ({tasks:,} requests), ran all jobs and speed tests</td></tr>
<tr><td>Dec 1 – 7</td><td>Charts and presentation</td><td>Charts, slides and presentation script</td></tr>
<tr><td>Dec 6 – 9</td><td>Presentation</td><td>Recorded a 4-minute presentation video at home (allowed by the instructor) and submitted it with the slides on Dec 6, before my Dec 9 session</td></tr>
<tr><td>Dec 9 – 15</td><td>Report and GitHub</td><td>This report and the GitHub repository</td></tr></table>

<h2>5. Source files</h2>
<p>All source code and result files are on GitHub: {GITHUB}. <code>collect/</code> collector, <code>mr/</code> MapReduce mappers/reducers and run scripts, <code>hadoop-conf/</code> cluster settings, <code>analysis/</code> charts, <code>results/</code> job outputs and timing logs. The raw data is not uploaded because of its size; it can be collected again with an API key.</p>
</body></html>"""
(OUT / "report.html").write_text(html, encoding="utf-8")
pdf = OUT / "Final_Report_정해찬_2023270679.pdf"
subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={pdf}", f"file://{OUT/'report.html'}"], capture_output=True)
print("saved", pdf, pdf.exists())
