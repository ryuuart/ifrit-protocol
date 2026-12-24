"""What is set small beside a text, rubies and emphasis marks, by sigil.text and in an element."""

import re

import pytest

from sigil import glyphs, signals, text
from sigil.elements import Tree, box, rule, ruby, span, var
from sigil.elements import text as shown

from conftest import pixels


@pytest.fixture
def set_in(instrument):
    """Sets a text at size 10 in the instrument: a letter is six wide, a space three, a line ten tall."""
    return lambda content, **how: text.layout(content, font_family=instrument, font_size=10, **how)


def rooms(layout):
    """Where each annotation stands: its line, its characters, then its left, its top, its width and its height."""
    return [tuple(round(value, 3) for value in annotation) for annotation in layout.annotations]


def starts(layout):
    return [round(glyph.x, 3) for glyph in layout.glyphs]


def test_a_ruby_is_set_beside_its_base_in_half_its_size_and_the_wider_gives_the_other_room(set_in):
    narrow = set_in("ab c", ruby=[(0, 2, "xy")])
    assert rooms(narrow) == [(0, 0, 2, 3, 0, 6, 5)] and starts(narrow) == [0, 6, 12, 15]
    assert isinstance(narrow.annotations[0], text.Annotation) and narrow.annotations[0].start == 0
    # The line is opened for it, and its letters are drawn with the layout but are none of its glyphs.
    assert (narrow.height, narrow.lines[0].baseline) == (15, 13)
    assert narrow.outline().bounds()[1] < 5 < set_in("ab c", line_height=1.5).outline().bounds()[1]
    # An annotation of eighteen opens a base of twelve, which stands in the middle, and leans half its size over a space.
    wide = set_in("ab c", ruby=[(0, 2, "xyzxyz")])
    assert rooms(wide) == [(0, 0, 2, 0, 0, 18, 5)] and starts(wide) == [3, 9, 15.5, 18.5]


def test_each_word_for_a_ruby_says_what_css_has_it_say_for_the_text_or_for_one(set_in):
    def of(width=2, **how):
        return rooms(set_in("ab c", ruby=[(0, 2, "xyzxyz"[:width])], **how))[0][2:4]

    side = lambda **how: [room[4] for room in rooms(set_in("ab", ruby=[(0, 2, "x"), (0, 2, "y")], **how))]
    # Two annotations of one base are over it and under it, the first nearest where they are on one side.
    assert side() == side(ruby_position="alternate") == [0, 15]
    assert side(ruby_position="over") == [5, 0] and side(ruby_position="under") == [10, 15]
    base = lambda align: starts(set_in("ab c", ruby=[(0, 2, "xyzxyz")], ruby_align=align))[:2]
    assert base("start") == [0, 6] and base("center") == base("space-around") == base("space-between") == [3, 9]
    beside = lambda overhang: rooms(set_in("a b c", ruby=[(2, 3, "xyzxyz")], ruby_overhang=overhang))[0][3]
    assert beside("auto") == beside("spaces") == 6.5 and beside("none") == 9
    # A ruby's own style says it for that one, in the place of the text's.
    own = set_in("ab ab", ruby=[(0, 2, "x"), (3, 5, "x", dict(ruby_position="under"))])
    assert [room[4] for room in rooms(own)] == [0, 15]


def test_an_em_of_an_annotation_is_times_the_size_of_its_base_and_then_its_own(set_in):
    # The base is twenty in size: a quarter is five, whose letter is three wide and spaced by five.
    big = set_in("abc", spans=[(0, 2, dict(font_size=20))],
                 ruby=[(0, 2, "x", dict(font_size="0.25em", letter_spacing="1em"))])
    assert rooms(big)[0][5:] == (8, 5)
    # With no size stated its own is half of its base's.
    assert rooms(set_in("ab", ruby=[(0, 2, "xx", dict(letter_spacing="1em"))]))[0][5:] == (16, 5)
    assert rooms(set_in("ab", ruby=[(0, 2, "xx", dict(font_size=5, letter_spacing="1em"))]))[0][5:] == (16, 5)


def test_marks_stand_beside_the_characters_of_a_text_or_a_span_where_a_ruby_leaves_them_room(set_in):
    marked = set_in("ab cd", text_emphasis="'x'")
    # One run of marks for a line in one style, each mark over the middle of its letter, and none over the space.
    assert rooms(marked) == [(0, 0, 5, 1.5, 0, 24, 5)] and marked.height == 15
    assert starts(marked) == starts(set_in("ab cd"))
    assert rooms(set_in("ab", text_emphasis="'x'", text_emphasis_position="under"))[0][3:5] == (1.5, 10)
    assert rooms(set_in("ab cd", width=14, spans=[(3, 5, dict(text_emphasis="'x'"))])) == [(1, 3, 5, 1.5, 10, 9, 5)]
    assert rooms(set_in("ab", text_emphasis="'x'", ruby=[(0, 1, "y")])) == [(0, 0, 1, 1.5, 0, 3, 5), (0, 1, 2, 7.5, 0, 3, 5)]
    # Beside a column they are at its right unless the left is asked for.
    column = lambda **how: rooms(set_in("ab", writing_mode="vertical-rl", text_emphasis="'x'", **how))[0][3]
    assert column() == column(text_emphasis_position="over right") == 10 and column(text_emphasis_position="over left") == 0


