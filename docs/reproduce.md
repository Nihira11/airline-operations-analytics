# Reproduce the analysis

The main release covers January–December 2025. The January pilot remains reproducible separately. Native Tableau authoring and publishing are manual; these scripts prepare and validate the data and analytical evidence.

## Environment

From the repository root, with Python 3.12 and `curl` available:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Only DuckDB is required for annual preparation, SQL analysis and verification. January static figures also require `requirements-visuals.txt`. Initial downloads and package installation need internet access. No database server, API key or cloud account is required for the analytical pipeline.

## Full-year workflow

```bash
.venv/bin/python src/run_year.py --year 2025
.venv/bin/python src/analyze_year.py --year 2025
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python src/verify_year.py --year 2025
```

1. **Acquire and prepare:** download missing monthly files from the official BTS archive; inventory all source records; check types, identities, flags, lookup joins and exports; combine the accepted months.
2. **Analyse:** open the annual database read-only, execute the ten shared analyses plus the monthly query, compare grouped totals with accepted counts, and reconcile category minutes against the typed monthly source records.
3. **Test:** run synthetic boundary/failure tests for eligibility, types, missingness, duplicate multiplicities, shared-route weighting and annual acceptance.
4. **Verify:** check preparation/analysis fingerprints and output hashes, report files, screenshot provenance, workbook package structure and local documentation links. This is an offline verification, not a new live browser test.

Verified monthly inputs are reused. Changed preparation recipes require rebuilding from verified sources; altered data hashes fail rather than being silently accepted. Read-only acceptance-SQL changes can revalidate otherwise unchanged prepared data. Downloads use two workers by default; monthly preparation is serial. Logs are in `data/processed/2025/.logs/`.

Keep at least **20 GB of free disk** for raw/prepared files and temporary exact-comparison work. The persistent project data currently occupies about 10 GB; temporary comparisons require additional space. The annual CSV is approximately 1.75 GB. Raw data, databases, extracts, environments and working support folders remain local and Git-ignored.

To repeat only annual combination after all months pass:

```bash
.venv/bin/python src/prepare_year.py --year 2025
```

## Outputs and checkpoints

| Output | Location |
| --- | --- |
| Raw monthly archives and CSVs | `data/raw/` |
| Validated monthly outputs | `data/processed/2025-01/` through `2025-12/` |
| Annual database, Parquet, Tableau CSV and daily CSV | `data/processed/2025/` |
| Eleven annual SQL result tables | [reports/2025/tables](../reports/2025/tables/) |
| Main case study and published screenshots | [reports/2025](../reports/2025/) |
| Source, quality, analysis and release evidence | `data/metadata/` |

Expected annual totals: **7,001,619 scheduled; 102,876 cancelled; 19,258 diverted; 6,879,484 eligible; 5,344,846 on time; 1,534,638 delayed**. One additional non-cancelled, non-diverted record lacks an arrival outcome. Rounded rates are 77.69%, 1.47% and 0.28%; delayed-flight median/P90 are 43/152 minutes. Nine source warnings remain explicitly flagged; no rows are removed.

The [data model](data_model.md) defines denominators and source-warning handling. The [annual quality record](../data/metadata/bts_2025_annual_quality.json) records exact typed CSV reconciliation, schema, coverage, provenance and output hashes.

## Tableau reproduction

Open the local annual `.twbx` package, or download the workbook from the [published annual view](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperations2025/01OperationsOverview) when downloads are enabled. The local annual package is too large for ordinary GitHub file storage and stays Git-ignored. Its source is `tableau/Airline Operations 2025.twb`; loose `.twb` sources retain machine-specific authoring paths and are not the portable download.

To rebuild the connection, use `data/processed/2025/tableau_flights.csv`, refresh the extract and set dates to 1 January–31 December 2025. Use a single flight-level source for all core sheets. Do not join the summary result tables onto flight rows. Keep eligibility, volume and rank filters local to their charts; shared filters are date, carrier, origin and destination.

See the [Tableau guide](tableau_guide.md) for calculations and the [publication validation](tableau_validation.md) for observed interactions, package checks, screenshots and presentation limitations.

The six default dashboard captures were downloaded from Tableau Public's native `.png` export endpoints at a requested 1200 × 900 dashboard size. [Capture provenance](../data/metadata/tableau_screenshot_capture.json) records URLs and hashes. Additional browser captures document the annual filtered states. Captures are dated 23 October 2026; live content may change after republishing.

## January pilot

Install the static-figure dependencies, then run:

```bash
.venv/bin/python -m pip install -r requirements-visuals.txt
.venv/bin/python src/run_january.py --reuse-prepared
```

Omit `--reuse-prepared` to repeat acquisition/preparation. The runner verifies cached source and preparation fingerprints, regenerates ten SQL analyses and two PNG/SVG figure pairs, runs preparation/analysis tests and verifies the January analytical release. The full test-discovery command above also includes annual tests.

January checkpoints: 539,747 scheduled; 522,269 eligible; 424,139 on time; 98,130 delayed; 16,312 cancelled; 1,166 diverted; 40/145-minute delayed median/P90. The [pilot report](../reports/2025-01/case_study.md) and [live January workbook](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperationsJanuary2025/01OperationsOverview) retain this scope.

## Recover from failures

- **Download failure:** rerun when the network is available. Partial ZIPs are not accepted.
- **Checksum/fingerprint mismatch:** identify the changed input and rerun its owning stage. Do not edit recorded hashes to force a pass.
- **Core quality failure:** inspect the failed check and source records. Documented retained warnings are distinct from unresolved failures.
- **Tableau mismatch:** reset shared filters, check full date coverage and extract freshness, then compare flight-count denominators. Empty low-volume heatmap/ranking panels can be expected after filtering.
