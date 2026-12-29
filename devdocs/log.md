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

## [2026-12-29] finding | Seven real designs, copied with their data
Five charts and two tables, at the size of the original, local and untracked in mpl-brandpacker. After tuning the distances, the plot areas of the charts are within 5 pixels of the original (figures of 670 to 1200 pixels), and the rows of the tables within 5. Texts differ more where a font is missing here. A first measure was too good, since its windows cut off the edges; measure the axes themselves. All seven need no special artist for their layout; the coloured bars beside a title, a title beside the axes, titles and legends of panels and the margins around a table are rows and columns. Found and mended: a header of lines alone was empty although the figure had other items. Still missing:
- More than one image, e.g. licence icons beside the logo. There is one logo.
- Panels whose headers have a different number of lines: each stands on its axes, so the first lines are not in line. A line break at the end of the shorter title does it.
- The width of a column in points; now twelfths only.

## [2026-12-29] decision | Python 3.11 and matplotlib 3.10
The floors of mpltablekit, so that it can use the kit (owner). Below 3.10, `Artist.get_figure` has no `root`, which the core uses everywhere. Before 3.11, matplotlib measures letters in whole pixels, so a window and a PDF differ by up to 2.6 points in a header of seven rows; two tests allow 3.

## [2026-12-29] finding | 20 charts and 20 tables copied
33 more designs, local and untracked in mpl-brandpacker, with their fonts: 24 charts and tables of official sources, the others imitations or gallery examples. Nearly all measured boxes are within 3 pixels. They showed five faults, all mended with tests: `within` of the theme shrank a body that is a row; titles of panels with and without labels were not in line; hidden axis lines took room in a panel; a space at the end of a panel took none; aligned axes ignored the margin on a side without a band. And three gaps, closed: images (`Image`), distances of one side (`pad`), a bar with a width in points (`Space(width=...)`).

## [2026-12-29] decision | Frame, an artist around any box
For mpltablekit, whose table is narrower than its axes and stands in figures of plain matplotlib. An artist, not a function: it is arranged when it is measured, so a layout engine sees wrapped texts at once, and no position must hold between two draws. A panel uses the same function.

## [2026-12-29] decision | The look of legends is in the theme, and lines can have labels
`Theme.legend` takes the properties of matplotlib, so there are no new words to learn; `square_keys` is the one thing that they cannot say. Rows of a legend read from the left to the right, since a legend in a header is read as a text. `Axes.line_label` is named after `bar_label`. Its labels move apart by the least squares (`_line_labels.spread`), and all or none have a leader: a mix looked like a fault. The owner keeps chart functions for later.

## [2026-12-29] finding | Faults that mpltablekit and mpl-brandpacker found
`Theme.text` changed the title of a panel; a text of a `Frame` could not be removed, and an emptied one moved the box to the corner. Mended with tests.

## [2026-12-29] decision | A flow layout around the axes, and nothing else
The owner's rule: the kit is a flow layout around the axes, with rows and columns that measure their content, and the axes get the rest. What a transform or one call of matplotlib does stays out, unless one needs it all the time. Checked with a legend centred beside the axes and a logo in their corner: plain matplotlib does both in a figure of the kit, so the idea to place items relative to the axes is dropped. `Theme.square_keys` is taken out before it was released: equal `handlelength` and `handleheight` do it for bars. All other public names were checked. Kept although they are only short ways: `set_title`, `set_subtitle`, `set_footnote`, `set_source` and `source_format` (short for `set_text`), the logo of the theme (short for `Image`), and `Theme.legend` (one place, and it is scaled). `Axes.line_label` passes, since the labels move apart by their sizes and reserve room.

## [2026-12-29] decision | Words with a look of their own are parts, not markup
A text takes a list of parts, `[("Note:", {"fontweight": "bold"}), " In per cent"]`, with the properties of matplotlib. Markup such as `**Note:**` would need rules for escapes, and could not say a colour. One artist, `_text.Text`, breaks the lines itself and lets matplotlib measure and draw each piece, so there is no own font code. Parts without a look have the box that matplotlib gives the text (tested for all alignments and line spacings). In 40 copied designs, three needed bold words; they no longer set the fonts of mathtext.

## [2026-12-29] done | Three gaps that mpl-brandpacker found
- The distance to the axes, the leaders and their width follow the font size of `line_label`, so a scaled theme enlarges them. A `pad` that is given stays in points.
- `Theme.panel_title` is the look of the titles of single axes. Before, each theme needed a `Text` in its `panel`.
- A named font size after `Theme.scaled` was no fault of the kit: "small" is relative to the rcParam `font.size`, and mpl-brandpacker scales before it sets that. Documented and tested.

## [2026-12-29] decision | RichText is public
For the cells of mpltablekit, which need two looks in one text: one text engine for both packages, not two. The kit measures (least width, lines with their boxes, parts); cutting after some lines and placing marks stay with the table kit, since they are no layout around axes. The name is not `Text`, which is the item of a row. A text of one look is still drawn by matplotlib, and `get_lines` gives the lines of matplotlib for it.

## [2026-12-29] done | Texts with parts can be turned
Wanted by the owner, for turned cells of a table. The lines are laid out level, then one transform turns the pieces, the boxes and the patch around the anchor, by the rules of matplotlib for `rotation_mode`. Tested against the box of matplotlib for all alignments, modes and four angles, and pixel by pixel for one part.

## [2026-12-29] finding | Other packages for words of different looks
Read on PyPI and in their sources, not run. None is an artist that is measured again at each draw, which the kit needs to give a text its room.
- `mpl-richtext` 0.2.1: wraps and turns, but places separate texts once, when it is called, with widths in data units of one axes. A change of the limits, the size or the dpi leaves them behind. It also needs `uharfbuzz` and `fonttools`.
- `flexitext` 0.4.0: markup in tags, drawn as an `AnnotationBbox`; its source has no wrapping.
- `highlight-text` 0.2 (2021): markup and a list of looks, also an `AnnotationBbox`; its page shows line breaks by hand only.
