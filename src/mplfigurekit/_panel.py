"""Arrange the items of one axes, above and below it.

The axes keep their place: a layout engine makes room, since the items belong to the box
of the axes with its labels.
"""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING, Any

from matplotlib.transforms import Bbox

from . import _artists, _boxes, _items, _layout

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ._theme import Theme


def place(ax: Any, items: Mapping[str, Any], theme: Theme, renderer: Any) -> None:
    """Place *items* around *ax*, by the rows of ``theme.panel``."""
    if not items or theme.panel is None:
        _artists.hide(ax)
        return
    renderer = renderer or ax.get_figure(root=True)._get_renderer()
    point = ax.get_figure(root=True).dpi / 72
    inner, outer = _get_boxes(ax, renderer)
    pads = (theme.panel_pad, theme.panel_pad)
    arranger = _layout.make_arranger(items, theme, pads, point, renderer)

    at = list(theme.panel).index(_items.AXES)
    above, below = theme.panel[:at], theme.panel[at + 1 :]
    # Lines alone make no frame, as in the header.
    above, below = (
        rows if any(name in items for name in _items.get_names(rows)) else []
        for rows in (above, below)
    )
    rows = [*above, _items.AXES, *below]
    labels = inner.x0 - outer.x0, outer.x1 - inner.x1
    region = _boxes.Region(
        box=_boxes.Box(outer.x0, 0, outer.x1, outer.height),
        sides={"axes": labels, "labels": (0, 0), "figure": (0, 0)},
        within="axes",
    )
    # the region is as high as the rows and the axes, so these are where they were
    height = arranger.get_height(rows, region) + outer.height
    top = outer.y1 + arranger.get_height([*above, _items.AXES], region)
    box = _boxes.Box(outer.x0, top - height, outer.x1, top)
    arranger.arrange(rows, dataclasses.replace(region, box=box))
    _artists.draw_on(ax, items, arranger.result, renderer)


def _get_boxes(ax: Any, renderer: Any) -> tuple[Bbox, Bbox]:
    """Return the box of *ax*, and that with the labels at its axis lines."""
    ax.apply_aspect()
    inner = ax.get_window_extent(renderer)
    boxes = [inner]
    # a twin has the same place, and its labels are around the same axes
    place = ax.get_position().bounds
    for twin in ax.get_figure(root=False).axes:
        if twin is not ax and twin.get_position().bounds != place:
            continue
        if not twin.get_visible():
            continue
        boxes += [axis.get_tightbbox(renderer) for axis in twin._axis_map.values()]
    boxes += [
        title.get_window_extent(renderer)
        for title in (ax.title, ax._left_title, ax._right_title)
        if title.get_text() and title.get_visible()
    ]
    return inner, Bbox.union([box for box in boxes if box is not None])
