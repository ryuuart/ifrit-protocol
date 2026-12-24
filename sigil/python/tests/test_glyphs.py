import math

import numpy as np
import pytest

from sigil import Gradient, Graphics, color, glyphs, render_cpu, text
from sigil.compositor import solid
from sigil.geometry import Transform
from sigil.glyphs import Move


def near(move: Move, other: Move) -> bool:
    def numbers(which: Move) -> list[float]:
        scale = which.scale if isinstance(which.scale, tuple) else (which.scale, which.scale)
        return [*which.translate, which.rotate, *scale, *which.skew, which.opacity, which.skew_x, which.skew_y]

    return numbers(move) == pytest.approx(numbers(other), abs=1e-6)


def test_a_layout_splits_into_pieces_that_leave_white_space_out_and_stand_where_it_has_them(instrument):
    layout = text.layout("ab cd\nef", font_size=10, font_family=instrument)
    for by, held in (("characters", ["a", "b", "c", "d", "e", "f"]), ("words", ["ab", "cd", "ef"]),
                     ("lines", ["abcd", "ef"])):
        pieces = glyphs.split(layout, by)
        assert ["".join(layout.text[glyph.character] for glyph in piece.glyphs) for piece in pieces] == held
        assert [(piece.index, piece.count) for piece in pieces] == [(index, len(held)) for index in range(len(held))]
    second = glyphs.split(layout, "words")[1]
    assert second.bounds == pytest.approx((15.0, layout.lines[0].top, 12.0, layout.lines[0].bottom))
    assert [where.transform.coefficients for where in second.placed()] == [
        pytest.approx(layout.rest(glyph).transform.coefficients) for glyph in second.glyphs]


def test_a_layout_is_split_once_and_only_by_what_it_has(instrument):
    layout = text.layout("ab", font_size=10, font_family=instrument)
    assert glyphs.split(layout, "words") is glyphs.split(layout, "words")
    with pytest.raises(ValueError, match="'letters' is not what a text splits by: use characters, words or lines"):
        glyphs.split(layout, "letters")


def test_a_word_broken_over_two_lines_is_a_piece_in_each(instrument):
    layout = text.layout("aaaa\u00adbbbb", font_size=10, width=35, font_family=instrument)
    assert len(layout.lines) == 2
    assert [piece.glyphs[0].line for piece in glyphs.split(layout, "words")] == [0, 1]


def test_a_piece_knows_its_word_and_its_place_in_it(instrument):
    layout = text.layout(" ab cde\nx\u0301y", font_size=10, font_family=instrument)
    assert [(piece.word, piece.index_in_word) for piece in glyphs.split(layout)] == [
        (0, 0), (0, 1), (1, 0), (1, 1), (1, 2), (2, 0), (2, 1)]
    words = glyphs.split(text.layout("ab cde f", font_size=10, font_family=instrument), "words")
    assert [(piece.word, piece.index_in_word) for piece in words] == [(0, 0), (1, 0), (2, 0)]
    # A word broken over two lines is one word still, and its letters go on being counted.
    broken = text.layout("aaaa\u00adbbbb", font_size=10, width=35, font_family=instrument)
    letters = glyphs.split(broken)
    assert {piece.word for piece in letters} == {0}
    assert [piece.index_in_word for piece in letters] == list(range(len(letters)))


def test_a_letter_and_its_mark_are_one_piece(instrument):
    layout = text.layout("x\u0301y", font_size=10, font_family=instrument)
    assert [piece.glyphs[0].cluster for piece in glyphs.split(layout)] == [0, 1]


def test_a_column_of_vertical_text_boxes_its_pieces_down_the_column(instrument):
    layout = text.layout("ab", font_size=10, height=40, font_family=instrument, writing_mode="vertical-rl")
    first, second = glyphs.split(layout)
    assert first.bounds.height == pytest.approx(6.0) and second.bounds.y == pytest.approx(first.bounds.y + 6.0)
    assert (first.bounds.x, first.bounds.width) == pytest.approx((layout.lines[0].left, layout.lines[0].width))


