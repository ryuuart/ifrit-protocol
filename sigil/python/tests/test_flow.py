"""What CSS says of text beside a float, round a shape, in columns and through a chain of elements, and the tree keeps."""

import pytest

from sigil import Path
from sigil import text as typesetting
from sigil.elements import Tree, box, grid, row, rule, span, text

from conftest import boxed

WORDS = "aaa " * 40


@pytest.fixture
def tree(instrument):
    # A word and the space after it advance 21, and a line is 10 tall.
    return Tree(200, 400, font_family=instrument, font_size=10, line_height=1.0)


def starts(tree, key):
    return [(round(line.left, 1), line.top) for line in tree.find(key).text.lines]


def floated(**declared):
    return box(**{"key": "float", "float": "left", "width": 40, "height": 25, **declared})


def test_text_after_a_float_runs_beside_its_margin_box_and_on_beneath_it(tree):
    tree.render(box(floated(margin=(0, 5, 5, 0)), text(WORDS, key="text"), key="held"))
    assert tree.bounds("float") == (0, 0, 40, 25) and tree.bounds("text")[:3] == (0, 0, 200)
    assert starts(tree, "text") == [(45, 0), (45, 10), (45, 20), (0, 30), (0, 40), (0, 50)]
    tree.render(box(floated(float="right"), text(WORDS, key="text"), key="held"))
    assert tree.bounds("float") == (160, 0, 40, 25)
    lines = tree.find("text").text.lines
    assert all(line.left == 0 for line in lines) and lines[2].width <= 160 < lines[3].width


def test_a_box_holds_its_floats_and_clear_goes_below_them(tree):
    for display, gap in (("flex", 10), ("block", 0)):
        tree.render(box(text("a", key="above"), floated(), floated(key="second", height=15),
                        floated(key="third", float="right", width=30, height=60), text("aaa", key="text"),
                        text("b", key="left", clear="left"), text("c", key="both", clear="both"),
                        floated(key="last", height=30), key="held", display=display, gap=gap, padding=3))
        top = 13 + gap
        assert [tree.bounds(key)[:2] for key in ("float", "second", "third", "text")] == [
            (3, top), (43, top), (167, top), (3, top)]
        assert tree.bounds("left")[1] == top + 25 and tree.bounds("both")[1] == max(top + 60, top + 35 + gap)
        assert tree.bounds("last")[1] == tree.bounds("both")[1] + 10 + gap
        assert tree.bounds("held")[3] == tree.bounds("last")[1] + 33
    # In a row a float is a child like the rest.
    tree.render(row(text("aaa", key="text"), floated(), key="held", align_items="start"))
    assert tree.bounds("float") == (18, 0, 40, 25)


def test_a_float_beside_one_that_still_stands_is_beside_it(tree):
    tree.render(box(floated(height=50), text("a", key="text"), floated(key="second", height=10)))
    assert tree.bounds("second") == (40, 10, 40, 10)


def test_floats_the_box_is_too_narrow_for_go_on_beneath_the_first(tree):
    for side, lefts in (("left", [0, 90, 0]), ("right", [110, 20, 110])):
        tree.render(box([floated(key=index, float=side, width=90) for index in range(3)], text(WORDS, key="text")))
        assert [tree.bounds(index)[:2] for index in range(3)] == list(zip(lefts, (0, 0, 25)))


def test_text_follows_the_outside_shape_of_a_float_on_the_side_it_is_on(tree):
    table = [
        # The shape, then where the first four lines start beside a float 40 by 40 with a margin of 10 on its right.
        (dict(), [50, 50, 50, 50]),
        (dict(shape_outside="border-box"), [40, 40, 40, 40]),
        (dict(shape_outside="border-box", border_radius=20), [37.3, 40, 40, 37.3]),
        (dict(shape_outside="circle(50%) border-box"), [37.3, 40, 40, 37.3]),
        (dict(shape_outside="ellipse(20px 20px at 20px 20px)"), [37.3, 40, 40, 37.3]),
        (dict(shape_outside="inset(10px 25px 10px 0)"), [0, 25, 25, 0]),
        (dict(shape_outside="polygon(0 0, 40px 0, 0 40px)"), [40, 30, 20, 10]),
        (dict(shape_outside=Path.polygon([(0, 0), (1, 0), (0, 1)])), [40, 30, 20, 10]),
        (dict(shape_outside=lambda width, height: Path.rect(10, 0, width / 4, height)), [20, 20, 20, 20]),
        # A margin round the shape reaches no further than the element's own.
        (dict(shape_outside="border-box", shape_margin="0.5em"), [45, 45, 45, 45]),
        (dict(shape_outside="border-box", shape_margin=30), [50, 50, 50, 50]),
    ]
    for declared, expected in table:
        tree.render(box(floated(height=40, margin_right=10, **declared), text(WORDS, key="text")))
        # A line starts where the shape is widest beside it, read a unit at a time.
        assert [left for left, _ in starts(tree, "text")[:4]] == pytest.approx(expected, abs=1.05), declared


