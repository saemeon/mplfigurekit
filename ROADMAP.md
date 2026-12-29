# Roadmap
Lay out what goes around the axes of a matplotlib figure: titles, notes, logos, legends.

## In progress
- mpltablekit uses `Frame` for the title, the notes and the source around a table.

## Todo

## Review

## Ideas
- Header and footer for each subfigure, from one theme. The constrained layout cannot arrange one subfigure alone (`KeyError`, tried with matplotlib 3.11), so the kit has to fit the axes into the room left, as it does for a figure without a layout engine.
- Look of legends in the theme, `Theme(legend=dict(...))` with the keywords of matplotlib. Two things that matplotlib does not offer: entries in rows from left to right, and square keys for bars.
- Headers of panels in one row of axes start at the same height.
- Bold words in a text that wraps, e.g. "**Source:** Bank". Mathtext can do it, but needs four settings.
- An item inside the axes, at a corner, e.g. a logo.
- An item beside the axes that is centred on them without their labels.
- Review of the core by several models (owner).

## Topics
