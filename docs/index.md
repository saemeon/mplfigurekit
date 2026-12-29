# mplfigurekit

**Lay out what goes around the axes of a matplotlib figure: titles, notes, logos, legends.**

You list the header and the footer in rows and columns, and say what stands beside or above what. When the figure is drawn, the header and the footer get the room they need, and the axes get the rest.

![A line chart with a date beside the title, two key figures and the legend in columns, and a source line](assets/showcase.png)

The package is in its alpha stage: its interface may still change.

## Installation

```bash
pip install mplfigurekit
```

It needs Python 3.11 and matplotlib 3.10 or newer.

## Example

The code of the figure above:

```python
import matplotlib.pyplot as plt

import mplfigurekit as mfk

number = {"fontsize": 15, "fontweight": "bold", "color": "#0b6e4f"}

theme = mfk.Theme(
    header=[
        mfk.Row(
            [["title", "subtitle"], mfk.Col("date", align="right")],
            va="top",
        ),
        mfk.Line(0.6, color="0.7"),
        mfk.Row(
            [
                mfk.Col([mfk.Text("day", **number), "day label"], width=3),
                mfk.Col([mfk.Text("night", **number), "night label"], width=3),
                mfk.Col("legend", width=6, align="right"),
            ],
            va="top",
            gap=6,
        ),
    ],
    text={"fontsize": 8, "color": "0.35"},
)

fig, ax = plt.subplots(FigureClass=mfk.Figure, figsize=(6, 4), layout="constrained")
fig.theme = theme

# Passengers of a made-up railway
years = range(2020, 2027)
ax.plot(years, [60, 68, 80, 91, 97, 104, 112], color="#0b6e4f", label="Day")
ax.plot(years, [60, 58, 63, 74, 92, 110, 131], color="#d97706", label="Night")
ax.spines[["top", "right"]].set_visible(False)

fig.set_title("Night trains have overtaken day trains")
fig.set_subtitle("Passengers, 2015 = 100")
fig.set_source("Made-up data")
fig.set_text("date", "June 2026")
fig.set_text("day", "+12 %")
fig.set_text("day label", "Day trains")
fig.set_text("night", "+31 %")
fig.set_text("night label", "Night trains")
fig.legend()

plt.show()
```

## The model

1. **Take a figure.** `plt.subplots(FigureClass=mfk.Figure)` makes a new one, and `mfk.apply(fig)` changes an existing one, e.g. of pandas or seaborn.
2. **Say where things stand.** `Theme(header=[...], footer=[...])` lists the rows from top to bottom. A `Row` puts its children side by side, and a `Col` sets the width and the alignment of one of them. `Theme(body=...)` puts items beside the axes, and `Theme(panel=[...])` around each single one. Without rows of your own, the title and the subtitle are above the axes, and the footnote and the source below them.
3. **Fill them.** `fig.set_title`, `fig.set_text("date", ...)`, `fig.set_logo` and `fig.legend` set the content, in any order. What a figure does not have takes no room, except a column with a width.
4. **Draw on them.** `fig.header.transform` and `fig.header["title"].transform` are matplotlib transforms, for a coloured band, a badge or anything else.

`Theme(legend=...)` sets the look of all legends once, and `ax.line_label()` writes the names at the ends of the lines instead.

`Frame` puts such rows around any other box, e.g. an image or a table, in a figure of plain matplotlib.

Distances count from the line of a text, not from its letters. For a tight design, a `gap` can be negative.

## Sizes and room

- Distances, line widths and lengths are in points: `margin`, `gap`, `column_gap` and `pad` of the `Theme`, and `gap` of one `Row` or `Line`.
- The `width` of a `Col` is in twelfths of the row, as in Bootstrap, and columns with a width line up over the rows. Columns without one are equally wide, unless one needs more and the others have room to spare.
- A text with `wrap=True` breaks into lines before it reaches its neighbour, and a legend gets as many columns as fit. If an item still has too little room, a warning names it.
- With the constrained or the tight layout, the axes with their labels fill the room between the header and the footer. `Theme(align_axes=True)` gives them the side margins of the header too.

## Where next

- The [gallery](auto_examples/index.rst) shows each step as code to copy.
- The [API reference](api.md) lists every name.

```{toctree}
:hidden:

Gallery <auto_examples/index>
api
```