def test_text_emphasis_states_the_mark_and_its_colour_in_either_order(instrument):
    drawn = lambda **how: _transcript(shown("ab", font_family=instrument, font_size=10, color="#ffffff", **how))
    red = drawn(text_emphasis_style="open dot", text_emphasis_color="#ff0000")
    assert drawn(text_emphasis="open dot #ff0000") == drawn(text_emphasis="#ff0000 dot open") == red
    assert "#ff0000" in red and "#ff0000" not in drawn(text_emphasis="open dot")
    # What it does not state is what it is unasked, stated before or not, and a word after it is over it.
    assert drawn(text_emphasis_color="#ff0000", text_emphasis="open dot") == drawn(text_emphasis="open dot")
    assert drawn(text_emphasis="open dot", text_emphasis_color="#ff0000") == red
    assert drawn(text_emphasis="none") == drawn(text_emphasis="#ff0000") == drawn()
    assert span("a", text_emphasis="dot").style == {"text_emphasis_style": "dot", "text_emphasis_color": "currentcolor"}
    assert rule(".a", text_emphasis="dot #ff0000").declared["text_emphasis_color"] == "#ff0000"


def _transcript(described) -> str:
    tree = Tree(120, 60, align_items="start")
    tree.render(described)
    return tree.paint().transcript()


def test_what_is_beside_a_text_is_refused_where_it_is_written(instrument):
    refused = [
        (dict(ruby=[(0, 1)]), TypeError, "'ruby' takes a list of what is set beside parts of the text"),
        (dict(ruby=[(0, 1, "a", "b")]), TypeError, "'ruby' takes a list of what is set beside parts of the text"),
        (dict(ruby_position="right"), ValueError, "'right' is not a 'ruby_position': use alternate, over or under"),
        (dict(ruby_align="end"), ValueError, "'end' is not a 'ruby_align': use space-around, space-between, center or start"),
        (dict(ruby_overhang="kana"), ValueError, "'kana' is not a 'ruby_overhang': use auto, spaces or none"),
        (dict(text_emphasis="blue red"), ValueError, "'blue red' is not a 'text_emphasis': use none, or a mark"),
        (dict(text_emphasis="star"), ValueError, "'star' is not a 'text_emphasis_style': use none, or one of dot"),
        (dict(text_emphasis_position="left"), ValueError, "'left' is not a 'text_emphasis_position': use over or under"),
        (dict(text_emphasis_color="nope"), ValueError, "nope"),
    ]
    beside = "is not of the annotation of a ruby, which is one line by itself with nothing beside it"
    for name, value in dict(vertical_align="sub", initial_letter=2, text_emphasis="dot", white_space="pre",
                            text_indent=3).items():
        refused.append((dict(ruby=[(0, 1, "a", {name: value})]), ValueError, beside))
    for how, error, sentence in refused:
        with pytest.raises(error, match=re.escape(sentence)):
            text.layout("ab", font_family=instrument, **how)
    for name, value in dict(vertical_align="sub", initial_letter=2, text_emphasis="dot", white_space="pre").items():
        with pytest.raises(TypeError, match=f"'{name}' {beside}: a span round the ruby states it"):
            ruby("a", "b", **{name: value})
    with pytest.raises(TypeError, match="'text_indent' is of a whole text and its lines"):
        ruby("a", "b", text_indent=3)
    with pytest.raises(TypeError, match="the annotation of a ruby is one text in one style"):
        ruby("a", span("b"))
    with pytest.raises(TypeError, match="'move' paints a text piece by piece, and the annotation of a ruby belongs to no"):
        shown("a", span(ruby("b", "c")), move=lambda piece: glyphs.Move())


