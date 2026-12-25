"""What CSS says of where a box stands and how a length is written, and the box layout keeps."""

import pytest

from sigil import render_cpu
from sigil import text as typesetting
from sigil.elements import Element, Kind, Span, Tree, box, grid, row, rule, span, text
from sigil.elements.kind import TEXT
from sigil._length import rewritten

from conftest import boxed


def bounds(tree, *keys):
    return [tree.bounds(key) for key in keys]


def loose(**declared):
    """An element out of the flow, 20 by 10 unless it says otherwise."""
    return box(**{"key": "loose", "position": "absolute", "width": 20, "height": 10, **declared})


def test_every_inset_percentage_and_size_out_of_the_flow_is_read_against_the_nearest_positioned_element():
    filled = dict(width=None, height=None)
    table = [
        # Declared, then where it stands in the surface, 400 by 300, and in the box at (30, 40), 100 by 80, with a border of 5.
        (dict(inset=0, **filled), (0, 0, 400, 300), (35, 45, 90, 70)),
        (dict(inset="10%", **filled), (40, 30, 320, 240), (44, 52, 72, 56)),
        (dict(left="50%", top="50%"), (200, 150, 20, 10), (80, 80, 20, 10)),
        (dict(right=0, bottom=0), (380, 290, 20, 10), (105, 105, 20, 10)),
        (dict(left=1, top=2, width="50%", height="50%"), (1, 2, 200, 150), (36, 47, 45, 35)),
        (dict(right=1), (379, 40, 20, 10), (104, 45, 20, 10)),
    ]
    for declared, in_surface, in_box in table:
        for position, expected in (("static", in_surface), ("relative", in_box), ("sticky", in_box)):
            tree = Tree(400, 300)
            # The box it is in is not positioned, so it is passed over either way; its static position is its corner.
            tree.render(box(box(loose(**declared), height=20), key="held", position=position, border_width=5,
                            width=100, height=80, margin=(40, 0, 0, 30)))
            if declared == dict(right=1) and position == "static":
                expected = (379, 45, 20, 10)
            assert tree.bounds("loose") == expected, (declared, position)


def test_an_element_with_no_inset_stands_where_the_box_it_is_in_would_put_it():
    tree = Tree(400, 300)
    # In a flex box that is where it would stand alone, and in a block after what is before it.
    for display, down in (("flex", 43), ("block", 50)):
        tree.render(box(box(box(height=7), loose(), display=display, width=72, height=72, padding=3), margin_top=40))
        assert tree.bounds("loose") == (3, down, 20, 10)
    tree.render(box(row(loose(), justify_content="center", align_items="end", width=100, height=50), margin=10))
    assert tree.bounds("loose") == (50, 50, 20, 10)


def test_a_fixed_element_is_measured_against_the_surface_whatever_it_is_in():
    tree = Tree(400, 300)
    tree.render(box(loose(position="fixed", right=0, bottom=0), position="relative", width=50, height=50, margin=20))
    assert tree.bounds("loose") == (380, 290, 20, 10)


def test_an_element_out_of_the_flow_stays_in_its_containing_block_as_what_it_is_in_moves_and_is_positioned():
    tree = Tree(400, 300)

    def described(above, position="static", inside="absolute"):
        return [box(height=above), box(box(loose(position=inside, left=4, top=6), box(key="after", height=5)),
                                       key="held", position=position, width=60, height=60)]

    for above, position, inside, stands in [
            (10, "static", "absolute", (4, 6)), (30, "static", "absolute", (4, 6)),
            (30, "relative", "absolute", (4, 36)), (50, "relative", "absolute", (4, 56)),
            (50, "static", "absolute", (4, 6)), (50, "static", "static", (0, 50)),
            (20, "static", "static", (0, 20)), (20, "static", "absolute", (4, 6))]:
        tree.render(described(above, position, inside))
        assert tree.bounds("loose")[:2] == stands, (above, position, inside)
        fresh = Tree(400, 300)
        fresh.render(described(above, position, inside))
        assert bounds(tree, "loose", "held", "after") == bounds(fresh, "loose", "held", "after")
    tree.render(described(20))
    tree.find("held").set(position="relative")
    assert tree.bounds("loose")[:2] == (4, 26)
    tree.render(None)
    assert tree.bounds("loose") is None


def test_an_element_out_of_the_flow_holds_others_out_of_the_flow():
    tree = Tree(400, 300)
    tree.render(box(box(box(box(key="inner", position="absolute", right=0, bottom=0, width=5, height=5), height=9),
                        position="absolute", left=100, top=50, width=40, height=30), margin=25))
    assert tree.bounds("inner") == (135, 75, 5, 5)


