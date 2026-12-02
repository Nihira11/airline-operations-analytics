"""Acquire and validate all twelve BTS reporting-carrier months, then combine them.

Verified monthly data is reused; changed recipes are rebuilt from verified sources.
The user-authored Tableau workbook is never replaced.
Run: .venv/bin/python src/run_year.py --year 2025
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import subprocess
import sys

from acquire_bts import ROOT, sha256


def run_step(script, year, month, log_directory):
    log_path = log_directory / f"{month:02d}-{Path(script).stem}.log"
    with log_path.open("w") as log:
        result = subprocess.run(
            [sys.executable, str(ROOT / "src" / script), "--year", str(year),
             "--month", str(month)], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
        )
    if result.returncode:
        raise RuntimeError(f"{script} failed for {year}-{month:02d}; see {log_path}")


def acquired_month_valid(year, month):
    path = ROOT / "data/metadata" / f"bts_{year}_{month:02d}_manifest.json"
    if not path.exists():
        return False
    manifest = json.loads(path.read_text())
    if manifest.get("period") != f"{year}-{month:02d}" or not manifest.get("row_count"):
        raise ValueError(f"Invalid existing acquisition manifest: {path}")
    for item in [manifest["archive"], *manifest["members"]]:
        actual = ROOT / item["path"]
        if not actual.exists() or sha256(actual) != item["sha256"]:
            raise ValueError(f"Existing acquired file changed or is missing: {actual}")
    return True


def run(year, workers=2):
    from prepare_year import (validate_month, build, StaleMonthlyPreparation,
                              revalidate_checks_if_only_rules_changed)

    log_directory = ROOT / "data/processed" / str(year) / ".logs"
    log_directory.mkdir(parents=True, exist_ok=True)
    missing = []
    for month in range(1, 13):
        if acquired_month_valid(year, month):
            print(f"{year}-{month:02d}: acquired files verified; reuse", flush=True)
        else:
            missing.append(month)
    with ThreadPoolExecutor(max_workers=workers) as executor:
        jobs = {executor.submit(run_step, "acquire_bts.py", year, month, log_directory): month
                for month in missing}
        for job in as_completed(jobs):
            job.result()
            month = jobs[job]
            manifest = json.loads((ROOT / "data/metadata" /
                                   f"bts_{year}_{month:02d}_manifest.json").read_text())
            print(f"{year}-{month:02d}: acquired and profiled {manifest['row_count']:,} records",
                  flush=True)
    # Build months serially to limit memory use on the user's computer.
    for month in range(1, 13):
        quality = ROOT / "data/metadata" / f"bts_{year}_{month:02d}_quality.json"
        ready = False
        if quality.exists():
            try:
                validate_month(year, month)
                ready = True
                print(f"{year}-{month:02d}: prepared exports verified; reuse", flush=True)
            except StaleMonthlyPreparation:
                if revalidate_checks_if_only_rules_changed(year, month):
                    ready = True
                    print(f"{year}-{month:02d}: updated quality rules passed; data unchanged", flush=True)
                else:
                    print(f"{year}-{month:02d}: recipe updated; rebuild from verified source", flush=True)
        if not ready:
            print(f"{year}-{month:02d}: validating types, identities, metrics and exports", flush=True)
            run_step("prepare_data.py", year, month, log_directory)
            validate_month(year, month)
            print(f"{year}-{month:02d}: preparation passed", flush=True)
    return build(year)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, default=2025)
    parser.add_argument("--download-workers", type=int, choices=range(1, 4), default=2)
    args = parser.parse_args()
    run(args.year, args.download_workers)
