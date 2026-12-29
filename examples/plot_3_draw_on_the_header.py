"""
Draw on the header
==================

``fig.header.transform`` maps (0, 0) to the lower left corner of the header and (1, 1)
to its upper right one. ``fig.header["topic"].transform`` does so for one item. Any
artist can be drawn on them; it takes no room of its own.
"""

# %%
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import mplfigurekit as mfk

fig, ax = plt.subplots(FigureClass=mfk.Figure, layout="constrained")
fig.theme = mfk.Theme(
    header=[
        mfk.Text("topic", color="white", fontsize=8, fontweight="bold"),
        "title",
        "subtitle",
    ],
    margin=14,
    gap=6,
    pad=14,
)
ax.bar(["2024", "2025", "2026"], [80, 97, 112], color="#0b6e4f")

fig.set_text("topic", " TRANSPORT ")
fig.set_title("More people take the train")
fig.set_subtitle("Passengers in million")

band = Rectangle((0, 0), 1, 1, transform=fig.header.transform, color="#e6f0ec")
badge = Rectangle(
    (0, -0.25), 1, 1.5, transform=fig.header["topic"].transform, color="#0b6e4f"
)
for patch in (band, badge):
    fig.add_artist(patch).set_zorder(-1)  # behind the texts