def test_a_zero_with_no_unit_is_a_length_wherever_a_length_is_written():
    table = {
        "width": "0", "padding": "0", "margin": "0 0 1px", "border_width": "0 0 1px", "inset": "0 auto",
        "gap": "0 4px", "flex_basis": "0", "grid_template_columns": "minmax(0, 1fr) repeat(2, 0)",
        "grid_auto_rows": "minmax(0, auto)", "top": "-0.0", "max_width": "+0",
    }
    for name, value in table.items():
        tree = Tree(50, 50)
        tree.render(box(**{name: value}))
        tree.lay_out()
    tree = Tree(90, 50)
    tree.render(grid(box(key="first"), box(box(width=70), key="second"), grid_template_columns="minmax(0, 1fr) minmax(0, 2fr)"))
    assert bounds(tree, "first", "second") == [(0, 0, 30, 0), (30, 0, 60, 0)]
    # Any other number says its unit, and a zero that is not a length is left a number.
    with pytest.raises(ValueError, match="'3' is not a value of 'padding'"):
        Tree(50, 50).render(box(padding="0 3"))
    assert rewritten("10px 0.50em 0fr 0% 0", 10, 10, zero=True) == "10px 5px 0fr 0% 0px"
    assert rewritten("0", 10, 10) == "0"
    Tree(50, 50).render(box(flex_grow="0", flex_shrink="0", grid_row="1 / 2", z_index="0"))


def lines(tree, *keys):
    """Where the first line of each text stands on the surface."""
    return [tree.find(key).content[1] + tree.find(key).text.baseline for key in keys]


def test_baseline_alignment_stands_texts_on_one_line():
    small, large = dict(key="small", font_size=12), dict(key="large", font_size=40)
    table = {
        "in a row": row(text("a", **small), text("a", **large), align_items="baseline"),
        "each for itself": row(text("a", align_self="baseline", **small), text("a", align_self="baseline", **large)),
        "in a grid": grid(text("a", **small), text("a", **large), align_items="baseline",
                          grid_template_columns="1fr 1fr"),
        "padded, bordered and tall": row(text("a", padding=(3, 2, 20, 2), border_width=1, **small),
                                         text("a", height=90, **large), align_items="baseline"),
        "inside other boxes": row(box(row(box(text("a", **small), padding=6)), box(height=30)),
                                  text("a", **large), align_items="baseline"),
        "broken over lines": row(text("a a a a a", width=20, **small), text("a", **large), align_items="baseline"),
        "with a larger span first": row(text(Span("a", font_size=30), " a", **small), text("a", **large),
                                        align_items="baseline"),
        "whatever a rule says boxes do": row(text("a", justify_content="end", gap=9, flex_direction="row", **small),
                                             text("a", **large), align_items="baseline"),
    }
    for told, described in table.items():
        tree = Tree(400, 300)
        tree.render(described)
        # Every box stands on a whole unit, so a line is as near as rounding one box and the other leaves it.
        first, second = lines(tree, "small", "large")
        assert first == pytest.approx(second, abs=1.0), told
        tops = [each[1] for each in bounds(tree, "small", "large")]
        assert abs(tops[0] - tops[1]) > 5, told


def test_a_text_lined_up_by_its_baseline_is_the_size_and_the_lines_it_is_otherwise():
    words = "Several words that break over a few lines"
    for declared in (dict(), dict(width=90), dict(width="50%", padding=4), dict(flex_grow=1), dict(max_width=77.5),
                     dict(writing_mode="vertical-rl", height=80), dict(flex_shrink=0), dict(display="none")):
        tree, other = Tree(200, 200), Tree(200, 200)
        for each, alignment in ((tree, "baseline"), (other, "start")):
            each.render(box(row(text(words, key="words", **declared), box(width=30, height=4), align_items=alignment)))
        (_, _, *size), (_, _, *expected) = tree.bounds("words"), other.bounds("words")
        assert size == expected, declared
        if "display" not in declared:
            assert ([line[:2] for line in tree.find("words").text._native.lines()]
                    == [line[:2] for line in other.find("words").text._native.lines()]), declared


def test_what_has_no_baseline_stands_on_its_bottom_edge():
    tree = Tree(200, 200)
    tree.render(row(box(key="block", width=10, height=50), text("a", key="words", font_size=20),
                    align_items="baseline"))
    assert lines(tree, "words")[0] == pytest.approx(50, abs=0.5)


