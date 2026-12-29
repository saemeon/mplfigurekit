"""The look of legends, and labels at the ends of lines."""

import io
import itertools
import pickle

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.patches import Rectangle

import mplfigurekit as mfk
from mplfigurekit._line_labels import spread


@pytest.fixture(autouse=True)
def _close():
    yield
    plt.close("all")


def make(theme=None, layout="constrained", **kwargs):
    fig, ax = plt.subplots(
        FigureClass=mfk.Figure, figsize=(6, 4), dpi=72, layout=layout, **kwargs
    )
    fig.theme = theme or mfk.Theme()
    return fig, ax


def keys(legend):
    return [handle.get_window_extent() for handle in legend.legend_handles]


def lefts(legend):
    return [text.get_window_extent().x0 for text in legend.get_texts()]


# --- look of legends ---------------------------------------------------------

LOOK = {"fontsize": 15, "labelcolor": "linecolor", "frameon": True, "ncols": 2}


@pytest.mark.parametrize("place", ["axes", "figure", "panel", "header"])
def test_each_legend_has_the_look_of_the_theme(place):
    rows = {"panel": ["legend", "axes"]} if place == "panel" else {}
    if place == "header":
        rows = {"header": ["legend"]}
    fig, ax = make(mfk.Theme(legend=LOOK, **rows))
    for name in "abc":
        ax.plot([1, 2], label=name)
    legend = (ax if place in ("axes", "panel") else fig).legend(fontsize=9)
    fig.canvas.draw()
    text = legend.get_texts()[2]
    assert text.get_fontsize() == 9  # the argument wins
    assert text.get_color() == ax.lines[2].get_color()
    assert legend.get_frame_on()
    assert len(set(np.round(lefts(legend)))) == 2


def test_a_place_in_the_theme_is_not_that_of_a_legend_in_a_row():
    look = {"loc": "lower right", "bbox_to_anchor": (3, 3)}
    fig, ax = make(mfk.Theme(legend=look, header=["legend"]))
    ax.plot([1, 2], label="a")
    row = fig.legend()
    fig.canvas.draw()
    assert row.get_window_extent().x0 == pytest.approx(10, abs=0.5)
    assert ax.legend()._loc == 4


def test_ncol_of_the_user_wins_over_ncols_of_the_theme():
    _fig, ax = make(mfk.Theme(legend={"ncols": 3}))
    for name in "abc":
        ax.plot([1, 2], label=name)
    assert ax.legend(ncol=2)._ncols == 2
    assert ax.legend()._ncols == 3


def test_the_font_sizes_of_a_legend_are_scaled():
    theme = mfk.Theme(legend={"fontsize": 8, "title_fontsize": 9, "handlelength": 1})
    assert theme.scaled(2).legend == {
        "fontsize": 16,
        "title_fontsize": 18,
        "handlelength": 1,
    }


def test_keys_of_bars_alone_are_squares_without_a_gap():
    fig, ax = make(mfk.Theme(square_keys=True, legend={"fontsize": 20}))
    ax.bar([1, 2], [1, 2], label="bars")
    ax.fill_between([1, 2], [1, 2], label="area")
    legend = ax.legend()
    fig.canvas.draw()
    # the height of a key is 0.7 of the font size, and the text is 0.8 behind it
    for key, left in zip(keys(legend), lefts(legend), strict=True):
        assert key.width == pytest.approx(14)
        assert key.height == pytest.approx(14)
        assert left - key.x1 == pytest.approx(16, abs=1)


@pytest.mark.parametrize("markerfirst", [True, False])
def test_the_key_of_a_bar_is_in_the_middle_of_that_of_a_line(markerfirst):
    look = {"fontsize": 20, "markerfirst": markerfirst}
    fig, ax = make(mfk.Theme(square_keys=True, legend=look))
    ax.plot([1, 2], label="line")
    ax.bar([1, 2], [1, 2], label="line")
    legend = ax.legend()
    fig.canvas.draw()
    # legend_handles are in the order of matplotlib: lines first
    line, bar = keys(legend)
    assert bar.width == pytest.approx(14)
    assert (bar.x0 + bar.x1) / 2 == pytest.approx((line.x0 + line.x1) / 2, abs=0.1)
    first, second = lefts(legend)
    assert first == pytest.approx(second)


