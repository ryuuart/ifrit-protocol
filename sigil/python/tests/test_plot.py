"""A plot: where its layers draw, what its scales are found to be, the room its axes take, and when it is painted anew."""

import datetime
import math
import re
from pathlib import Path

import pytest

import sigil
from sigil import Graphics, Path as Outline, render_cpu, scales, shapes
from sigil.elements import Tree, box, rule, var
from sigil.plot import area, axis, bars, dimension, dots, label, layers, line, paint, path, plot, rules
from sigil.signals import computed, signal


def test_nothing_of_the_package_stands_on_the_plot_but_the_kits_chart():
    package = Path(sigil.__file__).parent
    named = re.compile(r"^\s*(from|import) sigil\.plot\b|^\s*from sigil import .*\bplot\b", re.MULTILINE)
    standing = {file.relative_to(package).as_posix() for file in package.rglob("*.py") if named.search(file.read_text(encoding="utf-8"))}
    assert {name for name in standing if not name.startswith("plot/")} == {"kit/chart.py"}


def fields(*layers, width=400, height=200, **stated):
    """The field a plot gives its layers, painted in a tree."""
    seen = []
    tree = Tree(width, height, font_size=10)
    tree.render(plot(*layers, lambda graphics, field: seen.append(field), flex_grow=1, **stated))
    tree.paint()
    return seen[-1]


def test_a_scale_left_out_is_found_from_everything_the_layers_hold():
    moment = datetime.datetime
    cases = [
        ([line([3, 5, 4])], scales.linear((0, 2)), scales.linear((3, 5))),
        ([area([3, 5, 4])], scales.linear((0, 2)), scales.linear((0, 5))),
        ([bars({"a": 3, "b": -4})], scales.band("ab"), scales.linear((-4, 3))),
        ([bars({2001: 3, 2002: 4})], scales.band((2001, 2002)), scales.linear((0, 4))),
        ([bars([(3, "a"), (4, "b")])], scales.linear((0, 4)), scales.band("ab")),
        ([line([(moment(2026, 1, 1), 1), (moment(2026, 1, 3), None), (moment(2026, 1, 5), 2)])],
         scales.time((moment(2026, 1, 1), moment(2026, 1, 5))), scales.linear((1, 2))),
        ([line([1, 2]), rules(y=[7, 9]), axis("x", ticks=[0, 4])], scales.linear((0, 4)), scales.linear((1, 9))),
        ([line(lambda x: x * x)], scales.linear((0, 1)), scales.linear((0, 1))),
        ([], scales.linear((0, 1)), scales.linear((0, 1))),
    ]
    for layers, x, y in cases:
        field = fields(*layers)
        assert field.x.replace(range=(0, 1)) == x
        assert field.y.replace(range=(0, 1)) == y


def test_a_domain_alone_is_the_scale_that_reads_it():
    day = datetime.date(2026, 1, 1), datetime.date(2026, 2, 1)
    cases = [((0, 100), scales.Linear), (day, scales.Time), (["a", "b"], scales.Band), ([1, 2, 3], scales.Band),
             (scales.log((1, 10)), scales.Log)]
    assert [type(fields(x=x).x) for x, _ in cases] == [kind for _, kind in cases]
    with pytest.raises(TypeError, match="'x' takes a scale or a domain"):
        plot(x="abc")


def test_a_plot_with_no_axes_is_all_field_and_axes_take_the_room_their_words_need():
    bare = fields(line([0, 1]))
    assert (bare.left, bare.top, bare.right, bare.bottom) == (0, 0, 400, 200)
    assert bare.at(0, 1) == (0, 0) and bare.at(1, 0) == (400, 200)

    short, long = (fields(axis("y"), y=(0, most)) for most in (1, 1_000_000))
    assert 0 < short.left < long.left and short.right == 400
    stated = fields(axis("y", margin=60), y=(0, 1))
    assert stated.left == 60
    right = fields(axis("y", anchor="right"), y=(0, 1))
    assert right.left == 0 and right.right < 400
    named = fields(axis("x", label="seconds"))
    assert named.bottom < fields(axis("x")).bottom


def test_a_plot_shrinks_with_the_box_it_fills():
    seen = []

    def field(width, height, **stated):
        tree = Tree(400, 400, font_size=10)
        tree.render(box(plot(line([0, 1]), lambda graphics, field: seen.append(field), **stated),
                        width=width, height=height, padding=10, align_self="start"))
        tree.paint()
        return seen[-1].right, seen[-1].bottom

    assert field(200, 100, flex_grow=1) == (180, 80)
    assert field(200, 100) == (180, 80)
    assert field(100, 200, flex_grow=1) == (80, 180)
    # With nothing to fill or to fit it has a size of its own, and one it is told is kept.
    assert field(200, "auto") == (180, 150)
    assert field(200, 100, min_height=120) == (180, 120)


