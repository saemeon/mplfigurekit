"""Texts with words of different looks."""

import io
import pickle

import matplotlib as mpl

mpl.use("Agg")

import itertools

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.colors import to_rgb

import mplfigurekit as mfk
from mplfigurekit._text import Text, fill, get_runs

BOLD = {"fontweight": "bold"}
RED = {"color": "red"}
# leaves the line spacing out of the anchor "center_baseline"
OLD = mpl.__version_info__ < (3, 11)
WORDS = "Ridership is divided into areas, of which 32 percent are in the West"


@pytest.fixture(autouse=True)
def _close():
    yield
    plt.close("all")


def cut(text, *places):
    """Return *text* in parts that have no look of their own."""
    ends = [0, *places, len(text)]
    return [(text[a:b], {}) for a, b in itertools.pairwise(ends)]


def add(content, width=None, **kwargs):
    """Return a text on a figure of 6 by 4 inches with 72 dpi."""
    fig = plt.figure(figsize=(6, 4), dpi=72)
    text = Text(0.5, 0.5, "", transform=fig.transFigure, wrap=width is not None)
    text.set(**kwargs)
    text.set_text(content)
    text.line_width = width
    fig.add_artist(text)
    return fig, text


def pixels(fig):
    fig.canvas.draw()
    return np.asarray(fig.canvas.buffer_rgba())[..., :3] / 255


def pieces(text):
    """Return the drawn pieces as (letters, x, baseline)."""
    return [(p.text, p.x, p.baseline) for p in text._arrange(None)[1]]


# --- the same room as a text of one look -------------------------------------


@pytest.mark.parametrize("width", [None, 90, 200, 1000])
@pytest.mark.parametrize("linespacing", [None, 1.0, 1.7])
@pytest.mark.parametrize("ha", ["left", "center", "right"])
def test_parts_without_a_look_have_the_box_of_matplotlib(width, linespacing, ha):
    look = {"ha": ha, "fontsize": 11}
    if linespacing:
        look["linespacing"] = linespacing
    for va in ("top", "center", "baseline", "bottom", "center_baseline"):
        for text in (WORDS, "One\n\ntwo lines", "One"):
            plain = add(text, width, va=va, **look)[1]
            parts = add(cut(text, 2, 6), width, va=va, **look)[1]
            np.testing.assert_allclose(
                parts.get_window_extent().extents,
                plain.get_window_extent().extents,
                atol=3 if va == "center_baseline" and OLD else 0.02,
                err_msg=f"{va} {text}",
            )


@pytest.mark.parametrize(
    "look",
    [
        {"ha": "left"},
        {"ha": "right"},
        {"alpha": 0.3, "color": "red", "family": "serif", "style": "italic"},
        {"parse_math": False},
        {"math_fontfamily": "stix"},
    ],
)
def test_one_part_is_drawn_as_the_text(look):
    # matplotlib 3.10 stretches the extra height of a formula by the line spacing
    formula = "" if OLD else "$x^2$ "
    words = f"The first official {formula}office, {WORDS}"
    # matplotlib 3.10 draws at whole pixels, so not half-way between two
    plain = add(words, 100, fontsize=11, y=0.501, **look)[0]
    parts = add([(words, {})], 100, fontsize=11, y=0.501, **look)[0]
    np.testing.assert_array_equal(pixels(parts), pixels(plain))


@pytest.mark.skipif(OLD, reason="matplotlib 3.10 has no font features")
def test_parts_keep_the_font_features():
    # matplotlib itself forgets them in a text of several lines
    look = {"fontsize": 40, "fontfeatures": ["-kern"]}
    plain, parts = add("AVATAR", **look)[0], add([("AVATAR", {})], **look)[0]
    other = add("AVATAR", fontsize=40)[0]
    np.testing.assert_array_equal(pixels(parts), pixels(plain))
    assert not np.array_equal(pixels(other), pixels(plain))


# --- looks -------------------------------------------------------------------


