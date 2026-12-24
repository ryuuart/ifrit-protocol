"""Borders, outlines and strokes: what an element draws along its edge."""

import pytest

from sigil import Path, _native
from sigil.elements import Stroke, Tree, box, linear_gradient, paint, rule

BLACK, WHITE = (0, 0, 0, 255), (255, 255, 255, 255)
RED, GREEN, BLUE, YELLOW = (255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255), (255, 255, 0, 255)
ROUND = Path.circle(0, 0, 1)


def shown(*elements, size=60, padding=10, **stated):
    """What a tree of these elements looks like, a unit a pixel on black: a function of a point."""
    tree = Tree(size, size, background="#000000", padding=padding, **stated)
    tree.render(list(elements))
    image = _native.render_cpu(tree.paint(), size, size, 1.0, None, True)
    return lambda *points: [image.pixel(*point) for point in points]


def placed(**declared):
    tree = Tree(60, 60, font_size=10)
    tree.render(box(key="a", width=40, height=40, **declared))
    tree.lay_out()
    return tree.find("a")


# -- borders ------------------------------------------------------------------


def test_a_border_states_every_side_or_one_and_what_is_stated_last_decides():
    table = [
        (dict(border_width=(1, 2, 3, 4)), (1, 2, 3, 4)),
        (dict(border_width=2, border_top_width=6), (6, 2, 2, 2)),
        (dict(border_top_width=6, border_width=2), (2, 2, 2, 2)),
        (dict(border_width="1px 2px", border_left_width="1em"), (1, 2, 1, 10)),
        (dict(border="2px solid red"), (2, 2, 2, 2)),
        (dict(border="solid red"), (3, 3, 3, 3)),
        (dict(border_bottom=(1, "solid", (1, 0, 0))), (0, 0, 1, 0)),
        (dict(border=(4, "dashed"), border_top=0), (0, 4, 4, 4)),
        # A side whose style is none has no width.
        (dict(border_width=4, border_style="none solid"), (0, 4, 0, 4)),
        (dict(border="4px solid", border_left_style="none"), (4, 4, 4, 0)),
        (dict(border="none"), (0, 0, 0, 0)),
    ]
    assert [placed(**declared).border for declared, _ in table] == [widths for _, widths in table]

    own = placed(border="2px dashed red", border_right_color="rgb(0 0 255)", border_top=(1, "dotted")).own
    assert {name: value for name, value in own.items() if name.startswith("border")} == {
        "border_color": "red", "border_style": "dashed", "border_right_color": "rgb(0 0 255)",
        "border_top_color": "currentcolor", "border_top_style": "dotted"}
    assert placed(border_color="red rgb(0 0 255)").own["border_color"] == ("red", "rgb(0 0 255)", "red", "rgb(0 0 255)")
    assert placed(border_color=(1, 0, 0, 0.5)).own["border_color"] == (1, 0, 0, 0.5)


def test_a_stronger_value_for_every_side_takes_the_place_of_a_weaker_one_for_one_side():
    def ruled(*rules, **declared):
        tree = Tree(60, 60, stylesheet=list(rules))
        tree.render(box(key="a", classes="x", width=40, height=40, **declared))
        tree.lay_out()
        found = tree.find("a")
        return found.border, found.own.get("border_color"), found.own.get("border_top_color")

    side, every = rule(".x", border_top="4px solid red"), rule(".x", border="1px solid blue")
    assert ruled(side, every) == ((1, 1, 1, 1), "blue", None)
    assert ruled(every, side) == ((4, 1, 1, 1), "blue", "red")
    assert ruled(side, border_width=2, border_color="lime") == ((2, 2, 2, 2), "lime", None)
    # A style of none in a rule is not the end of the width beside it.
    assert ruled(rule(".x", border_width=3, border_style="none"), border_style="solid")[0] == (3, 3, 3, 3)
    assert ruled(rule(".x", border_width=3), border_style="none")[0] == (0, 0, 0, 0)
    assert ruled(side, border_color=None, border_width=None) == ruled(side) == ((4, 0, 0, 0), None, "red")
    # None for every side says nothing of one side's beside it, wherever it is written.
    assert ruled(border_top="4px solid red", border=None, border_color=None) == ruled(border_top="4px solid red")

    tree = Tree(60, 60)
    tree.render(box(key="a", border_width=2, border_top_width=6))
    tree.find("a").set(border="3px solid")
    tree.lay_out()
    assert tree.find("a").border == (3, 3, 3, 3)


