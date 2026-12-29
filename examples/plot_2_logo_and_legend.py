"""
Logo and legend
===============

``"logo"`` and ``"legend"`` are items of a row as the texts are.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np

import mplfigurekit as mfk

# A ring as the logo; a path to a PNG file works too
y, x = np.mgrid[-1:1:200j, -1:1:200j]
logo = np.zeros((200, 200, 4))
logo[..., :3] = (0.04, 0.43, 0.31)
logo[..., 3] = (np.hypot(x, y) < 0.98) & (np.hypot(x, y) > 0.45)

fig, ax = plt.subplots(FigureClass=mfk.Figure, layout="constrained")
fig.theme = mfk.Theme(
    header=[
        mfk.Row(
            [["title", "subtitle"], mfk.Col("logo", align="right")],
            va="center",
        ),
        "legend",
    ],
    logo=logo,
    logo_height=30,
)
years = ["2022", "2023", "2024", "2025", "2026"]
ax.plot(years, [61, 74, 80, 97, 112], label="Day trains")
ax.plot(years, [12, 13, 19, 25, 31], label="Night trains")
ax.plot(years, [9, 11, 12, 15, 18], label="Trains abroad")

fig.set_title("More people take the train")
fig.set_subtitle("Passengers in million")
_ = fig.legend()  # as many columns as fit