def test_text_runs_round_an_element_out_of_the_flow_on_the_sides_it_says(tree):
    def described(wrap_flow, left=80, **declared):
        return box(text(WORDS, key="text"), box(key="stone", position="absolute", left=left, top=10, width=40,
                                                height=10, wrap_flow=wrap_flow, **declared), position="relative")

    for wrap_flow, expected in (("auto", [0]), ("both", [0, 120]), ("start", [0]), ("end", [120]), ("clear", [])):
        tree.render(described(wrap_flow))
        assert [left for left, top in starts(tree, "text") if top == 10] == expected, wrap_flow
    tree.render(described("start"))
    assert tree.find("text").text.lines[1].width <= 80
    # Moved off the text, it leaves the text as it was.
    tree.render(described("both", left=300))
    assert [left for left, top in starts(tree, "text") if top == 10] == [0]


def upright(tree, mode, *around, height=50, count=20, **declared):
    """A text of Han characters in columns, each character ten long and each column twenty across, beside elements."""
    tree.render(box(*around, text("\u4e2d" * count, key="text", writing_mode=mode, height=height, line_height=2.0,
                                  font_family="Sigil Instrument Han Sans", **declared), position="relative"))
    return [(line.left, line.top, line.end - line.start) for line in tree.find("text").text.lines]


def test_the_columns_of_a_vertical_text_start_beneath_a_float_and_follow_its_shape(tree):
    beside, opposite = floated(height=20), floated(float="right", height=20)
    assert upright(tree, "vertical-lr", beside, count=16) == [(0, 20, 3), (20, 20, 3), (40, 0, 5), (60, 0, 5)]
    assert upright(tree, "vertical-rl", opposite, count=16) == [(60, 20, 3), (40, 20, 3), (20, 0, 5), (0, 0, 5)]
    # The box is ten columns wide, so eight of them pass before those at its other side come to the float.
    assert upright(tree, "vertical-rl", beside, count=46) == [
        *((left, 0, 5) for left in range(180, 20, -20)), (20, 20, 3), (0, 20, 3)]
    # Under a triangle that is deepest at the left, each column reaches as high as the shape is there.
    corner = floated(width=40, height=40, shape_outside="polygon(0 0, 40px 0, 0 40px)")
    assert [round(top) for _, top, _ in upright(tree, "vertical-lr", corner)[:3]] == [40, 20, 0]


def test_a_vertical_text_is_above_and_beneath_an_element_out_of_the_flow_as_it_says(tree):
    def stone(wrap_flow, **declared):
        return box(key="stone", position="absolute", left=0, top=20, width=20, height=10, wrap_flow=wrap_flow, **declared)

    for wrap_flow, first in (("auto", [(0, 5)]), ("both", [(0, 2), (30, 2)]), ("start", [(0, 2)]), ("end", [(30, 2)]),
                             ("clear", [])):
        for shape in ({}, dict(shape_outside="border-box")):
            lines = upright(tree, "vertical-lr", stone(wrap_flow, **shape))
            assert [(top, long) for left, top, long in lines if left == 0] == first, wrap_flow
    # One text beside it runs across and the other down, and each goes by its own two sides.
    across = text("aaa " * 12, key="across", position="absolute", left=0, top=0, width=100)
    lines = upright(tree, "vertical-lr", across, stone("end", shape_outside="border-box"))
    assert lines[0] == (0, 30, 2)
    assert [left for left, _ in starts(tree, "across")] == [0, 0, 20, 0]
    # The text is measured in what is left of it, and stays so however often it is asked.
    before = tree.bounds("text")
    tree.lay_out()
    assert tree.bounds("text") == before


