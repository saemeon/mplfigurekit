"""The frame around any box, and the items that it shares with a figure."""

import io
import pickle

import matplotlib as mpl

mpl.use("agg")

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.patches import Rectangle
from matplotlib.transforms import Bbox

import mplfigurekit as mfk
from mplfigurekit import Col, Image, Line, Row, Space

WORDS = "Several words that are too long for one line of this frame"
WIDE = np.zeros((10, 20, 3))


@pytest.fixture(autouse=True)
def close():
    yield
    plt.close("all")


def make(box=((100, 100), (250, 200)), **kwargs):
    """Return a plain figure of 432 x 288 pixels and a frame around *box* in it."""
    fig, ax = plt.subplots(figsize=(6, 4), dpi=72)
    frame = mfk.Frame(Bbox(box) if isinstance(box, tuple) else box(ax), **kwargs)
    ax.add_artist(frame)
    return fig, ax, frame


def extent(frame, name):
    frame.get_window_extent()
    return frame._texts[name].get_window_extent()


def images(owner):
    return [a for a in owner._mfk_made if hasattr(a, "item") and a.get_visible()]


def test_texts_are_above_and_below_the_box():
    _fig, _ax, frame = make(theme=mfk.Theme(panel_pad=6, gap=5))
    for name in ("title", "subtitle", "source"):
        frame.set_text(name, "Text")
    title, subtitle, source = (
        extent(frame, name) for name in ("title", "subtitle", "source")
    )
    assert subtitle.y0 == pytest.approx(206)
    assert title.y0 == pytest.approx(subtitle.y1 + 5)
    assert source.y1 == pytest.approx(94)
    assert [title.x0, source.x0] == pytest.approx([100, 100], abs=1)


def test_a_text_wraps_at_the_box_before_the_first_draw():
    _fig, _ax, frame = make()
    frame.set_text("footnote", WORDS, wrap=True)
    box = frame.get_tightbbox()
    assert box.width <= 150
    one_line = make()[2]
    one_line.set_text("footnote", "Several", wrap=True)
    assert box.height > 1.8 * one_line.get_tightbbox().height


def test_the_frame_follows_an_artist():
    fig, _ax, frame = make(lambda ax: ax.add_patch(Rectangle((0, 0), 1, 1)))
    frame.set_text("title", "Title")
    fig.canvas.draw()
    before = extent(frame, "title")
    frame.box.set_height(0.5)
    fig.canvas.draw()
    drop = 0.5 * frame.box.axes.bbox.height
    assert extent(frame, "title").y0 == pytest.approx(before.y0 - drop)


@pytest.mark.parametrize("layout", ["constrained", "tight"])
def test_a_layout_engine_makes_room(layout):
    fig, ax, frame = make(lambda ax: ax.patch, rows=["axes", "source"])
    frame.set_text("source", WORDS, wrap=True, fontsize=30)
    fig.set_layout_engine(layout)
    for _ in range(3):
        fig.canvas.draw()
    assert frame.get_tightbbox().y0 > -1
    assert ax.get_position().y0 > 0.25


def test_an_empty_frame_shows_nothing():
    fig, _ax, frame = make(rows=[Line(), "axes", "source"])
    fig.canvas.draw()
    assert frame.get_tightbbox() is None
    frame.set_text("source", "Bank")
    assert frame.get_text("source") == "Bank"
    fig.canvas.draw()
    assert frame.get_tightbbox() is not None
    frame.set_text("source", None)
    assert frame.get_text("source") == ""
    assert frame.get_tightbbox() is None


def test_two_frames_in_one_axes_keep_their_own_lines():
    fig, ax, one = make(rows=[Line(linewidth=2), "axes", "source"])
    two = ax.add_artist(mfk.Frame(Bbox([[300, 100], [400, 200]]), one.rows))
    for frame in (one, two):
        frame.set_text("source", "Bank")
    fig.canvas.draw()
    fig.canvas.draw()
    assert [len(frame._mfk_made) for frame in (one, two)] == [1, 1]
    assert [frame._mfk_made[0].get_xdata()[0] for frame in (one, two)] == [100, 300]


