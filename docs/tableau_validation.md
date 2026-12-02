# Tableau publication validation

Reviewed **23 October 2026**. This record separates rendered/interactive evidence from offline checks; it does not claim every possible filter combination or a Tableau Desktop package reopen.

## Published workbooks

| Scope | Live workbook | Default checkpoints |
| --- | --- | --- |
| 2025 main release | [Airline Operations 2025](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperations2025/01OperationsOverview) | 7,001,619 flights; 77.69% on time; 1.47% cancelled; 0.28% diverted; delayed median/P90 43/152 min |
| January pilot | [Airline Operations January 2025](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperationsJanuary2025/01OperationsOverview) | 539,747 flights; 81.21% on time; 3.02% cancelled; 0.22% diverted; delayed median/P90 40/145 min |

Both public views render without signing in. Each exposes the three dashboard tabs: Operations Overview, Disruption Hotspots and Delay Diagnostics. The annual URL is separate from the January URL; the README uses the annual release as the main entry point.

## Screenshots and numerical review

Three native Tableau PNG exports were captured for each period at a requested dashboard size of 1200 × 900, plus Tableau's branding footer. These are actual published views, not generated mockups or recreated charts:

- [Annual captures](../reports/2025/dashboard_screenshots/)
- [January captures](../reports/2025-01/dashboard_screenshots/)
- [Capture URLs and SHA-256 hashes](../data/metadata/tableau_screenshot_capture.json)

The annual overview's four KPIs and diagnostics' 43/152-minute cards agree with SQL. All six displayed severity counts and five reported-category totals agree with the annual result tables. The hotspot origin and route lists match the qualifying SQL rankings: ASE leads the lowest-rate origins at 65.64%, and LGA–ORD leads delayed volume at 3,379. The heatmap range agrees with qualifying SQL cells, from 61.04% to 93.07%.

## Interaction review

A separate headless Chrome session loaded the actual published annual workbook. The airline filter was selected through the visible dropdown, then carried across dashboard tabs. With **AA** selected:

| Measure | Display and SQL |
| --- | --- |
| Scheduled flights | 973,653 |
| Arrival on time | 74.29% |
| Cancellation / diversion rates | 1.82% / 0.32% |
| Delayed-arrival median / P90 | 46 / 167 minutes |

Selecting 1–31 January inside the annual workbook reproduces the pilot's 539,747 flights, 81.21% on-time rate and 40/145-minute delay cards. Additional origin, destination, combined-filter and January-within-annual checks are recorded with their evidence in the [publication check record](../data/metadata/tableau_public_validation.json). Filtered captures are in [annual QA evidence](../reports/2025/qa/). Low-volume origin/route rankings and heatmap cells can legitimately disappear after a narrow filter; this is distinct from a failed render.

## Package and repository checks

The local January and annual `.twbx` files are inspected as ZIP packages: CRC, three dashboard names, worksheet inventory, embedded Hyper extracts and bitmap references. The annual extract is separate from the January extract. These are structural portability checks; they do not establish that the package was reopened in Tableau Desktop.

The January package remains in Git. The approximately 367 MiB annual package and native extracted support folder stay local and Git-ignored. Loose `.twb` sources retain authoring-machine paths; use a packaged workbook for portable use. `src/verify_year.py` checks accepted data/code/output hashes, report links, screenshot provenance and available workbook packages offline.

## Presentation limitations and exact fixes

The analysis is delivered, with these presentation issues visible in the published version:

1. **Cancellation-axis clipping under filters.** The daily cancellation axis is fixed at 20%. This covers the unfiltered annual maximum, but AA reaches **28.20% on 9 January**. In the Daily Cancellations worksheet, right-click the percentage axis → Edit Axis → change the range to **Automatic**, retaining zero. Republish and test AA again. The KPI and stored data are correct; the current bar is visually clipped.
2. **Cause order is manual.** The annual default order is largest first, but it does not rerank under filters. For HA, air-carrier minutes exceed late-aircraft minutes while the displayed order remains late aircraft first. Dynamic ordering needs a dedicated long-format cause source: `Delay Cause` and `Delay Minutes`, sorted descending by SUM minutes. Pivot only a separate causes source and reconnect the shared filters; do not pivot the source used by the other dashboards or duplicate flight denominators.
3. **Small layout/copy polish.** Use monthly major date ticks and remove dense vertical grid lines from annual daily charts. Widen the median-card label to display “Median Arrival Delay” fully in native PNG exports. Give the P90 value and unit enough room for decimal quantiles (AA/JFK–LAX produces 216.1 minutes and wraps the label). Correct “aarivals” → “arrivals” and “cuase” → “cause” in the diagnostics subtitle/footer. These do not change the calculations.

These native authoring changes have not been silently applied or republished. No claim of automatic cause reranking, unclipped filtered cancellation bars or exhaustive interaction coverage is made.