def test_an_axis_has_as_many_ticks_as_its_words_stand_clear_of_one_another_or_those_it_is_told():
    def shown(width, **stated):
        seen = []

        class Pen(Graphics):
            def text(self, content, *place, **options):
                seen.append(content.text)

        paint(Pen(width, 100), axis("x", **stated), x=scales.band(["Staghorn", "Boston fern", "Holly", "Royal"]))
        return seen

    assert shown(400) == ["Staghorn", "Boston fern", "Holly", "Royal"]
    assert shown(200) == ["Staghorn", "Holly"]
    assert len(shown(200, ticks=4)) == 4
    assert shown(200, ticks=["Royal"]) == ["Royal"]


def test_records_are_read_by_a_key_an_attribute_a_place_or_a_function_and_an_array_by_its_rows():
    numpy = pytest.importorskip("numpy")
    points = [(1, 10), (2, 30)]
    records = [{"at": x, "value": y} for x, y in points]
    moments = [datetime.timedelta(days=x, seconds=y) for x, y in points]
    expected = line(points)
    assert line(records, x="at", y="value") == expected
    assert line(moments, x="days", y="seconds") == expected
    assert line([(y, x) for x, y in points], x=1, y=0) == expected
    assert line(records, x=lambda each: each["at"], y=lambda each: each["value"]) == expected
    assert line(numpy.array(points)) == expected
    assert line(dict(points)) == expected
    assert line(numpy.array([4.0, 5.0])) == line([4, 5]) == line([(0, 4), (1, 5)])


def test_a_line_has_a_gap_where_a_value_is_missing_or_has_no_place():
    def runs(*values, **stated):
        seen = []

        class Pen(Graphics):
            def path(self, path):
                seen.append(path.to_svg())

        paint(Pen(100, 100), line(values), **stated)
        return seen[0].count("M")

    assert runs(1, 2, 3) == 1
    assert runs(1, 2, None, 3, 4) == runs(1, 2, float("nan"), 3, 4) == 2
    assert runs(1, 10, 0, 10, 100, y=scales.log((1, 100))) == 2


def rectangles(layer, **stated):
    """Where the bars of a layer are drawn in a plot 100 by 100."""
    seen = []

    class Pen(Graphics):
        def rect(self, x, y, width, height, corner_radius=0.0):
            seen.append(pytest.approx((x, y, width, height)))

    paint(Pen(100, 100), layer, **stated)
    return seen


def test_bars_reach_from_their_base_to_their_value_up_across_or_stacked():
    names = scales.band("ab", padding=0)
    assert rectangles(bars({"a": 1, "b": -1}), x=names, y=(-1, 1)) == [(0, 0, 50, 50), (50, 50, 50, 50)]
    assert rectangles(bars([(2, "a"), (4, "b")]), x=(0, 4), y=names) == [(0, 50, 50, 50), (0, 0, 100, 50)]
    stacked = bars([("a", 1, 3)], base=lambda record: record[2], y=lambda record: record[1] + record[2])
    assert rectangles(stacked, x=scales.band("a", padding=0), y=(0, 4)) == [(0, 0, 100, 25)]
    # A domain that leaves 0 out cuts a bar's foot off at its end, and one with no 0 to start from starts there.
    assert rectangles(bars({"a": 30}), x=scales.band("a", padding=0), y=(20, 40)) == [(0, 50, 100, 50)]
    assert rectangles(bars({"a": 10}), x=scales.band("a", padding=0), y=scales.log((1, 100))) == [(0, 50, 100, 50)]
    assert rectangles(bars([(2, 1)], width=10), x=(0, 4), y=(0, 1)) == [(45, 0, 10, 100)]


def test_a_smooth_line_between_two_places_stays_between_their_heights():
    seen = []

    class Pen(Graphics):
        def path(self, path):
            seen.append(path.bounds())

    paint(Pen(100, 100), line([0, 0, 1, 1, 0.2], curve="monotone-x"), x=(0, 4), y=(0, 1))
    assert seen[0] == pytest.approx((0, 0, 100, 100), abs=1e-3)
    with pytest.raises(ValueError, match="'cubic' is not a curve"):
        line([1, 2], curve="cubic")


def test_a_plot_made_again_from_the_same_data_is_equal_and_is_not_painted_again():
    def made():
        return plot(axis("x"), axis("y", grid=True), area([1, 2]), line(abs, stroke="#ff0000"), bars({0: 3}),
                    dots([1, 2], radius=lambda value: value), rules(y=1), label("here", 1, 1, font_size=20), x=(0, 1))

    assert made() == made()
    assert made() != plot(line([1, 2]))
    tree = Tree(300, 200)
    tree.render(made())
    first = tree.paint()
    tree.render(made())
    assert tree.paint() is first


def test_a_plot_with_a_function_for_a_layer_is_painted_every_time():
    calls = []
    layer = lambda graphics, field: calls.append(field)
    tree = Tree(300, 200)
    for _ in range(3):
        tree.render(box(plot(layer)))
        tree.paint()
    assert len(calls) == 3


