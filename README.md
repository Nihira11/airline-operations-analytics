# Airline Operations Analytics

**Where are flight disruptions concentrated, and which routes, airports and departure windows warrant operational review?**

**7.0 million US domestic flight records. Three interactive dashboards. Reproducible Python and SQL analysis.**

**[Explore the 2025 dashboards →](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperations2025/01OperationsOverview)** · [January pilot](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperationsJanuary2025/01OperationsOverview) · [Read the case study](reports/2025/case_study.md)

[![2025 Airline Operations dashboard](reports/2025/dashboard_screenshots/01-operations-overview.png)](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperations2025/01OperationsOverview)

## 2025 at a glance

| Scheduled flights | Arrival on time | Cancelled | Diverted | Delayed-arrival median / P90 |
| --- | --- | --- | --- | --- |
| 7,001,619 | 77.69% | 1.47% | 0.28% | 43 / 152 minutes |

On time means under 15 minutes late among eligible arrivals. Cancellation/diversion rates use scheduled flights; delay quantiles use eligible arrivals delayed at least 15 minutes.

## What the analysis found

- **Monthly variation:** September recorded 83.37% on time; July recorded 71.11%.
- **Hotspots:** ASE had the lowest qualifying origin on-time rate (65.64%); DFW had the most delayed arrivals (87,789). LGA–ORD led routes with 3,379.
- **Delay severity:** 231,272 arrivals were at least two hours late. Late-aircraft and air-carrier categories contributed 71.64% of reported category minutes.

## Dashboards

All three dashboards share airline, date, origin and destination filters.

| Dashboard | Focus | Preview |
| --- | --- | --- |
| [Operations Overview](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperations2025/01OperationsOverview) | KPIs, daily trends and carrier comparisons | [Screenshot](reports/2025/dashboard_screenshots/01-operations-overview.png) |
| [Disruption Hotspots](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperations2025/02DisruptionHotspots) | Origin reliability, route delay volume and departure windows | [Screenshot](reports/2025/dashboard_screenshots/02-disruption-hotspots.png) |
| [Delay Diagnostics](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperations2025/03DelayDiagnostics) | Median/P90, severity bands and reported delay minutes | [Screenshot](reports/2025/dashboard_screenshots/03-delay-diagnostics.png) |

Download the annual workbook through Tableau Public when enabled; its 367 MiB package stays outside Git. The [January package](tableau/Airline%20Operations%20January%202025.twbx) is included here.

## Approach and tools

**Python → DuckDB / SQL → Tableau Public.** Twelve monthly downloads feed validated flight-level tables. Eleven SQL analyses cover weighted rates, rankings, departure windows, severity, reported categories and shared-route carrier comparisons.

Checks confirm 365 dates, **zero removed records and zero duplicate flight IDs**. Nine source warnings remain documented. See the [data model](docs/data_model.md), [quality record](data/metadata/bts_2025_annual_quality.json) and [analysis evidence](data/metadata/bts_2025_annual_analysis.json).

## Reproduce

With Python 3.12 and `curl`, from the repository root:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python src/run_year.py --year 2025
.venv/bin/python src/analyze_year.py --year 2025
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python src/verify_year.py --year 2025
```

Downloads and prepared data require several gigabytes and stay outside Git. See [reproduction instructions](docs/reproduce.md) for cached builds and the January pilot.

## Project files

| Folder | Contents |
| --- | --- |
| `src/`, `sql/` | Acquisition, preparation, analysis and verification |
| `data/metadata/` | Provenance, field definitions, checksums and acceptance records |
| `reports/2025/` | Main case study, SQL result tables and published dashboard captures |
| `reports/2025-01/` | January pilot findings and figures |
| `tableau/` | User-authored workbooks, image assets and design references |
| `docs/`, `tests/` | Methods, reproduction, Tableau guidance and automated checks |

**Source and limits:** [US DOT / BTS](https://transtats.bts.gov/PREZIP/), January–December 2025. Observational comparisons do not establish causality, recurring seasonality, financial impact or predictive performance. See [publication checks and presentation notes](docs/tableau_validation.md).
