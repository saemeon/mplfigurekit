"""Items beside the axes, blocks of colour, rows that follow the axes, and panels."""

import dataclasses
import io
import pickle
import warnings

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.text import Text
from matplotlib.transforms import Bbox

import mplfigurekit as mfk
from mplfigurekit import Col, Line, Row, Space

WORDS = "Several words that need more than one line in a small figure " * 2
LAYOUTS = ("none", "constrained", "tight")


@pytest.fixture(autouse=True)
def close():
    yield
    plt.close("all")


def make(theme, layout="constrained", shape=(1, 1), figsize=(6, 4), **kwargs):
    """Return a figure of 432 x 288 points, with one point per pixel, and its axes."""
    fig, axs = plt.subplots(
        *shape,
        FigureClass=mfk.Figure,
        figsize=figsize,
        dpi=72,
        layout=layout,
        squeeze=False,
        **kwargs,
    )
    fig.theme = theme
    for ax in axs.flat:
        for name in ("One", "Two", "Three"):
            ax.plot([1000, 2000], label=name)
    return fig, list(axs.flat)


def place(fig, name, band="header"):
    """Return left, bottom, right and top of an item, in points."""
    corners = getattr(fig, band)[name].transform.transform([(0, 0), (1, 1)])
    return corners.ravel() * 72 / fig.dpi


def blocks(owner):
    return [
        artist.get_window_extent().extents
        for artist in owner.__dict__.get("_mfk_made", ())
        if artist.get_visible() and hasattr(artist, "get_facecolor")
    ]


def pixels(fig):
    fig.canvas.draw()
    return np.asarray(fig.canvas.buffer_rgba()).copy()


def saved(fig):
    file = io.BytesIO()
    fig.savefig(file, dpi=fig.dpi)
    file.seek(0)
    return (plt.imread(file) * 255).round().astype(int)


# --- content-wide columns ----------------------------------------------------


def test_an_auto_column_is_as_wide_as_its_children_and_the_other_gets_the_rest():
    row = Row([Col("a", width="auto"), Col("b", align="left")], column_gap=20)
    fig, _ = make(mfk.Theme(header=[row]))
    fig.set_text("a", "Short")
    fig.set_text("b", "Behind")
    fig.canvas.draw()
    a, b = place(fig, "a"), place(fig, "b")
    assert a[0] == pytest.approx(10)
    assert b[0] == pytest.approx(a[2] + 20)


def test_two_auto_columns_keep_the_side_of_their_column():
    pair = Row([Col("a", width="auto"), Col("b", width="auto")], column_gap=5)
    fig, _ = make(mfk.Theme(header=[Row(["title", Col(pair, align="right")])]))
    fig.set_title("Title")
    fig.set_text("a", "One")
    fig.set_text("b", "Two")
    fig.canvas.draw()
    a, b = place(fig, "a"), place(fig, "b")
    assert b[2] == pytest.approx(422)
    assert b[0] - a[2] == pytest.approx(5)


def test_an_auto_column_breaks_its_text_if_there_is_no_room():
    row = Row([Col(mfk.Text("a", wrap=True), width="auto"), "b"])
    fig, _ = make(mfk.Theme(header=[row]))
    fig.set_text("a", WORDS)
    fig.set_text("b", "Beside")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        fig.canvas.draw()
    assert place(fig, "a")[2] < place(fig, "b")[0]


# --- blocks ------------------------------------------------------------------


def test_the_colour_of_the_first_row_reaches_the_edges_of_the_figure():
    header = [Row("title", facecolor="red", pad=4), "subtitle"]
    fig, _ = make(mfk.Theme(header=header, margin=(11, 12, 13, 14), gap=3))
    fig.set_title("Title")
    fig.set_subtitle("Subtitle")
    fig.canvas.draw()
    title, subtitle = place(fig, "title"), place(fig, "subtitle")
    ((x0, y0, x1, y1),) = blocks(fig)
    np.testing.assert_allclose([x0, x1, y1], [0, 432, 288], atol=1e-6)
    # the margin is larger than the pad at the top and the left, not at the bottom
    assert title[0] == pytest.approx(11)
    assert title[3] == pytest.approx(288 - 14)
    assert y0 == pytest.approx(title[1] - 4)
    assert subtitle[3] == pytest.approx(y0 - 3)