def test_a_plot_is_as_large_as_a_picture_with_no_size_unless_it_is_told_and_a_rule_styles_it():
    tree = Tree(500, 400, stylesheet=[rule(".plot", height=90), rule(".wide", width=450)], align_items="flex-start")
    tree.render([plot(), plot(classes="wide"), plot(width=20, height=30)])
    tree.lay_out()
    assert [placed.place[2:4] for placed in tree.root.children] == [(300, 90), (450, 90), (20, 30)]


def test_what_is_no_layer_is_refused_and_lists_of_them_are_opened():
    with pytest.raises(TypeError, match="a plot's layer is one of"):
        plot("words")
    assert plot([line([1, 2]), None], (rules(y=each) for each in (1, 2))) == plot(line([1, 2]), rules(y=1), rules(y=2))
    with pytest.raises(ValueError, match="an axis of x stands at the bottom or the top"):
        axis("x", anchor="left")


def test_clip_cuts_the_data_to_the_field_and_not_the_axes():
    def pixel(x, y, **stated):
        tree = Tree(100, 100, font_size=8)
        tree.render(plot(line([(0, 5), (1, 5)], stroke="#ff0000", stroke_width=6), axis("y", margin=20), y=(0, 4),
                         padding=(40, 0, 0, 0), width=100, height=100, **stated))
        image = render_cpu(tree.paint(), 100, 100)
        return image.rgba8()[(y * image.width + x) * 4]

    assert pixel(60, 26) == 255
    assert pixel(60, 26, clip=True) == 0


def test_dots_take_a_symbol_and_every_layer_draws_on_a_graphics_with_no_tree():
    graphics = Graphics(200, 100)
    paint(graphics, axis("x"), axis("y"), dots([1, 2, 3], symbol=shapes.star(5), radius=6),
          area(abs, base=lambda x: -x, curve="step"), line([1, None, 2], curve="step-after"),
          label("words", 1, 2, font_weight=700), within=(10, 10, 180, 80))
    left, top, width, height = graphics.finish().ink_bounds()
    # What a picture answers of its ink is a little more than the ink.
    assert 0 <= left < 40 and 170 < left + width < 210 and 0 <= top < 40 and 70 < top + height < 110


def test_a_datum_that_is_no_finite_number_leaves_a_gap_and_does_not_stretch_the_plot():
    def places(*layers):
        seen = []
        paint(Graphics(100, 60), *layers, lambda graphics, field: seen.append((field.y.domain, field.x.domain)))
        return seen

    assert places(line([1, math.inf, 3])) == places(line([1, None, 3]))
    assert places(dots([1, -math.inf, 3])) == places(dots([1, None, 3]))
    shown = [dots([(0, 1, 2), (1, 2, radius), (2, 3, 2)], radius=lambda record: record[2]) for radius in
             (math.nan, None, 2)]
    assert shown[0] == shown[1] != shown[2]


def test_what_no_mark_can_be_drawn_by_is_refused_by_name():
    for make in (lambda **stated: line([1, 2], **stated), lambda **stated: dots([1, 2], **stated),
                 lambda **stated: rules(y=1, **stated)):
        for width in (-1, math.nan):
            with pytest.raises(ValueError, match="'stroke_width'"):
                make(stroke_width=width)
    for name in ("width", "corner_radius"):
        with pytest.raises(ValueError, match=f"'{name}'"):
            bars([1, 2], **{name: -5})
    for radius in (-1, math.nan, lambda record: -1):
        with pytest.raises(ValueError, match="'radius'"):
            dots([1, 2], radius=radius)
    for make in (line, area):
        with pytest.raises(ValueError, match="'samples' is at least 1"):
            make(math.sin, samples=0)
        with pytest.raises(TypeError, match="'samples' takes a whole number"):
            make(math.sin, samples=2.5)


class Grounds(Graphics):
    """A pen that keeps the rectangles drawn on it, and the words with the middle of each."""

    def __init__(self, *size):
        super().__init__(*size)
        self.grounds, self.words = [], []

    def rect(self, x, y, width, height, corner_radius=0.0):
        self.grounds.append((x, y, width, height))
        super().rect(x, y, width, height, corner_radius)

    def text(self, content, x, y, **options):
        self.words.append((content.text, x + content.width / 2, y + content.height / 2))
        super().text(content, x, y, **options)


