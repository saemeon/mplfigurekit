"""Write the first page of the docs from the README, and its picture.

Run it after a change of the README: ``uv run python docs/make_index.py``.
"""

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

DOCS = Path(__file__).parent
RAW = "https://raw.githubusercontent.com/saemeon/mplfigurekit/main/docs/"
MORE = """## Sizes and room

- Distances, line widths and lengths are in points: `margin`, `gap`, `column_gap` and `pad` of the `Theme`, and `gap` of one `Row` or `Line`.
- The `width` of a `Col` is in twelfths of the row, as in Bootstrap, and columns with a width line up over the rows. Columns without one are equally wide, unless one needs more and the others have room to spare.
- A text with `wrap=True` breaks into lines before it reaches its neighbour, and a legend gets as many columns as fit. If an item still has too little room, a warning names it.
- With the constrained or the tight layout, the axes with their labels fill the room between the header and the footer. `Theme(align_axes=True)` gives them the side margins of the header too.

## Where next

- The [gallery](auto_examples/index.rst) shows each step as code to copy.
- The [API reference](api.md) lists every name.

```{toctree}
:hidden:

Gallery <auto_examples/index>
api
```
"""


def make_index(readme: str) -> str:
    """Return the text of the first page."""
    body = readme[readme.index("# mplfigurekit") : readme.index("## Works with")]
    start, end = body.index("**Full documentation"), body.index("## Installation")
    return (body[:start] + body[end:]).replace(RAW, "") + MORE


if __name__ == "__main__":
    readme = (DOCS.parent / "README.md").read_text("utf-8")
    (DOCS / "index.md").write_text(make_index(readme), "utf-8")
    (code,) = re.findall(r"```python\n(.*?)```", readme, re.DOTALL)
    save = f"fig.savefig({str(DOCS / 'assets/showcase.png')!r}, dpi=200)"
    exec(code.replace("plt.show()", save))
