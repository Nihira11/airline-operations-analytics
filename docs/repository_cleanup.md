# Repository cleanup and Git contents

Cleanup reviewed on **2 December 2026**. The portfolio-projects repository is a separate repository and is unchanged.

## Included in Git

- Python acquisition/preparation/analysis scripts, SQL, tests and pinned dependencies.
- The concise README, reproduction/model/Tableau documentation, and January/annual case studies.
- Eleven small annual SQL result tables in `reports/2025/tables/`.
- Six default dashboard PNG captures and ten annual filtered QA captures, with source URLs and hashes.
- Monthly source dictionaries, manifests, schemas and quality records; annual analysis/release evidence.
- January and annual `.twb` authoring sources, production PNG/SVG artwork and licences.
- Earlier mockups/header variants under `tableau/design/`, kept as design references.
- The existing January `.twbx` package (about 29 MiB), restored from Git after iCloud offloaded its local copy.

## Kept locally or in iCloud, excluded from new commits

| Location / form | Why it stays outside Git |
| --- | --- |
| `data/raw/`: downloaded `.zip` files, source `.csv` files and publisher material | Large original data; acquisition scripts and checksums reproduce/identify it |
| `data/processed/`: monthly/annual `.duckdb`, `.parquet`, flight-level `.csv`, logs and temporary build outputs | Large generated data, rebuilt by the pipeline |
| `tableau/Airline Operations 2025.twbx` (about 367 MiB) | Exceeds ordinary GitHub file-size limits; use the published annual workbook for distribution |
| `tableau/* Files/`, including `.hyper` extracts and copied images | Native authoring support; the folder stays with the working `.twb` |
| `.venv/`, `__pycache__/`, compiled Python files | Machine-specific dependencies and regenerated caches |
| `*.icloud` placeholders | iCloud filesystem metadata, not the original file contents |
| `.env` files, Tableau lock/recovery files and `.DS_Store` | Local configuration or temporary OS/application state |

Some large files are currently iCloud-offloaded. Their placeholder records are preserved, not deleted. Download them through iCloud before full data verification, or rebuild from the documented acquisition scripts. The downloadable January package is already tracked in Git; its placeholder is not an additional project artifact.

## Removed or reorganised

The earlier cleanup removed byte-identical extracted icon copies, OS metadata, Python caches and a redundant generated annual-analysis directory. Earlier mockups and unused header variants were moved into `tableau/design/`; production artwork stayed under `tableau/assets/lilac/`. No unique source artwork, licence, raw data or analytical record was discarded.

This follow-up removed seven `.DS_Store` files and added `*.icloud` to `.gitignore`. Working data, cloud placeholders and native support folders were left intact. The [cleanup record](../data/metadata/project_cleanup.json) lists the affected paths.

## Verification boundary

All **30 tests** pass. The eleven SQL table hashes, six default-capture hashes, ten filtered-capture hashes and historical release-artifact hashes were checked. Full preparation/analysis was not rerun against the offloaded multi-gigabyte data. The [October publication review](tableau_validation.md) remains the record of the live dashboard checks; this cleanup does not claim a fresh live review or fixes to its documented Tableau presentation issues.