def test_a_hanging_indent():
    rows = ["axes", Row([Col("mark", width="auto"), "note"], column_gap=4, va="top")]
    _fig, _ax, frame = make(rows=rows)
    frame.set_text("mark", "1")
    frame.set_text("note", WORDS, wrap=True)
    mark, note = extent(frame, "mark"), extent(frame, "note")
    assert note.x0 >= mark.x1 + 3
    assert note.x1 <= 250.5


def test_a_frame_can_be_pickled_and_saved():
    fig, _ax, frame = make(rows=[Row(Image(WIDE)), "axes", "source"])
    frame.set_text("source", "Bank")
    fig.canvas.draw()
    copy = pickle.loads(pickle.dumps(fig))
    for file in ("pdf", "svg", "png"):
        copy.savefig(io.BytesIO(), format=file, bbox_inches="tight")


@pytest.mark.parametrize("rows", [["title"], ["logo", "axes"], "axes"])
def test_wrong_rows_are_told_at_once(rows):
    with pytest.raises(ValueError, match="panel"):
        mfk.Frame(Bbox.unit(), rows)


def test_an_image_has_its_height_and_the_width_of_its_pixels():
    icons = Col([Row([Col(Image(WIDE, 15), width="auto")] * 2)], align="right")
    theme = mfk.Theme(header=[Row(["title", icons])], column_gap=8, margin=10)
    fig, _ax = plt.subplots(FigureClass=mfk.Figure, figsize=(6, 4), dpi=72)
    fig.theme = theme
    fig.set_title("Title")
    fig.canvas.draw()
    boxes = sorted(image.box.extents.tolist() for image in images(fig))
    # 30 points wide each, with 8 between them, up to the margin at 422
    assert [box[0] for box in boxes] == pytest.approx([354, 392])
    assert [box[2] for box in boxes] == pytest.approx([384, 422])
    assert [box[3] - box[1] for box in boxes] == pytest.approx([15, 15])
    fig.theme = theme.scaled(2)
    fig.canvas.draw()
    assert [i.box.height for i in images(fig)] == pytest.approx([30, 30])


def test_another_image_in_the_same_place_is_shown():
    _fig, _ax, frame = make(rows=[Row(Image(WIDE)), "axes", "source"])
    frame.set_text("source", "Bank")
    frame.get_window_extent()
    frame.rows = [Row(Image(WIDE + 1)), "axes", "source"]
    frame.get_window_extent()
    (image,) = images(frame)
    assert image.get_array().max() == 1


def test_the_box_of_a_frame_has_its_lines():
    _fig, _ax, frame = make(rows=["axes", "source", Line(4, gap=10)])
    frame.set_text("source", "Bank")
    box = frame.get_tightbbox()
    assert box.x1 == pytest.approx(250, abs=3)
    assert box.y0 <= extent(frame, "source").y0 - 10


def test_the_pad_of_one_side_and_a_bar_of_colour():
    bar = Col(Space(width=4), width="auto", facecolor="red")
    row = Row([bar, Col("title", pad=(20, 0, 0, 7))], column_gap=5)
    fig, _ax = plt.subplots(FigureClass=mfk.Figure, figsize=(6, 4), dpi=72)
    fig.theme = mfk.Theme(header=[row], margin=10)
    fig.set_title("Title")
    fig.canvas.draw()
    (block,) = [a for a in fig._mfk_made if a.get_visible()]
    title = fig.header["title"].transform.transform([(0, 0), (1, 1)])
    assert [block.get_x(), block.get_width()] == pytest.approx([10, 4])
    assert title[0][0] == pytest.approx(10 + 4 + 5 + 20)
    assert title[1][1] == pytest.approx(288 - 10 - 7)
    fig.theme = fig.theme.scaled(2)
    fig.canvas.draw()
    title = fig.header["title"].transform.transform([(0, 0), (1, 1)])
    assert title[0][0] == pytest.approx(2 * (10 + 4 + 5 + 20))


def test_a_text_can_be_removed_or_emptied():
    _fig, _ax, frame = make()
    title = frame.set_text("title", "Title")
    source = frame.set_text("source", "Bank")
    both = frame.get_window_extent()
    source.set_text("")
    # without the source, the title alone is left
    assert frame.get_window_extent().y0 > both.y0 + 5
    assert frame.get_window_extent().x0 == both.x0
    title.remove()
    assert frame.get_text("title") == ""
    assert frame.get_tightbbox() is None