def test_the_box_of_a_character_upright_in_a_column_holds_its_outline():
    def boxed(content, **style) -> list:
        layout = text.layout(content, font_size=20, font_family="Sigil Instrument Han Sans, Sigil Instrument Sans",
                             writing_mode="vertical-rl", **style)
        pieces = glyphs.split(layout)
        for piece in pieces:
            for glyph in piece.glyphs:
                _, top, _, height = layout.outline(glyph).bounds()
                foot = piece.bounds.y + piece.bounds.height
                assert piece.bounds.y <= glyph.y + top and glyph.y + top + height <= foot, content
        return [(round(piece.bounds.y, 3), round(piece.bounds.height, 3)) for piece in pieces]

    # Upright characters are a whole size each, and the letters on their side between them as long as they are; the
    # room between the two is of the one before it.
    assert boxed("中aあ") == [(0, 22.5), (22.5, 14.5), (37, 20)]
    assert boxed("中aあ", text_autospace="no-autospace") == [(0, 20), (20, 12), (32, 20)]
    assert boxed("中あ", letter_spacing=4) == [(0, 24), (24, 24)]
    assert boxed("中あ中", height=50, text_indent=5) == [(5, 20), (25, 20), (0, 20)]
    # A number set across the column is one character of it, and room kept in the column is in no box.
    assert boxed("中12あ", text_combine_upright="digits 2") == [(0, 20), (20, 20), (40, 20)]
    assert boxed("中\ufffcあ", inline_boxes=[text.InlineBox(5, 30)]) == [(0, 20), (50, 20)]


def test_a_piece_moves_about_its_own_centre_as_css_orders_its_transforms(instrument):
    piece = glyphs.split(text.layout("ab cd", font_size=10, font_family=instrument), "words")[1]
    middle, glyph = piece.bounds.center, piece.glyphs[0]
    turned = piece.placed(Move((3, 4), rotate=math.pi / 2, scale=(2, 1)))[0].transform
    # Scaled along x first, then turned a quarter clockwise, then carried.
    across, down = glyph.x - middle.x, glyph.y - middle.y
    assert turned.apply(0, 0) == pytest.approx((middle.x - down + 3, middle.y + across * 2 + 4))
    leaned = piece.placed(Move(skew=(math.pi / 4, 0)))[0].transform
    assert leaned.apply(0, 0) == pytest.approx((glyph.x + down, glyph.y))


def test_a_piece_moves_about_the_point_of_its_box_that_it_is_told(instrument):
    piece = glyphs.split(text.layout("ab cd", font_size=10, font_family=instrument), "words")[1]
    box, glyph = piece.bounds, piece.glyphs[0]
    baseline = piece.layout.lines[0].baseline

    def held(origin) -> tuple[float, float]:
        # Drawn at no size, a glyph is where the origin is.
        return piece.placed(Move(scale=0), transform_origin=origin)[0].transform.apply(0, 0)

    center = (box.center.x, box.center.y)
    for origin, point in {
        "center": center, "50% 50%": center, ("50%", "50%"): center, "left bottom": (box.x, box.y + box.height),
        "bottom left": (box.x, box.y + box.height), "right": (box.x + box.width, center[1]), "top": (center[0], box.y),
        "center top": (center[0], box.y), "top center": (center[0], box.y),
        "25% 3px": (box.x + box.width / 4, box.y + 3),
        (2, "100%"): (box.x + 2, box.y + box.height), "baseline": (center[0], baseline),
        "left baseline": (box.x, baseline), "baseline right": (box.x + box.width, baseline),
    }.items():
        assert held(origin) == pytest.approx(point), origin
    squashed = piece.placed(Move((0, 5), scale=(1.3, 0.5)), transform_origin="baseline")[0].transform
    assert squashed.apply(0, 0)[1] == pytest.approx(glyph.y + 5)
    for wrong in ("top bottom", "left right", "top 10px", "10px left", "middle", "1em 0", "", "0 0 0"):
        with pytest.raises((TypeError, ValueError), match="transform_origin"):
            held(wrong)