def test_a_labels_ground_is_the_room_round_its_words_and_is_placed_as_the_words_are():
    def drawn(**stated):
        pen = Grounds(200, 100)
        paint(pen, label("1.25", 1, 0.5, background="#101014", **stated), x=(0, 1), y=(0, 1))
        return pen.grounds[0], pen.words[0]

    (left, top, wide, high), (_, across, down) = drawn(text_align="right", offset=(-6, 0), padding=(0, 4))
    assert (left + wide, top + high / 2) == pytest.approx((194, 50))
    assert (across, down) == pytest.approx((left + wide / 2, 50))
    bare = drawn(text_align="right")[0]
    assert (wide, high) == pytest.approx((bare[2] + 8, bare[3]))
    # Each side has its own, in CSS's order, and the baseline is where it was.
    (left, top, wide, high), (_, across, down) = drawn(text_align="left", text_baseline="alphabetic",
                                                       padding=(1, 2, 3, 4))
    plain = drawn(text_align="left", text_baseline="alphabetic")
    assert (left, top) == pytest.approx((200, plain[0][1] - 1)) and down == pytest.approx(plain[1][2])
    assert (wide, high) == pytest.approx((bare[2] + 6, bare[3] + 4)) and across == pytest.approx(plain[1][1] + 4)
    assert (label("a", 0, 0, padding="1px 2px") == label("a", 0, 0, padding=(1, 2))
            == label("a", 0, 0, padding=(1, 2, 1)) != label("a", 0, 0, padding=2))
    # Without one nothing is drawn but the words.
    pen = Grounds(200, 100)
    paint(pen, label("1.25", 0, 0, padding=9), axis("x"))
    assert pen.grounds == []
    for padding, words in ((-1, "'padding' takes a length of 0 or more"), ((1,) * 5, "'padding' takes one length"),
                           ("1em", "'padding'")):
        with pytest.raises(ValueError, match=words):
            label("a", 0, 0, padding=padding)


def test_an_axis_stood_over_the_data_knocks_its_numbers_out_of_the_lines_they_name():
    values = (0.75, 1, 1.25)

    def layers(**stated):
        return (rules(y=values, stroke="#ff0000"),
                axis("y", at=1, ticks=values, tick_format=".2f", tick_size=0, tick_padding=6, line=False, **stated))

    pen = Grounds(200, 100)
    paint(pen, *layers(background="#101014", padding=(0, 4)), x=(0, 1), y=(0.5, 1.5))
    assert [words for words, _, _ in pen.words] == ["0.75", "1.00", "1.25"]
    assert [across for _, across, _ in pen.words] == pytest.approx([x + wide / 2 for x, _, wide, _ in pen.grounds])
    assert [x + wide for x, _, wide, _ in pen.grounds] == pytest.approx([194] * 3, abs=1)
    assert [y + high / 2 for _, y, _, high in pen.grounds] == pytest.approx([75, 50, 25])

    def red(**stated):
        """How many pixels of the line along the middle show the rule, before the ground, in it and after."""
        pen = Graphics(200, 100)
        paint(pen, *layers(**stated), x=(0, 1), y=(0.5, 1.5))
        image = render_cpu(pen.finish(), 200, 100)
        return [image.pixel(x, 50)[:3] == (255, 0, 0) for x in range(200)]

    left, _, wide, _ = pen.grounds[1]
    shown = red(background="#101014", padding=(0, 4), color="#101014")
    assert not any(shown[math.ceil(left):math.floor(left + wide)])
    assert all(shown[:math.floor(left)]) and all(shown[math.ceil(left + wide):])
    assert any(red()[math.ceil(left):math.floor(left + wide)])
    # The room round the words is room the axis takes beside the field.
    assert fields(axis("y", padding=(0, 6)), y=(0, 1)).left == pytest.approx(fields(axis("y"), y=(0, 1)).left + 12)


def test_an_axis_that_is_flush_keeps_its_words_inside_its_ends_and_asks_no_room_past_them():
    def places(**stated):
        placed = []

        class Pen(Graphics):
            def text(self, content, left, top, **options):
                placed.append((left, left + content.width))

        paint(Pen(200, 100), axis("x", ticks=[0, 500, 1000], **stated), x=(0, 1000))
        return placed

    over, inside = places(), places(flush=True)
    assert fields(axis("x"), x=(0, 1000)).left > 0 == fields(axis("x", flush=True), x=(0, 1000)).left
    assert inside[0][0] == pytest.approx(0, abs=1) and inside[-1][1] == pytest.approx(200, abs=1)
    middle = [sum(place) / 2 for place in (inside[1], over[1])]
    assert middle[0] == pytest.approx(100, abs=1)


def test_a_colour_that_is_a_variable_has_its_value_where_the_plot_stands_and_a_kept_one_follows_it():
    tree = Tree(100, 40)
    seen = []
    for stated in ({"accent": "#ff0000"}, {"accent": "#0000ff"}, {}):
        tree.render(box(plot(line([1, 1], stroke=var("accent", "#00ff00"), stroke_width=10), y=(0, 2), height=40),
                        variables=stated))
        seen.append(render_cpu(tree.paint(), 100, 40).pixel(50, 20)[:3])
    assert seen == [(255, 0, 0), (0, 0, 255), (0, 255, 0)]


