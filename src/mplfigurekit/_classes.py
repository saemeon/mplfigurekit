"""Figure and Axes with items around them, to use or to subclass."""

from __future__ import annotations

import contextlib
import dataclasses
from typing import TYPE_CHECKING, Any, TypeVar, cast

import matplotlib.axes
import matplotlib.figure
from matplotlib import cbook
from matplotlib.text import Text
from matplotlib.transforms import Bbox

from . import _adopt, _artists, _items, _layout, _panel, _places, _text
from ._line_labels import LineLabels
from ._theme import Theme

if TYPE_CHECKING:
    from collections.abc import Generator

    from matplotlib.backend_bases import RendererBase

Drawn = TypeVar("Drawn", bound=matplotlib.figure.Figure | matplotlib.axes.Axes)


class Axes(matplotlib.axes.Axes):
    """Axes of a `Figure`: subclass it to change methods or the look.

    Attributes
    ----------
    adopted : bool
        Whether the axes existed before it got this class, through `apply`. It may then
        have data and settings that `set_style` should keep.
    """

    adopted: bool = False

    def set_style(self) -> None:
        """Style the axes; for subclasses, does nothing here.

        Runs once for each axes except colorbars: for a new axes when it is added to
        the figure, before anything is drawn in it, and for an existing one in
        `apply`.
        """

    def set_text(
        self, name: str, text: _text.Content | None, **kwargs: Any
    ) -> Text | None:
        """Set a text of this axes by its name.

        Parameters
        ----------
        name : str
            Name that `Theme.panel` has, e.g. ``"subtitle"``.
        text : str, list or None
            The text, or its parts, to give words a look of their own. A part is a
            string, or a pair of a string and `~matplotlib.text.Text` properties, e.g.
            ``[("Note:", {"fontweight": "bold"}), " In per cent"]``. If empty or None, the
            text is removed.
        **kwargs
            `~matplotlib.text.Text` properties; each wins over the theme.
        """
        if name in _items.OTHERS:
            raise ValueError(f"{name!r} is not a text")
        theme = self._get_figure_theme().text_properties(name, panel=True)
        return _set_text(self, name, text, theme, kwargs)

    def get_text(self, name: str) -> str:
        """Return a text of this axes, empty if there is none.

        Parameters
        ----------
        name : str
            Name as for `set_text`, e.g. ``"subtitle"``.
        """
        text = _get_texts(self).get(name)
        return text.get_text() if text else ""

    def set_title(
        self,
        label: _text.Content,
        fontdict: Any = None,
        loc: Any = None,
        pad: float | None = None,
        *,
        y: float | None = None,
        **kwargs: Any,
    ) -> Text:
        """Set the title as `matplotlib.axes.Axes.set_title` does.

        If `Theme.panel` has the item ``"title"``, the title goes there. With *loc*,
        *pad* or *y*, it is placed as in matplotlib.
        """
        own_place = any(value is not None for value in (loc, pad, y))
        if not own_place and "title" in self._get_panel_names():
            kwargs = {**(fontdict or {}), **kwargs}
            made = self.set_text("title", label, **kwargs)
            # an empty title is that of matplotlib, since this returns a text always
            return made or super().set_title("")
        if not _text.is_plain(label):
            raise ValueError("a title with parts needs the item 'title' in Theme.panel")
        return super().set_title(cast("str", label), fontdict, loc, pad, y=y, **kwargs)

    def get_title(self, loc: Any = "center") -> str:
        """Return the title as `matplotlib.axes.Axes.get_title` does."""
        own = self.get_text("title") if loc == "center" else ""
        return own or super().get_title(loc)

    def legend(self, *args: Any, **kwargs: Any) -> Any:
        """Add a legend as `matplotlib.axes.Axes.legend` does.

        If `Theme.panel` has the item ``"legend"``, the legend goes there, with as many
        columns as fit, and its entries read from the left to the right. With *loc* or
        *bbox_to_anchor*, it is placed as in matplotlib. The look is that of
        `Theme.legend`; each argument wins over it.
        """
        theme = self._get_figure_theme()
        if _has_place(kwargs) or "legend" not in self._get_panel_names():
            look = _get_legend_look(theme, kwargs)
            return super().legend(*args, **look)
        look = _get_legend_look(theme, kwargs, item=True)
        legend = super().legend(*args, **look)
        return _mark_legend(legend, look)

    def line_label(
        self,
        lines: Any = None,
        labels: Any = None,
        *,
        pad: float | None = None,
        leader: bool = True,
        **kwargs: Any,
    ) -> LineLabels:
        """Label lines at their right ends, instead of a legend.

        The labels are in a column at the right of the axes, each as high as the end of
        its line. Labels that would overlap move apart. A layout engine makes room.

        Parameters
        ----------
        lines : list of Line2D, optional
            Lines, also of a twin axes. If None, those of this axes that a legend would
            show.
        labels : list of str, optional
            Texts. If None, the labels of the lines.
        pad : float, optional
            Distance to the axes, in points. If None, it follows the font size.
        leader : bool
            If True, thin lines lead from the ends of the lines to the labels as soon as
            one label is not beside its line.
        **kwargs
            `~matplotlib.text.Text` properties. A label has the colour of its line and
            the font size of a legend, unless given.

        Returns
        -------
        LineLabels
            Artist with the ``texts``; its ``remove()`` takes the labels away.
        """
        if lines is None:
            lines = [ln for ln in self.lines if not str(ln.get_label()).startswith("_")]
        lines = list(lines)
        if labels is None:
            labels = [str(line.get_label()) for line in lines]
        look = self._get_figure_theme().legend.get("fontsize")
        size = {"fontsize": look or matplotlib.rcParams["legend.fontsize"]}
        look = {**size, **cbook.normalize_kwargs(kwargs, Text)}
        made = LineLabels(lines, labels, pad=pad, leader=leader, **look)
        self.add_artist(made)
        return made

    def draw(self, renderer: RendererBase) -> None:
        """Place the items of this axes, then draw it."""
        self._place_panel(renderer)
        super().draw(renderer)

    def get_tightbbox(self, renderer: Any = None, *args: Any, **kwargs: Any) -> Any:
        """Return the box of the axes with its labels and its items."""
        panel = self._place_panel(renderer)
        box = super().get_tightbbox(renderer, *args, **kwargs)
        return Bbox.union([box, panel]) if box and panel else box

    def _get_figure_theme(self) -> Theme:
        # an axes can be in a figure of matplotlib, e.g. through its class alone
        return getattr(self.get_figure(root=True), "theme", None) or Theme()

    def _get_panel_names(self) -> list[str]:
        rows = self._get_figure_theme().panel
        is_colorbar = self.get_label() == "<colorbar>"
        return [] if rows is None or is_colorbar else list(_items.get_names(rows))

    def _place_panel(self, renderer: Any) -> Bbox | None:
        names = self._get_panel_names()
        items: dict[str, Any] = {
            name: text for name, text in _get_texts(self).items() if name in names
        }
        legend = cast("Any", self.get_legend())
        if "legend" in names and hasattr(legend, "_mfk_entries"):
            items["legend"] = legend
        items = {name: item for name, item in items.items() if item.get_visible()}
        return _panel.place(self, items, self._get_figure_theme(), renderer)