def test_the_last_row_reaches_the_lower_edge():
    fig, _ = make(mfk.Theme(footer=[Row("source", facecolor="red")], margin=12))
    fig.set_source("Bank")
    fig.canvas.draw()
    ((x0, y0, x1, y1),) = blocks(fig)
    np.testing.assert_allclose([x0, y0, x1], [0, 0, 432], atol=1e-6)
    assert y1 == pytest.approx(place(fig, "source", "footer")[3])


def test_the_colour_of_a_column_is_as_high_as_its_row():
    row = Row([Col("a", width=6, facecolor="red", pad=5), Col(["b", "c"], width=6)])
    fig, _ = make(mfk.Theme(header=[row], margin=0, column_gap=0))
    for name in "abc":
        fig.set_text(name, name)
    fig.canvas.draw()
    ((x0, y0, x1, y1),) = blocks(fig)
    np.testing.assert_allclose([x0, x1, y1], [0, 216, 288], atol=1e-6)
    assert y0 <= place(fig, "c")[1] + 1e-6
    assert place(fig, "a")[0] == pytest.approx(5)


def test_a_block_is_gone_with_its_content_and_after_clear():
    fig, _ = make(mfk.Theme(header=[Row("title", facecolor="red")]))
    fig.set_title("Title")
    fig.canvas.draw()
    assert len(blocks(fig)) == 1
    fig.set_title(None)
    fig.canvas.draw()
    assert not blocks(fig)
    fig.clear()
    fig.set_title("Title")
    fig.canvas.draw()
    assert len(blocks(fig)) == 1


# --- beside the axes ---------------------------------------------------------


@pytest.mark.parametrize("layout", LAYOUTS)
def test_the_axes_with_their_labels_are_in_their_column(layout):
    body = Row([Col(["title", Space(), "source"], width=4), "axes"], column_gap=12)
    fig, (ax,) = make(mfk.Theme(body=body, margin=10), layout)
    fig.set_title("Title")
    fig.set_source("Bank")
    fig.canvas.draw()
    # cells are twelfths of 412 + 12 points, and the column is one without its gap
    start = 10 + 424 / 3
    drawn = ax.get_tightbbox().extents
    assert drawn[0] >= start - 0.5
    if layout != "none":  # an engine fills the column
        assert drawn[0] == pytest.approx(start, abs=1)
        assert drawn[2] == pytest.approx(422, abs=1)
    assert place(fig, "title", "body")[3] == pytest.approx(278)
    assert place(fig, "source", "body")[1] == pytest.approx(10)


def test_items_can_be_above_the_axes_in_their_column():
    body = Row([Col("a", width=3), Col(["title", "axes", "source"])])
    fig, (ax,) = make(mfk.Theme(body=body, pad=(6, 7)))
    for name in ("a", "title", "source"):
        fig.set_text(name, name)
    fig.canvas.draw()
    title = place(fig, "title", "body")
    assert title[0] > place(fig, "a", "body")[2]
    assert ax.get_tightbbox().y1 <= title[1] - 6
    assert ax.get_tightbbox().y0 >= place(fig, "source", "body")[3] + 7


def test_without_items_a_figure_with_a_side_column_is_that_of_matplotlib():
    fig, (ax,) = make(mfk.Theme(body=Row([Col("title", width=4), "axes"])))
    plain, axs = plt.subplots(figsize=(6, 4), dpi=72, layout="constrained")
    for _ in range(3):
        axs.plot([1000, 2000])
    np.testing.assert_array_equal(pixels(fig), pixels(plain))
    fig.set_title("Title")
    fig.canvas.draw()
    assert ax.get_position().x0 > 0.3
    fig.set_title(None)
    np.testing.assert_array_equal(pixels(fig), pixels(plain))


