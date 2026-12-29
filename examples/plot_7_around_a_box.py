"""
Around any box
==============

A `Frame` puts rows above and below an artist or a box in pixels. It works in a figure of
plain matplotlib, and a layout engine makes room for it.
"""

import matplotlib.pyplot as plt
import numpy as np

import mplfigurekit as mfk

fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")
ax.imshow(np.add.outer(range(6), range(12)), cmap="Greens")
ax.axis("off")

# %%
# The item ``"axes"`` stands for the box. The marks have a column of their own, so the
# lines of a note start below each other.

rows = [
    "title",
    "axes",
    mfk.Line(0.6, length=60, color="0.5", gap=6),
    mfk.Row([mfk.Col("mark 1", width="auto"), "note 1"], column_gap=4, va="top"),
    mfk.Row([mfk.Col("mark 2", width="auto"), "note 2"], column_gap=4, va="top"),
]
frame = ax.add_artist(mfk.Frame(ax.patch, rows))
frame.set_text("title", "A sum of rows and columns")
frame.set_text("mark 1", "1")
frame.set_text(
    "note 1",
    "Each field is the sum of the number of its row and that of its column, both counted "
    "from the upper left corner and starting at zero.",
    wrap=True,
)
frame.set_text("mark 2", "2")
frame.set_text("note 2", "Made-up data.")
plt.show()