def test_each_side_is_drawn_in_its_own_colour_as_far_as_the_line_between_two_corners():
    colours = ("#ff0000", "#00ff00", "#0000ff", "#ffff00")
    at = shown(box(width=40, height=40, border_width=8, border_color=colours))
    # The middles of the sides, then either side of the line in from the top left corner.
    assert at((30, 14), (46, 30), (30, 46), (14, 30), (30, 30)) == [RED, GREEN, BLUE, YELLOW, BLACK]
    assert at((16, 11), (11, 16), (43, 11), (48, 16)) == [RED, YELLOW, RED, GREEN]

    # Round corners are parted along the same line, and what is not stated is the element's colour and a solid line.
    at = shown(box(width=40, height=40, border_width=8, border_radius=16, border_style="solid",
                   border_top_color="#ff0000"), color="#0000ff")
    assert at((30, 14), (46, 30), (24, 13), (13, 24), (10, 10), (30, 30)) == [RED, BLUE, RED, BLUE, BLACK, BLACK]
    # A side that states neither is not drawn, and one with no width takes nothing of the corner.
    at = shown(box(width=40, height=40, border_width=(8, 0, 0), border_top_color="#ff0000"))
    assert at((10, 11), (49, 17), (30, 14), (30, 19), (11, 30)) == [RED, RED, RED, BLACK, BLACK]
    assert set(shown(box(width=40, height=40, border_width=8))((12, 12), (30, 12))) == {BLACK}


def test_the_styles_of_a_border_are_drawn_as_css_draws_them():
    # Dashes twice as long as they are wide, one at each end of a side with a width between: 8, 4, 8, ... in 44.
    at = shown(box(width=44, height=44, border=(4, "dashed", "#ff0000")), padding=8)
    assert at(*((8 + along, 9) for along in (1, 6, 9, 13, 18, 21, 25, 42))) == [
        RED, RED, BLACK, RED, RED, BLACK, RED, RED]
    # Dots as wide as the border, one at each corner: the middle of one, and the room beside it.
    at = shown(box(width=44, height=44, border=(4, "dotted", "#ff0000")), padding=8)
    assert at((10, 10), (14, 10), (18, 10), (50, 10), (50, 50), (10, 46)) == [RED, BLACK, RED, RED, RED, BLACK]
    # Two lines a third of the width each.
    for rounded in (0, 12):
        at = shown(box(width=40, height=40, border=(9, "double", "#ff0000"), border_radius=rounded))
        assert at((30, 11), (30, 14), (30, 17), (30, 20)) == [RED, BLACK, RED, BLACK]
        assert at((11, 30), (14, 30), (17, 30), (20, 30)) == [RED, BLACK, RED, BLACK]
    # Round corners are followed all the way by one row, and nothing of it is outside the box or inside the border.
    for style in ("dashed", "dotted"):
        at = shown(box(width=40, height=40, border=(6, style, "#ff0000"), border_radius=20))
        ring = at(*((x, y) for x in range(60) for y in range(60)
                    if 14.5 < ((x - 29.5) ** 2 + (y - 29.5) ** 2) ** 0.5 < 19))
        assert 0.4 < sum(red for red, *_ in ring) / 255 / len(ring) < 0.8
        assert set(at((30, 30), (30, 18), (11, 11), (30, 8))) == {BLACK}


