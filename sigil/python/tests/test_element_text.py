"""How an element's text is set: its spans, its lines and columns, and the room it takes and is given."""

import math
import re
from fractions import Fraction

import numpy
import pytest

from sigil import glyphs
from sigil.elements import PAINT, Element, Kind, Shadow, Span, Tree, box, linear_gradient, row, rule, ruby, span, text, var
from sigil.signals import signal
from sigil.elements.span import flat
from sigil.elements import ink
from sigil import text as typesetting
from sigil.elements.kind import TEXT

from conftest import boxed, pixels


def test_a_text_whose_room_changes_by_less_than_the_unit_its_box_is_rounded_to_is_painted_in_the_lines_it_then_has(
        instrument):
    # Two words 27 units across, in a box half the surface wide, which is rounded to 27 units either way.
    def made(width):
        tree = Tree(width, 40, font_family=instrument, font_size=10, color="#ffffff")
        tree.render(box(text("aa bb", height=24, key="words"), width="50%"))
        return tree

    tree = made(54.2)
    pixels(tree)
    for width, lines in ((53.8, 2), (54.2, 1)):
        tree.resize(width, 40)
        assert (tree.bounds("words"), len(tree.find("words").text.lines)) == ((0, 0, 27, 24), lines)
        assert pixels(tree) == pixels(made(width)), width


def test_text_is_set_in_what_it_inherits_and_wraps_at_its_box(instrument):
    # Every letter of the instrument advances 0.6 em and a space 0.3 em.
    tree = Tree(200, 100, font_family=instrument, font_size=10, line_height=1.0)
    tree.render(box(
        text("abcde", key="plain"),
        box(text("abcde", key="large"), text("abcde", key="own", font_size=30), font_size=20, color="#ff0000"),
        key="column", align_items="start",
    ))
    assert tree.bounds("plain") == (0, 0, 30, 10)
    # The inner box is as wide as its widest text, and stretches the other to it.
    assert tree.bounds("large") == (0, 10, 90, 20)
    assert [line.width for line in tree.find("large").text.lines] == [60]
    assert tree.bounds("own") == (0, 30, 90, 30)
    assert tree.find("plain").color == "#000000" and tree.find("own").color == "#ff0000"
    assert tree.find("large").text.text == "abcde" and len(tree.find("large").text.glyphs) == 5

    # Two words of 30 and a space of 3 do not fit in 40: the text wraps and the box grows down.
    tree.render(box(text("abcde abcde", key="wrapped"), width=40, key="narrow"))
    assert tree.bounds("wrapped") == (0, 0, 40, 20)
    assert [line.width for line in tree.find("wrapped").text.lines] == [30, 30]
    assert tree.bounds("narrow") == (0, 0, 40, 20)

    # The same element with other text is the same placed element, measured anew.
    wrapped = tree.find("wrapped")
    tree.render(box(text("abcde", key="wrapped"), width=40, key="narrow"))
    assert tree.find("wrapped") is wrapped and tree.bounds("wrapped") == (0, 0, 40, 10)


def test_text_casts_the_shadows_it_inherits(instrument):
    tree = Tree(100, 40, font_family=instrument, font_size=10, line_height=1.0, color="#ffffff")
    tree.render(box(text("ab", key="shadowed"), text("ab", key="own", text_shadow=Shadow(0, 2, blur=4, color="#00ff00")),
                    text_shadow=[Shadow(1, 1, color="#ff0000"), Shadow(2, 2, color="#0000ff")], align_items="start"))
    lines = [line.strip() for line in tree.paint().transcript().splitlines()]
    colours = [next(word for word in line.split() if word.startswith("#")) for line in lines if line.startswith("glyphs")]
    # The last listed lies deepest, the text itself on top; a shadow moves nothing.
    assert colours == ["#0000ff", "#ff0000", "#ffffff", "#00ff00", "#ffffff"]
    assert sum(line.startswith("layer blur 2") for line in lines) == 1
    assert tree.bounds("shadowed") == (0, 0, 12, 10) and tree.bounds("own") == (0, 10, 12, 10)

    with pytest.raises(ValueError, match="'text_shadow' takes shadows with no spread and no inset"):
        text("ab", text_shadow=Shadow(spread=2))


def test_a_text_sets_its_spans_apart_as_one_paragraph(instrument):
    def colours(tree):
        lines = [line.strip() for line in tree.paint().transcript().splitlines()]
        return [next(word for word in line.split() if word.startswith("#")) for line in lines if line.startswith("glyphs")]

    # Text no span sets apart is its string, however it was written; a span among a box's children is text.
    assert text("a", "b", 3) == text("ab3") and text(span("ab")).content == "ab"
    assert box(span("a", font_weight=700)).children[0] == text(span("a", font_weight=700))
    # A span lies under the spans inside it, and its colour is the one its stretch is painted in.
    mixed = span("a", span("bc", span("d", color="#0000ff"), font_size=20, color="#ff0000"), "e", [None, "f"])
    assert flat(mixed) == ("abcdef", ((1, 4, {"font_size": 20, "color": "#ff0000"}), (3, 4, {"color": "#0000ff"})), ())
    assert flat(span("a", span("", color="#ff0000"))) == ("a", (), ())

    tree = Tree(200, 60, font_family=instrument, font_size=10, line_height=1.0, color="#ffffff", align_items="start")
    tree.render([text(mixed, key="mixed"), text("ab ", span("cd ef", color="#00ff00"), key="broken", width=40),
                 text("a", span("b", color="#00ff00"), key="shadowed", text_shadow=Shadow(1, 1, color="#ff00ff"))])
    placed = tree.find("mixed")
    # One paragraph: the span's size sets its own glyphs and the line they are on.
    assert [glyph.advance for glyph in placed.text.glyphs] == [6, 12, 12, 12, 6, 6]
    assert boxed(placed) == (0, 0, 54, 20)
    # A span runs on over a line break.
    assert [(line.start, line.end) for line in tree.find("broken").text.lines] == [(0, 6), (6, 8)]
    # The element's colour paints what no span states one for; a shadow is cast in its own colour by every span.
    assert colours(tree) == ["#ffffff", "#ff0000", "#0000ff", "#ffffff",
                             "#ffffff", "#00ff00", "#00ff00",
                             "#ff00ff", "#ff00ff", "#ffffff", "#00ff00"]

    # A colour stated anew sets nothing again, and the spans keep theirs.
    set_before = placed.text
    placed.set(color="#ffff00")
    assert placed.text is set_before and colours(tree)[:4] == ["#ffff00", "#ff0000", "#0000ff", "#ffff00"]
    placed.set(content=span("ab", span("c", font_weight=700)))
    assert placed.text.text == "abc" and isinstance(placed.element.content, Span)

    with pytest.raises(TypeError, match="a span states type and its colour, and 'object_fit' is neither"):
        span("a", object_fit="cover")
    with pytest.raises(TypeError, match="a span's 'color' takes a colour, not 3"):
        span("a", color=3)
    with pytest.raises(TypeError, match="a part of a text is a string, a number or a span"):
        text("a", object())


