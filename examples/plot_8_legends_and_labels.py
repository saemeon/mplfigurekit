"""
Legends, labels of lines, and coloured words
============================================

`Theme` sets the look of all legends once. For lines, names at their ends or coloured words
in the title are often easier to read than a legend.
"""

import matplotlib.pyplot as plt
import numpy as np

import mplfigurekit as mfk

years = np.arange(2018, 2027)
day = np.array([60, 61, 40, 52, 66, 80, 91, 104, 112])
night = np.array([22, 20, 8, 11, 19, 31, 42, 55, 71])
abroad = np.array([30, 33, 12, 18, 35, 47, 55, 62, 68])

# %%
# The look of a legend
# --------------------
# ``legend`` takes the properties of matplotlib.

theme = mfk.Theme(
    header=["title", mfk.Row("legend", gap=6)],
    legend={"fontsize": 9, "handletextpad": 0.5, "labelcolor": "0.3"},
)
fig, ax = plt.subplots(FigureClass=mfk.Figure, layout="constrained")
fig.theme = theme
ax.bar(years, day, label="Day trains", color="#0b6e4f")
ax.bar(years, night, bottom=day, label="Night trains", color="#d97706")
ax.plot(years, day + night, "k-o", label="Total")
fig.set_title("Passengers in million")
_ = fig.legend()

# %%
# Labels at the ends of lines
# ---------------------------
# Each label has the colour of its line. Labels that would overlap move apart.

fig, ax = plt.subplots(FigureClass=mfk.Figure, layout="constrained")
fig.theme = theme
for label, values in {"Day": day, "Night": night, "Abroad": abroad}.items():
    ax.plot(years, values, label=label)
ax.margins(x=0)
ax.spines[["top", "right"]].set_visible(False)
ax.line_label()
fig.set_title("Passengers in million")

# %%
# Words with a look of their own
# ------------------------------
# A text can be a list of parts. A part is a string, or a string with properties of
# matplotlib. The text breaks into lines as before.

bold = {"fontweight": "bold"}
fig, ax = plt.subplots(FigureClass=mfk.Figure, layout="constrained")
fig.theme = mfk.Theme(
    title={"wrap": True},
    footnote={"wrap": True},
    source_format=[("Source:", bold), " {}"],
)
ax.plot(years, day, color="#0b6e4f")
ax.plot(years, night, color="#d97706")
fig.set_title(
    [
        "More people take the ",
        ("day train", {"color": "#0b6e4f"}),
        " than ever, and the ",
        ("night train", {"color": "#d97706"}),
        " grows even faster",
    ]
)
fig.set_footnote(
    [("Note:", bold), " Passengers in million, without journeys to other countries."]
)
fig.set_source("Made-up data")
plt.show()