def test_a_vertical_text_does_not_go_on_from_one_element_to_the_next(tree):
    with pytest.raises(ValueError, match="a text whose writing_mode is 'vertical-rl' does not flow into 'story'"):
        tree.render(text("\u4e2d", writing_mode="vertical-rl", flow_into="story"))
        tree.lay_out()


def test_columns_share_the_width_and_are_as_near_one_height_as_the_lines_divide(tree):
    table = [
        # What is stated of 30 words, how many columns that is, and how tall the text comes to.
        (dict(column_count=3, column_gap=10), 3, 40),
        (dict(column_width=60, column_gap=10), 3, 40),
        (dict(column_width="6em", column_count=2, column_gap=10), 2, 40),
        (dict(column_count=2), 2, 40),
        (dict(column_count="auto"), 1, 40),
    ]
    for declared, count, height in table:
        tree.render(box(text("aaa " * 30, key="text", **declared)))
        lefts = sorted({left for left, _ in starts(tree, "text")})
        gap = 10
        assert lefts == [index * ((200 + gap) / count) for index in range(count)], declared
        assert tree.bounds("text")[3] == height, declared


def test_columns_in_a_room_of_a_stated_height_are_even_or_filled_in_turn_and_go_on_past_its_edge(tree):
    def columns(words, **declared):
        tree.render(box(text("aaa " * words, key="text", column_count=2, column_gap=10, height=40, **declared)))
        lefts = [left for left, _ in starts(tree, "text")]
        return {left: lefts.count(left) for left in lefts}

    # Four words to a line.
    assert columns(16) == {0: 2, 105: 2}
    assert columns(16, column_fill="auto") == {0: 4}
    assert columns(40) == {0: 4, 105: 4, 210: 2}
    # Text with an end of its own ends there.
    assert columns(40, text_overflow="ellipsis") == {0: 4, 105: 4}


def test_a_text_flows_through_the_elements_that_take_it_in_order_each_from_where_the_last_ended(tree):
    def described(height, words=WORDS):
        return [text(words, key="source", flow_into="story"),
                text(key="one", flow_from="story", width=60, height=height),
                text(key="two", flow_from="story", width=80, height=20), text(key="rest", flow_from="story")]

    for height, words in ((30, 9), (50, 15), (0, 0)):
        tree.render(described(height))
        shown = [tree.find(key).text for key in ("one", "two", "rest")]
        assert [part.overflow_start for part in shown[:3]] == [words * 4, words * 4 + 24, None]
        assert [part.lines[0].start for part in shown[1:]] == [words * 4, words * 4 + 24]
        assert [part.lines[0].top for part in shown[1:]] == [0, 0]
        # The last, which states no height, is as tall as what is left for it.
        assert tree.bounds("rest")[3] == shown[2].height == 10 * len(shown[2].lines)
    # The text itself takes no room where it is written.
    assert tree.bounds("source")[2:] == (0, 0)


def test_the_ground_of_a_span_is_behind_the_lines_an_element_shows_and_a_text_with_none_is_recorded_once(tree):
    def recorded(*words):
        tree.render([text(*words, WORDS, key="one", flow_into="story", flow_from="story", height=20),
                     text(key="two", flow_from="story")])
        return [line.strip() for line in tree.paint().transcript().splitlines()]

    plain, grounded = recorded("aaa "), recorded(span("aaa ", background="#ffcc33"))
    # Each element shows its lines through a cut of its own.
    assert sum(line.startswith("layer clip") for line in plain) == 2
    ground = next(index for index, line in enumerate(grounded) if "#ffcc33" in line)
    assert ground < next(index for index, line in enumerate(grounded) if line.startswith("glyphs"))


def test_a_text_that_flows_into_a_flow_it_also_shows_is_the_first_to_show_it(tree):
    tree.render([text(WORDS, key="one", flow_into="story", flow_from="story", height=20, text_overflow="ellipsis"),
                 text(key="two", flow_from="story", height=20, column_count=2, column_gap=10)])
    assert starts(tree, "one") == [(0, 0), (0, 10)]
    assert starts(tree, "two") == [(0, 0), (0, 10), (105, 0), (105, 10)]
    assert tree.find("two").text.overflow_start is not None
    # Once it is no longer sent anywhere it is its own again.
    tree.render([text(WORDS, key="one")])
    assert len(tree.find("one").text.lines) == 5


