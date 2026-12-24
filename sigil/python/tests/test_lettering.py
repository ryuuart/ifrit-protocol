"""The letters of an element's text one by one: outlined, and moved piece by piece."""

import numpy
import pytest

from sigil import Gradient, glyphs
from sigil.elements import Tree, Shadow, Stroke, box, linear_gradient, rule, span, text, var

from conftest import each_shown, pixels


def test_a_text_is_outlined_over_its_fill_or_under_it_and_what_it_holds_and_a_span_in_it_alike(instrument):
    def inks(**stated):
        """How much of the picture is of the letters' own colour and of the outline, on a tree kept and on a new one."""
        [shown] = each_shown([box(text("O", span("O", color="#ff0000"), font_size=40), **stated)], 80, 60,
                             font_family=instrument, color="#ff0000", background="#000000")
        channels = numpy.frombuffer(bytes(shown.rgba8()), numpy.uint8).reshape(-1, 4).astype(int)
        return channels[:, 0].sum() // 255, channels[:, 2].sum() // 255

    plain, over = inks(), inks(text_stroke="4px #0000ff")
    under = inks(text_stroke="4px #0000ff", paint_order="stroke")
    assert plain[1] == 0 and over[0] < plain[0] == under[0] and over[1] > under[1] > 0
    # However it is written it is the same line, its ems times the type and its colour the text's where it states
    # none.
    for written in ("#0000ff 4px", (4, "#0000ff"), ("#0000ff", "4px"), "0.25em #0000ff", (4, (0, 0, 1)),
                    Stroke("#0000ff", 4), "4px blue", (var("wide"), "#0000ff")):
        assert inks(text_stroke=written, font_size=16, variables={"wide": 4}) == over, written
    assert inks(text_stroke=4)[1] == 0 and inks(text_stroke=4)[0] > plain[0]
    assert inks(text_stroke="none") == inks(text_stroke="0 blue") == plain
    assert inks(text_stroke="4px blue", paint_order="stroke fill") == under
    assert inks(text_stroke=Stroke("#0000ff", 4, linejoin="round", dasharray=(3, 3))) != over

    # A shadow is of the letters with their outline.
    def cast(**stated):
        [shown] = each_shown([text("O", font_size=40, color="#ff0000", text_shadow=Shadow(40, 0, color="#0000ff"),
                                   **stated)],
                             90, 60, font_family=instrument, background="#000000")
        return numpy.frombuffer(bytes(shown.rgba8()), numpy.uint8).reshape(60, 90, 4)[:, 42:]

    assert cast()[..., 2].sum() < cast(text_stroke="4px #00ff00")[..., 2].sum()
    assert cast(text_stroke="4px #00ff00")[..., 1].sum() == 0

    for wrong, sentence in (((1, 2), "takes a width and a colour"), ("1px 2px red", "takes a width and a colour"),
                            ("-1px red", "takes a width of zero or more"),
                            (linear_gradient("red", "blue"), "takes a width"),
                            (Stroke(linear_gradient("red", "blue"), 1), "not laid against a box"),
                            (Stroke("red", 1, start=0.5), "takes no 'start'")):
        with pytest.raises((TypeError, ValueError), match=f"^'text_stroke'.*{sentence}"):
            text("a", text_stroke=wrong)


def test_a_text_stroke_takes_time_to_change_as_what_it_is_made_of_does(instrument):
    tree = Tree(60, 60, font_family=instrument, font_size=40)
    for stroke in ("2px #000000", "6px #ff0000"):
        tree.render(text("O", key="a", text_stroke=stroke, transition="text_stroke 1s linear"))
        tree.update(0.0)
    tree.update(0.5)
    [shown] = tree.find("a").inherited["text_stroke"]
    assert (shown.width, shown.paint) == (4.0, pytest.approx((0.5, 0, 0, 1)))


