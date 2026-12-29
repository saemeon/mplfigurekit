"""A header and a footer for matplotlib figures, laid out in rows and columns."""

from ._classes import Axes, Figure, apply
from ._rows import Col, Line, Row, Text
from ._theme import Theme
from ._version import __version__ as __version__

__all__ = ["Axes", "Col", "Figure", "Line", "Row", "Text", "Theme", "apply"]
