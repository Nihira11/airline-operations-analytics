"""Combine twelve independently validated months into a Tableau-compatible year.

Preserve the monthly inputs and exact January Tableau column names and types.
Annual CSV rows are copied byte-for-byte from verified monthly exports, then
reconciled as typed multisets with those inputs before publication.
"""

import argparse
from datetime import date
import json
from pathlib import Path
import shutil
import tempfile

import duckdb

from acquire_bts import ROOT, sha256, write_json
from prepare_data import output_reconciliation


COUNT_FIELDS = ["scheduled_flight_count", "cancelled_flight_count", "diverted_flight_count",
                "eligible_arrival_count", "on_time_arrival_count", "delayed_arrival_count"]


class StaleMonthlyPreparation(ValueError):
    """Verified source/output files exist, but their preparation recipe changed."""


def revalidate_checks_if_only_rules_changed(year, month):
    """Re-run changed read-only acceptance SQL without rebuilding unchanged data.

    Transformation, typing or dependency changes still require a full rebuild.
    Every stored output and raw source checksum is verified before revalidation.
    """
    metadata = ROOT / "data/metadata"
    quality_path = metadata / f"bts_{year}_{month:02d}_quality.json"
    report = json.loads(quality_path.read_text())
    changed = [item for item in report["build_inputs"]
               if sha256(ROOT / item["path"]) != item["sha256"]]
    if len(changed) != 1 or changed[0]["path"] != "sql/03_quality_checks.sql":
        return False
    manifest = json.loads((metadata / f"bts_{year}_{month:02d}_manifest.json").read_text())
    if report["period"] != f"{year}-{month:02d}" or manifest["period"] != report["period"]:
        raise ValueError("Period mismatch during quality-rule revalidation")
    for item in report["output_files"]:
        if sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(f"Prepared file changed: {item['path']}")
    source = next(item for item in manifest["members"] if item["path"].endswith(".csv"))
    if sha256(ROOT / source["path"]) != source["sha256"] or source["sha256"] != report["source_csv_sha256"]:
        raise ValueError("Raw source changed during quality-rule revalidation")
    database = ROOT / "data/processed" / f"{year}-{month:02d}" / "airline_operations.duckdb"
    with duckdb.connect(str(database), read_only=True) as connection:
        connection.execute("SET threads=1")
        checks = dict(connection.execute((ROOT / "sql/03_quality_checks.sql").read_text()).fetchall())
        rows = connection.execute("SELECT count(*) FROM analytics.flights").fetchone()[0]
        checks["row_count_difference_from_acquisition"] = abs(rows - manifest["row_count"])
        checks["joined_export_row_count_difference"] = abs(
            connection.execute("SELECT count(*) FROM analytics.tableau_flights").fetchone()[0] - rows)
        checks["records_outside_requested_month"] = connection.execute(
            "SELECT count(*) FROM analytics.flights WHERE flight_year != ? OR flight_month != ?",
            [year, month]).fetchone()[0]
    failures = {name: value for name, value in checks.items() if value}
    if failures:
        raise ValueError(f"Updated quality rules failed for {year}-{month:02d}: {failures}")
    rule_hash = sha256(ROOT / "sql/03_quality_checks.sql")
    report.setdefault("quality_rule_revalidations", []).append({
        "previous_rules_sha256": changed[0]["sha256"], "rules_sha256": rule_hash,
        "method": "Read-only SQL checks against checksum-verified prepared tables",
        "rows_altered": 0,
    })
    changed[0]["sha256"] = rule_hash
    report["quality_checks"] = checks
    write_json(quality_path, report)
    validate_month(year, month)
    return True