def test_a_kind_says_where_its_content_stands():
    class Plumb(Kind):
        name = "plumb"
        measured = True

        def measure(self, placed, known_width, known_height, width, height):
            return (10, 40)

        def has_baseline(self, placed):
            return True

        def baseline(self, placed, width):
            return 15

    tree = Tree(200, 200)
    tree.render(row(Element(Plumb(), key="plumb"), box(key="block", width=10, height=30), align_items="baseline"))
    assert bounds(tree, "plumb", "block") == [(0, 15, 10, 40), (10, 0, 10, 30)]


def test_baseline_alignment_is_taken_up_and_given_back_as_the_description_changes():
    def described(alignment, large=40, words="a", writing_mode="horizontal-tb"):
        return row(box(text(words, key="small", font_size=12, writing_mode=writing_mode)),
                   text("a", key="large", font_size=large), align_items=alignment)

    tree = Tree(400, 300)
    for step in (("start",), ("baseline",), ("baseline", 60), ("baseline", 60, "b b b"), ("center", 60), ("baseline", 20),
                 ("baseline", 20, "a b", "vertical-rl"), ("baseline", 20, "a b"), ("start", 20, "a b", "vertical-rl")):
        tree.render(described(*step))
        fresh = Tree(400, 300)
        fresh.render(described(*step))
        assert bounds(tree, "small", "large") == bounds(fresh, "small", "large"), step
    tree.render(None)
    # Every box made for a part of a text went with it: the surface and the box text is tried on are left.
    assert len(tree.layout._boxes) == 2


def test_a_text_lined_up_by_its_baseline_keeps_it_when_its_display_changes():
    def described(display=None, size=40, words="big"):
        stated = {} if display is None else {"display": display}
        return row(text("small", key="small", font_size=10), text(words, key="big", font_size=size, **stated),
                   align_items="baseline", key="row")

    def itself(words, display):
        return text(words, key="big", display=display, align_items="baseline")

    for steps in ([described(), described("none"), described(), described(size=20)],
                  [described("block"), described("block", 20), described("grid", 20, "one\ntwo"), described("grid", 20)],
                  *([itself("one\ntwo\nthree", display), itself("one", display)] for display in ("grid", "flex", "block"))):
        tree = Tree(300, 200, font_size=10)
        for step in steps:
            tree.render(step)
            fresh = Tree(300, 200, font_size=10)
            fresh.render(step)
            keys = [key for key in ("small", "big", "row") if fresh.find(key) is not None]
            assert bounds(tree, *keys) == bounds(fresh, *keys)


def test_the_lengths_a_text_is_set_by_are_written_as_any_length_is():
    words = "One two\nthree four"
    written = dict(text_indent="1.5em", paragraph_spacing="6pt", letter_spacing="0.1em", word_spacing="2px")
    plain = dict(text_indent=30, paragraph_spacing=8, letter_spacing=2, word_spacing=2)
    alone = typesetting.layout(words, font_size=20, **written)
    expected = typesetting.layout(words, font_size=20, **plain)
    assert (alone.lines, alone.width, alone.height) == (expected.lines, expected.width, expected.height)
    sized = typesetting.layout("One two", font_size="15pt",
                               spans=[(0, 3, {"font_size": "2em", "letter_spacing": "0.1em"})])
    assert sized.width == typesetting.layout("One two", font_size=20,
                                             spans=[(0, 3, {"font_size": 40, "letter_spacing": 4})]).width
    with pytest.raises(ValueError,
                       match="'2rem' is not a length for 'text_indent': a rem is times the size of a tree's root"):
        typesetting.layout("a", text_indent="2rem")

    tree = Tree(300, 200, font_size=10)
    tree.render(box(text(words, key="words", font_size=20, **written), text("a", key="rem", text_indent="2rem")))
    assert tree.find("words").text.lines == expected.lines
    assert tree.find("rem").text.lines[0].left == 20
    # An em follows the size of the type the text comes to inherit, with nothing stated of the text itself.
    for size in (20, 30):
        tree.render(box(text("a", key="words", text_indent="1em"), font_size=size))
        assert tree.find("words").text.lines[0].left == size
    for wrong in ("far", "-1em"):
        with pytest.raises(ValueError, match="'paragraph_spacing' takes a number of units from zero, such as 8, or text"):
            text("a", paragraph_spacing=wrong)


def shown(tree, *keys):
    """Where some elements stand, and the tree's exact pixels as the reference rasteriser draws them."""
    return bounds(tree, *keys), bytes(render_cpu(tree.paint(), int(tree.width), int(tree.height), 1.0, None, True).rgba8())


def cell(key, **declared):
    return box(**{"key": key, "width": 8, "height": 8, "background": "#c04030", **declared})