def test_default_rows_leave_out_what_is_in_the_body():
    theme = mfk.Theme(body=Row(["title", "axes"]), logo=np.zeros((2, 2, 4)))
    assert sorted(theme.names) == ["footnote", "logo", "source", "subtitle", "title"]


def test_a_column_higher_than_the_figure_warns():
    body = Row([Col(["a", Space(300), "b"], width=4), "axes"])
    fig, _ = make(mfk.Theme(body=body))
    fig.set_text("a", "a")
    fig.set_text("b", "b")
    with pytest.warns(UserWarning, match="higher than the figure"):
        fig.canvas.draw()


def test_a_line_alone_is_shown_with_an_item_elsewhere_but_one_above_a_text_is_not():
    theme = mfk.Theme(header=[Line(2)], footer=[Line(3), "source"])
    fig, (ax,) = make(theme)
    fig.canvas.draw()
    assert not [a for a in fig.__dict__.get("_mfk_made", ()) if a.get_visible()]
    fig.theme = dataclasses.replace(theme, body=Row(["title", "axes"]))
    fig.set_title("Title")
    fig.canvas.draw()
    lines = [a.get_linewidth() for a in fig._mfk_made if a.get_visible()]
    assert lines == [2]
    assert ax.get_visible()


# --- rows that follow the axes -----------------------------------------------


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("within", ["axes", "labels"])
def test_a_row_starts_and_ends_with_the_axes(within, layout):
    theme = mfk.Theme(header=[Row(["title", Col("a", align="right")], within=within)])
    fig, axs = make(theme, layout, shape=(1, 2))
    fig.set_title("Title")
    fig.set_text("a", "Right")
    fig.canvas.draw()
    get = "get_window_extent" if within == "axes" else "get_tightbbox"
    outer = Bbox.union([getattr(ax, get)() for ax in axs])
    assert place(fig, "title")[0] == pytest.approx(outer.x0, abs=0.1)
    assert place(fig, "a")[2] == pytest.approx(outer.x1, abs=0.1)


@pytest.mark.parametrize("layout", LAYOUTS)
def test_a_wrapped_title_that_follows_the_axes_is_still_right(layout):
    theme = mfk.Theme(within="axes", title={"wrap": True})
    fig, (ax,) = make(theme, layout)
    fig.set_title(WORDS)
    first = pixels(fig)
    title = place(fig, "title")
    assert title[1] >= ax.get_tightbbox().y1
    assert title[2] <= ax.get_window_extent().x1 + 1
    np.testing.assert_array_equal(pixels(fig), first)


# --- panels ------------------------------------------------------------------

PANEL = ("title", "subtitle", "legend", "axes", Line(), "note")


def panels(layout="constrained", shape=(1, 2), **theme):
    fig, axs = make(mfk.Theme(panel=PANEL, **theme), layout, shape)
    for number, ax in enumerate(axs):
        ax.set_title(f"Panel {number}")
        ax.set_text("subtitle", "In per cent")
        ax.legend()
        ax.set_text("note", "A note")
        ax.set_xlabel("Year")
    return fig, axs


@pytest.mark.parametrize("layout", LAYOUTS)
def test_the_items_of_a_panel_are_in_line_with_its_axis(layout):
    fig, axs = panels(layout)
    fig.canvas.draw()
    for ax in axs:
        title, subtitle, note = (t.get_window_extent() for t in ax.texts)
        inner = ax.get_window_extent()
        legend = ax.get_legend().get_window_extent()
        for item in (title, subtitle, note, legend):
            assert item.x0 == pytest.approx(inner.x0, abs=1)
        assert title.y0 > subtitle.y0 > legend.y0 > inner.y1
        assert note.y1 < ax.xaxis.label.get_window_extent().y0


