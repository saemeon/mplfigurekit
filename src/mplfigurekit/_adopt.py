"""Change the class of an existing object of matplotlib."""

from __future__ import annotations

import functools
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable


def set_class(obj: Any, new: type, kit: type) -> None:
    """Change the class of *obj* to *new*, on top of its class in matplotlib.

    *kit* is the class of this package that *new* is or derives from. Classes of the kit
    that *obj* has already are left out, so one style replaces another.
    """
    base = next(cls for cls in type(obj).__mro__ if not issubclass(cls, kit))
    obj.__class__ = _combine(new, base)


@functools.cache
def _combine(new: type, base: type) -> type:
    """Return a class with the methods of *new* and then those of *base*."""
    if issubclass(new, base):
        return new

    # pickle finds a class by its name, and this one has none in a module
    def reduce(self: Any) -> tuple[Callable, tuple[type, type], Any]:
        return _new, (new, base), self.__getstate__()

    name = f"{new.__name__}{base.__name__}"
    return type(name, (new, base), {"__reduce__": reduce, "__doc__": base.__doc__})


def _new(new: type, base: type) -> Any:
    return object.__new__(_combine(new, base))
