# Nationwide Apartment Sale Prices in Korea with Hadoop MapReduce

DCCS 410 Big Data Distributed Processing System, final project — Haechan Jeong (2023270679)

MOLIT apartment sale records (data.go.kr Open API), 2016–2025, all districts → HDFS → three Hadoop Streaming jobs in Python.

| Folder | What's inside |
|---|---|
| `collect/` | Open API collector (2 APIs for the daily limit, 4 threads, resumable) and its run loop |
| `mr/` | `prep.py` (merge + clean), mappers/reducers for Jobs 1–3, in-mapper combining version, `run_job.sh`, speed tests |
| `hadoop-conf/` | single-node cluster settings (HDFS + YARN) |
| `analysis/` | charts, slides and report builders |
| `results/` | job outputs (`job1.tsv` …), timing logs, charts in `results/fig/` |

## Run
```bash
echo "<service key>" > .servicekey
collect/run.sh                 # collect (resumes next day when the daily limit is reached)
source hadoop-env.sh           # JAVA_HOME, HADOOP_CONF_DIR
hdfs namenode -format          # first time only
hdfs --daemon start namenode; hdfs --daemon start datanode
yarn --daemon start resourcemanager; yarn --daemon start nodemanager
./run_all.sh                   # prep → HDFS → Jobs 1–3 → speed tests → charts
```

| Job | Key → value | Result |
|---|---|---|
| 1 | (province, month) → price per m² | average price per m² |
| 2 | (district, month) → 1 | number of sales |
| 3 | district → (year, price per m²) | % change 2016 → 2025, top/bottom 10 |

Raw data is not included (size); it can be collected again with an API key.