def test_a_border_round_a_shape_has_every_style_and_is_alike_all_the_way():
    def ring(style):
        at = shown(box(width=40, height=40, border_shape=ROUND, border=(9, style, "#ff0000")))
        return at((30, 11), (30, 14), (30, 17), (30, 21), (30, 8))
    assert ring("solid") == [RED, RED, RED, BLACK, BLACK]
    assert ring("double") == [RED, BLACK, RED, BLACK, BLACK]
    # The outline of a circle is stretched from where its path starts, at its right: a dot stands there.
    at = shown(box(width=40, height=40, border_shape=ROUND, border=(6, "dotted", "#ff0000")))
    assert at((46, 30), (51, 30), (42, 30)) == [RED, BLACK, BLACK]
    with pytest.raises(ValueError, match="one colour and one style on every side"):
        shown(box(width=40, height=40, border_shape=ROUND, border=(6, "dotted"), border_top_style="solid"))


# -- outlines -----------------------------------------------------------------


def test_an_outline_takes_no_room_and_lies_over_everything_the_element_holds():
    held = box(width=40, height=40, background="#0000ff", flex_shrink=0)
    at = shown(box(held, key="a", width=20, height=20, outline=(2, "solid", "#ff0000"), outline_offset=3))
    # The element is 20 a side at (10, 10): what it holds runs over it, and the outline is 3 to 5 outside it.
    assert at((8, 8), (5, 5), (6, 20), (20, 34), (20, 32), (33, 33)) == [BLACK, RED, RED, RED, BLUE, RED]
    assert placed(outline="thick solid red", outline_offset=9).inner == (0, 0, 40, 40)

    # Inside it stands no further in than the middle; round corners are rounded as much more as it stands outside.
    at = shown(box(width=40, height=40, outline="4px solid #ff0000", outline_offset=-10, background="#0000ff"))
    assert at((15, 30), (18, 30), (22, 30)) == [BLUE, RED, BLUE]
    at = shown(box(width=20, height=20, border_radius=10, outline="4px solid #ff0000"), padding=20)
    assert at((30, 17), (17, 17), (17, 30), (30, 30)) == [RED, BLACK, RED, BLACK]
    # An outline is drawn where it has a colour or a style, and not where its style is none.
    assert set(shown(box(width=40, height=40, outline_width=4))((8, 30), (30, 8))) == {BLACK}
    assert set(shown(box(width=40, height=40, outline="none"))((8, 30), (30, 8))) == {BLACK}
    assert shown(box(width=40, height=40, outline_style="solid"), color="#00ff00")((8, 30)) == [GREEN]

    # Round a shape it stands the same way off.
    at = shown(box(width=20, height=20, border_shape=ROUND, outline="4px solid #ff0000", outline_offset=4), padding=20)
    assert at((30, 14), (30, 18), (30, 22), (14, 14), (22, 22)) == [RED, BLACK, BLACK, BLACK, BLACK]


# -- strokes ------------------------------------------------------------------


def test_a_stroke_lies_inside_on_or_outside_the_outline_of_a_box_and_of_a_shape():
    across = [(6, 30), (8, 30), (11, 30), (14, 30)]
    drawn = {"inside": [BLACK, BLACK, RED, RED], "center": [BLACK, RED, RED, BLACK],
             "outside": [RED, RED, BLACK, BLACK]}
    for alignment, colours in drawn.items():
        for shape in ({}, {"border_radius": 2}, {"border_radius": 20}, {"border_shape": ROUND}):
            at = shown(box(width=40, height=40, stroke="#ff0000", stroke_width=6, stroke_alignment=alignment, **shape))
            assert at(*across) == colours, (alignment, shape)
    # It takes no room, and one with no room left inside covers the box and nothing past it.
    assert placed(stroke="red", stroke_width=6).inner == (0, 0, 40, 40)
    at = shown(box(width=40, height=20, stroke="#ff0000", stroke_width=30, stroke_alignment="inside"))
    assert at((11, 11), (30, 20), (30, 31), (8, 20)) == [RED, RED, BLACK, BLACK]


