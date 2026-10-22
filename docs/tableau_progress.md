# Tableau progress — 23 October 2026

The January portfolio workbook is `tableau/Airline Operations January 2025.twbx`. One downloadable package contains 14 worksheets and three dashboards:

- 01 Operations Overview
- 02 Disruption Hotspots
- 03 Delay Diagnostics

The user-authored source remains locally at `tableau/Airline Operations January 2025.twb`. The packaged workbook replaces the earlier `- lilac.twb` source file in GitHub. Its archive passes CRC verification and includes one Hyper extract and ten images; all extract and dashboard bitmap references resolve within the package. These structural checks do not replace reopening it in Tableau or testing interactions.

## Tableau Public publication

The [January workbook is published on Tableau Public](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperationsJanuary2025/01OperationsOverview). On 23 October 2026, the public page was opened without signing in and showed only these three dashboard navigation tabs: Operations Overview, Disruption Hotspots, and Delay Diagnostics. The worksheet tabs are hidden. The README provides a prominent live link and each screenshot opens the same three-dashboard workbook. The sharing URL omits the publishing-only `?publish=yes` parameter.

This confirms public access and dashboard-tab visibility; it is not a complete automated interaction test. With combined filters, a population with no matching flights produces empty charts: for example, the January data contains no B6 flights from AMA. Keep this distinct from a rendering failure when checking filters.

## Dashboard screenshots

The user captured the three complete, unfiltered dashboards. They are stored in [dashboard_screenshots](../reports/2025-01/dashboard_screenshots/) and displayed in the README:

- `01-operations-overview.png`: 539,747 scheduled flights, 81.21% on-time arrivals, 3.02% cancellations, and 0.22% diversions.
- `02-disruption-hotspots.png`: origin and route comparisons with their minimum volumes, and the weekday/hour heatmap.
- `03-delay-diagnostics.png`: 40-minute median and 145-minute P90 among eligible delayed arrivals, severity counts, and reported delay-category minutes.

The diagnostics screenshot confirms the causes axis is labelled Reported Delay Minutes. Screenshots document appearance and the displayed values; they do not verify filter behaviour.

## Authoring notes

The heatmap uses weekday names from `DATENAME('weekday', [Flight Date])`. Sunday at 20:00 was checked against SQL: 3,262 eligible arrivals, 2,208 on-time arrivals, and 67.69%. A worksheet-only table calculation filter, `LOOKUP(SUM([Eligible Arrival Count]), 0) >= 100`, hides low-volume marks; Show Empty Columns retains all 24 hour headers. The heatmap uses rose for lower rates and violet for higher rates, with a colour range that adjusts with filters as explained in the footer.

The causes chart displays summed minutes using Measure Names and Measure Values. Its category order is manual and does not automatically rerank when filters change. These final manual choices supersede the original guide's sequential heatmap and category-share chart instructions.

## Remaining manual checks

1. Reopen the packaged workbook in Tableau and verify the extract and dashboard images load.
2. Test airline, date, origin, destination, and combined filters across all three dashboards. Keep chart-specific eligibility, volume, band, and rank filters local.
3. Reset shared dropdowns to All and dates to 1–31 January 2025. Recheck the overview totals and the 40/145 minute cards, then save.
4. After future changes, republish under the same Tableau Public workbook name and check that all three dashboard tabs remain accessible.

Use plain one-line commit messages without type prefixes; push only when authorized.