def test_the_baseline_of_a_column_is_a_place_across_it(instrument):
    piece = glyphs.split(text.layout("ab", font_size=10, height=40, font_family=instrument,
                                     writing_mode="vertical-rl"))[1]
    where = piece.placed(Move(scale=0), transform_origin="baseline")[0].transform.apply(0, 0)
    assert where == pytest.approx((piece.layout.lines[0].baseline, piece.bounds.center.y))


def test_the_box_of_every_piece_of_a_column_holds_its_letters(instrument):
    def pieces(content, **style):
        return glyphs.split(text.layout(content, font_size=10, writing_mode="vertical-rl",
                                        font_family=f"'Sigil Instrument Han Sans', '{instrument}'", **style))

    justified = dict(height=100, text_align="justify", text_align_last="justify", text_justify="inter-character")
    box = [text.InlineBox(5, 10)]
    for content, style in (("ab\u4e2d", dict(text_orientation="upright", letter_spacing=4)),
                           ("12\u4e2d", dict(text_combine_upright="digits 2", letter_spacing=4)),
                           ("abc", dict(text_orientation="upright", **justified)),
                           ("\u4e2d\ufffca\u4e2d", dict(inline_boxes=box, letter_spacing=4)),
                           ("\u4e2d\ufffca\u4e2d", dict(inline_boxes=box, **justified))):
        for piece in pieces(content, **style):
            for glyph in piece.glyphs:
                _, top, _, height = piece.layout.outline(glyph).bounds()
                foot = piece.bounds.y + piece.bounds.height
                assert piece.bounds.y <= glyph.y + top and glyph.y + top + height <= foot, (content, style)


def test_a_turn_or_a_lean_that_is_no_angle_is_refused_by_name():
    for name in ("rotate", "skew_x", "skew_y"):
        for wrong in (math.nan, math.inf, None, True, [1]):
            with pytest.raises((TypeError, ValueError), match=name):
                Move(**{name: wrong})
    with pytest.raises((TypeError, ValueError), match="skew"):
        Move(skew=(0, math.nan))


def test_two_moves_add_and_a_part_of_one_is_it_times_a_number():
    first = Move((1, 2), rotate=0.5, scale=2, skew=(0.1, 0), opacity=0.5)
    assert near(first + Move((10, 0), scale=(3, 1), opacity=0.5),
                Move((11, 2), rotate=0.5, scale=(6, 2), skew=(0.1, 0), opacity=0.25))
    assert near(first * 0.5, Move((0.5, 1), rotate=0.25, scale=1.5, skew=(0.05, 0), opacity=0.75))
    assert near(first * 0, Move()) and near(first * 1, first)


def test_a_move_leans_as_css_composes_its_shears(instrument):
    piece = glyphs.split(text.layout("a", font_size=10, font_family=instrument))[0]
    middle, glyph = piece.bounds.center, piece.glyphs[0]

    def about(shape: Transform) -> tuple:
        about = Transform.translate(middle.x, middle.y) @ shape @ Transform.translate(-middle.x, -middle.y)
        return pytest.approx((about @ Transform.translate(glyph.x, glyph.y)).coefficients)

    chain = Transform.skew(0.3, 0) @ Transform.skew(0, 0.2)
    turned = Transform.rotate(0.5) @ Transform.scale(2, 0.5)
    for move, shape in ((Move(skew=(0.3, 0.2)), Transform.skew(0.3, 0.2)), (Move(skew_x=0.3, skew_y=0.2), chain),
                        (Move(rotate=0.5, scale=(2, 0.5), skew_x=0.3, skew_y=0.2), turned @ chain),
                        (Move(skew=(0.1, 0.4), skew_x=0.3, skew_y=0.2), Transform.skew(0.1, 0.4) @ chain)):
        assert piece.placed(move)[0].transform.coefficients == about(shape), move
    leaning = Move(skew_x="90deg", skew_y=0.2)
    assert near(leaning * 0.5 + Move(skew_x=1), Move(skew_x=math.pi / 4 + 1, skew_y=0.1))
    assert 0 < abs(glyphs.jitter(1, 0.3, Move(skew_x=0.2)).skew_x) <= 0.2
    with pytest.raises(ValueError, match="'skew_x'"):
        Move(skew_x="much")