@pytest.mark.parametrize("layout", ["constrained", "tight"])
def test_a_layout_engine_makes_room_for_the_items_of_a_panel(layout):
    fig, axs = panels(layout, shape=(2, 1))
    fig.set_title("Title")
    fig.canvas.draw()
    upper, lower = (ax.get_tightbbox() for ax in axs)
    assert lower.y1 <= upper.y0 + 1
    assert upper.y1 <= place(fig, "title")[1]
    assert lower.y0 >= 0


def test_title_and_legend_of_an_axes_are_found_and_can_be_changed():
    fig, (ax, other) = panels()
    assert ax.get_title() == "Panel 0"
    assert ax.title.get_text() == ""
    assert ax.get_text("note") == "A note"
    ax.set_title("New", color="red")
    assert ax.get_title() == "New"
    assert [t.get_text() for t in ax.texts].count("New") == 1
    ax.set_title("")
    assert ax.get_title() == ""
    other.set_title("Right", loc="right")
    assert other.get_title("right") == "Right"
    assert other.legend(loc="lower left")._loc == 3
    fig.canvas.draw()


def test_the_look_of_further_texts_is_not_that_of_a_panel_title():
    theme = mfk.Theme(panel=PANEL, text={"fontsize": 6, "color": "red"})
    for factor, look in ((1, theme), (2, theme.scaled(2))):
        _fig, (ax,) = make(look)
        ax.set_title("Title")
        ax.set_text("note", "Note")
        title, note = ax.texts
        assert (title.get_fontsize(), title.get_color()) == (10 * factor, "0.1")
        assert (note.get_fontsize(), note.get_color()) == (6 * factor, "red")


def test_the_theme_has_a_look_for_the_titles_of_panels():
    look = {"size": 7, "color": "red"}
    theme = mfk.Theme(panel=PANEL, panel_title=look, title={"color": "blue"})
    own = dataclasses.replace(theme, panel=[mfk.Text("title", color="green"), "axes"])
    cases = [
        (1, theme, "red"),
        (2, theme.scaled(2), "red"),
        (2, own.scaled(2), "green"),
    ]
    for factor, given, color in cases:
        fig, (ax,) = make(given)
        fig.set_title("Figure")
        title = ax.set_title("Title")
        assert (title.get_fontsize(), title.get_color()) == (7 * factor, color)
        assert title.get_fontweight() == "bold"
        assert fig.texts[0].get_color() == "blue"


def test_an_axes_without_the_rows_of_a_panel_is_that_of_matplotlib():
    fig, (ax,) = make(mfk.Theme())
    ax.set_title("Title")
    ax.legend()
    plain, axs = plt.subplots(figsize=(6, 4), dpi=72, layout="constrained")
    for name in ("One", "Two", "Three"):
        axs.plot([1000, 2000], label=name)
    axs.set_title("Title")
    axs.legend()
    np.testing.assert_array_equal(pixels(fig), pixels(plain))


def test_a_twin_axis_at_the_top_is_below_the_items():
    fig, (ax,) = make(mfk.Theme(panel=["title", "axes"]))
    twin = ax.twiny()
    twin.set_xlabel("Top")
    ax.set_title("Title")
    fig.canvas.draw()
    (title,) = ax.texts
    assert title.get_window_extent().y0 > twin.xaxis.label.get_window_extent().y1


def test_a_colorbar_has_the_title_of_matplotlib():
    fig, (ax,) = make(mfk.Theme(panel=["title", "axes"]))
    bar = fig.colorbar(ax.imshow([[1, 2]]), ax=ax)
    bar.ax.set_title("Unit")
    assert bar.ax.title.get_text() == "Unit"
    fig.canvas.draw()


# --- all together ------------------------------------------------------------