def test_text_stands_in_columns_that_break_at_the_height_layout_gives(instrument):
    han = f"'Sigil Instrument Han Sans', '{instrument}'"
    passage = "\u4e2d\u3042\u4e2d\u3042ab"
    tree = Tree(400, 100, font_family=han, font_size=10, line_height=2.0, color="#ffffff", flex_direction="row",
                align_items="start")
    tree.render([
        text(passage, key="free", writing_mode="vertical-rl"),
        text(passage, key="broken", writing_mode="vertical-rl", height=25),
        text(passage, key="roomy", writing_mode="vertical-rl", height=25, width=100),
        text(passage, key="from the left", writing_mode="vertical-lr", height=25, width=100),
        text("a\nb", key="paragraphs", paragraph_spacing=5),
    ])
    # A Han character and a kana advance a whole em and a Latin letter six tenths of one, with an eighth of an em
    # between the two; a box is whole units.
    assert tree.bounds("free") == (0, 0, 20, 54)
    # Two fit a column of twenty-five, and the element is as wide as its columns.
    assert tree.bounds("broken") == (20, 0, 60, 25)
    assert [(line.left, line.bottom) for line in tree.find("broken").text.lines] == [(40, 20), (20, 20), (0, 12)]
    lines = [line.strip() for line in tree.paint().transcript().splitlines() if "glyphs" in line]
    # Each text is five runs; where a run is drawn from ends its line.
    drawn = [lines[index * 5].rsplit(" at ", 1)[-1] for index in (1, 2, 3)]
    # Columns that stack from the right start at the right of a room wider than they need.
    assert drawn == ["(20, 0)", "(120, 0)", "(180, 0)"]
    assert tree.bounds("paragraphs") == (280, 0, 6, 45)

    with pytest.raises(ValueError, match="'writing_mode' takes horizontal-tb, vertical-rl or vertical-lr, not 'sideways'"):
        text("a", writing_mode="sideways")


def test_text_paints_the_lines_it_was_measured_to_have_whatever_whole_units_its_box_is_rounded_to(instrument):
    # Five letters and a space are 3.3 em, 33.198 at this size: they fit a third of 100 on one line, and would
    # not fit the 33 units the first and last boxes are rounded to.
    tree = Tree(100, 50, font_family=instrument, font_size=10.06, line_height=1.0, align_items="start",
                flex_direction="row")
    tree.render([text("aaaa a", key=index, flex_grow=1, flex_basis=0) for index in range(3)])
    assert [tree.bounds(index) for index in range(3)] == [(0, 0, 33, 11), (33, 0, 34, 11), (67, 0, 33, 11)]
    assert [len(tree.find(index).text.lines) for index in range(3)] == [1, 1, 1]
    runs = [line.strip() for line in tree.paint().transcript().splitlines() if line.strip().startswith("glyphs")]
    assert [run.split(" from ")[0] for run in runs] == ["glyphs 6 size 10.06"] * 3


def test_a_text_paints_the_lines_its_box_was_made_for_inside_its_padding_and_whatever_rooms_it_had_before(instrument):
    def painted(tree):
        placed = tree.find("t")
        return len(placed.text.lines), placed.inner[3], tree.paint().transcript()

    # 'on a' at this size is 24.15 wide: one line in a room 24.45 wide, two in one 23.85 wide.
    narrow = lambda inner, **declared: box(text("on a", key="t", **declared), width=inner + 2.6, padding=1.3)
    # Two words of four letters and a space are 51 wide: two to a line in a room of 60, one in a room of 50.
    padded = lambda inner, **declared: box(text("aaaa aaaa aaaa aaaa", key="t", **declared), width=inner,
                                           align_items="stretch")
    for size, rooms, described, lines in [
        (11.5, (23.85,), narrow, 2), (11.5, (23.85, 24.45, 23.85), narrow, 2),
        (11.5, (23.85, 80, 24.45, 23.85), narrow, 2), (11.5, (24.45, 23.85, 24.45), narrow, 1),
        (10, (60,), lambda room: padded(room, padding=5), 4), (10, (60,), lambda room: padded(room, border_width=5), 4),
        (10, (60,), lambda room: padded(room, padding_right=10), 4), (10, (50, 60, 50), padded, 4),
    ]:
        live = Tree(140, 80, font_family=instrument, font_size=size, line_height=1.0)
        for room in rooms:
            live.render(described(room))
            live.paint()
        fresh = Tree(140, 80, font_family=instrument, font_size=size, line_height=1.0)
        fresh.render(described(rooms[-1]))
        # As many lines as its box was made for, the picture of a tree that only ever had the last room.
        assert painted(live) == painted(fresh), rooms
        assert painted(live)[:2] == (lines, math.ceil(lines * size)), rooms


@pytest.mark.parametrize("aligned", ("start", "baseline"))
@pytest.mark.parametrize("deep", (0, 2))
def test_a_text_wider_than_its_room_has_a_box_as_tall_as_the_lines_painted_in_it(instrument, aligned, deep):
    # The longest word is 66 units, and only a bound makes the box less.
    for stated, across in (({}, 66), ({"max_width": 40}, 40), ({"column_count": 2, "column_gap": 4}, 83)):
        tree = Tree(400, 300, font_family=instrument, font_size=10, line_height=1.0)
        inside = text("aa bb cc wonderfully aa bb", key="words", **stated)
        for _ in range(deep):
            inside = box(inside)
        tree.render(box(inside, text("below", key="below"), align_items=aligned, width=30))
        painted, _, _ = TEXT.placed(tree.find("words"))
        assert tree.bounds("words")[2:] == (across, painted.height), stated
        assert tree.bounds("below")[1] == painted.height, stated


