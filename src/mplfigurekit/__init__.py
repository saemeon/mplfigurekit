"""Lay out what goes around the axes of a matplotlib figure: titles, notes, logos, legends."""

from ._classes import Axes, Figure, apply
from ._rows import Col, Line, Row, Text
from ._theme import Theme
from ._version import __version__ as __version__

__all__ = ["Axes", "Col", "Figure", "Line", "Row", "Text", "Theme", "apply"]
