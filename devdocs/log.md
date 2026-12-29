# Log

Append-only. Format: `## [YYYY-MM-DD] decision|done|finding|revisit | title`.

## [2026-12-29] decision | A package of its own
Extracted from mpl-brandpacker, so that brandpacker only packs a brand and mpltablekit can use the header and the footer too (owner). Labels: hub toolkit, library, alpha, naming reference matplotlib. Setup, docs (Sphinx with a gallery) and workflows follow mpltablekit; Python >= 3.13 and matplotlib >= 3.11 stay. The history before is in mpl-brandpacker, `src/mpl_brandpacker/mplfigurekit`.

## [2026-12-29] decision | Public names for what a house style needs
`Figure.get_text(name)`, `Axes.adopted` and `Figure.update_layout(renderer)` were private in mpl-brandpacker and used from outside.

## [2026-12-29] decision | Rows with columns, in the style of Dash Bootstrap
`Row(["title", Col("date", align="right")])` (owner). Widths are in twelfths. Unlike Bootstrap, a column without a width can become wider than its equal share if the others have spare room; else a title would break beside a short date.