def full(layout):
    theme = mfk.Theme(
        header=[Row(["title", Col("a", width="auto")], facecolor="0.9", within="axes")],
        body=Row([Col([mfk.Text("b", wrap=True), Space(), "c"], width=3), "axes"]),
        footer=[Line(), "source"],
        panel=PANEL,
    )
    fig, axs = panels(layout)
    fig.theme = theme
    fig.set_title("Title")
    fig.set_source("Bank")
    for name in "ac":
        fig.set_text(name, "Text")
    fig.set_text("b", "Several words beside it")
    return fig, axs


@pytest.mark.parametrize("layout", LAYOUTS)
def test_a_saved_file_is_the_window_and_a_second_draw_changes_nothing(layout):
    fig, _ = full(layout)
    first, before = pixels(fig), [ax.get_position().extents for ax in fig.axes]
    second = pixels(fig)
    for ax, box in zip(fig.axes, before, strict=True):
        np.testing.assert_allclose(ax.get_position().extents, box, atol=1e-4)
    fresh, _ = full(layout)
    again = pickle.loads(pickle.dumps(fig))
    for other in (second, saved(fresh), pixels(again)):
        # the edge of a letter can round to another pixel
        assert np.mean(abs(other - first.astype(int)) > 1) < 1e-3


@pytest.mark.parametrize("layout", LAYOUTS)
def test_the_items_can_go_again(layout):
    fig, (ax, *_) = make(mfk.Theme(), layout)
    fig.canvas.draw()
    before = ax.get_position().bounds
    fig.theme = mfk.Theme(body=Row([Col("title", width=4), "axes"]))
    fig.set_title("Title")
    fig.canvas.draw()
    assert ax.get_position().x0 > before[0] + 0.1
    fig.set_title(None)
    fig.canvas.draw()
    np.testing.assert_allclose(ax.get_position().bounds, before, atol=1e-6)


def test_a_changed_draw_does_not_call_for_another_one():
    fig, _ = full("constrained")
    calls = []
    fig.stale_callback = lambda *_: calls.append(1)
    fig.canvas.draw()
    assert not calls


def test_scaled_makes_all_sizes_larger():
    fig, _ = full("none")
    theme = dataclasses.replace(fig.theme, panel_pad=3).scaled(2)
    header, body = theme.header[0], theme.body
    assert isinstance(header, Row)
    assert theme.panel_pad == 6
    assert body.cols[0].width == 3
    line = next(item for item in theme.panel if isinstance(item, Line))
    assert line.linewidth == 1.6
    assert theme.text_properties("title", panel=True)["fontsize"] == 20
    assert theme.text_properties("note", panel=True)["fontsize"] == 16


@pytest.mark.parametrize(
    ("call", "words"),
    [
        (lambda: Col("a", width="wide"), "width"),
        (lambda: Col("a", pad=-1), "pad"),
        (lambda: Row("a", facecolor="nocolour"), "facecolor"),
        (lambda: Row("a", within="page"), "within"),
        (lambda: mfk.Theme(within="page"), "within"),
        (lambda: mfk.Theme(body=Row(["title"])), "body"),
        (lambda: mfk.Theme(header=["axes"]), "axes"),
        (lambda: mfk.Theme(panel=["title"]), "panel"),
        (lambda: mfk.Theme(panel=[Row(["title", "axes"])]), "panel"),
        (lambda: mfk.Theme(panel=["logo", "axes"]), "logo"),
        (lambda: mfk.Theme(header=["title"], body=Row(["title", "axes"])), "more"),
    ],
)
def test_a_wrong_value_is_told_at_once(call, words):
    with pytest.raises(ValueError, match=words):
        call()