class _AddStyled:
    """Mixin for figures and subfigures: what they add gets the classes of the figure."""

    def add_axes(self, *args: Any, **kwargs: Any) -> Any:
        """Add an axes as `matplotlib.figure.Figure.add_axes` does."""
        return _apply_axes(super().add_axes(*args, **kwargs), new=True)  # type: ignore[misc]  # ty:ignore[missing-attribute]

    def add_subplot(self, *args: Any, **kwargs: Any) -> Any:
        """Add an axes as `matplotlib.figure.Figure.add_subplot` does."""
        return _apply_axes(super().add_subplot(*args, **kwargs), new=True)  # type: ignore[misc]  # ty:ignore[missing-attribute]

    def add_subfigure(self, *args: Any, **kwargs: Any) -> Any:
        """Add a subfigure as `matplotlib.figure.Figure.add_subfigure` does."""
        subfigure = super().add_subfigure(*args, **kwargs)  # type: ignore[misc]  # ty:ignore[missing-attribute]
        _adopt.set_class(subfigure, SubFigure, SubFigure)
        return subfigure


class SubFigure(_AddStyled, matplotlib.figure.SubFigure):
    """Subfigure whose axes get the axes class of the figure."""


class Figure(_AddStyled, matplotlib.figure.Figure):
    """Figure with a title and a subtitle above its axes, and notes below.

    The items around the axes take the room that they need, and the axes get the rest.
    Without texts, the figure looks as in matplotlib. Use it for new figures with
    ``plt.figure(FigureClass=Figure)``, and for existing ones with `apply`.

    Attributes
    ----------
    axes_class : type
        Class of the axes.
    theme : Theme
        Look of the texts.

    A subclass sets both; they can also be set on one figure.
    """

    axes_class: type[Axes] = Axes
    theme: Theme = Theme()

    def set_title(self, title: _text.Content | None, **kwargs: Any) -> Text | None:
        """Set the title of the figure, at the top left.

        Parameters
        ----------
        title : str, list or None
            Text of the title, or its parts as for `set_text`. If empty or None, the title is removed.
        **kwargs
            `~matplotlib.text.Text` properties; each wins over the theme.
        """
        return self._set_text("title", title, kwargs)

    def set_subtitle(
        self, subtitle: _text.Content | None, **kwargs: Any
    ) -> Text | None:
        """Set the subtitle of the figure, below the title, e.g. the unit.

        Parameters
        ----------
        subtitle : str, list or None
            Text of the subtitle, or its parts as for `set_text`. If empty or None, the subtitle is removed.
        **kwargs
            `~matplotlib.text.Text` properties; each wins over the theme.
        """
        return self._set_text("subtitle", subtitle, kwargs)

    def set_footnote(
        self, footnote: _text.Content | None, **kwargs: Any
    ) -> Text | None:
        """Set the footnote of the figure, at the bottom left above the source.

        Parameters
        ----------
        footnote : str, list or None
            Text of the footnote, or its parts as for `set_text`. If empty or None, the footnote is removed.
        **kwargs
            `~matplotlib.text.Text` properties; each wins over the theme.
        """
        return self._set_text("footnote", footnote, kwargs)

    def set_source(self, source: _text.Content | None, **kwargs: Any) -> Text | None:
        """Set the source line of the figure, at the bottom left.

        Parameters
        ----------
        source : str, list or None
            Source, or its parts as for `set_text`, put into `Theme.source_format`. If empty or None, the source line
            is removed.
        **kwargs
            `~matplotlib.text.Text` properties; each wins over the theme.
        """
        line = None
        if source is not None and _text.join(source):
            line = _text.fill(self.theme.source_format, source)
        return self._set_text("source", line, kwargs)

    def set_text(
        self, name: str, text: _text.Content | None, **kwargs: Any
    ) -> Text | None:
        """Set any text of the figure by its name.

        Parameters
        ----------
        name : str
            Name that the theme has in its header, body or footer, e.g. ``"date"``.
        text : str, list or None
            The text, or its parts, to give words a look of their own. A part is a
            string, or a pair of a string and `~matplotlib.text.Text` properties, e.g.
            ``[("Note:", {"fontweight": "bold"}), " In per cent"]``. If empty or None, the
            text is removed.
        **kwargs
            `~matplotlib.text.Text` properties; each wins over the theme.
        """
        if name == "source":
            return self.set_source(text, **kwargs)
        if name in _items.OTHERS:
            raise ValueError(f"{name!r} is not a text; use set_logo() or legend()")
        return self._set_text(name, text, kwargs)

    def get_text(self, name: str) -> str:
        """Return a text of the figure, empty if there is none.

        Parameters
        ----------
        name : str
            Name as for `set_text`, e.g. ``"title"``.
        """
        text = _get_texts(self).get(name)
        return text.get_text() if text else ""

    def legend(self, *args: Any, **kwargs: Any) -> Any:
        """Add a legend as `matplotlib.figure.Figure.legend` does.

        If the header, the body or the footer of the theme has the item ``"legend"``, the
        legend goes there, with as many columns as fit, and its entries read from the left
        to the right. With *loc* or *bbox_to_anchor*, it is placed as in matplotlib. The
        look is that of `Theme.legend`; each argument wins over it.
        """
        if _has_place(kwargs) or "legend" not in self.theme.names:
            look = _get_legend_look(self.theme, kwargs)
            return super().legend(*args, **look)
        if (old := self.__dict__.get("_mfk_legend")) in self.legends:
            old.remove()
        look = _get_legend_look(self.theme, kwargs, item=True)
        legend = super().legend(*args, **look)
        self._mfk_legend = _mark_legend(legend, look)
        return self._mfk_legend

    @property
    def header(self) -> _places.Band:
        """Place of the header, for artists that are drawn on it.

        ``fig.header.transform`` maps (0, 0) to its lower left corner and (1, 1) to its
        upper right one, over the full width of the figure and down to the axes;
        ``fig.header["title"].transform`` does so for one item. Without content, both
        have no height.
        """
        return self._get_band("header")

    @property
    def body(self) -> _places.Band:
        """Place of the axes and of what is beside them, as `header`."""
        return self._get_band("body")

    @property
    def footer(self) -> _places.Band:
        """Place of the footer, as `header`."""
        return self._get_band("footer")

    def set_logo(self, image: Any, **kwargs: Any) -> None:
        """Set the logo of this figure; without a call, it has that of the theme.

        Parameters
        ----------
        image : path-like, array or None
            Image, as for `Theme`. If None, the figure has no logo.
        **kwargs
            ``logo_height`` and ``logo_corner``, as for `Theme`; each wins over it.
        """
        theme = dataclasses.replace(self.theme, logo=image, **kwargs)
        self._put_logo(image, theme)
        self._mfk_own_logo = True
        self.stale = True

    def tight_layout(self, **kwargs: Any) -> None:
        """Lay out the axes as `matplotlib.figure.Figure.tight_layout` does.

        It is done again at each draw, so that it counts in the room between header and
        footer.
        """
        super().tight_layout(**kwargs)
        self.set_layout_engine("tight", **kwargs)
        self._mfk_tight = self.get_layout_engine()

    def subplots_adjust(self, *args: Any, **kwargs: Any) -> None:
        """Adjust the axes as `matplotlib.figure.Figure.subplots_adjust` does."""
        engine = self.get_layout_engine()
        own = engine is not None and engine is self.__dict__.get("_mfk_tight")
        # The engine itself also calls this, while the figure is drawn. A call of the
        # user ends its work, since it would undo the change.
        if own and not self.__dict__.get("_mfk_is_drawing"):
            self.set_layout_engine("none")
        super().subplots_adjust(*args, **kwargs)

    def clear(self, keep_observers: bool = False) -> None:
        """Clear the figure as `matplotlib.figure.Figure.clear` does."""
        super().clear(keep_observers=keep_observers)
        self._mfk_logo = self._mfk_own_logo = self._mfk_legend = None

    def draw(self, renderer: RendererBase) -> None:
        """Place the items and the axes, then draw the figure."""
        with self._drawing():
            self.update_layout(renderer)
            super().draw(renderer)
        _layout.remember_engine(self)

    @contextlib.contextmanager
    def _drawing(self) -> Generator[None]:
        """Do not answer to changes that the kit makes itself."""
        # Placing marks the figure as changed, and an interactive window would answer
        # each draw with another one.
        callback, self.stale_callback = self.stale_callback, None
        before = self.__dict__.get("_mfk_is_drawing", False)
        self._mfk_is_drawing = True
        try:
            yield
        finally:
            self._mfk_is_drawing = before
            self.stale_callback = callback

    def update_layout(self, renderer: RendererBase) -> None:
        """Place the items around the axes, and fit the axes.

        Runs at the start of each draw, more than once while a file is saved. A subclass
        extends it for what depends on the final size of the axes.

        Parameters
        ----------
        renderer : RendererBase
            Renderer of the draw.
        """
        items: dict[str, Any] = dict(_get_texts(self))
        if (logo := self._get_logo()) is not None:
            items["logo"] = logo
        if (legend := self.__dict__.get("_mfk_legend")) in self.legends:
            items["legend"] = legend
        bands = (self.header, self.body, self.footer)
        with self._drawing():
            _layout.update(self, items, bands, self._get_theme(), renderer)

    def _get_theme(self) -> Theme:
        """Return the theme, with the corner of the logo of this figure."""
        logo = self.__dict__.get("_mfk_logo")
        if not self.__dict__.get("_mfk_own_logo") or logo is None:
            return self.theme
        return dataclasses.replace(self.theme, logo_corner=logo.theme.logo_corner)

    def _get_band(self, name: Any) -> _places.Band:
        key = f"_mfk_{name}"
        if key not in self.__dict__:
            self.__dict__[key] = _places.Band(self)
        band = self.__dict__[key]
        band._names = list(_items.get_names(self._get_theme().get_rows(name)))
        return band

    def _get_logo(self) -> _artists.Logo | None:
        """Return the logo; it is that of the theme, unless the user has set one."""
        logo = self.__dict__.get("_mfk_logo")
        own = self.__dict__.get("_mfk_own_logo")
        if not own and (logo.theme if logo else None) is not self.theme:
            self._put_logo(self.theme.logo, self.theme)
        return self._mfk_logo

    def _put_logo(self, image: Any, theme: Theme) -> None:
        """Replace the logo of the figure; None removes it."""
        old = self.__dict__.get("_mfk_logo")
        if old is not None and old in self.artists:
            old.remove()
        self._mfk_logo = None if image is None else _artists.Logo(image, theme)
        if self._mfk_logo is not None:
            self.add_artist(self._mfk_logo)

    def _set_text(
        self, name: str, text: _text.Content | None, kwargs: Any
    ) -> Text | None:
        theme = self.theme.text_properties(name)
        return _set_text(self, name, text, theme, kwargs)