# For each family of settings that overlap: one that states several sides, the others that state one of them each,
# and what is described with some of them.
OVERLAPPING = {
    "padding": ("padding", ("padding_top", "padding_right", "padding_bottom", "padding_left"),
                lambda **stated: box(cell("a", width="100%", height="100%"), key="held", background="#304050", width=70,
                                     height=60, **stated)),
    "margin": ("margin", ("margin_top", "margin_right", "margin_bottom", "margin_left"),
               lambda **stated: row(cell("a", width=None, height=None, flex_grow=1, **stated), key="held",
                                    background="#304050", width=70, height=60)),
    "inset": ("inset", ("top", "right", "bottom", "left"),
              lambda **stated: box(cell("a", width=None, height=None, position="absolute", **stated), key="held",
                                   background="#304050", width=70, height=60, position="relative")),
    "gap": ("gap", ("row_gap", "column_gap"),
            lambda **stated: grid(cell("a"), cell("b"), cell("c"), cell("d"), key="held",
                                  background="#304050", **stated,
                                  grid_template_columns="8px 8px", justify_content="start", align_content="start")),
    "border width": ("border_width",
                     ("border_top_width", "border_right_width", "border_bottom_width", "border_left_width"),
                     lambda **stated: box(cell("a", width="100%", height="100%"), key="held",
                                          background="#304050", width=70, height=60, border_color="#e0e0e0", **stated)),
}


@pytest.mark.parametrize("family, one", [(family, one) for family, (_, ones, _) in OVERLAPPING.items() for one in ones])
def test_a_box_described_again_with_overlapping_settings_stands_where_a_new_tree_puts_it(family, one):
    every, _, described = OVERLAPPING[family]
    for told, frames in {
        "every side's changes beside one side's, which goes": [{every: 4, one: 12}, {every: 8, one: 12}, {every: 8}],
        "one side's comes first, and every side's comes and goes": [{one: 12}, {every: 4, one: 12}, {one: 12}, {}],
        "one side's comes, changes and stays alone": [{every: 4}, {every: 4, one: 12}, {every: 4, one: 16}, {one: 16}],
        "both change at once, and both go": [{every: 4, one: 12}, {every: 6, one: 9}, {}, {one: 5}],
    }.items():
        tree = Tree(120, 80)
        for number, stated in enumerate(frames):
            tree.render(described(**stated))
            fresh = Tree(120, 80)
            fresh.render(described(**stated))
            keys = ("held", "a", "d") if family == "gap" else ("held", "a")
            assert shown(tree, *keys) == shown(fresh, *keys), (told, number)


@pytest.mark.parametrize("family, one", [(family, one) for family, (_, ones, _) in OVERLAPPING.items() for one in ones])
def test_one_side_stands_over_every_side_in_a_new_tree_and_after_a_change(family, one):
    every, ones, described = OVERLAPPING[family]

    def stands(stated):
        """Where the box in the held one stands, or the last of four in a grid, when each side is as far as it says."""
        sides = [stated.get(side, stated.get(every, 0)) for side in ones]
        if family == "gap":
            row_gap, column_gap = sides
            return (8 + column_gap, 8 + row_gap, 8, 8)
        top, right, bottom, left = sides
        return (left, top, 70 - left - right, 60 - top - bottom)

    frames = [{every: 4, one: 12}, {every: 8, one: 12}, {every: 8}, {every: 8, one: 0}, {every: 4, one: 12}]
    if family != "border width":
        # Of a border's widths the one written last decides, and of every other setting one side's, wherever it is.
        frames.append({one: 9, every: 6})
    kept, last = Tree(120, 80), "d" if family == "gap" else "a"
    for stated in frames:
        for tree in (Tree(120, 80), kept):
            tree.render(described(**stated))
            assert tree.bounds(last) == stands(stated), (stated, "kept" if tree is kept else "new")


