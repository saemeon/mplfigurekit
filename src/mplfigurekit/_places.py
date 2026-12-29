"""Places of the header, the body and the footer, to draw on them."""

from __future__ import annotations

from typing import TYPE_CHECKING

from matplotlib.transforms import Bbox, BboxTransformFrom, BboxTransformTo, Transform

if TYPE_CHECKING:
    from matplotlib.figure import Figure


class Place:
    """Place of an item.

    Attributes
    ----------
    transform : Transform
        Transform from the item to the figure, for artists that are drawn on it: (0, 0)
        is its lower left corner and (1, 1) its upper right one. It follows each draw.
    """

    def __init__(self, fig: Figure) -> None:
        # in fractions of the figure, so that it is right for another dpi or a crop
        self._box = Bbox([[0, 0], [0, 0]])
        self.transform: Transform = BboxTransformTo(self._box) + fig.transFigure

    def _set(self, box: Bbox, whole: Bbox) -> None:
        """Set the place to *box*, in pixels as the figure *whole*."""
        self._box.set(box.transformed(BboxTransformFrom(whole)))


class Band(Place):
    """Place of the whole header, body or footer, over the full width of the figure.

    ``band["title"]`` is the `Place` of the title.
    """

    def __init__(self, fig: Figure) -> None:
        super().__init__(fig)
        self._fig = fig
        self._names: list[str] = []
        self._places: dict[str, Place] = {}

    def __getitem__(self, name: str) -> Place:
        """Return the place of the item *name*."""
        if name not in self._names:
            raise KeyError(f"no item {name!r} here; there are: {self._names}")
        return self._get_place(name)

    def _get_place(self, name: str) -> Place:
        if name not in self._places:
            self._places[name] = Place(self._fig)
        return self._places[name]
