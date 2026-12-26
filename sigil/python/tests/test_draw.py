import math

import numpy
import pytest

import sigil
from sigil import Gradient, Graphics, Image, Path, Transform, glyphs, render_cpu, text
from sigil.painter import Painter, sources


def test_a_graphics_records_what_it_is_told_and_draws_nothing():
    pen = Graphics(200, 100)
    pen.clear("#102030")
    pen.no_stroke()
    pen.fill("#ff0000")
    pen.rect(10, 20, 30, 40)
    pen.stroke("#00ff00")
    pen.stroke_width(3)
    pen.no_fill()
    pen.circle(100, 50, 10)
    assert pen.finish().transcript().splitlines() == [
        "fill rect (0, 0, 200, 100) #102030",
        "fill rect (10, 20, 40, 60) #ff0000",
        "stroke path of 6 in (90, 40, 110, 60) #00ff00 width 3",
    ]


def test_a_picture_answers_where_it_can_leave_ink_as_it_is_added_to():
    assert Graphics(200, 100).finish().ink_bounds() is None
    pen = Graphics(200, 100)
    pen.no_stroke()
    pen.fill("#ff0000")
    pen.rect(10, 20, 30, 40)
    picture = pen.finish()
    assert picture.ink_bounds() == (10, 20, 30, 40)
    picture.append(picture.copy(), [1, 0, 0, 1, 100, 0])
    assert picture.ink_bounds() == (10, 20, 130, 40)
    # A layer kept only where it covers what is beneath it wipes the rest, however far that goes.
    with pen.layer(blend_mode="source-in"):
        pen.rect(10, 20, 30, 40)
    assert pen.finish().ink_bounds()[2:] == (math.inf, math.inf)


def test_clear_wipes_the_surface_and_its_placement_but_not_its_paint():
    graphics = Graphics(20, 10)
    graphics.no_stroke()
    graphics.fill("#ff0000")
    graphics.translate(5, 0)
    graphics.rect(0, 0, 2, 2)
    graphics.clear()
    graphics.rect(0, 0, 2, 2)
    assert graphics.finish().transcript().splitlines() == ["fill rect (0, 0, 2, 2) #ff0000"]
    graphics.translate(5, 0)
    graphics.clear("#0000ff")
    assert graphics.finish().transcript().splitlines() == ["fill rect (0, 0, 20, 10) #0000ff"]
    assert not hasattr(graphics, "background") and not hasattr(graphics, "time")
    with pytest.raises(RuntimeError, match="clear\\(\\) inside a layer"):
        with graphics.layer(opacity=0.5):
            graphics.clear()


def test_a_surface_is_cleared_to_a_composition_as_it_is_filled_with_one():
    cleared, filled = Graphics(20, 10), Graphics(20, 10)
    shown = Graphics(20, 10)
    cleared.clear(shown)
    filled.no_stroke()
    filled.fill(shown)
    filled.rect(0, 0, 20, 10)
    for graphics in (cleared, filled):
        [name] = graphics.finish().surfaces()
        graphics.picture.rename_surfaces({name: "shown"})
    assert cleared.picture.transcript() == filled.picture.transcript()


def test_push_and_pop_restore_paint_type_and_placement():
    pen = Graphics(100, 100)
    pen.no_stroke()
    pen.fill("#111111")
    with pen.state():
        pen.fill("#eeeeee")
        pen.translate(50, 0)
        pen.rotate(math.pi / 2)
        pen.square(0, 0, 10)
    pen.square(0, 0, 10)
    first, second = pen.finish().transcript().splitlines()
    assert first == "fill rect (0, 0, 10, 10) #eeeeee under [0 1 -1 0 50 0]"
    assert second == "fill rect (0, 0, 10, 10) #111111"
    with pytest.raises(RuntimeError, match="pop\\(\\) without a push"):
        pen.pop()


