"""Arrange the items of a figure around its axes, and fit the axes between them.

All of it runs at each draw. So the order of the calls does not matter, and a changed
text, font or figure size is taken into account.
"""

from __future__ import annotations

import warnings
from typing import TYPE_CHECKING, Any, NamedTuple, cast

import numpy as np
from matplotlib import rcParams
from matplotlib.font_manager import FontProperties
from matplotlib.layout_engine import (
    ConstrainedLayoutEngine,
    PlaceHolderLayoutEngine,
    TightLayoutEngine,
)
from matplotlib.legend import Legend
from matplotlib.transforms import (
    Affine2D,
    Bbox,
    BboxTransformFrom,
    BboxTransformTo,
    TransformedBbox,
)

from . import _adopt, _artists, _boxes, _items, _places

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from matplotlib.axes import Axes
    from matplotlib.backend_bases import RendererBase
    from matplotlib.figure import Figure, SubFigure

    from ._theme import Theme

# Attribute of an axes, a subfigure or a layout engine: its box before the kit moved
# it, and the box that the kit gave it.
_BOXES = "_mfk_boxes"
# Attribute of a figure: transform from the room of the axes to the figure.
_TO_ROOM = "_mfk_to_room"
# Attribute of a figure: room in which a layout engine of matplotlib placed the axes.
_ENGINE_ROOM = "_mfk_engine_room"
# Attribute of an item of the header: whether it is hidden for want of a place.
_HIDDEN = "_mfk_hidden"
_FULL = Bbox.unit()
_SAME = 1e-9
# Most rounds until the axes do not move by more than a small part of the figure.
_ROUNDS = 6
_STILL = 1e-4


def update(
    fig: Figure,
    items: dict[str, Any],
    bands: Sequence[_places.Band],
    theme: Theme,
    renderer: RendererBase,
) -> None:
    """Arrange *items* around the axes, and fit the axes into the room that is left.

    *bands* are those of the header, the body and the footer.
    """
    names = theme.names
    for name, artist in items.items():
        _show(name, artist, name in names)
    shown = {name: artist for name, artist in items.items() if artist.get_visible()}
    header = get_filled(theme.get_rows("header"), shown)
    footer = get_filled(theme.get_rows("footer"), shown)
    # without the items that it waits for, a figure is that of matplotlib
    waits = set(_items.get_names(theme.body)) - {_items.AXES}
    body = theme.body if shown or not waits else _items.AXES
    rows = [*header, body, *footer]
    # Rows can follow the axes, and the items of a panel break by its width. Both
    # change the room of the axes in turn, so it is repeated until nothing moves.
    repeats = theme.panel is not None or any(
        (getattr(row, "within", None) or theme.within) != "figure"
        for row in (*header, *footer)
    )
    sides = _get_sides(fig, theme, renderer) if repeats else {}
    for _ in range(_ROUNDS):
        frame = _arrange(fig, shown, rows, sides, theme, renderer)
        room = next(p.box for p in frame.result if getattr(p, "item", None) == "axes")
        fits = room.height > 0 and room.width > 0
        if fits:
            before = _get_positions(fig)
            _fit(fig, room, renderer, run=repeats)
        if not (repeats and fits):
            break
        sides = _get_sides(fig, theme, renderer)
        if abs(_get_positions(fig) - before).max(initial=0) < _STILL:
            break

    too_wide = _artists.draw_on(fig, shown, frame.result, renderer)
    _set_places(fig, bands, (len(header), 1, len(footer)), frame)
    if too_wide:
        warnings.warn(
            f"No room for the full width of {sorted(too_wide)}. Use wrap=True "
            "for a text, a smaller size or a wider figure.",
            stacklevel=2,
        )
    if not fits:
        warnings.warn(
            "The header, the footer and the items beside the axes leave no room for "
            "the axes. Make the figure larger or the texts smaller.",
            stacklevel=2,
        )
        return
    if frame.height > _artists.whole_figure(fig).height + 1:
        warnings.warn(
            "The items beside the axes are higher than the figure allows. Make the "
            "figure higher or the texts smaller.",
            stacklevel=2,
        )
    _fit_figure_artists(fig, list(items.values()), _in_figure(fig, room))


def get_filled(rows: Sequence[Any], items: Mapping[str, Any]) -> Sequence[Any]:
    """Return *rows*, or none if they wait for items and *items* has none of them.

    So the line above a source goes with it. Rows of lines alone wait for nothing, but
    need a figure that has any item.
    """
    names = set(_items.get_names(rows))
    return rows if items and (not names or names & items.keys()) else []


class _Frame(NamedTuple):
    """Arranged rows; *height* is what they need without the axes."""

    result: list[_boxes.Placed | _boxes.Block]
    rows: list[_boxes.Box]
    height: float


