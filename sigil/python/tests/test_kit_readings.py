"""The kit's pieces that show values, and the strip that runs past: what a value comes to on the surface."""

import pytest

from sigil import _native, kit
from sigil.elements import Element, Tree, box, rule

from conftest import boxed


def mounted(*pieces: Element, width: float = 200, height: float = 200) -> Tree:
    tree = Tree(width, height, stylesheet=kit.STYLESHEET)
    tree.render(pieces)
    tree.lay_out()
    return tree


def every(placed, name: str) -> list:
    found = [placed] if name in placed.element.classes else []
    return found + [inner for held in placed.children for inner in every(held, name)]


def test_a_meters_bar_reaches_its_share_of_the_track_and_never_past_either_end():
    reached = []
    for share in (-1, 0, 0.25, 1, 2):
        tree = mounted(kit.meter(share))
        bar, = every(tree.root, "bar")
        reached.append(bar.place.width + bar.transform.coefficients[4])
    assert reached == pytest.approx([0, 0, 50, 200, 200])


def test_a_meter_at_another_share_lays_nothing_out_again():
    tree = mounted(kit.meter(0.25, "Load"))
    arranged = tree.counts.arranged
    tree.render(kit.meter(0.5, "Load"))
    tree.lay_out()
    assert tree.counts.arranged == arranged


def test_a_gauges_bar_starts_where_its_track_does_and_is_its_share_as_long():
    def lengths(share, **angles):
        tree = mounted(kit.gauge(share, inner_radius=1.0, **angles))
        return [arc.outline.length() for arc in every(tree.root, "arc")]

    for angles in ({}, {"start": 0, "end": "90deg"}, {"start": "90deg", "end": "-90deg"}):
        track, bar = lengths(0.25, **angles)
        assert bar == pytest.approx(track / 4, rel=1e-3)
    assert len(lengths(0)) == 1


def test_a_scrollbars_thumb_is_the_share_shown_and_runs_from_one_end_of_its_track_to_the_other():
    def thumb(orientation="vertical", **shown):
        tree = mounted(kit.scrollbar(orientation=orientation, **shown, **(
            {"height": 200} if orientation == "vertical" else {})))
        x, y, width, height = boxed(every(tree.root, "thumb")[0])
        return (y, height) if orientation == "vertical" else (x, width)

    for orientation in ("vertical", "horizontal"):
        assert [thumb(orientation, view=1, content=4, at=at) for at in (-1, 0, 0.5, 1)] == [
            (0, 50), (0, 50), (75, 50), (150, 50)]
        # A thumb no shorter than can be seen still ends where the track does.
        assert thumb(orientation, view=1, content=1000, at=1) == (184, 16)
        assert thumb(orientation, view=4, content=1, at=0.5) == thumb(orientation, view=0, content=0) == (0, 200)
    with pytest.raises(ValueError, match="'orientation'"):
        kit.scrollbar(view=1, content=2, orientation="across")


def test_a_timelines_marks_stand_at_their_shares_with_each_name_centred_on_its_tick():
    tree = mounted(kit.timeline([(0, "start"), 0.25, (1, "a longer end")]))
    assert [tick.origin[0] for tick in every(tree.root, "tick")] == pytest.approx([0, 50, 200], abs=1)
    for tick, name in zip(every(tree.root, "tick")[::2], every(tree.root, "eyebrow")):
        assert name.origin[0] + name.place.width / 2 == pytest.approx(tick.origin[0] + 0.5, abs=1)


def test_a_legend_shows_a_colour_as_a_swatch_and_an_element_as_it_is():
    tree = mounted(kit.legend([("#ff0000", "hot"), (box(key="own", width=30, height=4), "line")]))
    swatch, = every(tree.root, "swatch")
    assert (swatch.own["background"], tree.bounds("own")[2:]) == ("#ff0000", (30, 4))


def test_a_console_shows_its_last_rows_each_in_the_colour_of_its_level():
    rows = ["one", ("two", "warn"), ("three", "own"), ("four", "")]
    tree = mounted(kit.console(rows, visible=3, levels={"warn": "#ff0000", "own": "#00ff00"}))
    console, = every(tree.root, "console")
    assert [(line.element.content, line.color) for line in console.children] == [
        ("two", "#ff0000"), ("three", "#00ff00"), ("four", kit.PALETTE.foreground)]
    assert [len(kit.console(rows, visible=count).children) for count in (0, 9, None)] == [0, 4, 4]


def painted(tree: Tree) -> list[int]:
    """Where white starts and stops along the first row of a tree's pixels."""
    drawn = _native.render_cpu(tree.paint(), int(tree.width), int(tree.height), 1.0, None, True)
    row = [drawn.pixel(x, 2)[0] > 127 for x in range(int(tree.width))]
    return [x for x in range(1, len(row)) if row[x] != row[x - 1]]


def test_a_ticker_repeats_what_it_holds_across_its_window_and_comes_round_after_its_own_width_and_gap():
    def edges(scrolled, count=1, **options):
        tree = Tree(100, 10, background="#000000", stylesheet=kit.STYLESHEET)
        tree.render(kit.ticker(*[box(width=20, height=10, background="#ffffff")] * count, scrolled=scrolled, **options))
        return painted(tree)

    assert edges(-5) == [5, 25, 35, 55, 65, 85, 95]
    assert edges(5) == edges(5 + 30) == edges(5 - 30) == [15, 25, 45, 55, 75, 85]
    assert edges(5, gap=20) == [15, 35, 55, 75, 95]
    assert edges(5, count=2) == edges(5)
    # What it holds may be wider than the window, and is not squeezed to it.
    assert edges(-5, count=6) == edges(-5)


def test_pieces_given_equal_values_are_equal_so_a_tree_states_nothing_again():
    def whole():
        return box(kit.meter(0.5, "Load"), kit.gauge(0.5, "50%"), kit.scrollbar(view=1, content=3, at=0.5),
                   kit.timeline([(0, "start"), 0.5]), kit.legend([("red", "hot")]),
                   kit.console([("one", "own")], levels={"own": "red"}), kit.ticker("one", scrolled=4),
                   kit.instrument(kit.thumbnail("body", size=(40, 20), width=20), "one"))

    assert whole() == whole()
    tree = mounted(whole())
    stated = tree.counts.stated
    tree.render(whole())
    assert tree.counts.stated == stated


def test_a_rule_restyles_a_part_of_a_piece_and_a_keyword_one_bar():
    tree = Tree(200, 200, stylesheet=[kit.STYLESHEET, rule(".bar", background="#00ff00"), rule(".track", height=3)])
    tree.render([kit.meter(0.5), kit.meter(0.5, bar="#ff0000")])
    tree.lay_out()
    assert [bar.own["background"] for bar in every(tree.root, "bar")] == ["#00ff00", "#ff0000"]
    assert [track.place.height for track in every(tree.root, "track")] == [3, 3]