def test_a_ruby_among_the_parts_of_a_text_is_what_a_layout_makes_of_it(instrument):
    tree = Tree(200, 200, font_family=instrument, font_size=10, line_height=1, align_items="start")
    tree.render([shown(ruby("ab", "xy"), " c", key="plain"),
                 shown("c ", ruby(span("ab", font_size="2em"), "x", font_size="0.25em", letter_spacing="1em"), key="sized"),
                 shown(ruby(ruby("ab", "x"), "y"), key="twice"),
                 shown(ruby(["a", 1], ["x", None, 2]), key="lists")])
    of = lambda key: tree.find(key).text
    how = dict(font_family=instrument, font_size=10, line_height=1)
    assert rooms(of("plain")) == rooms(text.layout("ab c", ruby=[(0, 2, "xy")], **how))
    assert rooms(of("sized"))[0][5:] == (8, 5) and tree.bounds("sized")[3] == 25
    assert [room[4] for room in rooms(of("twice"))] == [0, 15]
    assert of("lists").text == "a1" and rooms(of("lists"))[0][5] == 5.5
    # One is told from another by its base and its annotation, and written out as it is made.
    assert ruby("a", "b") == ruby("a", "b") != ruby("a", "c") and ruby("a", "b") != span("a")
    assert repr(ruby("a", "b", color="#fff")) == "ruby('a', 'b', color='#fff')"
    assert repr(ruby(["a", span("b")], "c")) == "ruby(['a', span('b')], 'c')"
    # With nothing to stand beside, or nothing to say, it is the text of its base.
    assert shown(ruby("ab", None)) == shown("ab") and shown("ab", ruby("", "x")) == shown("ab")


def test_a_ruby_follows_the_signals_in_its_base_its_annotation_and_its_style(instrument):
    base, reading, side = signals.signal("ab"), signals.signal("x"), signals.signal("over")
    tree = Tree(100, 60, font_family=instrument, font_size=10, align_items="start")
    tree.render(shown(ruby(base, reading, ruby_position=side), key="text"))
    read = lambda: (tree.find("text").text.text, *rooms(tree.find("text").text)[0][4:])
    assert read() == ("ab", 0, 3, 5)
    reading.set("xyz")
    assert read() == ("ab", 0, 9, 5)
    base.set("abc")
    side.set("under")
    assert read() == ("abc", 10, 9, 5)


def test_a_tree_kept_shows_what_is_beside_its_text_as_a_new_one_does(instrument):
    words = lambda **own: shown("aa ", ruby("bb", "xyxyx", **own), " cc dd ", span("ee", color="#00ff00"), " ff", width=30)
    described = [words(), words(color="#ff0000"), words(color="#ff0000", font_size="0.8em"),
                 words(font_size="0.8em", ruby_position="under"),
                 *(box(words(), **{name: value}) for name, value in [
                     ("ruby_position", "under"), ("ruby_align", "start"), ("ruby_overhang", "none"), ("color", "#0000ff"),
                     ("text_emphasis", "dot"), ("text_emphasis", "'x' #ff0000"), ("text_emphasis_color", "#ff0000")]),
                 box(words(), text_emphasis="'x'", text_emphasis_position="under"),
                 shown(span("aa ", ruby("bb", "xx"), color="#ff0000")), shown(span("aa ", ruby("bb", "xx"), color="#00ff00")),
                 shown("aa bb")]
    seen, kept = [], Tree(60, 120, font_family=instrument, font_size=10, color="#ffffff")
    for each in described:
        fresh = Tree(60, 120, font_family=instrument, font_size=10, color="#ffffff")
        for tree in (kept, fresh):
            tree.render(each)
        assert kept.paint().transcript() == fresh.paint().transcript() and pixels(kept) == pixels(fresh)
        seen.append(pixels(kept))
    # A word that says nothing of a text with no marks is the one that changes nothing.
    assert [seen.index(each) for each in seen] == [index if index != 10 else 0 for index in range(len(seen))]


def test_lines_parted_from_a_text_have_what_is_beside_them(instrument):
    tree = Tree(100, 100, font_family=instrument, font_size=10, line_height=1)
    tree.render([shown(ruby("aa", "x"), " bb ", ruby("cc", "yy"), flow_into="story", width=14),
                 shown(key="one", flow_from="story", width=14, height=26), shown(key="two", flow_from="story", width=14, height=40)])
    one, two = tree.find("one").text, tree.find("two").text
    assert rooms(one) == [(0, 0, 2, 4.5, 0, 3, 5)] and [room[:3] for room in rooms(two)] == [(0, 6, 8)]
    assert one.outline().bounds()[1] < 5


def test_the_marks_of_a_text_change_their_colour_little_by_little_and_a_variable_holds_no_two_words(instrument):
    tree = Tree(60, 40, font_family=instrument, font_size=10, color="#000000", align_items="start")
    described = lambda ink: shown("ab", key="text", transition="all 1s linear", text_emphasis="dot", text_emphasis_color=ink)
    tree.render(described("#000000"))
    tree.update(0.0)
    tree.render(described("#ffffff"))
    tree.update(1.0)
    tree.update(1.5)
    assert tree.find("text").inherited["text_emphasis_color"] == pytest.approx((0.5, 0.5, 0.5, 1.0))
    with pytest.raises(TypeError, match="'text_emphasis' states two declarations, and which a variable holds is not known "
                                        "here: take it in 'text_emphasis_style' or in 'text_emphasis_color'"):
        shown("a", text_emphasis=var("mark"))
    tree.render(shown("ab", text_emphasis_style=var("mark"), variables=dict(mark="dot"), key="text"))
    assert len(tree.find("text").text.annotations) == 1
