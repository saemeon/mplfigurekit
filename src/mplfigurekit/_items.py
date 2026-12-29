"""What a figure holds and how it is arranged, as plain values.

A `Row` has its children side by side, a `Col` has them above each other. Both nest, and
their leaves are the texts, the logo, the legend, lines, spaces and the axes.
"""

from __future__ import annotations

import dataclasses
import functools
from collections.abc import Iterator, Sequence
from typing import Any, Literal

import matplotlib.text
import numpy as np
from matplotlib import cbook
from matplotlib.colors import is_color_like
from matplotlib.font_manager import FontProperties
from matplotlib.image import imread

AXES = "axes"
OTHERS = ("logo", "legend", AXES)
"""Names that are not those of texts."""
SIDES = {"left": 0.0, "center": 0.5, "right": 1.0}
WITHIN = ("figure", "axes", "labels")
_TWELVE = 12
_TINY = 1e-6


class Text:
    """Text with its look.

    Its name alone, e.g. ``"date"``, is the same with the look of the theme.

    Parameters
    ----------
    name : str
        ``"title"``, ``"subtitle"``, ``"footnote"``, ``"source"``, or a name of your own
        that `Figure.set_text` takes.
    **properties
        `~matplotlib.text.Text` properties; each wins over the theme.
    """

    def __init__(self, name: str, /, **properties: Any) -> None:
        if name in OTHERS:
            raise ValueError(f"{name!r} is not a text; use its name alone")
        self.name = name
        # one name per property, since "size" and "fontsize" are the same
        self.properties = cbook.normalize_kwargs(properties, matplotlib.text.Text)
        for key in self.properties:
            if key != "fontproperties" and not hasattr(
                matplotlib.text.Text, f"set_{key}"
            ):
                raise ValueError(f"{name}: a text has no property {key!r}")

    def __repr__(self) -> str:
        """Return the call that makes it."""
        parts = [repr(self.name), *(f"{k}={v!r}" for k, v in self.properties.items())]
        return f"Text({', '.join(parts)})"


@dataclasses.dataclass(frozen=True)
class Line:
    """Horizontal line.

    Parameters
    ----------
    linewidth : float
        Thickness, in points.
    length : float, optional
        Length in points. If None, as long as there is room.
    color : color
        Colour of the line.
    gap : float, optional
        Distance to the item above, in points. If None, that of the theme.
    """

    linewidth: float = 0.8
    length: float | None = None
    color: Any = "black"
    gap: float | None = None


@dataclasses.dataclass(frozen=True, eq=False)
class Image:
    """Image, e.g. an icon of a licence or a second logo.

    Parameters
    ----------
    image : path-like or array
        Image file, or pixels as `matplotlib.pyplot.imread` returns them.
    height : float
        Height in points; the width follows.
    gap : float, optional
        Distance to the item above, in points. If None, that of the theme.
    """

    image: Any
    height: float = 20
    gap: float | None = None

    @functools.cached_property
    def pixels(self) -> np.ndarray:
        """The image as an array of rows and columns with their colours."""
        given = self.image
        pixels = np.asarray(given if hasattr(given, "shape") else imread(given))
        if pixels.ndim == 2:  # grey, which matplotlib would draw with a colormap
            pixels = np.stack([pixels] * 3, axis=-1)
        return pixels

    @property
    def width(self) -> float:
        """Width in points."""
        rows, columns = self.pixels.shape[:2]
        return self.height * columns / rows


@dataclasses.dataclass(frozen=True)
class Space:
    """Empty space.

    Parameters
    ----------
    height : float, optional
        Height in points. If None, all the height that is left in the column, so that
        what follows is at its lower end.
    width : float
        Width in points, e.g. for a bar of colour:
        ``Col(Space(width=4), width="auto", facecolor="C0")``.
    """

    height: float | None = None
    width: float = 0


@dataclasses.dataclass(frozen=True)
class Col:
    """Items above each other, as a column of a `Row`.

    Parameters
    ----------
    children : item or list of items
        An item is the name of a text or a `Text`, ``"logo"``, ``"legend"``, ``"axes"``,
        a `Line`, an `Image`, a `Space`, a `Row` or a `Col`. Without children, the column is empty
        and as wide as *width*.
    width : float or "auto", optional
        Twelfths of the row, e.g. 6 for its half, or ``"auto"`` for the width of the
        children. If None, the columns without a width share the rest equally, and one
        that needs more gets it if the others do not need it.
    align : {"left", "center", "right"}
        Horizontal place of the children in the column.
    facecolor : color, optional
        Colour behind the column, over the whole height of its row.
    pad : float or (left, bottom, right, top)
        Distance of the children from the edges of the column, in points.
    """

    children: Any = ()
    _: dataclasses.KW_ONLY
    width: float | Literal["auto"] | None = None
    align: Literal["left", "center", "right"] = "left"
    facecolor: Any = None
    pad: float | tuple[float, float, float, float] = 0

    def __post_init__(self) -> None:
        """Check the values, so that a typo shows here and not in a chart."""
        _check_choice("align", self.align, tuple(SIDES))
        _check_block(self)
        if self.width is None or self.width == "auto":
            return
        if isinstance(self.width, str) or not 0 < self.width <= _TWELVE:
            raise ValueError(
                f"width: {self.width!r}; use twelfths of the row, 1 to 12, or 'auto'"
            )

    @property
    def share(self) -> float:
        """Part of the row that *width* gives, from 0 to 1; 0 if it gives none."""
        width = self.width
        return 0 if width is None or isinstance(width, str) else width / _TWELVE


