import inspect
import math
import re
import sys

import pytest

import sigil
from sigil import Graphics, Path, Picture, text
from sigil.geometry import coefficients
from sigil.painter import Painter, sources


def test_positions_count_characters_whatever_their_bytes(instrument):
    # The second character is two bytes long; the space and the letter
    # after it are still the third and fourth.
    layout = text.layout("a\u00e9 b", font_size=10, font_family=instrument)
    assert [glyph.character for glyph in layout.glyphs] == [0, 1, 2, 3]
    assert [round(glyph.advance, 3) for glyph in layout.glyphs[2:]] == [3.0, 6.0]
    assert layout.lines[0].start == 0 and layout.lines[0].end == 4


def test_a_width_breaks_lines_and_spans_restyle_ranges(instrument):
    broken = text.layout("aaaa bbbb cccc", font_size=10, width=60, font_family=instrument)
    assert [(line.start, line.end) for line in broken.lines] == [(0, 10), (10, 14)]
    spanned = text.layout("ab", font_size=10, spans=[(1, 2, {"font_size": 20})], font_family=instrument)
    assert [round(glyph.advance, 3) for glyph in spanned.glyphs] == [6.0, 12.0]


def test_a_style_property_that_does_not_exist_is_refused(instrument):
    with pytest.raises(ValueError, match="'colour' is not a text style property: use one of font_family, font_size, font_weight"):
        text.layout("a", colour="#fff", font_family=instrument)


def test_the_style_properties_are_the_ones_the_extension_reads_and_it_reads_every_one(instrument):
    assert text.STYLE == tuple(sigil._native.Paragraph.STYLE)
    stated = {"font_family": instrument, "font_size": 12, "font_weight": 700, "font_style": "italic",
              "font_synthesis": "weight", "font_stretch": 1.0, "horizontal_scale": 0.9, "line_height": 1.5,
              "letter_spacing": 1, "word_spacing": 2, "font_variation_settings": '"wght" 650',
              "font_optical_sizing": "none", "font_kerning": "optical", "font_feature_settings": '"liga" 0',
              "text_spacing_trim": "space-all", "lang": "ja", "line_break": "loose",
              "text_orientation": "upright", "text_combine_upright": "digits 2", "font_smooth": "never",
              "font_variant_position": "super", "font_variant_caps": "small-caps",
              "font_variant_numeric": "oldstyle-nums ordinal", "font_variant_ligatures": "no-common-ligatures",
              "font_variant_east_asian": "jis78 ruby", "font_variant_emoji": "text", "text_transform": "uppercase",
              "color": "#ff0000", "text_decoration_line": "underline line-through", "text_decoration_style": "wavy",
              "text_decoration_color": "currentcolor", "text_decoration_thickness": "10%",
              "text_underline_offset": "0.1em", "text_underline_position": "under left",
              "text_decoration_skip_ink": "all",
              "no_line_start": "a", "no_line_end": "b", "hanging_punctuation": "last", "line_margin": (2, 3)}
    whole = {"no_line_start", "no_line_end", "hanging_punctuation", "line_margin"}
    assert set(stated) == set(text.STYLE)
    for name, value in stated.items():
        text.layout("ab", **{name: value})
        if name in whole:
            with pytest.raises(ValueError, match=f"'{name}' is of a whole text and its lines"):
                text.layout("ab", spans=[(0, 1, {name: value})])
        else:
            text.layout("ab", spans=[(0, 1, {name: value})])
    assert text.SPAN_STYLE == tuple(sigil._native.Paragraph.SPAN_STYLE) == ("vertical_align",)
    text.layout("ab", spans=[(0, 1, {"vertical_align": "super"})])
    with pytest.raises(ValueError, match="'vertical_align' is of a span and the text it is in: a whole text does not state it"):
        text.layout("ab", vertical_align="super")


def test_settings_that_cannot_be_read_whole_are_refused_and_normal_is_none(instrument):
    for name, written in (("font_feature_settings", "liga"), ("font_feature_settings", '"liga" 0, "tnum" maybe'),
                          ("font_variation_settings", '"wght"')):
        with pytest.raises(ValueError, match=f"'{written}' is not a list of {name.split('_')[1]} settings"):
            text.layout("ab", font_family=instrument, **{name: written})
    plain = text.layout("ffi", font_size=10, font_family=instrument)
    assert len(text.layout("ffi", font_size=10, font_family=instrument, font_feature_settings="normal",
                           font_variation_settings=" ").glyphs) == 1
    assert len(plain.glyphs) == 1


@pytest.mark.skipif(sys.platform != "darwin", reason="the interface face with an optical size axis is macOS's")
def test_the_optical_size_follows_the_size_of_the_type_unless_the_author_says(instrument):
    def width(size, **style):
        return text.layout("words set small", font_size=size, font_family="system-ui", **style).width

    # The face's smallest drawing is for 17 and its own is for 28.
    assert width(12) == width(12, font_variation_settings='"opsz" 17') > width(12, font_optical_sizing="none")
    assert width(12, font_variation_settings='"opsz" 28') == width(12, font_optical_sizing="none")
    # A span is set in the drawing for its own size.
    spanned = text.layout("ab", font_size=12, font_family="system-ui", spans=[(1, 2, {"font_size": 40})])
    alone = text.layout("b", font_size=40, font_family="system-ui", font_variation_settings='"opsz" 40')
    assert spanned.glyphs[1].advance == alone.glyphs[0].advance
    with pytest.raises(ValueError, match="'on' is not a way to size a face optically: use auto or none"):
        width(12, font_optical_sizing="on")


def _pen(width, height):
    pen = Graphics(width, height)
    pen.text_align("left", "top")
    return pen


def test_a_glyph_is_drawn_where_the_layout_put_it(instrument):
    from sigil import render_cpu

    han = f"'Sigil Instrument Han Sans', '{instrument}'"
    # Latin in a column lies on its side, which a glyph drawn alone keeps.
    for layout in (text.layout("ab", font_size=10, font_family=instrument),
                   text.layout("\u4e2dab", font_size=10, height=30, font_family=han, writing_mode="vertical-rl")):
        whole, single = _pen(30, 40), _pen(30, 40)
        whole.text(layout, 5, 7)
        for glyph in layout.glyphs:
            single.glyph(layout, glyph, 5, 7)
        assert render_cpu(whole.finish(), 30, 40) == render_cpu(single.finish(), 30, 40)


def test_every_glyph_knows_its_cluster_and_its_word(instrument):
    layout = text.layout("ab  ffi c", font_size=10, font_family=instrument)
    assert [glyph.word for glyph in layout.glyphs] == [0, 0, 0, 0, 1, 1, 2]
    # The ligature is one glyph of one cluster; white space counts with
    # the word before it.
    assert [[glyph.character for glyph in word] for word in layout.words] == [[0, 1, 2, 3], [4, 7], [8]]
    assert len(layout.clusters) == 7 and all(len(cluster) == 1 for cluster in layout.clusters)