def test_no_line_of_a_paragraph_is_left_alone_at_a_break_unless_it_may_be(tree):
    # Two words to a line: paragraphs of 3, 4 and 2 lines.
    words = "\n".join(" ".join(["aaa"] * count) for count in (6, 8, 4))
    table = [
        # The height of the first room, what is stated, and how many lines it then holds.
        (40, {}, 3),
        (40, dict(orphans=1), 4),
        (60, {}, 5),
        (60, dict(widows=1), 6),
        (60, dict(widows=3), 3),
        (70, {}, 7),
        (80, {}, 7),
        (80, dict(orphans=1, widows=1), 8),
        # A room of one line holds it all the same.
        (10, {}, 1),
    ]
    for height, declared, lines in table:
        tree.render([text(words, flow_into="story", flow_from="story", key="one", width=45, height=height, **declared),
                     text(flow_from="story", key="two", width=45)])
        assert len(tree.find("one").text.lines) == lines, (height, declared)
        assert len(tree.find("two").text.lines) == 9 - lines
        assert tree.bounds("two")[3] == 10 * (9 - lines)
        tree.render(text(words, key="columns", width=100, column_count=2, column_gap=10, column_fill="auto",
                         height=height, **declared))
        assert [left for left, _ in starts(tree, "columns")].count(0) == lines, (height, declared)


@pytest.mark.parametrize("gap", [0, 0.5, 1, 2, 40])
def test_no_line_is_left_alone_between_columns_however_near_they_stand(tree, gap):
    def held(lines, **declared):
        """How many lines each of two columns holds of paragraphs of so many lines, two words to a line."""
        words = "\n".join(" ".join(["aaa"] * (count * 2)) for count in lines)
        tree.render(text(words, key="columns", width=90 + gap, column_count=2, column_gap=gap, **declared))
        tops = [line.top for line in tree.find("columns").text.lines]
        # The second column begins where a line stands at the head again.
        return tops.index(0.0, 1), len(tops) - tops.index(0.0, 1)

    # One more line has room in the first column than is kept there.
    for height, declared, lines in [(40, {}, (3, 6)), (60, {}, (5, 4)), (80, {}, (7, 2)), (60, dict(widows=3), (3, 6)),
                                    (40, dict(orphans=1), (4, 5)), (60, dict(widows=1), (6, 3))]:
        assert held((3, 4, 2), column_fill="auto", height=height, **declared) == lines, (height, declared)
    # Even columns would be of four lines each, the last of the first or the first of the second alone.
    assert held((3, 3, 2)) == (3, 5)
    assert held((5, 3)) == (5, 3)
    assert held((3, 3, 2), orphans=1) == (4, 4)
    assert held((5, 3), widows=1) == (4, 4)
    # What starts outside its column, a mark that hangs or an indent below nothing, is a line of that column.
    for outside in (dict(text_indent="-15px"), dict(hanging_punctuation="first")):
        tree.render(text("(" + "\n".join(" ".join(["aaa"] * count) for count in (6, 8, 4)), key="columns",
                         width=100 + gap, column_count=2, column_gap=gap, column_fill="auto", height=60, **outside))
        lines = tree.find("columns").text.lines
        assert lines[0].left < 0
        assert [line.top for line in lines].index(0.0, 1) == 5, outside
    # A right-to-left word too long for its line starts in an earlier column, level here with the one line that holds.
    tree.render(text("aaa\naaaaaa aaaa aaa\na aaaaaa a", key="columns", direction="rtl", width=48 + 3 * gap,
                     column_count=4, column_gap=gap, column_fill="auto", height=20))
    paragraph = [line.top for line in tree.find("columns").text.lines if line.start >= 20]
    # Two lines of the last paragraph would have stood one at the foot of the third column and one in the fourth.
    assert paragraph[0] == 0, paragraph


def test_a_text_shown_elsewhere_is_painted_as_it_was_written_with_its_spans_and_lines(tree):
    def described(ink):
        return [text("aaa bbb ", span("ccc ddd", color="#ff0000", text_decoration="underline"), key="source",
                     flow_into="story", color=ink),
                text(key="one", flow_from="story", width=45, height=10, color="#0000ff"),
                text(key="two", flow_from="story", width=45, color="#0000ff")]

    tree.render(described("#00ff00"))
    first = tree.paint().transcript()
    assert first.count("#00ff00") and first.count("#ff0000") and "#0000ff" not in first
    tree.render(described("#ffffff"))
    second = tree.paint().transcript()
    assert "#00ff00" not in second and "#ffffff" in second