@pytest.mark.parametrize("family", [family for family in OVERLAPPING if family not in ("gap", "margin")])
def test_every_side_stated_by_a_stronger_level_takes_the_place_of_one_side_of_a_weaker(family):
    every, ones, described = OVERLAPPING[family]
    one, plain = ones[3], "a" if family == "inset" else "held"

    def left(stylesheet=None, *restated, **stated):
        tree = Tree(120, 80, stylesheet=stylesheet)
        tree.render(described(**stated))
        for again in restated:
            tree.find(plain).set(**again)
        return tree.bounds("a")[0]

    for name, stylesheet, restated, stated, stands in [
        ("the element's over a rule's", [rule(".it", **{one: 9})], (), {every: 4}, 4),
        ("a stronger rule's over a weaker's", [rule(".base", **{one: 9}), rule(".it", **{every: 4})], (), {}, 4),
        ("one side's of the element over a rule's", [rule(".it", **{every: 4})], (), {one: 9}, 9),
        ("one side's of a stronger rule", [rule(".base", **{every: 4}), rule(".it", **{one: 9})], (), {}, 9),
        ("None for every side, which says nothing", [rule(".it", **{one: 9})], (), {every: None}, 9),
        ("None for every side after one side's own", [rule(".it", **{one: 9, every: 6})], (), {one: 5, every: None}, 5),
        ("None in a stronger rule", [rule(".base", **{one: 9}), rule(".it", **{every: None})], (), {}, 0),
        ("a restatement", None, ({every: 4},), {one: 9}, 4),
        ("a restatement that takes it back", None, ({every: None},), {one: 9}, 0),
        ("a restatement of one side", None, ({one: 9},), {every: 4}, 9),
        ("a restatement of every side and one", None, ({every: 4, one: 9},), {one: 3}, 9),
        ("a restatement taken back from over a rule's", [rule(".it", **{one: 9})], ({every: 4}, {every: None}), {}, 9),
    ]:
        assert left(stylesheet, *restated, classes="base it", **stated) == stands, name


def test_every_gap_and_overflow_and_line_of_a_stronger_level_takes_the_place_of_a_weaker_ones_part():
    def described(stylesheet, **stated):
        tree = Tree(120, 80, stylesheet=stylesheet)
        tree.render(grid(cell("a"), cell("b"), key="held", classes="it", width=40, height=20,
                         grid_template_columns="8px 8px", justify_content="start", **stated))
        return tree

    assert described([rule(".it", column_gap=9)], gap=4).bounds("b")[0] == 12
    assert described([rule("grid", column_gap=9), rule(".it", gap=None)]).bounds("b")[0] == 8
    held = described([rule(".it", overflow_x="hidden")], overflow="visible").find("held")
    assert held.settings.overflow == "visible" and held.settings.overflow_x is None


def test_a_style_of_none_adds_no_width_to_an_element_that_states_none():
    assert "border_width" not in box(border_style="none").settings
    assert box(border_left_style="none", border_width=3).settings["border_width"] == (3, 3, 3, 0)


def test_the_surface_keeps_its_size_as_its_overlapping_settings_change():
    def described():
        tree = Tree(120, 80)
        tree.render(cell("a", width="100%", height="100%"))
        return tree

    tree, all_stated = described(), {}
    for stated in (dict(padding=4, padding_left=12), dict(padding=8), dict(padding_left=None), dict(margin=5, width=9)):
        tree.root.set(**stated)
        if "padding" in stated:
            # Every side's, stated anew, takes the place of one side's stated before.
            all_stated.pop("padding_left", None)
        all_stated.update(stated)
        fresh = described()
        fresh.root.set(**all_stated)
        assert shown(tree, "a") == shown(fresh, "a"), stated
        assert boxed(tree.root) == (0, 0, 120, 80)


def test_a_box_stated_as_it_was_is_not_laid_out_again():
    tree = Tree(120, 80)
    for number, (every, one) in enumerate(((4, 12), (4, 12), ("4px", "12px"), (4.0, 12.0))):
        before = tree.counts
        tree.render(box(cell("a"), padding=every, padding_left=one, gap=3))
        tree.lay_out()
        assert (tree.counts - before).arranged == (number == 0), (every, one)
    assert tree.bounds("a") == (12, 4, 8, 8)


def test_the_boxes_are_given_their_styles_in_one_call_a_layout_and_equal_ones_once():
    given = []

    class Counting:
        """The boxes of a layout, with every call that gives them styles kept."""

        def __init__(self, boxes):
            self.boxes = boxes

        def __getattr__(self, name):
            return getattr(self.boxes, name)

        def give(self, styles):
            given.append([len(handles) for handles, _ in styles])
            self.boxes.give(styles)

    def page(count, wide=8):
        return row([box(cell("a"), key=key, padding=2, width=wide if key == 1 else 20) for key in range(count)], gap=3)

    tree = Tree(400, 80)
    tree.layout._boxes = Counting(tree.layout._boxes)
    tree.render(page(9))
    tree.lay_out()
    assert len(given) == 1 and 8 in given[0] and len(given[0]) < 9
    # A change gives the one box it is of, no change nothing, and a box that went before the layout is given nothing.
    for described, expected in ((page(9, 30), [[1]]), (page(9, 30), []), (page(9, 40), None)):
        given.clear()
        tree.render(described)
        if expected is None:
            tree.render(page(1))
        tree.lay_out()
        assert given == (expected or []), described
    fresh = Tree(400, 80)
    fresh.render(page(1))
    assert shown(tree, 0, "a") == shown(fresh, 0, "a")


