# Memory

Gotchas, quirks and "deliberate, not a bug". Curated: rewrite entries as things change. Under about 100 lines.

- `apply` sets the classes on existing objects through `__class__`, and `_adopt` combines them with the class in matplotlib, so a polar axes keeps its methods.
- `savefig` draws twice: with the layout engine, then without it. `_layout.remember_engine` keeps the second draw from fitting the axes again. It is also why `_fit_axes` leaves axes alone that an engine placed in the same room: engines ignore the length of an axis label, `get_tightbbox` does not. While a file is cropped, `fig.bbox` is the crop and `transFigure` the whole figure.
- matplotlib's wrapping measures a text a little wider than its box. So `_artists.fit` breaks a text only if its one line is too wide; the line width equal to the width of the text would break it.
- A wrapped line can break at another word at another dpi, since matplotlib rounds letters to pixels. Within one file, measuring and drawing agree.
- `HPacker` and `VPacker` of matplotlib take a width in pixels that does not follow the dpi. So `_boxes` measures and places by itself.
- The tight layout of matplotlib can move the axes at the second draw, when its tick labels change. The kit is not the cause.
- `Figure.tight_layout()` keeps its engine, unlike matplotlib: the gaps between rows would shrink with the axes, but the texts in them do not. matplotlib's engine calls `subplots_adjust` itself.
- A cell of a row is a column and the gap behind it. So columns of the same width have the same place in each row, whatever the number of columns.
- `_boxes` knows nothing of matplotlib: it turns items and the sizes of the leaves into boxes. All axes together are one leaf without a size of its own, and it gets what is left. How several axes share that room stays with matplotlib. `_panel` uses the same arranger around an axes that is placed already.
- What follows the axes (`within`, the items of a panel) also changes their room. `_layout.update` then runs the layout engine itself, until nothing moves. Otherwise the engine runs once, in the draw of matplotlib.
- The vertical room of a panel leaves out the labels of the y axis. The uppermost one reaches over the edge of the axes, and only the first panel of a row may have labels: the titles would not be in line.
- `Frame` arranges itself in `get_window_extent` and in `draw`, so its texts have no place that must hold in between.
- Text widths jump with matplotlib's default hinting at a low dpi. Set `text.hinting` to `no_hinting` before comparing pictures pixel by pixel.
- `_artists.square_keys` and `get_entries` read private boxes of `Legend`, and `Frame.set_text` sets `Artist._remove_method`. `test_legend.py` and `test_frame.py` guard them.
