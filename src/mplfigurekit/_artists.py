"""The artists of the items: how large they are, and how they get to their boxes."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any, cast

import matplotlib.text
import numpy as np
from matplotlib.image import BboxImage
from matplotlib.legend import Legend
from matplotlib.lines import Line2D
from matplotlib.offsetbox import DrawingArea, VPacker
from matplotlib.patches import Rectangle
from matplotlib.transforms import Bbox, IdentityTransform

from ._boxes import Block, Placed, Size
from ._items import AXES, Line
from ._items import Image as ImageItem
from ._items import Text as TextItem

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping, Sequence

    from matplotlib.backend_bases import RendererBase

    from ._theme import Theme

# behind the axes and the texts, and behind what a user draws there
_BLOCK_ZORDER = -2


class Text(matplotlib.text.Text):
    """Text that wraps at a given width, not at the edge of the figure."""

    line_width: float | None = None
    """Width of a line in points, if the text wraps."""

    def _get_wrap_line_width(self) -> float:
        if self.line_width is None:
            return super()._get_wrap_line_width()  # type: ignore[misc]  # ty:ignore[missing-attribute]
        return self.line_width * cast("Any", self.get_figure(root=True)).dpi / 72


class Image(BboxImage):
    """The image of an item, in the box that it gets."""

    def __init__(self, item: ImageItem) -> None:
        # `resample` averages all pixels of a large image, also when it is made smaller
        super().__init__(
            self.get_box, interpolation="auto", resample=True, origin="upper"
        )
        self.box = Bbox.unit()
        self.item = item
        self.set_data(item.pixels)

    def set_item(self, item: ImageItem) -> None:
        """Show the image of *item*."""
        if item is not self.item:
            self.item = item
            self.set_data(item.pixels)

    def get_box(self, _renderer: RendererBase | None = None) -> Bbox:
        """Return the place of the image, in pixels."""
        return self.box

    def can_composite(self) -> bool:
        """Return that it is not merged with other images, which resamples it."""
        return False

    def _check_unsampled_image(self) -> bool:
        # a PDF or an SVG file gets the full resolution
        return True


class Logo(Image):
    """Logo of a figure, with the height of its theme."""

    def __init__(self, image: Any, theme: Theme) -> None:
        super().__init__(ImageItem(image, theme.logo_height))
        self.theme = theme


def whole_figure(fig: Any) -> Bbox:
    """Return the box of the figure in pixels.

    While a file is cropped with ``bbox_inches="tight"``, ``fig.bbox`` is the part that
    is kept, but `transFigure` still is the whole figure.
    """
    return fig.transFigure.transform_bbox(Bbox.unit())


def fit(artist: Any, width: float, renderer: RendererBase) -> Size:
    """Fit *artist* into *width* pixels, if it can break into lines; return its size."""
    point = artist.get_figure(root=True).dpi / 72
    if isinstance(artist, Logo):
        height = artist.item.height * point
        return Size(artist.item.width * point, height, height)
    if isinstance(artist, Legend):
        _fit_columns(artist, width, renderer)
        box = artist.get_window_extent(renderer)
        return Size(box.width, box.height, box.height)
    artist.set(position=(0, 0), verticalalignment="baseline")
    # matplotlib would also break a text that just fits
    artist.line_width = math.inf
    box = artist.get_window_extent(renderer)
    if box.width > width + 0.01:
        artist.line_width = width / point
        box = artist.get_window_extent(renderer)
    baseline = artist.get_transform().transform((0, 0))[1]
    above = min(max(box.y1 - baseline, 0), box.height)
    return Size(box.width, box.height, above)


def draw_on(
    owner: Any,
    items: Mapping[str, Any],
    result: Sequence[Placed | Block],
    renderer: RendererBase,
) -> set[str]:
    """Bring the artists of *items* to their boxes, in pixels.

    Lines, blocks and images are made on *owner*, e.g. a figure or an axes, and used again
    at the next draw. Returns the names of the items that reach over their limits.
    """
    hide(owner)
    lines, blocks, images = (
        _get_made(owner, make) for make in (_make_line, _make_block, _make_image)
    )
    too_wide = set()
    for part in result:
        if isinstance(part, Block):
            block = next(blocks)
            block.set_bounds(part.box.x0, part.box.y0, part.box.width, part.box.height)
            block.set(facecolor=part.color, visible=True)
            continue
        item, box = part.item, part.box
        if isinstance(item, Line):
            line, middle = next(lines), (box.y0 + box.y1) / 2
            line.set_data([box.x0, box.x1], [middle, middle])
            line.set(linewidth=item.linewidth, color=item.color, visible=True)
        elif isinstance(item, ImageItem):
            image = next(images)
            image.set_item(item)
            image.box = Bbox.from_extents(*box)
            image.set_visible(True)
        elif item != AXES:
            name = item.name if isinstance(item, TextItem) else item
            _put(items[name], part, renderer)
            if box.x0 < part.limits[0] - 1 or box.x1 > part.limits[1] + 1:
                too_wide.add(name)
    return too_wide


def hide(owner: Any) -> None:
    """Hide the lines, the blocks and the images of the last draw."""
    for artist in owner.__dict__.get("_mfk_made", ()):
        artist.set_visible(False)


def _put(artist: Any, part: Placed, renderer: RendererBase) -> None:
    fit(artist, part.room, renderer)
    box = part.box
    if isinstance(artist, matplotlib.text.Text):
        side = ("left", "center", "right")[int(part.side * 2)]
        artist.set_horizontalalignment(side)
        now = artist.get_window_extent(renderer)
        transform = artist.get_transform()
        x, y = transform.transform((0, 0))
        moved = x + box.x0 - now.x0, y + box.y1 - now.y1
        artist.set_position(tuple(transform.inverted().transform(moved)))
    elif isinstance(artist, Legend):
        artist.set_bbox_to_anchor((box.x0, box.y1), IdentityTransform())  # type: ignore[arg-type]
    else:
        artist.box = Bbox.from_extents(*box)


def _make_line() -> Line2D:
    return Line2D([], [], solid_capstyle="butt", transform=IdentityTransform())


def _make_block() -> Rectangle:
    return Rectangle(
        (0, 0), 0, 0, linewidth=0, zorder=_BLOCK_ZORDER, transform=IdentityTransform()
    )


def _make_image() -> Image:
    return Image(ImageItem(np.zeros((1, 1, 3))))


def _get_made(owner: Any, make: Callable[[], Any]) -> Iterator[Any]:
    """Yield what *make* made for *owner* in the last draw, and make further ones."""
    # clear() of the owner drops them, so they are looked up in it
    alive = set(owner.get_children())
    made = [a for a in owner.__dict__.get("_mfk_made", ()) if a in alive]
    owner.__dict__["_mfk_made"] = made
    yield from [artist for artist in made if artist._mfk_maker is make]
    while True:
        artist = make()
        artist._mfk_maker = make
        artist.set_clip_on(False)
        owner.add_artist(artist)
        owner.__dict__["_mfk_made"].append(artist)
        yield artist


def get_entries(legend: Any) -> list[Any]:
    """Return the entries of *legend*, each a box with the key and the label."""
    columns = legend._legend_handle_box.get_children()
    return [entry for column in columns for entry in column.get_children()]


def square_keys(legend: Any) -> None:
    """Make the keys of bars and areas in *legend* squares.

    Beside keys of lines, they keep the width of these, so that the labels are in line.
    """
    handles = [handle for handle in legend.legend_handles if handle is not None]
    alone = all(isinstance(handle, Rectangle) for handle in handles)
    for entry, handle in zip(get_entries(legend), handles, strict=True):
        if not isinstance(handle, Rectangle):
            continue
        side = handle.get_height()
        # the key is the first child, or the last one with markerfirst=False
        key = next(c for c in entry.get_children() if isinstance(c, DrawingArea))
        if alone:
            key.width = side
        handle.set(x=(key.width - side) / 2 - key.xdescent, width=side)


def _fit_columns(legend: Any, width: float, renderer: RendererBase) -> None:
    """Give *legend* the most columns that fit into *width*, unless the user has."""
    if (entries := legend._mfk_entries) is None:
        return
    box = legend._legend_handle_box
    columns = box.get_children()
    for number in range(len(entries), 0, -1):
        if len(box.get_children()) != number:
            # the entries read from the left to the right, as a text
            box._children = [
                VPacker(
                    pad=0,
                    sep=columns[0].sep,
                    align=columns[0].align,
                    children=entries[start::number],
                )
                for start in range(number)
            ]
            box.set_figure(legend.get_figure(root=False))
        if legend.get_window_extent(renderer).width <= width:
            return
