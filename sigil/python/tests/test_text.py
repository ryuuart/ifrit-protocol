import pytest

from sigil import Picture, text


def test_positions_count_characters_whatever_their_bytes(instrument):
    # The second character is two bytes long; the space and the letter
    # after it are still the third and fourth.
    layout = text.layout("a\u00e9 b", size=10, family=instrument)
    assert [glyph.character for glyph in layout.glyphs] == [0, 1, 2, 3]
    assert [round(glyph.advance, 3) for glyph in layout.glyphs[2:]] == [3.0, 6.0]
    assert layout.lines[0].start == 0 and layout.lines[0].end == 4


def test_a_width_breaks_lines_and_spans_restyle_ranges(instrument):
    broken = text.layout("aaaa bbbb cccc", size=10, width=60, family=instrument)
    assert [(line.start, line.end) for line in broken.lines] == [(0, 10), (10, 14)]
    spanned = text.layout("ab", size=10, spans=[(1, 2, {"size": 20})], family=instrument)
    assert [round(glyph.advance, 3) for glyph in spanned.glyphs] == [6.0, 12.0]


def test_a_style_property_that_does_not_exist_is_refused(instrument):
    with pytest.raises(ValueError, match="'colour' is not a text style property"):
        text.layout("a", colour="#fff", family=instrument)


def test_a_glyph_is_drawn_where_the_layout_put_it(instrument):
    layout = text.layout("ab", size=10, family=instrument)
    whole, single = Picture(), Picture()
    layout.draw(whole, (1, 0, 0, 1, 5, 7))
    for glyph in layout.glyphs:
        layout.draw_glyph(single, glyph, (1, 0, 0, 1, 5, 7))
    from sigil import render_cpu

    assert render_cpu(whole, 30, 30) == render_cpu(single, 30, 30)