def test_a_text_set_in_a_room_rounded_to_whole_units_is_aligned_in_the_room_it_is_painted_in(instrument):
    def edges(text_align, inner):
        tree = Tree(140, 40, font_family=instrument, font_size=10)
        tree.render(box(text("on a", key="t", text_align=text_align), width=inner + 2.6, padding=1.3))
        placed = tree.find("t")
        set_text, x, _ = TEXT.placed(placed)
        glyphs = set_text.glyphs
        room_x, _, room_width, _ = placed.inner
        return (x + glyphs[0].x - room_x, room_x + room_width - (x + glyphs[-1].x + glyphs[-1].advance))

    for inner in (43.6, 43.5, 44.0, 44.4):
        # The last glyph of text aligned to the end ends where its box's room does, and centred text is as far
        # from either side.
        assert edges("end", inner)[1] == pytest.approx(0.0, abs=0.01), inner
        before, after = edges("center", inner)
        assert before == pytest.approx(after, abs=0.01), inner
        assert edges("start", inner)[0] == pytest.approx(0.0, abs=0.01), inner


def test_a_texts_box_is_never_shorter_or_narrower_than_what_is_set_in_it_wherever_it_stands(instrument):
    han = f"'Sigil Instrument Han Sans', '{instrument}'"
    for size in (13.7, 9.3, 10.0, 18.6):
        for offset in (0.0, 0.3, 0.6, 0.5, 0.9):
            for mode in ("horizontal-tb", "vertical-rl"):
                tree = Tree(200, 200, font_family=han, font_size=size, line_height=1.0, align_items="start",
                            flex_direction="row" if mode == "horizontal-tb" else "column")
                spacer = box(height=offset, width=10) if mode == "horizontal-tb" else box(width=offset, height=10)
                tree.render(box(spacer, text("ab中", key="t", writing_mode=mode),
                                flex_direction="column" if mode == "horizontal-tb" else "row", align_items="start"))
                placed = tree.find("t")
                set_text = placed.text
                _, _, width, height = placed.inner
                assert width >= set_text.width and height >= set_text.height, (size, offset, mode, placed.inner)


def test_a_text_whose_room_comes_back_to_a_length_it_had_finds_it_set(instrument, monkeypatch):
    from sigil.elements import kind as kinds

    lengths = []
    set_at = typesetting.Paragraph._set
    monkeypatch.setattr(typesetting.Paragraph, "_set",
                        lambda paragraph, extent=None, flow=None: (lengths.append(extent), set_at(paragraph, extent, flow))[1])
    tree = Tree(400, 100, font_family=instrument, font_size=10)
    for frame in range(40):
        lengths.clear()
        # A room that moves among eight lengths and back, as an animation that repeats does.
        tree.render(box(text("signal steady", key="a"), text("and strong", key="b"), width=96 + frame % 8))
        tree.paint()
        if frame >= 8:
            assert lengths == [], frame
        assert all(len(tree.find(key).state["settings"]) <= kinds._KEPT for key in "ab")


def test_a_changed_text_is_made_ready_once_and_set_only_at_the_lengths_layout_asks_about(instrument, monkeypatch):
    made, lengths = [], []
    ready, set_at = typesetting.Paragraph.__init__, typesetting.Paragraph._set
    monkeypatch.setattr(typesetting.Paragraph, "__init__",
                        lambda paragraph, text, **how: (made.append(text), ready(paragraph, text, **how))[1])
    monkeypatch.setattr(typesetting.Paragraph, "_set",
                        lambda paragraph, extent=None, flow=None: (lengths.append(extent), set_at(paragraph, extent, flow))[1])
    tree = Tree(200, 100, font_family=instrument, font_size=10, line_height=1.0)
    for label in ("one", "two"):
        made.clear(), lengths.clear()
        tree.render(box(text(f"signal {label}", key="label"), width=45.5))
        tree.lay_out()
        # Laid out, the text is set at the room its box gives it, the one question layout asks of it here.
        assert (made, lengths) == ([f"signal {label}"], [45.5])
        # Painted in a room rounded to whole units, it is painted as it was set.
        tree.paint()
        assert tree.find("label").inner[2] == 46 and lengths == [45.5]
    # Its box moving it sets nothing.
    tree.render(box(text("signal two", key="label"), width=45.5, padding_top=5))
    tree.paint()
    assert lengths == [45.5]


def test_a_kind_that_keeps_a_paragraph_is_as_large_as_a_text_and_makes_its_words_ready_once_a_change(
        instrument, monkeypatch):
    made = []
    ready = typesetting.Paragraph.__init__

    class Label(Kind):
        name = "label"
        measured = True
        declares = PAINT | {"words"}

        def depends(self, placed):
            type_ = placed.inherited
            return placed.own["words"], {name: type_[name] for name in ("font_family", "font_size", "line_height")}

        def paragraph(self, placed):
            if "paragraph" not in placed.state:
                words, style = placed.depends
                placed.state["paragraph"] = typesetting.Paragraph(words, **style)
            return placed.state["paragraph"]

        def measure(self, placed, known_width, known_height, width, height):
            room = known_width if known_width is not None else None if math.isinf(width) else width
            wide, tall = self.paragraph(placed).measure(room)
            return math.ceil(wide), math.ceil(tall)

    label = Label()
    words = ["signal steady", "and strong", "wonderfully so"]
    page = lambda make, end: box(row([make(each + end, key=key) for key, each in enumerate(words)], width=130, gap=3),
                                 make(words[0] + end, key="below"), width=61.5, align_items="start")
    trees = [Tree(400, 200, font_family=instrument, font_size=10, line_height=1.2) for _ in range(2)]
    for end in ("", " more"):
        trees[0].render(page(text, end))
        with monkeypatch.context() as patched:
            patched.setattr(typesetting.Paragraph, "__init__",
                            lambda paragraph, text, **how: (made.append(text), ready(paragraph, text, **how))[1])
            trees[1].render(page(lambda each, key: Element(label, words=each, key=key), end))
            trees[1].lay_out()
        for key in (0, 1, 2, "below"):
            assert trees[0].bounds(key) == trees[1].bounds(key), (end, key)
        assert sorted(made) == sorted(each + end for each in [*words, words[0]])
        made.clear()


def test_what_a_text_keeps_of_how_it_was_set_is_bounded_however_its_width_moves(instrument):
    from sigil.elements import kind as kinds

    tree = Tree(400, 100, font_family=instrument, font_size=10)
    for frame in range(60):
        tree.render(box(text("signal steady and strong", key="label"), width=40 + frame))
        tree.paint()
        assert len(tree.find("label").state["settings"]) <= kinds._KEPT
    # What is kept is what the last frames asked for.
    assert 40 + 59 in tree.find("label").state["settings"]


