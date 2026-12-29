"""
Rows and columns
================

``Theme(header=[...])`` lists the rows of the header from top to bottom. An item of a
row is the name of a text. The names ``"title"``, ``"subtitle"``, ``"footnote"`` and
``"source"`` have a look already; with ``fig.set_text``, any other name works too.
"""

# %%
import matplotlib.pyplot as plt

import mplfigurekit as mfk


def chart(**theme):
    """Return a figure with a line chart."""
    fig, ax = plt.subplots(
        FigureClass=mfk.Figure, figsize=(6, 3.4), layout="constrained"
    )
    fig.theme = mfk.Theme(**theme)
    ax.plot(["2022", "2023", "2024", "2025", "2026"], [61, 74, 80, 97, 112])
    ax.spines[["top", "right"]].set_visible(False)
    return fig


# %%
# Side by side
# ------------
# A ``Row`` puts its children side by side. ``Col`` sets the alignment of one of them,
# and ``Text`` the look of a text.

fig = chart(
    header=[
        mfk.Row(["title", mfk.Col(mfk.Text("date", color="C0"), align="right")]),
        "subtitle",
        mfk.Line(0.8, color="0.7"),
    ]
)
fig.set_title("More people take the train")
fig.set_subtitle("Passengers in million")
_ = fig.set_text("date", "June 2026")

# %%
# Columns that line up
# --------------------
# ``width`` is in twelfths of the row. Columns with a width start at the same place in
# each row. A list in a column has its items above each other.

number = {"fontsize": 16, "fontweight": "bold", "color": "C0"}
fig = chart(
    header=[
        "title",
        mfk.Row(
            [
                mfk.Col([mfk.Text("all", **number), "all label"], width=4),
                mfk.Col([mfk.Text("night", **number), "night label"], width=4),
                mfk.Col([mfk.Text("abroad", **number), "abroad label"], width=4),
            ],
            gap=8,
        ),
    ],
    footer=[
        mfk.Row([mfk.Col("source", width=8), mfk.Col("page", width=4, align="right")])
    ],
    text={"fontsize": 8, "color": "0.35"},
)
fig.set_title("More people take the train")
for name, value in {"all": "112", "night": "31", "abroad": "18"}.items():
    fig.set_text(name, value)
    fig.set_text(f"{name} label", f"{name}, in million")
fig.set_source("Made-up data")
_ = fig.set_text("page", "3")
