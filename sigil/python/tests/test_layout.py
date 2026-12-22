"""What CSS says of where a box stands and how a length is written, and the box layout keeps."""

import pytest

from sigil import text as typesetting
from sigil.elements import Element, Kind, Span, Tree, box, grid, row, text
from sigil.elements.length import rewritten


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
    small, large = dict(key="small", size=12), dict(key="large", size=40)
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
        "with a larger span first": row(text(Span("a", size=30), " a", **small), text("a", **large),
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
    tree.render(row(box(key="block", width=10, height=50), text("a", key="words", size=20), align_items="baseline"))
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
        return row(box(text(words, key="small", size=12, writing_mode=writing_mode)), text("a", key="large", size=large),
                   align_items=alignment)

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


def test_the_lengths_a_text_is_set_by_are_written_as_any_length_is():
    words = "One two\nthree four"
    written = dict(indent="1.5em", paragraph_spacing="6pt", letter_spacing="0.1em", word_spacing="2px")
    plain = dict(indent=30, paragraph_spacing=8, letter_spacing=2, word_spacing=2)
    alone, expected = typesetting.layout(words, size=20, **written), typesetting.layout(words, size=20, **plain)
    assert (alone.lines, alone.width, alone.height) == (expected.lines, expected.width, expected.height)
    sized = typesetting.layout("One two", size="15pt", spans=[(0, 3, {"size": "2em", "letter_spacing": "0.1em"})])
    assert sized.width == typesetting.layout("One two", size=20, spans=[(0, 3, {"size": 40, "letter_spacing": 4})]).width
    with pytest.raises(ValueError, match="'2rem' is not a length for 'indent': a rem is times the size of a tree's root"):
        typesetting.layout("a", indent="2rem")

    tree = Tree(300, 200, size=10)
    tree.render(box(text(words, key="words", size=20, **written), text("a", key="rem", indent="2rem")))
    assert tree.find("words").text.lines == expected.lines
    assert tree.find("rem").text.lines[0].left == 20
    # An em follows the size of the type the text comes to inherit, with nothing stated of the text itself.
    for size in (20, 30):
        tree.render(box(text("a", key="words", indent="1em"), size=size))
        assert tree.find("words").text.lines[0].left == size
    for wrong in ("far", "-1em"):
        with pytest.raises(ValueError, match="'paragraph_spacing' takes a number of units from zero, such as 8, or text"):
            text("a", paragraph_spacing=wrong)
