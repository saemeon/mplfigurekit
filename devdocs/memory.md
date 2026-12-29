# Memory

Gotchas, quirks and "deliberate, not a bug". Curated: rewrite entries as things change. Under about 100 lines.

- `apply` sets the classes on existing objects through `__class__`, and `_adopt` combines them with the class in matplotlib, so a polar axes keeps its methods.
- `savefig` draws twice: with the layout engine, then without it. `_layout.remember_engine` keeps the second draw from fitting the axes again. It is also why `_fit_axes` leaves axes alone that an engine placed in the same room: engines ignore the length of an axis label, `get_tightbbox` does not. While a file is cropped, `fig.bbox` is the crop and `transFigure` the whole figure.
- matplotlib's wrapping measures a text a little wider than its box. So `_rows` breaks a text only if its one line is too wide; the line width equal to the width of the text would break it.
- A wrapped line can break at another word at another dpi, since matplotlib rounds letters to pixels. Within one file, measuring and drawing agree.
- `HPacker` and `VPacker` of matplotlib take a width in pixels that does not follow the dpi. So `_rows` measures and places by itself.
- The tight layout of matplotlib can move the axes at the second draw, when its tick labels change. The kit is not the cause.
- `Figure.tight_layout()` keeps its engine, unlike matplotlib: the gaps between rows would shrink with the axes, but the texts in them do not. matplotlib's engine calls `subplots_adjust` itself.
- A cell of a row is a column and the gap behind it. So columns of the same width have the same place in each row, whatever the number of columns.
