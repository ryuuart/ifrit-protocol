"""The kit's pieces that show values, and the strip that runs past: what a value comes to on the surface."""

import math

import pytest

from sigil import _native, kit
from sigil.elements import Element, Tree, box, rule
from sigil.signals import computed, signal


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
        reached.append(bar.bounds[2] + bar.transform.coefficients[4])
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
    assert lengths(0)[1] == lengths(-1)[1] == 0


def test_a_scrollbars_thumb_is_the_share_shown_and_runs_from_one_end_of_its_track_to_the_other():
    def thumb(orientation="vertical", **shown):
        tree = mounted(kit.scrollbar(orientation=orientation, **shown, **(
            {"height": 200} if orientation == "vertical" else {})))
        x, y, width, height = every(tree.root, "thumb")[0].bounds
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
    assert [tick.bounds[0] for tick in every(tree.root, "tick")] == pytest.approx([0, 50, 200], abs=1)
    for tick, name in zip(every(tree.root, "tick")[::2], every(tree.root, "eyebrow")):
        assert name.bounds[0] + name.bounds[2] / 2 == pytest.approx(tick.bounds[0] + 0.5, abs=1)


def test_a_timeline_marks_where_it_stands_across_its_rail_and_never_past_either_end():
    def now(at):
        mark, = every(mounted(kit.timeline([0, 1], at=at)).root, "now")
        return mark.bounds[0] + mark.bounds[2] / 2

    assert [now(at) for at in (-1, 0, 0.25, 2)] == pytest.approx([0, 0, 50, 200], abs=1)
    assert every(mounted(kit.timeline([0, 1])).root, "now") == []


def test_a_numeral_is_far_larger_than_what_is_said_of_it_and_a_minor_one_stands_between():
    def size(piece, name):
        return every(mounted(piece).root, name)[0].inherited["font_size"]

    whole = kit.numeral(12, "px", label="Label", caption="Caption")
    assert size(whole, "number") > 3 * size(kit.numeral(12, minor=True), "number") > 6 * size(whole, "caption")
    number, unit = every(mounted(whole).root, "number")
    assert unit.bounds[0] >= number.bounds[0] + number.bounds[2]


def test_a_table_keeps_every_column_to_one_edge_and_sets_the_row_that_is_spoken_of_in_the_accent():
    rows = [("one", 1, "12.50"), ("two", 1000, box(key="own", width=30, height=8))]
    tree = mounted(kit.table(rows, heads=("name", "count", "size"), marked=1))
    cells = every(tree.root, "cell")
    for column in range(3):
        edges = [cell.bounds[0] + (cell.bounds[2] if column else 0) for cell in cells[column::3]]
        assert edges == [edges[0]] * 3
    assert cells[2].bounds[0] + cells[2].bounds[2] == 200
    assert [cell.color for cell in cells[3::3]] == [kit.PALETTE.foreground, kit.PALETTE.warm]
    assert tree.bounds("own")[2:] == (30, 8)
    with pytest.raises(ValueError, match="cells"):
        kit.table([("one", 1), ("two",)])


def test_a_dials_hand_reaches_from_the_middle_of_its_round_the_way_the_angle_says():
    for angle, end in ((0, (72, 36)), ("90deg", (36, 72)), (-math.pi / 2, (36, 0))):
        tree = mounted(kit.dial(angle))
        hand, = every(tree.root, "hand")
        x, y, wide, high = hand.bounds
        placed = hand.transform
        at = placed.apply(wide, high / 2)
        assert (x + at[0], y + at[1]) == pytest.approx(end, abs=0.6)


def test_a_piece_given_a_signal_shows_what_it_would_if_it_were_given_the_value_it_has_now():
    """A body that runs once hands its pieces signals, and nothing makes the pieces again."""
    def pieces(share, words, place):
        return box(
            kit.meter(share, words, words), kit.gauge(share, words), kit.scrollbar(view=1, content=3, at=share),
            kit.timeline([(share, words), 0.5], at=share), kit.output({"Reading": words}), kit.legend([("red", words)]),
            kit.console([(words, "warn"), words]), kit.ticker("one", "two", scrolled=share),
            kit.numeral(words, words, caption=words), kit.table([(words, 1), ("two", words)], marked=place),
            kit.dial(share), kit.listing(words, marked="4"),
            kit.section(words, kit.figure(kit.well(words), index=words, label=words, code=words, caption=words), note=words,
                        code=words),
            kit.panel(eyebrow=words, title=words, note=words), kit.title_card(words, eyebrow=words, subtitle=words))

    share, place = signal(0.25), signal(0)
    tree = mounted(pieces(share, computed(lambda: f"{share():.0%}"), place), height=1600)
    tree.paint()
    for now, marked in ((0.45, 1), (0, 0), (1, 1)):
        share.set(now)
        place.set(marked)
        fresh = mounted(pieces(now, f"{now:.0%}", marked), height=1600)
        assert tree.paint().transcript() == fresh.paint().transcript()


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
                   kit.dial(1), kit.numeral(4, "px"), kit.table([("one", 1)], marked=0), kit.listing("one", marked="one"),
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
    assert [track.bounds[3] for track in every(tree.root, "track")] == [3, 3]
