"""Lay out what goes around the axes of a matplotlib figure: titles, notes, logos, legends."""

from ._classes import Axes, Figure, apply
from ._frame import Frame
from ._items import Col, Image, Line, Row, Space, Text
from ._text import RichText
from ._theme import Theme
from ._version import __version__ as __version__

__all__ = [
    "Axes",
    "Col",
    "Figure",
    "Frame",
    "Image",
    "Line",
    "RichText",
    "Row",
    "Space",
    "Text",
    "Theme",
    "apply",
]
