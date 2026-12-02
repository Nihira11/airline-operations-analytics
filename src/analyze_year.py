"""Reproduce full-year findings using the accepted flight-level database and SQL."""

import argparse
import json
from pathlib import Path
import tempfile

import duckdb

from acquire_bts import ROOT, sha256, write_json
from analyze_operations import THRESHOLDS, lowest, validate_results
from prepare_data import output_reconciliation


def validate_annual_results(results, quality, source_minutes):
    validate_results(results, quality)
    overview = results["overview"][0]
    for measure in ["scheduled_flights", "cancelled_flights", "diverted_flights",
                    "eligible_arrivals", "on_time_arrivals", "delayed_arrivals"]:
        if sum(row[measure] for row in results["monthly"]) != overview[measure]:
            raise ValueError(f"Monthly totals differ from the annual overview: {measure}")
    if sum(row["reported_delay_minutes"] for row in results["delay_causes"]) != source_minutes:
        raise ValueError("Annual category minutes differ from original typed monthly sources")
    if len(results["daily"]) != quality["date_count"] or len(results["monthly"]) != 12:
        raise ValueError("Annual analysis does not cover the complete calendar")
    missing = quality["non_cancelled_non_diverted_missing_arrival_outcomes"]
    if overview["scheduled_flights"] != (overview["eligible_arrivals"] + overview["cancelled_flights"]
                                          + overview["diverted_flights"] + missing):
        raise ValueError("Annual flight outcomes do not partition scheduled records")
    for measure in ["median_delayed_arrival_minutes", "p90_delayed_arrival_minutes"]:
        if overview[measure] != quality[measure]:
            raise ValueError(f"Flight-level delay quantile differs from annual acceptance: {measure}")