def test_placed_at_rest_glyphs_draw_what_the_layout_draws(instrument):
    from sigil import render_cpu

    layout = text.layout("ab c", font_size=10, font_family=instrument)
    whole, placed = _pen(40, 30), _pen(40, 30)
    whole.text(layout, 5, 7)
    placed.glyphs(layout, [layout.rest(glyph) for glyph in layout.glyphs], 5, 7)
    assert render_cpu(whole.finish(), 40, 30) == render_cpu(placed.finish(), 40, 30)

    with pytest.raises(ValueError, match="run 0 has no glyph 9"):
        _pen(40, 30).glyphs(layout, [text.PlacedGlyph(0, 9, layout.rest(layout.glyphs[0]).transform)])


def test_a_span_keeps_the_colour_it_states_and_the_fill_paints_the_rest(instrument):
    def colours(pen):
        return [next(word for word in line.split() if word.startswith("#"))
                for line in pen.finish().transcript().splitlines() if "glyphs" in line or "fill rect" in line]

    layout = text.layout("abc", font_size=10, font_family=instrument, color="#00ff00",
                         spans=[(1, 2, {"color": "#ff0000", "text_decoration": "underline"})])
    whole = _pen(40, 12)
    whole.fill("#0000ff")
    whole.text(layout, 0, 0)
    # The paragraph's own colour gives way to the fill; the span's, and that of its underline, which is under
    # every letter, do not.
    assert colours(whole) == ["#ff0000", "#0000ff", "#ff0000", "#0000ff"]

    stroked = _pen(40, 12)
    stroked.no_fill()
    stroked.stroke("#0000ff")
    stroked.text(layout, 0, 0)
    assert colours(stroked) == ["#ff0000", "#0000ff", "#ff0000", "#0000ff"]

    # A glyph placed with a paint of its own is in that paint, whatever its span stated.
    placed = _pen(40, 12)
    placed.fill("#0000ff")
    at_rest = [layout.rest(glyph) for glyph in layout.glyphs]
    placed.glyphs(layout, at_rest + [at_rest[1]._replace(fill="#ffffff")])
    assert colours(placed) == ["#0000ff", "#ff0000", "#0000ff", "#ffffff"]


def test_an_outline_is_a_path_that_fills_where_the_glyphs_do(instrument):
    from sigil import render_cpu

    layout = text.layout("ab", font_size=20, font_family=instrument)
    drawn, outlined = _pen(40, 40), Picture()
    drawn.fill("#000")
    drawn.text(layout, 4, 4)
    outlined.fill(layout.outline(), "#000", (1, 0, 0, 1, 4, 4))
    report = sigil.compare_images(render_cpu(drawn.finish(), 40, 40), render_cpu(outlined, 40, 40))
    assert report["content"]["max"] <= 8 and report["clear"]["max"] == 0

    left, top, width, height = layout.outline(layout.glyphs[1]).bounds()
    assert 0 <= left < left + width <= 12 and top < 0 <= top + height + 0.01
    with pytest.raises(ValueError, match="by its run and index, or of the whole layout"):
        layout._native.outline(0)


def test_text_runs_on_both_sides_of_a_shape_cut_out_of_a_flow(instrument):
    # Words of three letters are eighteen wide and a space is three.
    flow = text.Flow(64).exclude(sigil.Path.rect(22, 0, 20, 10))
    layout = text.layout("aaa bbb ccc ddd eee fff ggg", font_size=10, line_height=1, flow=flow, font_family=instrument)
    assert [(line.left, line.top, line.start) for line in layout.lines] == [
        (0, 0, 0), (42, 0, 4), (0, 10, 8), (0, 20, 20)]
    assert layout.overflow_start is None

    short = text.layout("aaa bbb ccc", font_size=10, line_height=1, flow=text.Flow(20, 20), font_family=instrument)
    assert len(short.lines) == 2 and short.overflow_start == 8


def test_a_flow_can_be_anything_that_answers_for_a_band(instrument):
    class Staircase:
        """Each line starts ten further right than the one above it."""

        width = 50

        def band(self, top, height):
            return [(top, 50 - top)] if top < 30 else None

    layout = text.layout("aaa bbb ccc ddd eee fff", font_size=10, line_height=1, flow=Staircase(),
                         font_family=instrument)
    assert [(line.left, line.start) for line in layout.lines] == [(0, 0), (10, 8), (20, 16)]
    assert layout.overflow_start == 20

    class Broken:
        width = 60

        def band(self, top, height):
            raise KeyError("no such band")

    with pytest.raises(KeyError, match="no such band"):
        text.layout("aaa", font_size=10, flow=Broken(), font_family=instrument)


def test_text_on_a_path_is_turned_to_it_and_stops_at_its_end(instrument):
    layout = text.layout("abc", font_size=10, font_family=instrument)
    level = sigil.Path.line(100, 50, 200, 50)
    assert [tuple(round(value) for value in place.transform.coefficients[4:])
            for place in layout.on_path(level)] == [(100, 50), (106, 50), (112, 50)]
    down = sigil.Path.line(0, 0, 0, 13)
    turned = layout.on_path(down)
    assert len(turned) == 2
    assert [round(value, 6) for value in turned[0].transform.coefficients[:4]] == [0, 1, -1, 0]


def test_a_word_broken_at_a_line_end_shows_a_hyphen(instrument):
    broken = text.hyphenate("hyphenation")
    assert broken.split("\u00ad") == ["hy", "phen", "a", "tion"]
    # Letters advance six and the hyphen four.
    layout = text.layout(broken, font_size=10, width=50, font_family=instrument)
    assert [(line.start, line.end, line.width) for line in layout.lines] == [(0, 10, 46), (10, 14, 24)]
    # The hyphen is the glyph of the soft hyphen it stands for, last on its
    # line, so every character still has one glyph.
    assert len(layout.glyphs) == len(broken)
    assert [(glyph.character, glyph.advance) for glyph in layout.glyphs if glyph.line == 0][-1] == (9, 4)
    with pytest.raises(ValueError, match="'tlh' is not a language"):
        text.hyphenate("a", "tlh")


def test_line_break_says_how_strictly_the_rules_of_breaking_are_kept():
    # Two characters fit in a line, and the small kana is the third.
    def starts(**style):
        layout = text.layout("\u4e2d\u4e2d\u3041\u4e2d", font_size=10, width=20,
                             font_family="Sigil Instrument Han Sans", **style)
        return [line.start for line in layout.lines]

    assert starts() == starts(line_break="strict") == [0, 1, 3]
    assert starts(line_break="normal") == [0, 2]
    # A span is broken by the rules it states.
    assert starts(spans=[(1, 3, {"line_break": "anywhere"})]) == [0, 2]
    with pytest.raises(ValueError, match="'tight' is not a strictness of line breaking: use auto, loose, normal, "):
        starts(line_break="tight")


def test_the_language_of_a_text_chooses_the_rules_its_lines_break_by():
    # Two characters fit in a line, and the wave dash is the third.
    def starts(**style):
        layout = text.layout("\u4e2d\u4e2d\u301c\u4e2d", font_size=10, width=20,
                             font_family="Sigil Instrument Han Sans", line_break="normal", **style)
        return [line.start for line in layout.lines]

    assert starts() == starts(lang="en") == [0, 1, 3]
    assert starts(lang="ja") == starts(spans=[(1, 3, {"lang": "ja"})]) == [0, 2]
    with pytest.raises(ValueError, match="'Japanese please' is not the tag of a language, such as 'ja'"):
        starts(lang="Japanese please")


