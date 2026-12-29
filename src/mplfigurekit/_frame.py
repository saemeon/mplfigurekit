"""An artist that stands around any box, e.g. that of a table or an image."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING, Any, cast

import matplotlib.artist
import numpy as np
from matplotlib import cbook
from matplotlib.transforms import Bbox

from . import _items, _panel, _text
from ._theme import Theme

if TYPE_CHECKING:
    from collections.abc import Sequence

_ROWS = ("title", "subtitle", _items.AXES, "footnote", "source")


class Frame(matplotlib.artist.Artist):
    """Texts, lines and images above and below a box, e.g. that of a table.

    Add it with `~matplotlib.axes.Axes.add_artist`. It works in any figure of matplotlib.
    It is arranged again each time that it is measured or drawn, so it follows its box,
    and a layout engine makes room for it.

    Parameters
    ----------
    box : Artist or BboxBase
        What it stands around: an artist, or a box in pixels.
    rows : list of items
        Rows as in `Theme.panel`, from the top to the bottom. The item ``"axes"`` is the
        box.
    theme : Theme, optional
        Look of the texts and distances: ``text`` for all but the title, ``gap``, ``column_gap`` and
        ``panel_pad``.

    Attributes
    ----------
    box, rows, theme
        As the parameters; a new value counts from the next draw.
    """

    def __init__(
        self, box: Any, rows: Sequence[Any] = _ROWS, theme: Theme | None = None
    ) -> None:
        super().__init__()
        self.box, self.rows, self.theme = box, rows, theme or Theme()
        self._texts: dict[str, _text.RichText] = {}
        self._mfk_made: list[Any] = []
        self.set_zorder(3)
        self.set_clip_on(False)
        self._get_theme()  # checks the rows

    def set_text(
        self, name: str, text: _text.Content | None, **kwargs: Any
    ) -> _text.RichText | None:
        """Set a text by its name.

        Parameters
        ----------
        name : str
            Name that the rows have, e.g. ``"title"``.
        text : str, list or None
            The text, or its parts as for `Figure.set_text`. If empty or None, the text is removed.
        **kwargs
            `~matplotlib.text.Text` properties; each wins over the theme.
        """
        if name in _items.OTHERS:
            raise ValueError(f"{name!r} is not a text")
        self._texts.pop(name, None)
        self.stale = True
        if not _text.join(text):
            return None
        look = self._get_theme().text_properties(name, panel=True)
        own = cbook.normalize_kwargs(kwargs, _text.RichText)
        made = _text.RichText(0, 0, cast("Any", text), **{**look, **own})
        self._adopt(made)
        # what Artist.remove() calls
        cast("Any", made)._remove_method = self._remove_text
        self._texts[name] = made
        return made

    def get_text(self, name: str) -> str:
        """Return a text, empty if there is none.

        Parameters
        ----------
        name : str
            Name as for `set_text`, e.g. ``"title"``.
        """
        return self._texts[name].get_text() if name in self._texts else ""

    def get_children(self) -> list[Any]:
        """Return the texts, the lines, the blocks and the images."""
        return [*self._texts.values(), *self._mfk_made]

    def add_artist(self, artist: Any) -> Any:
        """Take *artist*, which the frame draws from now on."""
        self._adopt(artist)
        return artist

    def set_figure(self, fig: Any) -> None:
        """Set the figure of the frame and of what is in it."""
        super().set_figure(fig)
        for child in self.get_children():
            child.set_figure(fig)

    def get_window_extent(self, renderer: Any = None) -> Bbox:
        """Return the box of what the frame shows, in pixels."""
        boxes = [child.get_window_extent(renderer) for child in self._arrange(renderer)]
        return Bbox.union(boxes) if boxes else Bbox.null()

    def get_tightbbox(self, renderer: Any = None) -> Bbox | None:
        """Return the box as `get_window_extent`, or None if the frame is empty."""
        box = self.get_window_extent(renderer) if self.get_visible() else Bbox.null()
        return box if np.isfinite(box.extents).all() else None

    @matplotlib.artist.allow_rasterization
    def draw(self, renderer: Any) -> None:
        """Arrange the frame, then draw it."""
        if not self.get_visible():
            return
        for child in sorted(self._arrange(renderer), key=lambda child: child.zorder):
            child.draw(renderer)
        self.stale = False

    def _adopt(self, artist: Any) -> None:
        if (fig := self.get_figure(root=False)) is not None:
            artist.set_figure(fig)

    def _remove_text(self, removed: Any) -> None:
        self._texts = {
            k: text for k, text in self._texts.items() if text is not removed
        }
        self.stale = True

    def _get_theme(self) -> Theme:
        return dataclasses.replace(self.theme, panel=list(self.rows))

    def _arrange(self, renderer: Any) -> list[Any]:
        """Bring all to its place; return what is shown."""
        theme = self._get_theme()
        names = set(_items.get_names(theme.panel))
        texts = {
            name: text
            for name, text in self._texts.items()
            if name in names and text.get_visible() and text.get_text()
        }
        if not texts:
            return []
        root: Any = self.get_figure(root=True)
        renderer = renderer or root._get_renderer()
        box = self.box
        if isinstance(box, matplotlib.artist.Artist):
            box = box.get_window_extent(renderer)
        _panel.surround(self, texts, theme, box, box, renderer)
        made = [artist for artist in self._mfk_made if artist.get_visible()]
        return [*texts.values(), *made]