def validate_month(year, month):
    period = f"{year}-{month:02d}"
    metadata = ROOT / "data/metadata"
    quality_path = metadata / f"bts_{year}_{month:02d}_quality.json"
    manifest_path = metadata / f"bts_{year}_{month:02d}_manifest.json"
    report = json.loads(quality_path.read_text())
    manifest = json.loads(manifest_path.read_text())
    if report.get("period") != period or manifest.get("period") != period:
        raise ValueError(f"Incorrect period for {period}")
    if report.get("status") not in {"passed", "passed_with_warnings"}:
        raise ValueError(f"Monthly quality has not passed: {period}")
    if report["rows_removed"] or report["cleaned_rows"] != manifest["row_count"]:
        raise ValueError(f"Monthly row preservation failed: {period}")
    if any(report["quality_checks"].values()):
        raise ValueError(f"Monthly quality violations: {period}")
    if not report.get("source_null_counts_preserved"):
        raise ValueError(f"Monthly missingness preservation not verified: {period}")
    for item in report["output_files"]:
        path = ROOT / item["path"]
        if not path.exists() or sha256(path) != item["sha256"]:
            raise ValueError(f"Prepared file changed or is missing: {path}")
    for item in report["build_inputs"]:
        if sha256(ROOT / item["path"]) != item["sha256"]:
            raise StaleMonthlyPreparation(f"Monthly build input changed; review/rebuild {period}: {item['path']}")
    source = next(item for item in manifest["members"] if item["path"].endswith(".csv"))
    if report["source_csv_sha256"] != source["sha256"]:
        raise ValueError(f"Monthly source hashes disagree: {period}")
    if sha256(ROOT / source["path"]) != source["sha256"]:
        raise ValueError(f"Raw monthly CSV changed: {period}")
    schema = json.loads((metadata / f"bts_{year}_{month:02d}_curated_schema.json").read_text())
    return {"period": period, "report": report, "schema": schema,
            "quality_path": quality_path, "manifest_path": manifest_path,
            "directory": ROOT / "data/processed" / period}


def concatenate_csv(paths, destination):
    """Keep the header once and preserve all remaining CSV bytes in month order."""
    expected_header = None
    with destination.open("wb") as target:
        for path in paths:
            with path.open("rb") as source:
                header = source.readline()
                if expected_header is None:
                    expected_header = header
                    target.write(header)
                elif header != expected_header:
                    raise ValueError(f"Tableau CSV header mismatch: {path}")
                shutil.copyfileobj(source, target, length=1024 * 1024)


def summary(connection, relation):
    row = connection.execute("SELECT " + ", ".join(
        f"sum({name})::BIGINT" for name in COUNT_FIELDS
    ) + f" FROM {relation}").fetchone()
    return dict(zip(COUNT_FIELDS, row))


