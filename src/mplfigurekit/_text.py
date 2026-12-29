"""Text that wraps at the width of its column, also with words of different looks."""

from __future__ import annotations

import itertools
import math
import re
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, NamedTuple, TypeAlias, cast

import matplotlib.artist
import matplotlib.text
from matplotlib import cbook
from matplotlib.transforms import Affine2D, Bbox, IdentityTransform

if TYPE_CHECKING:
    from collections.abc import Iterator

Content: TypeAlias = str | Sequence[str | tuple[str, Mapping[str, Any]]]
"""A text, or its parts, each one alone or with `~matplotlib.text.Text` properties."""

# A formula stays whole; a space ends a word.
_WORD = re.compile(r"(?:\\.|\$(?:\\.|[^$\\\n])+\$|[^ \n])+| +|\n")


class _Run(NamedTuple):
    text: str
    look: dict[str, Any]


class _Piece(NamedTuple):
    """Letters of one look in one line, and where they start."""

    text: str
    pen: matplotlib.text.Text
    x: float
    baseline: float


class _Arranged(NamedTuple):
    """Text in lines: *block* before it is turned and placed, the rest in pixels."""

    block: Bbox
    place: Affine2D
    pieces: list[_Piece]
    lines: list[TextLine]


class TextLine(NamedTuple):
    """Line of a `RichText`, as it is drawn.

    Attributes
    ----------
    parts : list of (str, dict)
        The letters, with the properties that differ from the text.
    box : Bbox
        Place of the line, in pixels.
    """

    parts: list[tuple[str, dict[str, Any]]]
    box: Bbox