def test_each_part_is_drawn_with_its_look():
    fig, text = add(["see ", ("red", RED), " and ", ("big", {"size": 30}), "."])
    text.set_color("blue")
    drawn = pixels(fig)
    colours = {tuple(np.round(c, 1)) for c in drawn.reshape(-1, 3)}
    assert {to_rgb("red"), to_rgb("blue")} <= colours
    letters, at, baselines = zip(*pieces(text), strict=True)
    assert letters == ("see ", "red", " and ", "big", ".")
    assert len(set(baselines)) == 1
    # each part starts where the one before it ends
    for start, before, end in zip(at, letters, at[1:], strict=False):
        size = {"size": 30} if before == "big" else {}
        width = add(before, **size)[1].get_window_extent().width
        assert end - start == pytest.approx(width)
    assert text.get_text() == "see red and big."


def test_a_line_is_as_high_as_its_highest_word():
    small = add("two", size=10)[1].get_window_extent()
    big = add("two", size=30)[1].get_window_extent()
    text = add(["one\n", ("two", {"size": 30}), "\nthree"], size=10, va="top")[1]
    three = add("one\ntwo\nthree", size=10)[1].get_window_extent()
    more = big.height - small.height
    assert text.get_window_extent().height == pytest.approx(three.height + more)


def test_parts_break_at_spaces_and_not_within_a_word_or_a_formula():
    content = ["aaa ", ("bbb", BOLD), ", ccc ", (r"$x + y$", RED), "\nddd"]
    fig, text = add(content, 1, size=10)
    lines = {}
    for letters, _, baseline in pieces(text):
        lines.setdefault(round(baseline, 3), []).append(letters)
    assert list(lines.values()) == [
        ["aaa"],
        ["bbb", ","],
        ["ccc"],
        ["$x + y$"],
        ["ddd"],
    ]
    # with enough room, only the line break of the user is left
    text.line_width = 1000
    assert len({round(baseline, 3) for *_, baseline in pieces(text)}) == 2
    assert pixels(fig).min() < 0.5


def test_lines_are_in_line_with_the_side_of_the_text():
    text = add(["a long line\n", ("short", BOLD)], ha="right")[1]
    (_, first, _), (_, second, _) = pieces(text)
    box = text.get_window_extent()
    assert box.x1 == pytest.approx(216)
    assert first == pytest.approx(box.x0)
    width = add("short", **BOLD)[1].get_window_extent().width
    assert second == pytest.approx(box.x1 - width)


def test_a_text_with_parts_can_become_a_plain_one_and_an_empty_one():
    text = add(["a ", ("b", {"size": 30})])[1]
    text.set_text("a b")
    plain = add("a b")[1].get_window_extent().extents
    np.testing.assert_array_equal(text.get_window_extent().extents, plain)
    for empty in ([], [("", BOLD)]):
        text.set_text(empty)
        assert text.get_text() == ""
        assert text.get_window_extent().width == 0


def test_a_box_behind_the_text_is_around_all_of_it():
    fig, text = add(
        ["a ", ("b", RED)], size=40, bbox={"fc": "yellow", "lw": 0, "pad": 0}
    )
    drawn = pixels(fig)
    rows, columns = np.nonzero(np.abs(drawn - to_rgb("yellow")).max(-1) < 0.01)
    box = text.get_window_extent()
    assert (columns.min(), columns.max() + 1) == pytest.approx(box.intervalx, abs=1.5)
    assert (288 - rows.max() - 1, 288 - rows.min()) == pytest.approx(
        box.intervaly, abs=1.5
    )


# --- figures, axes and frames ------------------------------------------------


def make(**theme):
    fig, ax = plt.subplots(
        FigureClass=mfk.Figure, figsize=(6, 4), dpi=72, layout="constrained"
    )
    fig.theme = mfk.Theme(**theme)
    ax.plot([1, 2])
    return fig, ax


