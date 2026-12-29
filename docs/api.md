# API reference

Every name of the first six sections is importable from `mplfigurekit`.

```{eval-rst}
.. currentmodule:: mplfigurekit
```

## Figures

```{eval-rst}
.. autoclass:: Figure
   :members: set_title, set_subtitle, set_footnote, set_source, set_text, get_text, legend, set_logo, header, body, footer, tight_layout, subplots_adjust, update_layout
.. autofunction:: apply
```

## Rows and columns

```{eval-rst}
.. autoclass:: Row
.. autoclass:: Col
.. autoclass:: Text
.. autoclass:: Line
.. autoclass:: Image
.. autoclass:: Space
```

## Around any box

```{eval-rst}
.. autoclass:: Frame
   :members: set_text, get_text
```

## Texts

```{eval-rst}
.. autoclass:: RichText
   :members: set_text, get_parts, get_lines, get_min_width
.. currentmodule:: mplfigurekit._text
.. autoclass:: TextLine
.. currentmodule:: mplfigurekit
```

## Look and distances

```{eval-rst}
.. autoclass:: Theme
   :members: scaled
```

## A style of your own

```{eval-rst}
.. autoclass:: Axes
   :members: set_style, set_text, get_text, set_title, legend, line_label
```

## Labels of lines

`Axes.line_label` returns a `LineLabels`.

```{eval-rst}
.. currentmodule:: mplfigurekit._line_labels
.. autoclass:: LineLabels
```

## Places to draw on

`Figure.header`, `Figure.body` and `Figure.footer` give a `Band`. `fig.header["title"]` gives the `Place` of one item.

```{eval-rst}
.. currentmodule:: mplfigurekit._places
.. autoclass:: Band
.. autoclass:: Place
```