def test_an_angle_of_a_move_may_be_text_and_no_part_of_a_move_is_more_than_opaque():
    assert Move(rotate="90deg", skew=("0.25turn", 0.5)) == Move(rotate=math.pi / 2, skew=(math.pi / 2, 0.5))
    faded = Move(opacity=0.4)
    assert [(faded * amount).opacity for amount in (-1, 0, 0.5, 1, 9)] == pytest.approx([1, 1, 0.7, 0.4, 0])


def test_a_ligature_is_one_piece_until_ligatures_are_off(instrument):
    counts = [len(glyphs.split(text.layout("office", font_size=10, font_family=instrument,
                                           font_feature_settings=features)))
              for features in ("", '"liga" 0')]
    assert counts[0] < counts[1] == 6


def test_a_piece_is_drawn_as_the_pen_draws_its_glyphs_and_faded_as_one(instrument):
    layout = text.layout("ab", font_size=10, font_family=instrument)
    word, = glyphs.split(layout, "words")

    def drawn(draw) -> str:
        pen = Graphics(40, 20)
        pen.fill("#ff0000")
        draw(pen)
        return pen.finish().transcript()

    def apart(pen):
        with pen.layer(opacity=0.5):
            pen.glyphs(layout, word.placed(), 5, 3)

    assert drawn(lambda pen: word.draw(pen, 5, 3)) == drawn(lambda pen: pen.glyphs(layout, word.placed(), 5, 3))
    assert drawn(lambda pen: word.draw(pen, 5, 3, Move(opacity=0.5))) == drawn(apart)
    assert drawn(lambda pen: word.draw(pen, 5, 3, Move(scale=2), transform_origin="left top")) == drawn(
        lambda pen: pen.glyphs(layout, word.placed(Move(scale=2), transform_origin="left top"), 5, 3))
    assert drawn(lambda pen: word.draw(pen, 5, 3, Move(opacity=0))) == drawn(lambda pen: None)


def painted(draw, width: int = 80, height: int = 50) -> np.ndarray:
    """The pixels of what ``draw`` draws with a pen that fills in red, a row of four for each."""
    pen = Graphics(width, height)
    pen.fill("#ff0000")
    draw(pen)
    return np.frombuffer(render_cpu(pen.finish(), width, height).rgba8(), np.uint8).reshape(-1, 4).astype(int)


def alike(one: np.ndarray, other: np.ndarray, most: int = 2) -> bool:
    return one[:, 3].max() > 200 and np.abs(one - other).max() <= most


