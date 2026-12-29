[![PyPI](https://img.shields.io/pypi/v/mplfigurekit)](https://pypi.org/project/mplfigurekit/)
[![Python](https://img.shields.io/pypi/pyversions/mplfigurekit)](https://pypi.org/project/mplfigurekit/)
[![Docs](https://img.shields.io/badge/docs-saemeon.github.io%2Fmplfigurekit-blue)](https://saemeon.github.io/mplfigurekit/)
[![Tests](https://github.com/saemeon/mplfigurekit/actions/workflows/test.yml/badge.svg)](https://github.com/saemeon/mplfigurekit/actions/workflows/test.yml)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

# mplfigurekit

**Lay out what goes around the axes of a matplotlib figure: titles, notes, logos, legends.**

It is a flow layout around the axes: rows and columns measure their content, and the axes get the rest. You say what stands beside or above what, and the places follow when the figure is drawn.

![A line chart with a date beside the title, two key figures and the legend in columns, and a source line](https://raw.githubusercontent.com/saemeon/mplfigurekit/main/docs/assets/showcase.png)

The package is in its alpha stage: its interface may still change.

**Full documentation at [saemeon.github.io/mplfigurekit](https://saemeon.github.io/mplfigurekit/)**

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

A text can have words with a look of their own: `fig.set_footnote([("Note:", {"fontweight": "bold"}), " Made-up data"])`. It breaks into lines as any other text.

`Theme(legend=...)` sets the look of all legends once, and `ax.line_label()` writes the names at the ends of the lines instead.

`Frame` puts such rows around any other box, e.g. an image or a table, in a figure of plain matplotlib.

Distances count from the line of a text, not from its letters. For a tight design, a `gap` can be negative.

## What it does, and what matplotlib does

matplotlib places an item relative to something with a known place, e.g. a legend at the corner of the axes. The kit is for places that depend on the sizes of other items: a title breaks into two lines, and all below it moves down. So it has no function for what a transform or one call of matplotlib does:

- A legend beside the axes: `ax.legend(loc="center left", bbox_to_anchor=(1, 0.5))`.
- A logo inside the axes: `ax.add_artist(AnchoredOffsetbox("lower right", child=OffsetImage(logo)))`, both from `matplotlib.offsetbox`.

## Works with

- **[mpltablekit](https://github.com/saemeon/mpltablekit):** the header and the footer go around a table as around a chart.
- **[mpl-brandpacker](https://github.com/saemeon/mpl-brandpacker):** a whole house style, with colours, fonts and pyplot functions, in one file.

## Documentation

- Docs: [saemeon.github.io/mplfigurekit](https://saemeon.github.io/mplfigurekit/)
- Gallery: [saemeon.github.io/mplfigurekit/auto_examples](https://saemeon.github.io/mplfigurekit/auto_examples/index.html)
- For agents: [llms.txt](https://saemeon.github.io/mplfigurekit/llms.txt)
- Changes: [CHANGELOG.md](https://github.com/saemeon/mplfigurekit/blob/main/CHANGELOG.md)

## Licence

MIT
