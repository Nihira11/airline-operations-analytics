# Tableau workbooks and assets

| Deliverable | Location |
| --- | --- |
| Main interactive workbook | [2025 on Tableau Public](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperations2025/01OperationsOverview) |
| Pilot interactive workbook | [January on Tableau Public](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperationsJanuary2025/01OperationsOverview) |
| Portable January package | `Airline Operations January 2025.twbx` |
| Annual authoring source | `Airline Operations 2025.twb` |
| January authoring source | `Airline Operations January 2025.twb` |
| Annual portable package | `Airline Operations 2025.twbx` — local, Git-ignored (367 MiB) |
| Production artwork | `assets/lilac/` |
| Design references and earlier header variants | `design/` |

Each workbook contains three dashboards. Use the packaged `.twbx` files for portability; loose `.twb` sources and `*.twb Files/` support folders contain machine-specific authoring references. Keep these working files together when editing. Large support/extract files remain Git-ignored and have not been deleted.

The production header is `assets/lilac/aviation-header-banner-1200x110.png`. Icons are PNGs with SVG originals; Lucide licence and provenance files remain alongside them. Header artwork and design mockups were generated with ImageGen. Published dashboard screenshots are actual Tableau captures under `reports/`, not the design mockups.

See [publication validation](../docs/tableau_validation.md) for checks and presentation notes.