def test_a_piece_is_outlined_as_the_pen_outlines_a_path_and_the_outline_moves_with_it(instrument):
    layout = text.layout("ab", font_size=30, font_family=instrument)
    word, = glyphs.split(layout, "words")
    move = Move((4, 2), rotate=0.2, scale=(1.4, 0.8))
    paint = Gradient.linear(0, 0, 60, 0, [("blue", 0), ("lime", 1)])

    def by_hand(pen, widths) -> None:
        middle = word.bounds.center
        shape = Transform.translate(middle.x + 4, middle.y + 2) @ Transform.rotate(0.2) @ Transform.scale(1.4, 0.8)
        pen.apply(Transform.translate(9, 5) @ shape @ Transform.translate(-middle.x, -middle.y))
        pen.no_fill()
        for colored, width in widths:
            pen.stroke(colored)
            pen.stroke_width(width)
            pen.path(layout.outline())

    def outlined(stroke, **options):
        def draw(pen) -> None:
            pen.stroke_linejoin("round")
            word.draw(pen, 9, 5, move, fill="transparent", stroke=stroke, **options)
        return painted(draw)

    def expected(*widths):
        def draw(pen) -> None:
            pen.stroke_linejoin("round")
            by_hand(pen, widths)
        return painted(draw)

    assert alike(outlined(("blue", 3)), expected(("blue", 3)))
    assert alike(outlined([("white", 2), ("blue", 5)]), expected(("blue", 5), ("white", 2)))
    # A gradient runs through the outline from the pen's origin, as it runs through the fill.
    colors = outlined((paint, 3))
    ground = painted(lambda pen: (pen.no_stroke(), pen.fill(paint), pen.rect(0, 0, 80, 50)))
    solid_ink = colors[:, 3] == 255
    assert solid_ink.sum() > 50 and np.abs(colors - ground)[solid_ink].max() <= 2


def test_a_stroke_is_over_the_fill_or_by_its_paint_order_under_it(instrument):
    layout = text.layout("a", font_size=30, font_family=instrument)
    piece, = glyphs.split(layout)

    def drawn(**options) -> np.ndarray:
        return painted(lambda pen: piece.draw(pen, 9, 5, **options))

    def apart(*order) -> np.ndarray:
        def draw(pen) -> None:
            for options in order:
                piece.draw(pen, 9, 5, **options)
        return painted(draw)

    fill, stroke = {}, dict(fill="transparent", stroke=("blue", 4))
    assert alike(drawn(stroke=("blue", 4)), apart(fill, stroke))
    assert alike(drawn(stroke=("blue", 4), paint_order="fill"), apart(fill, stroke))
    under = drawn(stroke=("blue", 4), paint_order="stroke")
    assert alike(under, apart(stroke, fill)) and not alike(under, apart(fill, stroke))
    # Faded, the two fade as one, so the stroke does not show through the fill.
    faded = painted(lambda pen: piece.draw(pen, 9, 5, Move(opacity=0.5), stroke=("blue", 4), paint_order="stroke"))
    inside = drawn()[:, 3] == 255
    assert np.abs(faded[inside] - [255, 0, 0, 128]).max() <= 2
    with pytest.raises(ValueError, match="'under' is not what a piece paints first: use normal, fill or stroke"):
        drawn(paint_order="under")
    for wrong in ("blue", ("blue", 0), ("blue",), [("blue", 3), "red"], 4, (None, 2)):
        with pytest.raises(ValueError, match="'stroke' is a paint and a width above 0"):
            drawn(stroke=wrong)


def test_a_tint_multiplies_all_a_piece_is_painted_with(instrument):
    layout = text.layout("a", font_size=30, font_family=instrument)
    piece, = glyphs.split(layout)
    stops, tint = [("#fffbf3", 0), ("#80a0ff", 0.5), ("#d9c8ae80", 1)], "#ff7a59"
    move = Move((3, 1), rotate=0.3, scale=1.2)

    def drawn(**options) -> np.ndarray:
        def draw(pen) -> None:
            pen.translate(4, 2)
            piece.draw(pen, 5, 3, move, **options)
        return painted(draw)

    def down(shades) -> Gradient:
        return Gradient.linear(0, 0, 0, 40, shades)

    multiplied = [(color.with_alpha(color.blend(color.rgba(stop)[:3], tint, "multiply"), color.rgba(stop)[3]), offset)
                  for stop, offset in stops]
    assert alike(drawn(fill=down(stops), tint=tint), drawn(fill=down(multiplied)))
    assert alike(drawn(tint="#804020"), drawn(fill="#800000"))
    assert alike(drawn(tint=(1, 1, 1)), drawn())
    assert alike(drawn(fill="white", stroke=("#808080", 3), tint=(1, 0.5, 0)),
                 drawn(fill=(1, 0.5, 0), stroke=((0x80 / 255, 0x40 / 255, 0), 3)))
    with pytest.raises(ValueError, match="'tint' takes a colour's numbers from 0 to 1"):
        drawn(tint=(1, 1.07, 1.45))
    for wrong in ("nocolor", 3, (1, 0), {}):
        with pytest.raises((ValueError, TypeError), match="'tint' is a colour, not"):
            drawn(tint=wrong)
    with pytest.raises(ValueError, match="'tint' multiplies a colour, a gradient or an image, and not a composition"):
        drawn(fill=solid("red"), tint=tint)