def test_a_house_keeps_characters_from_the_start_and_the_end_of_a_line(instrument):
    # Words are eighteen wide and a space three; two fit in a line.
    def starts(**style):
        return [line.start for line in text.layout("aaa bbb ccc", font_size=10, width=40, font_family=instrument,
                                                   **style).lines]

    assert starts() == [0, 8]
    assert starts(no_line_start="xc") == [0, 4]
    assert starts(no_line_start="bc") == starts(no_line_end=" ") == [0]


def test_marks_hang_past_the_edges_of_the_lines(instrument):
    # Letters are six wide, a space three and a stop or a bracket four.
    def lines(content, width, **style):
        layout = text.layout(content, font_size=10, width=width, font_family=instrument, **style)
        return [(line.start, line.left, line.width) for line in layout.lines]

    assert lines("aaa bbb. ccc", 40) == [(0, 0, 18), (4, 0, 22), (9, 0, 18)]
    assert lines("aaa bbb. ccc", 40, hanging_punctuation="allow-end") == [(0, 0, 43), (9, 0, 18)]
    assert lines("aaa.", 40, text_align="end", hanging_punctuation="allow-end") == [(0, 18, 22)]
    assert lines("aaa.", 40, text_align="end", hanging_punctuation="force-end") == [(0, 22, 22)]
    assert lines("(aaa)", 40, text_align="end", hanging_punctuation="first last") == [(0, 18, 26)]
    assert lines("(aaa)", 40, hanging_punctuation="first last") == [(0, -4, 26)]
    column = text.layout("aaa.", font_size=10, height=18, text_align="end", hanging_punctuation="allow-end",
                         writing_mode="vertical-rl", font_family=instrument)
    assert [(line.top, line.bottom) for line in column.lines] == [(0, 22)]
    with pytest.raises(ValueError, match="'end' does not say which marks hang: use none, or any of first, last"):
        lines("a", 40, hanging_punctuation="end")


def test_letters_are_kerned_by_their_outlines_where_the_author_asks():
    # Letters advance sixty; between the diagonals of A and V is 0.34 of an em and between two n 0.16.
    def places(content, **style):
        layout = text.layout(content, font_size=100, font_family="Sigil Instrument Optical", **style)
        return [round(glyph.x, 1) for glyph in layout.glyphs]

    assert places("AVnn") == places("AVnn", font_kerning="none") == [0, 60, 120, 180]
    assert places("AV", font_kerning="optical") == [0, 42]
    assert places("nn", font_kerning="optical") == [0, 60]
    assert places("AVAV", spans=[(2, 4, {"font_kerning": "optical"})]) == [0, 60, 120, 162]
    with pytest.raises(ValueError, match="'tight' is not a way to kern text: use auto, normal, none or optical"):
        places("AV", font_kerning="tight")


@pytest.mark.skipif(sys.platform != "darwin", reason="no instrument face has the feature halt; Hiragino is a mac's")
def test_two_full_width_marks_that_meet_take_a_character_and_a_half():
    def wide(content, **style):
        return text.layout(content, font_size=20, font_family="Hiragino Mincho ProN", **style).width

    assert wide("\u4e2d\u300d\u300c\u4e2d") == 70
    assert wide("\u4e2d\u300d\u300c\u4e2d", text_spacing_trim="space-all") == 80
    assert wide("\u4e2d\u300d\u300c\u4e2d", spans=[(0, 2, {"text_spacing_trim": "space-all"})]) == 80


def test_the_ways_to_trim_full_width_marks_are_named():
    with pytest.raises(ValueError, match="'trim-both' is not a way to trim full-width marks: use normal or space-all"):
        text.layout("a", text_spacing_trim="trim-both")


def test_a_box_stands_in_the_line_where_the_text_keeps_its_place(instrument):
    # Letters are six wide and a space three, on lines ten tall.
    def set_with(content, *boxes, **style):
        return text.layout(content, font_size=10, line_height=1, font_family=instrument, inline_boxes=boxes, **style)

    layout = set_with("a\ufffcb", text.InlineBox(20, 5))
    assert [glyph.x for glyph in layout.glyphs] == [0, 26]
    assert layout.inline_boxes == [text.PlacedBox(0, 0, 6, layout.baseline - 5, 20, 5)]
    # The box goes to the next line whole, and a tall one opens only the line it is in.
    layout = set_with("aaa \ufffc bbb", text.InlineBox(20, 40), width=30)
    assert [(box.line, box.x) for box in layout.inline_boxes] == [(1, 0)]
    assert [line.bottom - line.top == 10 for line in layout.lines] == [True, False, True]
    raised = set_with("a\ufffc", text.InlineBox(5, 4, 2))
    assert raised.inline_boxes[0].y == raised.baseline - 6
    top = set_with("a\ufffc", text.InlineBox(5, 4, "top"))
    assert top.inline_boxes[0].y == top.lines[0].top


def test_in_a_column_a_box_stands_on_the_middle_the_characters_do(instrument):
    han = f"'Sigil Instrument Han Sans', '{instrument}'"
    layout = text.layout("\u4e2d\ufffc\u4e2d", font_size=10, line_height=2, height=60, writing_mode="vertical-rl",
                         font_family=han, inline_boxes=[text.InlineBox(10, 10)])
    (box,), character = layout.inline_boxes, layout.glyphs[0]
    assert box.x + box.width / 2 == character.x + character.advance / 2 == layout.width / 2


def _column(content, instrument, **style):
    """Text in a column twenty thick, whose Han characters are ten and whose Latin letters are six."""
    return text.layout(content, font_size=10, line_height=2, writing_mode="vertical-rl",
                       font_family=f"'Sigil Instrument Han Sans', '{instrument}'", **style)


def test_a_number_is_set_across_a_column_in_the_room_of_one_character(instrument):
    layout = _column("\u4e2d12\u4e2d", instrument, text_combine_upright="digits 2")
    assert (layout.width, layout.height) == (20, 30)
    assert [[glyph.character for glyph in cluster] for cluster in layout.clusters] == [[0], [1, 1], [3]]
    left, right = layout.clusters[1]
    assert left.y == right.y and left.x < right.x
    # A span states it for a word of its own, which is narrowed to that room.
    spanned = _column("\u4e2dab\u4e2d", instrument, spans=[(1, 3, {"text_combine_upright": "all"})])
    assert spanned.height == 30
    assert [round(glyph.x) for glyph in spanned.clusters[1]] == [5, 10]
    assert _column("\u4e2dab\u4e2d", instrument).height == 32


def test_letters_stand_upright_in_a_column_and_characters_lie_where_the_style_says(instrument):
    upright = _column("ab", instrument, text_orientation="upright")
    assert [round(glyph.x, 3) for glyph in upright.glyphs] == [7, 7]
    assert round(upright.glyphs[1].y - upright.glyphs[0].y, 3) == 10
    across = text.layout("\u4e2db", font_size=10, line_height=2,
                         font_family=f"'Sigil Instrument Han Sans', '{instrument}'")
    sideways = _column("\u4e2db", instrument, text_orientation="sideways")
    assert [glyph.y for glyph in sideways.glyphs] == [glyph.x for glyph in across.glyphs]
    # Lines that run across read neither.
    assert text.layout("a12", font_size=10, font_family=instrument, text_orientation="upright",
                       text_combine_upright="all").glyphs == text.layout("a12", font_size=10,
                                                                         font_family=instrument).glyphs


