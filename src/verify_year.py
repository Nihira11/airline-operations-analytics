"""Verify the annual descriptive release offline; do not assert new live UI checks."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from urllib.parse import unquote
import xml.etree.ElementTree as ET
import zipfile

from acquire_bts import ROOT, sha256, write_json


def verify_entries(entries):
    for item in entries:
        path = ROOT / item["path"]
        if not path.is_file() or sha256(path) != item["sha256"]:
            raise ValueError(f"Missing or changed verified file: {item['path']}")


def check_package(path):
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError(f"Workbook ZIP CRC failed: {path.name}")
        names = archive.namelist()
        workbook = next(name for name in names if name.endswith(".twb"))
        root = ET.fromstring(archive.read(workbook))
        dashboards = [node.get("name") for node in root.findall("./dashboards/dashboard")]
        if dashboards != ["01 Operations Overview", "02 Disruption Hotspots", "03 Delay Diagnostics"]:
            raise ValueError(f"Unexpected dashboards in {path.name}")
        members = {Path(name).name for name in names}
        for zone in root.findall(".//zone"):
            if zone.get("type-v2") == "bitmap" and Path(zone.get("param", "")).name not in members:
                raise ValueError(f"Image is not packaged: {zone.get('param')}")
        extracts = [name for name in names if name.endswith(".hyper")]
        if not extracts:
            raise ValueError(f"No extract in {path.name}")
        for connection in root.findall(".//extract//connection"):
            reference = connection.get("dbname")
            if reference and reference.replace("\\", "/").split("/")[-1] not in members:
                raise ValueError(f"Extract reference is not packaged: {reference}")
        return {"path": str(path.relative_to(ROOT)), "bytes": path.stat().st_size,
                "sha256": sha256(path), "zip_crc": "passed", "dashboards": dashboards,
                "worksheets": len(root.findall("./worksheets/worksheet")),
                "hyper_extracts": extracts, "image_references": "resolved",
                "native_application_reopen": "not_exercised_by_this_check"}


def verify(year):
    metadata = ROOT / "data/metadata"
    quality_path = metadata / f"bts_{year}_annual_quality.json"
    analysis_path = metadata / f"bts_{year}_annual_analysis.json"
    quality = json.loads(quality_path.read_text())
    analysis = json.loads(analysis_path.read_text())
    if quality["status"] not in {"passed", "passed_with_warnings"}:
        raise ValueError("Annual preparation has not passed")
    if analysis["status"] != "passed" or not all(analysis["validation"].values()):
        raise ValueError("Annual analysis has not passed")
    verify_entries([*quality["output_files"], *quality["build_inputs"],
                    analysis["source_database"], *analysis["exports"], *analysis["build_inputs"]])
    if sha256(quality_path) != analysis["quality_manifest_sha256"]:
        raise ValueError("Analysis was not run against the current annual acceptance")
    for monthly in quality["provenance"]:
        verify_entries([{"path": monthly["manifest"], "sha256": monthly["manifest_sha256"]},
                        {"path": monthly["quality_report"], "sha256": monthly["quality_report_sha256"]}])
    captures = json.loads((metadata / "tableau_screenshot_capture.json").read_text())
    if len(captures["screenshots"]) != 6:
        raise ValueError("Expected three published captures for each reporting period")
    verify_entries(captures["screenshots"])
    publication = json.loads((metadata / "tableau_public_validation.json").read_text())
    verify_entries(publication["evidence_files"])
    documents = [ROOT / "README.md", ROOT / "tableau/README.md", *sorted((ROOT / "docs").glob("*.md")),
                 *sorted((ROOT / "reports").glob("*/case_study.md"))]
    for document in documents:
        for target in re.findall(r"!?\[[^\]]*\]\(([^)]+)\)", document.read_text()):
            if "://" in target or target.startswith("#"):
                continue
            local = unquote(target.strip("<>").split("#", 1)[0])
            # This manifest is created only after the other artifacts pass.
            if local and Path(local).name == f"bts_{year}_annual_release.json":
                continue
            if local and not (document.parent / local).exists():
                raise ValueError(f"Broken link in {document.relative_to(ROOT)}: {target}")
    packages = [check_package(ROOT / "tableau" / name) for name in
                ["Airline Operations January 2025.twbx", "Airline Operations 2025.twbx"]
                if (ROOT / "tableau" / name).exists()]
    if not packages:
        raise ValueError("No local workbook package is available to verify")
    report = {
        "period": str(year), "verified_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "analytics_status": "verified",
        "scope": "Completed descriptive analytics; no prediction model or business-impact claim",
        "source_rows": quality["source_rows"], "source_warning_count": sum(
            len(rows) for rows in quality["source_quality_issues"].values()),
        "analysis_exports": len(analysis["exports"]),
        "validation": {"accepted_data_and_code_hashes": "passed", "analysis_and_export_hashes": "passed",
                       "monthly_provenance": "passed", "screenshot_provenance": "passed",
                       "local_document_links": "passed", "workbook_package_structure": "passed"},
        "quality_manifest_sha256": sha256(quality_path), "analysis_manifest_sha256": sha256(analysis_path),
        "publication_evidence": "data/metadata/tableau_public_validation.json",
        "publication_status": publication["status"], "known_presentation_notes": publication["presentation_notes"],
        "packages": packages,
        "artifacts": [{"path": str(path.relative_to(ROOT)), "sha256": sha256(path),
                       "bytes": path.stat().st_size} for path in
                      [*documents, ROOT / "src/verify_year.py", ROOT / "tests/test_annual_analysis.py",
                       metadata / "tableau_screenshot_capture.json", metadata / "tableau_public_validation.json"]],
        "verification_boundary": "Offline hashes/structure do not rerun browser interactions or reopen Tableau Desktop.",
    }
    write_json(metadata / f"bts_{year}_annual_release.json", report)
    print(json.dumps({key: report[key] for key in ["period", "analytics_status", "source_rows",
                    "source_warning_count", "analysis_exports", "validation", "publication_status"]}, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, default=2025)
    verify(parser.parse_args().year)