def test_a_change_that_is_refused_leaves_the_box_as_it_was_described():
    class Refusing:
        """The boxes of a layout, which refuse one of the calls that change a style."""

        def __init__(self, boxes, accepted):
            self.boxes, self.accepted = boxes, accepted

        def __getattr__(self, name):
            return getattr(self.boxes, name)

        def give(self, *given):
            self.accepted -= 1
            if self.accepted == -1:
                raise ValueError("refused")
            self.boxes.give(*given)

    def described(**stated):
        return box(cell("a"), key="held", **stated)

    first, later = dict(padding=4, padding_left=12, gap=2), dict(padding=8, padding_top=3)
    for changed in (dict(padding=8, padding_left=None, margin=5), dict(padding=None, padding_left=None, gap=None)):
        for accepted in range(20):
            tree = Tree(120, 80)
            tree.render(described(**first))
            tree.lay_out()
            boxes = tree.layout._boxes
            tree.layout._boxes = Refusing(boxes, accepted)
            tree.find("held").set(**changed)
            try:
                tree.lay_out()
            except ValueError:
                refused = True
            else:
                refused = False
            tree.layout._boxes = boxes
            if not refused:
                break
            # What was refused is given again by the next layout, though nothing states it anew.
            changing = Tree(120, 80)
            changing.render(described(**{**first, **changed}))
            assert shown(tree, "held", "a") == shown(changing, "held", "a"), (changed, accepted)
            for stated in (first, later):
                tree.render(described(**stated))
                fresh = Tree(120, 80)
                fresh.render(described(**stated))
                assert shown(tree, "held", "a") == shown(fresh, "held", "a"), (changed, accepted, stated)
        # A box is given all it states in one call, so it is never left with a part of it.
        assert accepted == 1 and not refused


HAN = "'Sigil Instrument Han Sans', 'Sigil Instrument Sans'"
WORDS = "signal steady and strong\nab cd ef"


def every_room(declared, words=WORDS):
    """Texts in a column, in a row that squeezes them, and in boxes no whole number of units wide."""
    return [text(words, key="column", **declared),
            row(text(words, key="squeezed", **declared), text("beside it", key="beside", flex_shrink=0), width=130.3),
            box(text(words, key="narrow", **declared), width=61.7, height=70.4, padding=1.3),
            box(text(words, key="least", **declared), width="min-content", align_items="start")]


SET = [{}, {"text_wrap": "balance"}, {"text_wrap": "pretty", "text_align": "justify"}, {"text_align": "end"},
       {"text_align": "center", "text_indent": 7.5},
       {"text_indent": "9px hanging", "paragraph_spacing": 4.5}, {"max_lines": 2},
       {"max_lines": 2, "text_overflow": "."},
       {"writing_mode": "vertical-rl"}, {"writing_mode": "vertical-lr", "height": 40.5},
       {"font_size": 13.7, "line_height": 1.13},
       {"letter_spacing": -8}, {"width": 45.5}, {"display": "none"}, {"column_count": 2, "column_gap": 6}]


def seen(tree):
    """Where every text stands, the lines it is set in, and what the tree paints."""
    picture = tree.paint().transcript()
    texts = [tree.find(key) for key in ("column", "squeezed", "beside", "narrow", "least")]
    return [boxed(placed) for placed in texts], [placed.text.lines for placed in texts], picture


def test_a_text_the_boxes_measure_is_as_large_and_painted_as_the_kind_would_have_it(monkeypatch):
    described = [every_room(declared, words) for declared in SET
                 for words in (WORDS, span("signal ", span("wide", font_size="1.6em", color="#ff0000"), " and strong"),
                               "")]
    page = dict(font_family=HAN, font_size=10, line_height=1.0)
    kept, by_boxes = Tree(300, 200, **page), []
    for each in described:
        fresh = Tree(300, 200, **page)
        fresh.render(each)
        kept.render(each)
        by_boxes.append(seen(fresh))
        # What a tree keeps of the texts before is not in what it shows.
        assert seen(kept) == by_boxes[-1]
    # With no text given to the boxes, the kind is asked for every one.
    monkeypatch.setattr(type(TEXT), "alone", lambda kind, placed: None)
    for each, expected in zip(described, by_boxes):
        tree = Tree(300, 200, **page)
        tree.render(each)
        assert seen(tree) == expected


