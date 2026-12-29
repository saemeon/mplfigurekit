"""The geometry: how much room each item needs, and which box it gets.

It knows the items of `_items` and nothing of matplotlib. The size of a leaf comes from a
function, and the result is a list of boxes. Each item is measured first, for the width
that it has, and then arranged in a box.
"""

from __future__ import annotations

import dataclasses
import itertools
import math
from typing import TYPE_CHECKING, Any, NamedTuple

from ._items import (
    AXES,
    SIDES,
    Col,
    Image,
    Line,
    Row,
    Space,
    Text,
    as_list,
    get_names,
    get_sides,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

_TINY = 1e-6


class Box(NamedTuple):
    """Rectangle; *y0* is its lower edge."""

    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def width(self) -> float:
        """Distance of the left and the right edge."""
        return self.x1 - self.x0

    @property
    def height(self) -> float:
        """Distance of the lower and the upper edge."""
        return self.y1 - self.y0

    def shrink(self, inset: Inset) -> Box:
        """Return the box without *inset*."""
        x0, x1 = self.x0 + inset.left, self.x1 - inset.right
        return Box(x0, self.y0 + inset.bottom, max(x0, x1), self.y1 - inset.top)


class Inset(NamedTuple):
    """Distances from the edges of a box to what is in it."""

    left: float = 0
    bottom: float = 0
    right: float = 0
    top: float = 0

    @classmethod
    def around(cls, item: Any, margin: Inset, point: float) -> Inset:
        """Return the inset of *item*: its pad, or the margin where that is larger."""
        pads = get_sides(item.pad)
        return cls(*(max(pad * point, m) for pad, m in zip(pads, margin, strict=True)))


_NO_INSET = Inset()


class Size(NamedTuple):
    """Room that an item needs; *above* is the part above its baseline."""

    width: float = 0
    height: float = 0
    above: float = 0


class Placed(NamedTuple):
    """Box of a leaf.

    *room* is the width that it could have, *side* is 0 for the left, 0.5 for the centre
    and 1 for the right, and *limits* are where the neighbours or the edges are.
    """

    item: Any
    box: Box
    room: float
    side: float
    limits: tuple[float, float]


class Block(NamedTuple):
    """Box with a colour, behind what is arranged after it."""

    color: Any
    box: Box


@dataclasses.dataclass(frozen=True)
class Distances:
    """Distances of a theme, in pixels; *point* is the size of a point."""

    point: float
    gap: float
    column_gap: float
    to_axes: tuple[float, float]


@dataclasses.dataclass(frozen=True)
class Region:
    """Where rows are arranged.

    Attributes
    ----------
    box : Box
        The whole region, e.g. the figure.
    margin : Inset
        Inset of the first row at the top, of the last row at the bottom, and of all
        rows at the sides.
    axes_margin : Inset
        Inset of the axes, if they are a row of their own.
    sides : mapping
        Left and right inset for each value of ``Row.within``, instead of the margin.
    within : str
        The one for a row that says nothing.
    """

    box: Box
    margin: Inset = _NO_INSET
    axes_margin: Inset = _NO_INSET
    sides: Mapping[str, tuple[float, float]] = dataclasses.field(default_factory=dict)
    within: str = "figure"


class Arranger:
    """Arranges rows in a region.

    Parameters
    ----------
    measure_leaf : callable
        Returns the `Size` of the item with a name, if it has a given width.
    distances : Distances
        Distances between the items.

    Attributes
    ----------
    result : list of Placed and Block
        What has been arranged; a block is before what is on it.
    """

    def __init__(
        self, measure_leaf: Callable[[str, float], Size], distances: Distances
    ) -> None:
        self.measure_leaf, self.distances = measure_leaf, distances
        self.result: list[Placed | Block] = []
        self._sizes: dict[tuple[str, float], Size] = {}

    # --- the rows of a region ------------------------------------------------

    def arrange(self, rows: Sequence[Any], region: Region) -> list[Box]:
        """Arrange *rows* from the top to the bottom of *region*.

        Returns the box of each row; one without content has no height.
        """
        box = region.box
        stack = self.stack_region(rows, region)
        boxes = self.place_stack(stack, box, 0, (box.x0, box.x1))
        result, y = [], box.y1
        for row in rows:
            entry = next((i for i, e in enumerate(stack) if e.item is row), None)
            found = Box(box.x0, y, box.x1, y) if entry is None else boxes[entry]
            result.append(found)
            y = found.y0
        return result

    def get_height(self, rows: Sequence[Any], region: Region) -> float:
        """Return the height that *rows* need in *region*, without the axes."""
        stack = self.stack_region(rows, region)
        return sum(entry.gap + entry.size.height for entry in stack)

    def stack_region(self, rows: Sequence[Any], region: Region) -> list[Entry]:
        shown = [i for i, row in enumerate(rows) if self.is_shown(row)]
        insets = []
        for number, row in enumerate(rows):
            if row == AXES:
                insets.append(region.axes_margin)
                continue
            # what holds the axes cannot follow them
            follows = getattr(row, "within", None) or region.within
            within = "figure" if self.has_axes(row) else follows
            margin = region.margin
            left, right = region.sides.get(within, (margin.left, margin.right))
            top = margin.top if shown and number == shown[0] else 0
            bottom = margin.bottom if shown and number == shown[-1] else 0
            insets.append(Inset(left, bottom, right, top))
        return self.stack(rows, region.box.width, insets)

    def is_shown(self, item: Any) -> bool:
        """Return whether *item* holds something that takes height."""
        return self.has_axes(item) or self.measure(item, math.inf).height > 0

    @staticmethod
    def has_axes(item: Any) -> bool:
        """Return whether the axes are in *item*, so that it gets the height left."""
        return AXES in get_names(item)

    # --- measuring -----------------------------------------------------------

    def measure(self, item: Any, width: float, margin: Inset = _NO_INSET) -> Size:
        """Return the size of *item* if it has *width*; it can be wider than that.

        With an infinite *width*, it is the size without a line break. The axes and a
        space without a height count as empty: they get what the others leave.
        """
        point = self.distances.point
        if isinstance(item, Row):
            return self.measure_row(item, width, margin)
        if any(margin) and not isinstance(item, Col):
            return self.measure(Col(item), width, margin)
        if isinstance(item, Col):
            inset = Inset.around(item, margin, point)
            sides = inset.left + inset.right
            size = self.measure(item.children, max(width - sides, 0))
            if not (size.height or size.width or self.has_axes(item)):
                return Size()
            return Size(
                size.width + sides,
                size.height + inset.top + inset.bottom,
                size.above + inset.top,
            )
        if isinstance(item, Line):
            thickness = item.linewidth * point
            if item.length is not None:
                return Size(item.length * point, thickness, thickness)
            # without a limit, a line needs no room
            return Size(width if math.isfinite(width) else 0, thickness, thickness)
        if isinstance(item, Image):
            height = item.height * point
            return Size(item.width * point, height, height)
        if isinstance(item, Space):
            return Size(item.width * point, (item.height or 0) * point, 0)
        if isinstance(item, Text):
            return self.measure(item.name, width)
        if isinstance(item, str):
            if item == AXES:
                return Size()
            if (item, width) not in self._sizes:
                self._sizes[item, width] = self.measure_leaf(item, width)
            return self._sizes[item, width]
        stack = self.stack(item, width)
        if not stack:
            return Size()
        height = sum(entry.gap + entry.size.height for entry in stack)
        last = stack[-1].size
        return Size(
            max(entry.size.width for entry in stack),
            height,
            height - last.height + last.above,
        )

    def measure_row(self, row: Row, width: float, margin: Inset) -> Size:
        inset = Inset.around(row, margin, self.distances.point)
        sides = inset.left + inset.right
        cols, inner = row.cols, max(width - sides, 0)
        if math.isfinite(inner):
            rooms = [room for _, room in self.share(row, inner)]
        else:
            rooms = [math.inf] * len(cols)
        sizes = [self.measure(col, room) for col, room in zip(cols, rooms, strict=True)]
        height = above = max((size.height for size in sizes), default=0)
        if not height and not self.has_axes(row):
            return Size()
        if row.va == "baseline":
            above = max(size.above for size in sizes)
            height = above + max(size.height - size.above for size in sizes)
        # a row fills its width, unless each column is as wide as its children
        fills = any(
            col.width != "auto" and (col.share or size.height or self.has_axes(col))
            for col, size in zip(cols, sizes, strict=True)
        )
        if not math.isfinite(inner):
            inner = self.get_row_width(row, sizes)
        elif not fills:
            inner = min(inner, self.get_row_width(row, sizes))
        return Size(inner + sides, height + inset.top + inset.bottom, above + inset.top)

    def get_row_width(self, row: Row, sizes: list[Size]) -> float:
        """Return the width of a row in which each column has the width it needs."""
        gap = self.get_column_gap(row)
        pairs = list(zip(row.cols, sizes, strict=True))
        cells = [(s.width + gap) / col.share for col, s in pairs if col.share]
        others = sum(
            s.width + gap for col, s in pairs if not col.share and (s.height or s.width)
        )
        if others:
            cells.append(others / (1 - sum(col.share for col in row.cols)))
        return max(max(cells, default=0) - gap, 0)

    def get_column_gap(self, row: Row) -> float:
        """Return the distance between two columns of *row*."""
        if row.column_gap is None:
            return self.distances.column_gap
        return row.column_gap * self.distances.point

    # --- the height: items above each other ----------------------------------

    @dataclasses.dataclass(frozen=True)
    class Entry:
        """Item of a stack, with the gap above it."""

        item: Any
        gap: float
        size: Size
        margin: Inset

    def stack(
        self, items: Any, width: float, margins: Sequence[Inset] | None = None
    ) -> list[Entry]:
        """Return the items that hold something, from top to bottom."""
        items = as_list(items)
        margins = margins or [_NO_INSET] * len(items)
        entries: list[Arranger.Entry] = []
        for item, margin in zip(items, margins, strict=True):
            size = self.measure(item, width, margin)
            stretches = isinstance(item, Space) or self.has_axes(item)
            if size.height or stretches:
                above = entries[-1].item if entries else None
                entries.append(
                    self.Entry(item, self.get_gap(above, item), size, margin)
                )
        return entries

    def get_gap(self, above: Any, item: Any) -> float:
        """Return the distance of *item* to the one *above* it."""
        if above is None or isinstance(above, Space) or isinstance(item, Space):
            return 0
        if self.has_axes(item):
            return self.distances.to_axes[0]
        if self.has_axes(above):
            return self.distances.to_axes[1]
        gap = getattr(item, "gap", None)
        return self.distances.gap if gap is None else gap * self.distances.point

    def place_stack(
        self, stack: list[Entry], box: Box, side: float, limits: tuple[float, float]
    ) -> list[Box]:
        """Place *stack* in *box*; what stretches gets the height that is left.

        Returns the box of each entry.
        """
        left = box.height - sum(entry.gap + entry.size.height for entry in stack)
        stretching = [e for e in stack if self.has_axes(e.item)] or [
            e for e in stack if isinstance(e.item, Space) and e.item.height is None
        ]
        y, boxes = box.y1, []
        for entry in stack:
            y -= entry.gap
            height = entry.size.height
            if any(entry is other for other in stretching):
                height += left / len(stretching)
            room = Box(box.x0, y - height, box.x1, y)
            self.place(entry.item, room, side, limits, entry.margin)
            boxes.append(room)
            y -= height
        return boxes

    # --- the width: columns side by side -------------------------------------

    def share(self, row: Row, width: float) -> list[tuple[float, float]]:
        """Return the start and the room of each column of *row*, in *width*."""
        cols, gap = row.cols, self.get_column_gap(row)
        # a cell is a column and the gap behind it, so that equal widths have equal
        # places in each row, whatever the number of columns
        cells = [col.share * (width + gap) for col in cols]
        needs = {
            i: size.width
            for i, col in enumerate(cols)
            if not col.share
            and ((size := self.measure(col, math.inf)).width or self.is_shown(col))
        }
        rest = width + gap - sum(cells) - gap * len(needs)
        if sum(needs.values()) <= rest + _TINY:
            rooms = {i: need for i, need in needs.items() if cols[i].width == "auto"}
            free = {i: need for i, need in needs.items() if i not in rooms}
            rooms |= _fill(free, rest - sum(rooms.values()))
        else:
            rooms = self.squeeze(cols, needs, rest)
        for i, room in rooms.items():
            cells[i] = room + gap
        starts = itertools.accumulate(cells, initial=0)
        return [
            (start, max(cell - gap, 0))
            for start, cell in zip(starts, cells, strict=False)
        ]

    def squeeze(
        self, cols: Sequence[Col], needs: dict[int, float], rest: float
    ) -> dict[int, float]:
        """Return the room of each column in *needs*, which need more than *rest*.

        A column that needs less than an equal share gets what it needs, and the others
        share what is left.
        """
        needs, rooms = dict(needs), {}
        while needs:
            equal = max(rest / len(needs), 0)
            settled = [i for i, need in needs.items() if need <= equal]
            if not settled:
                # a logo cannot get narrower, and a text only if it wraps
                needs = {i: self.measure(cols[i], equal).width for i in needs}
                settled = [i for i, need in needs.items() if need > equal + 1]
            for i in settled or list(needs):
                need = needs.pop(i)
                rooms[i] = min(need, max(rest, 0)) if settled else equal
                rest -= rooms[i]
        return rooms

    # --- placing -------------------------------------------------------------

    def place(
        self,
        item: Any,
        box: Box,
        side: float,
        limits: tuple[float, float],
        margin: Inset = _NO_INSET,
    ) -> None:
        """Place *item* at the top of *box*, and at its *side*."""
        if any(margin) and not isinstance(item, Row | Col):
            item = Col(item)
        if isinstance(item, Row | Col):
            if item.facecolor is not None:
                self.result.append(Block(item.facecolor, box))
            if isinstance(item, Row):
                size = self.measure(item, box.width, margin)
                spare = max(box.width - size.width, 0)
                box = box._replace(
                    x0=box.x0 + spare * side, x1=box.x1 - spare * (1 - side)
                )
            inner = box.shrink(Inset.around(item, margin, self.distances.point))
            if isinstance(item, Row):
                self.place_cols(item, inner, limits)
            else:
                self.place(item.children, inner, SIDES[item.align], limits)
        elif isinstance(item, str | Text | Line | Image):
            size = self.measure(item, box.width)
            if item == AXES:
                self.result.append(Placed(AXES, box, box.width, side, limits))
            elif size.height:
                x = box.x0 + (box.width - size.width) * side
                room = Box(x, box.y1 - size.height, x + size.width, box.y1)
                self.result.append(Placed(item, room, box.width, side, limits))
        elif not isinstance(item, Space):
            self.place_stack(self.stack(item, box.width), box, side, limits)

    def place_cols(self, row: Row, box: Box, limits: tuple[float, float]) -> None:
        """Place the columns of *row*, without its inset, in *box*."""
        gap, height = self.get_column_gap(row), box.height
        cells = [
            (col, box.x0 + start, room, self.measure(col, room))
            for col, (start, room) in zip(
                row.cols, self.share(row, box.width), strict=True
            )
        ]
        above = max((size.above for *_, size in cells), default=0)
        for col, x, room, _ in cells:
            if col.facecolor is not None:
                whole = Box(x, box.y0, x + room, box.y1)
                self.result.append(Block(col.facecolor, whole))
        shown = [cell for cell in cells if cell[-1].height or self.has_axes(cell[0])]
        for number, (col, x, room, size) in enumerate(shown):
            down = {
                "baseline": above - size.above,
                "top": 0,
                "center": (height - size.height) / 2,
                "bottom": height - size.height,
            }[row.va]
            if self.stretches(col):
                down = 0
            low = limits[0] if number == 0 else x - gap
            high = limits[1] if number == len(shown) - 1 else x + room + gap
            self.place(
                dataclasses.replace(col, facecolor=None),
                Box(x, box.y0, x + room, box.y1 - down),
                0,
                (low, high),
            )

    def stretches(self, col: Col) -> bool:
        """Return whether *col* fills the height of its row by itself."""
        children = as_list(col.children)
        return self.has_axes(col) or any(
            isinstance(child, Space) and child.height is None for child in children
        )


def _fill(needs: dict[int, float], rest: float) -> dict[int, float]:
    """Return equal rooms that fill *rest*, but none below its need."""
    rooms: dict[int, float] = {}
    for i, need in sorted(needs.items(), key=lambda pair: -pair[1]):
        rooms[i] = max(need, rest / (len(needs) - len(rooms)))
        rest -= rooms[i]
    return rooms