def test_a_text_measures_as_wide_as_its_lines_with_their_indent_and_never_less_than_nothing(instrument):
    tree = Tree(400, 100, font_family=instrument, font_size=10, line_height=1.0, flex_direction="row",
                align_items="start")
    tree.render([text("ab cd", key="indented", text_indent=20), text("il", key="drawn together", letter_spacing=-8)])
    # Five characters of 6, 6, 3, 6 and 6, after an indent of 20, on one line.
    assert tree.bounds("indented") == (0, 0, 47, 10)
    assert len(tree.find("indented").text.lines) == 1
    # Two letters of 6 each spaced by -8 run back past where they start: they take no room, and are painted.
    together = tree.find("drawn together")
    assert [line.width for line in together.text.lines] == [-4]
    assert TEXT.measure(together, None, None, math.inf, math.inf)[0] == 0
    assert together.place.width == 0 and "glyphs 2" in tree.paint().transcript()


def test_a_spans_color_stated_anew_is_painted_with_nothing_set_again(instrument, monkeypatch):
    def colours(tree):
        lines = [line.strip() for line in tree.paint().transcript().splitlines()]
        return [next(word for word in line.split() if word.startswith("#")) for line in lines if line.startswith("glyphs")]

    tree = Tree(200, 60, font_family=instrument, font_size=10, color="#ffffff", align_items="start")
    described = lambda ink: text("ab ", span("cd", color=ink, text_decoration="underline"), " ef",
                                 key="inked", width=40)
    tree.render(described("#ff0000"))
    # Two lines: the span's run among the first's, and the second's.
    assert colours(tree) == ["#ffffff", "#ff0000", "#ffffff", "#ffffff"]
    set_before = tree.find("inked").text
    lengths = []
    set_at = typesetting.Paragraph._set
    monkeypatch.setattr(typesetting.Paragraph, "_set",
                        lambda paragraph, extent=None, flow=None: (lengths.append(extent), set_at(paragraph, extent, flow))[1])
    tree.render(described("#00ff00"))
    assert colours(tree) == ["#ffffff", "#00ff00", "#ffffff", "#ffffff"] and lengths == []
    # The text as it is placed is in the inks its spans state now, its lines and glyphs as they were set.
    placed = tree.find("inked").text
    assert placed.lines == set_before.lines and placed.glyphs == set_before.glyphs
    assert "fill rect" in tree.paint().transcript() and "#00ff00" in tree.paint().transcript().split("fill rect")[-1]
    # A span that states a colour where it stated none is set again.
    tree.render(text("ab ", span("cd", text_decoration="underline"), " ef", key="inked", width=40))
    assert set(colours(tree)) == {"#ffffff"} and len(lengths) > 0


def _lines(tree) -> list[tuple[str, str]]:
    """Every line drawn with the texts of a tree, in the order they are painted: how far down it is, and its colour."""
    drawn = [line.strip() for line in tree.paint().transcript().splitlines()]
    return [(line.split("(")[1].split(", ")[1], next(word for word in line.split() if word.startswith("#")))
            for line in drawn if line.startswith("fill rect")]


def test_the_lines_an_element_asks_for_are_drawn_with_all_the_text_in_it_in_its_own_colour(instrument):
    tree = Tree(200, 60, font_family=instrument, font_size=10, color="#ffffff", align_items="start")

    def drawn(*parts, **declared):
        tree.render(box(box(text(*(parts or ("ab",)), key="text", **declared), color="#ff0000"),
                        text_decoration="underline", color="#0000ff"))
        return _lines(tree)

    [(under, _)] = drawn()
    # Whatever is stated nearer, the colour of the letters among it, the line is as the outer box asked for it.
    assert drawn() == drawn(color="#00ff00") == drawn(text_decoration="none") == [(under, "#0000ff")]
    assert drawn(text_decoration_style="double", text_decoration_color="#00ff00") == [(under, "#0000ff")]
    assert drawn("a", span("b", color="#00ff00", text_decoration="none")) == [(under, "#0000ff")]
    # One that asks for lines has its own besides, over those it is in.
    first, (over, ink) = drawn(text_decoration="overline")
    assert first == (under, "#0000ff") and ink == "#ff0000" and float(over) < float(under)
    assert drawn(text_decoration="overline #00ff00") == [first, (over, "#00ff00")]
    assert drawn("a", span("b", text_decoration="overline #00ff00")) == [first, (over, "#00ff00")]
    # A variable holds all of it, and so does a signal.
    tree.render(text("ab", text_decoration=var("lines"), variables=dict(lines="underline"), color="#00ff00"))
    assert _lines(tree) == [(under, "#00ff00")]
    asked = signal("underline")
    tree.render(text("a", span("b", text_decoration=asked), text_decoration=asked, color="#00ff00"))
    assert _lines(tree) == [(under, "#00ff00")]
    asked.set("overline #0000ff")
    assert _lines(tree) == [(over, "#0000ff")] * len(_lines(tree)) != []


def test_a_variable_holds_all_that_a_word_for_several_of_a_text_states(instrument):
    # Each with one value of it, another, and one of those it states by its own name.
    several = {"text_decoration": ("underline 2px #ff0000", "none", dict(text_decoration_line="overline")),
               "text_emphasis": ("open dot #ff0000", "none", dict(text_emphasis_style="circle")),
               "white_space": ("pre", "normal", dict(white_space_collapse="collapse"))}
    tree = Tree(100, 100, font_family=instrument, font_size=10, color="#ffffff")

    def drawn(described, **around):
        tree.render(box(described, **around))
        return pixels(tree)

    def words(**stated):
        return text("aa  aa aa", width=30, **stated)

    for name, (written, other, one) in several.items():
        taken = {name: var("own")}
        shown = drawn(words(**{name: written}))
        assert drawn(words(**taken), variables=dict(own=written)) == shown
        assert drawn(words(classes="a"), variables=dict(own=written), stylesheet=[rule(".a", **taken)]) == shown
        assert drawn(words(**{name: var("none", written)})) == shown
        assert drawn(words(**taken), variables=dict(own=other)) == drawn(words(**{name: other})) != shown
        # A variable with no value states none of them, and the last written decides.
        assert drawn(words(**{name: var("none")}, **one)) == drawn(words(**one)) != drawn(words())
        with pytest.raises(ValueError) as written_out:
            words(**{name: "wrong words"})
        with pytest.raises(ValueError, match=re.escape(str(written_out.value))):
            drawn(words(**taken), variables=dict(own="wrong words"))
        with pytest.raises(TypeError, match=f"^a span takes no variable, and its '{name}' was given Var"):
            span("a", **taken)