class RichText(matplotlib.text.Text):
    """Text with words of different looks, which can break into lines at a given width.

    It is a `~matplotlib.text.Text` for any figure of matplotlib. The texts of this
    package are of this class.

    Parameters
    ----------
    x, y : float
        Position, as for `~matplotlib.text.Text`.
    text : str or list
        The text, or its parts as for `set_text`.
    **kwargs
        `~matplotlib.text.Text` properties. With ``wrap=True``, the text breaks into
        lines, at `line_width` if it is set.

    Attributes
    ----------
    line_width : float or None
        Width at which the text wraps, in points. If None, it wraps at the edge of the
        figure, as in matplotlib.
    """

    line_width: float | None = None

    _runs: tuple[_Run, ...] = ()

    def set_text(self, s: Any) -> None:
        """Set the text.

        Parameters
        ----------
        s : str or list
            The text, or its parts. A part is a string, or a pair of a string and
            `~matplotlib.text.Text` properties, e.g.
            ``[("Source:", {"fontweight": "bold"}), " Bank"]``.
        """
        runs = () if is_plain(s) else get_runs(s)
        super().set_text(s if is_plain(s) else "".join(run.text for run in runs))
        self._runs = runs
        self.stale = True

    def get_parts(self) -> list[tuple[str, dict[str, Any]]]:
        """Return the text as pairs of letters and properties, as `set_text` takes it."""
        return [(run.text, dict(run.look)) for run in self._get_runs()]

    def get_lines(self, renderer: Any = None) -> list[TextLine]:
        """Return the lines, as the text breaks now, from top to bottom.

        The box of a line is as high as its share of the text, so the boxes of all lines
        do not overlap. In a turned text, it is the upright box around the turned line.
        """
        return self._arrange(renderer).lines if self.get_text() else []

    def get_min_width(self, renderer: Any = None) -> float:
        """Return the width of the longest word, in pixels.

        In a narrower line, this word would stick out.
        """
        runs = self._get_runs()
        pens = [self._make_pen(run.look) for run in runs]
        ruler = _Ruler(renderer)
        words = [word for word in _get_words(runs, pens) if not word[0][0].isspace()]
        return max((_get_width(word, ruler) for word in words), default=0.0)

    def _get_runs(self) -> tuple[_Run, ...]:
        """Return the parts, also of a text of one look."""
        return self._runs or (_Run(self.get_text(), {}),)

    def _get_wrap_line_width(self) -> float:
        if self.line_width is None:
            return super()._get_wrap_line_width()  # type: ignore[misc]  # ty:ignore[missing-attribute]
        return self.line_width * cast("Any", self.get_figure(root=True)).dpi / 72

    def get_window_extent(self, renderer: Any = None, dpi: Any = None) -> Bbox:
        """Return the box of the text, in pixels."""
        if not (self._runs and self.get_visible() and self.get_text()):
            return super().get_window_extent(renderer, dpi)
        figure = cast("Any", self.get_figure(root=True))
        before = figure.dpi
        if dpi is None or dpi == before:
            return self._get_box(renderer)
        # as matplotlib does: the place of the text can depend on the dpi too
        figure.dpi = dpi
        try:
            return self._get_box(renderer)
        finally:
            figure.dpi = before

    def _get_box(self, renderer: Any) -> Bbox:
        arranged = self._arrange(renderer)
        return _turn_box(arranged.block, arranged.place)

    @matplotlib.artist.allow_rasterization
    def draw(self, renderer: Any) -> None:
        """Draw the text."""
        if not self._runs:
            super().draw(renderer)
            return
        if not (self.get_visible() and self.get_text()):
            return
        block, place, pieces, _ = self._arrange(renderer)
        if (patch := self.get_bbox_patch()) is not None:
            patch.set_bounds(*block.bounds)
            patch.set_transform(place)
            patch.set_mutation_scale(renderer.points_to_pixels(self.get_fontsize()))
            patch.draw(renderer)
        for piece in pieces:
            piece.pen.set(text=piece.text, position=(piece.x, piece.baseline))
            piece.pen.set(rotation=self.get_rotation(), rotation_mode="anchor")
            piece.pen.draw(renderer)
        self.stale = False

    def _arrange(self, renderer: Any) -> _Arranged:
        """Bring the text into lines, and return the places in pixels."""
        ruler = _Ruler(renderer)
        base = self._make_pen({})
        width = self._get_wrap_line_width() if self.get_wrap() else math.inf
        runs = self._get_runs()
        if not self._runs:
            # matplotlib draws this text, so its lines are those of matplotlib, which
            # needs the renderer of a first measure to find them
            super().get_window_extent(renderer)
            wrapped = cast("Any", self)._get_wrapped_text()
            runs, width = (_Run(wrapped, {}),), math.inf
        pens = [self._make_pen(run.look) for run in runs]
        looks = {id(pen): run.look for run, pen in zip(runs, pens, strict=True)}
        lines = _break_lines(runs, pens, width, ruler)

        widths = [sum(ruler.width(text, pen) for text, pen in line) for line in lines]
        above, below = zip(
            *(_get_height(line, base, ruler) for line in lines), strict=True
        )
        lead = ruler.lead(base) if len(lines) > 1 else _Lead(0, 0, 0)

        baselines = [-lead.first - above[0]]
        for low, up in zip(below[:-1], above[1:], strict=True):
            baselines.append(baselines[-1] - low - lead.between - up)
        bottom = baselines[-1] - below[-1] - lead.last

        block = Bbox.from_extents(0, bottom, max(widths), 0)
        place = self._get_placement(block, baselines[-1])

        shift = {"left": 0.0, "center": 0.5, "right": 1.0}
        side = shift[cast("Any", self)._get_multialignment()]
        pieces, shown = [], []
        for line, line_width, baseline, up, down in zip(
            lines, widths, baselines, above, below, strict=True
        ):
            at = start = side * (max(widths) - line_width)
            for text, pen in line:
                pieces.append(_Piece(text, pen, *place.transform((at, baseline))))
                at += ruler.width(text, pen)
            box = Bbox.from_extents(start, baseline - down, at, baseline + up)
            parts = [(text, dict(looks[id(pen)])) for text, pen in line]
            shown.append(TextLine(parts, _turn_box(box, place)))
        return _Arranged(block, place, pieces, shown)

    def _get_placement(self, block: Bbox, baseline: float) -> Affine2D:
        """Return the transform that turns *block* and brings it to its position.

        The upper left corner of *block* is the origin, and *baseline* is that of the last
        line. The rules are those of `~matplotlib.text.Text.set_rotation_mode`.
        """
        turn = Affine2D().rotate_deg(self.get_rotation())
        ha, va = self.get_horizontalalignment(), self.get_verticalalignment()
        mode, own = self.get_rotation_mode(), cast("Any", self)
        if mode == "xtick":
            ha = own._ha_for_angle(self.get_rotation())
        elif mode == "ytick":
            va = own._va_for_angle(self.get_rotation())
        # the anchor is a point of the block before it is turned, or of the box around it
        box = block if mode == "anchor" else _turn_box(block, turn)
        x = {"left": box.x0, "center": (box.x0 + box.x1) / 2, "right": box.x1}[ha]
        y = {
            "top": box.y1,
            "center": (box.y0 + box.y1) / 2,
            "center_baseline": box.y1 + baseline / 2,
            "bottom": box.y0,
            "baseline": box.y0 + baseline - block.y0,
        }[va]
        if mode == "anchor":
            x, y = turn.transform((x, y))
        at = self.get_transform().transform(self.get_unitless_position())
        return turn.translate(at[0] - x, at[1] - y)

    def _make_pen(self, look: Mapping[str, Any]) -> matplotlib.text.Text:
        """Return a text of matplotlib with the look of this one, and *look*."""
        pen = matplotlib.text.Text()
        pen.update_from(self)
        # what `update_from` leaves out; matplotlib 3.10 has no font features
        for name in ("fontfeatures", "language", "parse_math", "snap", "url"):
            if hasattr(self, f"get_{name}"):
                pen.set(**{name: getattr(self, f"get_{name}")()})
        if (figure := self.get_figure(root=False)) is not None:
            pen.set_figure(figure)
        pen.set(transform=IdentityTransform(), rotation=0, visible=True, wrap=False)
        pen.set(**look)
        pen.set(ha="left", va="baseline")
        return pen


