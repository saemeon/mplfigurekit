"""
Figures of other tools
======================

``mfk.apply`` gives an existing figure the header and the footer. The figure stays the
same object, so this works after pandas, seaborn or any other tool that draws with
matplotlib.
"""

# %%
import pandas as pd

import mplfigurekit as mfk

trains = pd.DataFrame(
    {"Day": [80, 97, 112], "Night": [19, 25, 31]}, index=["2024", "2025", "2026"]
)
ax = trains.plot.barh(stacked=True, width=0.7)

fig = mfk.apply(ax).figure
fig.set_title("More people take the train")
fig.set_subtitle("Passengers in million")
fig.set_source("Made-up data")
fig.tight_layout()