def test_a_way_to_stand_in_a_column_css_does_not_name_is_refused():
    with pytest.raises(ValueError, match="'turned' is not a way characters stand in a column: use mixed, upright or "):
        text.layout("a", text_orientation="turned")
    with pytest.raises(ValueError, match="'digits 7' does not say what is set across a column .*: use none, all, or "):
        text.layout("a", text_combine_upright="digits 7")


def test_a_line_says_where_its_faces_reach_whatever_its_height(instrument):
    def reach(content, **style):
        return [(round(line.ascent, 3), round(line.descent, 3))
                for line in text.layout(content, font_size=10, font_family=instrument, **style).lines]

    assert reach("a") == reach("a", line_height=3) == reach("a", line_height=0.5) == [(8, 2)]
    # The largest type on a line reaches farthest, and an empty line has the text's own.
    assert reach("ab\n\nc", spans=[(1, 2, {"font_size": 20})]) == [(16, 4), (8, 2), (8, 2)]
    line = text.layout("a", font_size=10, font_family=instrument, line_height=3).lines[0]
    assert line.baseline - line.ascent - line.top == line.bottom - line.baseline - line.descent == 10
    assert reach("a\ufffc", inline_boxes=[text.InlineBox(5, 60)]) == [(8, 2)]


def _feet(layout, path, start=0.0, **options):
    """Where the origin of each glyph goes along a path, to a tenth of a unit."""
    return [(round(x, 1) + 0.0, round(y, 1) + 0.0)
            for *_, x, y in (coefficients(placed.transform) for placed in layout.on_path(path, start, **options))]


def test_a_line_height_is_a_number_a_length_or_what_the_face_asks(instrument):
    def height(line_height, **style):
        return round(text.layout("a", font_size=10, font_family=instrument, line_height=line_height, **style).height, 3)

    assert [height(value) for value in (1.5, "18px", "12pt", "2em")] == [15, 18, 16, 20]
    assert height("normal") == height(None) == round(text.layout("a", font_size=10, font_family=instrument).height, 3)
    # An em is worked out once, for the text that states it, and a number for each span's own size. The larger
    # letters stand six lower in twenty than the text's own would, so the line that holds both is taller by that.
    spans = [(0, 1, {"font_size": 30})]
    assert (height("2em", spans=spans), height(2, spans=spans)) == (26, 60)
    assert height(1, spans=[(0, 1, {"line_height": "40px"})]) == 40
    for wrong, refusal in (("tall", "'tall' is not a length for 'line_height'"), (-1, "a finite number of 0 or more, not -1"),
                           ("-2px", "a finite number of 0 or more"), (math.inf, "a finite number of 0 or more, not inf"),
                           ("1rem", "a rem is times"), ("1.5", "takes a multiple of the size, .* not '1.5'")):
        with pytest.raises(ValueError, match=refusal):
            height(wrong)
        with pytest.raises(ValueError, match=refusal):
            height(1, spans=[(0, 1, {"line_height": wrong})])


def test_the_last_line_is_aligned_apart_and_a_word_alone_reaches_both_edges(instrument):
    def places(words, **options):
        layout = text.layout(words, font_size=10, width=30, font_family=instrument, **options)
        return [round(glyph.x, 3) for glyph in layout.glyphs]

    assert places("abc", text_align="justify") == places("abc", text_align="justify",
                                                         text_align_last="justify") == [0, 6, 12]
    opened = dict(text_align="justify", text_align_last="justify", text_justify="inter-character")
    assert places("abc", **opened) == [0, 12, 24]
    assert places("abc", text_align="start", text_align_last="end") == [12, 18, 24]
    assert places("a b cc", text_align="justify", text_justify="inter-character")[:3] == [0, 6, 9]
    with pytest.raises(ValueError, match="'middle' is not an alignment of a last line, which is auto or one of a "
                                         "text's: use start, center, end, left, right or justify"):
        places("abc", text_align_last="middle")
    with pytest.raises(ValueError, match="'letters' is not a way to justify text: use auto, none, inter-word or "
                                         "inter-character"):
        places("abc", text_justify="letters")


def test_a_box_is_trimmed_to_the_letters_in_it(instrument):
    def seated(**options):
        return text.layout("H\nH", font_size=10, font_family=instrument, line_height=3, **options)

    plain, letters = seated(), seated(text_box_trim="trim-both", text_box_edge="cap alphabetic")
    _, top, _, height = letters.outline().bounds()
    assert (round(top, 3), round(height - letters.height, 3)) == (0, 0)
    assert letters.lines[1].baseline - letters.lines[0].baseline == 30
    line = plain.lines[0]
    assert seated(text_box_trim="trim-start").height == plain.height - (line.baseline - line.ascent)
    with pytest.raises(ValueError, match="'both' is not a way to trim a text's box: use none, trim-start, trim-end or "
                                         "trim-both"):
        seated(text_box_trim="both")
    with pytest.raises(ValueError, match="'cap' does not say what a text's box is trimmed to: use auto, text"):
        seated(text_box_edge="cap")
    with pytest.raises(ValueError, match="'text_box_trim' is not for text set into a flow"):
        seated(text_box_trim="trim-end", flow=text.Flow(40))


@pytest.mark.skipif(sys.platform != "darwin", reason="the face that states no height for its capitals is macOS's")
def test_a_face_that_does_not_say_how_tall_its_capitals_are_is_measured():
    for letter, edge in (("H", "cap alphabetic"), ("x", "ex alphabetic")):
        layout = text.layout(letter, font_family="Iowan Old Style", font_size=100, text_box_trim="trim-both",
                             text_box_edge=edge)
        assert layout.outline().bounds()[1] == pytest.approx(0, abs=0.01)
        assert 40 < layout.height < 75


def test_text_stands_anywhere_along_a_path_by_the_part_of_it_named_and_off_it(instrument):
    # Two letters are twelve long, on a level path of a hundred.
    layout, level = text.layout("ab", font_size=10, font_family=instrument), sigil.Path.line(0, 0, 100, 0)
    assert _feet(layout, level) == _feet(layout, level, "0%", side="auto") == [(0, 0), (6, 0)]
    assert _feet(layout, level, "50%", text_anchor="middle") == [(44, 0), (50, 0)]
    assert _feet(layout, level, "100%", text_anchor="end", baseline_shift="3px") == [(88, -3), (94, -3)]
    # On the right it runs back from the path's end.
    assert _feet(layout, level, 10, side="right") == [(90, 0), (84, 0)]
    # A path that heads back has its text turned over where it stands.
    back = sigil.Path.line(100, 0, 0, 0)
    assert _feet(layout, back, 10) == [(90, 0), (84, 0)]
    assert _feet(layout, back, 10, side="auto") == [(78, 0), (84, 0)]


def test_text_is_brought_to_a_length_of_its_path_by_its_spacing_or_with_its_letters(instrument):
    layout, level = text.layout("abc", font_size=10, font_family=instrument), sigil.Path.line(0, 0, 100, 0)
    assert _feet(layout, level, text_length="100%") == [(0, 0), (47, 0), (94, 0)]
    assert _feet(layout, level, text_length=36, length_adjust="spacingAndGlyphs") == [(0, 0), (12, 0), (24, 0)]
    widened = coefficients(layout.on_path(level, text_length=36, length_adjust="spacingAndGlyphs")[0].transform)
    assert (round(widened[0], 4), widened[3]) == (2, 1)