def test_a_save_and_restore_puts_back_every_setting_exactly_the_type_among_them():
    def settings(pen):
        state = pen._state
        return (state.fill, state.stroke, state.weight, state.casing, state.cap, state.join, state.miter_limit, state.dash,
                state.dash_offset, state.transform, dict(state.type), state.align, state.even_odd)

    def change_everything(pen):
        pen.fill("#ffffff")
        pen.no_stroke()
        pen.stroke_width(5)
        pen.stroke_linecap("round")
        pen.stroke_linejoin("bevel")
        pen.stroke_dasharray([2, 1], 1)
        pen.fill_rule("evenodd")
        pen.text_align("center", "top")
        pen.text_style("Mono", 40, font_weight=None, font_style="italic")
        pen.rotate(1)

    pen = Graphics(100, 100)
    pen.fill("#123456")
    pen.stroke([("#00ff00", 3), ("#ff0000", 9)])
    pen.stroke_linejoin("round", 2.0)
    pen.text_style("Inter", 12, font_weight=700)
    pen.translate(3, 4)
    before = settings(pen)

    pen.push()
    change_everything(pen)
    pen.pop()
    assert settings(pen) == before
    with pen.state():
        change_everything(pen)
        with pen.state():
            pen.text_style(font_size=8)
        assert pen._state.type["font_size"] == 40
    assert settings(pen) == before


def test_a_layers_shadow_is_offset_across_and_down_and_its_blur_is_twice_the_deviation_it_is_blurred_by():
    def drawn(x, y, **options):
        graphics = Graphics(120, 60)
        graphics.no_stroke()
        with graphics.layer(**options):
            graphics.fill("#0000ff")
            graphics.rect(x, y, 16, 16)
        return render_cpu(graphics.finish(), 120, 60)

    cast, blurred = drawn(10, 10, shadow=(60, 10, 8, "#0000ff")), drawn(70, 20, blur=4)
    assert [[cast.pixel(x, y) for x in range(50, 120)] for y in range(60)] == [
        [blurred.pixel(x, y) for x in range(50, 120)] for y in range(60)]
    assert 0 < cast.pixel(66, 28)[3] < 255 and cast.pixel(12, 12) == (0, 0, 255, 255)
    with pytest.raises(ValueError, match="'shadow' of a layer is a blur of 0 or more, not -8"):
        drawn(10, 10, shadow=(60, 10, -8, "#0000ff"))


def test_a_layer_cuts_out_of_what_is_beneath_it_or_keeps_only_what_it_covers():
    def drawn(blend):
        graphics = Graphics(40, 40)
        graphics.no_stroke()
        with graphics.layer():
            graphics.fill("#ff0000")
            graphics.rect(0, 0, 30, 30)
            with graphics.layer(blend_mode=blend):
                graphics.fill("#0000ff")
                graphics.rect(20, 20, 20, 20)
        image = render_cpu(graphics.finish(), 40, 40)
        # Where only the red is, where both are, and where only the blue is.
        return [image.pixel(*point) for point in ((10, 10), (25, 25), (35, 35))]

    red, blue, clear = (255, 0, 0, 255), (0, 0, 255, 255), (0, 0, 0, 0)
    assert drawn("normal") == [red, blue, blue]
    assert drawn("destination-out") == [red, clear, clear]
    assert drawn("destination-in") == [clear, red, clear]
    assert drawn("source-in") == [clear, blue, clear]
    assert drawn("source-out") == [clear, clear, blue]
    assert drawn("source-atop") == [red, blue, clear]
    assert drawn("destination-over") == [red, red, blue]
    assert drawn("destination-atop") == [clear, red, blue]
    assert drawn("xor") == [red, clear, blue]

    with pytest.raises(ValueError, match="'erase' is not a blend: use a CSS mix-blend-mode name, or a canvas "
                                         "compositing name such as 'destination-out'"):
        with Graphics(4, 4).layer(blend_mode="erase"):
            pass


def test_a_layer_is_clipped_by_the_fill_rule_it_is_given_whatever_the_pen_fills_by():
    ring = Path.rect(0, 0, 30, 30)
    ring.extend(Path.rect(10, 10, 10, 10))

    def middle(pen_rule, **options):
        graphics = Graphics(30, 30)
        graphics.no_stroke()
        graphics.fill("#ff0000")
        graphics.fill_rule(pen_rule)
        with graphics.layer(clip=ring, **options):
            graphics.rect(0, 0, 30, 30)
        image = render_cpu(graphics.finish(), 30, 30)
        assert image.pixel(5, 5) == (255, 0, 0, 255)
        return image.pixel(15, 15)

    for pen_rule in ("nonzero", "evenodd"):
        assert middle(pen_rule) == middle(pen_rule, fill_rule="nonzero") == (255, 0, 0, 255)
        assert middle(pen_rule, fill_rule="evenodd") == (0, 0, 0, 0)
    with pytest.raises(ValueError, match="'even-odd' is not a fill rule: use nonzero or evenodd"):
        with Graphics(4, 4).layer(clip=ring, fill_rule="even-odd"):
            pass