def test_nothing_is_set_again_while_no_text_and_no_box_it_runs_round_changes(tree, monkeypatch):
    settings = []
    set_at = typesetting.Paragraph._set
    monkeypatch.setattr(typesetting.Paragraph, "_set",
                        lambda paragraph, extent=None, flow=None: (settings.append(1), set_at(paragraph, extent, flow))[1])

    def described(fill, stone, gap=0):
        return box(floated(background=fill), text(WORDS, key="text"), text(WORDS, key="columns", column_count=2),
                   text(WORDS, flow_into="story"), text(flow_from="story", height=20), text(flow_from="story"),
                   box(key="stone", position="absolute", left=stone, top=0, width=20, height=20, wrap_flow="both"),
                   position="relative")

    tree.render(described("#fff", 100))
    tree.paint()
    settings.clear()
    tree.render(described("#000", 100))
    tree.paint()
    assert not settings
    # What moves sets only the text it reaches.
    tree.render(described("#000", 110))
    tree.paint()
    assert 0 < len(settings) <= 2


def test_what_flows_is_let_go_with_the_elements_that_said_it(tree):
    fresh = len(tree.layout._boxes)
    for _ in range(3):
        tree.render(box(floated(), text(WORDS, key="text", clear="left"), text(WORDS, flow_into="story"),
                        text(flow_from="story", key="shown")))
        tree.lay_out()
        tree.render([])
        tree.lay_out()
    flows = tree.layout._flows
    assert len(tree.layout._boxes) == fresh + 1
    assert not (flows._threads or flows._areas or flows._floats or flows._standoffs or flows._flowing)


def test_what_text_is_set_round_and_in_is_refused_where_it_cannot_be(tree):
    refused = [
        (lambda: box(float="middle"), "'float' takes one of none, left, right"),
        (lambda: box(wrap_flow="around"), "'wrap_flow' takes one of auto, both"),
        (lambda: box(shape_outside="circle(50%"), "'shape_outside' takes the name of a box"),
        (lambda: box(shape_outside="polygon(0 0, 1px 1px)"), "a polygon has three corners or more"),
        (lambda: box(shape_outside=3), "'shape_outside' takes the name of a box"),
        (lambda: box(shape_margin=-1), "'shape_margin' takes a length of zero or more"),
        (lambda: box(column_count=2), "'column_count' says how a text is set"),
        (lambda: text("a", column_count=1.5), "'column_count' takes a whole number of columns"),
        (lambda: text("a", orphans=0), "'orphans' takes a whole number of lines"),
        (lambda: text("a", column_width=0), "'column_width' takes a length above zero"),
        (lambda: text("a", flow_from=3), "'flow_from' takes the name of a flow"),
        (lambda: text("a", column_rule="1px wavy"), "'column_rule'"),
    ]
    for described, sentence in refused:
        with pytest.raises((TypeError, ValueError), match=sentence.replace("(", r"\(")):
            tree.render(described())
    tree.render([text("a", flow_into="story"), text("b", flow_into="story")])
    for _ in range(2):
        with pytest.raises(ValueError, match="two texts flow into 'story'"):
            tree.lay_out()


def test_a_column_rule_stands_in_the_middle_of_each_gap_between_columns_that_hold_text(tree):
    for words, count, rules in ((30, 3, 2), (1, 3, 0), (70, 7, 6)):
        described = dict(key="text", column_count=count, column_gap=13)
        tree.render(box(text("aaa " * words, **described)))
        plain = len(tree.paint().transcript().splitlines())
        tree.render(box(text("aaa " * words, column_rule="1px dashed #ff0000", **described)))
        assert tree.paint().transcript().count("#ff0000") == rules, (words, count)
        assert len(tree.paint().transcript().splitlines()) == plain + rules


def test_a_rule_states_what_flows_as_an_element_does(instrument):
    tree = Tree(200, 100, font_family=instrument, font_size=10, line_height=1.0,
                stylesheet=[rule(".figure", float="left", width=40, height=20),
                            rule(".body", column_rule="2px solid red")])
    tree.render(box(box(classes="figure"), text(WORDS, key="text", classes="body", column_count=2, column_gap=10)))
    assert starts(tree, "text")[0] == (40, 0)
    assert "#ff0000" in tree.paint().transcript()