def _turn_box(box: Bbox, transform: Affine2D) -> Bbox:
    """Return the upright box around *box* after it is turned."""
    # `transform_bbox` of matplotlib takes two corners only
    corners = transform.transform(box.corners())
    return Bbox([corners.min(axis=0), corners.max(axis=0)])


def is_plain(content: Any) -> bool:
    """Return whether *content* is one text, and not a list of parts."""
    return not isinstance(content, list | tuple)


def get_runs(content: Any) -> tuple[_Run, ...]:
    """Return the parts of a text, and check them."""
    runs = []
    for part in [content] if is_plain(content) else content:
        text, look = (part, {}) if isinstance(part, str) else _get_pair(part)
        look = cbook.normalize_kwargs(dict(look), matplotlib.text.Text)
        if wrong := set(look) - _LOOKS:
            raise ValueError(f"{sorted(wrong)}: not for a part of a text")
        matplotlib.text.Text().set(**look)  # a wrong value shows here
        runs.append(_Run(text, look))
    return tuple(runs)


_LOOKS = {
    "alpha",
    "color",
    "fontfamily",
    "fontfeatures",
    "fontproperties",
    "fontsize",
    "fontstretch",
    "fontstyle",
    "fontvariant",
    "fontweight",
    "math_fontfamily",
    "parse_math",
    "path_effects",
}


def _get_pair(part: Any) -> tuple[str, Mapping[str, Any]]:
    if (
        isinstance(part, tuple)
        and len(part) == 2
        and isinstance(part[0], str)
        and isinstance(part[1], Mapping)
    ):
        return part[0], part[1]
    raise TypeError(f"{part!r}: a part of a text is a string or (string, properties)")


def join(content: Any) -> str:
    """Return the letters of *content*, without the looks."""
    if is_plain(content):
        return "" if content is None else str(content)
    return "".join(run.text for run in get_runs(content))


def fill(template: Content, content: Content) -> Content:
    """Put *content* where the format string *template* has ``{}``; both can have parts."""
    if is_plain(template) and is_plain(content):
        return cast("str", template).format(content)
    parts: list[tuple[str, Mapping[str, Any]]] = []
    for text, look in get_runs(template):
        if is_plain(content):
            parts.append((text.format(content), look))
            continue
        before, found, after = text.partition("{}")
        parts.append((before.format(), look))
        if found:
            parts += [(run.text, {**look, **run.look}) for run in get_runs(content)]
            parts.append((after.format(), look))
    return parts


class _Lead(NamedTuple):
    """Room that matplotlib adds above, between and below the lines of a text."""

    first: float
    between: float
    last: float


