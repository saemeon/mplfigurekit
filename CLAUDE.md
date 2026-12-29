# mplfigurekit

hub: toolkit
kind: library
stage: alpha
naming reference: matplotlib

Lay out what goes around the axes of a matplotlib figure: titles, notes, logos, legends. With classes to subclass for a house style. A sibling of mpltablekit: same setup, same words (`align`, `va`, `pad`, `transform`).

## Commands
- Setup: `uv sync --group dev`
- Tests: `uv run pytest -q`
- Lint: `uv run prek run --all-files`
- Docs: `uv run sphinx-build -W --keep-going -b html docs docs/_build/html` (strict; runs every example)
- After a change of the README: `uv run python docs/make_index.py` (first page of the docs and its picture)

## Facts
- Read `devdocs/memory.md` before larger tasks.
- mpl-brandpacker depends on this package, never the other way round.
- The package touches no global state of matplotlib and knows nothing of pyplot.
- Everything is placed at draw time, so the order of calls does not matter.
- Output is figures: look at a chart after a visual change.