def test_texts_with_parts_take_their_room_and_can_be_replaced():
    fig, ax = make(footnote={"wrap": True}, panel=["title", "axes"])
    fig.set_title(["Trains by ", ("day", RED)], size=20)
    fig.set_footnote([("Note:", BOLD), " " + " ".join([WORDS] * 3)])
    ax.set_title([("One", RED), " panel"])
    assert (fig.get_text("title"), ax.get_title()) == ("Trains by day", "One panel")
    fig.canvas.draw()
    note = next(text for text in fig.texts if text.get_text().startswith("Note"))
    box = note.get_window_extent()
    line = add("lp", size=8)[1].get_window_extent().height
    assert box.height > 2.5 * line
    assert box.x1 <= 432 - 10 + 0.1
    assert box.y0 == pytest.approx(10, abs=0.1)
    assert ax.get_tightbbox().y0 >= box.y1

    fig.set_title("Plain")
    assert fig.get_text("title") == "Plain"
    fig.set_title([])
    fig.set_footnote([("", BOLD)])
    assert not fig.texts


def test_the_format_of_the_source_can_have_parts():
    fig, _ax = make(source_format=[("Source:", BOLD), " {}."])
    fig.set_source("Bank")
    (text,) = fig.texts
    assert [(r.text, r.look) for r in text._runs] == [
        ("Source:", BOLD),
        (" Bank.", {}),
    ]
    fig.set_source(["Bank ", ("A", RED)])
    assert fig.get_text("source") == "Source: Bank A."
    fig.set_source([])
    assert not fig.texts


@pytest.mark.parametrize(
    ("template", "content", "expected"),
    [
        ("S: {}", "a", "S: a"),
        ("{{x}} {}", ["a"], [("{x} ", {}), ("a", {}), ("", {})]),
        ([("S {}", BOLD)], [("a", RED)], [("S ", BOLD), ("a", BOLD | RED), ("", BOLD)]),
    ],
)
def test_a_content_goes_into_a_format(template, content, expected):
    assert fill(template, content) == expected


def test_font_sizes_of_the_parts_of_a_format_are_scaled():
    theme = mfk.Theme(source_format=[("S: ", {"size": 6}), "{}"]).scaled(2)
    assert get_runs(theme.source_format)[0].look == {"fontsize": 12}


def test_a_frame_takes_parts():
    fig, ax = plt.subplots(dpi=72)
    frame = ax.add_artist(mfk.Frame(ax.patch))
    frame.set_text("title", ["A ", ("b", RED)])
    fig.canvas.draw()
    assert frame.get_text("title") == "A b"
    frame.set_text("title", [("", RED)])
    assert frame.get_tightbbox() is None


def test_wrong_parts_are_errors_at_once():
    fig, ax = make()
    with pytest.raises(TypeError, match=r"a string or \(string, properties\)"):
        fig.set_title([("a", "red")])
    with pytest.raises(ValueError, match=r"\['rotation'\]"):
        fig.set_title([("a", {"rotation": 90})])
    with pytest.raises(ValueError, match="nocolour"):
        fig.set_title([("a", {"color": "nocolour"})])
    with pytest.raises(ValueError, match=r"Theme\.panel"):
        ax.set_title(["a"])
    turned = add(["a"], rotation=90)[1]
    with pytest.raises(ValueError, match="turned"):
        turned.get_window_extent()


@pytest.mark.parametrize("kind", ["png", "pdf", "svg"])
def test_a_figure_with_parts_can_be_saved_and_pickled(kind):
    fig, _ax = make()
    fig.set_title(["Trains by ", ("day", RED)])
    shown = pixels(fig)
    copy = pickle.loads(pickle.dumps(fig))
    np.testing.assert_array_equal(pixels(copy), shown)
    file = io.BytesIO()
    with mpl.rc_context({"svg.fonttype": "none"}):
        fig.savefig(file, format=kind, dpi=72)
    if kind == "png":
        file.seek(0)
        np.testing.assert_allclose(plt.imread(file)[..., :3], shown, atol=0.01)
    if kind == "svg":
        assert b"Trains by" in file.getvalue()


def test_the_box_for_another_dpi_is_that_of_a_figure_with_it():
    fig, text = add(["a long ", ("word", BOLD)], size=20)
    box = text.get_window_extent(dpi=144).extents
    assert fig.dpi == 72
    fig.dpi = 144
    np.testing.assert_allclose(box, text.get_window_extent().extents, atol=0.02)