def test_a_layer_fades_a_group_as_one():
    pen = Graphics(40, 40)
    pen.no_stroke()
    pen.fill("#ffffff")
    with pen.layer(opacity=0.5):
        pen.rect(0, 0, 30, 30)
        pen.rect(10, 10, 30, 30)
    image = render_cpu(pen.finish(), 40, 40)
    # Where the two squares overlap the group is no more opaque than where
    # one square stands alone, which is what fading them one by one would not give.
    assert image.pixel(5, 5) == image.pixel(20, 20)
    assert image.pixel(5, 5)[3] == 128
    with pytest.raises(RuntimeError, match="still has a layer"):
        unfinished = Graphics(10, 10)
        unfinished.picture.push()
        unfinished._layers += 1
        unfinished.finish()


def test_a_circle_an_ellipse_and_an_arc_reach_their_radii_from_their_middle():
    for draw, bounds in ((lambda pen: pen.circle(50, 60, 10), (40, 50, 20, 20)),
                         (lambda pen: pen.ellipse(50, 60, 30), (20, 30, 60, 60)),
                         (lambda pen: pen.ellipse(50, 60, radius_x=30, radius_y=10), (20, 50, 60, 20)),
                         (lambda pen: pen.arc(50, 60, 30, 10, 0, math.tau), (20, 50, 60, 20)),
                         (lambda pen: pen.arc(50, 60, 30, 10, 0, math.pi), (20, 60, 60, 10))):
        pen = Graphics(100, 100)
        pen.no_stroke()
        draw(pen)
        assert pen.finish().ink_bounds() == pytest.approx(bounds, abs=0.02)


def test_shapes_cover_what_they_say():
    pen = Graphics(100, 100)
    pen.no_stroke()
    pen.fill("#ffffff")
    pen.arc(50, 50, 40, 40, 0, math.pi / 2, "pie")
    pen.begin_shape()
    pen.vertex(0, 0)
    pen.vertex(20, 0)
    pen.vertex(0, 20)
    pen.end_shape(closed=True)
    image = render_cpu(pen.finish(), 100, 100)
    covered = {name: image.pixel(*point)[3] for name, point in {
        "inside the quarter": (65, 65), "the opposite quarter": (35, 35),
        "inside the triangle": (5, 5), "beyond the triangle": (18, 18),
    }.items()}
    assert covered == {"inside the quarter": 255, "the opposite quarter": 0,
                       "inside the triangle": 255, "beyond the triangle": 0}