@dataclasses.dataclass(frozen=True)
class Row:
    """Columns side by side.

    ``Row(["title", Col("date", align="right")])`` has the title at the left and the date
    at the right. If the columns are too wide together, the widest ones get less room: a
    text with ``wrap=True`` and a legend break into lines.

    Parameters
    ----------
    children : item or list of items
        Each is a `Col`, or what a column can hold; a list in the list is a column.
        Columns with a *width* in twelfths have the same place in each row. Any other
        column takes no room if the figure does not have its children.
    gap : float, optional
        Distance to the item above, in points. If None, that of the theme.
    column_gap : float, optional
        Distance between two columns, in points. If None, that of the theme.
    va : {"baseline", "top", "center", "bottom"}
        Vertical alignment of the columns. The baseline is that of the last line.
    within : {"figure", "axes", "labels"}, optional
        What the columns are between: the margins of the figure, the outer edges of the
        axes, or those of the axes with their labels. If None, as the theme says. It
        counts for the rows of the theme, not for a row in a column.
    facecolor : color, optional
        Colour behind the row, over all the width there is. A row of the theme reaches
        the edges of the figure, since the margins are inside of it.
    pad : float or (left, bottom, right, top)
        Distance of the columns from the edges of the row, in points. Where the figure
        has a margin, the larger one of the two counts.
    """

    children: Any
    _: dataclasses.KW_ONLY
    gap: float | None = None
    column_gap: float | None = None
    va: Literal["baseline", "top", "center", "bottom"] = "baseline"
    within: Literal["figure", "axes", "labels"] | None = None
    facecolor: Any = None
    pad: float | tuple[float, float, float, float] = 0

    def __post_init__(self) -> None:
        """Check the values, so that a typo shows here and not in a chart."""
        _check_choice("va", self.va, ("baseline", "top", "center", "bottom"))
        if self.within is not None:
            check_within(self.within)
        _check_block(self)
        total = sum(col.share for col in self.cols)
        others = any(not col.share for col in self.cols)
        if total > 1 + _TINY or (total > 1 - _TINY and others):
            widths = [col.width for col in self.cols]
            raise ValueError(
                f"width: the columns have {widths}; together, they have 12 twelfths"
            )

    @property
    def cols(self) -> tuple[Col, ...]:
        """The children, each as a `Col`."""
        children = as_list(self.children)
        return tuple(c if isinstance(c, Col) else Col(c) for c in children)


def check_within(within: str) -> None:
    """Raise a ValueError if *within* is not known."""
    _check_choice("within", within, WITHIN)


def _check_choice(name: str, value: str, known: tuple[str, ...]) -> None:
    if value not in known:
        raise ValueError(f"{name}: {value!r}; use one of {known}")


def _check_block(item: Row | Col) -> None:
    if item.facecolor is not None and not is_color_like(item.facecolor):
        raise ValueError(f"facecolor: {item.facecolor!r} is not a color")
    pads = get_sides(item.pad)
    if len(pads) != 4 or min(pads) < 0:
        raise ValueError(
            f"pad: {item.pad!r}; use a number or (left, bottom, right, top), 0 or more"
        )


def get_sides(distance: float | Sequence[float]) -> tuple[float, ...]:
    """Return *distance* for the left, the bottom, the right and the top."""
    if isinstance(distance, int | float):
        return (distance,) * 4
    return tuple(distance)


def as_list(items: Any) -> Sequence[Any]:
    """Return *items* as a list, also if it is a single one."""
    single = str | Text | Line | Image | Space | Row | Col
    return [items] if isinstance(items, single) else items


def get_leaves(items: Any) -> Iterator[Any]:
    """Yield the leaves in *items*; raise a TypeError for what is no item."""
    if isinstance(items, str | Text | Line | Image | Space):
        yield items
    elif isinstance(items, Row | Col):
        yield from get_leaves(items.children)
    elif isinstance(items, Sequence):
        for item in items:
            yield from get_leaves(item)
    else:
        raise TypeError(
            f"{items!r} is not a name, a Text, a Row, a Col, a Line, an Image, a Space "
            "or a list of these"
        )


def get_names(items: Any) -> Iterator[str]:
    """Yield the names in *items*, in reading order."""
    for leaf in get_leaves(items):
        if isinstance(leaf, str | Text):
            yield leaf if isinstance(leaf, str) else leaf.name


def scale(item: Any, factor: float) -> Any:
    """Return *item* with all its sizes and distances times *factor*."""
    if isinstance(item, str):
        return item
    if isinstance(item, Text):
        return Text(item.name, **scale_font(item.properties, factor))
    if not dataclasses.is_dataclass(item) or isinstance(item, type):
        return [scale(child, factor) for child in item]
    changes: dict[str, Any] = {
        name: value * factor
        for name in ("linewidth", "length", "height", "gap", "column_gap")
        if (value := getattr(item, name, None)) is not None
    }
    if isinstance(item, Space):
        changes["width"] = item.width * factor
    if isinstance(item, Row | Col):
        changes["children"] = scale(item.children, factor)
        changes["pad"] = tuple(side * factor for side in get_sides(item.pad))
    return dataclasses.replace(item, **changes)


def scale_font(properties: Any, factor: float) -> dict[str, Any]:
    """Return text *properties* with the font size, if there is one, times *factor*."""
    scaled = cbook.normalize_kwargs(dict(properties), matplotlib.text.Text)
    if "fontsize" in scaled:
        size = FontProperties(size=scaled["fontsize"]).get_size_in_points()
        scaled["fontsize"] = size * factor
    return scaled