class _Ruler:
    """Measure letters with matplotlib, in pixels."""

    def __init__(self, renderer: Any) -> None:
        self._renderer = renderer
        self._known: dict[tuple[str, int], Bbox] = {}

    def _measure(self, text: str, pen: matplotlib.text.Text) -> Bbox:
        key = text, id(pen)
        if key not in self._known:
            pen.set(text=text, position=(0, 0))
            self._known[key] = pen.get_window_extent(self._renderer)
        return self._known[key]

    def width(self, text: str, pen: matplotlib.text.Text) -> float:
        """Return how far the next letters are, with the spaces at the end of *text*."""
        return self._measure(text, pen).width

    def height(self, text: str, pen: matplotlib.text.Text) -> tuple[float, float]:
        """Return the room above and below the baseline."""
        # matplotlib gives an empty text no height, but an empty line has one
        box = self._measure(text or " ", pen)
        return box.y1, -box.y0

    def lead(self, pen: matplotlib.text.Text) -> _Lead:
        """Return the room between lines, by the line spacing of *pen*."""
        # a space has the least height that matplotlib gives a line
        one, two, three = (
            self._measure("\n".join([" "] * lines), pen) for lines in (1, 2, 3)
        )
        step = three.height - two.height
        # below the last baseline, and above the first one of two
        last = one.y0 - two.y0
        first = two.y1 - step - one.y1
        return _Lead(first, step - one.height, last)


def _get_height(
    line: Sequence[tuple[str, matplotlib.text.Text]],
    base: matplotlib.text.Text,
    ruler: _Ruler,
) -> tuple[float, float]:
    """Return the room of a line above and below its baseline.

    It is that of the same line in one look, and more if a part is higher in its own look.
    """
    up, down = ruler.height("".join(text for text, _ in line), base)
    own = [ruler.height(text, pen) for text, pen in line]
    same = [ruler.height(text, base) for text, _ in line]
    pairs = list(zip(own, same, strict=True))
    more_up = max(0, *(a[0] - b[0] for a, b in pairs))
    more_down = max(0, *(a[1] - b[1] for a, b in pairs))
    return up + more_up, down + more_down


def _break_lines(
    runs: Sequence[_Run],
    pens: Sequence[matplotlib.text.Text],
    width: float,
    ruler: _Ruler,
) -> list[list[tuple[str, matplotlib.text.Text]]]:
    """Break *runs* into lines, at spaces, before they reach *width*."""
    lines: list[list[tuple[str, matplotlib.text.Text]]] = [[]]
    for word in _get_words(runs, pens):
        if word[0][0] == "\n":
            lines.append([])
        elif (
            word[0][0].isspace()
            or not lines[-1]
            or _get_width([*lines[-1], *word], ruler) <= width
        ):
            lines[-1] += word
        else:
            lines.append(word)
    return [_merge(_strip(line)) or [("", pens[0])] for line in lines]


def _get_words(
    runs: Sequence[_Run], pens: Sequence[matplotlib.text.Text]
) -> Iterator[list[tuple[str, matplotlib.text.Text]]]:
    """Yield words, spaces and line breaks; a word can have parts of several runs."""
    word: list[tuple[str, matplotlib.text.Text]] = []
    for run, pen in zip(runs, pens, strict=True):
        for part in _WORD.findall(run.text):
            if part[0] in " \n":
                if word:
                    yield word
                yield [(part, pen)]
                word = []
            else:
                word = [*word, (part, pen)]
    if word:
        yield word


def _merge(
    line: Sequence[tuple[str, matplotlib.text.Text]],
) -> list[tuple[str, matplotlib.text.Text]]:
    """Join neighbours of one look, so that they are drawn as one text."""
    return [
        ("".join(text for text, _ in group), pen)
        for pen, group in (
            (group[0][1], group)
            for group in (
                list(same) for _, same in itertools.groupby(line, lambda p: id(p[1]))
            )
        )
    ]


def _strip(line: Any) -> Any:
    """Leave out the spaces at the end of *line*."""
    end = len(line)
    while end and line[end - 1][0].isspace():
        end -= 1
    return line[:end]


def _get_width(line: Any, ruler: _Ruler) -> float:
    return sum(ruler.width(text, pen) for text, pen in _merge(line))
