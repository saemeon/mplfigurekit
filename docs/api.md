# API reference

Every name of the first four sections is importable from `mplfigurekit`.

```{eval-rst}
.. currentmodule:: mplfigurekit
```

## Figures

```{eval-rst}
.. autoclass:: Figure
   :members: set_title, set_subtitle, set_footnote, set_source, set_text, get_text, legend, set_logo, header, footer, tight_layout, subplots_adjust, update_layout
.. autofunction:: apply
```

## Rows and columns

```{eval-rst}
.. autoclass:: Row
.. autoclass:: Col
.. autoclass:: Text
.. autoclass:: Line
```

## Look and distances

```{eval-rst}
.. autoclass:: Theme
   :members: scaled
```

## A style of your own

```{eval-rst}
.. autoclass:: Axes
   :members: set_style
```

## Places to draw on

`Figure.header` and `Figure.footer` give a `Band`. `fig.header["title"]` gives the `Place` of one item.

```{eval-rst}
.. currentmodule:: mplfigurekit._rows
.. autoclass:: Band
.. autoclass:: Place
```