def test_a_frame_that_changes_texts_asks_python_for_the_size_of_none_of_them(instrument, monkeypatch):
    class Meter(Kind):
        name = "meter"
        measured = True

        def depends(self, placed):
            return placed.element.key

        def measure(self, placed, known_width, known_height, width, height):
            asked.append(self.name)
            # What a kind sets while it is measured is set in the fonts the texts beside it are.
            return (typesetting.layout("abc", font_family=instrument, font_size=10).width, 5)

    asked, kind = [], Meter()
    measure = type(TEXT).measure
    monkeypatch.setattr(type(TEXT), "measure", lambda *given: (asked.append("text"), measure(*given))[1])
    tree = Tree(300, 200, font_family=instrument, font_size=10, line_height=1.0, align_items="start")
    for frame in range(3):
        asked.clear()
        tree.render([box(text(f"card {'a' * frame}{index}", key=index), width=50.5) for index in range(20)]
                    + [text("ab" * (frame + 1), key="loose"), Element(kind, key=f"meter {frame}")])
        tree.paint()
        assert asked and set(asked) == {"meter"}, frame
        assert tree.bounds("loose")[2:] == (12 * (frame + 1), 10)
        assert tree.bounds(f"meter {frame}")[2:] == (18, 5)


def test_a_text_goes_between_the_boxes_and_the_kind_as_what_it_is_set_in_changes(instrument):
    words = "aa bb cc dd ee ff"

    def described(floats=False, lined=False, flows=False, columns=None, width=45.5):
        return [box(*([box(float="left", width=20, height=10)] if floats else []),
                    text(words, key="t", column_count=columns), display="block", width=width),
                row(text("ab cd", key="lined", width=width), text("ef", key="tall", font_size=20),
                    align_items="baseline" if lined else "start"),
                text(words, key="source", width=width, flow_into="story" if flows else None),
                text(key="region", width=width, flow_from="story" if flows else None)]

    def stands(tree):
        picture = tree.paint().transcript()
        keys = ("t", "lined", "tall", "region")
        return bounds(tree, *keys), [tree.find(key).text.lines for key in keys], picture

    kept = Tree(300, 300, font_family=instrument, font_size=10, line_height=1.0)
    for change in ({}, {"floats": True}, {}, {"lined": True}, {"lined": True, "width": 30.5}, {"width": 30.5}, {},
                   {"flows": True}, {}, {"columns": 2}, {"columns": 2, "lined": True}, {}):
        kept.render(described(**change))
        fresh = Tree(300, 300, font_family=instrument, font_size=10, line_height=1.0)
        fresh.render(described(**change))
        assert stands(kept) == stands(fresh), change


def test_a_layout_that_raised_measures_every_text_anew(instrument):
    class Failing(Kind):
        name = "failing"
        measured = True

        def depends(self, placed):
            return placed.element.key

        def measure(self, placed, known_width, known_height, width, height):
            if placed.element.key == "bad":
                raise RuntimeError("no size")
            return (5, 5)

    kind = Failing()
    described = lambda key, words: [text(words, key="before"), Element(kind, key=key), text(words, key="after")]
    tree = Tree(300, 200, font_family=instrument, font_size=10, line_height=1.0, align_items="start")
    tree.render(described("good", "ab"))
    tree.paint()
    tree.render(described("bad", "ab cd"))
    with pytest.raises(RuntimeError, match="no size"):
        tree.lay_out()
    tree.render(described("good", "ab cd"))
    assert bounds(tree, "before", "after") == [(0, 0, 27, 10), (0, 15, 27, 10)]
    fresh = Tree(300, 200, font_family=instrument, font_size=10, line_height=1.0, align_items="start")
    fresh.render(described("good", "ab cd"))
    assert tree.paint().transcript() == fresh.paint().transcript()


def test_the_boxes_keep_no_text_of_an_element_let_go(instrument):
    import gc
    import weakref

    tree = Tree(300, 200, font_family=instrument, font_size=10)
    tree.render([text("ab", key="kept"), text("cd", key="gone")])
    tree.paint()
    gone = weakref.ref(tree.find("gone"))
    tree.render([text("ab", key="kept")])
    tree.paint()
    gc.collect()
    assert gone() is None and not tree.layout._texts


def left_showing(instrument, described, keys, size=(320, 120)):
    """Where the elements of some keys stand and what the tree paints, after each description in turn."""
    tree = Tree(*size, font_family=instrument, font_size=10, line_height=1.0, color="#ffffff")
    for description in described:
        tree.render(description)
        tree.lay_out()
    return shown(tree, *keys)