_LEGEND_STYLE = {
    "borderpad": 0,
    "borderaxespad": 0,
    "frameon": False,
}


def _has_place(kwargs: dict[str, Any]) -> bool:
    """Return whether the user says where a legend goes."""
    return bool({"loc", "bbox_to_anchor"} & set(kwargs))


def _get_legend_look(
    theme: Theme, kwargs: dict[str, Any], *, item: bool = False
) -> dict[str, Any]:
    """Return the properties of a legend; *item* says that it is one of a row."""
    look = {**(_LEGEND_STYLE if item else {}), **theme.legend}
    if item:
        # the row is its place
        look["loc"] = "upper left"
    if {"ncol", "ncols"} & set(kwargs):
        # matplotlib would take the other name of the theme
        look = {key: look[key] for key in look if key not in ("ncol", "ncols")}
    return {**look, **kwargs}


def _mark_legend(legend: Any, kwargs: dict[str, Any]) -> Any:
    """Make *legend* an item of the kit, which chooses the columns unless given."""
    legend._mfk_entries = None
    if not {"ncol", "ncols"} & set(kwargs):
        legend._mfk_entries = _artists.get_entries(legend)
    return legend


def _get_texts(owner: Any) -> dict[str, _text.RichText]:
    """Return the texts of a figure or an axes by their names."""
    # An existing object has not run an __init__ of this package, so the attribute may
    # be missing. A text can also be gone, through Text.remove() or clear().
    texts = owner.__dict__.get("_mfk_texts", {})
    alive = owner.texts
    return {name: text for name, text in texts.items() if text in alive}