def test_text_in_columns_runs_along_no_path(instrument):
    column = text.layout("abc", font_size=10, font_family=instrument, writing_mode="vertical-rl")
    with pytest.raises(ValueError, match="text set in columns does not run along a path: .* writing_mode='horizontal-tb'"):
        column.on_path(Path.line(0, 0, 100, 0))


def test_what_is_said_by_a_word_is_refused_by_name_where_it_is_none(instrument):
    line = text.layout("abc", font_size=10, font_family=instrument)
    for name in ("text_orientation", "text_combine_upright", "font_smooth", "font_kerning", "font_style",
                 "font_synthesis", "font_variant_position", "font_variant_caps", "font_variant_numeric",
                 "font_variant_ligatures", "font_variant_east_asian", "font_variant_emoji", "text_transform",
                 "text_decoration", "text_decoration_line", "text_decoration_style", "text_underline_position",
                 "text_decoration_skip_ink", "text_align", "text_wrap", "text_align_last", "text_justify", "text_box_trim",
                 "text_box_edge"):
        with pytest.raises(TypeError, match=f"'{name}' takes a word as text, such as '.*', not 3"):
            text.layout("abc", **{name: 3})
    for name in ("text_orientation", "text_combine_upright", "font_smooth", "font_kerning"):
        with pytest.raises(TypeError, match=f"'{name}' takes a word as text, such as '.*', not 3"):
            text.layout("abc", spans=[(0, 1, {name: 3})])
    for name in ("text_anchor", "side", "length_adjust"):
        with pytest.raises(TypeError, match=f"'{name}' takes a word as text, such as '.*', not 3"):
            line.on_path(Path.line(0, 0, 100, 0), **{name: 3})


def test_white_space_alone_is_one_word():
    for blank in (" ", "\t", " \n "):
        layout = text.layout(blank)
        assert [len(word) for word in layout.words] == [len(layout.glyphs)]
    assert text.layout("").words == []


def test_a_glyph_on_a_path_is_turned_as_an_offset_rotate_says(instrument):
    layout, down = text.layout("a", font_size=10, font_family=instrument), sigil.Path.line(0, 0, 0, 50)
    heading = [[round(value, 4) + 0.0
                for value in coefficients(layout.on_path(down, offset_rotate=turn)[0].transform)[:2]]
               for turn in ("auto", "auto -90deg", 0, "reverse")]
    assert heading == [[0, 1], [1, 0], [1, 0], [0, -1]]


def test_a_part_of_a_text_refuses_a_path_whatever_words_a_layout_takes_for_one(instrument):
    whole = text.layout("aa\nbb", font_size=10, font_family=instrument)
    part, path = text._Part(whole, 0, whole.lines[1].top), Path.line(0, 0, 100, 0)
    words = {"text_anchor": "middle", "side": "right", "baseline_shift": 2, "text_length": "100%",
             "length_adjust": "spacingAndGlyphs", "offset_rotate": "reverse"}
    assert whole.on_path(path, "50%", **words)
    with pytest.raises(ValueError, match="a part of a text continued through several elements is not run along a path"):
        part.on_path(path, "50%", **words)
    taken = [inspect.signature(kind.on_path).parameters for kind in (text.TextLayout, text._Part)]
    assert taken[0] == taken[1]
    for layout in (whole, part):
        with pytest.raises(TypeError, match="'anchor'"):
            layout.on_path(path, anchor="middle")


def _in_part(image) -> int:
    """How many pixels of an image are painted in part."""
    return sum(0 < image.pixel(x, y)[3] < 255 for x in range(image.width) for y in range(image.height))


def _lettered(instrument, draw):
    graphics = sigil.Graphics(90, 60)
    graphics.no_stroke()
    graphics.rotate(0.2)
    graphics.fill("#ff0000")
    graphics.text_style(instrument, 40)
    draw(graphics)
    return graphics


def _ways_to_draw(instrument):
    ring = sigil.Path.circle(45, 20, 22)
    never = text.layout("ab", font_size=40, font_family=instrument, font_smooth="never")
    return [lambda pen: pen.text("ab", 10.3, 40.4, font_smooth="never"),
            lambda pen: (pen.text_style(font_smooth="never"), pen.text("ab", 10.3, 40.4)),
            lambda pen: pen.glyphs(never, [never.rest(glyph) for glyph in never.glyphs], 10.3, 2.4),
            lambda pen: pen.text_on_path(never, ring)]


def test_letters_that_are_not_smoothed_are_whole_pixels_however_they_are_drawn(instrument):
    smooth = _lettered(instrument, lambda pen: pen.text("ab", 10.3, 40.4))
    assert _in_part(sigil.render_cpu(smooth.finish(), 90, 60)) > 50
    for draw in _ways_to_draw(instrument):
        picture = _lettered(instrument, draw).finish()
        assert "not antialiased" in picture.transcript()
        assert _in_part(sigil.render_cpu(picture, 90, 60)) == 0
    with pytest.raises(ValueError, match="'always' is not a way to smooth the edges of letters: use auto or never"):
        text.layout("a", font_smooth="always")


def test_a_span_alone_is_not_smoothed_and_keeps_the_colour_of_another(instrument):
    layout = text.layout("aaaa", font_size=20, font_family=instrument,
                         spans=[(0, 3, {"color": "#ff0000"}), (2, 4, {"font_smooth": "never"})])
    pen = sigil.Graphics(90, 60)
    pen.fill("#0000ff")
    pen.text(layout, 0, 20)
    said = pen.finish().transcript().splitlines()
    assert [("#ff0000" in line, "not antialiased" in line) for line in said] == [
        (True, False), (True, True), (False, True)]


def test_letters_that_are_not_smoothed_are_whole_pixels_on_the_device(needs_device, instrument):
    for draw in _ways_to_draw(instrument):
        painter = Painter()
        composed = painter.composition(_lettered(instrument, draw))
        image = sigil.device().render(composed._native(), sources(painter.surfaces, 1.0), 90, 60).image()
        assert _in_part(image) == 0


def test_a_place_on_a_path_that_is_none_is_refused_by_name(instrument):
    layout, level = text.layout("ab", font_size=10, font_family=instrument), sigil.Path.line(0, 0, 100, 0)
    for options, refusal in (
        ({"text_anchor": "center"}, "'center' is not a part of the text to stand at the start: use start, middle or"),
        ({"side": "top"}, "'top' is not a side of the path: use left, right or auto"),
        ({"length_adjust": "glyphs"}, "'glyphs' is not a way to bring text to a length: use spacing or spacingAndG"),
        ({"start_offset": "half"}, "'half' is not a length for 'start_offset'"),
        ({"baseline_shift": "1em"}, "'baseline_shift'"),
        ({"text_length": -1}, "'text_length' takes a length of zero or more, not -1"),
        ({"offset_rotate": "sideways"}, "offset_rotate"),
    ):
        with pytest.raises(ValueError, match=refusal):
            layout.on_path(level, **options)