def test_a_piece_is_painted_with_a_composition_as_the_pen_paints_with_one(instrument):
    piece, = glyphs.split(text.layout("a", font_size=30, font_family=instrument))
    ground, pen = solid("lime"), Graphics(80, 50)
    piece.draw(pen, 5, 3, fill=ground, stroke=(ground, 2))
    assert [shown[1] for shown in pen._shows] == [ground]


def test_glyphs_placed_by_hand_are_painted_with_a_composition_each_may_hold(instrument):
    layout, ground = text.layout("ab", font_size=30, font_family=instrument), solid("lime")
    placed = [layout.rest(glyph)._replace(fill=ground) for glyph in layout.glyphs]
    pen = Graphics(80, 50)
    pen.glyphs(layout, placed, 5, 3)
    assert [shown[1] for shown in pen._shows] == [ground]


def test_a_piece_enters_from_its_start_in_its_turn_and_comes_to_rest():
    start = Move((0, 40), scale=0.5)
    options = dict(each=0.1, duration=1, easing="linear", fade=0.5)
    assert glyphs.enter(2, 0.19, start, **options).opacity == 0
    assert near(glyphs.enter(2, 0.45, start, **options), Move((0, 30), scale=0.625, opacity=0.5))
    assert near(glyphs.enter(2, 0.95, start, **options), Move((0, 10), scale=0.875))
    assert glyphs.enter(2, 1.21, start, **options) == Move()
    assert [glyphs.enter(index, 0.1, each=0.1, duration=0).opacity for index in range(3)] == [1, 1, 0]
    assert near(glyphs.enter(1, 0, start, fade=0), start)


def test_a_wave_runs_along_the_pieces():
    reach = Move((0, 8), rotate=0.2)
    assert near(glyphs.wave(0, 0.25, reach), reach) and near(glyphs.wave(0, 0.75, reach), reach * -1)
    assert near(glyphs.wave(3, 0.55, reach, each=0.1), reach)
    assert near(glyphs.wave(0, 1, reach, period="4s"), reach)


def test_pieces_enter_and_wave_from_the_origin_a_stagger_takes():
    def turns(move, **origin) -> list[int]:
        return [next(turn for turn in range(5) if near(move(index, 0.3, **origin), move(turn, 0.3)))
                for index in range(5)]

    for move in (glyphs.enter, glyphs.wave):
        assert turns(move, count=5, origin="last") == [4, 3, 2, 1, 0]
        assert turns(move, count=5, origin="center") == [2, 1, 0, 1, 2]
        assert turns(move, count=5, origin="edges") == [0, 1, 2, 1, 0]
        assert turns(move, origin=1) == [1, 0, 1, 2, 3]
        with pytest.raises(TypeError, match="takes the 'count' of the items"):
            move(0, 0, origin="center")