def test_a_line_says_where_it_stands_on_the_curve_that_is_drawn_and_nowhere_it_is_not():
    def heights(layer, *across):
        field = fields(layer, x=(0, 2), y=(0, 2), width=200, height=200)
        return [None if place is None else round(field.y.invert(place[1]), 2) for place in (layer.over(field.x).place(field, x) for x in across)]

    assert heights(line([0, 1, 2]), 0, 0.5, 2, 3) == [0, 0.5, 2, None]
    assert heights(line([0, 1, 2], curve="step-after"), 0.5, 1, 1.5) == [0, 1, 1]
    assert heights(line([0, None, 2, 2]), 1) == [None]
    assert heights(line(lambda x: x * x / 2), 1) == [0.5]
    assert heights(dots([1, 1]), 1) == [None]


def test_a_plot_given_signals_shows_what_it_would_if_it_were_given_the_values_they_have_now():
    data, top = signal([1, 2]), signal(2)
    tree = Tree(300, 200)
    tree.render(plot(axis("y"), computed(lambda: [line(data()), rules(y=top())]), x=(0, 2), y=computed(lambda: (0, top()))))
    tree.paint()
    data.set([1, 3, 2])
    top.set(3)
    fresh = Tree(300, 200)
    fresh.render(plot(axis("y"), [line([1, 3, 2]), rules(y=3)], x=(0, 2), y=(0, 3)))
    assert tree.paint().transcript() == fresh.paint().transcript()


def test_a_mark_that_is_crisp_has_its_level_and_upright_edges_on_whole_units():
    class Pen(Graphics):
        def rect(self, left, top, width, height, *radii):
            drawn.append((left, top, width, height))

        def path(self, path, *more):
            drawn.append(path.bounds())

    def seen(*layers, **stated):
        drawn.clear()
        paint(Pen(100, 100), *layers, **stated)
        return [*drawn]

    drawn = []
    heights = {"a": 1.23, "b": 0.001, "c": 0, "d": 2}
    crisp, plain = (seen(bars(heights, shape_rendering=name), y=(0, 2)) for name in ("crisp-edges", "auto"))
    assert all(edge == int(edge) for bar in crisp for edge in bar) and not all(edge == int(edge) for bar in plain for edge in bar)
    assert len({width for _, _, width, _ in crisp}) == 1 and [height for *_, height in crisp] == [62, 1, 0, 100]
    # A line two units wide has its middle between two of them, and one of one unit in the middle of one.
    for width, share in ((2, 0.0), (1, 0.5)):
        (_, top, _, high), = seen(line([1.234, 1.234], stroke_width=width, shape_rendering="crisp-edges"), y=(0, 2))
        assert top % 1 == share and high == 0
    # What slopes is where its data puts it.
    sloped = [seen(line([0.123, 1.234, 0.5], shape_rendering=name), y=(0, 2)) for name in ("crisp-edges", "auto")]
    assert sloped[0] == sloped[1]
    with pytest.raises(ValueError, match="'shape_rendering' is 'auto' or 'crisp-edges'"):
        line([1, 2], shape_rendering="crisp")


def test_an_axis_stands_off_the_plot_by_its_offset_and_ranges_its_words_at_the_side_it_is_told():
    assert fields(axis("x"), x=(0, 1)).bottom - fields(axis("x", offset=7), x=(0, 1)).bottom == 7

    def ends(**stated):
        placed = []

        class Pen(Graphics):
            def text(self, content, left, top, **options):
                placed.append((round(left, 2), round(left + content.width, 2)))

        paint(Pen(200, 100), axis("y", anchor="right", ticks=(1, 10_000), **stated), y=(0, 10_000))
        return [[place[end] for place in placed] for end in (0, 1)]

    lefts, _ = ends()
    _, rights = ends(text_align="right")
    assert len(set(lefts)) == 1 and len(set(rights)) == 1 and rights[0] == pytest.approx(200, abs=1)
    with pytest.raises(ValueError, match="'text_align' is 'left' or 'right' for an axis of y"):
        axis("x", text_align="right")


def test_words_that_ask_for_more_than_there_is_leave_the_data_a_share_of_the_plot():
    field = fields(axis("y", tick_format="a good many words of {}"), y=(0, 1), width=60)
    assert field.right - field.left == pytest.approx(0.2 * 60, abs=1)


def drawn(*layers, width=100, height=100, **stated):
    """A plot in red on black, as a function that answers how red a place of it is."""
    graphics = Graphics(width, height)
    graphics.clear("black")
    graphics.fill("#ff0000")
    paint(graphics, *layers, **stated)
    image = render_cpu(graphics.finish(), width, height)
    pixels = image.rgba8()
    return lambda x, y: pixels[(y * width + x) * 4]


def test_a_view_box_gives_a_plot_units_as_long_down_as_across_in_the_middle_of_the_room_there_is():
    field = fields(view_box=(-10, 0, 40, 40))
    assert (field.left, field.top, field.right, field.bottom) == (100, 0, 300, 200)
    # y runs down, as in a drawing.
    assert field.at(-10, 0) == (100, 0) and field.at(30, 40) == (300, 200) and field.at(0, 10) == (150, 50)
    # Where words are beside it there is less room, and it is as even as before.
    field = fields(axis("y"), view_box=(-10, 0, 40, 40))
    assert field.right - field.left == pytest.approx(field.bottom - field.top)


