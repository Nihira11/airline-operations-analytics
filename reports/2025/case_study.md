# Airline reliability across 2025

[Explore the dashboards](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperations2025/01OperationsOverview) · [SQL result tables](tables/) · [Reproduce](../../docs/reproduce.md)

## Decision and scope

An airline operations team needs to prioritise disruption reviews and recovery planning. This project asks where disruptions were concentrated by date, origin, directional route and scheduled departure window.

The analysis covers **7,001,619 reported US domestic flights**, all 365 dates in 2025, 14 reporting carriers, 352 airports and 6,938 directional routes. The source is the [BTS Reporting Carrier On-Time Performance archive](https://transtats.bts.gov/PREZIP/). Reporting carriers are not necessarily the marketing brands passengers booked.

## Service outcomes

| Measure | 2025 result | Denominator |
| --- | --- | --- |
| Arrival on-time rate | 77.69%; 5,344,846 on time | 6,879,484 eligible arrivals |
| Cancelled | 1.47%; 102,876 flights | 7,001,619 scheduled records |
| Diverted | 0.28%; 19,258 flights | Scheduled records |
| Delayed arrivals | 1,534,638 | Eligible arrivals delayed at least 15 minutes |
| Median / P90 delay | 43 / 152 minutes | Delayed eligible arrivals |

Eligible arrivals exclude cancellations, diversions and one record without a recorded arrival outcome. Rates are computed from summed counts; annual quantiles are recomputed from flight-level delays.

## Findings and actions

**1. Review concentrated periods rather than treating the annual average as a constant.** September's on-time rate was 83.37%, compared with 71.11% in July, a 12.25 percentage-point gap. January 10 had the highest cancellation rate: 2,856 of 17,873 scheduled flights, or 15.98%. November 30 had the lowest arrival on-time rate: 53.11% of 20,700 eligible arrivals. Review station, dispatch and recovery records around these periods before assigning causes. A single year cannot establish recurring seasonality.

**2. Use rates and volumes together.** Among origins with at least 1,000 eligible arrivals, ASE recorded the lowest on-time rate: 65.64% across 7,207 eligible arrivals, including 2,476 delayed arrivals. DFW recorded 71.33% across 306,185 eligible arrivals and the largest delayed count, 87,789. ASE warrants a reliability review; DFW represents a much larger affected flight population. These are arrival outcomes grouped by departure airport, not a measure of airport responsibility.

**3. Investigate high-volume directional routes.** LGA–ORD had 3,379 delayed arrivals from 11,206 eligible arrivals; ORD–LGA followed with 3,327 from 11,176. Review both directions separately, including carrier and departure-time mix. The dashboard requires at least 500 eligible arrivals before ranking route delay counts.

**4. Examine late departure windows with their volumes.** Sunday flights scheduled at 19:00 local time recorded a 61.04% on-time rate across 58,201 eligible arrivals, the lowest qualifying weekday/hour cell. The highest cell, Thursday at 03:00, recorded 93.07% across only 101 eligible arrivals. Their different volumes and operating mixes matter; moving flights to an early slot is not an established intervention. Heatmap cells require at least 100 eligible arrivals.

**5. Plan explicitly for long delays.** A total of 231,272 arrivals were at least two hours late: 15.07% of delayed arrivals and 3.36% of eligible arrivals. Review recovery and reaccommodation procedures for this group. Passenger counts and connections would be needed to quantify passenger impact.

**6. Use reported categories to guide investigation.** Late aircraft accounted for 43,862,971 reported minutes (39.19%), followed by air carrier at 36,326,377 (32.45%). Together they contributed 71.64% of 111,934,625 category minutes. All delayed eligible arrivals have complete category fields. Multiple categories can contribute to one flight; category minutes differ slightly from total recorded arrival-delay minutes. Attribution does not establish underlying causality or preventable time.

![2025 Disruption Hotspots](dashboard_screenshots/02-disruption-hotspots.png)

## Airline comparisons need a defined population

The supplementary SQL compares carriers on shared directional routes and four-hour scheduled departure blocks, applying the same pooled weights within each carrier pair. For UA/WN, unadjusted on-time rates were 78.53% and 78.60%. Within 554 matched strata across 186 routes, point estimates were 79.19% and 71.04%. The matched population covers 25.08% of UA's and 11.43% of WN's eligible arrivals.

This illustrates sensitivity to comparison population. It is not a causal adjustment, significance test or global carrier league table; each pair has different overlap. The [comparison table](tables/common_route_comparisons.csv) includes coverage and minimum-volume flags.

## Delivery and validation

Python inventories the unchanged raw downloads; DuckDB validates and prepares flight-level tables and the 39-field Tableau input. All records are retained. Nine source anomalies are flagged, including missing/negative schedule durations and one missing arrival outcome. See the [data model](../../docs/data_model.md) for exact handling.

Eleven SQL result tables reconcile to the accepted annual dataset. Group totals, monthly totals, severity partitions, cause coverage and exported CSV rows are checked. Reported category minutes are independently compared with the typed monthly source records. [Analysis evidence](../../data/metadata/bts_2025_annual_analysis.json) records inputs, thresholds, checks and output hashes.

The three published dashboards provide operations monitoring, hotspot investigation and delay diagnostics with shared filters. [Publication validation](../../docs/tableau_validation.md) separates live checks from local package checks. Screenshots are native Tableau captures, not recreated figures.

This completes the descriptive analytics scope. No passenger, financial, independent weather or operational-log enrichment is available, and no prediction model or measured business improvement is claimed. The [January pilot](../2025-01/case_study.md) remains a separate historical checkpoint.