def test_a_text_whose_pieces_move_draws_each_as_its_function_answers_and_is_laid_out_as_it_stands_still(instrument):
    declared = dict(font_family=instrument, color="#ffffff")
    words = ("abc de ", span("fg", color="#ff0000"))

    def lettered(**stated):
        return box(text(*words, key="text", font_size=20, padding=3, width=60, **stated), text("after", key="after"))

    # Pieces that stay are painted as the text is, its shadows and its outline with them.
    dressed = dict(text_stroke="2px #0000ff", text_shadow=[Shadow(2, 3, 2, color="#00ff00"), Shadow(1, 1)])
    for stated in ({}, dressed, {**dressed, "paint_order": "stroke"}, dict(color=Gradient.linear(0, 0, 50, 0, [
            ("#ff0000", 0), ("#0000ff", 1)])), dict(writing_mode="vertical-rl", height=70)):
        for by in ("characters", "words", "lines"):
            still, moved = each_shown([lettered(**stated), lettered(**stated, move=lambda piece: None, by=by)], 90, 90,
                                      **declared)
            shown = [numpy.frombuffer(bytes(one.rgba8()), numpy.uint8).astype(int) for one in (still, moved)]
            assert numpy.abs(shown[0] - shown[1]).max() <= 2, (stated, by)

    # Each piece is asked for once, in the order of the text, and drawn as sigil.glyphs draws it.
    asked = []

    def answers(piece):
        asked.append((piece.index, piece.count))
        return [glyphs.Move((3, 5), rotate="20deg"), dict(fill="#00ff00", transform_origin="baseline"), None,
                dict(move=glyphs.Move(opacity=0.5), tint="#ff0000"), glyphs.Move(opacity=0),
                dict(stroke=("#ff00ff", 2), paint_order="stroke")][piece.index % 6]

    def by_hand(graphics, placed):
        graphics.translate(*placed.inner[:2])
        for piece in glyphs.split(placed.text):
            given = answers(piece)
            piece.draw(graphics, **(given if isinstance(given, dict) else {} if given is None else {"move": given}))

    shown = [bytes(one.rgba8()) for one in each_shown([lettered(move=answers), lettered(paint=by_hand)], 90, 90, **declared)]
    assert shown[0] == shown[1]
    assert asked[:7] == [(index, 7) for index in range(7)]

    # The text's own colour by its name is what the piece is painted in already.
    named, unsaid = each_shown([lettered(move=lambda piece: dict(fill="currentColor", stroke=("currentcolor", 1))),
                                lettered(move=lambda piece: dict(stroke=("currentcolor", 1)))], 90, 90, **declared)
    assert bytes(named.rgba8()) == bytes(unsaid.rgba8())

    # A kept tree lays nothing out for another function, and paints what a new one does.
    tree = Tree(90, 90, **declared)
    tree.render(lettered())
    still = [tree.bounds(key) for key in ("text", "after")]
    seen, arranged = set(), tree.counts.arranged
    for frame in range(4):
        def swings(piece, frame=frame):
            return glyphs.wave(piece.index, frame / 7, glyphs.Move((0, 9)))

        fresh = Tree(90, 90, **declared)
        for each_tree in (tree, fresh):
            each_tree.render(lettered(move=swings))
        assert pixels(tree) == pixels(fresh)
        assert [tree.bounds(key) for key in ("text", "after")] == still
        assert tree.find("text").depends == fresh.find("text").depends
        assert tree.counts.arranged == arranged
        seen.add(bytes(pixels(tree).rgba8()))
        # The same function is taken to answer what it did, and the picture is the one before.
        tree.render(lettered(move=swings))
        assert tree.paint() is tree.paint()
    assert len(seen) == 4


def test_a_move_answers_where_on_an_axis_of_its_face_a_letter_is_drawn_and_the_shadow_it_casts_with_it():
    def shown(settings, **stated):
        """How much ink there is in each channel, on a tree kept and on a new one."""
        [image] = each_shown([text("HHH", font_family="Sigil Instrument Variable", font_size=40, color="#ff0000", **stated,
                                   move=lambda piece: dict(font_variation_settings=settings) if piece.index else None)],
                             90, 60, background="#000000")
        return numpy.frombuffer(bytes(image.rgba8()), numpy.uint8).reshape(-1, 4).astype(int).sum(axis=0)

    dressed = dict(text_shadow=Shadow(0, 4, color="#0000ff"), text_stroke="1px #00ff00")
    for stated in ({}, dressed):
        plain, thick = shown(None, **stated), shown('"GRAD" 150', **stated)
        assert thick[0] > plain[0] and all(thick[channel] > plain[channel] for channel in ((1, 2) if stated else ()))


def test_what_moves_the_pieces_of_a_text_is_refused_by_name_where_it_is_none(instrument):
    for given, sentence in ((dict(move=glyphs.Move()), "'move' takes a function that is given each piece of the text"),
                            (dict(move=len, by="letters"), "'by' takes characters, words or lines, not 'letters'"),
                            (dict(by="words"), "'by' says which pieces 'move' is given")):
        with pytest.raises((TypeError, ValueError), match=f"^{sentence}"):
            text("a", **given)
    with pytest.raises(TypeError, match="'move' is given to text.* itself, not a declaration a rule states"):
        rule("text", move=len)
    for answered, sentence in ((3, "a text's 'move' answers a sigil.glyphs.Move"),
                               (dict(moved=1), "a text's 'move' answers what a piece's draw takes, .* 'moved' is not one"),
                               (dict(move=(1, 2)), "what a text's 'move' answers has a sigil.glyphs.Move under 'move'"),
                               (dict(paint_order="under"), "'paint_order' takes")):
        tree = Tree(20, 20, font_family=instrument)
        tree.render(text("a", move=lambda piece: answered))
        with pytest.raises((TypeError, ValueError), match=f"^{sentence}"):
            tree.paint()