def test_a_part_of_the_way_round_is_drawn_from_the_left_end_of_the_top_clockwise():
    sides = [(30, 10), (49, 30), (30, 49), (10, 30)]
    table = {
        (0, 0.25): [RED, BLACK, BLACK, BLACK],
        (0.25, 0.75): [BLACK, RED, RED, BLACK],
        (0.5, 1): [BLACK, BLACK, RED, RED],
        # Past the end it goes on from the start.
        (0.75, 1.25): [RED, BLACK, BLACK, RED],
        (3.25, 3.5): [BLACK, RED, BLACK, BLACK],
        (-0.25, 0): [BLACK, BLACK, BLACK, RED],
        (0, 1): [RED] * 4, (0.3, 1.3): [RED] * 4, (0.5, 0.5): [BLACK] * 4, (0.6, 0.2): [BLACK] * 4,
    }
    square = lambda width, height: Path.rect(0, 0, width, height)
    for (start, end), colours in table.items():
        for shape in (None, square):
            stated = {} if shape is None else {"border_shape": shape}
            at = shown(box(width=40, height=40, stroke="#ff0000", stroke_width=4, stroke_start=start, stroke_end=end,
                           **stated))
            assert at(*sides) == colours, (start, end, shape)
    # A line that runs through the start of the outline turns the corner there as it does the others.
    at = shown(box(width=40, height=40, stroke="#ff0000", stroke_width=8, stroke_start=0.75, stroke_end=1.25))
    assert at((7, 7)) == [RED]

    # A path of several outlines is drawn from one end of all of them to the other.
    def two(width, height):
        made = Path.line(0, 0, width, 0)
        made.extend(Path.line(0, height, width, height))
        return made

    at = shown(box(width=40, height=40, border_shape=two, stroke="#ff0000", stroke_width=4, stroke_end=0.75))
    assert at((12, 10), (48, 10), (12, 49), (28, 49), (32, 49)) == [RED, RED, RED, RED, BLACK]


def test_a_stroke_may_be_drawn_round_the_corners_alone():
    def bracketed(**stated):
        return shown(box(width=40, height=40, stroke="#ff0000", stroke_width=4, stroke_corners=8, **stated))

    # The start of the outline is a corner too, turned as the others are.
    sides, turned = [(30, 10), (49, 30), (30, 49), (10, 30)], [(9, 9), (16, 10), (43, 10), (50, 9), (10, 43), (10, 16)]
    assert bracketed()(*sides, *turned, (20, 10)) == [BLACK] * 4 + [RED] * 6 + [BLACK]
    assert bracketed(stroke_end=0.5)(*turned) == [BLACK, RED, RED, RED, BLACK, BLACK]
    # A rounded corner is drawn whole, and as far either side of it.
    at = bracketed(border_radius=8)
    assert at(*sides, (12, 12), (24, 10), (28, 10)) == [BLACK] * 4 + [RED, RED, BLACK]
    # A shape has as many as it turns by, and a circle has none.
    assert bracketed(border_shape=Path.polygon([(0, 0), (1, 0),
                                                (1, 1)]))((49, 13), (30, 30), (46, 46)) == [RED, BLACK, RED]
    assert set(bracketed(border_shape=ROUND)(*sides)) == {BLACK}


def test_dashes_stand_where_they_do_whatever_part_of_the_line_is_drawn():
    points = [(12 + 5 * index, 10) for index in range(8)]
    dashed = dict(stroke="#ff0000", stroke_width=4, stroke_dasharray=(5, 5))
    whole = shown(box(width=40, height=40, **dashed))(*points)
    assert whole == [RED, BLACK] * 4
    part = shown(box(width=40, height=40, stroke_start=0.0625, stroke_end=0.1875, **dashed))(*points)
    assert part == [BLACK, BLACK, RED, BLACK, RED, BLACK, BLACK, BLACK]
    assert shown(box(width=40, height=40, stroke_dashoffset=5, **dashed))(*points) == [BLACK, RED] * 4
    # An odd number of lengths is repeated, and all of them zero is a solid line.
    assert placed(stroke="red", stroke_dasharray="4 2 1").own["stroke_dasharray"] == (4, 2, 1, 4, 2, 1)
    assert shown(box(width=40, height=40, **{**dashed, "stroke_dasharray": 0}))(*points) == [RED] * 8
    # A dash of no length is its caps alone.
    dots = dict(dashed, stroke_dasharray="0 10", stroke_linecap="round")
    for part in ({}, {"stroke_end": 0.9}):
        assert shown(box(width=40, height=40, **dots, **part))((20, 10), (25, 10), (30, 10)) == [RED, BLACK, RED]


