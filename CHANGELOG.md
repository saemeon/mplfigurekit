# Changelog

The format is that of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.2.0] - 2026-12-29

Items beside the axes and around each single axes, texts with words of different looks, labels at the ends of lines, and `Frame` for any other box.

### Added
- `Theme.body`: items beside, above or below the axes, e.g. a column with the title at its top and the source at its end. The axes are the item `"axes"`. `Figure.body` is its place.
- `Theme.panel`: rows above and below each axes, filled with `Axes.set_title`, `Axes.set_text` and `Axes.legend`, with `Theme.panel_pad` as the distance.
- `facecolor` and `pad` of a `Row` and a `Col`, for a coloured block. The pad is one number or one for each side.
- `Col(width="auto")`: a column as wide as its children.
- `within="axes"` or `"labels"` of a `Theme` and a `Row`: rows that start and end with the axes.
- `Space`: a distance in points, or all the height that is left in a column.
- `column_gap` of a `Row`.
- `Frame`: an artist with rows above and below any box, e.g. that of a table, in any figure of matplotlib.
- `Image`: an item with an image, e.g. an icon or a second logo.
- `Theme.legend`: the look of each legend, with the properties of matplotlib.
- Words with a look of their own in each text, e.g. a bold "Note:" or a coloured name in a title: give the text as a list of parts. `Theme.source_format` can have parts too.
- `RichText`: the artist of these texts, for any figure of matplotlib. It wraps at a width in points, can be turned, and gives its parts, its lines and the width of its longest word.
- `Theme.panel_title`: the look of the titles of single axes.
- `Axes.line_label`: labels at the ends of lines, instead of a legend.

### Changed
- A legend in a row that breaks into several lines reads from the left to the right, unless you give `ncols`.
- `Theme.text` no longer changes the title of a single axes.
- The default rows leave out what has a place elsewhere, instead of an error.
- A header or a footer of lines alone is shown if the figure has any item.
- With `align_axes=True`, the axes also keep the upper margin without a header, and the lower one without a footer.
- Python 3.11 and matplotlib 3.10 are enough.

## [0.1.0] - 2026-12-29

First version, extracted from [mpl-brandpacker](https://github.com/saemeon/mpl-brandpacker).

### Added
- `Figure` with a title, a subtitle, a footnote, a source line, texts with names of your own, a logo and a legend. The axes are fitted between them at each draw.
- `Row`, `Col`, `Text` and `Line` for the rows of the header and the footer, and `Theme` for their look, distances and margins.
- `Figure.header` and `Figure.footer`: transforms to draw on them.
- `apply` for existing figures, and `Axes` to subclass for a house style.

[0.2.0]: https://github.com/saemeon/mplfigurekit/releases/tag/v0.2.0
[0.1.0]: https://github.com/saemeon/mplfigurekit/releases/tag/v0.1.0