def test_keys_are_those_of_matplotlib_by_default():
    fig, ax = make()
    ax.bar([1, 2], [1, 2], label="bars")
    legend = ax.legend(fontsize=20)
    fig.canvas.draw()
    assert keys(legend)[0].width == pytest.approx(40)
    assert isinstance(legend.legend_handles[0], Rectangle)


# --- boxes in a column -------------------------------------------------------


@pytest.mark.parametrize(
    ("centers", "heights", "expected"),
    [
        # apart already
        ([10, 50, 30], [10, 10, 10], [10, 50, 30]),
        # two at the same height move by half a box each, in their order
        ([50, 50], [10, 10], [45, 55]),
        # 40 and 44 have to be 10 apart around 42; 80 stays
        ([44, 80, 40], [10, 10, 10], [47, 80, 37]),
        # the third box touches the two that moved: all around their mean 50
        ([48, 48, 54], [10, 10, 10], [40, 50, 60]),
        # at the edges
        ([0, 100], [10, 10], [5, 95]),
        ([98, 99, 100], [10, 20, 10], [65, 80, 95]),
        # a high box and a low one: the lower edges 30 and 46 become 28 and 48
        ([40, 50], [20, 8], [38, 52]),
    ],
)
def test_boxes_move_apart_as_little_as_possible(centers, heights, expected):
    assert spread(centers, heights, 0, 100) == pytest.approx(expected)


def test_boxes_without_enough_room_reach_over_both_edges():
    assert spread([1, 2, 3], [50, 50, 50], 0, 100) == pytest.approx([0, 50, 100])


# --- labels of lines ---------------------------------------------------------


def lines(ends, layout="constrained", theme=None, **kwargs):
    fig, ax = make(theme, layout)
    for name, end in zip("abcdefgh", ends, strict=False):
        ax.plot([0, 1], [0, end], label=name)
    ax.set(xlim=(0, 1), ylim=(0, 10))
    return fig, ax, ax.line_label(**kwargs)


def middle(text):
    box = text.get_window_extent()
    return (box.y0 + box.y1) / 2


def at(ax, x, y):
    return ax.transData.transform((x, y))


@pytest.mark.parametrize("layout", [None, "constrained", "tight"])
def test_labels_stand_beside_the_ends_of_the_lines(layout):
    fig, ax, labels = lines([2, 8], layout, pad=6)
    fig.canvas.draw()
    for text, line, end in zip(labels.texts, ax.lines, [2, 8], strict=True):
        assert text.get_text() == line.get_label()
        assert text.get_color() == line.get_color()
        assert text.get_window_extent().x0 == pytest.approx(at(ax, 1, end)[0] + 6, 1e-3)
        assert middle(text) == pytest.approx(at(ax, 1, end)[1], abs=0.6)
    if layout:
        assert max(t.get_window_extent().x1 for t in labels.texts) <= 432
        assert ax.get_window_extent().x1 < 425


def test_labels_do_not_overlap_and_have_a_leader_if_far():
    fig, ax, labels = lines([5, 5.1, 5.2, 5.3, 1])
    fig.canvas.draw()
    boxes = [text.get_window_extent() for text in labels.texts[:4]]
    for lower, upper in itertools.pairwise(boxes):
        assert lower.y1 <= upper.y0 + 0.01
    # all have a leader, and room for it: 1.2 font sizes more
    left = ax.get_window_extent().x1 + 4 + 12
    for text, leader, end in zip(
        labels.texts, labels._leaders, [5, 5.1, 5.2, 5.3, 1], strict=True
    ):
        x, y = leader.get_data()
        assert (x[0], y[0]) == pytest.approx(at(ax, 1, end))
        assert (x[1], y[1]) == pytest.approx((left - 1.5, middle(text)), abs=0.6)
        assert text.get_window_extent().x0 == pytest.approx(left, abs=0.01)