@pytest.mark.parametrize("layout", LAYOUTS)
def test_axes_in_a_row_keep_the_margin_on_all_sides(layout):
    theme = mfk.Theme(body=Row("axes"), margin=(20, 30, 40, 50))
    fig, (ax,) = make(theme, layout)
    fig.subplots_adjust(0, 0, 1, 1) if layout == "none" else None
    fig.set_title("Title")
    fig.canvas.draw()
    drawn = ax.get_tightbbox()
    title = place(fig, "title")
    np.testing.assert_allclose([drawn.x0, drawn.x1], [20, 392], atol=1.5)
    assert title[3] == pytest.approx(238)
    # an engine also keeps its own distance to the room at the lower edge
    assert 29 <= drawn.y0 <= 42


def test_the_first_draw_of_panels_is_already_right():
    # with the tight layout, the width of a panel decides how its legend breaks
    fig, axs = full("tight")
    fig.theme = dataclasses.replace(fig.theme, header=["title", "a"])
    fig.canvas.draw()
    first = [ax.get_position().extents for ax in axs]
    fig.canvas.draw()
    second = [ax.get_position().extents for ax in axs]
    np.testing.assert_allclose(first, second, atol=1e-4)


def test_hidden_axis_lines_take_no_room_in_a_panel():
    fig, (ax,) = make(mfk.Theme(panel=["title", "axes"], panel_pad=0))
    ax.set_title("Title")
    # labels of 40 points above the axes, which axis("off") hides
    ax.tick_params(top=True, labeltop=True, labelsize=40)
    ax.axis("off")
    fig.canvas.draw()
    (title,) = [t for t in fig.findobj(Text) if t.get_text() == "Title"]
    title = title.get_window_extent()
    assert title.y0 - ax.get_window_extent().y1 < 10


def test_the_row_of_the_axes_does_not_follow_the_axes():
    widths = []
    for within in ("figure", "axes"):
        fig, (ax,) = make(mfk.Theme(within=within, body=Row(["axes"])))
        fig.set_title("Title")
        fig.canvas.draw()
        widths.append(ax.get_window_extent().width)
    assert widths[1] == pytest.approx(widths[0], abs=0.1)


def test_titles_of_panels_with_and_without_labels_are_in_line():
    theme = mfk.Theme(panel=["title", "axes"], panel_pad=6)
    fig, axs = make(theme, shape=(1, 2), sharey=True)
    for ax in axs:
        ax.set_title("Title")
        ax.set_ylim(0, 1)  # the uppermost label is at the corner
    fig.canvas.draw()
    texts = [t for t in fig.findobj(Text) if t.get_text() == "Title"]
    assert [t.get_window_extent().y0 for t in texts] == pytest.approx(
        [axs[0].get_window_extent().y1 + 6] * 2
    )


def test_the_axes_alone_keep_the_margin_without_any_item():
    fig, (ax,) = make(mfk.Theme(body=Row("axes"), margin=(40, 30, 20, 10)), None)
    fig.subplots_adjust(0, 0, 1, 1)
    ax.axis("off")
    fig.canvas.draw()
    assert ax.get_window_extent().extents == pytest.approx([40, 30, 412, 278])


def test_a_space_at_the_end_of_a_panel_takes_room():
    tops = []
    for space in ([], [Space(50)]):
        fig, (ax,) = make(mfk.Theme(panel=[*space, "title", "axes"]))
        ax.set_title("Title")
        fig.canvas.draw()
        tops.append(ax.get_window_extent().y1)
    assert tops[0] - tops[1] == pytest.approx(50, abs=0.1)


def test_aligned_axes_keep_the_lower_margin_without_a_footer():
    theme = mfk.Theme(margin=(10, 50, 10, 10), align_axes=True)
    fig, (ax,) = make(theme)
    fig.set_title("Title")
    fig.canvas.draw()
    # the constrained layout keeps 3 points more
    assert ax.get_tightbbox().y0 == pytest.approx(53, abs=0.1)
    fig.set_source("Bank")
    fig.canvas.draw()
    assert place(fig, "source", "footer")[1] == pytest.approx(50)