def _arrange(
    fig: Figure,
    items: dict[str, Any],
    rows: Sequence[Any],
    sides: dict[str, tuple[float, float]],
    theme: Theme,
    renderer: RendererBase,
) -> _Frame:
    """Arrange *rows* on the whole figure."""
    point = fig.dpi / 72
    margin = _boxes.Inset(*(distance * point for distance in theme.margins))
    region = _boxes.Region(
        box=_boxes.Box(*_artists.whole_figure(fig).extents),
        margin=margin,
        axes_margin=margin._replace(
            bottom=margin.bottom if rows[-1] == _items.AXES else 0,
            top=margin.top if rows[0] == _items.AXES else 0,
        )
        if theme.align_axes and items and _is_laid_out(fig)
        else _boxes.Inset(),
        sides=sides,
        within=theme.within,
    )
    arranger = make_arranger(items, theme, theme.pads, point, renderer)
    boxes = arranger.arrange(rows, region)
    return _Frame(arranger.result, boxes, arranger.get_height(rows, region))


def make_arranger(
    items: Mapping[str, Any],
    theme: Theme,
    pads: tuple[float, ...],
    point: float,
    renderer: RendererBase,
) -> _boxes.Arranger:
    """Return an arranger for the artists *items*, with the distances of *theme*."""

    def measure(name: str, width: float) -> _boxes.Size:
        if name not in items:
            return _boxes.Size()
        return _artists.fit(items[name], width, renderer)

    above, below = (pad * point for pad in pads)
    distances = _boxes.Distances(
        point=point,
        gap=theme.gap * point,
        column_gap=theme.column_gap * point,
        to_axes=(above, below),
    )
    return _boxes.Arranger(measure, distances)


def _get_sides(
    fig: Figure, theme: Theme, renderer: RendererBase
) -> dict[str, tuple[float, float]]:
    """Return the left and the right inset for each value of ``Row.within``."""
    whole = _artists.whole_figure(fig)
    axes = [ax for ax in fig.axes if ax.get_visible()]
    # this also applies a fixed aspect, so it is before the box of the axes itself
    outer = [box for ax in axes if (box := ax.get_tightbbox(renderer)) is not None]
    inner = [ax.get_window_extent(renderer) for ax in axes]
    left, _, right, _ = (margin * fig.dpi / 72 for margin in theme.margins)
    sides = {"figure": (left, right)}
    for within, boxes in (("axes", inner), ("labels", outer)):
        box = Bbox.union(boxes) if boxes else None
        sides[within] = (
            (left, right)
            if box is None
            else (max(box.x0 - whole.x0, 0), max(whole.x1 - box.x1, 0))
        )
    return sides


def _get_positions(fig: Figure) -> np.ndarray:
    """Return the boxes of all axes, in fractions of the figure."""
    return np.array([ax.get_position().extents for ax in fig.axes])


def _set_places(
    fig: Figure,
    bands: Sequence[_places.Band],
    counts: tuple[int, int, int],
    frame: _Frame,
) -> None:
    """Tell the header, the body and the footer where they are."""
    whole = _artists.whole_figure(fig)
    header, body, footer = bands
    at_body = frame.rows[counts[0]]
    # without a row, a band has no height
    top = at_body.y1 if counts[0] else whole.y1
    bottom = at_body.y0 if counts[2] else whole.y0
    for band, y0, y1 in (
        (header, top, whole.y1),
        (body, at_body.y0, at_body.y1),
        (footer, whole.y0, bottom),
    ):
        band._set(Bbox([[whole.x0, y0], [whole.x1, y1]]), whole)
        edge = whole.y0 if band is footer else whole.y1
        for place in band._places.values():
            place._set(Bbox([[whole.x0, edge], [whole.x1, edge]]), whole)
    for part in frame.result:
        if isinstance(part, _boxes.Block):
            continue
        if isinstance(part.item, _items.Line | _items.Image):
            continue
        name = part.item if isinstance(part.item, str) else part.item.name
        band = next(band for band in bands if name in band._names)
        band._get_place(name)._set(Bbox.from_extents(*part.box), whole)


def _in_figure(fig: Figure, box: _boxes.Box) -> Bbox:
    """Return *box* in fractions of the figure."""
    whole = _artists.whole_figure(fig)
    return Bbox.from_extents(*box).transformed(BboxTransformFrom(whole))


def _is_laid_out(fig: Figure) -> bool:
    """Return whether a layout engine of matplotlib places the axes, or has."""
    known = ConstrainedLayoutEngine | TightLayoutEngine | PlaceHolderLayoutEngine
    return isinstance(fig.get_layout_engine(), known)