def test_a_tree_kept_draws_the_lines_with_its_text_a_new_one_draws(instrument):
    stated = [dict(), dict(text_decoration="underline"), dict(text_decoration="overline wavy #ff0000 0.1em"),
              dict(color="#00ff00"), dict(text_decoration="line-through", color="#ff0000"),
              dict(text_decoration="none"), dict(text_decoration="underline", text_underline_offset="20%")]
    kept = Tree(200, 200, font_family=instrument, font_size=10, color="#ffffff")
    shown = set()
    for outer in stated:
        for inner in stated:
            described = lambda: box(text("abg ", span("dg", **inner), key="spanned"), text("abg", **inner), **outer)
            fresh = Tree(200, 200, font_family=instrument, font_size=10, color="#ffffff")
            for tree in (kept, fresh):
                tree.render(described())
            assert kept.paint().transcript() == fresh.paint().transcript(), (outer, inner)
            shown.add(kept.paint().transcript())
    assert len(shown) > 30


def test_a_line_that_changes_passes_from_one_look_to_the_other(instrument):
    tree = Tree(200, 60, font_family=instrument, font_size=10, color="#ffffff", align_items="start")
    described = lambda **stated: text("ab", key="text", transition="all 1s linear", text_decoration_line="underline", **stated)
    tree.render(described(text_decoration_color="#000000", text_decoration_thickness=1, horizontal_scale=1))
    tree.update(0.0)
    tree.render(described(text_decoration_color="#ffffff", text_decoration_thickness=3, horizontal_scale=2))
    tree.update(1.0)
    tree.update(1.5)
    shown = tree.find("text").inherited
    assert (shown["text_decoration_thickness"], shown["horizontal_scale"]) == (2.0, 1.5)
    assert shown["text_decoration_color"] == pytest.approx((0.5, 0.5, 0.5, 1.0))
    tree.update(2.5)
    assert tree.find("text").inherited["text_decoration_color"] == "#ffffff"


def test_how_a_text_is_set_is_refused_where_it_is_written_naming_what_was_written():
    refused = {
        lambda: text("a", text_wrap="nowrap"): "'text_wrap' says where lines break, by wrap, balance or pretty: a text "
                                              "whose lines do not break to fit its room states text_wrap_mode='nowrap'",
        lambda: text("a", text_wrap="even"): "'text_wrap' takes wrap, balance or pretty, not 'even'",
        lambda: text("a", writing_mode="sideways"): "'writing_mode' takes horizontal-tb, vertical-rl or vertical-lr",
        lambda: text("a", max_lines=-1): "'max_lines' takes",
        lambda: text("a", max_lines=1.5): "'max_lines' takes a whole number of lines, such as 2, not 1.5",
        lambda: text("a", max_lines=True): "'max_lines' takes a whole number of lines",
        lambda: text("a", text_overflow=3):
            "'text_overflow' takes 'clip', 'ellipsis' or the text that ends text not all set",
        lambda: text("a", text_indent="hanging"): "'text_indent' takes one length, and beside it 'hanging', 'each-line' or both",
        lambda: text("a", text_indent="far"): "'far' is not a length for 'text_indent'",
        lambda: text("a", text_indent="8%"): "'8%' is not a length for 'text_indent'",
        lambda: text("a", text_indent=math.inf): "'text_indent' takes",
        lambda: text("a", paragraph_spacing=-1): "'paragraph_spacing' takes",
        lambda: text("a", text_align="middle"):
            "'text_align' takes one of start, center, end, left, right, justify, not 'middle'",
        lambda: text("a", font_feature_settings="liga"):
            "'font_feature_settings' takes CSS's settings as text: 'liga' is not a list of feature settings",
        lambda: rule(".x", font_variation_settings='"wght"'):
            "in the rule '.x': 'font_variation_settings' takes CSS's settings as text: ",
    }
    for call, sentence in refused.items():
        with pytest.raises((TypeError, ValueError), match=re.escape(sentence)):
            call()
    # What is taken is held as it is set by, a number of lines as a whole number.
    taken = text("a", text_wrap="balance", max_lines=2.0, text_indent=numpy.float32(4),
                 paragraph_spacing=Fraction(1, 2),
                 font_feature_settings='"liga" 0, "tnum"', font_variation_settings="normal")
    assert {name: taken.options[name] for name in ("max_lines", "paragraph_spacing")} == {
        "max_lines": 2, "paragraph_spacing": 0.5}
    assert type(taken.options["max_lines"]) is int
    # An indent with a word beside it is one text, its length read and the words after it, however they were written.
    assert [text("a", text_indent=written)._inherited["text_indent"]
            for written in (numpy.float32(4), "9pt hanging", " each-line hanging  12px", "1.5em hanging", "9pt")] == [
        4.0, "12.0px hanging", "12.0px hanging each-line", "1.5em hanging", 12.0]


def test_an_indent_that_hangs_in_ems_is_times_the_size_the_text_comes_to_have(instrument):
    tree = Tree(200, 100, font_family=instrument)
    for size in (10, 20):
        tree.render(box(text("aa bb", key="t", text_indent="0.5em hanging", width=2.5 * size), font_size=size))
        assert [line.left for line in tree.find("t").text.lines] == [0, size / 2]


def test_line_height_is_a_multiple_of_the_size_of_each_text_or_a_length_for_all_of_them(instrument):
    tree = Tree(200, 400, font_family=instrument, font_size=10, align_items="start")
    heights = lambda **stated: [tree.bounds(key)[3] for key in ("same", "larger")
                                if tree.render(box(text("a", key="same"), text("a", key="larger", font_size=20),
                                                   **stated))
                                is None]
    assert heights(line_height=2) == [20, 40]
    # A length is inherited as what it came to where it was stated.
    assert heights(line_height="24px") == heights(line_height="18pt") == heights(line_height="2.4rem") == [24, 24]
    assert heights(line_height="1.5em") == [15, 15]
    assert heights(line_height=var("tall"), variables={"tall": "3em"}) == [30, 30]
    tree.render(text("a", key="own", font_size=20, line_height="1.5em"))
    assert tree.bounds("own")[3] == 30

    for value in ("2", "tall", "150%", "1.2 em", ""):
        for call in (lambda: text("a", line_height=value), lambda: box(line_height=value),
                     lambda: span("a", line_height=value), lambda: Tree(10, 10, line_height=value)):
            with pytest.raises(ValueError, match="'line_height' takes a multiple of the size, a number such as 1.2, a len"):
                call()
    for value in (-1, "-2px", "-0.5em"):
        with pytest.raises(ValueError, match="'line_height' takes .*is below 0"):
            text("a", line_height=value)