def test_a_tree_described_many_times_flows_as_one_described_once(instrument):
    import random

    chance = random.Random(7)

    def child(index, depth=0):
        kind = chance.choice(["text", "text", "down", "float", "stone", "columns", "region", "block", "box"])
        key = f"{kind}{depth}{index}"
        words = "aaa " * chance.randint(1, 40)
        clear = chance.choice([None, None, "left", "right", "both"])
        if kind == "text":
            return text(words, key=key, clear=clear, text_align=chance.choice(["start", "center"]))
        if kind == "down":
            return text(words, key=key, clear=clear, writing_mode=chance.choice(["vertical-rl", "vertical-lr"]),
                        height=chance.choice([30, 55]), width=chance.choice([None, 90]))
        if kind == "columns":
            return text(words, key=key, column_count=chance.randint(1, 3), height=chance.choice([None, 30]))
        if kind == "region":
            return text(key=key, flow_from=chance.choice(["one", "two"]), height=chance.choice([None, 20, 35]))
        if kind in ("block", "box") and depth < 2:
            return box([child(each, depth + 1) for each in range(chance.randint(0, 4))], key=key, padding=3,
                       display="block" if kind == "block" else None, gap=chance.choice([None, 5]))
        shape = dict(width=chance.randint(5, 60), height=chance.randint(5, 40), margin=chance.randint(0, 6),
                     shape_outside=chance.choice([None, "circle()", "border-box"]), border_radius=chance.choice([0, 9]))
        if kind == "stone":
            return box(key=key, position="absolute", left=chance.randint(0, 150), top=chance.randint(0, 90),
                       wrap_flow=chance.choice(["both", "start", "end"]), **shape)
        return box(key=key, float=chance.choice(["left", "right"]), clear=clear, **shape)

    settled = dict(font_family=instrument, font_size=10, line_height=1.0)
    tree = Tree(240, 600, **settled)
    for _ in range(150):
        described = [text("bbb " * chance.randint(1, 60), key="source", flow_into="one"),
                     text("ccc " * 9, key="other", flow_into=chance.choice(["two", None])),
                     *(child(index) for index in range(chance.randint(0, 6)))]
        tree.render(described)
        fresh = Tree(240, 600, **settled)
        fresh.render(described)
        for one, other in zip(tree._walk(tree.root), fresh._walk(fresh.root), strict=True):
            assert boxed(one) == boxed(other), one
            if one.text is not None:
                assert one.text.lines == other.text.lines, one
        assert tree.paint().transcript() == fresh.paint().transcript()


def test_a_story_is_replaced_at_once_while_the_one_before_it_leaves(tree):
    page = lambda words, key: text(words, key=key, flow_into="story", flow_from="story", width=80, height=10,
                                   transition="1s linear", ending_style=dict(opacity=0, position="absolute"))
    rest = text(key="rest", flow_from="story", width=80)
    tree.render([page("aaa aaa aaa aaa aaa aaa", "first"), rest])
    tree.update(0.0)
    tree.lay_out()
    first = tree.find("first")
    lines = lambda placed: [line.start for line in placed.text.lines]
    assert lines(first) == [0] and lines(tree.find("rest")) == [12]
    had, bounds = lines(first), boxed(first)
    tree.render([page("b bbb", "second"), rest])
    for at in (0.0, 0.5):
        tree.update(at)
        tree.paint()
        assert lines(tree.find("second")) == [0] and lines(tree.find("rest")) == []
        assert lines(first) == had and boxed(first) == bounds
    # Described again before it has left, it is the first to show its own story again.
    tree.render([page("aaa", "first"), rest])
    assert tree.find("first") is first and lines(first) == [0]
    with pytest.raises(ValueError, match="two texts flow into 'story'"):
        tree.render([page("a", "first"), page("b", "second")])
        tree.lay_out()


def test_an_element_floats_where_it_would_whatever_its_position_was(tree):
    above = box(width=20, height=10)
    floating = floated(width=20, height=10, transition="1s", ending_style=dict(position="absolute", opacity=0))
    tree.render([above, floating])
    assert tree.bounds("float") == (0, 10, 20, 10)
    tree.render([above, floated(float=None, position="absolute", left=50)])
    assert tree.bounds("float")[0] == 50
    for between in (None, [above]):
        if between:
            tree.update(0.0)
            tree.render(between)
            tree.lay_out()
        tree.render([above, floating])
        tree.update(5.0)
        tree.update(9.0)
        assert tree.bounds("float") == (0, 10, 20, 10)