def test_a_rounded_rectangle_has_the_corners_it_is_given_scaled_down_together_where_two_do_not_fit_a_side():
    def covered(radius, points):
        pen = Graphics(60, 40)
        pen.no_stroke()
        pen.fill("#ffffff")
        pen.path(Path.rounded_rect(0, 0, 60, 40, radius))
        image = render_cpu(pen.finish(), 60, 40)
        return [image.pixel(*point)[3] > 128 for point in points]

    # Corners of thirty on a side forty high fit it, and are drawn at thirty.
    assert covered((30, 30, 0, 0), [(2, 9), (29, 0), (59, 39)]) == [False, True, True]
    # Corners of forty do not fit a side sixty wide, and all are scaled down by the same three quarters.
    assert Path.rounded_rect(0, 0, 60, 40, (40, 40, 0, 0)) == Path.rounded_rect(0, 0, 60, 40, (30, 30, 0, 0))
    assert Path.rounded_rect(0, 0, 60, 40, (80, 80, 80, 80)) == Path.rounded_rect(0, 0, 60, 40, 20)
    # A corner given across and down is a quarter of an ellipse.
    assert covered(((10, 30), 0, 0, 0), [(1, 5), (1, 20), (8, 1)]) == [False, True, True]
    with pytest.raises(TypeError, match="a corner radius is one number, or four"):
        Path.rounded_rect(0, 0, 60, 40, (1, 2, 3))

    # A radius however large, an infinite one too, is scaled down to fit: every corner so is a stadium's.
    stadium = [(1, 1), (10, 1), (30, 0), (59, 20), (58, 38), (50, 39)]
    for radius in (1e9, math.inf, (math.inf,) * 4, ((math.inf, math.inf),) * 4):
        assert covered(radius, stadium) == covered(20, stadium), radius
    pen = Graphics(60, 40)
    pen.no_stroke()
    pen.fill("#ffffff")
    pen.rect(0, 0, 60, 40, math.inf)
    assert [render_cpu(pen.finish(), 60, 40).pixel(*point)[3] > 128 for point in stadium] == covered(20, stadium)
    # One corner given no end takes all the room its two sides have, and the others none.
    assert Path.rounded_rect(0, 0, 60, 40, (math.inf, 10, 0, 0)).area() == pytest.approx(
        Path.rounded_rect(0, 0, 60, 40, (40, 0, 0, 0)).area(), abs=1e-6)
    # A radius that is no number is refused.
    for radius in (math.nan, (math.nan, 0, 0, 0), ((1, math.nan), 0, 0, 0)):
        with pytest.raises(ValueError, match="a corner radius is a number, not nan"):
            Path.rounded_rect(0, 0, 60, 40, radius)


def test_an_outline_no_rasteriser_can_draw_is_refused_where_it_is_written():
    for shape in (Path.circle, lambda x, y, radius: Path.ellipse(x, y, 5, radius)):
        with pytest.raises(ValueError, match="'radius(_y)?' is a finite number, not inf"):
            shape(0, 0, math.inf)
    pen = Graphics(60, 40)
    pen.stroke("#ffffff")
    for pattern, problem in (((4, -1), "holds -1: a dash or a gap is nought long or more"),
                             ((1e-6, 1e-6), "more than 1000000 dashes and gaps")):
        pen.stroke_dasharray(pattern)
        with pytest.raises(ValueError, match=problem):
            pen.rect(5, 5, 50, 30)


def test_a_text_style_keeps_what_it_is_not_given_and_takes_back_what_is_given_as_none():
    pen = Graphics(100, 100)
    pen.text_style("Mono", 30, font_weight=700)
    pen.text_style(font_size=12)
    assert pen._state.type == {"font_family": "Mono", "font_size": 12, "font_weight": 700}
    pen.text_style(font_family=None, font_weight=None)
    assert pen._state.type == {"font_size": 12}


def test_text_is_placed_by_its_alignment(instrument):
    def left_edge(text_align, text_baseline="alphabetic"):
        pen = Graphics(200, 100)
        pen.text_style(instrument, 10)
        pen.text_align(text_align, text_baseline)
        layout = pen.text("abcd", 100, 50)
        line = pen.finish().transcript().splitlines()[0]
        return layout.width, line.rsplit(" at ", 1)[1]

    # Four letters at 0.6 em of a 10 unit face are 24 units wide.
    assert left_edge("left")[0] == pytest.approx(24.0)
    places = {how: left_edge(*how)[1] for how in [("left",), ("center",), ("right",), ("left", "top")]}
    assert places[("left",)].startswith("(100,")
    assert places[("center",)].startswith("(88,")
    assert places[("right",)].startswith("(76,")
    assert places[("left", "top")] == "(100, 50)"
    # One line of a 10 unit face, by its top, its middle and its foot.
    top, middle, bottom = (float(left_edge("left", how)[1].split(", ")[1][:-1]) for how in ("top", "middle", "bottom"))
    assert middle == pytest.approx((top + bottom) / 2) and top > middle > bottom
    for wrong in ("center", "baseline", "hanging", "ideographic"):
        with pytest.raises(ValueError,
                           match=f"'{wrong}' is not a 'text_baseline': use alphabetic, top, middle or bottom"):
            Graphics(10, 10).text_align("left", wrong)
    with pytest.raises(ValueError, match="'justify' is not a 'text_align' of a pen: use left, center or right"):
        Graphics(10, 10).text_align("justify")


