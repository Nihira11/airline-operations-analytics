"""Preservation and provenance checks for combining monthly Tableau inputs."""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acquire_bts import sha256
from prepare_data import output_reconciliation
from prepare_year import concatenate_csv, validate_month, revalidate_checks_if_only_rules_changed


class AnnualPreparationTests(unittest.TestCase):
    def test_concatenation_preserves_types_quoted_newlines_nulls_and_duplicates(self):
        with tempfile.TemporaryDirectory() as temporary, duckdb.connect() as connection:
            directory = Path(temporary)
            connection.execute("CREATE TABLE month_one(code VARCHAR, day DATE, note VARCHAR, value INTEGER)")
            connection.execute("INSERT INTO month_one VALUES ('06', '2025-01-01', 'line one\nline two', NULL), ('06', '2025-01-01', 'line one\nline two', NULL)")
            connection.execute("CREATE TABLE month_two AS SELECT '01' AS code, DATE '2025-02-01' AS day, 'a,b' AS note, -7 AS value")
            sources = [directory / "one.csv", directory / "two.csv"]
            for relation, path in zip(["month_one", "month_two"], sources):
                connection.execute(f"COPY {relation} TO ? (HEADER true)", [str(path)])
            target = directory / "combined.csv"
            concatenate_csv(sources, target)
            connection.execute("CREATE VIEW expected AS SELECT * FROM month_one UNION ALL SELECT * FROM month_two")
            self.assertEqual(output_reconciliation(connection, "expected", target, "csv"), 3)
            self.assertEqual(target.read_bytes().count(b"code,day,note,value\n"), 1)

    def test_incompatible_headers_fail_instead_of_silently_unioning(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            first, second = directory / "first.csv", directory / "second.csv"
            first.write_text("airport,count\nABC,1\n")
            second.write_text("count,airport\n1,ABC\n")
            with self.assertRaisesRegex(ValueError, "header mismatch"):
                concatenate_csv([first, second], directory / "combined.csv")

    def monthly_fixture(self, root):
        metadata = root / "data/metadata"
        metadata.mkdir(parents=True)
        source = root / "raw.csv"
        source.write_text("date\n2025-02-01\n")
        output = root / "prepared.csv"
        output.write_text("flight_date\n2025-02-01\n")
        recipe = root / "recipe.py"
        recipe.write_text("# explicitly synthetic recipe\n")
        report = {"period": "2025-02", "status": "passed_with_warnings", "rows_removed": 0,
                  "cleaned_rows": 1, "quality_checks": {"source_rows": 0},
                  "source_null_counts_preserved": True,
                  "source_csv_sha256": sha256(source),
                  "output_files": [{"path": "prepared.csv", "sha256": sha256(output)}],
                  "build_inputs": [{"path": "recipe.py", "sha256": sha256(recipe)}]}
        manifest = {"period": "2025-02", "row_count": 1,
                    "members": [{"path": "raw.csv", "sha256": sha256(source)}]}
        (metadata / "bts_2025_02_quality.json").write_text(json.dumps(report))
        (metadata / "bts_2025_02_manifest.json").write_text(json.dumps(manifest))
        (metadata / "bts_2025_02_curated_schema.json").write_text(json.dumps({"analytics_fields": []}))
        return report, output, recipe

    def test_verified_warning_does_not_remove_records(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.monthly_fixture(root)
            with patch("prepare_year.ROOT", root):
                result = validate_month(2025, 2)
            self.assertEqual(result["report"]["cleaned_rows"], 1)
            self.assertEqual(result["period"], "2025-02")

    def test_changed_prepared_export_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _, output, _ = self.monthly_fixture(root)
            output.write_text("flight_date\n2025-01-01\n")
            with patch("prepare_year.ROOT", root), self.assertRaisesRegex(ValueError, "Prepared file changed"):
                validate_month(2025, 2)

    def test_changed_preparation_recipe_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _, _, recipe = self.monthly_fixture(root)
            recipe.write_text("# modified recipe\n")
            with patch("prepare_year.ROOT", root), self.assertRaisesRegex(ValueError, "build input changed"):
                validate_month(2025, 2)

    def revalidation_fixture(self, root):
        report, output, _ = self.monthly_fixture(root)
        database = root / "data/processed/2025-02/airline_operations.duckdb"
        database.parent.mkdir(parents=True)
        with duckdb.connect(str(database)) as connection:
            connection.execute("CREATE SCHEMA analytics")
            connection.execute("CREATE TABLE analytics.flights AS SELECT 1 AS id, 2025 AS flight_year, 2 AS flight_month")
            connection.execute("CREATE VIEW analytics.tableau_flights AS SELECT * FROM analytics.flights")
        rules = root / "sql/03_quality_checks.sql"
        rules.parent.mkdir()
        rules.write_text("SELECT 'invalid_id', count(*) FROM analytics.flights WHERE id < 0")
        report["build_inputs"].append({"path": "sql/03_quality_checks.sql", "sha256": sha256(rules)})
        report["output_files"].append({"path": str(database.relative_to(root)), "sha256": sha256(database)})
        quality_path = root / "data/metadata/bts_2025_02_quality.json"
        quality_path.write_text(json.dumps(report))
        return rules, quality_path, output

    def test_only_quality_rules_can_be_rechecked_without_changing_data(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            rules, quality, output = self.revalidation_fixture(root)
            original_hash = sha256(output)
            rules.write_text("SELECT 'invalid_id', count(*) FROM analytics.flights WHERE id <= 0")
            with patch("prepare_year.ROOT", root):
                self.assertTrue(revalidate_checks_if_only_rules_changed(2025, 2))
                validate_month(2025, 2)
            report = json.loads(quality.read_text())
            self.assertEqual(report["quality_checks"]["invalid_id"], 0)
            self.assertEqual(report["quality_rule_revalidations"][0]["rows_altered"], 0)
            self.assertEqual(sha256(output), original_hash)

    def test_failing_updated_quality_rules_do_not_replace_acceptance_record(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            rules, quality, _ = self.revalidation_fixture(root)
            original_report = quality.read_bytes()
            rules.write_text("SELECT 'invalid_id', count(*) FROM analytics.flights WHERE id > 0")
            with patch("prepare_year.ROOT", root), self.assertRaisesRegex(ValueError, "Updated quality rules failed"):
                revalidate_checks_if_only_rules_changed(2025, 2)
            self.assertEqual(quality.read_bytes(), original_report)


if __name__ == "__main__":
    unittest.main()
