"""
Beside the axes and around each panel
=====================================

The axes are one item of the rows, with the name ``"axes"``. So a column can stand beside
them, a colour can lie behind a part, and each panel can have rows of its own.
"""

import matplotlib.pyplot as plt

import mplfigurekit as mfk

green, orange = "#0b6e4f", "#d97706"
years = range(2020, 2027)
day = [60, 68, 80, 91, 97, 104, 112]
night = [60, 58, 63, 74, 92, 110, 131]

# %%
# A column beside the axes
# ------------------------
# ``body`` holds the axes. Here a coloured column is beside them, and a `Space` moves the
# source to its lower end. Without a margin, the colour reaches the edges of the figure.

white = {"color": "white", "wrap": True}
theme = mfk.Theme(
    margin=0,
    column_gap=0,
    body=mfk.Row(
        [
            mfk.Col(
                ["title", "subtitle", mfk.Space(), "source"],
                width=4,
                facecolor=green,
                pad=14,
            ),
            mfk.Col("axes", pad=10),
        ]
    ),
    title=white,
    subtitle=white,
    source=white,
)

fig, ax = plt.subplots(FigureClass=mfk.Figure, figsize=(6.4, 3.4), layout="tight")
fig.theme = theme
ax.plot(years, day, color=green)
ax.plot(years, night, color=orange)
ax.spines[["top", "right"]].set_visible(False)
fig.set_title("Night trains have overtaken day trains")
fig.set_subtitle("Passengers of a made-up railway, 2020 = 60")
fig.set_source("Made-up data")

# %%
# Rows that follow the axes
# -------------------------
# With ``within="axes"``, a row starts and ends where the axes do. Its colour still
# reaches the edges of the figure.

fig, ax = plt.subplots(FigureClass=mfk.Figure, figsize=(6.4, 3.4), layout="constrained")
fig.theme = mfk.Theme(
    within="axes",
    header=[mfk.Row([["title", "subtitle"]], facecolor="0.93", pad=6), "legend"],
)
ax.plot(years, day, color=green, label="Day")
ax.plot(years, night, color=orange, label="Night")
fig.set_title("Night trains have overtaken day trains")
fig.set_subtitle("Passengers, 2020 = 60")
fig.legend()

# %%
# Rows of each panel
# ------------------
# ``panel`` lists what is above and below each single axes. The layout engine makes room
# for it. `matplotlib.axes.Axes.set_title` and ``legend`` fill it as usual.

fig, axs = plt.subplots(
    1, 2, FigureClass=mfk.Figure, figsize=(6.4, 3.4), layout="constrained"
)
fig.theme = mfk.Theme(panel=["title", "unit", "legend", "axes", "note"])
for ax, name, values, color in zip(
    axs, ("Day", "Night"), (day, night), (green, orange), strict=True
):
    ax.plot(years, values, color=color, label=name)
    ax.set_title(f"{name} trains")
    ax.set_text("unit", "Passengers, 2020 = 60")
    ax.legend()
axs[1].set_text("note", "Not all lines have night trains.")
fig.set_title("Two kinds of trains")
fig.set_source("Made-up data")