def test_an_inline_box_with_no_place_or_no_way_to_stand_is_refused():
    with pytest.raises(ValueError, match="1 inline boxes are given for a text with 0 places for one"):
        text.layout("ab", inline_boxes=[text.InlineBox(5, 5)])
    with pytest.raises(ValueError, match="'high' is not a way to align a box in its line: use baseline, sub, super, "):
        text.layout("\ufffc", inline_boxes=[text.InlineBox(5, 5, "high")])
    with pytest.raises(ValueError, match="an inline box is not -5 by 5"):
        text.layout("\ufffc", inline_boxes=[text.InlineBox(-5, 5)])
    for distance in (math.inf, math.nan, 1e300):
        with pytest.raises(ValueError, match="'vertical_align' takes"):
            text.layout("\ufffc", inline_boxes=[text.InlineBox(5, 5, distance)])


def test_room_is_kept_before_and_after_the_lines(instrument):
    def lines(**style):
        layout = text.layout("aaa bbb ccc", font_size=10, line_height=1, width=40, font_family=instrument, **style)
        return [(line.top, line.bottom) for line in layout.lines], layout.height

    assert lines() == ([(0, 10), (10, 20)], 20)
    assert lines(line_margin=(4, 0)) == lines(line_margin=("0.4em", 0)) == ([(4, 14), (18, 28)], 28)
    assert lines(line_margin=(0, 4)) == ([(0, 10), (14, 24)], 24)
    assert lines(line_margin=2) == ([(2, 12), (16, 26)], 26)
    with pytest.raises(ValueError, match="the room before and after every line is not less than 0"):
        lines(line_margin=-1)


def test_text_wrap_chooses_breaks_over_the_whole_paragraph(instrument):
    # Words are eighteen wide and a space three; four fit in eighty-one.
    def starts(content, text_wrap):
        return [line.start for line in text.layout(content, font_size=10, width=81, text_wrap=text_wrap,
                                                   font_family=instrument).lines]

    assert starts("aaa bbb ccc ddd eee", "wrap") == [0, 16]
    assert starts("aaa bbb ccc ddd eee", "balance") == [0, 12]
    assert starts("aaa bbb ccc ddd eee fff ggg hhh iii", "wrap") == [0, 16, 32]
    assert starts("aaa bbb ccc ddd eee fff ggg hhh iii", "pretty") == [0, 16, 28]
    with pytest.raises(ValueError, match="'even' is not a way to wrap text"):
        text.layout("a", text_wrap="even", font_family=instrument)


def test_text_is_indented_clamped_and_ended_with_an_ellipsis(instrument):
    # Words are eighteen wide, a space three and a full stop four.
    indented = text.layout("aaa bbb ccc\nddd eee fff", font_size=10, width=40, text_indent=7, font_family=instrument)
    assert [line.left for line in indented.lines] == [7, 0, 7, 0]
    apart = text.layout("aaa bbb ccc\nddd", font_size=10, line_height=1, width=40, paragraph_spacing=5,
                        font_family=instrument)
    assert [line.top for line in apart.lines] == [0, 10, 25]
    hung = text.layout("aaa bbb ccc", font_size=10, width=40, text_indent="7px hanging", font_family=instrument)
    assert [line.left for line in hung.lines] == [0, 7]

    words = "aaa bbb ccc ddd eee fff"
    clamped = text.layout(words, font_size=10, width=40, max_lines=2, font_family=instrument)
    assert (len(clamped.lines), clamped.overflow_start) == (2, 16)
    ended = text.layout(words, font_size=10, width=40, max_lines=2, text_overflow="...", font_family=instrument)
    assert (len(ended.lines), ended.overflow_start) == (2, 13)
    assert [glyph.character for glyph in ended.glyphs[-3:]] == [13, 13, 13]


def test_a_text_indent_is_a_length_and_the_word_hanging_on_either_side_of_it(instrument):
    def lefts(text_indent, **style):
        layout = text.layout("aaa bbb ccc\nddd eee fff", width=45, text_indent=text_indent, font_family=instrument,
                             **{"font_size": 10, **style})
        return [line.left for line in layout.lines]

    assert lefts(7) == lefts("7px") == lefts(" 7 ") == [7, 0, 7, 0]
    assert lefts("7px hanging") == lefts("hanging 7px") == lefts("7 hanging") == [0, 7, 0, 7]
    # An em is times the size of the text, with the word beside it as without.
    assert lefts("0.5em") == [5, 0, 5, 0] and lefts("0.5em hanging") == [0, 5, 0, 5]
    refused = {"hanging": "'text_indent' takes a length beside 'hanging', such as '24px hanging', not 'hanging'",
               "7px each-line": "'text_indent' does not take 'each-line': the first line after every line break",
               "7px hanging hanging": "'7px hanging' is not a length for 'text_indent'",
               "7px 8px hanging": "'7px 8px' is not a length for 'text_indent'",
               "2rem hanging": "'2rem' is not a length for 'text_indent'"}
    for written, sentence in refused.items():
        with pytest.raises(ValueError, match=re.escape(sentence)):
            lefts(written)


def test_a_text_overflow_is_a_mark_of_css_or_one_of_the_authors_own(instrument):
    def ended(**stated):
        layout = text.layout("aaa bbb ccc ddd eee fff", font_size=10, width=40, max_lines=2,
                             font_family=instrument, **stated)
        return layout.overflow_start, len(layout.glyphs), layout.width

    # The text is cut where it is until something is asked to end it.
    assert ended() == ended(text_overflow="clip") and ended()[0] == 16
    assert ended(text_overflow="ellipsis") == ended(text_overflow="\u2026") != ended()
    assert ended(text_overflow="...") != ended(text_overflow="ellipsis")
    for wrong in (3, None, True):
        with pytest.raises(TypeError, match="'text_overflow' takes 'clip', 'ellipsis' or the text that ends text not "
                                            f"all set, such as ' \\(more\\)', not {wrong}"):
            ended(text_overflow=wrong)


def test_a_han_character_stands_no_farther_from_a_letter_than_its_own_width_puts_it():
    # No word asks for room between the two, so none is given.
    han = "'Sigil Instrument Han Sans', 'Sigil Instrument Sans'"
    assert text.layout("\u4e2da\u4e2d", font_size=10, font_family=han).width == 26


def test_a_line_belongs_to_what_asked_for_it_and_runs_on_through_every_span():
    def bars(spans=(), **style):
        # The face the tests are set in has no thickness of its own for either line, so this is the machine's.
        pen = _pen(400, 120)
        pen.fill("#0000ff")
        pen.text(text.layout("abc", font_size=100, font_family="sans-serif", spans=spans, **style), 0, 0)
        # Where each is and its colour.
        return [(line.split(")")[0].split("(")[1], next(word for word in line.split() if word.startswith("#")))
                for line in pen.finish().transcript().splitlines() if "fill rect" in line]

    [under], [over], [through] = (bars(text_decoration=line) for line in ("underline", "overline", "line-through"))
    assert len({under[0], over[0], through[0]}) == 3 and under[1] == "#0000ff"
    # The two lie under the letters and the third over them.
    assert bars(text_decoration="line-through  overline underline") == [under, over, through]
    assert bars() == bars(text_decoration="none") == []
    # A span has the lines of the text whatever it states, in one piece and in their colour, and its own besides.
    for stated in ({"color": "#ff0000"}, {"text_decoration": "none"}, {"text_decoration_color": "#ff0000"}):
        assert bars([(1, 2, stated)], text_decoration="underline") == [under]
    both = bars([(0, 3, {"text_decoration": "line-through #ff0000"})], text_decoration="underline")
    assert both == [under, (through[0], "#ff0000")]