def test_a_plot_with_a_view_box_is_as_high_as_its_width_and_that_say():
    tree = Tree(400, 300)
    tree.render(box(plot(view_box=(0, 0, 40, 10), key="wide", width=200), plot(view_box=(0, 0, 10, 20), key="high", height=100),
                    align_items="flex-start"))
    assert [tree.bounds(key)[2:] for key in ("wide", "high")] == [(200, 50), (50, 100)]


def test_a_view_box_that_is_none_is_refused_and_so_is_one_beside_a_scale():
    for given, words in (((0, 0, 40), "a left, a top"), ("0 0 40 40", "a left, a top"), ((0, 0, 0, 40), "above 0")):
        with pytest.raises(ValueError, match=words):
            plot(view_box=given)
    with pytest.raises(ValueError, match="not both"):
        plot(view_box=(0, 0, 1, 1), x=(0, 1))


def test_a_path_is_drawn_in_the_units_of_the_plot_and_its_line_in_those_of_the_page():
    square = Outline.rect(1, 1, 8, 8)
    red = drawn(path(square, stroke_width=4), view_box=(0, 0, 10, 10))
    assert red(10, 50) == red(11, 50) == red(90, 50) == 255 and red(13, 50) == red(50, 50) == red(7, 50) == 0
    # Filled, it has no line but the one it is told to have.
    red = drawn(path(square, fill="#ff0000"), view_box=(0, 0, 10, 10))
    assert red(50, 50) == red(11, 50) == 255 and red(9, 50) == 0
    red = drawn(path(square, fill="#400000", stroke="#ff0000", stroke_width=4), view_box=(0, 0, 10, 10))
    assert red(50, 50) == 64 and red(9, 50) == 255
    # With no domain stated, a plot shows the whole of it.
    assert fields(path(Outline.rect(0, 0, 40, 20))).x.domain == (0, 40)


def test_a_path_is_refused_on_a_scale_that_would_bend_it_and_for_anything_that_is_none():
    with pytest.raises(ValueError, match="linear scales"):
        fields(path(Outline.rect(1, 1, 8, 8)), x=scales.log((1, 10)))
    with pytest.raises(TypeError, match="takes a sigil.Path"):
        path([(0, 0), (1, 1)])


def test_a_dimension_lies_on_the_two_places_or_off_them_to_the_side_its_words_are_on():
    def line_of(**stated):
        """Whether there is a line at the places themselves, over them and under them."""
        red = drawn(dimension(None, (2, 5), (8, 5), **stated), view_box=(0, 0, 10, 10))
        return [any(red(50, y) > 120 for y in rows) for rows in (range(49, 52), range(38, 42), range(58, 62))]

    assert line_of() == [True, False, False]
    assert line_of(offset=10) == line_of(offset=10, anchor="top") == [False, True, False]
    assert line_of(offset=10, anchor="bottom") == [False, False, True]
    # Whichever end comes first, and with a tick across each.
    for ends in (((2, 5), (8, 5)), ((8, 5), (2, 5))):
        red = drawn(dimension(None, *ends), view_box=(0, 0, 10, 10))
        assert red(20, 47) > 120 and red(80, 47) > 120 and red(50, 47) == 0


def test_the_words_of_a_dimension_are_over_a_level_one_at_the_right_of_an_upright_one_or_where_they_are_told():
    def written(ends, **stated):
        red = drawn(dimension("88", *ends, **stated), view_box=(0, 0, 10, 10))
        inked = [(x, y) for x in range(100) for y in range(100) if red(x, y) > 120]
        across, down = [x for x, _ in inked if not 45 <= x <= 55], [y for _, y in inked if not 45 <= y <= 55]
        return across, down

    _, down = written(((4, 5), (6, 5)))
    assert down and max(down) < 50
    _, down = written(((4, 5), (6, 5)), anchor="bottom")
    assert down and min(down) > 50
    across, _ = written(((5, 4), (5, 6)))
    assert across and min(across) > 50
    across, _ = written(((5, 6), (5, 4)), anchor="left")
    assert across and max(across) < 50
    with pytest.raises(ValueError, match="'anchor' is one of"):
        dimension("8", (0, 0), (1, 0), anchor="over")
    with pytest.raises(ValueError, match="upright stand at the left or the right"):
        written(((5, 4), (5, 6)), anchor="top")


def test_a_drawing_made_again_is_equal_and_is_not_painted_again():
    made = [plot(path(Outline.rect(0, 0, 8, 8), fill="red"), dimension("8", (0, 0), (8, 0), offset=4), view_box=(0, 0, 10, 10))
            for _ in range(2)]
    assert made[0] == made[1]


