"""
A style of your own
===================

Subclass ``Figure`` and ``Axes`` to give many figures the same look. ``set_style`` runs
once for each axes, before anything is drawn in it.
"""

# %%
import matplotlib.pyplot as plt

import mplfigurekit as mfk


class Axes(mfk.Axes):
    def set_style(self):
        self.spines[["top", "right", "left"]].set_visible(False)
        self.tick_params(left=False)
        self.grid(axis="y", color="0.88")
        self.set_axisbelow(True)


class Figure(mfk.Figure):
    axes_class = Axes
    theme = mfk.Theme(
        header=[mfk.Col(["title", "subtitle"], align="center")],
        footer=[mfk.Line(0.5, color="0.6"), "source"],
        title={"fontfamily": "serif", "fontweight": "normal", "fontsize": 16},
        subtitle={"fontfamily": "serif", "fontstyle": "italic"},
        margin=14,
        align_axes=True,
    )


fig, axs = plt.subplots(
    1, 2, FigureClass=Figure, figsize=(7, 3.6), layout="constrained"
)
axs[0].bar(["2024", "2025", "2026"], [80, 97, 112], color="#0b6e4f")
axs[1].bar(["2024", "2025", "2026"], [19, 25, 31], color="#d97706")
fig.set_title("More people take the train")
fig.set_subtitle("Passengers in million, day trains and night trains")
_ = fig.set_source("Made-up data")

# %%
# For slides, ``Theme.scaled`` makes all sizes and distances of the header and the
# footer larger.

fig, ax = plt.subplots(FigureClass=Figure, layout="constrained")
fig.theme = fig.theme.scaled(1.4)
ax.bar(["2024", "2025", "2026"], [80, 97, 112], color="#0b6e4f")
fig.set_title("More people take the train")
_ = fig.set_source("Made-up data")