def test_a_span_states_a_line_height_as_a_text_does_its_ems_times_its_own_size(instrument):
    tree = Tree(200, 400, font_family=instrument, font_size=10, line_height=1.0, align_items="start")

    def height(**stated):
        tree.render(text("a ", span("b", **stated), key="a"))
        return tree.bounds("a")[3]

    assert (height(), height(line_height=3), height(line_height="40px")) == (10, 30, 40)
    assert (height(font_size=20, line_height="2em"), height(line_height="5rem")) == (40, 50)
    tree.render(text("a ", span("b", font_size=20, line_height="normal"), key="a", line_height="12px"))
    fresh = Tree(200, 400, font_family=instrument, font_size=10, align_items="start")
    fresh.render(text(span("b", font_size=20), key="a"))
    assert tree.bounds("a")[3] == fresh.bounds("a")[3] > 12


def test_line_height_passes_between_two_lengths_and_jumps_between_a_length_and_a_number(instrument):
    tree = Tree(200, 400, font_family=instrument, font_size=10, align_items="start")

    def halfway(start, end):
        tree.render(None)
        for value in (start, end):
            tree.render(text("a", key="a", line_height=value, transition="line_height 1s linear"))
            tree.update(0.0)
        tree.update(0.25)
        return tree.bounds("a")[3]

    assert halfway("20px", "40px") == 25
    assert halfway(1, 5) == 20
    assert halfway("20px", 4) == 40


def test_a_normal_line_height_is_the_face_s_own_whatever_it_is_in(instrument):
    tree = Tree(100, 100, font_family=instrument, font_size=10, align_items="start")
    tree.render(text("a", key="a"))
    unasked = tree.bounds("a")[3]
    tree.render(box(text("a", key="a", line_height="normal"), line_height=4))
    assert tree.bounds("a")[3] == unasked != 40


def test_spacing_and_text_shadows_in_ems_are_times_the_size_that_states_them_and_inherited_in_units(instrument):
    tree = Tree(300, 100, font_family=instrument, line_height=1.0, color="#ffffff", align_items="start")
    tree.render(box(text("ab", key="near"), box(text("ab", key="far"), font_size=40),
                    font_size=10, letter_spacing="0.1em", word_spacing="0.5em", text_shadow=Shadow("0.1em", "0.2em"),
                    align_items="start"))
    near, far = tree.find("near"), tree.find("far")
    assert [(placed.inherited["letter_spacing"], placed.inherited["word_spacing"], placed.inherited["text_shadow"])
            for placed in (near, far)] == [(1.0, 5.0, (Shadow(1, 2),))] * 2
    # A letter of 0.6 em advances by the spacing besides, whatever size it is set in.
    assert [glyph.advance for glyph in near.text.glyphs] == [7, 7]
    assert [glyph.advance for glyph in far.text.glyphs] == [25, 25]


def test_a_spans_size_in_ems_is_times_the_size_of_the_text_or_span_it_is_in(instrument):
    tree = Tree(300, 100, font_family=instrument, line_height=1.0, font_size=20, align_items="start")
    tree.render(text("a", span("b", span("c", font_size="0.5em"), font_size="2em", letter_spacing="0.1em"),
                     span("d", font_size="1rem"), key="mixed", font_size=10))
    # The text is 10; the outer span 2em of that, spaced by a tenth of its own 20; the span in it half of 20,
    # spaced as the span round it is; the last a rem, the root's 20.
    assert [glyph.advance for glyph in tree.find("mixed").text.glyphs] == [6, 14, 8, 12]


def test_a_tree_whose_text_is_set_by_another_rule_of_its_lines_shows_what_a_new_one_does(instrument):
    words = ("\u4e2dcc\u4e2d (\u201caa\u201d), \u300cbb\u300d\u3001\u300ccc\u300d\u3002 aa-aa bb, cc.\ta  aa\u00adaaa\u00adaaaaaaaaaaaaaa." * 3
             + "\nabb cc cc a aa a")
    settings = {
        "font_optical_sizing": ["none", "auto"], "font_kerning": ["none", "optical"],
        "text_spacing_trim": ["space-all", "trim-both", "space-first", "trim-all", "normal"],
        "text_autospace": ["no-autospace", "ideograph-alpha", "normal"], "text_autospace_size": [0.5, 0.125],
        "mojikumi": [{("closing", "letters"): 0.3, ("a", "a"): -0.1}, {}], "hanging_marks": [{"a.": (0.5, 1)}, {}],
        "lang": ["ja", "en"], "line_break": ["anywhere", "strict"],
        "no_line_start": ["ab", ""], "no_line_end": [",.b", ""], "hanging_punctuation": ["first allow-end last", "none"],
        "line_margin": [4, (0, "0.5em"), "0.25rem", 0], "font_smooth": ["never", "auto"],
        "word_break": ["break-all", "keep-all", "normal"], "overflow_wrap": ["anywhere", "break-word", "normal"],
        "text_wrap_mode": ["nowrap", "wrap"], "white_space_collapse": ["collapse", "break-spaces", "preserve"],
        "white_space": ["nowrap", "pre-line", "pre-wrap"], "tab_size": [3, "2em", "1.5rem", 0],
        "hyphenate_character": ["=", "", "auto"], "hyphenate_limit_chars": [30, "auto 3 4", "auto"],
        "hyphenate_limit_lines": [0, 1, "no-limit"], "hyphenate_limit_zone": ["60%", "2em", 0],
        "direction": ["rtl", "ltr"], "text_indent": ["1em", "0.5rem hanging", "7px each-line hanging", 0],
        "last_line_indent": ["1em", 5, 0], "tab_stops": [[60], [("2em", "right", ".")], []],
        "text_emphasis": ["dot", "open #ff0000", "none"],
        "line_height_step": ["2em", 7, 0], "justification_limits": [dict(letter_spacing=(-0.1, 0.1)), {}],
    }

    def described(**stated):
        # One states it, one takes it from the box it is in, and one has it from a rule.
        return [box(text(words, key="inherits"), text(words, key="larger", font_size=14), width=83.5, **stated),
                box(text(words, key="states", **stated), width=61),
                box(text(words, key="ruled", classes="ruled"), width=70)]

    def shown(tree):
        keys = ("inherits", "larger", "states", "ruled")
        return ([tree.bounds(key) for key in keys], tree.paint().transcript(),
                [glyph[-3:] for key in keys for glyph in tree.find(key).text.glyphs])

    for name, values in settings.items():
        kept, seen = Tree(200, 900, font_family=instrument, font_size=10), []
        for value in values:
            stylesheet = [rule(".ruled", **{name: value})]
            seen.append([])
            # Only the lines of a justified text go by its limits.
            align = "justify" if name == "justification_limits" else "start"
            for tree in (kept, Tree(200, 900, font_family=instrument, font_size=10)):
                tree.render(box(*described(**{name: value}), stylesheet=stylesheet, text_align=align))
                seen[-1].append(shown(tree))
            assert seen[-1][0] == seen[-1][1], (name, value)
        # A face with no optical sizes and no forms for a language is set alike either way.
        assert name in ("font_optical_sizing", "lang") or seen[0] != seen[-1], name