def run(year):
    metadata = ROOT / "data/metadata"
    quality_path = metadata / f"bts_{year}_annual_quality.json"
    quality = json.loads(quality_path.read_text())
    if quality["status"] not in {"passed", "passed_with_warnings"} or quality["months"] != 12:
        raise ValueError("A complete, accepted annual dataset is required")
    for item in quality["build_inputs"]:
        if sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(f"Annual preparation code changed: {item['path']}")
    database_entry = next(item for item in quality["output_files"] if item["path"].endswith(".duckdb"))
    database = ROOT / database_entry["path"]
    if sha256(database) != database_entry["sha256"]:
        raise ValueError("Annual database differs from its accepted checksum")

    # Cross-check reported category totals against the original typed monthly sources.
    # Read each database independently; no attachments or writes to the accepted data.
    source_minutes = 0
    for provenance in quality["provenance"]:
        monthly_path = ROOT / provenance["quality_report"]
        if sha256(monthly_path) != provenance["quality_report_sha256"]:
            raise ValueError(f"Monthly acceptance changed: {monthly_path}")
        monthly = json.loads(monthly_path.read_text())
        entry = next(item for item in monthly["output_files"] if item["path"].endswith(".duckdb"))
        if sha256(ROOT / entry["path"]) != entry["sha256"]:
            raise ValueError(f"Monthly database changed: {entry['path']}")
        with duckdb.connect(str(ROOT / entry["path"]), read_only=True) as source:
            source_minutes += source.execute("""
                SELECT sum(CarrierDelay + WeatherDelay + NASDelay + SecurityDelay + LateAircraftDelay)
                FROM staging.source_flights WHERE NOT Cancelled AND NOT Diverted AND ArrDel15
            """).fetchone()[0]

    sql_dir = ROOT / "sql/analysis"
    paths = sorted(sql_dir.glob("[1-9]*.sql")) + sorted((ROOT / "sql/annual").glob("*.sql"))
    output_dir = ROOT / "reports" / str(year) / "tables"
    results, exports = {}, []
    with duckdb.connect(str(database), read_only=True) as connection:
        connection.execute("SET threads=2")
        connection.execute("SET memory_limit='1GB'")
        connection.execute((sql_dir / "00_helpers.sql").read_text())
        for name, value in THRESHOLDS.items():
            connection.execute(f"SET VARIABLE {name} = {value}")
        # Annual files retain the monthly labels instead of rebuilding cross-month dimensions.
        # A unique city label per origin is required before joining this display-only lookup.
        ambiguous = connection.execute("""
            SELECT count(*) FROM (SELECT origin_airport FROM analytics.tableau_flights
                GROUP BY origin_airport HAVING count(DISTINCT origin_city) != 1)
        """).fetchone()[0]
        if ambiguous:
            raise ValueError("Annual origin city labels are ambiguous")
        connection.execute("""
            CREATE TEMP TABLE annual_origin_cities AS
            SELECT origin_airport AS airport, min(origin_city) AS city_name
            FROM analytics.tableau_flights GROUP BY origin_airport
        """)
        with tempfile.TemporaryDirectory(prefix=".annual-analysis-", dir=database.parent) as temporary:
            for path in paths:
                name = path.stem.split("_", 1)[1]
                query = path.read_text().strip().rstrip(";")
                if name == "origins":
                    query = query.replace("JOIN analytics.dim_airports dim USING (airport_id)",
                                          "JOIN annual_origin_cities dim USING (airport)")
                connection.execute("CREATE OR REPLACE TEMP TABLE analysis_result AS " + query)
                cursor = connection.execute("SELECT * FROM analysis_result")
                columns = [column[0] for column in cursor.description]
                results[name] = [dict(zip(columns, row)) for row in cursor.fetchall()]
                output = Path(temporary) / f"{name}.csv"
                connection.execute("COPY analysis_result TO ? (HEADER true)", [str(output)])
                output_reconciliation(connection, "analysis_result", output, "csv")
                exports.append({"path": str((output_dir / output.name).relative_to(ROOT)),
                                "rows": len(results[name]), "sha256": sha256(output)})
            validate_annual_results(results, quality, source_minutes)
            output_dir.mkdir(parents=True, exist_ok=True)
            for path in Path(temporary).iterdir():
                path.replace(output_dir / path.name)

    overview = results["overview"][0]
    missing = quality["non_cancelled_non_diverted_missing_arrival_outcomes"]
    report = {
        "period": str(year), "status": "passed", "scope": "Full-year descriptive analysis",
        "source_database": database_entry, "quality_manifest_sha256": sha256(quality_path),
        "thresholds": THRESHOLDS,
        "validation": {"overview_matches_preparation": True, "grouped_totals_match_overview": True,
                       "monthly_totals_match_overview": True, "export_round_trips_match": True,
                       "delay_minutes_match_typed_monthly_sources": True,
                       "severity_bands_match_eligible_and_delayed_arrivals": True,
                       "cause_coverage_matches_category_totals": True,
                       "unknown_arrival_outcomes_reconciled": True},
        "overview": overview, "missing_arrival_outcomes": missing,
        "daily": results["daily"], "monthly": results["monthly"], "airlines": results["airlines"],
        "lowest_on_time_origins": lowest(results["origins"], "arrival_on_time_rate",
                                           "meets_arrival_volume_threshold", 10),
        "highest_delay_volume_routes": sorted(
            [row for row in results["routes"] if row["meets_arrival_volume_threshold"]],
            key=lambda row: (-row["delayed_arrivals"], row["route"]))[:10],
        "highest_delay_volume_origins": sorted(results["origins"],
            key=lambda row: (-row["delayed_arrivals"], row["airport"]))[:5],
        "highest_cancellation_day": max(results["daily"], key=lambda row: row["cancellation_rate"]),
        "lowest_on_time_day": min(results["daily"], key=lambda row: row["arrival_on_time_rate"]),
        "delay_causes": results["delay_causes"], "delay_severity": results["delay_severity"],
        "cause_coverage": results["cause_coverage"][0],
        "departure_windows": results["departure_windows"],
        "common_route_comparisons": [row for row in results["common_route_comparisons"]
                                     if row["meets_comparison_threshold"]],
        "exports": exports,
        "limitations": [
            "BTS US domestic reporting-carrier flights; not all aviation.",
            "One year describes within-year variation, not recurring multi-year seasonality.",
            "Unadjusted airline/airport rates reflect route, time-window and calendar mix.",
            "Pairwise shared-route/time comparisons use pair-specific overlap populations, not a global ranking.",
            "Reported categories are attribution, not causal effects or preventable minutes.",
            "No passenger, financial, independent weather or operational-log enrichment; no prediction model.",
        ],
        "build_inputs": [{"path": str(path.relative_to(ROOT)), "sha256": sha256(path)}
                         for path in [ROOT / "src/analyze_year.py", ROOT / "src/analyze_operations.py",
                                      *sorted(sql_dir.glob("*.sql")), *sorted((ROOT / "sql/annual").glob("*.sql"))]],
    }
    report = json.loads(json.dumps(report, default=str))
    write_json(metadata / f"bts_{year}_annual_analysis.json", report)
    print(json.dumps({"status": report["status"], "overview": report["overview"],
                      "exports": len(exports), "cause_coverage": report["cause_coverage"]}, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, default=2025)
    run(parser.parse_args().year)
