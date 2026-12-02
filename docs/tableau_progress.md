# Tableau delivery status

The project now has two published workbooks:

- [2025 main release](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperations2025/01OperationsOverview)
- [January pilot](https://public.tableau.com/app/profile/nihira.sharma/viz/AirlineOperationsJanuary2025/01OperationsOverview)

Both contain Operations Overview, Disruption Hotspots and Delay Diagnostics. Publication checks, screenshots, numerical checkpoints and remaining presentation limitations are consolidated in [Tableau validation](tableau_validation.md). Use the [reproduction instructions](reproduce.md) for the data build and the [authoring guide](tableau_guide.md) for calculations.

The descriptive analytics delivery comprises all twelve accepted months, eleven annual SQL result tables, the annual case study, six published dashboard captures, and reproducible tests and verification. Prediction modelling is outside this release.

Native authoring files and their supporting files remain intact. The January packaged workbook is retained in Git; the 367 MiB annual package and extracted support folder remain local. Use simple one-line commit messages without type prefixes.