def test_several_strokes_lie_the_first_on_top_and_take_what_they_leave_unsaid_from_the_element():
    at = shown(box(width=40, height=40, stroke=[Stroke("#ff0000", 2), "#0000ff"], stroke_width="0.6em", font_size=20))
    assert at((10, 30), (13, 30), (6, 30), (18, 30)) == [RED, BLUE, BLUE, BLACK]
    # A stroke's own lengths may be times the size of the element's type.
    at = shown(box(width=40, height=40, stroke=Stroke("#ff0000", "1em", alignment="inside"), font_size=5))
    assert at((13, 30), (16, 30)) == [RED, BLACK]
    # Its paint may be laid against the box, or be the element's colour.
    at = shown(box(width=40, height=40, stroke=linear_gradient("to right", "#ff0000", "#0000ff"), stroke_width=8,
                   stroke_alignment="inside"))
    (left, right), (red, blue) = at((11, 30), (48, 30)), (0, 2)
    assert left[red] > 240 and right[blue] > 240
    assert shown(box(width=40, height=40, stroke="currentcolor", stroke_width=4), color="#00ff00")((10, 30)) == [GREEN]
    assert placed(stroke="none").own["stroke"] == () and placed(stroke=[]).own["stroke"] == ()
    # A shape that is a line is stroked where the box has no height.
    at = shown(box(width=40, height=0, border_shape=Path.line(0, 0, 1, 0), stroke="#ff0000", stroke_width=4))
    assert at((30, 9), (30, 11), (30, 13)) == [RED, RED, BLACK]


def test_strokes_are_stated_in_rules_and_beneath_what_the_element_says():
    stylesheet = [rule(".drawn", stroke="#ff0000", stroke_width=6, stroke_alignment="inside"),
                  rule(".half", stroke_end=0.5)]
    at = shown(box(classes="drawn half", width=40, height=40), stylesheet=stylesheet)
    assert at((30, 13), (13, 30)) == [RED, BLACK]
    at = shown(box(classes="drawn half", width=40, height=40, stroke="#00ff00", stroke_end=1), stylesheet=stylesheet)
    assert at((30, 13), (13, 30)) == [GREEN, GREEN]


def test_an_elements_strokes_and_outline_are_painted_last_or_where_its_steps_say():
    def over(graphics, placed):
        graphics.no_stroke()
        graphics.fill("#00ff00")
        graphics.rect(0, 0, 40, 40)

    declared = dict(width=40, height=40, stroke="#ff0000", stroke_width=8, stroke_alignment="inside",
                    outline="4px solid #0000ff", outline_offset=-8)
    held = box(width=40, height=40, background="#ffffff")
    points = [(12, 30), (16, 30), (30, 30)]
    assert shown(box(held, **declared))(*points) == [RED, BLUE, WHITE]
    assert shown(box(held, paint=[over], **declared))(*points) == [RED, BLUE, WHITE]
    assert shown(box(paint=[paint.strokes, over, paint.outline], **declared))(*points) == [GREEN, BLUE, GREEN]

    # One line of its own is a step too, along the element's outline or along another.
    step = paint.stroke("#ff0000", 4, alignment="inside", end=0.5)
    assert shown(box(width=40, height=40, paint=step))((30, 12), (12, 30)) == [RED, BLACK]
    step = paint.stroke("#ff0000", 4, alignment="inside", shape=ROUND)
    assert shown(box(width=40, height=40, paint=step))((30, 12), (12, 12)) == [RED, BLACK]
    step = paint.border("#ff0000", 9, style="double")
    assert shown(box(width=40, height=40, paint=step))((30, 11), (30, 14), (30, 17)) == [RED, BLACK, RED]
    with pytest.raises(ValueError, match="a stroke a step paints is in units"):
        paint.stroke("red", "1em")


