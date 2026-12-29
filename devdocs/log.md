# Log

Append-only. Format: `## [YYYY-MM-DD] decision|done|finding|revisit | title`.

## [2026-12-29] decision | A package of its own
Extracted from mpl-brandpacker, so that brandpacker only packs a brand and mpltablekit can use the header and the footer too (owner). Labels: hub toolkit, library, alpha, naming reference matplotlib. Setup, docs (Sphinx with a gallery) and workflows follow mpltablekit; Python >= 3.13 and matplotlib >= 3.11 stay. The history before is in mpl-brandpacker, `src/mpl_brandpacker/mplfigurekit`.

## [2026-12-29] decision | Public names for what a house style needs
`Figure.get_text(name)`, `Axes.adopted` and `Figure.update_layout(renderer)` were private in mpl-brandpacker and used from outside.

## [2026-12-29] decision | Rows with columns, in the style of Dash Bootstrap
`Row(["title", Col("date", align="right")])` (owner). Widths are in twelfths. Unlike Bootstrap, a column without a width can become wider than its equal share if the others have spare room; else a title would break beside a short date.

## [2026-12-29] done | 0.1.0 on PyPI
Released by the owner, with trusted publishing.

## [2026-12-29] finding | Replicas of 22 chart and 12 table designs
Scripts and pictures are local and untracked, in `tmp/designs`; names and replicas of real designs never go into the repo. First drawings, not measured against the originals. No crash and no wrong place found. What the kit cannot express, by how often it was missed:
- A column as wide as its content: a bold "Note." with its text beside it, icons in a row, a logo of two texts (5 designs).
- A coloured block behind a part of the header or footer needs an artist that computes its place at each draw (4).
- The header and the footer align with the edges of the figure, not with the axes (3).
- A column beside the axes, with a title at its top and a note at its bottom (1).
- A header, a legend or a letter of one panel (2).
- Without a footer, the bottom margin does not apply to the axes, unless `align_axes` and a layout engine are on.

## [2026-12-29] decision | One tree, with the axes as an item
Five wishes (columns as wide as their content, coloured blocks, a column beside the axes, rows aligned with the axes, rows of a panel) come from one change: a figure is `header + body + footer`, and `"axes"` is a leaf that gets the room left (owner: a sharp core instead of special cases). Not a goal: a grid for several axes, which stays with matplotlib. `_rows` became `_items` (values), `_boxes` (geometry), `_artists` (drawing), `_places` and `_panel`.

## [2026-12-29] finding | The tight layout needs several rounds with panels
At the first draw, an axes was 15 points off, since the width of a panel decides how its legend breaks, and so its height. The layout is now repeated until nothing moves. 54 pictures of mpl-brandpacker are the same as with 0.1.0.
