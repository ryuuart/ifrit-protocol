import math

import pytest

from sigil import Gradient, Graphics, Path, Transform, render_cpu


def test_a_graphics_records_what_it_is_told_and_draws_nothing():
    pen = Graphics(200, 100)
    pen.clear("#102030")
    pen.no_stroke()
    pen.fill("#ff0000")
    pen.rect(10, 20, 30, 40)
    pen.stroke("#00ff00")
    pen.stroke_weight(3)
    pen.no_fill()
    pen.circle(100, 50, 20)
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
    assert picture.ink_bounds() == (10, 20, 40, 60)
    picture.append(picture.copy(), [1, 0, 0, 1, 100, 0])
    assert picture.ink_bounds() == (10, 20, 140, 60)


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
        return (state.fill, state.stroke, state.weight, state.cap, state.join, state.miter_limit, state.dash,
                state.dash_offset, state.transform, dict(state.type), state.align, state.even_odd)

    def change_everything(pen):
        pen.fill("#ffffff")
        pen.no_stroke()
        pen.stroke_weight(5)
        pen.stroke_cap("round")
        pen.stroke_join("bevel")
        pen.dash([2, 1], 1)
        pen.fill_rule("evenodd")
        pen.text_align("center", "top")
        pen.text_font("Mono", 30)
        pen.text_size(40)
        pen.text_style(weight=None, italic=True)
        pen.rotate(1)

    pen = Graphics(100, 100)
    pen.fill("#123456")
    pen.stroke_join("round", 2.0)
    pen.text_font("Inter", 12)
    pen.text_style(weight=700)
    pen.translate(3, 4)
    before = settings(pen)

    pen.push()
    change_everything(pen)
    pen.pop()
    assert settings(pen) == before
    with pen.state():
        change_everything(pen)
        with pen.state():
            pen.text_size(8)
        assert pen._state.type["size"] == 40
    assert settings(pen) == before


def test_a_layer_cuts_out_of_what_is_beneath_it_or_keeps_only_what_it_covers():
    def drawn(blend):
        graphics = Graphics(40, 40)
        graphics.no_stroke()
        with graphics.layer():
            graphics.fill("#ff0000")
            graphics.rect(0, 0, 30, 30)
            with graphics.layer(blend=blend):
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

    with pytest.raises(ValueError, match="'erase' is not a blend: use a CSS mix-blend-mode name, a canvas "
                                         "compositing name such as 'destination-out', or 'add'"):
        with Graphics(4, 4).layer(blend="erase"):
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


def test_shapes_cover_what_they_say():
    pen = Graphics(100, 100)
    pen.no_stroke()
    pen.fill("#ffffff")
    pen.arc(50, 50, 80, 80, 0, math.pi / 2, "pie")
    pen.begin_shape()
    pen.vertex(0, 0)
    pen.vertex(20, 0)
    pen.vertex(0, 20)
    pen.end_shape(close=True)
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
        pen.dash(pattern)
        with pytest.raises(ValueError, match=problem):
            pen.rect(5, 5, 50, 30)


def test_text_is_placed_by_its_alignment(instrument):
    def left_edge(horizontal, vertical="baseline"):
        pen = Graphics(200, 100)
        pen.text_font(instrument)
        pen.text_size(10)
        pen.text_align(horizontal, vertical)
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


def test_a_layout_already_set_is_drawn_as_it_was_set(instrument):
    def drawn(content, **options):
        pen = Graphics(200, 100)
        pen.text_font(instrument)
        pen.text_size(10)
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
    pen.fill(Gradient.linear(0, 0, 100, 0, [(0, "#000000"), (1, "#ffffff")]))
    pen.apply(Transform.scale(2))
    pen.path(Path.rect(0, 0, 50, 50))
    image = render_cpu(pen.finish(), 100, 100)
    assert image.pixel(2, 50)[0] < 16 and image.pixel(97, 50)[0] > 120