def _set_text(
    owner: Any,
    name: str,
    text: _text.Content | None,
    theme: dict[str, Any],
    kwargs: Any,
) -> Text | None:
    """Set, replace or remove the text *name* of a figure or an axes."""
    texts = _get_texts(owner)
    if name in texts:
        texts.pop(name).remove()
    if _text.join(text):
        properties = {**theme, **cbook.normalize_kwargs(kwargs, Text)}
        made = owner.text(0, 0, "", **properties)
        _adopt.set_class(made, _text.RichText, _text.RichText)
        made.set_text(text)
        texts[name] = made
    owner._mfk_texts = texts
    owner.stale = True
    return texts.get(name)


def apply(obj: Drawn, figure_class: type[Figure] = Figure) -> Drawn:
    """Give an existing figure and its axes the classes of this package or your own.

    The objects stay the same ones; only their classes change. So it works for figures
    of pandas, seaborn and other tools that draw with matplotlib. An axes of a special
    type, e.g. a polar one, keeps the methods of its type.

    Parameters
    ----------
    obj : Figure or Axes
        Figure, or an axes whose whole figure is meant.
    figure_class : type
        `Figure` or a subclass. Its ``axes_class`` is the class of the axes.

    Returns
    -------
    Figure or Axes
        *obj* itself.
    """
    figure = cast("Any", obj).get_figure(root=True)
    _adopt.set_class(figure, figure_class, Figure)
    _apply_subfigures(figure)
    for ax in figure.axes:
        _apply_axes(ax)
    return obj


def _apply_subfigures(fig: matplotlib.figure.FigureBase) -> None:
    for subfigure in fig.subfigs:
        _adopt.set_class(subfigure, SubFigure, SubFigure)
        _apply_subfigures(subfigure)


def _apply_axes(ax: Any, *, new: bool = False) -> Any:
    """Give *ax* the axes class of its figure, and style it once."""
    axes_class = ax.get_figure(root=True).axes_class
    _adopt.set_class(ax, axes_class, Axes)
    if getattr(ax, "_mfk_styled_by", None) is not axes_class:
        ax._mfk_styled_by = axes_class
        ax.adopted = not new
        if ax.get_label() != "<colorbar>":
            ax.set_style()
    return ax