def test_the_characters_of_a_column_stand_as_the_text_or_a_span_in_it_says_on_a_tree_kept_and_a_new_one(instrument):
    def described(orientation, combined):
        return [box(text("aa", key="column", writing_mode="vertical-rl", text_orientation=orientation)),
                box(text("a", span("12", text_combine_upright=combined), "a", key="number", writing_mode="vertical-rl"),
                    text_orientation="upright")]

    kept, seen = Tree(200, 400, font_family=instrument, font_size=10), []
    for stated in (("mixed", "none"), ("upright", "none"), ("upright", "all"), ("sideways", "digits 2")):
        fresh = Tree(200, 400, font_family=instrument, font_size=10)
        for tree in (kept, fresh):
            tree.render(described(*stated))
        assert [kept.bounds(key) for key in ("column", "number")] == [fresh.bounds(key) for key in ("column", "number")]
        assert kept.paint().transcript() == fresh.paint().transcript()
        seen.append([kept.bounds(key)[3] for key in ("column", "number")])
    assert seen[0][0] == seen[3][0] != seen[1][0]
    # Two digits in the room of one character leave the column shorter by one.
    assert seen[2][1] < seen[1][1] and seen[2][1] == seen[3][1]


def test_how_the_lines_of_a_text_are_set_is_stated_by_it_by_a_rule_or_by_what_it_is_in(instrument):
    def described(**stated):
        trim = {name: stated.pop(name) for name in ("text_box_trim",) if name in stated}
        return [box(text("aa bb aa bb aa bb", key="inherits", **trim), width=60, **stated),
                box(text("aa bb aa bb aa bb", key="states", **trim, **stated), width=60),
                box(text("aa bb aa bb aa bb", key="ruled", classes="ruled"), width=60,
                    stylesheet=[rule(".ruled", **trim, **stated)])]

    declared = dict(font_family=instrument, font_size=10, line_height=2.0)
    kept, seen = Tree(200, 400, **declared), []
    for stated in ({}, {"text_align": "justify"}, {"text_align": "justify", "text_align_last": "justify"},
                   {"text_align": "justify", "text_align_last": "justify", "text_justify": "inter-character"},
                   {"text_align_last": "end"}, {"text_box_trim": "trim-both"},
                   {"text_box_trim": "trim-both", "text_box_edge": "cap alphabetic"}, {}):
        fresh, asked = Tree(200, 400, **declared), typesetting.layout("aa bb aa bb aa bb", width=60, **declared, **stated)
        for tree in (kept, fresh):
            tree.render(described(**stated))
        for key in ("inherits", "states", "ruled"):
            assert kept.bounds(key) == fresh.bounds(key)
            assert kept.bounds(key)[3] == math.ceil(asked.height)
            shown = TEXT.placed(kept.find(key))[0]
            assert [glyph.x for glyph in shown.glyphs] == [glyph.x for glyph in asked.glyphs], (key, stated)
        assert kept.paint().transcript() == fresh.paint().transcript()
        seen.append((asked.height, *(glyph.x for glyph in asked.glyphs)))
    assert len(set(seen)) == len(seen) - 1 and seen[0] == seen[-1]

    # A text in a room its lines do not fill has its last line where text_align_last says, in the rounded room too.
    tree = Tree(100.5, 40, font_family=instrument, font_size=10)
    tree.render(text("a", key="a", text_align_last="right"))
    line = TEXT.placed(tree.find("a"))[0].lines[0]
    assert line.left + line.width == pytest.approx(tree.bounds("a")[2])


def test_a_trimmed_text_shares_its_baseline_and_only_a_text_is_trimmed(instrument):
    tree = Tree(200, 100, font_family=instrument, font_size=10, line_height=3, flex_direction="row",
                align_items="baseline")
    tree.render([text("a", key="whole"), text("a", key="cut", text_box_trim="trim-both", text_box_edge="cap alphabetic")])
    lines = {key: tree.bounds(key)[1] + TEXT.placed(tree.find(key))[0].baseline for key in ("whole", "cut")}
    assert lines["whole"] == pytest.approx(lines["cut"], abs=0.5) and tree.bounds("cut")[3] < 10
    with pytest.raises(ValueError, match="^'text_box_trim' takes which ends of a text are cut back to its letters: 'all'"):
        text("a", text_box_trim="all")
    with pytest.raises(TypeError, match="text_box_trim"):
        tree.render(box(text_box_trim="trim-both"))


def test_a_line_margin_in_ems_is_times_the_type_that_states_it_as_other_lengths_of_type_are(instrument):
    tree = Tree(200, 400, font_family=instrument, font_size=10, line_height=1.0)
    tree.render([box(text("a", key="inherits", font_size=30), line_margin="1em"),
                 box(text("a", key="states", font_size=30, line_margin=("1em", 0))),
                 text("a", key="rem", font_size=30, line_margin="1rem")])
    assert [tree.bounds(key)[3] for key in ("inherits", "states", "rem")] == [40, 60, 40]


def test_the_background_of_a_span_is_what_the_text_and_all_it_casts_lie_on_and_stays_where_its_pieces_move(instrument):
    def drawn(**declared):
        tree = Tree(200, 60)
        tree.render(text("ab ", span("cd", background="#ffcc33"), font_family=instrument, font_size=20, **declared))
        return tree.paint().transcript().splitlines()

    still = drawn()
    ground = [line for line in still if "#ffcc33" in line]
    assert len(ground) == 1 and ground[0].startswith("fill rect")
    for declared in (dict(text_shadow=Shadow(2, 2, color="#ff0000")), dict(text_stroke="2px #ff0000"),
                     dict(move=lambda piece: glyphs.Move((0, 8)))):
        lines = drawn(**declared)
        assert [line for line in lines if "#ffcc33" in line] == ground, declared
        assert next(line for line in lines if line.startswith(("fill", "stroke", "glyphs"))) == ground[0], declared


def test_the_background_of_a_span_is_a_colour_and_the_rest_of_a_box_is_refused_saying_what_widens_it():
    assert span("a", background="#fff").style == {"background": "#fff"}
    assert span("a", background=None).style == {}
    with pytest.raises(TypeError, match="a span's 'background' takes a colour, not LinearGradient"):
        span("a", background=linear_gradient("#fff", "#000"))
    with pytest.raises(ValueError, match="a span's 'background' takes a colour, not 'gould'"):
        span("a", background="gould")
    for name in ("padding", "padding_left", "border_radius", "box_shadow"):
        with pytest.raises(TypeError, match=f"'{name}' is of an element's box, and a span has none: .* a no-break space"):
            span("a", **{name: 4})
    with pytest.raises(TypeError, match="'background' is not of the annotation of a ruby"):
        ruby("a", "b", background="#fff")