def _fit(fig: Figure, box: _boxes.Box, renderer: RendererBase, *, run: bool) -> None:
    """Fit the axes into *box*, in pixels; with *run*, an engine works at once."""
    room = _in_figure(fig, box)
    engine: Any = fig.get_layout_engine()
    if isinstance(engine, ConstrainedLayoutEngine | TightLayoutEngine):
        # At the edge of the figure, the engine keeps its distance. Elsewhere, the
        # labels reach the edge of the room.
        padding = _get_side_padding(engine) / (box.width / fig.dpi * 72)
        left = padding if room.x0 > _SAME else 0
        right = padding if room.x1 < 1 - _SAME else 0
        _fit_engine(engine, room, (-left, -right))
        fig.__dict__[_ENGINE_ROOM] = room
        if run:
            engine.execute(fig)
        return
    foreign = not isinstance(engine, PlaceHolderLayoutEngine)
    if engine is not None and foreign and _differ(room, _FULL):
        # an engine of another library, e.g. plotnine, knows no `rect`: it lays
        # out the whole figure once, and its result is scaled
        engine.execute(fig)
        fig.set_layout_engine("none")
    _fit_axes(fig, room, renderer)


def remember_engine(fig: Figure) -> None:
    """Remember where a layout engine of matplotlib has put the axes.

    To save a file, matplotlib draws once with the engine and once more without it. The
    second time, `update` must not move what is in the room already.
    """
    engine: Any = fig.get_layout_engine()
    if not isinstance(engine, ConstrainedLayoutEngine | TightLayoutEngine):
        return
    room = fig.__dict__.get(_ENGINE_ROOM, _FULL)
    for part in _get_parts(fig):
        box = _get_box(part)
        _remember(part, box.transformed(BboxTransformFrom(room)), box)


def _show(name: str, artist: Any, has_place: bool) -> None:
    """Hide *artist* while the theme has no place for it."""
    hidden = getattr(artist, _HIDDEN, False)
    if has_place and hidden:
        artist.set_visible(True)
        setattr(artist, _HIDDEN, False)
    elif not has_place and artist.get_visible():
        artist.set_visible(False)
        setattr(artist, _HIDDEN, True)
        warnings.warn(
            f"{name!r} is not shown: neither the header nor the footer has it.",
            stacklevel=2,
        )


def _get_side_padding(engine: Any) -> float:
    """Return what a layout engine leaves free at the left and the right, in points."""
    values = engine.get()
    if isinstance(engine, ConstrainedLayoutEngine):
        return values["w_pad"] * 72
    return (
        values["pad"] * FontProperties(size=rcParams["font.size"]).get_size_in_points()
    )


def _fit_engine(engine: Any, room: Bbox, sides: tuple[float, float]) -> None:
    """Give *room* without *sides* to a layout engine of matplotlib."""
    # the two engines read `rect` differently
    constrained = isinstance(engine, ConstrainedLayoutEngine)
    rect = engine.get()["rect"]
    if rect is None:  # from plt.tight_layout()
        rect = (0, 0, 1, 1)
    now = Bbox.from_bounds(*rect) if constrained else Bbox.from_extents(*rect)
    original = _original(engine, now)
    box = _into(original, room)
    # the insets are fractions of the room; a negative one is a wider rectangle
    left, right = (side * room.width for side in sides)
    box = Bbox([[box.x0 + left, box.y0], [box.x1 - right, box.y1]])
    if _differ(box, now):
        engine.set(rect=box.bounds if constrained else box.extents)
    _remember(engine, original, box)


def _fit_axes(fig: Figure, room: Bbox, renderer: RendererBase) -> None:
    """Scale the positions of the axes into *room*."""
    parts = _get_parts(fig)
    # All are read before one is set, since twin axes move together.
    edges = _get_edges(parts)
    before = [_get_box(part) for part in parts]
    originals = [
        _original(part, box, edges) for part, box in zip(parts, before, strict=True)
    ]
    _set_boxes(parts, originals, room)
    if not _differ(room, _FULL):
        return
    # An engine of matplotlib measures some artists differently, e.g. a long axis label.
    # Its result stays, or a saved file would differ from the window.
    engine_room = fig.__dict__.get(_ENGINE_ROOM)
    if engine_room is not None and not _differ(room, engine_room):
        now = (_get_box(part) for part in parts)
        if not any(_differ(a, b) for a, b in zip(before, now, strict=True)):
            return

    # Positions scale, but tick labels and titles do not. Where these reach out of the
    # room, e.g. into the header, the axes give way.
    boxes = [
        box
        for part in parts
        if part.get_visible()
        if (box := part.get_tightbbox(renderer)) is not None
    ]
    if not boxes:
        return
    drawn = Bbox.union(boxes).transformed(fig.transFigure.inverted())
    left, below = (
        max(0, a - b) if a > _SAME else 0
        for a, b in zip(room.min, drawn.min, strict=True)
    )
    right, above = (
        max(0, b - a) if a < 1 - _SAME else 0
        for a, b in zip(room.max, drawn.max, strict=True)
    )
    smaller = Bbox(
        [[room.x0 + left, room.y0 + below], [room.x1 - right, room.y1 - above]]
    )
    if _differ(smaller, room) and smaller.width > 0 and smaller.height > 0:
        _set_boxes(parts, originals, smaller)


