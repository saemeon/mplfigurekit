"""
A first header and footer
=========================

``FigureClass=mfk.Figure`` makes a figure with a header above its axes and a footer
below them. Both are as high as their texts.
"""

# %%
import matplotlib.pyplot as plt

import mplfigurekit as mfk

years = ["2022", "2023", "2024", "2025", "2026"]

fig, ax = plt.subplots(FigureClass=mfk.Figure, layout="constrained")
ax.plot(years, [61, 74, 80, 97, 112])

fig.set_title("More people take the train")
fig.set_subtitle("Passengers in million")
fig.set_footnote("Without tram and bus.")
_ = fig.set_source("Made-up data")

# %%
# Long texts
# ----------
# A text with ``wrap=True`` breaks into lines, and the axes make room. Set it in the
# theme for all figures, or in the call for one. Any other property of
# ``matplotlib.text.Text`` works in the same way.

fig, ax = plt.subplots(FigureClass=mfk.Figure, layout="constrained")
fig.theme = mfk.Theme(title={"fontsize": 15, "wrap": True}, source_format="Data: {}")
ax.plot(years, [61, 74, 80, 97, 112])

fig.set_title("More people take the train, and the night trains did most of it")
fig.set_subtitle("Passengers in million", color="C0")
_ = fig.set_source("made up")
