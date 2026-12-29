"""Sphinx configuration for the mplfigurekit documentation."""

import logging
from importlib.metadata import version as _version

project = "mplfigurekit"
author = "Simon Niederberger"
copyright = "2026, Simon Niederberger"
release = _version("mplfigurekit")
version = ".".join(release.split(".")[:2])

extensions = [
    "myst_parser",
    "numpydoc",
    "sphinx.ext.autodoc",
    "sphinx_gallery.gen_gallery",
    "sphinx_llm.txt",
]

source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
exclude_patterns = ["_build"]

# API pages: numpydoc renders the docstrings; members are listed by hand in api.md
autodoc_typehints = "none"
numpydoc_show_class_members = False
numpydoc_xref_param_type = False

sphinx_gallery_conf = {
    "examples_dirs": "../examples",
    "gallery_dirs": "auto_examples",
    "filename_pattern": r"/plot_",
    "within_subsection_order": "FileNameSortKey",
    "download_all_examples": False,
    # a call's return value as the last line of a cell is not printed
    "capture_repr": (),
}

html_theme = "pydata_sphinx_theme"
html_title = "mplfigurekit"
html_theme_options = {
    "github_url": "https://github.com/saemeon/mplfigurekit",
    "navbar_align": "left",
    "show_toc_level": 2,
}

# llms.txt (llmstxt.org): an index and a Markdown copy of each page for agents;
# llms-full.txt holds all pages in one file
llms_txt_full_build = True
llms_txt_exclude = ["sg_execution_times", "**/sg_execution_times", "genindex", "search"]
llms_txt_description = (
    "Lay out what goes around the axes of a matplotlib figure: "
    "titles, notes, logos, legends"
)
llms_txt_details = (
    "Install with `pip install mplfigurekit` and import it as "
    "`import mplfigurekit as mfk`. `plt.subplots(FigureClass=mfk.Figure)` makes a "
    "figure with a header and a footer; `mfk.apply(fig)` gives them to an existing "
    "one. `fig.theme = mfk.Theme(header=[...], footer=[...])` lists the rows from top "
    "to bottom. `mfk.Row([...])` has its children side by side; `mfk.Col(children, "
    "width=6, align='right')` sets the width of one in twelfths. An item is the name "
    "of a text, `mfk.Text(name, **properties)`, `'logo'`, `'legend'` or `mfk.Line()`. "
    "`fig.set_title`, `fig.set_text(name, text)`, `fig.set_logo` and `fig.legend` "
    "fill them. Distances are in points."
)


class _MarkdownNodeFilter(logging.Filter):
    """Drop "unknown node type" warnings of the Markdown copy for llms.txt.

    sphinx-llm builds the Markdown pages with sphinx-markdown-builder, which skips
    nodes it cannot write (gallery images, abbreviations, numpydoc classifiers)
    with a warning. The HTML build is unaffected, so the strict build drops only
    these.
    """

    def filter(self, record):
        return "unknown node type" not in record.getMessage()


def setup(app):
    logging.getLogger("sphinx.sphinx.util.docutils").addFilter(_MarkdownNodeFilter())