def test_pieces_enter_and_wave_over_a_total_and_on_cues():
    for move in (glyphs.enter, glyphs.wave):
        for origin, longest in (("first", 4), ("center", 2)):
            for index in range(5):
                assert near(move(index, 0.3, count=5, origin=origin, total=0.4),
                            move(index, 0.3, count=5, origin=origin, each=0.4 / longest))
        assert near(move(2, 0.95, each=[0, "430ms", 0.9]), move(0, 0.05))
        with pytest.raises(ValueError, match="not both"):
            move(1, 0.1, each=0.1, total=1, count=3)
        with pytest.raises(TypeError, match="takes the 'count' of the items"):
            move(1, 0.1, total=1)
    # The pieces of a text of any length have all set out by the total, and arrived a duration later.
    assert glyphs.enter(99, 1.09, count=100, total=1.1).opacity == 0
    assert glyphs.enter(99, 1.56, count=100, total=1.1) == Move()
    assert glyphs.scramble("ab cd", 0.75, total=0.3, duration=0.5, characters="#") == "ab c#"
    assert glyphs.scramble("abc", 0.75, each=[0, 1, 0.2], duration=0.5, characters="#") == "a#c"


def test_a_jitter_stays_in_reach_is_each_pieces_own_and_answers_the_same_again():
    reach = Move((3, 0), rotate=0.1, scale=1.2, opacity=0.4)
    moves = [glyphs.jitter(index, step / 7, reach) for index in range(20) for step in range(20)]
    assert moves == [glyphs.jitter(index, step / 7, reach) for index in range(20) for step in range(20)]
    assert len({move.translate for move in moves}) > 390
    for move in moves:
        assert abs(move.translate[0]) <= 3 and move.translate[1] == 0 and abs(move.rotate) <= 0.1
        assert 0.8 <= move.scale <= 1.2 and 0.4 <= move.opacity <= 1
    assert glyphs.jitter(1, 0, reach, seed="other") != glyphs.jitter(1, 0, reach)


def test_scrambled_text_keeps_its_length_and_its_spaces_and_settles_from_the_first_letter():
    options = dict(each=0.1, duration=1, characters="#%")
    churning = [glyphs.scramble("ab cd", turn / 20, **options) for turn in range(20)]
    assert all(len(shown) == 5 and shown[2] == " " and set(shown) <= set("#% ") for shown in churning)
    assert len(set(churning)) > 5
    settling = glyphs.scramble("ab cd", 1.15, **options)
    assert settling[:3] == "ab " and set(settling[3:]) <= set("#%")
    assert glyphs.scramble("ab cd", 1.31, **options) == "ab cd"


def test_a_scrambled_letter_waits_for_its_turn_and_settles_within_the_share_it_is_told():
    options = dict(each=0.1, duration=1, characters="#%", waiting="_")
    assert glyphs.scramble("ab cd", -0.01, **options) == "__ __"
    begun = glyphs.scramble("ab cd", 0.15, **options)
    assert set(begun[:2]) <= set("#%") and begun[2:] == " __"
    # A letter waits for its turn even where it is then settled at once.
    assert glyphs.scramble("ab cd", 0.15, settle=0, **options) == "ab __"
    assert glyphs.scramble("ab cd", 0.55, settle=0.5, **options)[:1] == "a"
    assert set(glyphs.scramble("ab cd", 0.45, settle=0.5, **options)) <= set("#% ")
    with pytest.raises(ValueError, match="'waiting' is the one character a letter is until its turn, not ''"):
        glyphs.scramble("ab", 0, waiting="")


def test_scrambled_letters_settle_by_chance_between_two_shares_and_the_same_way_again():
    word = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

    def settled(time, seed=0) -> str:
        shown = glyphs.scramble(word, time, each=0, duration=1, characters="#", settle=(0.35, 0.95), seed=seed)
        return "".join(letter for letter in shown if letter != "#")

    assert settled(0.34) == "" and settled(0.96) == word
    half = settled(0.65)
    assert 5 < len(half) < 21 and half != word[:len(half)]
    assert settled(0.65) == half != settled(0.65, seed="other")
    assert set(half) <= set(settled(0.8))


