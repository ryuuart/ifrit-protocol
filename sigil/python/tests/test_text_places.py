"""How a thing's words are set, asked of it: its layout, where a stretch of it is seen, and how large it would be in another room."""

import pathlib
import sys
from operator import eq

import pytest

import sigil
from sigil import sketch, use_frame
from sigil.arrange import Rectangle
from sigil.elements import box, canvas, rule, span, text
from sigil.glyphs import Move
from sigil.signals import computed, each, signal
from sigil.testing import mount
from sigil.text import Paragraph, TextLayout
from test_readme import sketch_of_the_guide

SKETCHES = pathlib.Path(__file__).resolve().parents[2] / "sketches"
SIZE = (400, 300)
PASSAGE = "Every thing you made can be asked where it is, and the phrase in it as well."


def painted(picture, wanted=(255, 0, 0)):
    """The upright box of the pixels of about one colour: left, top, right and bottom."""
    data = picture.rgba8()
    found = [(at // 4 % picture.width, at // 4 // picture.width) for at in range(0, len(data), 4)
             if sum(abs(data[at + part] - wanted[part]) for part in range(3)) < 120]
    across, down = zip(*found)
    return min(across), min(down), max(across) + 1, max(down) + 1


def words_in(made, **surface):
    """A sketch whose body answers one box round what ``made`` makes, which is kept as ``found``."""
    found = []

    @sketch(size=SIZE)
    def page():
        found.append(made())
        return box(found[0], **{"width": 400, "height": 300, "background": "#000000", "color": "#ffffff"} | surface)

    return page, found


# -- the words as they are set -------------------------------------------------------------------


def test_the_text_of_a_thing_is_its_layout_counted_from_the_room_inside_border_and_padding():
    page, found = words_in(lambda: text("HHHH", font_size=40, padding=30, border="4px solid #000000", position="absolute",
                                        left=50, top=40))
    with mount(page, pixel_ratio=1, target="cpu") as shown:
        words, = found
        picture = shown.image()
        assert isinstance(words.text, TextLayout) and words.text.text == "HHHH"
        assert len(words.text.lines) == 1 and len(words.text.glyphs) == 4
        room, line = words.place.inner, words.text.lines[0]
        left, _, _, bottom = painted(picture, (255, 255, 255))
        x, y = words.to_global(room.x + line.left, room.y + line.baseline)
        assert (x, y) == (84.0, pytest.approx(bottom, abs=1.0)) and x <= left < x + 6


def test_the_text_holds_what_was_assigned_before_that_line():
    said = []

    @sketch(size=SIZE)
    def page():
        words, shown = text("one", font_size=20), signal("one two")
        other = text(shown, font_size=20)

        @use_frame
        def ask(frame):
            words.content = "one two three four"
            words.width = 60
            shown.set("four")
            said.append((words.text.text, len(words.text.lines) > 1, other.text.text))

        return box(words, other, width=300)

    with mount(page):
        assert said[0] == ("one two three four", True, "four")


def test_what_shows_no_words_has_no_text_and_says_whom_to_ask():
    page, found = words_in(lambda: box(text("a")))
    with mount(page):
        for ask in (lambda: found[0].text, lambda: found[0].text_rects(0, 1)):
            with pytest.raises(AttributeError, match="is a box and has no words of its own: ask the thing that text"):
                ask()
        with pytest.raises(AttributeError, match="'text' is not assigned of .*: assign content"):
            found[0].children[0].text = "b"


def test_words_that_stand_nowhere_are_refused_and_those_on_their_way_out_still_answer():
    kept = {}

    @sketch(size=SIZE)
    def page():
        kept["there"] = there = signal(["a"])

        def row(name):
            kept["words"] = text("going now", font_size=20, transition="opacity 1s", ending_style={"opacity": 0})
            return kept["words"]

        kept["apart"] = text("a")
        return box(each(there, row))

    with mount(page) as shown:
        for ask in (lambda thing: thing.text, lambda thing: thing.text_rects(0, 1), lambda thing: thing.measure(50),
                    lambda thing: thing.computed_style):
            with pytest.raises(ValueError, match="stands nowhere on the frame"):
                ask(kept["apart"])
        words = kept["words"]
        before = words.text_rects(0, 5)
        kept["there"].set([])
        shown.advance(seconds=0.5)
        assert words.text_rects(0, 5) == before and words.text.text == "going now" and words.measure()[0] > 0
        assert words.computed_style.opacity < 1
        shown.advance(seconds=2)
        with pytest.raises(ValueError, match="stands nowhere on the frame"):
            words.text_rects(0, 5)


# -- where a stretch of it is seen ---------------------------------------------------------------


@pytest.mark.parametrize("look", [
    {}, {"rotate": "20deg"}, {"scale": 1.4, "transform_origin": "left top"}, {"text_align": "right"},
    {"writing_mode": "vertical-rl", "width": 150, "height": 160},
    {"writing_mode": "vertical-lr", "width": 150, "height": 160},
    {"writing_mode": "vertical-rl", "width": 150, "height": 160, "rotate": "-15deg"},
], ids=["lines", "turned", "scaled", "aligned", "columns from the right", "columns from the left", "turned columns"])
def test_the_rectangle_of_a_phrase_is_round_the_glyphs_that_are_painted(look):
    first, phrase = "one two three four ", "HHHH"
    page, found = words_in(lambda: text(first, span(phrase, color="#ff0000"), " and more", font_size=30, padding=14,
                                        position="absolute", left=60, top=50, **{"width": 170} | look))
    with mount(page, pixel_ratio=1, target="cpu") as shown:
        ink = painted(shown.image())
        spot, = found[0].text_rects(len(first), len(first) + len(phrase))
        assert isinstance(spot, Rectangle)
        edges = spot.x, spot.y, spot.x + spot.width, spot.y + spot.height
        # The ink is in it, and it runs past the ink by no more than a line has over and under a capital.
        room = 14 * (look.get("scale", 1) if "scale" in look else 1)
        assert all(-1 <= inside - edge <= room for edge, inside in zip(edges[:2], ink[:2]))
        assert all(-1 <= edge - inside <= room for edge, inside in zip(edges[2:], ink[2:]))


def test_a_phrase_over_several_lines_has_a_rectangle_for_each_and_a_line_is_the_range_it_holds():
    page, found = words_in(lambda: text(PASSAGE, font_size=20, width=170, padding=10))
    with mount(page):
        words, = found
        lines, room = words.text.lines, words.place.inner
        assert len(lines) > 3
        spots = words.text_rects(0, len(PASSAGE))
        assert len(spots) == len(lines)
        for spot, line in zip(spots, lines, strict=True):
            assert words.text_rects(line.start, line.end) == [spot]
            assert (spot.x, spot.y, spot.height) == pytest.approx((room.x + line.left, room.y + line.top, line.bottom - line.top))
            # The space the line was broken at hangs past its words, and is no part of it.
            assert spot.width == pytest.approx(line.width, abs=0.01)
        start = PASSAGE.index(" ", lines[0].end - 2)
        assert words.text_rects(start, start + 1) == []


def test_a_range_that_letters_of_the_other_direction_part_has_a_rectangle_for_each_part():
    page, found = words_in(lambda: text("ab \u05d0\u05d1\u05d2 cd", font_size=20))
    with mount(page):
        words, = found
        across = {glyph.character: (glyph.x, glyph.x + glyph.advance) for glyph in words.text.glyphs}
        # The first Hebrew letter stands right of the other two.
        assert across[3][0] > across[4][0] > across[5][0]
        latin, hebrew = words.text_rects(1, 4)
        assert (latin.x, latin.x + latin.width) == pytest.approx((across[1][0], across[2][1]))
        assert (hebrew.x, hebrew.x + hebrew.width) == pytest.approx(across[3])
        assert len(words.text_rects(1, 6)) == len(words.text_rects(0, 9)) == 1


@pytest.mark.parametrize("look", [{}, dict(writing_mode="vertical-rl")])
def test_letters_drawn_as_one_shape_have_an_equal_share_of_it_each_and_an_accent_has_that_of_its_letter(look):
    """The words are in a face that draws f and i as one shape, as it does with f, f and i."""
    words = "ffi cafe\u0301 fi"
    page, found = words_in(lambda: text(words, font_size=30, font_family="Hoefler Text", **look))
    with mount(page):
        thing, = found
        glyphs = {glyph.character for glyph in thing.text.glyphs}
        assert not glyphs & {1, 2, 8, 11}, "the face draws them as one shape"
        # How far along the line each begins and ends.
        along = [(spot.y, spot.y + spot.height) if look else (spot.x, spot.x + spot.width)
                 for spot, in (thing.text_rects(at, at + 1) for at in range(len(words)))]
        for before, after in ((0, 1), (1, 2), (10, 11)):
            assert along[before][1] == pytest.approx(along[after][0])
            assert along[before][1] - along[before][0] == pytest.approx(along[after][1] - along[after][0], abs=1e-3)
            assert along[before][1] > along[before][0]
        assert along[7] == along[8] and along[7][0] > along[6][0]
        assert thing.text_rects(8, 8) == thing.text_rects(1, 1) == []
        # A range that begins or ends in the middle of one goes from there.
        spot, = thing.text_rects(2, 5)
        whole = (spot.y, spot.y + spot.height) if look else (spot.x, spot.x + spot.width)
        assert whole == pytest.approx((along[2][0], along[4][1]))


def test_a_joined_pair_that_is_read_from_the_right_is_shared_from_the_right():
    page, found = words_in(lambda: text("\u0633\u0644\u0627\u0645", font_size=30, direction="rtl"))
    with mount(page):
        thing, = found
        assert len(thing.text.glyphs) == 3
        spots = [thing.text_rects(at, at + 1)[0] for at in range(4)]
        assert [spot.x for spot in spots] == sorted((spot.x for spot in spots), reverse=True)
        assert spots[1].width == pytest.approx(spots[2].width) and spots[1].x == pytest.approx(spots[2].x + spots[2].width)


@pytest.mark.parametrize("letter", ["\U0001f469\u200d\U0001f467", "\U0001f1eb\U0001f1f7", "\U0001f44d\U0001f3fd", "\u2764\ufe0f"])
def test_what_is_seen_as_one_character_is_one_whichever_part_of_it_is_asked_for(letter):
    page, found = words_in(lambda: text("a" + letter + "b", font_size=30))
    with mount(page):
        thing, = found
        whole = thing.text_rects(1, 1 + len(letter))
        assert len(whole) == 1 and all(thing.text_rects(at, at + 1) == whole for at in range(1, 1 + len(letter)))


def test_a_range_of_nothing_has_no_rectangle_and_one_past_the_text_is_refused_with_how_long_that_is():
    page, found = words_in(lambda: text("four", font_size=20))
    with mount(page):
        words, = found
        assert words.text_rects(2, 2) == words.text_rects(4, 4) == []
        for start, end in ((0, 5), (-1, 2), (3, 2)):
            with pytest.raises(ValueError, match="which shows 4 characters: give a start from 0 and an end"):
                words.text_rects(start, end)
        with pytest.raises(TypeError, match="'end' is a place among the characters of the text, a whole number"):
            words.text_rects(0, 1.5)


def test_words_that_are_not_displayed_have_no_rectangle():
    page, found = words_in(lambda: text("four", font_size=20, display="none"))
    with mount(page):
        assert found[0].text_rects(0, 4) == []


def test_a_marker_put_behind_a_phrase_is_there_in_the_picture_in_which_the_words_are_set_anew():
    kept = {}
    start = PASSAGE.index("where it is")

    @sketch(size=SIZE)
    def page():
        kept["words"] = words = text(PASSAGE, font_size=20, width=300)
        kept["marker"] = marker = box(position="absolute", background="#ff0000")

        @use_frame
        def mark(frame):
            words.width = 300 - 60 * frame.time
            spot = words.text_rects(start, start + len("where it is"))[0]
            marker.left, marker.top, marker.width, marker.height = spot

        return box(marker, words, width=400, height=300)

    with mount(page) as shown:
        for _ in range(5):
            assert tuple(kept["marker"].bounds) == pytest.approx(tuple(
                kept["words"].text_rects(start, start + len("where it is"))[0]), abs=0.6)
            shown.advance(seconds=0.4)


def test_words_that_stand_still_and_are_asked_in_every_frame_have_no_picture_made_where_an_equal_list_is_no_change():
    def pictures(**compared):
        @sketch(size=SIZE)
        def page():
            words, spots, lines = text(PASSAGE, width=170), signal([], **compared), signal([], **compared)

            @use_frame
            def ask(frame):
                spots.set(words.text_rects(0, len(PASSAGE)))
                lines.set(words.text.lines)

            def markers(pen):
                for spot, line in zip(spots(), lines(), strict=True):
                    pen.rect(spot.x, spot.y, line.width, spot.height)

            return box(canvas(markers, position="absolute", inset=0), words)

        with mount(page) as shown:
            return shown.advance(5)

    assert pictures(equals=eq) == 0
    # Another list is a change to a signal that is told nothing else.
    assert pictures() == 5


@pytest.mark.parametrize("load, drawing, asked", [
    (lambda: sketch_of_the_guide("marked"), "markers",
     lambda words: words.text_rects(PASSAGE.index("where it is"), PASSAGE.index("where it is") + len("where it is"))),
    (lambda: sigil.load(SKETCHES / "marked_text.py"), "rules", lambda words: words.text.lines),
], ids=["the guide's markers", "the sketch's lines"])
def test_what_is_drawn_by_the_places_of_words_is_drawn_again_only_where_one_of_them_is_another(load, drawing, asked):
    runs = []

    def count(frame, event, _):
        if event == "call" and frame.f_code.co_name == drawing:
            runs.append(drawing)

    with mount(load(), fps=30) as page:
        def words():
            drawn = next(each for each in page.find_all(selector="canvas") if each.parent.children[0] is each)
            return drawn.parent.children[1]

        changes, before = 0, asked(words())
        outer = sys.getprofile()
        for _ in range(90):
            sys.setprofile(count)
            try:
                page.advance()
            finally:
                sys.setprofile(outer)
            now = asked(words())
            changes, before = changes + (now != before), now
        assert len(runs) == changes and 1 < changes < 60


# -- how large it would be -----------------------------------------------------------------------


@pytest.mark.parametrize("width", [60, 120, 211.5, 380])
def test_a_measure_is_the_size_of_the_same_words_standing_at_that_width(width):
    sheet = [rule(".body", line_height=1.6, padding=4, letter_spacing="0.05em")]
    kept = {}

    @sketch(size=SIZE)
    def page():
        def words():
            return text(PASSAGE, classes="body")

        kept["here"], kept["there"] = words(), words()
        return box(box(box(kept["here"], width=300, padding=10), font_size=22, font_weight=700, stylesheet=sheet),
                   box(box(kept["there"], width=width), font_size=22, font_weight=700, stylesheet=sheet))

    with mount(page):
        here, there = kept["here"], kept["there"]
        standing, tree = tuple(here.bounds), here._placed._tree
        arranged, drawn = tree.counts.arranged, here._placed
        assert here.measure(width) == (there.place.width, there.place.height)
        # Nothing that stands was touched, and nothing of it was laid out again.
        assert tree.counts.arranged == arranged and here._placed is drawn and tuple(here.bounds) == standing


def test_with_no_width_a_text_is_as_wide_as_it_wants_and_no_wider_than_the_page():
    page, found = words_in(lambda: box(text("short", font_size=20), text(PASSAGE, font_size=20), width=50))
    with mount(page):
        short, long = found[0].children
        # The box is on whole units, and the words are not.
        assert short.measure() == pytest.approx(Paragraph("short", font_size=20).measure(), abs=1)
        assert long.measure()[0] <= 400 and long.measure()[1] > short.measure()[1]


def test_a_box_with_things_in_it_is_measured_with_all_that_was_assigned_to_them_and_they_stay_where_they_stand():
    kept = {}

    @sketch(size=SIZE)
    def page():
        kept["inside"] = inside = text("one two three", font_size=20)
        kept["card"] = card = box(inside, box(height=30), padding=10, width=200)
        kept["said"] = said = []

        @use_frame
        def ask(frame):
            said.append(card.measure())
            inside.content = "one two three four five six seven eight nine"
            said.append(card.measure())
            said.append(card.measure(1000))
            said.append((card.place.width, card.place.height))

        return box(card)

    with mount(page):
        first, second, wide, standing = kept["said"]
        assert first[0] == second[0] == wide[0] == 200 and first[1] < second[1]
        assert second == wide == standing and kept["inside"].parent is kept["card"]


def test_what_is_placed_by_itself_is_measured_in_the_whole_of_the_room():
    page, found = words_in(lambda: text(PASSAGE, font_size=20, position="absolute", left=250, top=10))
    with mount(page):
        words, = found
        assert words.measure(200)[1] == Paragraph(PASSAGE, font_size=20).measure(200)[1]
        assert words.place.width <= 150 and tuple(words.bounds)[:2] == (250, 10)


def test_a_share_of_the_room_and_a_rem_are_taken_of_what_the_thing_is_measured_in():
    page, found = words_in(lambda: box(box(height="2rem"), width="50%", padding="1rem"), font_size=12)
    with mount(page):
        assert found[0].measure(300) == (150, found[0].place.height)


def test_what_is_on_its_way_is_measured_as_it_is_to_be():
    kept = {}

    @sketch(size=SIZE)
    def page():
        kept["card"] = box(width=100, height=20, transition="all 1s linear")
        return box(kept["card"])

    with mount(page) as shown:
        card = kept["card"]
        card.width, card.height = 200, 60
        shown.advance()
        shown.advance(seconds=0.5)
        assert 100 < card.place.width < 200
        assert card.measure() == (200, 60)


def test_a_text_that_shows_a_flow_is_measured_with_none_of_it():
    kept = []

    @sketch(size=SIZE)
    def page():
        kept.extend((text(PASSAGE, flow_into="story", flow_from="story", width=100, height=30, font_size=16),
                     text(flow_from="story", width=100, font_size=16)))
        return box(*kept, align_items="flex-start")

    with mount(page):
        _, second = kept
        assert second.bounds.height > 40 and second.measure(100) == (100, 0)


def test_the_rectangle_of_words_that_a_move_puts_elsewhere_is_where_they_are_set():
    page, found = words_in(lambda: text("moving", font_size=20, color="#ff0000", move=lambda piece: Move((0, 60))))
    with mount(page, pixel_ratio=1, target="cpu") as shown:
        spot, = found[0].text_rects(0, 6)
        _, top, _, _ = painted(shown.image())
        assert spot.y == 0 and top > spot.y + spot.height


def test_a_width_that_is_no_width_is_refused():
    page, found = words_in(lambda: text("a"))
    with mount(page):
        with pytest.raises(ValueError, match="'width' is the width of the room a thing is measured in, 0 or more, not -4"):
            found[0].measure(-4)
        with pytest.raises((TypeError, ValueError), match="width"):
            found[0].measure("50%")


def test_a_drawing_that_asks_how_words_are_set_is_warned_of_as_one_that_asks_where_a_thing_is():
    @sketch(size=SIZE)
    def page():
        words = text("a")
        kept.append(asked := signal(False))
        return box(words, canvas(lambda pen: words.text, width=10, height=10),
                   text(computed(lambda: str(words.measure()[0]) if asked() else "")))

    kept = []
    with pytest.warns(UserWarning) as said:
        with mount(page) as shown:
            kept[0].set(True)
            shown.advance()
    messages = [str(each.message) for each in said]
    assert [message.split("'")[1] for message in messages] == ["text", "measure"]
    # Where the thing is says nothing of its words, so that is not what they are told to follow.
    assert all("ask in a function under @use_frame, and hand the answer on by a signal" in message
               and "use_bounds" not in message for message in messages)


def test_no_words_are_set_or_measured_in_a_frame_in_which_nobody_asks(monkeypatch):
    from sigil.elements import measuring
    from sigil.elements.tree import Tree

    asked = []
    monkeypatch.setattr(measuring, "text_rects", lambda *given: asked.append(given))
    monkeypatch.setattr(Tree, "_measure_standing", lambda *given: asked.append(given))
    page, _ = words_in(lambda: text(PASSAGE))
    with mount(page) as shown:
        shown.advance(5)
    assert not asked


# -- a sketch of it ------------------------------------------------------------------------------


def test_the_markers_of_the_sketch_lie_behind_their_phrases_wherever_the_coil_has_put_them():
    with mount(sigil.load(SKETCHES / "marked_text.py"), pixel_ratio=1) as page:
        counts = set()
        for _ in range(8):
            fields = [each for each in page.find_all(selector=".field") if each.children[0].classes == {"marker"}]
            assert len(fields) == 2
            for field in fields:
                words, = (each for each in field.children if "body" in each.classes)
                story = words.text.text
                spots = [spot for phrase in ("with its several powers", "endless forms most beautiful")
                         for spot in words.text_rects(story.index(phrase), story.index(phrase) + len(phrase))]
                shown = [each.bounds for each in field.children if "marker" in each.classes and each.bounds.width]
                counts.add(len(shown))
                assert len(shown) == len(spots) >= 2
                for marker, spot in zip(shown, spots):
                    # The boxes are on whole units, and the words are not.
                    assert tuple(marker) == pytest.approx((spot.x - 3, spot.y, spot.width + 6, spot.height), abs=1.01)
            cards, rings = page.find_all(selector=".card"), page.find_all(selector=".ring")
            assert len(cards) == 3
            for card, ring in zip(cards, rings, strict=True):
                assert ring.computed_style.border_color == card.computed_style.background
            page.advance(seconds=0.7)
        assert len(counts) > 1, "the phrases are broken otherwise as the coil drifts"