def _fit_figure_artists(fig: Figure, own: list[Any], room: Bbox) -> None:
    """Move texts and legends of the figure itself, e.g. a suptitle, into *room*.

    They keep their positions, but these count in *room* instead of the figure.
    """
    to_room = fig.__dict__.get(_TO_ROOM)
    if to_room is None:
        if not _differ(room, _FULL):
            return
        to_room = fig.__dict__[_TO_ROOM] = Affine2D()
    to_room.clear().scale(room.width, room.height).translate(room.x0, room.y0)
    transform = to_room + fig.transSubfigure
    for text in fig.texts:
        if text.get_transform() is fig.transSubfigure and text not in own:
            text.set_transform(transform)
    for legend in fig.legends:
        _adopt.set_class(legend, _Legend, _Legend)


class _Legend(Legend):
    """Legend of a figure that sees the room as its figure.

    An anchor would do the same, but the constrained layout reserves space only for
    a legend without one.
    """

    def get_bbox_to_anchor(self) -> Any:
        fig = cast("Any", self.get_figure(root=True))
        box = super().get_bbox_to_anchor()
        if box is not fig.bbox:
            return box
        return TransformedBbox(_FULL, fig.__dict__[_TO_ROOM] + fig.transSubfigure)


def _set_boxes(
    parts: list[Axes | SubFigure], originals: list[Bbox], room: Bbox
) -> None:
    for part, original in zip(parts, originals, strict=True):
        _set_box(part, _into(original, room))
    for part, original in zip(parts, originals, strict=True):
        _remember(part, original, _get_box(part))


def _get_parts(fig: Figure) -> list[Any]:
    return [*(ax for ax in fig.axes if ax.get_figure() is fig), *fig.subfigs]


def _get_edges(parts: list[Any]) -> tuple[list[tuple[float, float]], ...]:
    """Return where the kit put the edges and where they were, for x and for y."""
    boxes = [getattr(part, _BOXES) for part in parts if hasattr(part, _BOXES)]
    return tuple(
        [
            (after, before)
            for original, placed in boxes
            for after, before in zip(
                getattr(placed, name), getattr(original, name), strict=True
            )
        ]
        for name in ("intervalx", "intervaly")
    )


def _get_box(part: Any) -> Bbox:
    if hasattr(part, "bbox_relative"):  # a subfigure
        return part.bbox_relative.frozen()
    return part.get_position(original=True).frozen()


def _set_box(part: Any, box: Bbox) -> None:
    if not _differ(box, _get_box(part)):
        return
    if hasattr(part, "bbox_relative"):
        part.bbox_relative.set(box)
        return
    # set_position() takes the axes out of the layout, so a later tight_layout() or
    # twinx() would treat it differently
    in_layout = part.get_in_layout()
    part.set_position(box)
    part.set_in_layout(in_layout)


def _original(part: Any, now: Bbox, edges: Any = ((), ())) -> Bbox:
    """Return the box that *part* has without a header and a footer.

    A box that is not the one the kit set comes from the user or from matplotlib,
    e.g. through ``subplots_adjust``. Then it is the new original, except for its edges
    in *edges*: these were read from an axes that the kit had placed, e.g. to make it
    narrower or to add a twin.
    """
    if hasattr(part, _BOXES):
        original, placed = getattr(part, _BOXES)
        if not _differ(placed, now):
            return original
    xs, ys = (
        [
            next((before for after, before in known if abs(after - at) < _SAME), at)
            for at in interval
        ]
        for known, interval in zip(edges, (now.intervalx, now.intervaly), strict=True)
    )
    return Bbox.from_extents(xs[0], ys[0], xs[1], ys[1])


def _remember(part: Any, original: Bbox, placed: Bbox) -> None:
    setattr(part, _BOXES, (original, placed))


def _into(box: Bbox, room: Bbox) -> Bbox:
    """Return *box*, given in fractions of *room*, in fractions of the figure."""
    return box.transformed(BboxTransformTo(room))


def _differ(a: Bbox, b: Bbox) -> bool:
    return bool(abs(a.get_points() - b.get_points()).max() > _SAME)
