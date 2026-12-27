"""The kit's pieces that show values, and the strip that runs past: what a value comes to on the surface."""

import math

import pytest

from sigil import _native, kit, scales, sketch
from sigil.color import rgba
from sigil.elements import Element, Tree, box, rule
from sigil.plot import line, rules
from sigil.signals import computed, signal
from sigil.testing import mount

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


def seen_in(element, width, height) -> list[tuple[int, ...]]:
    """The colours along the middle of an element painted by itself, one for each unit."""
    tree = Tree(width, height, stylesheet=kit.STYLESHEET)
    tree.render(element)
    drawn = _native.render_cpu(tree.paint(), width, height, 1.0, None, True)
    return [drawn.pixel(x, height // 2)[:3] for x in range(width)]


def test_several_shares_are_the_parts_of_one_bar_each_from_where_the_last_ended_and_never_past_the_track():
    def seen(*shares):
        row = seen_in(kit.meter(shares, bar=["#ff0000", "#00ff00"]), 201, 10)
        return row.count((255, 0, 0)), row.count((0, 255, 0))

    # A unit of the ground stands between two parts, and none beside one that has no length.
    assert [seen(0.5, 0.5), seen(0, 1), seen(0.75, 0.5), seen(1, 1)] == [(100, 100), (0, 201), (150, 50), (201, 0)]
    with pytest.raises(ValueError, match="'bar' is a fill for each of the 2 shares"):
        kit.meter((0.5, 0.25), bar=["#ff0000"])


def test_the_parts_of_a_bar_are_told_apart_with_no_fill_given_and_have_the_ground_between_them():
    row = seen_in(kit.meter((0.4, 0.3, 0.2)), 203, 10)
    runs = [pixel for place, pixel in enumerate(row) if place == 0 or pixel != row[place - 1]]
    look = [pixel_of(getattr(kit.PALETTE, name)) for name in ("warm", "background", "figure", "background", "sky", "background", "rule")]
    assert runs == look
    assert row.count(pixel_of(kit.PALETTE.background)) == 3


def test_a_meter_with_no_track_leaves_the_ground_where_its_bar_does_not_reach():
    for share in (0.5, (0.25, 0.25)):
        assert seen_in(kit.meter(share), 200, 4)[-1] == pixel_of(kit.PALETTE.rule)
        assert seen_in(kit.meter(share, track=False), 200, 4)[-1] == pixel_of(kit.PALETTE.background)


def test_a_meter_at_another_share_lays_nothing_out_again():
    tree = mounted(kit.meter(0.25, "Load"))
    arranged = tree.counts.arranged
    tree.render(kit.meter(0.5, "Load"))
    tree.lay_out()
    assert tree.counts.arranged == arranged


def pixel_of(color) -> tuple[int, ...]:
    return tuple(round(255 * part) for part in rgba(color)[:3])


def charted(*given, width=300, height=120, **stated) -> list[str]:
    """What a chart of 300 by 120 draws on the ground, a line for each mark."""
    tree = Tree(width, height, stylesheet=kit.STYLESHEET)
    tree.render(kit.chart(*given, **stated))
    return tree.paint().transcript().splitlines()[1:]


BARE = {"x_ticks": (), "y_ticks": ()}


def bars_of(drawn) -> list[tuple[float, ...]]:
    """The left, top, right and bottom of each bar a chart draws."""
    return [tuple(float(each) for each in line[len("fill rect ("):line.index(")")].split(", ")) for line in drawn
            if line.startswith("fill rect")]


def words_of(drawn) -> list[tuple[float, float]]:
    """Where each of the words a chart writes begins, and its top."""
    return [tuple(map(float, line.rsplit("(", 1)[1].rstrip(")").split(", "))) for line in drawn if line.startswith("glyphs")]


def test_a_chart_is_a_line_in_ink_cut_at_the_ends_of_its_field_and_in_the_accent_where_it_is_marked():
    ink, red = kit.PALETTE.foreground, kit.PALETTE.warm
    cut, line, _ = charted({10: 1, 20: 3}, **BARE)
    assert cut.startswith("layer clip rect (0, ") and ", 300, " in cut and line == f"  stroke path of 2 in (0, 0, 300, 120) {ink} width 2"
    assert charted({10: 1, 20: 3}, marked=True, **BARE)[1] == f"  stroke path of 2 in (0, 0, 300, 120) {red} width 2"


def test_a_level_line_and_the_rise_of_a_step_cover_whole_units():
    tree = Tree(301, 121, stylesheet=kit.STYLESHEET)
    tree.render(kit.chart([1, 2, 1.7, 1.7], curve="step-after", y=(0, 3), **BARE))
    drawn = _native.render_cpu(tree.paint(), 301, 121, 1.0, None, True)
    ink, ground = pixel_of(kit.PALETTE.foreground), pixel_of(kit.PALETTE.background)
    # Down across the first level and the last, and across the first rise.
    for line in ([drawn.pixel(50, y)[:3] for y in range(121)], [drawn.pixel(250, y)[:3] for y in range(121)],
                 [drawn.pixel(x, 60)[:3] for x in range(80, 120)]):
        assert (line.count(ink), line.count(ground)) == (2, len(line) - 2)


def test_a_chart_draws_the_series_that_is_spoken_of_over_the_others_and_each_in_a_colour_of_its_own():
    strokes = [line.split()[-3] for line in charted({"one": [1, 2], "two": [2, 1], "three": [2, 2]}, marked="one", names_at=0.5, **BARE)
               if line.startswith("  stroke")]
    assert strokes == [kit.PALETTE.sky, kit.PALETTE.cool, kit.PALETTE.warm]


def test_a_chart_marks_where_each_line_stands_now_with_an_upright_only_where_it_goes_on():
    red = kit.PALETTE.warm
    now, end = (charted([1, 3, 1], at=at, y=(1, 3), curve="step-after", **BARE)[3:] for at in (1, 2))
    # The field stands back by the half of a dot that would leave it.
    assert now == [f"fill rect (148, 0, 149, 120) {red}", f"fill path of 6 in (143.5, -4.5, 152.5, 4.5) {red}"]
    assert end == [f"fill path of 6 in (291.5, 115.5, 300.5, 124.5) {red}"]
    assert charted([1, None, 3], at=1, **BARE)[-1].startswith("fill rect")


def test_the_names_of_a_charts_series_stand_past_the_ends_of_their_lines_and_clear_of_one_another():
    def names(**stated):
        # The tail of what is drawn is a name for each, from the highest down.
        return words_of(charted({"one": [1, 3], "two": [1, 3], "three": [1, 1.1]}, **stated))[-3:]

    places = names()
    assert len({left for left, _ in places}) == 1
    tops = [top for _, top in places]
    assert all(after - before >= 12.5 for before, after in zip(tops, tops[1:]))
    # Beside its line a name stands over the place it is told, inside the field.
    assert names(names_at=0.5)[0] != places[0] and all(left < 200 for left, _ in names(names_at=0.5))


def test_the_names_at_the_ends_of_lines_that_end_together_at_the_foot_stay_above_the_words_of_the_axis():
    drawn = charted({"near": [1, 0, 0], "broad": [1, 0.5, 0]}, y=(0, 1), x_ticks=2, y_ticks=())
    *axis, higher, lower = words_of(drawn)
    assert lower[1] - higher[1] >= 12.5 and lower[1] + 12.5 <= min(top for _, top in axis)


def test_a_long_name_is_broken_into_lines_and_a_chart_too_narrow_for_its_words_still_draws_its_lines():
    for width in (50, 140, 160, 280):
        for name in ("A very long name for a series", "n" * 48):
            drawn = charted({name: [1, 2, 3], "b": [3, 2, 1]}, width=width)
            assert sum("stroke path of 3" in line for line in drawn) == 2, (width, name)
    # The names take no more than their share of the chart.
    assert float(drawn[-4].split("(")[-1].split(",")[0]) >= 0.5 * 280


def test_a_chart_of_bars_stands_each_on_the_line_from_zero_with_its_value_over_it_in_place_of_an_axis():
    drawn = charted({"a": 3, "b": 6}, kind="bar", marked="b")
    assert [line.split()[-1] for line in drawn if line.startswith("fill rect")] == [kit.PALETTE.foreground, kit.PALETTE.warm]
    (_, low, _, foot), (_, high, _, _) = bars_of(drawn)
    assert foot - high == pytest.approx(2 * (foot - low), abs=1)
    # Two names under them and two values over them, and one line that they stand on.
    assert [sum(line.startswith(kind) for line in drawn) for kind in ("glyphs", "stroke")] == [4, 1]
    # A value that is not there has neither a bar nor a number, and an axis asked for takes the place of the numbers.
    assert sum(line.startswith("glyphs") for line in charted({"a": 3, "b": None}, kind="bar")) == 3
    assert sum(line.startswith("stroke") for line in charted({"a": 3, "b": 6}, kind="bar", y_ticks=(0, 3, 6))) == 4


def test_bars_begin_and_end_with_the_line_they_stand_on_all_of_one_width_on_whole_units_and_the_least_can_be_seen():
    bars = bars_of(charted({name: value for name, value in zip("abcdefg", (300, 0.1, 40, 0, 77, 123, 5))}, kind="bar"))
    assert bars[0][0] == 0 and bars[-1][2] == 300
    assert len({right - left for left, _, right, _ in bars}) == 1 and all(edge == int(edge) for bar in bars for edge in bar)
    assert len({after[0] - before[2] for before, after in zip(bars, bars[1:])}) == 1
    heights = [foot - top for _, top, _, foot in bars]
    assert heights[1] == 1 and heights[3] == 0


def test_a_bar_below_zero_hangs_from_the_line_at_zero_with_its_value_past_its_end():
    drawn = charted({"a": -3, "b": 5}, kind="bar")
    (_, top, right, bottom), (_, _, _, foot) = bars_of(drawn)
    line, = (line for line in drawn if line.startswith("stroke"))
    assert top == foot == float(line.split(", ")[1]) - 0.5
    *names, value, _ = words_of(drawn)
    # Under the bar comes its value, and under that the names.
    assert value[1] >= bottom and value[0] < right and all(name[1] >= value[1] + 12.5 for name in names)
    across = charted([(-3, "a"), (5, "b")], kind="bar")
    *names, value, _ = words_of(across)
    assert names[0][0] < value[0] < bars_of(across)[0][0]


def test_bars_too_close_for_a_value_each_are_read_against_numbers_beside_them():
    few, many = (charted([1234.5 * place for place in range(count)], kind="bar", x_ticks=()) for count in (4, 20))
    assert len(words_of(few)) == 4 and len(words_of(many)) < 8
    # The line they stand on, and a hairline for each number.
    assert sum(line.startswith("stroke") for line in many) == len(words_of(many)) + 1
    assert bars_of(many)[-1][2] < min(left for left, _ in words_of(many))


def test_the_words_of_bars_have_the_room_they_need_inside_the_chart():
    inside = box(kit.chart([(1234567.5, "a"), (700000, "b")], kind="bar", width=260), width=300)
    for chart in (inside, box(kit.chart({f"channel {name} of the desk": 3 for name in "abcde"}, kind="bar", width=260), width=300)):
        tree = Tree(300, 150, stylesheet=kit.STYLESHEET, padding=(0, 20))
        tree.render(chart)
        drawn = _native.render_cpu(tree.paint(), 300, 150, 1.0, None, True)
        edges = {drawn.pixel(x, y)[:3] for x in (*range(20), *range(281, 300)) for y in range(150)}
        assert edges == {pixel_of(kit.PALETTE.background)}


def test_a_chart_of_bars_that_run_across_reads_from_the_first_down():
    heights = [top for _, top, _, _ in bars_of(charted([(3, "a"), (5, "b"), (1, "c")], kind="bar"))]
    assert heights == sorted(heights)


def test_a_series_that_is_read_once_is_drawn_as_a_list_of_it_is():
    values = [3, 5, 4, 7]
    assert charted(value for value in values) == charted(values)
    assert charted((value for value in values), kind="bar") == charted(values, kind="bar")
    assert charted({"one": iter(values), "two": [1, 2]}) == charted({"one": values, "two": [1, 2]})
    assert charted([1, 2], (line(each) for each in [[2, 1]])) == charted([1, 2], line([2, 1]))


def test_a_series_is_read_once_for_each_change_of_it():
    read, data = [], signal([1, 2])
    tree = Tree(300, 120, stylesheet=kit.STYLESHEET)
    tree.render(kit.chart(computed(lambda: lambda x, held=data(): read.append(x) or held[0] * x), x=(0, 1)))
    tree.paint()
    once = len(read)
    data.set([3, 2])
    tree.paint()
    assert len(read) == 2 * once


def test_one_datum_is_a_dot():
    assert charted([5], **BARE)[-1] == f"fill path of 6 in (145.5, 55.5, 154.5, 64.5) {kit.PALETTE.foreground}"


def test_a_layer_that_reaches_further_than_the_series_widens_the_chart_and_is_drawn_inside_it():
    drawn = charted([1, 2, 3], line([(0, 1), (6, 3)], stroke_width=1), **BARE)
    assert any("stroke path of 2 in (0, 0, 300, 120)" in line for line in drawn)


def test_a_chart_takes_classes_as_every_piece_does():
    for classes in (signal("mine"), ["mine"], "mine", {"mine": True}):
        tree = Tree(300, 120, stylesheet=[kit.STYLESHEET, rule(".chart.mine", color="#0000ff")])
        tree.render(kit.chart([1, 2], classes=classes, **BARE))
        assert "#0000ff" in tree.paint().transcript()


def test_the_numbers_of_a_chart_end_in_one_line_at_its_edge_and_take_the_room_they_are_told():
    def ends(**stated):
        tree = Tree(301, 120, stylesheet=kit.STYLESHEET)
        tree.render(kit.chart([1, 1000], y=scales.log((1, 1000)), x_ticks=(), y_ticks=(1, 10, 1000), **stated))
        drawn = _native.render_cpu(tree.paint(), 301, 120, 1.0, None, True)
        dark = [[x for x in range(301) if sum(drawn.pixel(x, y)[:3]) < 500 and x > 270] for y in (4, 80, 118)]
        return [max(row, default=None) for row in dark]

    figures = [end for end in ends() if end is not None]
    assert len(figures) >= 2 and max(figures) - min(figures) <= 2 and max(figures) >= 296
    field = [float(charted([1, 2], x_ticks=(), y_ticks=(1, most), y=(1, most), y_margin=40)[0].split(", ")[2]) for most in (2, 20000)]
    assert field == [260, 260]


def test_the_axis_of_a_chart_stands_clear_of_a_line_that_runs_along_its_foot():
    drawn = charted([0, 0, 1], y_ticks=(), y=(0, 1), x_ticks=2)
    axis = next(line for line in drawn if line.startswith("stroke path of 2"))
    foot = next(line for line in drawn if "stroke path of 3" in line)
    # The line reaches a unit under the foot, and the axis begins two under that.
    assert float(axis.split(", ")[1]) - float(foot.split(", ")[3].split(")")[0]) == 3.5


def test_a_charts_layers_are_drawn_over_the_series_and_under_the_marks_and_may_be_the_series():
    red, own = kit.PALETTE.warm, "#00ff00"
    drawn = charted(line([1, 2], stroke=own, stroke_width=1), rules(y=1.5, stroke="#0000ff"), at=0.5, **BARE)
    assert [each.split()[0] + " " + next(word for word in each.split() if word.startswith("#")) for each in drawn] == [
        f"stroke {own}", "stroke #0000ff", f"fill {red}", f"fill {red}"]


def test_a_chart_is_drawn_in_the_colours_of_the_field_it_stands_on():
    tree = Tree(300, 200, stylesheet=kit.STYLESHEET)
    tree.render(kit.well(kit.chart({"one": [1, 2], "two": [2, 1]}, marked="two", names_at=0.5, **BARE), dark=True, height=150))
    strokes = [line.split()[-3] for line in tree.paint().transcript().splitlines() if "stroke path" in line]
    assert strokes == [kit.DARK.foreground, kit.DARK.warm]


def test_the_axis_of_a_chart_is_ink_on_paper_and_a_grey_on_a_dark_field():
    def axis(stylesheet=kit.STYLESHEET, **stated):
        tree = Tree(300, 200, stylesheet=stylesheet)
        tree.render(kit.well(kit.chart([1, 2], y_ticks=()), height=150, **stated))
        return next(line.split()[-3] for line in tree.paint().transcript().splitlines() if "stroke path of 2" in line)

    assert axis() == kit.PALETTE.foreground
    assert axis(dark=True) == axis(kit.stylesheet(kit.DARK)) == kit.DARK.ash


def test_a_chart_goes_by_tens_where_its_scale_does_and_writes_a_tick_as_it_is_told():
    def numbers(**stated):
        return [int(line.split()[1]) for line in charted([1, 10, 1000], x_ticks=(), y=scales.log((1, 1000)), **stated)
                if line.startswith("glyphs")]

    assert numbers(y_ticks=(1, 100, 1000), y_tick_format=",") == [1, 3, 5]
    assert numbers(y_ticks={1: "one", 1000: "the most"}) == [3, 8]


def test_a_chart_refuses_a_kind_it_does_not_draw_and_a_name_that_none_of_its_series_or_bars_has():
    two = {"one": [1, 2], "two": [2, 1]}
    with pytest.raises(ValueError, match="'kind' is 'line' or 'bar'"):
        kit.chart([1, 2], kind="pie")
    with pytest.raises(ValueError, match="'marked' is told of 'three', which is not among 'one', 'two'"):
        kit.chart(two, marked="three")
    with pytest.raises(ValueError, match="'names_at' is told of 'three', which is not among 'one', 'two'"):
        kit.chart(two, names_at={"three": 1})
    with pytest.raises(ValueError, match="'marked' is told of 'c', which is not among 'a', 'b'"):
        kit.chart({"a": 1, "b": 2}, kind="bar", marked="c")
    with pytest.raises(ValueError, match="'marked' is True for the only series"):
        kit.chart([1, 2], marked="one")


def test_a_chart_refuses_bars_of_several_series_which_would_hide_one_another():
    with pytest.raises(ValueError, match="bars are of one series"):
        kit.chart({"p": {"a": 3, "b": 4}, "q": {"a": 5, "b": 1}}, kind="bar")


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


def test_a_timelines_marks_stand_at_their_shares_over_the_middle_of_their_names_and_at_either_end_over_its_edge():
    tree = mounted(kit.timeline([(0, "start"), 0.25, (0.5, "half"), (1, "a longer end")]))
    assert [tick.origin[0] for tick in every(tree.root, "tick")] == pytest.approx([0, 50, 100, 199], abs=1)
    first, half, last = (boxed(name) for name in every(tree.root, "eyebrow"))
    assert first[0] == pytest.approx(0, abs=0.5)
    assert half[0] + half[2] / 2 == pytest.approx(100, abs=1)
    assert last[0] + last[2] == pytest.approx(200, abs=0.5)


def test_a_timelines_name_leaves_the_edge_as_its_mark_leaves_the_end_of_the_rail():
    share = signal(0.0)
    tree = mounted(kit.timeline([(share, "start")]))
    assert every(tree.root, "eyebrow")[0].origin[0] == pytest.approx(0, abs=0.5)
    share.set(0.5)
    tree.lay_out()
    name = boxed(every(tree.root, "eyebrow")[0])
    assert name[0] + name[2] / 2 == pytest.approx(100, abs=1)


def picture(tree: Tree, width: int, height: int) -> list[list[tuple[int, ...]]]:
    """The colours of a tree's picture, row by row, over nothing."""
    shown = _native.render_cpu(tree.paint(), width, height, 1.0, None, True)
    return [[shown.pixel(x, y) for x in range(width)] for y in range(height)]


def test_a_strip_lays_every_mark_on_whole_units_with_one_between_and_fills_its_width():
    for count, width in ((163, 740), (29, 59), (3, 200)):
        row = picture(mounted(kit.strip(["#141410"] * count), width=width, height=26), width, 26)[13]
        assert len(set(row)) == 2  # the ink and the ground, and no mixture of them
        marks = "".join("x" if pixel == row[0] else " " for pixel in row).split()
        assert len(marks) == count
        assert max(map(len, marks)) - min(map(len, marks)) <= 1
        assert row.index(row[0]) == 0 and row[-1] != row[0] and row[-2] == row[0]


def test_a_strips_mark_is_as_high_as_its_share_and_in_its_own_colour():
    rows = picture(mounted(kit.strip([("#ff0000", 1), ("#0000ff", 0.5), ("#00ff00", 0)], height=20), width=30, height=20), 30, 20)
    assert [rows[y][5][:3] for y in (1, 18)] == [(255, 0, 0)] * 2
    assert rows[8][15] == rows[8][25] == rows[18][25] and rows[12][15][:3] == (0, 0, 255)
    assert kit.strip(["red"]) == kit.strip(["red"])


def edges(value, **given) -> tuple[int, int]:
    """The first and the last column of a picture that a numeral's strokes reach."""
    rows = picture(mounted(kit.numeral(value, **given), width=600), 600, 200)
    ground = rows[199][599]
    inked = [x for x in range(600) if any(row[x] != ground for row in rows)]
    return inked[0], inked[-1]


def test_a_numerals_strokes_start_at_the_edge_of_its_column_whichever_figure_it_opens_with():
    for value in ("1", "82", "13.5", "05.9", "7%"):
        assert edges(value)[0] <= 1
    value = signal("82")
    tree = mounted(kit.numeral(value))
    value.set("13.5")
    tree.lay_out()
    assert boxed(every(tree.root, "number")[0]) == boxed(every(mounted(kit.numeral("13.5")).root, "number")[0])


def test_a_numerals_unit_stands_as_far_from_a_1_as_from_an_8():
    def gap(value):
        tree = mounted(kit.numeral(value, "em"), width=600)
        _, unit = every(tree.root, "number")
        return unit.origin[0] - edges(value)[1]

    assert gap("1") == pytest.approx(gap("8"), abs=1.5)
    assert 4 < gap("1") < 12


def test_a_table_that_fills_stands_as_high_from_the_start_and_has_no_more_than_the_rows_it_is_given_beyond_that():
    def height(rows, **said):
        tree = mounted(kit.table(rows, heads=("name", "count"), **said))
        return every(tree.root, "table")[0].place.height

    full = height([("one", 1), ("two", 2), ("three", 3)])
    assert [height([("one", 1)] * count, min_rows=3) for count in range(5)] == pytest.approx([full, full, full, full, full + 27])
    rows = signal([])
    tree = mounted(kit.table(rows, heads=("name", "count"), min_rows=3))
    for count in (0, 2, 4):
        rows.set([("one", 1)] * count)
        tree.lay_out()
        assert every(tree.root, "table")[0].place.height == pytest.approx(height([("one", 1)] * count, min_rows=3))


def test_the_empty_rows_of_a_table_in_a_function_are_filled_as_its_signal_gains_rows():
    rows, headless = signal([]), signal([])

    def page():
        return box(kit.table(rows, heads=("a", "b"), min_rows=3, classes="headed"), kit.table(headless, min_rows=3, classes="headless"))

    with mount(page, size=(200, 200), target="cpu") as mounted_page:
        def shown(table):
            cells = [cell.text.text for cell in mounted_page.children(mounted_page.find(selector=f".{table}"))]
            return [cells[at:at + 2] for at in range(0, len(cells), 2)]

        empty = ["\N{NO-BREAK SPACE}"] * 2
        height = mounted_page.find(selector=".headed").bounds.height
        assert shown("headed") == [["a", "b"], empty, empty, empty]
        for given in ([("one", "1")], [("one", "1"), ("two", "2"), ("three", "3")], [("two", "2")]):
            rows.set(given)
            headless.set(given)
            mounted_page.advance()
            filled = [[*row] for row in given] + [empty] * (3 - len(given))
            assert shown("headed") == [["a", "b"], *filled]
            assert shown("headless") == filled
            assert mounted_page.find(selector=".headed").bounds.height == pytest.approx(height)
        rows.set([("one", "1")] * 4)
        mounted_page.advance()
        assert shown("headed") == [["a", "b"], *[["one", "1"]] * 4]


def test_a_timeline_marks_where_it_stands_across_its_rail_and_never_past_either_end():
    def now(at):
        mark, = every(mounted(kit.timeline([0, 1], at=at)).root, "now")
        return mark.origin[0] + mark.place.width / 2

    assert [now(at) for at in (-1, 0, 0.25, 2)] == pytest.approx([0, 0, 50, 200], abs=1)
    assert every(mounted(kit.timeline([0, 1])).root, "now") == []


def test_a_numeral_is_far_larger_than_what_is_said_of_it_and_a_minor_one_stands_between():
    def size(piece, name):
        return every(mounted(piece).root, name)[0].inherited["font_size"]

    whole = kit.numeral(12, "px", label="Label", caption="Caption")
    assert size(whole, "number") > 3 * size(kit.numeral(12, minor=True), "number") > 6 * size(whole, "caption")
    number, unit = every(mounted(whole).root, "number")
    assert unit.origin[0] >= number.origin[0] + number.place.width
    feet = [each.origin[1] + each.text.lines[0].baseline + each.padding[0] for each in (number, unit)]
    assert feet[0] == pytest.approx(feet[1], abs=1)


def test_what_stands_beside_a_figure_takes_the_room_it_leaves_and_ends_at_its_foot():
    for value in ("3", "34"):
        tree = mounted(kit.numeral(value, aside=kit.table([("one", 1), ("two", 2)]), caption="Caption"), width=360)
        (number,), (table,), (caption,) = (every(tree.root, name) for name in ("number", "table", "caption"))
        assert table.origin[0] > number.origin[0] + number.place.width
        assert table.origin[0] + table.place.width == pytest.approx(360)
        foot = number.origin[1] + number.text.lines[0].baseline + number.padding[0]
        last = every(tree.root, "cell")[-1]
        assert last.origin[1] + last.text.lines[0].baseline + last.padding[0] == pytest.approx(foot, abs=2)
        assert caption.origin[0] == 0 and caption.origin[1] > foot


def test_a_figure_of_more_than_four_characters_is_set_smaller_now_or_when_it_comes_to_be():
    def size(tree):
        return every(tree.root, "number")[0].inherited["font_size"]

    reading = signal("99.9")
    tree = mounted(kit.numeral(reading))
    large = size(tree)
    reading.set("100.1")
    tree.lay_out()
    assert large > size(tree) == size(mounted(kit.numeral("100.1"))) > size(mounted(kit.numeral("100.1", minor=True)))


def test_what_a_call_says_of_a_numerals_type_is_said_of_its_figure_and_the_rest_of_the_whole_piece():
    tree = mounted(kit.numeral("1234567", "px", label="Label", font_size=40, color="#00ff00", padding=10))
    (piece,), (number, unit), (label,) = (every(tree.root, name) for name in ("numeral", "number", "label"))
    assert (number.inherited["font_size"], number.color) == (40, "#00ff00")
    assert unit.color == "#00ff00" and label.color == kit.PALETTE.foreground
    assert label.origin == (10, 10) and piece.origin[0] == 0


def test_a_numeral_that_inherits_its_colour_starts_at_the_edge_of_its_column_as_one_in_the_accent_does():
    inheriting, own = kit.numeral("69", "%", color="currentcolor"), kit.numeral("69", "%")
    tree = mounted(box(inheriting, color="#00ff00"), own)
    figures = every(tree.root, "number")
    assert [each.color for each in figures] == ["#00ff00"] * 2 + [kit.PALETTE.warm] * 2
    assert figures[0].origin[0] == figures[2].origin[0] < 0


def test_the_type_of_a_table_and_of_a_meter_is_what_the_call_says():
    tree = mounted(kit.table([("one", 1)], font_size=20), kit.meter(0.5, "Load", "50%", font_size=20))
    assert [each.inherited["font_size"] for name in ("cell", "output") for each in every(tree.root, name)] == [20, 20, 20]


def test_a_value_below_zero_has_the_sign_of_a_figure_and_a_hyphen_between_words_stays_one():
    def said(piece, name):
        return str(every(mounted(piece).root, name)[-1].element.content)

    assert [said(kit.numeral(value), "number") for value in (-12, "-12°", "+3", "2020-12", "A-1", 4)] == [
        "\u221212", "\u221212°", "+3", "2020-12", "A-1", "4"]
    assert said(kit.table([("one -1", -0.5)]), "cell") == "\u22120.5"
    assert said(kit.output({"Offset": "x -3"}), "output") == "x \u22123"
    assert str(every(mounted(kit.table([("one -1", 1)])).root, "cell")[0].element.content) == "one -1"


def test_a_table_keeps_every_column_to_one_edge_and_sets_the_row_that_is_spoken_of_in_the_accent():
    rows = [("one", 1, "12.50"), ("two", 1000, box(key="own", width=30, height=8))]
    tree = mounted(kit.table(rows, heads=("name", "count", "size"), marked=1))
    cells = every(tree.root, "cell")
    for column in range(3):
        edges = [cell.origin[0] + (cell.place.width if column else 0) for cell in cells[column::3]]
        assert edges == [edges[0]] * 3
        # What is ranged right is the words and not their cells alone: a line of them ends where its cell does.
        for cell in cells[column:6:3] if column else ():
            assert cell.text.lines[0].left + cell.text.lines[0].width == pytest.approx(cell.place.width - 14, abs=0.6)
    assert [cell.border[0] for cell in cells] == [0] * 3 + [1] * 6
    assert cells[2].origin[0] + cells[2].place.width == 200
    assert [cell.color for cell in cells[3::3]] == [kit.PALETTE.foreground, kit.PALETTE.warm]
    assert tree.bounds("own")[2:] == (30, 8)
    with pytest.raises(ValueError, match="cells"):
        kit.table([("one", 1), ("two",)])
    for nowhere in (-1, 2):
        with pytest.raises(ValueError, match="'marked'"):
            kit.table(rows, marked=nowhere)


def test_a_table_ranges_the_columns_it_is_told_are_words_left_with_their_heads():
    tree = mounted(kit.table([("one", "at the foot", 1), ("two", "above", 2)], heads=("name", "where", "count"), left=(1,)))
    column = every(tree.root, "cell")[1::3]
    assert len({cell.origin[0] for cell in column}) == 1
    assert [cell.text.lines[0].left for cell in column] == [0, 0, 0]
    assert all(cell.text.lines[0].left > 0 for cell in every(tree.root, "cell")[2::3][:1])


def test_what_is_grey_in_the_row_that_is_spoken_of_is_in_the_accent_too():
    def said(name):
        return box("one", classes=name)

    tree = mounted(kit.table([("one", said("code")), ("two", said("caption"))], marked=0),
                   kit.table([("one", said("code")), ("two", said("caption"))], marked=1))
    assert [each.color for name in ("code", "caption") for each in every(tree.root, name)] == [
        kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.ash, kit.PALETTE.warm]


def test_a_tag_is_light_on_ink_before_its_name_in_a_table_as_over_a_figure():
    tree = mounted(kit.table([(kit.tag(1, "one"), 1)], marked=0), kit.figure(index=1, label="one"))
    in_a_row, over_a_figure = every(tree.root, "index")
    assert in_a_row.rules[-1].declared == over_a_figure.rules[-1].declared
    assert in_a_row.color == over_a_figure.color == kit.PALETTE.background
    (tag,) = every(tree.root, "tag")
    assert tag.children[1].origin[0] >= in_a_row.origin[0] + in_a_row.place.width
    # The words of the row stand on one line, and it is as high as one with no tag.
    plain = mounted(kit.table([("one", 1)]))
    assert every(tree.root, "cell")[0].place.height == every(plain.root, "cell")[0].place.height


def test_the_names_after_tags_start_within_a_unit_of_one_another_however_narrow_a_letter_is():
    tree = mounted(kit.table([(kit.tag(letter, "name"),) for letter in "aif7"]))
    begins = [tag.children[1].origin[0] for tag in every(tree.root, "tag")]
    assert max(begins) - min(begins) <= 1


def test_the_rows_of_a_list_that_comes_and_goes_are_followed_by_the_pieces_that_show_one():
    """A body runs once, so a log that grows is a signal of rows."""
    given, place = signal([("one", 1), ("two", 2)]), signal(1)

    def pieces(rows, marked):
        def said(row):
            return f"{row[0]} {row[1]}"

        def of(made):
            return computed(lambda: made(rows())) if callable(rows) else made(rows)

        lines = of(lambda rows: [(said(row), "warn") if row[1] == 2 else said(row) for row in rows])
        entries = of(lambda rows: [("red", *map(str, row)) for row in rows])
        return box(kit.table(rows, heads=("name", "count"), marked=marked), kit.table(rows), kit.console(lines, visible=3),
                   kit.legend(entries), width=300)

    def shown(rows, marked):
        return sketch(size=(300, 900))(lambda: box(pieces(rows, marked), stylesheet=kit.STYLESHEET))

    with mount(shown(given, place)) as page:
        for rows, marked in (([("one", 1), ("two", 2)], 1), ([("two", 2), ("one", 1), ("two", 2), ("three", 3)], 0), ([], None),
                             ([("four", 4)], 0), ([("four", 4), ("five", 2), ("four", 4)], 2)):
            given.set(rows)
            place.set(marked)
            page.advance(1)
            with mount(shown(rows, marked)) as fresh:
                assert page.image().to_png() == fresh.image().to_png()


# Each piece that follows a list of rows, made of a signal of words with a row for each.
LISTS = {
    "table": lambda names: kit.table(computed(lambda: names() and [(name, 1) for name in names()])),
    "legend": lambda names: kit.legend(computed(lambda: names() and [("red", name) for name in names()])),
    "console": lambda names: kit.console(computed(lambda: names() and [(name, "cue") for name in names()]))}


@pytest.mark.parametrize("made", LISTS.values(), ids=LISTS)
def test_of_two_equal_rows_the_one_that_is_taken_out_is_the_one_that_leaves(made):
    names = signal(["tick", "door", "tick", "last"])
    fading = rule(".cell, .entry, .cue", transition="opacity 1s linear", ending_style={"opacity": 0})

    def tops(things):
        return sorted({round(thing.bounds.y) for thing in things})

    with mount(lambda: box(made(names), stylesheet=[kit.STYLESHEET, fading])) as page:
        rows = page.find_all(selector=".cell, .entry, .cue")
        first = tops(rows)[0]
        names.set(["door", "tick", "last"])
        page.advance(seconds=0.5)
        assert len(tops(rows)) == 4 and tops(page.leaving()) == [first]


@pytest.mark.parametrize("made", LISTS.values(), ids=LISTS)
def test_a_piece_whose_list_has_not_come_yet_has_no_rows(made):
    names = signal(None)
    with mount(lambda: box(made(names), stylesheet=kit.STYLESHEET)) as page:
        assert page.words() == ""
        names.set(["door"])
        page.advance()
        assert "door" in page.words()
        names.set(None)
        page.advance()
        assert page.words() == ""


@pytest.mark.parametrize("made", [kit.table, kit.legend, kit.console])
def test_a_row_that_cannot_be_told_from_others_is_refused_by_name_with_what_to_list(made):
    rows = signal([("door", ["open"])])
    with pytest.raises(TypeError, match=r"\('door', \['open'\]\) cannot be hashed, so no row is known by it: list what names each"):
        with mount(lambda: box(made(rows), stylesheet=kit.STYLESHEET)):
            pass


def test_a_dials_ticks_are_in_the_colour_of_the_words_round_it_the_sixth_of_them_longer():
    def tick(tree, angle, inward):
        (round_, ), shown = every(tree.root, "round"), _native.render_cpu(tree.paint(), 200, 200, 1.0, None, True)
        x, y, across, _ = boxed(round_)
        reach = across / 2 - inward
        return shown.pixel(int(x + across / 2 + reach * math.cos(angle)), int(y + across / 2 + reach * math.sin(angle)))[:3]

    for dark in (False, True):
        tree = mounted(kit.well(kit.dial("45deg"), dark=dark, padding=20))
        ink, ground = ((244, 242, 237), (12, 12, 11)) if dark else ((20, 20, 16), (226, 222, 210))
        for angle, inward, there in ((0, 2, True), (0, 6, True), (math.tau / 12, 6, False), (math.tau / 48, 2, False)):
            seen = tick(tree, angle, inward)
            nearer = sum(abs(a - b) for a, b in zip(seen, ink)) < sum(abs(a - b) for a, b in zip(seen, ground))
            assert nearer == there, (dark, angle, inward, seen)


def test_a_dials_hand_reaches_from_the_middle_of_its_round_the_way_the_angle_says():
    for angle, end in ((0, (72, 36)), ("90deg", (36, 72)), (-math.pi / 2, (36, 0))):
        tree = mounted(kit.dial(angle))
        hand, = every(tree.root, "hand")
        x, y, wide, high = boxed(hand)
        placed = hand.transform
        at = placed.apply(wide, high / 2)
        assert (x + at[0], y + at[1]) == pytest.approx(end, abs=0.6)


def test_a_piece_given_a_signal_shows_what_it_would_if_it_were_given_the_value_it_has_now():
    """A body that runs once hands its pieces signals, and nothing makes the pieces again."""
    def read(value):
        return value() if callable(value) else value

    def pieces(share, words, place):
        return box(
            kit.meter(share, words, words), kit.gauge(share, words), kit.scrollbar(view=1, content=3, at=share),
            kit.timeline([(share, words), 0.5], at=share), kit.output({"Reading": words}), kit.legend([("red", words)]),
            kit.console([(words, "warn"), words]), kit.ticker("one", "two", scrolled=share),
            kit.numeral(words, words, caption=words), kit.table([(words, 1), ("two", words)], marked=place),
            kit.dial(share), kit.meter([share, 0.1]), kit.chart(computed(lambda: [1, 2, read(share)]), at=share, marked=True),
            kit.chart(computed(lambda: {read(words) or "none": [2, 1], "other": [1, read(share)]}), at=share), kit.listing(words, marked="4"),
            kit.section(words, kit.figure(kit.well(words), index=words, label=words, code=words, caption=words), note=words,
                        code=words),
            kit.panel(eyebrow=words, title=words, note=words), kit.title_card(words, eyebrow=words, subtitle=words),
            kit.stage(title=words, subtitle=words, footer=words, height=200))

    share, words, place = signal(0.25), signal("25%"), signal(0)
    tree = mounted(pieces(share, words, place), height=2400)
    tree.paint()
    for now, said, marked in ((0.45, "45%", 1), (0, "0% of all there is to be read", 0), (1, "A great deal more, by all that is known", 1),
                              (0.4, "", 1), (0.4, "4", 0)):
        share.set(now)
        words.set(said)
        place.set(marked)
        fresh = mounted(pieces(now, said, marked), height=2400)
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
                   kit.chart({"one": [1, 2], "two": [2, 1]}, marked="two", at=1), kit.chart({"a": 1}, kind="bar", marked="a"),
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