def test_a_line_and_an_area_are_traced_again_only_where_a_scale_changed(monkeypatch):
    traced = []
    read = layers._runs
    monkeypatch.setattr(layers, "_runs", lambda places: traced.append(1) or read(places))
    now, top = signal(1.0), signal(10)
    tree = Tree(200, 100, font_size=10)
    tree.render(plot(area([3, 5, 4]), line([3, 5, 4]), computed(lambda: rules(x=[now()])), y=computed(lambda: (0, top()))))
    tree.paint()
    assert len(traced) == 2
    now.set(1.5)
    tree.paint()
    assert len(traced) == 2
    top.set(20)
    tree.paint()
    assert len(traced) == 4


def test_a_function_is_read_and_traced_once_however_often_a_mark_moves_over_it(monkeypatch):
    asked, traced = [], []
    read = layers._runs
    monkeypatch.setattr(layers, "_runs", lambda places: traced.append(1) or read(places))

    def square(x):
        asked.append(x)
        return x * x

    now, end = signal(0.5), signal(1)
    tree = Tree(200, 100, font_size=10)
    tree.render(plot(line(square, samples=20), computed(lambda: rules(x=[now()])), x=computed(lambda: (0, end())), y=(0, 4)))
    tree.paint()
    assert (len(asked), len(traced)) == (21, 1)
    for moved in (0.6, 0.7):
        now.set(moved)
        tree.paint()
    assert (len(asked), len(traced)) == (21, 1)
    end.set(2)
    tree.paint()
    assert (len(asked), len(traced)) == (42, 2)


@pytest.mark.parametrize("changed", ["width", "domain", "mark"])
def test_a_path_that_was_kept_is_the_one_a_plot_made_anew_would_draw(changed):
    data = [(0, 3), (1, 5), (2, None), (3, 4), (4, 1)]
    now = {"width": signal(200), "domain": signal(6), "mark": signal(1.0)}

    def shown(width, top, mark):
        return plot(area(data, curve="step"), area(lambda x: x / 2), line(data, curve="step", shape_rendering="crisp-edges"),
                    line(lambda x: x, samples=9), mark, x=(0, 4), y=top, width=width, height=80)

    def picture(tree):
        return bytes(render_cpu(tree.paint(), 220, 90).rgba8())

    kept, fresh = Tree(220, 90, color="white"), Tree(220, 90, color="white")
    kept.render(shown(now["width"], computed(lambda: (0, now["domain"]())), computed(lambda: rules(x=[now["mark"]()]))))
    was = picture(kept)
    now[changed].set({"width": 150, "domain": 9, "mark": 2.5}[changed])
    fresh.render(shown(now["width"](), (0, now["domain"]()), rules(x=[now["mark"]()])))
    assert picture(kept) == picture(fresh) != was


def test_an_origin_and_a_unit_lay_a_plot_over_a_picture_that_is_as_large_as_they_say():
    field = fields(origin=(100, 50), unit=4)
    assert field.at(0, 0) == (100, 50) and field.at(10, 20) == (140, 130)
    assert field.x.domain == (-25, 75) and field.y.domain == (37.5, -12.5)
    # A share is of the plot's own box, and what is left out is the corner at the top left and one unit of the page.
    assert fields(origin=("50%", "100%")).at(0, 0) == (200, 200)
    assert fields(unit=2).at(10, 20) == (20, 40)
    # An axis takes its room from what is seen and moves nothing, and a function is read along what is left.
    field = fields(axis("y", margin=40), line(lambda x: x), origin=(100, 50), unit=4)
    assert field.at(0, 0) == (100, 50) and field.x.domain == (-15, 75)


def test_an_origin_and_a_unit_may_be_signals_and_are_refused_beside_what_else_makes_the_scales():
    wide = signal(2)
    shown = plot(path(Outline.rect(0, 0, 10, 10), fill="#ff0000"), origin=(0, 0), unit=wide)
    tree = Tree(100, 40)
    tree.render(shown)
    was = tree.paint()
    wide.set(3)
    assert tree.paint() != was
    for beside in ({"view_box": (0, 0, 1, 1)}, {"x": (0, 1)}):
        with pytest.raises(ValueError, match="not two of them"):
            plot(origin=(0, 0), **beside)
    with pytest.raises(ValueError, match="'unit' is a length above 0"):
        plot(unit=0)


def shades(*layers, **stated):
    """Which rows and which columns of a small plot hold red that is neither all there nor gone."""
    red = drawn(*layers, **stated)
    soft = [(x, y) for x in range(100) for y in range(100) if 0 < red(x, y) < 255]
    return {y for _, y in soft}, {x for x, _ in soft}


def test_a_dimension_that_is_level_or_upright_covers_whole_units_wherever_its_ends_fall():
    for ends in (((1.23, 5.17), (8.41, 5.17)), ((5.17, 1.23), (5.17, 8.41))):
        assert shades(dimension(None, *ends), view_box=(0, 0, 10, 10)) == (set(), set())


def test_two_dimensions_that_meet_share_the_tick_between_them():
    red = drawn(dimension(None, (1, 5), (4.37, 5)), dimension(None, (4.37, 5), (9, 5)), view_box=(0, 0, 10, 10))
    assert [x for x in range(100) if red(x, 47)] == [10, 43, 90]


