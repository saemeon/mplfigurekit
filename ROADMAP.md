# Roadmap
Lay out what goes around the axes of a matplotlib figure: titles, notes, logos, legends.

## In progress
- mpltablekit uses `Frame` for the title, the notes and the source around a table.

## Todo

## Review

## Ideas
- Header and footer for each subfigure, from one theme. The constrained layout cannot arrange one subfigure alone (`KeyError`, tried with matplotlib 3.11), so the kit has to fit the axes into the room left, as it does for a figure without a layout engine.
- Warn if the rows of a panel leave the figure, which happens without a layout engine.
- An item over the tick labels at the left of the axes, e.g. the unit above the y axis.
- A subpackage `plots` with charts that matplotlib and seaborn do not have, first a fan chart from given quantiles: takes an axes and arrays, and the core never imports it. After 0.2.
- Headers of panels in one row of axes start at the same height.
- `Axes.line_label` in a scaled theme: the texts grow, but the distance to the axes and the leaders do not.
- A font size with a name, e.g. `legend={"fontsize": "small"}`, is wrong after `Theme.scaled`.
- A look for the titles of panels in the `Theme`; now each one needs a `Text` in `Theme.panel`.
- Review of the core by several models (owner).

## Topics