def test_a_layout_already_set_is_drawn_as_it_was_set(instrument):
    def drawn(content, **options):
        pen = Graphics(200, 100)
        pen.text_style(instrument, 10)
        pen.text_align("center", "top")
        pen.text(content(pen), 100, 50, **options)
        return pen.finish().transcript()

    once = drawn(lambda pen: pen.text_layout("abcd efgh", 30))
    assert once.count("glyphs ") == 2
    # The point is the left of the width the lines were set to, within
    # which they are centred: twenty-four wide in thirty.
    assert once.splitlines()[0].endswith("from (3, 8) #ffffff at (100, 50)")
    with pytest.raises(ValueError, match="a layout is already set"):
        drawn(lambda pen: pen.text_layout("abcd"), width=30)


def test_a_gradient_and_a_transform_reach_the_picture():
    pen = Graphics(100, 100)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 100, 0, [("#000000", 0), ("#ffffff", 1)]))
    pen.apply(Transform.scale(2))
    pen.path(Path.rect(0, 0, 50, 50))
    image = render_cpu(pen.finish(), 100, 100)
    assert image.pixel(2, 50)[0] < 16 and image.pixel(97, 50)[0] > 120


def cased(*strokes):
    pen = Graphics(100, 100)
    pen.no_fill()
    pen.stroke_linejoin("round")
    pen.stroke_linecap("round")
    pen.stroke(list(strokes) if len(strokes) > 1 else strokes[0][0])
    if len(strokes) == 1:
        pen.stroke_width(strokes[0][1])
    return pen


def test_a_list_of_strokes_is_laid_with_the_first_on_top_and_the_pens_join_and_cap():
    beneath, over = ("#000000", 20.0), ("#ff0000", 8.0)
    corner = Path.polygon([(20, 80), (50, 20), (80, 80)], False)
    whole = cased(over, beneath)
    whole.path(corner)
    apart = Graphics(100, 100)
    for stroke in (beneath, over):
        one = cased(stroke)
        one.path(corner)
        apart.draw(one)
    assert whole.finish().transcript() == apart.finish().transcript()
    assert render_cpu(whole.finish(), 100, 100) == render_cpu(apart.finish(), 100, 100)

    # Text with no fill is outlined with each, and a point is a dot of each.
    dotted = cased(over, beneath)
    dotted.point(50, 50)
    assert [render_cpu(dotted.finish(), 100, 100).pixel(x, 50) for x in (43, 50)] == [(0, 0, 0, 255), (255, 0, 0, 255)]
    lettered = cased(over, beneath)
    lettered.text("H", 20, 60, font_size=40)
    assert len(lettered.finish()) == 2

    # The first is the pen's own stroke, and one paint takes the place of them all.
    whole.stroke_width(2)
    assert whole._state.strokes() == (beneath, ("#ff0000", 2.0))
    whole.stroke("#00ff00")
    assert whole._state.strokes() == (("#00ff00", 2.0),)
    whole.stroke([over, beneath])
    whole.no_stroke()
    assert whole._state.strokes() == ()


def test_lines_and_marks_that_cross_are_joined_inside_one_casing():
    cross = [(10, 50, 90, 50), (50, 10, 50, 90)]
    for draw in (lambda pen, **colors: pen.lines(cross, **colors),
                 lambda pen, **colors: pen.instances(Path.line(-40, 0, 40, 0), [(50, 50), (50, 50)],
                                                     rotate=[0, math.pi / 2], **colors)):
        pen = cased(("#ff0000", 8), ("#000000", 20))
        draw(pen)
        image = render_cpu(pen.finish(), 100, 100)
        assert len(pen.finish()) == 2
        # Along the first line, over the second's casing on either side of the middle, it is red all the way.
        assert {image.pixel(x, 50) for x in range(12, 88)} == {(255, 0, 0, 255)}
        assert image.pixel(20, 42) == image.pixel(42, 20) == (0, 0, 0, 255)
        # A colour for each is that of the stroke on top.
        colored = cased(("#ff0000", 8), ("#000000", 20))
        draw(colored, stroke=["#0000ff", "#00ff00"])
        image = render_cpu(colored.finish(), 100, 100)
        assert (image.pixel(20, 50), image.pixel(50, 20), image.pixel(20, 42)) == (
            (0, 0, 255, 255), (0, 255, 0, 255), (0, 0, 0, 255))
    filled = cased(("#ff0000", 2), ("#000000", 6))
    filled.fill("#ffffff")
    filled.instances(Path.rect(-10, -10, 20, 20), [(30, 50), (60, 50)], fill=["#0000ff", "#00ff00"])
    image = render_cpu(filled.finish(), 100, 100)
    assert [image.pixel(x, 50)[:3] for x in (18, 30, 60)] == [(0, 0, 0), (0, 0, 255), (0, 255, 0)]