def test_a_text_decoration_states_the_lines_and_how_they_are_drawn_and_what_it_leaves_out_is_as_css_starts_it():
    def drawn(**style):
        pen = _pen(400, 120)
        pen.text(text.layout("abc", font_size=100, font_family="sans-serif", **style), 0, 0)
        return pen.finish().transcript()

    said = dict(text_decoration_line="underline overline", text_decoration_style="double",
                text_decoration_color="rgb(255 0 0)", text_decoration_thickness="0.04em")
    whole = drawn(text_decoration="0.04em overline rgb(255 0 0) double underline")
    assert whole == drawn(**said) and "#ff0000" in whole
    # The last stated decides, and the shorthand states all four.
    assert drawn(**said, text_decoration="underline") == drawn(text_decoration="underline")
    assert drawn(text_decoration="underline", text_decoration_style="dotted") == drawn(text_decoration="dotted underline")
    assert drawn(text_decoration="underline from-font currentcolor") == drawn(text_decoration="underline")
    pen = _pen(400, 120)
    pen.text_style(text_decoration="overline 2px")
    assert pen.text_layout("abc", font_size=100, font_family="sans-serif", text_decoration="underline").height
    for written, named in {"blink": "blink", "none underline": "underline", "underline underline": "underline",
                           "underline red blue": "blue", "underline 1px 2px": "2px"}.items():
        with pytest.raises(ValueError, match=f"'{named}' is not of a 'text_decoration' beside what else it says: use none, "
                                             f"or any of underline, overline, line-through, and beside them one of"):
            drawn(text_decoration=written)
    with pytest.raises(ValueError, match="a 'text_decoration' says which lines are drawn with a text"):
        drawn(text_decoration="")


def test_a_line_is_as_thick_as_far_off_and_as_whole_as_it_is_told_to_be():
    def places(content="abag", **style):
        style = {"font_family": "Sigil Instrument Sans", "font_size": 10, "text_decoration": "underline", **style}
        layout = text.layout(content, **style)
        pen = _pen(60, 40)
        pen.text(layout, 0, 0)
        found = [line.split("(")[1].split(")")[0] for line in pen.finish().transcript().splitlines() if "fill rect" in line]
        # From the baseline down.
        return [tuple(round(float(number) - base, 2) for number, base in zip(each.split(", "), (0, layout.baseline) * 2))
                for each in found]

    whole = {"text_decoration_skip_ink": "none"}
    assert places(text_decoration_thickness=2, text_underline_offset=3, **whole) == [(0, 3, 24, 5)]
    assert places(text_decoration_thickness="20%", text_underline_offset="-0.1em", **whole) == [(0, -1, 24, 1)]
    # Past the two units and a half the face reaches down, and from there.
    [(_, top, _, _)] = places(text_underline_position="under", **whole)
    [(_, moved, _, _)] = places(text_underline_position="under", text_underline_offset=2, **whole)
    assert top > 1 and moved == pytest.approx(top + 2)
    # A letter that reaches down into it breaks it, until told otherwise.
    assert len(places("aga")) == 2 and len(places("aga", **whole)) == 1
    with pytest.raises(ValueError, match="'text_decoration_thickness' takes a thickness of 0 or more, not -1"):
        places(text_decoration_thickness=-1)
    for name, value, refusal in (
        ("text_decoration_style", "zigzag", "'zigzag' is not a 'text_decoration_style': use solid, double, dotted, dashed or wavy"),
        ("text_underline_position", "above", "'above' is not a 'text_underline_position': use auto, or one of from-font"),
        ("text_decoration_skip_ink", "some", "'some' is not a 'text_decoration_skip_ink': use auto, none or all"),
        ("text_decoration_thickness", "fat", "'fat' is not a thickness of the lines drawn with a text: use auto or from-font"),
        ("text_underline_offset", "far", "'far' is not how far an underline is moved: use auto"),
    ):
        with pytest.raises(ValueError, match=refusal):
            places(**{name: value})


def test_a_font_style_leans_the_letters_by_its_angle_and_what_a_face_lacks_is_made_up_only_where_it_may_be(instrument):
    def reaches(**style):
        """How far right each outline of an upright bar goes past where it starts."""
        return text.layout("H", font_size=10, font_family=instrument, **style).outline().bounds()

    upright = reaches()
    assert reaches(font_style="normal") == upright
    assert reaches(font_style="oblique") == reaches(font_style="oblique 14deg") == reaches(font_style="italic") != upright
    assert reaches(font_style="oblique 0.125turn") == reaches(font_style="oblique 45deg") != reaches(font_style="oblique 20deg")
    assert reaches(font_style="italic", font_synthesis="weight") == upright == reaches(font_weight=700, font_synthesis="style")
    assert reaches(font_weight=700, font_synthesis="weight") != upright
    for wrong in ("oblique 91deg", "oblique 10", "slanted"):
        with pytest.raises(ValueError, match=f"'{wrong}' is not a 'font_style': use normal, italic, oblique, or oblique and"):
            text.layout("abc", font_style=wrong)
    with pytest.raises(ValueError, match="'small-caps' is not what may be made up of a face that a family lacks: use none"):
        text.layout("abc", font_synthesis="small-caps")
    with pytest.raises(TypeError, match="'font_stretch' takes a multiple of the face's normal width, a number such as "
                                        "1.25, not '125%'"):
        text.layout("abc", font_stretch="125%")
    with pytest.raises(ValueError, match="'nowrap' is not a way to wrap text: use wrap, balance or pretty"):
        text.layout("abc", text_wrap="nowrap")


def test_a_horizontal_scale_widens_the_letters_and_what_they_advance(instrument):
    plain, wide = (text.layout("ab", font_size=10, font_family=instrument, horizontal_scale=scale) for scale in (1, 1.5))
    assert (plain.width, wide.width) == (12, 18)
    assert wide.outline().bounds()[2] == pytest.approx(plain.outline().bounds()[2] * 1.5)
    assert wide.height == plain.height
    with pytest.raises(ValueError, match="'horizontal_scale' takes a finite number of 0 or more, not -1"):
        text.layout("ab", horizontal_scale=-1)


def test_a_face_is_asked_for_its_other_forms_by_the_words_of_css():
    # Each has small capitals, figures of both kinds, raised figures and ligatures.
    face = next(filter(text.installed, ("Sigil Instrument Features", "Iowan Old Style")), None)
    if face is None:
        pytest.fail("the font 'Sigil Instrument Features' is not installed: run `python assets/fonts/install.py`")

    def glyphs(content="fi 12 abc", **style):
        return text.layout(content, font_size=10, font_family=face, **style).outline().to_svg()

    plain = glyphs()
    for name, value, tags in (
        ("font_variant_caps", "small-caps", '"smcp"'), ("font_variant_numeric", "oldstyle-nums", '"onum"'),
        ("font_variant_position", "super", '"sups"'), ("font_variant_ligatures", "none", '"liga" 0, "clig" 0, "calt" 0'),
    ):
        assert glyphs(**{name: "normal"}) == plain
        assert glyphs(**{name: value}) == glyphs(font_feature_settings=tags) != plain, name
    for name in ("font_variant_caps", "font_variant_numeric", "font_variant_ligatures", "font_variant_east_asian",
                 "font_variant_position", "font_variant_emoji"):
        with pytest.raises(ValueError, match=f"'tall' is not a '{name}': use normal, "):
            glyphs(**{name: "tall"})


