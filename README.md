# Pulse · Digital experience analytics
[![Live Dashboard](https://img.shields.io/badge/Explore_Live_Dashboard-08776E?style=for-the-badge&logo=googlechrome&logoColor=white)](https://mpraveenkumar97.github.io/Pulse-Digital-Experience-Analytics/)
[![Project Report](https://img.shields.io/badge/Project_Report-B7472A?style=for-the-badge&logo=readme&logoColor=white)](docs/Pulse-Report.pdf)
[![Jupyter Notebook](https://img.shields.io/badge/Jupyter_Notebook-F37626?style=for-the-badge&logo=jupyter&logoColor=white)](Pulse.ipynb)

## Ten reviews every four weeks. Which pages should a support team check?

I tested five ways of choosing UK university homepages for review. Ranking mobile pages by their worst performance metric got **79 of 90 picks right (87.8%)**. But the same rule caught only **one of 17 new problems**.

Just 18 different pages filled those 90 slots. If I were running this queue, I would check for existing cases before opening another ticket and test a separate alert for new issues.

[Open the Power BI project folder](powerbi/) · [Review the SQL](sql/pulse.sql) · [Download the December queue](output/queue.csv)

## Power BI report

![Power BI mobile review comparison showing five rules and nine selection dates](docs/pulse-bi/01-review.png)

**Why does the card show 67.3%?** The screenshot combines all five mobile rules, with 303 hits across 450 picks. Select **mobile → Severity** to see the single-rule result of 87.8%. Rules can pick the same page.

<details>
<summary><b>02 · Which part of the mobile experience needs attention?</b></summary>

In the 28 days ending 19 December 2026, 12 of 112 pages met all three targets. On 92 pages, the 75th percentile for response time exceeded 200 ms.

![Mobile visitor experience and trends in loading, response and layout](docs/pulse-bi/02-experience.png)

</details>

<details>
<summary><b>03 · What should someone investigate first?</b></summary>

The London School of Economics and Political Science ranked second by severity. Its largest content loaded in 3.62 seconds at the 75th percentile. Layout shift reached 0.40, well above the poor threshold of 0.25. I would start by reproducing that movement.

![December mobile review list with the driver and severity of each selection](docs/pulse-bi/03-priorities.png)

</details>

<details>
<summary><b>04 · When do lab tests and real visits disagree?</b></summary>

For 84 of 111 matched mobile pages, median lab loading exceeded four seconds while the real-user 75th percentile stayed at or below four seconds. The two measurements cover different conditions.

![December paired mobile measurements from Lighthouse and Chrome users](docs/pulse-bi/04-lab.png)

</details>

**Open in Power BI Desktop** — Download and extract the full repository. Keep both project folders next to `powerbi/Pulse.pbip`. Open that file and choose **Home → Refresh**. The report uses embedded CSV snapshots and works independently of the Python setup.

### Try the interactive dashboard

[Open the browser dashboard](https://mpraveenkumar97.github.io/Pulse-Digital-Experience-Analytics/) or open `docs/index.html` locally. Compare Slowest with Severity, inspect a page’s history and download the ten picks. The browser dashboard and the Power BI report use the same analysis.

<details>
<summary>Preview the browser dashboard</summary>

![Interactive browser view with the Severity rule selected](docs/overview.png)

</details>

### What I found

Across nine rounds, each rule chose ten pages per device. A hit means at least one Core Web Vital was poor in the next 28 days.

| Mobile rule | Hits out of 90 | Different pages | New problems caught out of 17 |
|---|---:|---:|---:|
| Worst current metric relative to its poor threshold | 79 | 18 | 1 |
| Three-period average severity | 74 | 17 | 5 |
| Eight highest severity plus two watch slots | 62 | 30 | 0 |
| Slowest loading | 51 | 21 | 3 |
| Biggest increase in severity | 37 | 50 | 2 |

Of 1,000 eligible mobile page-periods, 99 had a poor outcome. Severity captured 79 of those 99. The 90 picks included 72 repeat selections. I would check for an active case before opening a new one. The sample of 17 new problems is too small to declare an early-warning winner.

**Another useful check** · In December, 91 of 111 matched mobile pages had a median lab load time above four seconds. Only seven had a real-user p75 above four seconds. Controlled tests are useful for reproducing symptoms. They cannot tell us exactly what a customer experienced.

### Data and scope

[University Web Rankings by ibrouos](https://github.com/ibrouos/uni-website-rankings/tree/76cf3aaa61e65c774ed522f68d977ac92418f213) is the pinned public source. See its [methodology](https://github.com/ibrouos/uni-website-rankings/blob/76cf3aaa61e65c774ed522f68d977ac92418f213/README.md), [CrUX History API](https://developer.chrome.com/docs/crux/history-api) and [threshold definitions](https://web.dev/articles/defining-core-web-vitals-thresholds). The extraction script creates a local Parquet table from the source archive. Attribution stays with the source. No rights over the original archive are claimed.

- 59,933 Lighthouse runs from June 2025 through December 2026 supply 359,598 metric readings.
- 10,936 CrUX device-window summaries from January through December 2026 supply 54,672 readings after eight missing values are omitted.
- Total volume is **414,270 metric readings across 70,869 source observations**. They are neither individual visits nor independent customers.
- The replay uses 2,672 complete, spaced page-device windows across 112 homepages. Five origin-level sites are excluded. Lab results never enter the ranking. The earlier runner used unreliable desktop emulation, so only corrected tests enter the paired comparison.

This is a historical simulation of review capacity. The pages are public examples. There are no client relationships, actual tickets, visitor counts, conversion data, geographic breakdown of visitors or interventions in this dataset. Repeated pages, reporting lag, threshold choices and the single sector limit generalisation.

### Reproduce on Windows

Open Anaconda Prompt in the extracted project directory containing run.py. Python 3.12 is recommended.

```bat
conda create -n pulse python=3.12 -y
conda activate pulse
python -m pip install -r requirements.txt
python extract.py
python run.py
python verify.py
```

The first extraction needs internet access. After that, skip `python extract.py` if `data/measurements.parquet` is already present. Keep the generated dataset local. Save any customised reports elsewhere before running `python run.py`, which regenerates the CSVs, HTML dashboard and Power BI files. The screenshots and PDF are static.

### Project map

| File or folder | Purpose |
|---|---|
| data/measurements.parquet | Long-format readings, site ID, site name, date or timestamp, device and scope |
| extract.py | Fetch the pinned archive and normalise its JSON and JSONL records |
| sql/pulse.sql | Build a panel, rank eligible pages and then join next-period outcomes |
| run.py and build.py | Execute DuckDB SQL, audit results with pandas and embed snapshots |
| Pulse.ipynb | Worked analysis and capacity sensitivity |
| output/ | History, trends, rankings, queue, reach, audits, diagnostics and backtest CSVs |
| powerbi/Pulse.pbip | Four-page editable Power BI project with embedded CSV imports and DAX |
| docs/method.md | Field dictionary, formulas, assumptions and Power BI instructions |

ChatGPT assisted with data sourcing, coding, analysis and documentation. I reran the pipeline locally and checked the four report pages in Power BI Desktop. This personal project uses public data and a hypothetical support decision.
