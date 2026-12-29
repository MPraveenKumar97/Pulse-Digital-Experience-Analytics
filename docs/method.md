# Pulse working notes

## Inputs and units

A metric is identified by site ID, timestamp, device and metric code. Stamp on a field row is the final day of the rolling 28-day period. Lab timestamps are the recorded audit times. Scope is page or origin for field readings and legacy or corrected for lab readings. Corrected runs have a matching recorded form factor.

All times are milliseconds. LCP measures when the largest visible content element renders. INP measures how quickly the page responds to interactions. CLS measures unexpected layout shifts and has no time unit. Other raw fields are first contentful paint (FCP), time to first byte (TTFB), total blocking time (TBT), speed index (SI) and time to interactive (TTI). Lab TBT is never used as a substitute for field INP.

## Selection and scoring

1. Keep page-level Chrome p75 values for all three metrics. Sample every 28 days backwards from 19 December 2026. Adjacent weekly reports otherwise overlap by 21 days. Each device has twelve spaced dates, beginning 14 February.
2. All good requires LCP ≤ 2500 ms, INP ≤ 200 ms and CLS ≤ 0.10. For severity take max(LCP / 4000, INP / 500, CLS / 0.25). Greater than one means poor. All other non-passing observations need improvement. Driver is the metric giving the maximum, with ties going to LCP then INP.
3. Require a complete current period and two consecutive prior periods. For each device, order the same eligible pages by severity, LCP, severity change since the preceding period, or mean severity over three periods. The mixed strategy keeps the first eight severity picks and adds two remaining non-poor pages with the highest change. It was explored after the initial comparison. Its score is 11 minus position. Break ties by stable site ID. Rank before rounding.
4. Freeze ten slots, then join the same page and device exactly 28 days ahead. The nine scored selection dates run from 11 April to 21 November. December's list has no known outcome. Missing outcomes stay blank. No replacement picks. All 90 historical picks per device and rule have outcomes.
5. Hit rate divides correct picks by evaluated picks. Coverage divides correct picks by all eligible observed poor outcomes. New means non-poor now and poor next. Repeated transitions by a page count again. Only compare totals within the same rule. These results describe the same historical sample used for exploration. A future test should freeze the rules, simulate actual publication delay and track unresolved cases.
6. For diagnostics, match runs by page, device and the 28 days ending on the field date. Compare the median of at least seven corrected lab runs with field p75. They measure different environments and percentiles. There are two matched dates. Lab-only differences are not proof of test errors.

## Power BI Desktop

Extract the entire folder on Windows. Open powerbi/Pulse.pbip in Power BI Desktop with project and enhanced report support. Refresh the model to load embedded data and save a working copy. No local file paths or credentials are needed. Four independent tables keep each page self-contained. Select a single device and rule before reading the queue, and sort position ascending. The first page's card pools selected rules if several are selected. For the dashboard's initial view choose mobile and Severity. The final page needs the December date selected to match the HTML comparison.

The semantic model contains Power Query M and DAX. Each import decompresses an embedded copy of the corresponding output CSV. To inspect expressions open powerbi/Pulse.SemanticModel/model.bim. The PBIP definition files passed JSON schema checks and the M queries parsed, but Desktop rendering and DAX execution require checking on Windows. If your Desktop build cannot load the project, import benchmark.csv, trends.csv, queue.csv and diagnostics.csv through Get Data. Use the measures in model.bim or use the tested offline dashboard.