def test_letters_are_outlined_with_the_stroke_a_path_is(instrument):
    layout = text.layout("HT", font_size=30, font_family=instrument)

    def drawn(set_stroke, letters):
        graphics = Graphics(150, 120)
        graphics.no_fill()
        graphics.stroke("#ff0000")
        graphics.stroke_width(3)
        graphics.scale(3)
        set_stroke(graphics)
        if letters:
            graphics.text(layout, 3, 28)
        else:
            graphics.translate(3, 28 - layout.baseline)
            graphics.path(layout.outline())
        return render_cpu(graphics.finish(), 150, 120)

    def apart(one, other):
        report = sigil.compare_images(one, other)
        return max(report[part]["max"] for part in ("clear", "graze", "content"))

    strokes = {"miter": lambda pen: pen.stroke_linejoin("miter"),
               "miter held": lambda pen: pen.stroke_linejoin("miter", 1),
               "round": lambda pen: pen.stroke_linejoin("round"),
               "bevel": lambda pen: pen.stroke_linejoin("bevel"),
               "butt dashes": lambda pen: pen.stroke_dasharray([4, 5], 2),
               "round dashes": lambda pen: (pen.stroke_dasharray([4, 5], 2), pen.stroke_linecap("round")),
               "square dashes": lambda pen: (pen.stroke_dasharray([4, 5], 2), pen.stroke_linecap("square"))}
    letters = {name: drawn(set_stroke, True) for name, set_stroke in strokes.items()}
    for name, set_stroke in strokes.items():
        assert apart(drawn(set_stroke, False), letters[name]) <= 4, name
    assert apart(letters["miter"], letters["round"]) > 100 and apart(letters["miter"], letters["bevel"]) > 100
    assert apart(letters["butt dashes"], letters["square dashes"]) > 100
    assert apart(letters["round dashes"], letters["square dashes"]) > 100

    for wrong, refusal in ((lambda pen: pen.stroke_linecap("flat"), "'flat' is not a line cap"),
                           (lambda pen: pen.stroke_dasharray([-1, 2]), "a dash pattern holds -1"),
                           (lambda pen: pen.stroke_dasharray([1e-6, 1e-6]), "more than 1000000 dashes and gaps")):
        with pytest.raises(ValueError, match=refusal):
            drawn(wrong, True)


def test_a_list_that_is_not_of_strokes_is_refused_by_what_it_holds():
    pen = Graphics(10, 10)
    for given, error, words in (
        ([], ValueError, r"each \(paint, width\): an empty list draws nothing"),
        ([("red", 3), None], TypeError, r"each \(paint, width\), not None"),
        ([("red", 3, 4)], TypeError, r"each \(paint, width\), not \('red', 3, 4\)"),
        ([("red", -1)], ValueError, "the width a number above 0"),
        ([("red", "3")], ValueError, "the width a number above 0"),
        ([(None, 3)], ValueError, "the width a number above 0"),
        ([(object(), 3)], TypeError, "takes a colour, a Gradient"),
    ):
        with pytest.raises(error, match=words):
            pen.stroke(given)
    assert pen._state.strokes() == (("#000000", 1.0),)
    pen.stroke((0.5, 0.5, 0.5))
    assert pen._state.strokes() == (((0.5, 0.5, 0.5), 1.0),)


SPECTRUM = Gradient.linear(20, 0, 220, 60, [("#ff0000", 0), ("#00ff00", 0.5), ("#0000ff", 1)])