def test_a_dimension_writes_a_number_to_be_read_and_one_below_nought_with_a_minus():
    said = [dimension(length, (0, 0), (1, 0)).words for length in (40, 40 / 3, -12, 2.0, "y -27.9", "a-b", None)]
    assert said == ["40", "13.3333", "\u221212", "2", "y \u221227.9", "a-b", None]
    # A label's words are as they are given, since they may be of code, and its numbers are written as a dimension's.
    assert [label(words, 0, 0).words for words in (-0.5, "offset(-4)")] == ["\u22120.5", "offset(-4)"]


def test_a_layer_given_a_signal_says_how_one_that_changes_is_made():
    wide = signal(4.0)
    for refused in (lambda: dimension(wide, (0, 0), (4, 0)), lambda: dimension("4", (0, 0), (wide, 0)), lambda: label(wide, 0, 0)):
        with pytest.raises(TypeError, match=r"computed\(lambda: (dimension|label)"):
            refused()
    tree = Tree(100, 40, font_size=10)
    tree.render(plot(computed(lambda: dimension(wide(), (0, 0), (wide(), 0))), view_box=(0, -4, 10, 8)))
    was = tree.paint()
    wide.set(6.0)
    assert tree.paint() != was


def test_a_function_where_a_layer_holds_a_value_is_refused_and_not_written_in_words():
    def wide():
        return 4.0

    for refused in (lambda: dimension(wide, (0, 0), (4, 0)), lambda: dimension("4", wide, (4, 0)),
                    lambda: dimension("4", (0, 0), (wide, 0)), lambda: label(wide, 0, 0), lambda: label("4", 0, wide)):
        with pytest.raises(TypeError, match=r"\(\) takes a value, not <function .*computed\(lambda: (dimension|label)"):
            refused()


def test_a_dimension_stands_between_dates_and_names_and_is_a_tick_where_its_ends_are_one():
    days = datetime.date(2026, 1, 1), datetime.date(2026, 1, 10)
    assert fields(dimension("9 days", (days[0], 1), (days[1], 1))).x.domain == tuple(datetime.datetime(day.year, day.month, day.day) for day in days)
    assert drawn(dimension(None, ("a", 5), ("b", 5)), x=["a", "b"], y=(0, 10))(50, 50) == 255
    red = drawn(dimension(None, (5, 5), (5, 5)), view_box=(0, 0, 10, 10))
    assert [(x, y) for x in range(100) for y in range(100) if red(x, y)] == [(50, y) for y in range(46, 55)]
    red = drawn(dimension("0", (5, 5), (5, 5)), view_box=(0, 0, 10, 10))
    assert any(red(x, y) > 120 for x in range(40, 60) for y in range(30, 45))
    with pytest.raises(ValueError, match="'x'"):
        dimension("8", (math.nan, 0), (1, 0))


def test_a_path_that_is_crisp_has_its_level_and_upright_lines_on_whole_units_and_stays_whole():
    outline = Outline.rect(1.23, 1.23, 7.11, 6.37)
    for stated in ({"stroke_width": 1}, {"stroke_width": 2}, {"fill": "#ff0000"}):
        assert shades(path(outline, **stated), view_box=(0, 0, 10, 10)) != (set(), set())
        assert shades(path(outline, shape_rendering="crisp-edges", **stated), view_box=(0, 0, 10, 10)) == (set(), set())
    # A line that ends does so between two units.
    assert shades(path(Outline.line(1.23, 1.23, 1.23, 8.17), stroke_width=1, shape_rendering="crisp-edges"), view_box=(0, 0, 10, 10)) == (set(), set())
    # What slopes or bends meets the lines that were moved, and nothing of it goes further than they do.
    round_one = Outline.rounded_rect(1.23, 1.23, 7.11, 6.37, 2)
    (moved,) = moves(path(round_one, shape_rendering="crisp-edges"), view_box=(0, 0, 10, 10))
    (still,) = moves(path(round_one), view_box=(0, 0, 10, 10))
    assert moved.is_closed() and len(moved.subpaths()) == 1
    assert 0 < max(math.dist(one, other) for one, other in zip(moved.points(), still.points())) < 1
    with pytest.raises(ValueError, match="'shape_rendering'"):
        path(outline, shape_rendering="crisp")


def moves(*layers, **stated):
    """The paths a plot draws on a graphics, where they came to."""
    found = []

    class Kept(Graphics):
        def path(self, outline, *rest, **more):
            found.append(outline)
            return super().path(outline, *rest, **more)

    paint(Kept(100, 100), *layers, **stated)
    return found


def test_the_ground_of_a_label_has_its_edges_on_whole_units():
    for text_align in ("left", "center"):
        assert shades(label("", 5.17, 5.23, background="#ff0000", padding=(2.3, 5), text_align=text_align),
                      view_box=(0, 0, 10, 10)) == (set(), set())
