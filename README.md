# Pulse · Digital experience analytics
[![Live Dashboard](https://img.shields.io/badge/Explore_Live_Dashboard-08776E?style=for-the-badge&logo=googlechrome&logoColor=white)](https://mpraveenkumar97.github.io/Pulse-Digital-Experience-Analytics/)
[![Project Report](https://img.shields.io/badge/Project_Report-B7472A?style=for-the-badge&logo=readme&logoColor=white)](docs/Pulse-Report.pdf)
[![Jupyter Notebook](https://img.shields.io/badge/Jupyter_Notebook-F37626?style=for-the-badge&logo=jupyter&logoColor=white)](Pulse.ipynb)

**If a support team could review ten homepages every four weeks, which ones should it choose?**

I compared five triage rules on UK university websites. One rule got 79 of its 90 mobile picks right, yet it caught only one of the 17 new problems. That distinction matters when a team has to decide between following up on known issues and looking for emerging ones.

[Read the three-page report](docs/Pulse-Report.pdf) · [Explore the notebook](Pulse.ipynb) · [Review the SQL](sql/pulse.sql) · [December queue](output/queue.csv)

![Pulse dashboard showing mobile results and five triage rules](docs/overview.png)

### Try it in two minutes

Download and extract this repository. Open **docs/index.html** in a browser. Select Slowest and compare it with Severity. Open the review queue, pick a page to see its history, or download the ten selected rows. Switch to desktop and see how the result changes. All data is embedded. No sign-in or live connection is needed.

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

[University Web Rankings by ibrouos](https://github.com/ibrouos/uni-website-rankings/tree/76cf3aaa61e65c774ed522f68d977ac92418f213) is the pinned public source. See its [methodology](https://github.com/ibrouos/uni-website-rankings/blob/76cf3aaa61e65c774ed522f68d977ac92418f213/README.md), [CrUX History API](https://developer.chrome.com/docs/crux/history-api) and [threshold definitions](https://web.dev/articles/defining-core-web-vitals-thresholds). The included Parquet is a derived table of measurements. Attribution stays with the source. No rights over the original archive are claimed.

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
python run.py
python verify.py
```

The included dataset supports offline analysis after installation. To start from the original source, run `python extract.py` with internet access before running the analysis. It reads a fixed commit. Rebuilding overwrites generated CSVs, the dashboard and Power BI definition files. Save customised copies elsewhere. The PDF, screenshots and walkthrough are static.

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

Built with AI assistance for code, testing and documentation. This personal project uses public data and a hypothetical support decision.