def test_what_is_of_the_lines_of_a_whole_text_is_refused_of_a_span():
    for name, value in (("line_margin", 3), ("no_line_start", "a"), ("no_line_end", "a"),
                        ("hanging_punctuation", "first")):
        with pytest.raises(TypeError, match=f"^'{name}' is of a whole text and its lines"):
            span("a", **{name: value})


def test_white_space_is_the_two_it_states_in_an_element_a_rule_a_span_and_what_follows_a_signal(instrument):
    states = {"white_space_collapse": "preserve", "text_wrap_mode": "nowrap"}
    assert {name: text("a", white_space="pre")._inherited[name] for name in states} == states
    assert {name: rule(".a", white_space="pre").declared[name] for name in states} == states
    assert span("a", white_space="pre").style == states
    # Whichever was written last stands.
    assert text("a", white_space="pre", text_wrap_mode="wrap")._inherited["text_wrap_mode"] == "wrap"
    assert text("a", text_wrap_mode="wrap", white_space="pre")._inherited["text_wrap_mode"] == "nowrap"
    kept = signal("nowrap")
    tree = Tree(100, 100, font_family=instrument, font_size=10)
    tree.render(text("aa aa aa", key="t", width=30, white_space=kept))
    assert len(tree.find("t").text.lines) == 1
    kept.set("normal")
    tree.update(0)
    tree.paint()
    assert len(tree.find("t").text.lines) == 2
    tree.render(box(text("aa aa aa", key="t", width=30, text_wrap_mode=var("mode")), variables=dict(mode="nowrap")))
    assert len(tree.find("t").text.lines) == 1


def test_a_text_told_which_way_it_reads_is_aligned_in_the_room_it_is_painted_in(instrument):
    tree = Tree(100, 100, font_family=instrument, font_size=10, align_items="start")
    tree.render(box(text("ab", key="t"), width=50.4, direction="rtl"))
    assert tree.find("t").text.lines[0].left + 12 == tree.bounds("t")[2] == 50
    tree.render(box(text("\u05d0", key="t"), width=50.4, direction="ltr"))
    assert tree.find("t").text.lines[0].left == 0


def test_how_a_texts_lines_are_set_passes_between_two_lengths_and_jumps_between_two_words(instrument):
    halfway = {
        "text_indent": (0, 10, 5.0), "last_line_indent": (2, 6, 4.0), "line_height_step": (10, 20, 15.0),
        "tab_size": (4, 8, 6.0), "hyphenate_limit_zone": ("10%", "20%", "15%"), "hyphenate_limit_lines": (0, 3, 2),
        "hyphenate_limit_chars": ("5 2 2", "6 3 3", None), "hyphenate_character": ("1", "2", None),
        "tab_stops": ([10], [(20, "right")], None), "word_break": ("normal", "break-all", None),
        "justification_limits": ({}, {"word_spacing": (0.5, 2)}, None), "direction": ("ltr", "rtl", None),
    }
    for name, (start, end, between) in halfway.items():
        tree = Tree(100, 100, font_family=instrument, font_size=10)
        for value in (start, end):
            tree.render(text("aa bb\taa bb", key="t", width=30, transition="1s linear", **{name: value}))
            tree.update(0)
        tree.update(0.5)
        tree.paint()
        found = tree.find("t").inherited[name]
        assert found == (text("a", **{name: end})._inherited[name] if between is None else between), name


def test_a_text_leans_little_by_little_from_upright_and_from_an_oblique_that_states_no_angle(instrument):
    def halfway(start, end):
        tree = Tree(60, 40, font_family=instrument, font_size=20, color="#ffffff")
        for stated, now in ((start, 0.0), (end, 1.0)):
            tree.render(text("ab", key="t", transition="1s linear", **({} if stated is None else {"font_style": stated})))
            tree.update(now)
            pixels(tree)
        first = pixels(tree)
        tree.update(1.5)
        return first, tree.find("t").inherited.get("font_style"), pixels(tree)

    def leaning(font_style):
        tree = Tree(60, 40, font_family=instrument, font_size=20, color="#ffffff")
        tree.render(text("ab", key="t", font_style=font_style))
        return pixels(tree)

    for start, end, between in (("normal", "oblique 20deg", 10), (None, "oblique -20deg", -10), ("oblique 20deg", "normal", 10),
                                ("oblique 20deg", None, 10), ("oblique", "oblique 20deg", 17), ("oblique", "normal", 7)):
        first, style, shown = halfway(start, end)
        assert style == f"oblique {between}deg" and first == leaning(start or "normal"), (start, end)
        assert shown == leaning(style) != leaning(end or "normal")
    # An italic is another face, with nothing between it and an upright one.
    for start, end in (("normal", "italic"), ("italic", "oblique 20deg")):
        assert halfway(start, end)[1] == end


def test_a_number_the_type_is_set_by_is_refused_alike_for_a_text_a_span_an_element_and_a_span_of_one():
    takes = {"font_weight": "a weight from 1 to 1000, such as 400 or 700",
             "font_stretch": "a multiple of the face's normal width, a number such as 1.25",
             "horizontal_scale": "a multiple of the width the letters have, a number such as 0.9",
             "text_autospace_size": "a share of the width of a Han character, a number such as 0.25"}
    for name, what in takes.items():
        for value, error, sentence in (("25%", TypeError, f"'{name}' takes {what}, not '25%'"),
                                       (True, TypeError, f"'{name}' takes {what}, not True"),
                                       (-1, ValueError, f"'{name}' takes {what}, and -1 is below "),
                                       (math.nan, ValueError, f"'{name}' takes a finite number, not nan")):
            for write in (lambda: typesetting.layout("a", **{name: value}), lambda: text("a", **{name: value}),
                          lambda: typesetting.layout("a", spans=[(0, 1, {name: value})]), lambda: span("a", **{name: value})):
                with pytest.raises(error, match="^" + re.escape(sentence)):
                    write()
    for name in ("last_line_indent", "line_height_step"):
        with pytest.raises(TypeError, match=f"^'{name}' takes a finite number.*, not \\[1\\]"):
            typesetting.layout("a", **{name: [1]})
    for name in ("line_height", "tab_size"):
        with pytest.raises(TypeError, match=f"^'\\[1\\]' is not a '{name}': use a number of "):
            typesetting.layout("a", spans=[(0, 1, {name: [1]})])