def test_a_tree_records_anew_only_the_element_whose_line_moved():
    def described(end):
        return [box(key="still", width=20, height=20, border=(2, "dashed", "red"), outline="1px dotted red",
                    stroke=[Stroke("red", 2, dasharray=(3, 2)), "blue"]),
                box(key="drawn", width=20, height=20, stroke="red", stroke_end=end)]

    tree = Tree(60, 60)
    tree.render(described(0.25))
    tree.paint()
    painted = tree.paint()
    tree.render(described(0.25))
    assert tree.paint() is painted
    for end in (0.5, 0.75):
        before = tree.counts.recorded
        tree.render(described(end))
        tree.paint()
        recorded = tree.counts.recorded - before
    # The element drawn further round.
    assert recorded == 1


def test_what_is_drawn_outside_an_element_is_in_the_ink_bounds_its_texture_is_cut_to():
    def reaches(**declared):
        tree = Tree(60, 60)
        tree.render(box(key="a", width=20, height=20, **declared))
        tree.paint()
        return tree._drawing.engine.inside(tree.find("a")._node).alone(1.0)[:4]

    for declared in (dict(stroke="red", stroke_width=6, stroke_alignment="outside"),
                     dict(stroke="red", stroke_width=12), dict(outline="2px solid red", outline_offset=4),
                     dict(border_shape=ROUND, stroke="red", stroke_width=6, stroke_alignment="outside"),
                     dict(border_shape=ROUND, outline="2px dotted red", outline_offset=4)):
        left, top, right, bottom = reaches(**declared)
        assert left <= -6 and top <= -6 and right >= 26 and bottom >= 26, declared


def test_what_an_edge_cannot_be_is_refused_where_it_is_written():
    refused = {
        "'border_style' takes one of none, solid, dashed, dotted, double, not 'wavy'": lambda: box(border_style="wavy"),
        "'border_top_style' takes one of": lambda: box(border_top_style=1),
        "'border_style' takes one of .* or up to four": lambda: box(border_style=("solid",) * 5),
        "'border_left_color' takes a colour or a paint, not 'nope'": lambda: box(border_left_color="nope"),
        "'border_color' takes a colour or a paint, not 'nope'": lambda: box(border_color=("red", "nope")),
        "'border' takes one width, one style and one colour": lambda: box(border="1px 2px solid"),
        "'border_top_color' takes a colour or a paint, not 'wavy'": lambda: box(border_top="1px wavy"),
        "'outline_width' takes a width of zero or more": lambda: box(outline_width=-1),
        "'stroke' takes a colour, a paint or a fill laid against the box": lambda: box(stroke="nope"),
        "'stroke_width' takes a length of zero or more": lambda: box(stroke_width=-1),
        "'stroke_linecap' takes one of butt, round, square": lambda: Stroke("red", linecap="flat"),
        "'stroke_linejoin' takes one of miter, round, bevel": lambda: box(stroke_linejoin="sharp"),
        "'stroke_alignment' takes one of inside, center, outside": lambda: box(stroke_alignment="middle"),
        "'stroke_dasharray' takes lengths of zero or more": lambda: box(stroke_dasharray=(4, -2)),
        "'50%' is not a length for 'stroke_dasharray'": lambda: box(stroke_dasharray="50% 2"),
        "'stroke_miterlimit' takes a multiple of the width": lambda: box(stroke_miterlimit=0.5),
        "'stroke_end' takes a fraction of the way round": lambda: box(stroke_end="50%"),
        "in the rule '.x': 'border' takes one width": lambda: rule(".x", border="red blue"),
    }
    for message, written in refused.items():
        with pytest.raises((TypeError, ValueError), match=message):
            written()
