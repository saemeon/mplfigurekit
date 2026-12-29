"""The example of the README runs as written, and the docs have the same text."""

import importlib.util
import re
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

ROOT = Path(__file__).parents[1]
README = (ROOT / "README.md").read_text("utf-8")


def test_the_example_runs_without_a_warning():
    (code,) = re.findall(r"```python\n(.*?)```", README, re.DOTALL)
    names = {}
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        exec(code.replace("plt.show()", "fig.canvas.draw()"), names)
    assert names["fig"].get_text("night") == "+31 %"
    plt.close("all")


def test_the_first_page_of_the_docs_is_up_to_date():
    path = ROOT / "docs" / "make_index.py"
    spec = importlib.util.spec_from_file_location("make_index", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert (ROOT / "docs/index.md").read_text("utf-8") == module.make_index(README)