def lettered(paint, draw):
    """What a pen that is moved and turned draws in a paint, and a rectangle of the paint over all there is."""
    graphics, whole = Graphics(240, 120), Graphics(240, 120)
    for pen in (graphics, whole):
        pen.no_stroke()
        pen.fill(paint)
        pen.translate(5, -8)
        pen.rotate(0.1)
    whole.rect(-500, -500, 1000, 1000)
    draw(graphics)
    return graphics, whole


def in_the_paint_of(drawn, whole):
    """How many pixels ``drawn`` covers whole, each of which shows what ``whole`` shows there."""
    drawn, whole = (numpy.frombuffer(image.rgba8(), numpy.uint8).reshape(-1, 4).astype(int) for image in (drawn, whole))
    covered = drawn[:, 3] == 255
    assert numpy.abs(drawn - whole)[covered].max(initial=0) <= 2
    return covered.sum()


def moved_letters(pen, setting):
    for piece in glyphs.split(setting):
        piece.draw(pen, 20, 30, glyphs.Move((0, 4 * piece.index), 0.2 * piece.index, (1.2, 0.9)))


def own_paint(pen, setting):
    paint = pen._state.fill
    pen.fill("#ffffff")
    for piece in glyphs.split(setting):
        piece.draw(pen, 20, 30, fill=paint)
    pen.glyph(setting, setting.glyphs[0], 10, 80, Transform.rotate(0.3), fill=paint)


def outlined(pen, setting):
    pen.stroke(pen._state.fill)
    pen.stroke_width(5)
    pen.no_fill()
    pen.text(setting, 20, 90)


@pytest.mark.parametrize("draw", [
    lambda pen, setting: pen.text(setting, 20, 90),
    lambda pen, setting: pen.text("HMH", 120, 40, font_size=30, text_decoration="underline"),
    lambda pen, setting: pen.glyphs(setting, [setting.rest(glyph) for glyph in setting.glyphs], 20, 30),
    lambda pen, setting: pen.text_on_path(setting, Path.line(10, 60, 230, 90), 12),
    moved_letters, own_paint, outlined,
], ids=["text", "a line under it", "placed glyphs", "along a path", "moved letters", "a paint of their own", "outlined"])
@pytest.mark.parametrize("paint", [
    SPECTRUM, Image.from_rgba8(4, 1, bytes([255, 0, 0, 255, 0, 255, 0, 255, 0, 0, 255, 255, 255, 255, 0, 255])).pattern(),
], ids=["gradient", "pattern"])
def test_a_paint_is_laid_from_the_pens_origin_under_text_as_under_a_shape(instrument, paint, draw):
    setting = text.layout("HMMH", font_family=instrument, font_size=70, font_weight=700)
    drawn, whole = (render_cpu(each.finish(), 240, 120) for each in lettered(paint, lambda pen: draw(pen, setting)))
    assert in_the_paint_of(drawn, whole) > 100


def test_a_paint_runs_through_text_on_the_device_as_on_the_cpu(needs_device, instrument):
    setting = text.layout("HMMH", font_family=instrument, font_size=70, font_weight=700)
    shown = []
    for graphics in lettered(SPECTRUM, lambda pen: moved_letters(pen, setting)):
        painter = Painter()
        composed = painter.composition(graphics)
        shown.append(sigil.device().render(composed._native(), sources(painter.surfaces, 1.0), 240, 120).image())
    assert in_the_paint_of(*shown) > 100


def test_text_on_a_path_takes_every_word_the_layout_takes_for_it(monkeypatch):
    asked = []

    def on_path(self, path, start_offset=0.0, *, side="left"):
        asked.append((path, start_offset, side))
        return []

    monkeypatch.setattr(text.TextLayout, "on_path", on_path)
    pen, path = Graphics(100, 100), Path.line(0, 50, 100, 50)
    assert pen.text_on_path("ab", path, "50%", side="right") == []
    pen.text_on_path("ab", path)
    assert asked == [(path, "50%", "right"), (path, 0.0, "left")]
    with pytest.raises(TypeError, match="sideways"):
        pen.text_on_path("ab", path, sideways=True)