def test_scrambled_text_settles_from_the_origin_a_stagger_takes():
    def shown(time, origin) -> str:
        return glyphs.scramble("ab cde", time, each=0.1, duration=1, characters="#", origin=origin)

    assert shown(1.05, "last") == "## ##e"
    assert shown(1.15, "center") == "#b cd#"
    assert shown(1.05, "edges") == "a# ##e"


def test_a_share_a_letter_settles_in_is_from_nought_to_one():
    for wrong in (-1, 3, (0.2, 1.5), (0.1, 0.2, 0.3), []):
        with pytest.raises(ValueError, match="'settle'"):
            glyphs.scramble("ab", 0.1, settle=wrong)


def test_pieces_take_no_less_than_no_time():
    calls = {"enter": lambda **given: glyphs.enter(1, 0.1, **given),
             "wave": lambda **given: glyphs.wave(1, 0.1, **given),
             "scramble": lambda **given: glyphs.scramble("ab", 0.1, **given)}
    for name, call in calls.items():
        for option in ("each",) if name == "wave" else ("each", "duration"):
            for wrong in (-0.1, "-100ms", math.inf):
                with pytest.raises(ValueError, match=f"'{option}' takes"):
                    call(**{option: wrong})
            call(**{option: 0})
    for wrong in (-0.1, 2, math.nan):
        with pytest.raises(ValueError, match="'fade' takes"):
            glyphs.enter(1, 0.1, fade=wrong)


def test_a_piece_past_the_count_has_no_turn():
    for move in (glyphs.enter, glyphs.wave):
        with pytest.raises(ValueError, match="'index' is from 0 to 2"):
            move(3, 0.1, count=3, origin="last")


def test_a_letter_is_drawn_elsewhere_on_an_axis_with_its_outline_in_the_place_it_was_set_in():
    # The grade of this face thickens a letter whose advance stays.
    layout = text.layout("HHH", font_family="Sigil Instrument Variable", font_size=100)
    pieces = glyphs.split(layout)

    def drawn(settings, **given):
        graphics = Graphics(layout.width, layout.height)
        for piece in pieces:
            piece.draw(graphics, fill="white", **(dict(font_variation_settings=settings, **given) if piece.index == 1 else {}))
        ink = np.frombuffer(bytes(render_cpu(graphics.finish(), int(layout.width), int(layout.height)).rgba8()), np.uint8)
        return ink.reshape(int(layout.height), int(layout.width), 4)[..., 3].astype(int).sum(axis=0)

    plain, thick = drawn(None), drawn('"GRAD" 150')
    # From where the letter stands to the ink of the next, whose white the thicker one reaches into.
    middle = slice(60, 130)
    assert thick[middle].sum() > plain[middle].sum()
    assert np.array_equal(np.delete(thick, middle), np.delete(plain, middle))
    # Faded, tinted or outlined it is the same letter, and what it is not told stays where the text has it.
    assert np.array_equal(drawn("normal"), plain) and np.array_equal(drawn('"NONE" 3'), plain)
    assert drawn('"GRAD" 150', tint=(1.0, 1.0, 1.0))[middle].sum() > plain[middle].sum()
    outlines = [layout.outline(layout.glyphs[1], font_variation_settings=settings).bounds() for settings in (None, '"GRAD" 150')]
    assert outlines[1][2] - outlines[1][0] > outlines[0][2] - outlines[0][0]
    lined = [drawn(settings, stroke=("white", 4)) for settings in (None, '"GRAD" 150')]
    assert lined[1][middle].sum() > lined[0][middle].sum()
    with pytest.raises(ValueError, match="'heavy' is not a list of variation settings as CSS writes them"):
        drawn("heavy")
    with pytest.raises(ValueError, match="'font_variation_settings' is where one glyph is drawn on the axes of its face"):
        layout.outline(font_variation_settings='"GRAD" 150')
