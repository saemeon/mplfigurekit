"""Arrange items above and below something that keeps its place, e.g. one axes.

A layout engine makes room, since the items belong to the box of the axes with its labels.
"""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING, Any

from matplotlib.transforms import Bbox

from . import _artists, _boxes, _items, _layout

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ._theme import Theme


def place(
    ax: Any, items: Mapping[str, Any], theme: Theme, renderer: Any
) -> Bbox | None:
    """Place *items* around *ax*, by the rows of ``theme.panel``.

    Returns the box of the axes, its labels and the rows; None without items.
    """
    if not items or theme.panel is None:
        _artists.hide(ax)
        return None
    renderer = renderer or ax.get_figure(root=True)._get_renderer()
    return surround(ax, items, theme, *_get_boxes(ax, renderer), renderer)


def surround(
    owner: Any,
    items: Mapping[str, Any],
    theme: Theme,
    inner: Bbox,
    outer: Bbox,
    renderer: Any,
) -> Bbox:
    """Place *items* above and below *outer*, by the rows of ``theme.panel``.

    *inner* is *outer* without the labels, for ``Row.within``. Lines, blocks and images
    are made on *owner*. Returns the box of all, with the spaces at its ends.
    """
    rows_of_panel: Any = theme.panel
    point = owner.get_figure(root=True).dpi / 72
    pads = (theme.panel_pad, theme.panel_pad)
    arranger = _layout.make_arranger(items, theme, pads, point, renderer)

    at = list(rows_of_panel).index(_items.AXES)
    above = _layout.get_filled(rows_of_panel[:at], items)
    below = _layout.get_filled(rows_of_panel[at + 1 :], items)
    rows = [*above, _items.AXES, *below]
    labels = inner.x0 - outer.x0, outer.x1 - inner.x1
    region = _boxes.Region(
        box=_boxes.Box(outer.x0, 0, outer.x1, outer.height),
        sides={"axes": labels, "labels": (0, 0), "figure": (0, 0)},
        within="axes",
    )
    # the region is as high as the rows and the box, so this is where it was
    height = arranger.get_height(rows, region) + outer.height
    top = outer.y1 + arranger.get_height([*above, _items.AXES], region)
    box = _boxes.Box(outer.x0, top - height, outer.x1, top)
    arranger.arrange(rows, dataclasses.replace(region, box=box))
    _artists.draw_on(owner, items, arranger.result, renderer)
    return Bbox.from_extents(*box)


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
        if not (twin.get_visible() and twin.axison):
            continue
        for name, axis in twin._axis_map.items():
            if (box := axis.get_tightbbox(renderer)) is None:
                continue
            if name == "y":
                # the uppermost label reaches over the edge by half its height; the
                # titles of panels with and without labels are still in line
                box = Bbox.from_extents(box.x0, inner.y0, box.x1, inner.y1)
            boxes.append(box)
    boxes += [
        title.get_window_extent(renderer)
        for title in (ax.title, ax._left_title, ax._right_title)
        if title.get_text() and title.get_visible()
    ]
    return inner, Bbox.union(boxes)
