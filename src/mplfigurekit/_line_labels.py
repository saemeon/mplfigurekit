"""Labels at the right ends of lines, instead of a legend."""

from __future__ import annotations

import itertools
from typing import TYPE_CHECKING, Any

import matplotlib.artist
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.text import Text
from matplotlib.transforms import Bbox, IdentityTransform

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

# All labels get a leader if one is further from the end of its line, in font sizes.
_FAR_BESIDE = 2.5
_FAR_ABOVE = 0.8
# Room for the leaders, in font sizes.
_ROOM = 1.2
# Distance to the axes, end of a leader before the letters, and its width: the same, so
# that they grow with the labels.
_PAD = 0.4
_LEADER_GAP = 0.15
_LEADER_WIDTH = 0.07


class LineLabels(matplotlib.artist.Artist):
    """Labels in a column at the right of an axes, each as high as the end of its line.

    They are placed again each time that they are measured or drawn, so they follow the
    lines, and a layout engine makes room for them.

    Attributes
    ----------
    lines : list of Line2D
        The labelled lines.
    texts : list of Text
        The labels, one for each line.
    """

    def __init__(
        self,
        lines: Iterable[Line2D],
        labels: Iterable[str],
        *,
        pad: float | None,
        leader: bool,
        **kwargs: Any,
    ) -> None:
        super().__init__()
        self.lines = list(lines)
        labels = list(labels)
        if len(labels) != len(self.lines):
            raise ValueError(f"{len(labels)} labels for {len(self.lines)} lines")
        self._pad = pad
        self._has_leaders = leader
        looks: list[dict[str, Any]] = [
            {"color": line.get_color(), **kwargs} for line in self.lines
        ]
        self.texts = [
            Text(0, 0, label, **look) for look, label in zip(looks, labels, strict=True)
        ]
        self._leaders = [
            Line2D([], [], color=text.get_color(), alpha=0.6) for text in self.texts
        ]
        for child in self.get_children():
            child.set_transform(IdentityTransform())
        self.set_zorder(3)
        self.set_clip_on(False)

    def get_children(self) -> list[Any]:
        """Return the labels and the leaders."""
        return [*self.texts, *self._leaders]

    def set_figure(self, fig: Any) -> None:
        """Set the figure of the labels and the leaders."""
        super().set_figure(fig)
        for child in self.get_children():
            child.set_figure(fig)

    def get_window_extent(self, renderer: Any = None) -> Bbox:
        """Return the box of the labels, in pixels."""
        texts = [text for text, _ in self._arrange(renderer)]
        boxes = [text.get_window_extent(renderer) for text in texts]
        return Bbox.union(boxes) if boxes else Bbox.null()

    def get_tightbbox(self, renderer: Any = None) -> Bbox | None:
        """Return the box as `get_window_extent`, or None without a label."""
        box = self.get_window_extent(renderer) if self.get_visible() else Bbox.null()
        return box if np.isfinite(box.extents).all() else None

    @matplotlib.artist.allow_rasterization
    def draw(self, renderer: Any) -> None:
        """Place the labels, then draw them."""
        if not self.get_visible():
            return
        for text, leader in self._arrange(renderer):
            leader.draw(renderer)
            text.draw(renderer)
        self.stale = False

    def _arrange(self, renderer: Any) -> list[tuple[Text, Line2D]]:
        """Bring the labels to their places; return those that are shown."""
        ax: Any = self.axes
        root: Any = self.get_figure(root=True)
        renderer = renderer or root._get_renderer()
        view = ax.get_window_extent(renderer)
        shown = []
        for line, text, leader in zip(
            self.lines, self.texts, self._leaders, strict=True
        ):
            if not (line.get_visible() and text.get_visible() and text.get_text()):
                continue
            if (end := _get_end(line, view)) is not None:
                shown.append((end, text, leader))
        if not shown:
            return []

        point = root.dpi / 72
        size = max(text.get_fontsize() for _, text, _ in shown) * point
        pad = _PAD * size if self._pad is None else self._pad * point
        left = _get_right_edge(ax, view, renderer) + pad
        for _, text, _ in shown:
            text.set(x=left, y=0, ha="left", va="center")
        heights = [text.get_window_extent(renderer).height for _, text, _ in shown]
        centers = spread([end[1] for end, *_ in shown], heights, view.y0, view.y1)
        above = max(
            abs(center - end[1])
            for (end, *_), center in zip(shown, centers, strict=True)
        )
        beside = view.x1 - min(end[0] for end, *_ in shown)
        far = above > _FAR_ABOVE * size or beside > _FAR_BESIDE * size
        if with_leaders := self._has_leaders and far:
            left += _ROOM * size
        for (end, text, leader), center in zip(shown, centers, strict=True):
            text.set(x=left, y=center)
            # it ends just before the letters
            ends = [end[0], left - _LEADER_GAP * size], [end[1], center]
            leader.set_data(*(ends if with_leaders else ([], [])))
            leader.set_linewidth(_LEADER_WIDTH * size / point)
        return [(text, leader) for _, text, leader in shown]


def spread(
    centers: Sequence[float], heights: Sequence[float], low: float, high: float
) -> list[float]:
    """Move boxes in a column apart, each as little as possible.

    The sum of the squared moves is the least one for which the boxes keep their order
    and do not overlap. They stay between *low* and *high*, if there is room.
    """
    order = sorted(range(len(centers)), key=lambda i: centers[i])
    # Without the boxes below it, each box may stand anywhere at or above the one
    # before it, which is a regression with increasing values.
    below = list(itertools.accumulate((heights[i] for i in order), initial=0.0))
    groups: list[tuple[float, int]] = []
    for i, start in zip(order, below[:-1], strict=True):
        mean, size = centers[i] - heights[i] / 2 - start, 1
        while groups and groups[-1][0] > mean:
            other, others = groups.pop()
            mean = (mean * size + other * others) / (size + others)
            size += others
        groups.append((mean, size))
    room = high - below[-1]
    if room < low:
        low = room = (low + room) / 2
    free = [min(max(mean, low), room) for mean, size in groups for _ in range(size)]
    placed = [0.0] * len(centers)
    for i, start, bottom in zip(order, below[:-1], free, strict=True):
        placed[i] = bottom + start + heights[i] / 2
    return placed


def _get_end(line: Line2D, view: Bbox) -> tuple[float, float] | None:
    """Return the right end of *line* in *view*, in pixels; None if it is not seen."""
    with np.errstate(all="ignore"):
        points = line.get_transform().transform(line.get_xydata())
    points = np.asarray(points, dtype=float)
    points = points[np.isfinite(points).all(axis=1)]
    if len(points) == 0:
        return None
    # the last one of equal ones, e.g. of a step
    x, y = points[np.argsort(points[:, 0], kind="stable")].T
    if x[-1] < view.x0 or x[0] > view.x1:
        return None
    right = min(float(x[-1]), view.x1)
    height = float(np.interp(right, x, y) if x[-1] > right else y[-1])
    # half a pixel, for a line at the edge
    if not view.y0 - 0.5 <= height <= view.y1 + 0.5:
        return None
    return right, height


def _get_right_edge(ax: Any, view: Bbox, renderer: Any) -> float:
    """Return the right edge of *ax*, with the labels of a y axis at that side."""
    edges = [view.x1]
    place = ax.get_position().bounds
    for twin in ax.get_figure(root=False).axes:
        same = twin is ax or twin.get_position().bounds == place
        if not (same and twin.get_visible() and twin.axison):
            continue
        if (box := twin.yaxis.get_tightbbox(renderer)) is not None:
            edges.append(box.x1)
    return max(edges)