def test_a_reading_lined_up_by_its_baseline_stands_as_in_a_new_tree_when_what_is_over_it_changes(instrument):
    def panel(status):
        reading = row(text("12", font_size=24), box(text("km per hour", key="unit"), padding=2), align_items="baseline",
                      gap=4)
        return row(box(text(status), reading, padding=6), box(text("main"), flex_grow=1), gap=6)

    kept = left_showing(instrument, [panel("signal one"), panel("signal two")], ["unit"])
    assert kept == left_showing(instrument, [panel("signal two")], ["unit"])
    assert kept[0][0][3] == 10


@pytest.mark.parametrize("display", ["flex", "grid", "block"])
def test_a_text_paints_the_lines_its_box_was_measured_for_in_a_parent_of_any_kind(instrument, display):
    # Four letters and a space come to 27.27, which 27.4 has room for and the 27 the box is rounded to has not.
    tree = Tree(320, 240, font_family=instrument, font_size=10.1, line_height=1.0)
    tree.render(box(text("aa aa", key="text"), display=display, width=27.4))
    placed = tree.find("text")
    assert tree.bounds("text")[2:] == (27, 11) and len(placed.text.lines) == 1


def test_a_text_in_columns_is_set_as_in_a_new_tree_when_its_box_becomes_a_block(instrument):
    def described(display):
        return box(text("aaa " * 40, key="text", column_count=2, column_gap=9.7), display=display, width=225.352)

    assert (left_showing(instrument, [described("grid"), described("block")], ["text"])
            == left_showing(instrument, [described("block")], ["text"]))


def test_a_grid_that_holds_nothing_is_as_tall_as_the_tracks_it_states_whatever_the_tree_held_before():
    def described(*children):
        return grid(*children, key="grid", grid_template_rows="20px 10px", gap=7)

    out = box(position="absolute", width=5, height=5)
    for before, after in [
        (None, described()),
        (None, described(out)),
        ([described(), out], described()),
        ([described(text("a")), out], described()),
        (described(text("a")), described()),
        (described(out), described()),
        (box(key="grid", height=9), described()),
    ]:
        tree = Tree(200, 100)
        if before is not None:
            tree.render(before)
            tree.lay_out()
        tree.render(after)
        assert tree.bounds("grid")[3] == 37, before
    # One that floats beside others is one as well.
    tree.render(box(box(float="left", width=5, height=5), described(), align_items="start"))
    assert tree.bounds("grid")[3] == 37


def test_a_text_out_of_the_flow_goes_as_what_it_was_in_is_hidden():
    def described(shown):
        held = [text("loose", position="absolute")] if shown else []
        return box(box(box(*held, key="around", position="relative" if shown else None), key="inner"), key="outer",
                   display=None if shown else "none")

    tree = Tree(120, 90)
    for shown in (True, False, True):
        tree.render(described(shown))
        tree.paint()
    fresh = Tree(120, 90)
    fresh.render(described(True))
    assert tree.paint().transcript() == fresh.paint().transcript()


@pytest.mark.parametrize("whose", ["its own", "that of the box it is in"])
def test_an_em_in_a_layout_setting_is_times_the_size_come_to_when_a_change_of_size_is_taken_back(whose):
    def described(size):
        own, around = (size, None) if whose == "its own" else (None, size)
        return box(box(box(width=8, height=8), key="held", font_size=own, padding="0.5em", width="6em", transition=0.3),
                   font_size=around)

    # The size is taken back at the frame after, while what is shown is still what was shown before.
    for sizes in ([20, 10], [10, 20, 10], [10, 20, 20, 10]):
        tree = Tree(200, 100, font_size=10)
        for number in range(60):
            tree.render(described(sizes[min(number, len(sizes) - 1)]))
            tree.update(number / 60)
        assert (tree.bounds("held"), tree.find("held").padding) == ((0, 0, 60, 18), (5, 5, 5, 5)), sizes


def test_a_layout_asked_for_while_a_text_is_set_says_what_was_raised_in_it_or_that_the_fonts_are_busy(instrument):
    class Refusing(Kind):
        name, measured = "refusing", True

        def measure(self, *given):
            raise KeyError("the sketch's own")

    class Around:
        """A flow that lays a tree out where it is asked for its next stretch."""

        width = 100.0

        def __init__(self, *children):
            self.children = children

        def band(self, *given, **named):
            Tree(100, 100, font_size=10, font_family=instrument).measure(box(*self.children))

    for children, raised in (((Element(Refusing()), text("x")), KeyError), ((text("x"),), RuntimeError)):
        with pytest.raises(raised, match="the sketch's own" if raised is KeyError else "the fonts are setting another"):
            typesetting.layout("abc def", flow=Around(*children), font_size=10, font_family=instrument)