def build(year):
    months = [validate_month(year, month) for month in range(1, 13)]
    expected_rows = sum(item["report"]["cleaned_rows"] for item in months)
    first_schema = months[0]["schema"]["analytics_fields"]
    if any(item["schema"]["analytics_fields"] != first_schema for item in months):
        raise ValueError("Monthly analytical schemas differ; review before combining")
    output_dir = ROOT / "data/processed" / str(year)
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Combining {expected_rows:,} validated records from all twelve months", flush=True)
    with tempfile.TemporaryDirectory(prefix=f".build-{year}-", dir=output_dir.parent) as temporary:
        work = Path(temporary)
        database = work / "airline_operations.duckdb"
        with duckdb.connect(str(database)) as connection:
            connection.execute("SET enable_progress_bar=false")
            connection.execute("SET threads=2")
            connection.execute("SET memory_limit='1GB'")
            connection.execute("SET preserve_insertion_order=true")
            connection.execute("CREATE SCHEMA analytics")
            parquet_paths = [str(item["directory"] / "flights.parquet") for item in months]
            connection.execute("CREATE TABLE analytics.flights AS SELECT * FROM read_parquet(?)",
                               [parquet_paths])
            monthly_tables = []
            expected_tableau_schema = None
            for month, item in enumerate(months, 1):
                # Read the exact prepared relation, avoiding CSV type inference.
                monthly_database = item["directory"] / "airline_operations.duckdb"
                database_literal = "'" + str(monthly_database).replace("'", "''") + "'"
                connection.execute(f"ATTACH {database_literal} AS month_{month} (READ_ONLY)")
                table = f"month_{month}.analytics.tableau_flights"
                fields = connection.execute(f"DESCRIBE {table}").fetchall()
                current = [(row[0], row[1]) for row in fields]
                if expected_tableau_schema is None:
                    expected_tableau_schema = current
                elif current != expected_tableau_schema:
                    raise ValueError(f"Tableau field names or types changed in {item['period']}")
                monthly_tables.append(table)
            connection.execute("CREATE TABLE analytics.tableau_flights AS " +
                               " UNION ALL ".join(f"SELECT * FROM {table}" for table in monthly_tables))
            observed = connection.execute("""
                SELECT count(*), count(DISTINCT flight_id), min(flight_date), max(flight_date),
                       count(DISTINCT flight_date), count(DISTINCT month(flight_date))
                FROM analytics.flights
            """).fetchone()
            expected_days = (date(year + 1, 1, 1) - date(year, 1, 1)).days
            if observed != (expected_rows, expected_rows, date(year, 1, 1),
                            date(year, 12, 31), expected_days, 12):
                raise ValueError(f"Annual record identity or calendar coverage failed: {observed}")
            monthly_totals = {name: sum(item["report"]["summary_counts"][name] for item in months)
                              for name in COUNT_FIELDS}
            if summary(connection, "analytics.flights") != monthly_totals:
                raise ValueError("Annual flight totals differ from validated monthly totals")
            if summary(connection, "analytics.tableau_flights") != monthly_totals:
                raise ValueError("Annual Tableau totals differ from validated monthly totals")
            missing_outcomes = connection.execute("""
                SELECT count(*) FROM analytics.flights
                WHERE NOT is_cancelled AND NOT is_diverted AND arrival_delay_minutes IS NULL
            """).fetchone()[0]
            if (monthly_totals["scheduled_flight_count"] - monthly_totals["cancelled_flight_count"]
                    - monthly_totals["diverted_flight_count"] !=
                    monthly_totals["eligible_arrival_count"] + missing_outcomes):
                raise ValueError("Annual eligible, missing-outcome and disrupted populations do not reconcile")
            difference = connection.execute("""
                SELECT count(*) FROM (
                    (SELECT flight_id FROM analytics.flights EXCEPT ALL SELECT flight_id FROM analytics.tableau_flights)
                    UNION ALL
                    (SELECT flight_id FROM analytics.tableau_flights EXCEPT ALL SELECT flight_id FROM analytics.flights)
                )
            """).fetchone()[0]
            if difference:
                raise ValueError("Annual Tableau and flight identities differ")
            tableau_csv = work / "tableau_flights.csv"
            concatenate_csv([item["directory"] / "tableau_flights.csv" for item in months], tableau_csv)
            print("Verifying annual CSV against the typed monthly Tableau records", flush=True)
            exported_rows = output_reconciliation(connection, "analytics.tableau_flights", tableau_csv, "csv")
            if exported_rows != expected_rows:
                raise ValueError("Annual export row count differs")
            connection.execute("""
                CREATE VIEW analytics.daily_operations AS
                SELECT flight_date, reporting_airline,
                    sum(scheduled_flight_count) AS scheduled_flights,
                    sum(cancelled_flight_count) AS cancelled_flights,
                    sum(diverted_flight_count) AS diverted_flights,
                    sum(eligible_arrival_count) AS eligible_arrivals,
                    sum(on_time_arrival_count) AS on_time_arrivals,
                    sum(delayed_arrival_count) AS delayed_arrivals,
                    sum(positive_arrival_delay_minutes) AS positive_arrival_delay_minutes
                FROM analytics.flights GROUP BY flight_date, reporting_airline
            """)
            connection.execute("COPY (SELECT * FROM analytics.daily_operations ORDER BY flight_date, reporting_airline) TO ? (HEADER true)", [str(work / "daily_operations.csv")])
            connection.execute("COPY (SELECT * FROM analytics.flights ORDER BY flight_date, flight_id) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)", [str(work / "flights.parquet")])
            monthly_rows = connection.execute("""
                SELECT month(flight_date) AS month, count(*) AS scheduled_flights,
                    sum(cancelled_flight_count)::BIGINT AS cancellations,
                    sum(diverted_flight_count)::BIGINT AS diversions,
                    sum(eligible_arrival_count)::BIGINT AS eligible_arrivals,
                    sum(on_time_arrival_count)::BIGINT AS on_time_arrivals,
                    sum(delayed_arrival_count)::BIGINT AS delayed_arrivals
                FROM analytics.flights GROUP BY 1 ORDER BY 1
            """).fetchall()
            median, p90 = connection.execute("""
                SELECT median(arrival_delay_minutes), quantile_cont(arrival_delay_minutes, 0.9)
                FROM analytics.flights WHERE is_arrival_eligible AND arrival_delay_minutes >= 15
            """).fetchone()
            inventory = connection.execute("""
                SELECT count(DISTINCT reporting_airline), count(DISTINCT route),
                    (SELECT count(DISTINCT airport) FROM (
                        SELECT origin_airport AS airport FROM analytics.flights
                        UNION ALL SELECT destination_airport FROM analytics.flights
                    ))
                FROM analytics.flights
            """).fetchone()
            worst_cancellation_day = connection.execute("""
                SELECT flight_date, sum(cancelled_flights)::DOUBLE / sum(scheduled_flights) AS rate
                FROM analytics.daily_operations GROUP BY flight_date
                ORDER BY rate DESC, flight_date LIMIT 1
            """).fetchone()
            report = {
                "period": str(year), "status": "passed_with_warnings" if any(
                    item["report"]["source_measurement_issues"] for item in months
                ) else "passed", "months": 12,
                "date_min": str(observed[2]), "date_max": str(observed[3]), "date_count": observed[4],
                "source_rows": expected_rows, "exported_rows": exported_rows, "rows_removed": 0,
                "tableau_fields": [{"name": name, "type": kind} for name, kind in expected_tableau_schema],
                "tableau_schema_matches_january": True, "duplicate_flight_ids": 0,
                "csv_reconciliation": "Exact typed multiset match in both directions",
                "summary_counts": monthly_totals,
                "non_cancelled_non_diverted_missing_arrival_outcomes": missing_outcomes,
                "arrival_on_time_rate": monthly_totals["on_time_arrival_count"] / monthly_totals["eligible_arrival_count"],
                "cancellation_rate": monthly_totals["cancelled_flight_count"] / expected_rows,
                "diversion_rate": monthly_totals["diverted_flight_count"] / expected_rows,
                "median_delayed_arrival_minutes": median, "p90_delayed_arrival_minutes": p90,
                "inventory": dict(zip(["reporting_airlines", "directional_routes", "airports"], inventory)),
                "highest_daily_cancellation_rate": {"date": str(worst_cancellation_day[0]),
                                                    "rate": worst_cancellation_day[1]},
                "monthly_counts": [dict(zip(["month", "scheduled_flights", "cancellations", "diversions",
                                             "eligible_arrivals", "on_time_arrivals", "delayed_arrivals"], row))
                                   for row in monthly_rows],
                "source_quality_issues": {item["period"]: item["report"]["source_measurement_issues"]
                                          for item in months if item["report"]["source_measurement_issues"]},
                "provenance": [{"period": item["period"], "manifest": str(item["manifest_path"].relative_to(ROOT)),
                                "manifest_sha256": sha256(item["manifest_path"]),
                                "quality_report": str(item["quality_path"].relative_to(ROOT)),
                                "quality_report_sha256": sha256(item["quality_path"])} for item in months],
                "limitations": ["Reported US domestic reporting-carrier flights; not all global or all US aviation.",
                                "Flight-local clock times do not imply UTC timestamps.",
                                "Comparisons are unadjusted for route and operating mix.",
                                "No prediction model has been trained or evaluated."],
            }
            connection.execute("CHECKPOINT")
        # Publish only after the exact CSV reconciliation and all annual checks pass.
        for name in ["airline_operations.duckdb", "tableau_flights.csv", "daily_operations.csv", "flights.parquet"]:
            (work / name).replace(output_dir / name)
        report["output_files"] = [{"path": str((output_dir / name).relative_to(ROOT)),
                                   "bytes": (output_dir / name).stat().st_size,
                                   "sha256": sha256(output_dir / name)}
                                  for name in ["airline_operations.duckdb", "tableau_flights.csv", "daily_operations.csv", "flights.parquet"]]
        report["build_inputs"] = [{"path": str(path.relative_to(ROOT)), "sha256": sha256(path)}
                                  for path in [ROOT / "src/prepare_year.py", ROOT / "src/run_year.py",
                                               ROOT / "src/prepare_data.py", ROOT / "src/schema.py"]]
        write_json(ROOT / "data/metadata" / f"bts_{year}_annual_quality.json", report)
        print(json.dumps({"period": year, "status": report["status"], "rows": expected_rows,
                          "tableau_csv": str((output_dir / "tableau_flights.csv").relative_to(ROOT)),
                          "summary_counts": monthly_totals,
                          "median_delayed_arrival_minutes": median, "p90_delayed_arrival_minutes": p90}, indent=2), flush=True)
        return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, default=2025)
    build(parser.parse_args().year)
