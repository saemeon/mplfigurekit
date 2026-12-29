"""Look of a figure around its axes."""

from __future__ import annotations

import itertools
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Literal, cast

import matplotlib.text
from matplotlib import cbook
from matplotlib.font_manager import FontProperties

from . import _items, _text

_DEFAULTS: dict[str, dict[str, Any]] = {
    "title": {"fontsize": 13, "fontweight": "bold", "color": "0.1"},
    "subtitle": {"fontsize": 10, "color": "0.35"},
    "footnote": {"fontsize": 8, "color": "0.35"},
    "source": {"fontsize": 8, "color": "0.35"},
}
_PANEL_TITLE = {"fontsize": 10, "fontweight": "bold", "color": "0.1"}


@dataclass(frozen=True)
class Theme:
    """Look of a `Figure` around its axes.

    From top to bottom, a figure has the rows of the header, the body with the axes, and
    the rows of the footer.

    Parameters
    ----------
    title, subtitle, footnote, source : mapping
        `~matplotlib.text.Text` properties. A property that is not given keeps the
        value of the default theme. With ``{"wrap": True}``, a long text breaks into
        lines.
    source_format : str or list
        Format string of the source line, with ``{}`` for the source. It can have parts
        as a text, e.g. ``[("Source:", {"fontweight": "bold"}), " {}"]``.
    text : mapping
        Properties of all further texts, i.e. those with a name of your own.
    legend : mapping
        `~matplotlib.legend.Legend` properties for each legend of the figure and of its
        axes, e.g. ``{"handlelength": 1.2, "labelcolor": "linecolor"}``.
    header, footer : list, optional
        Rows from top to bottom: names of texts, `Text`, ``"logo"``, ``"legend"``,
        `Line`, `Space`, or a `Row` with a `Col` for each column. What a figure does not
        have takes no room. If None, the title and the subtitle, and the footnote and
        the source, with the logo at their right; without those that have another place.
    body : item
        The item ``"axes"``, which is all axes of the figure together, or a `Row` or a
        `Col` that has it beside, above or below other items.
    panel : list, optional
        Rows of each single axes, with ``"axes"`` as one of them, e.g.
        ``["title", "subtitle", "axes", "legend"]``. The texts come from `Axes.set_title`
        and `Axes.set_text`, and the legend from `Axes.legend`. If None, an axes has the
        title and the legend of matplotlib.
    panel_title : mapping
        `~matplotlib.text.Text` properties of the item ``"title"`` in *panel*, and in the
        rows of a `Frame`. A title without a place in *panel* has the look of matplotlib.
    margin : float or (left, bottom, right, top)
        Distance of the header and the footer from the edges of the figure, in points.
    gap : float
        Distance between two rows, in points.
    column_gap : float
        Least distance between two items of a row, in points.
    pad : float or (header, footer)
        Distance to the axes with their labels, in points.
    panel_pad : float
        The same for the rows of *panel*.
    within : {"figure", "axes", "labels"}
        What the rows of the header and the footer are between: the margins of the
        figure, the outer edges of the axes, or those of the axes with their labels. A
        `Row` can have its own.
    align_axes : bool
        If True, the axes with their labels keep the margins too. It needs the
        constrained or the tight layout, and an item in the header or the footer.
        ``body=Row("axes")`` does the same without these.
    logo : path-like or array, optional
        Image for one corner, e.g. a PNG file, or an array as `matplotlib.pyplot.imread`
        returns it.
    logo_height : float
        Height of the logo, in points. Its width follows.
    logo_corner : {"upper right", "lower right"}
        Whether the logo is in the header or in the footer. Without effect if *header*
        or *footer* has it.
    """

    title: Mapping[str, Any] = field(default_factory=dict)
    subtitle: Mapping[str, Any] = field(default_factory=dict)
    footnote: Mapping[str, Any] = field(default_factory=dict)
    source: Mapping[str, Any] = field(default_factory=dict)
    source_format: _text.Content = "Source: {}"
    text: Mapping[str, Any] = field(default_factory=dict)
    legend: Mapping[str, Any] = field(default_factory=dict)
    header: Sequence[Any] | None = None
    footer: Sequence[Any] | None = None
    body: Any = _items.AXES
    panel: Sequence[Any] | None = None
    panel_title: Mapping[str, Any] = field(default_factory=dict)
    margin: float | tuple[float, float, float, float] = 10
    gap: float = 3
    column_gap: float = 8
    pad: float | tuple[float, float] = 8
    panel_pad: float = 4
    within: Literal["figure", "axes", "labels"] = "figure"
    align_axes: bool = False
    logo: Any = None
    logo_height: float = 20
    logo_corner: Literal["upper right", "lower right"] = "upper right"

    def __post_init__(self) -> None:
        """Check the values, so that a typo shows here and not in a chart."""
        if self.logo_corner not in ("upper right", "lower right"):
            raise ValueError(
                f"logo_corner: {self.logo_corner!r}; use 'upper right' or 'lower right'"
            )
        if len(self.margins) != 4:
            raise ValueError("margin: use a number or (left, bottom, right, top)")
        if len(self.pads) != 2:
            raise ValueError("pad: use a number or (header, footer)")
        _items.check_within(self.within)
        for place, items in (("body", self.body), ("panel", self.panel)):
            if items is not None and list(_items.get_names(items)).count("axes") != 1:
                raise ValueError(f"{place}: it needs the item 'axes' once")
        if self.panel is not None:
            if isinstance(self.panel, str) or "axes" not in self.panel:
                raise ValueError("panel: use a list with 'axes' as a row of its own")
            if "logo" in _items.get_names(self.panel):
                raise ValueError("panel: a logo belongs to the figure")
        names = self.names
        if "axes" in names:
            raise ValueError("header, footer: the axes are in the body")
        if twice := {name for name in names if names.count(name) > 1}:
            raise ValueError(f"header, body, footer: {sorted(twice)} more than once")
        if self.logo is not None and "logo" not in names:
            raise ValueError("header, footer: there is a logo, but no item 'logo'")

    @property
    def margins(self) -> tuple[float, ...]:
        """The margins as (left, bottom, right, top)."""
        return _items.get_sides(self.margin)

    @property
    def pads(self) -> tuple[float, ...]:
        """The distances to the axes as (header, footer)."""
        return (self.pad,) * 2 if isinstance(self.pad, int | float) else tuple(self.pad)

    @property
    def names(self) -> list[str]:
        """The names of all items of the figure, without the axes."""
        rows = (self.get_rows("header"), self.body, self.get_rows("footer"))
        names = list(itertools.chain(*map(_items.get_names, rows)))
        names.remove(_items.AXES)
        return names

    def get_rows(self, place: Literal["header", "body", "footer"]) -> Sequence[Any]:
        """Return the rows of the header, the body or the footer."""
        if place == "body":
            return [self.body]
        given = {"header": self.header, "footer": self.footer}
        if (rows := given[place]) is not None:
            if isinstance(rows, str):
                raise TypeError(f"{place}: use a list, not {rows!r}")
            return rows
        elsewhere = [self.body, *(rows for rows in given.values() if rows is not None)]
        taken = set(_items.get_names(elsewhere))
        names = {"header": ["title", "subtitle"], "footer": ["footnote", "source"]}
        texts = [name for name in names[place] if name not in taken]
        above = self.logo_corner == "upper right"
        if above != (place == "header") or "logo" in taken:
            return texts
        va = "top" if above else "bottom"
        logo = _items.Col("logo", align="right")
        return [_items.Row([texts, logo], va=va)]

    def text_properties(self, name: str, *, panel: bool = False) -> dict[str, Any]:
        """Return the properties of the text *name*, e.g. ``"title"``.

        With *panel*, they are those of a text of a single axes.
        """
        if panel:
            is_title = name == "title"
            base = (
                [_PANEL_TITLE, self.panel_title]
                if is_title
                else [_DEFAULTS["footnote"], self.text]
            )
            rows = self.panel or ()
        else:
            own = getattr(self, name) if name in _DEFAULTS else self.text
            base = [_DEFAULTS.get(name, _DEFAULTS["footnote"]), own]
            rows = (self.get_rows("header"), self.body, self.get_rows("footer"))
        in_row = [
            item.properties
            for item in _items.get_leaves(rows)
            if isinstance(item, _items.Text) and item.name == name
        ]
        properties: dict[str, Any] = {}
        for further in (*base, *in_row):
            # aliases, e.g. "size" for "fontsize", would count as two properties
            properties |= cbook.normalize_kwargs(dict(further), matplotlib.text.Text)
        return properties

    def scaled(self, factor: float) -> Theme:
        """Return the theme with all sizes and distances times *factor*.

        A font size with a name, e.g. ``"small"``, is relative to the rcParam
        ``font.size`` of now.
        """
        texts = {
            name: _items.scale_font(self.text_properties(name), factor)
            for name in _DEFAULTS
        }
        text = {**_DEFAULTS["footnote"], **self.text}
        rows = {
            band: None if rows is None else _items.scale(rows, factor)
            for band, rows in (
                ("header", self.header),
                ("panel", self.panel),
                ("footer", self.footer),
            )
        }
        # aliases, e.g. "size" for "fontsize", would count as two properties
        own_title = cbook.normalize_kwargs(dict(self.panel_title), matplotlib.text.Text)
        left, bottom, right, top = (margin * factor for margin in self.margins)
        above, below = (pad * factor for pad in self.pads)
        scaled = replace(
            self,
            **cast("Any", texts | rows),
            text=_items.scale_font(text, factor),
            legend=_scale_legend(self.legend, factor),
            source_format=_scale_parts(self.source_format, factor),
            margin=(left, bottom, right, top),
            gap=self.gap * factor,
            column_gap=self.column_gap * factor,
            pad=(above, below),
            body=_items.scale(self.body, factor),
            panel_title=_items.scale_font({**_PANEL_TITLE, **own_title}, factor),
            panel_pad=self.panel_pad * factor,
            logo_height=self.logo_height * factor,
        )
        return scaled


def _scale_legend(properties: Mapping[str, Any], factor: float) -> dict[str, Any]:
    """Return *properties* with the font sizes times *factor*; the rest follows them."""
    scaled = dict(properties)
    for name in ("fontsize", "title_fontsize"):
        if scaled.get(name) is not None:
            size = FontProperties(size=scaled[name]).get_size_in_points()
            scaled[name] = size * factor
    return scaled


def _scale_parts(content: _text.Content, factor: float) -> _text.Content:
    """Return *content* with the font sizes of its parts times *factor*."""
    if _text.is_plain(content):
        return content
    return [
        (run.text, _items.scale_font(run.look, factor))
        for run in _text.get_runs(content)
    ]