def test_labels_beside_their_lines_have_no_leader():
    fig, ax, labels = lines([2, 8])
    fig.canvas.draw()
    assert not any(len(leader.get_xdata()) for leader in labels._leaders)
    # a line that ends in the middle is far from its label
    ax.lines[1].set_data([0, 0.5], [0, 4])
    fig.canvas.draw()
    assert labels._leaders[1].get_data()[0][0] == pytest.approx(at(ax, 0.5, 1)[0])

    fig, _ax, labels = lines([5, 5.1, 5.2, 5.3], leader=False)
    fig.canvas.draw()
    assert not any(len(leader.get_xdata()) for leader in labels._leaders)


def test_labels_follow_the_lines_and_the_view():
    fig, ax, labels = lines([2, 8])
    fig.canvas.draw()
    ax.lines[0].set_ydata([0, 5])
    ax.set_xlim(0, 0.5)
    fig.canvas.draw()
    # what is seen ends at half of the way
    assert middle(labels.texts[0]) == pytest.approx(at(ax, 0.5, 2.5)[1], abs=0.6)
    assert middle(labels.texts[1]) == pytest.approx(at(ax, 0.5, 4)[1], abs=0.6)


def test_only_lines_that_are_seen_have_a_label():
    fig, ax, labels = lines([2, 8, 20, 4])
    ax.lines[0].set_visible(False)
    ax.lines[3].set_data([0, 0.5, 1], [3, 6, np.nan])
    fig.canvas.draw()
    shown = [text.get_text() for text, _ in labels._arrange(None)]
    assert shown == ["b", "d"]
    assert middle(labels.texts[3]) == pytest.approx(at(ax, 0.5, 6)[1], abs=0.6)
    for line in ax.lines:
        line.set_visible(False)
    assert labels.get_tightbbox() is None
    fig.canvas.draw()


def test_labels_are_beside_the_ticks_of_an_axis_at_the_right():
    fig, ax, labels = lines([2, 8])
    twin = ax.twinx()
    (line,) = twin.plot([0, 1], [100000, 500000], label="twin")
    both = ax.line_label([line], ["Own"], color="red")
    labels.remove()
    fig.canvas.draw()
    assert both.texts[0].get_text() == "Own"
    assert both.texts[0].get_color() == "red"
    edge = twin.yaxis.get_tightbbox(fig._get_renderer()).x1
    assert edge > ax.get_window_extent().x1 + 20
    assert both.texts[0].get_window_extent().x0 == pytest.approx(edge + 4, abs=0.1)


def test_labels_leave_out_lines_without_a_name_and_the_list_of_lines():
    _fig, ax = make()
    ax.plot([1, 2], label="named")
    ax.axhline(1)
    labels = ax.line_label()
    assert [text.get_text() for text in labels.texts] == ["named"]
    assert len(ax.lines) == 2
    with pytest.raises(ValueError, match="1 labels for 2 lines"):
        ax.line_label(ax.lines, ["one"])


def test_the_font_size_of_the_labels_is_that_of_a_legend():
    with mpl.rc_context({"legend.fontsize": 7}):
        assert lines([1])[2].texts[0].get_fontsize() == 7
    theme = mfk.Theme(legend={"fontsize": 13})
    assert lines([1], theme=theme)[2].texts[0].get_fontsize() == 13
    assert lines([1], theme=theme, size=6)[2].texts[0].get_fontsize() == 6


def test_a_log_axis_and_a_line_with_nothing_to_draw():
    fig, ax, labels = lines([2, 8])
    ax.set(yscale="log", ylim=(1, 100))
    ax.plot([], [], label="empty")
    more = ax.line_label(ax.lines[2:])
    fig.canvas.draw()
    assert middle(labels.texts[0]) == pytest.approx(at(ax, 1, 2)[1], abs=0.6)
    assert more.get_tightbbox() is None


def test_a_saved_file_has_the_labels_at_their_places():
    fig, _ax, _labels = lines([5, 5.1, 5.2, 9])
    fig.canvas.draw()
    shown = np.asarray(fig.canvas.buffer_rgba())
    file = io.BytesIO()
    fig.savefig(file, dpi=72)
    file.seek(0)
    saved = plt.imread(file)
    np.testing.assert_allclose(saved * 255, shown, atol=1)
    copy = pickle.loads(pickle.dumps(fig))
    copy.canvas.draw()
    np.testing.assert_array_equal(np.asarray(copy.canvas.buffer_rgba()), shown)
