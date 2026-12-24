"""An initial: the letter that starts a text or a paragraph set several lines tall, with the lines beside it made shorter."""

import pytest

from sigil import text
from sigil.elements import Tree, box, rule, span
from sigil.elements import text as shown

from conftest import pixels

WORDS = "abb bb bb bb"


@pytest.fixture
def lines(instrument):
    """Where the lines of a text whose first letter is an initial start, a letter six wide and a line ten tall."""
    def of(initial, content=WORDS, **how):
        layout = text.layout(content, width=40, font_family=instrument, font_size=10,
                             spans=[(0, 1, dict(initial_letter=initial))], **how)
        return [line.left for line in layout.lines], layout
    return of


def test_an_initial_is_as_many_lines_tall_as_it_says_with_those_beside_it_shorter(lines, instrument):
    beside, two = lines(2)
    # The capitals are 0.7 of the size and its letter 0.6: ten and seven tall it is 24.3 in size, and 14.6 wide.
    room = pytest.approx(17 / 0.7 * 0.6)
    assert beside == [room, room, 0] and two.height == 30
    letter, *rest = two.glyphs
    # It stands on the second line, whatever size its span states, and is the first character of the text still.
    assert (letter.x, letter.y, letter.character, letter.advance) == (0, two.lines[1].baseline, 0, room)
    assert [glyph.character for glyph in rest][:3] == [1, 2, 3] and rest[0].y == two.lines[0].baseline
    sized = text.layout(WORDS, width=40, font_family=instrument, font_size=10,
                        spans=[(0, 1, dict(initial_letter=2, font_size=60))])
    assert sized.glyphs == two.glyphs
    assert lines(3)[0][:3] == [pytest.approx(27 / 0.7 * 0.6)] * 3
    assert lines("normal")[0] == [0, 0] and lines("normal")[1].glyphs[0].advance == 6


def test_an_initial_stands_on_the_line_it_names(lines):
    for value, on, shorter in ((2, 1, 2), ("2", 1, 2), ("2 drop", 1, 2), ("2 2", 1, 2), ("2 raise", 0, 1), ("2 1", 0, 1)):
        beside, layout = lines(value)
        assert layout.glyphs[0].y == layout.lines[on].baseline, value
        assert [left > 0 for left in beside] == [index < shorter for index in range(len(beside))], value
    # One that rises over the first line has that line lower.
    assert lines("2 raise")[1].lines[0].baseline == lines(2)[1].lines[0].baseline + 10


@pytest.mark.skipif(not text.installed("Georgia"), reason="a face whose A has slanting sides is wanted")
def test_the_lines_beside_an_initial_go_by_its_shape_where_that_is_asked():
    def left(wrap):
        layout = text.layout("Abb bb bb bb bb bb bb", width=60, font_family="Georgia", font_size=10,
                             spans=[(0, 1, dict(initial_letter=3))], initial_letter_wrap=wrap)
        return [line.left for line in layout.lines[:3]]

    square, first, every = left("none"), left("first"), left("all")
    assert square[0] == square[1] == square[2]
    # An A is narrow at its head and as wide as its room at its foot.
    assert first[0] < square[0] and first[1:] == square[1:]
    assert every[0] == first[0] < every[1] < every[2] == square[2]


def test_an_initial_is_of_a_span_and_is_refused_where_it_is_written(lines):
    for wrong in (0.5, "x", "3 up", "0"):
        with pytest.raises(ValueError, match=f"'{wrong}' is not an 'initial_letter': use normal, or how many lines tall it is"):
            lines(wrong)
        with pytest.raises(ValueError, match=f"'initial_letter': '{wrong}' is not an 'initial_letter'"):
            span("a", initial_letter=wrong)
    for wrong in ((3, 2), True):
        with pytest.raises(TypeError, match="'initial_letter' takes how many lines tall it is, such as 3, or that and the line"):
            span("a", initial_letter=wrong)


def test_a_word_of_a_span_alone_is_refused_on_an_element_and_by_a_rule_saying_that_a_span_states_it():
    for name, value in dict(initial_letter=3, vertical_align="super").items():
        for described, sheet, kind in ((shown("a", **{name: value}), (), "text"), (box(**{name: value}), (), "box"),
                                       (box(padd=2, **{name: value}), (), "box"),
                                       (shown("a", classes="a"), [rule(".a", **{name: value})], "text")):
            with pytest.raises(TypeError) as refused:
                Tree(20, 20, stylesheet=sheet).render(described)
            assert str(refused.value).endswith(
                f"'{name}' is of a span and the text it is in, and a {kind} does not state it under BoxLayout: a span "
                f"among the parts of a text does, such as text(span('a', {name}=...), 'b')")


def test_a_tree_shows_an_initial_as_a_layout_has_it_and_a_tree_kept_as_a_new_one(lines, instrument):
    words = lambda value, **own: shown(span(WORDS[0], initial_letter=value, **own), WORDS[1:], width=40, key="text")
    described = [words(2), words(3), words("2 raise"), words(2, color="#ff0000"), words(2, font_weight=700),
                 words("normal"), box(words(2), initial_letter_wrap="all")]
    seen, kept = [], Tree(60, 80, font_family=instrument, font_size=10, color="#ffffff")
    for each in described:
        fresh = Tree(60, 80, font_family=instrument, font_size=10, color="#ffffff")
        for tree in (kept, fresh):
            tree.render(each)
        assert kept.bounds("text") == fresh.bounds("text") and pixels(kept) == pixels(fresh)
        seen.append(pixels(kept))
    # The letters of the instrument are square, so no line goes by the shape of one.
    assert [seen.index(each) for each in seen[:4]] == [0, 1, 2, 3] and seen[6] == seen[0]
    kept.render(words(2))
    assert kept.find("text").text.glyphs == lines(2)[1].glyphs and kept.bounds("text")[3] == 30