def test_an_element_in_the_flow_is_not_run_round(tree):
    described = lambda **declared: row(box(width=5, **declared), text("aaa", key="text"), key="held")
    found = []
    for declared in ({}, {"wrap_flow": "start"}):
        tree.render(described(**declared))
        for height in (400, 401, 400):
            tree.resize(200, height)
            found.append((tree.bounds("held"), tree.bounds("text")))
    assert len(set(found)) == 1


def test_texts_share_a_line_whether_or_not_one_stands_after_a_float_or_a_clear(tree):
    small = lambda **declared: text("aaa", key="small", **declared)
    table = {
        "alone": ([small()], 0),
        "after a float": ([floated(), small()], 0),
        "after a float at the right": ([floated(float="right"), small()], 0),
        "below a float": ([floated(), small(clear="both")], 25),
        "with nothing to clear": ([small(clear="both")], 0),
        "within a box after a float": ([floated(), box(small(), padding=3)], 3),
    }
    for elsewhere in (False, True):
        for name, (held, down) in table.items():
            for gap in (0, 4):
                other = box(floated(key="elsewhere")) if elsewhere else None
                tree.render([row(box(held, width=150, display="flex", gap=gap, key="held"),
                                 text("b", key="big", font_size=20), align_items="baseline"), other])
                lines = [tree.bounds(key)[1] + tree.find(key).text.baseline for key in ("small", "big")]
                assert lines[0] == pytest.approx(lines[1], abs=1.0), (name, gap, elsewhere)
                found = tree.bounds("small")[1] - tree.bounds("held")[1]
                assert found in (down, down + gap), (name, gap, elsewhere)


def test_an_element_that_no_longer_floats_stands_where_a_new_tree_puts_it(instrument):
    before = [text("a"), text("aaa aaa aaa aaa aaa", key="text", float="left")]
    after = [text("aaa aaa aaa aaa aaa", key="text")]
    kept, new = (Tree(97.3, 240, font_family=instrument, font_size=10, line_height=1.0) for _ in range(2))
    kept.render(before)
    assert kept.bounds("text")[1] == 10
    kept.render(after)
    new.render(after)
    assert kept.bounds("text") == new.bounds("text") == (0, 0, 97, 20)


def beside(*children, **declared):
    """A block that holds a float half a unit past whole ones, and what stands beside it."""
    return box(box(float="left", width=20.5, height=18.3), *children, **{"key": "beside", "display": "block", **declared})


@pytest.mark.parametrize("before, after", [
    ([beside(text("a", key="text"))], [beside(text("a", key="text", height="100%"))]),
    ([box(beside(text("tab here", key="text")))], [box(beside(text("tab here", key="text")), align_items="center")]),
    ([grid(beside(text("a", key="text")), grid_template_columns="1fr auto")],
     [grid(text("a"), beside(text("a", key="text"), text("a", float="left")), grid_template_columns="1fr auto")]),
])
def test_text_beside_a_float_settles_where_it_does_in_a_new_tree(instrument, before, after):
    kept, new = (Tree(320, 240, font_family=instrument, font_size=10, line_height=1.0) for _ in range(2))
    kept.render(before)
    kept.lay_out()
    for tree in (kept, new):
        tree.render(after)
    assert [kept.bounds(key) for key in ("text", "beside")] == [new.bounds(key) for key in ("text", "beside")]
    assert kept.paint().transcript() == new.paint().transcript()


def test_a_region_with_nothing_left_to_show_is_as_wide_as_in_a_new_tree_when_the_story_changes(instrument):
    def described(words):
        return row(text(flow_from="story", key="first"), text(words, flow_into="story"),
                   text(flow_from="story", key="second"))

    kept, new = (Tree(320, 240, font_family=instrument, font_size=10, line_height=1.0) for _ in range(2))
    kept.render(described("a"))
    kept.lay_out()
    for tree in (kept, new):
        tree.render(described("a b c d e"))
    assert [kept.bounds(key) for key in ("first", "second")] == [new.bounds(key) for key in ("first", "second")]