def test_a_text_is_set_in_the_case_asked_for_and_counted_as_it_is_written(instrument):
    layout = text.layout("stra\u00dfe", font_size=10, font_family=instrument, text_transform="uppercase")
    # The sharp s is two capitals of one character.
    assert layout.width == 7 * 6 and layout.text == "stra\u00dfe"
    assert [glyph.character for glyph in layout.glyphs] == [0, 1, 2, 3, 4, 4, 5]
    assert layout.outline().to_svg() == text.layout("STRASSE", font_size=10, font_family=instrument).outline().to_svg()
    with pytest.raises(ValueError, match="'uppercase lowercase' is not a 'text_transform': use none, or one of capitalize"):
        text.layout("a", text_transform="uppercase lowercase")


def test_a_span_stands_above_or_below_its_text_and_a_box_a_share_of_its_line(instrument):
    def raised(align, **style):
        layout = text.layout("ab", font_size=30, line_height=2, font_family=instrument, spans=[(1, 2, {"vertical_align": align, **style})])
        first, second = layout.glyphs
        return round(first.y - second.y, 3)

    assert raised("baseline") == 0
    assert (raised("super"), raised("sub"), raised(4), raised("-2px"), raised("50%")) == (10, -6, 4, -2, 30)
    # An em is times the size of the span, and a percentage of its own line.
    assert (raised("0.5em", font_size=10), raised("50%", font_size=10)) == (5, 10)
    assert raised("text-top", font_size=10) > raised("middle", font_size=10) > raised("text-bottom", font_size=10)
    with pytest.raises(ValueError, match="'high' is not a way a span stands in its line: use baseline, sub, super, "):
        raised("high")

    def foot(align):
        layout = text.layout("a\ufffc", font_size=10, line_height=2, font_family=instrument, inline_boxes=[text.InlineBox(5, 5, align)])
        [box] = layout.inline_boxes
        return round(layout.lines[0].baseline - box.y - box.height, 3)

    assert (foot("50%"), foot("0.5em"), foot(-3)) == (10, 5, -3)


def test_text_runs_from_one_column_into_the_next(instrument):
    # Two columns of forty with ten between, twenty tall: two words to a
    # line and two lines to a column.
    words = "aaa bbb ccc ddd eee fff ggg hhh iii"
    columns = text.Flow.columns(2, 90, 20, gap=10)
    layout = text.layout(words, font_size=10, line_height=1, flow=columns, font_family=instrument)
    assert [(line.left, line.top) for line in layout.lines] == [(0, 0), (0, 10), (50, 0), (50, 10)]
    assert layout.overflow_start == 32

    # Frames stand anywhere on the page, and a shape is cut out of the
    # frames it reaches.
    frames = text.Flow.frames([(text.Flow(40, 10), 5, 100), (text.Flow(40), 60, 30)]).exclude(
        sigil.Path.rect(60, 30, 40, 10))
    layout = text.layout("aaa bbb ccc ddd", font_size=10, line_height=1, flow=frames, font_family=instrument)
    assert [(line.left, line.top) for line in layout.lines] == [(5, 100), (60, 40)]
    with pytest.raises(ValueError, match="a frame is one column"):
        text.Flow.frames([(columns, 0, 0)])


def test_vertical_text_stands_in_columns_from_the_right(instrument):
    han = f"'Sigil Instrument Han Sans', '{instrument}'"
    # A Han character and a kana advance a whole em; two fit in a column
    # of twenty-five.
    layout = text.layout("\u4e2d\u3042\u4e2d\u3042ab", font_size=10, line_height=2, height=25, font_family=han,
                         writing_mode="vertical-rl")
    assert layout.vertical and (layout.width, layout.height) == (60, 20)
    assert [(line.left, line.top, line.bottom) for line in layout.lines] == [(40, 0, 20), (20, 0, 20), (0, 0, 12)]
    first, second = layout.glyphs[0], layout.glyphs[1]
    assert (first.x, second.y - first.y) == (45, 10)
    # The Latin letters lie on their side: one baseline across the column,
    # six apart down it.
    a, b = layout.glyphs[4], layout.glyphs[5]
    assert a.x == b.x == layout.lines[2].baseline and b.y - a.y == 6

    with pytest.raises(ValueError, match="give height, not width"):
        text.layout("a", width=10, writing_mode="vertical-rl", font_family=instrument)
    with pytest.raises(ValueError, match="'sideways' is not a writing mode"):
        text.layout("a", writing_mode="sideways", font_family=instrument)


HELD = [{}, {"text_wrap": "balance"}, {"text_wrap": "pretty", "text_align": "justify"},
        {"text_align": "end", "text_indent": 7.5},
        {"text_indent": "9px hanging", "paragraph_spacing": 4.5}, {"max_lines": 2, "text_overflow": "."},
        {"text_box_trim": "trim-both", "text_box_edge": "cap alphabetic"}, {"letter_spacing": -8},
        {"spans": [(3, 9, {"font_size": 17.5})]}]


@pytest.mark.parametrize("stated", HELD)
def test_a_paragraph_kept_is_measured_and_set_as_a_layout_made_afresh_at_each_width(instrument, stated):
    words = "signal steady and strong\nab cd ef"
    how = dict(font_size=13.7, line_height=1.13, font_family=instrument, **stated)
    kept = text.Paragraph(words, **how)
    assert kept.text == words
    # More widths than are remembered, forth and back, a width measured before it is set and one after.
    widths = [None, 0, *(20.5 + 7 * step for step in range(24))]
    for width in [*widths, *reversed(widths)]:
        fresh = text.layout(words, width=width, **how)
        assert kept.measure(width) == (fresh.width, fresh.height), width
        held = kept.layout(width)
        assert (held.lines, held.glyphs,
                held.overflow_start) == (fresh.lines, fresh.glyphs, fresh.overflow_start), width
        assert kept.measure(width) == (held.width, held.height)


def test_a_paragraph_takes_its_room_as_a_layout_does(instrument):
    column = text.Paragraph("ab cd", font_size=10, line_height=1, writing_mode="vertical-rl", font_family=instrument)
    assert column.measure(height=15) == (20, 12) and len(column.layout(height=15).lines) == 2
    line = text.Paragraph("ab cd", font_size=10, line_height=1, font_family=instrument)
    for method in ("layout", "measure"):
        with pytest.raises(ValueError, match="give height, not width"):
            getattr(column, method)(15)
        with pytest.raises(ValueError, match="a height is for vertical text"):
            getattr(line, method)(height=15)
    assert [found.left for found in line.layout(flow=text.Flow(15)).lines] == [0, 0]
    with pytest.raises(ValueError, match="'colour' is not a text style property"):
        text.Paragraph("a", colour="red")
