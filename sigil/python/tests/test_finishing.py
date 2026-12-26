"""A sheet that is printed and finished: what each finish puts in the drawings its material wears, and where."""

import sys
from collections import Counter
from dataclasses import replace

import numpy
import pytest

import sigil
from sigil import Gradient, Graphics, Path, fills, filters, glyphs, kit
from sigil.compositor import shader, wanted
from sigil.elements import Shadow, Tree, box, canvas, image, paint, rule, span, text, var
from sigil.finishing import (
    BLIND_EMBOSS, BURNISHED_LEAF, CLAY, COTTON, DEBOSS, FILMED_FOIL, FOIL, INK, LAID, MATT_LEAF, METALLIC_INK, RAISED_FOIL,
    SMOOTH, VARNISH, Finish, Stock, sheet,
)
from sigil.painter import Painter, sources
from sigil.world import World, camera, directional_light, plane, scene

SIZE = 64
GOLD, GREY = "#ffd679", "#8a8a8a"
# The colour of a page that is finished. Its red is low, so where it is put down itself in the drawing of the metal it is no metal.
GILT = "#206040"
FLAT = Stock("#ffffff", tooth=0, fibres=0)
WHOLE = replace(FOIL, reach=None)  # driven to the bottom of any grain
SQUARE = Path.rect(16, 16, 32, 32)
WORN = ("color_texture", "metallic_texture", "roughness_texture", "normal_texture")


def worn(material, name):
    """The pixels of what a material wears for a property, in a frame of its own."""
    painter = Painter()
    composed = painter.composition(getattr(material, name).source)
    image = sigil.device().render(composed._native(), sources(painter.surfaces, 1.0), SIZE, SIZE, 1.0).image()
    return numpy.frombuffer(image.rgba8(), dtype=numpy.uint8).reshape(image.height, image.width, 4)[..., :3].astype(float)


def metal(*stamps, stock=FLAT, **said):
    """How much metal is at each place of a sheet, from 0 to 1."""
    return worn(sheet(*stamps, stock=stock, **said), "metallic_texture")[..., 0] / 255


def flat(page):
    """A page as it is shown, in its own colours."""
    painter = Painter()
    image = sigil.device().render(painter.composition(page)._native(), sources(painter.surfaces, 1.0), SIZE, SIZE, 1.0).image()
    return numpy.frombuffer(image.rgba8(), dtype=numpy.uint8).reshape(SIZE, SIZE, 4)[..., :3].astype(float)


def on_a_page(*children, stylesheet=(), **declared):
    page = Tree(SIZE, SIZE, stylesheet=list(stylesheet), **declared)
    page.render(list(children))
    return page


def test_a_finish_puts_metal_only_where_its_drawing_is(needs_device):
    title = Graphics(SIZE, SIZE)
    title.no_stroke()
    title.fill("#3060c0")
    title.path(SQUARE)
    inside = numpy.zeros((SIZE, SIZE), bool)
    inside[16:48, 16:48] = True
    for die, size in ((SQUARE, {"width": SIZE, "height": SIZE}), (title, {})):
        found = metal((die, WHOLE), **size)
        assert (found[inside] == 1).all() and (found[~inside] == 0).all()
        colors = worn(sheet((die, WHOLE), stock=FLAT, **size), "color_texture")
        assert (colors[32, 32] == (255, 214, 121)).all() and (colors[4, 4] == 255).all()


def test_foil_breaks_where_the_grain_is_lower_than_it_reaches(needs_device):
    grain = Graphics(SIZE, SIZE)  # three bands: a valley, the middle of the grain, and a peak
    grain.no_stroke()
    for left, shade in ((0, "black"), (22, "#808080"), (43, "white")):
        grain.fill(shade)
        grain.rect(left, 0, 22, SIZE)
    rough = Stock(tooth=1, grain=grain)

    def held(reach):
        return [round(share) for share in metal((Path.rect(0, 0, 64, 64), replace(FOIL, reach=reach)), stock=rough,
                                                width=SIZE, height=SIZE)[32, [10, 32, 54]]]

    assert held(0.1) == [0, 1, 1]
    assert held(0.6) == [1, 1, 1]
    assert held(None) == [1, 1, 1]
    bare = worn(sheet((Path.rect(0, 0, 64, 64), FOIL), stock=rough, width=SIZE, height=SIZE), "color_texture")[32, 10]
    assert abs(bare - 255 * numpy.array((0xf1, 0xea, 0xdc)) * (1 - 0.07 / 0.38) / 255).max() < 2  # the sheet, a little darker in a valley


def test_an_emboss_changes_no_colour_and_pushes_the_sheet_up(needs_device):
    bare = sheet(stock=COTTON, width=SIZE, height=SIZE)
    for pressed, toward in ((BLIND_EMBOSS, 1), (DEBOSS, -1)):
        made = sheet((SQUARE, pressed), stock=COTTON, width=SIZE, height=SIZE)
        for name in WORN[:3]:
            assert (worn(made, name) == worn(bare, name)).all(), name
        level = sheet((SQUARE, pressed), stock=FLAT, width=SIZE, height=SIZE)
        faces = worn(level, "normal_texture")
        assert toward * (faces[32, 47, 0] - faces[32, 16, 0]) > 60  # its left faces left, and its right faces right


def test_a_die_pushes_the_sheet_as_far_as_its_finish_says(needs_device):
    for height in (4, -4, 2):
        made = sheet((SQUARE, Finish(raised=height)), stock=FLAT, width=SIZE, height=SIZE)
        facing = worn(made, "normal_texture")[32, 6:28] / 127.5 - 1
        assert abs((-facing[:, 0] / facing[:, 2]).sum() - height) < 0.6  # from the sheet, up the shoulder and on to the face


def test_an_emboss_over_foil_is_foil_still(needs_device):
    size = {"stock": COTTON, "width": SIZE, "height": SIZE}
    assert (metal((SQUARE, FOIL), (SQUARE, BLIND_EMBOSS), **size) == metal((SQUARE, FOIL), **size)).all()


def test_what_sinks_in_leaves_the_heights_and_foil_on_a_panel_lies_at_the_height_of_it(needs_device):
    panel, small = Path.rect(8, 8, 48, 48), Path.rect(24, 24, 16, 16)
    size = {"stock": FLAT, "width": SIZE, "height": SIZE}
    pushed = worn(sheet((panel, BLIND_EMBOSS), **size), "normal_texture")
    inked = worn(sheet((panel, BLIND_EMBOSS), (small, INK), **size), "normal_texture")
    assert (inked == pushed).all()
    flat = Finish(GOLD, metallic=1, roughness=0.2, pressed=1)
    foiled = worn(sheet((panel, BLIND_EMBOSS), (small, flat), **size), "normal_texture")
    assert abs(foiled[32, 20:44] - 128)[..., :2].max() < 16


def test_ink_is_printed_over_foil_and_foil_over_ink_in_the_order_given(needs_device):
    small = Path.rect(24, 24, 16, 16)
    size = {"width": SIZE, "height": SIZE}
    assert metal((SQUARE, WHOLE), (small, INK), **size)[32, 32] == 0
    assert metal((small, INK), (SQUARE, WHOLE), **size)[32, 32] == 1
    varnished = metal((SQUARE, WHOLE), (small, VARNISH), **size)[32, 32]
    assert varnished > 0.85                                    # a clear film leaves metal what it was


def test_leaf_is_laid_in_squares_and_the_clay_is_seen_where_one_is_torn(needs_device):
    torn = replace(MATT_LEAF, leaf=20, seed=3)
    whole = Path.rect(0, 0, SIZE, SIZE)
    drawing = Graphics(SIZE, SIZE)
    drawing.clear("black")
    page = on_a_page(box(background=GILT, width=SIZE, height=SIZE))
    for stamp in ((whole, torn), (drawing, torn), (page, {GILT: torn})):
        found = metal(stamp, width=SIZE, height=SIZE)
        assert 0.6 < (found > 0.99).mean() < 0.999 and (found < 0.7).any()
    other = metal((whole, replace(torn, seed=4)), width=SIZE, height=SIZE)
    assert (other != metal((whole, torn), width=SIZE, height=SIZE)).any()


def test_varnish_is_a_gloss_and_a_film_and_a_rubbed_leaf_are_worn_only_where_there_are_some():
    size = {"width": SIZE, "height": SIZE}
    plain = sheet((SQUARE, FOIL), **size)
    assert plain.clearcoat_texture is None and plain.iridescence_thickness_texture is None and plain.anisotropy_texture is None
    assert sheet((SQUARE, VARNISH), **size).clearcoat_texture is not None
    assert sheet((SQUARE, FILMED_FOIL), **size).iridescence_thickness == 300
    assert sheet((SQUARE, BURNISHED_LEAF), **size).anisotropy_texture is not None


def test_every_finish_is_drawn_on_every_stock(needs_device):
    finishes = (INK, METALLIC_INK, FOIL, RAISED_FOIL, CLAY, MATT_LEAF, BURNISHED_LEAF, VARNISH, BLIND_EMBOSS, DEBOSS, FILMED_FOIL)

    def seen(stock, *stamps):
        world = World(SIZE, SIZE)
        made = sheet(*stamps, stock=stock, width=SIZE, height=SIZE)
        world.render(scene(plane(2, 2, material=made), directional_light((1, -1, -1), intensity=2000), camera(orthographic=2.0)))
        return world.image().rgba8()

    for stock in (SMOOTH, COTTON, LAID):
        pictures = [seen(stock), *(seen(stock, (SQUARE, finish)) for finish in finishes)]
        assert len(set(pictures)) == len(pictures)  # each is seen, and none looks as another does


# What tells each paper and each finish that is ready made from the others.


def faces(*stamps, stock=FLAT, name="normal_texture"):
    """How much a sheet leans to the right and up at each place, about 0."""
    return worn(sheet(*stamps, stock=stock, width=SIZE, height=SIZE), name)[..., :2] - 127.5


def test_each_paper_has_the_grain_it_is_named_for(needs_device):
    smooth, cotton, laid = (faces(stock=stock) for stock in (SMOOTH, COTTON, LAID))
    assert abs(cotton).mean() > 3 * abs(smooth).mean()
    # The wires lie side by side across a laid sheet, so what is one all the way down it is far more than chance leaves.
    assert laid[..., 0].mean(axis=0).std() > 3 * cotton[..., 0].mean(axis=0).std()
    felt = worn(sheet(stock=COTTON, width=SIZE, height=SIZE), "color_texture")
    bare = worn(sheet(stock=replace(COTTON, fibres=0), width=SIZE, height=SIZE), "color_texture")
    assert (felt != bare).any()
    whole = Path.rect(0, 0, SIZE, SIZE)
    held = [metal((whole, FOIL), stock=stock, width=SIZE, height=SIZE).mean() for stock in (SMOOTH, COTTON)]
    assert held[0] > 0.99 and held[1] < 0.95  # foil hardly breaks on the smooth one


def test_each_foil_and_ink_is_shaped_as_it_is_named(needs_device):
    def lean(finish):
        return faces((SQUARE, finish))

    assert abs(lean(RAISED_FOIL)[32, 12:20, 0]).max() > 1.5 * abs(lean(FOIL)[32, 12:20, 0]).max()  # it has a shoulder
    level = replace(FOIL, skin=None)
    assert (lean(FOIL) - lean(level))[20:44, 20:44, 0].std() > 0.5  # the carrier it was pulled off left its streaks
    bronze, pulled = (numpy.diff(lean(finish)[20:44, 20:44], axis=1).std() for finish in (METALLIC_INK, FOIL))
    assert bronze > 4 * pulled  # its flakes lie every way
    size = {"width": SIZE, "height": SIZE}
    assert 0 < metal((SQUARE, METALLIC_INK), **size)[32, 32] < 0.8  # and it is part varnish, and too rough to mirror
    assert worn(sheet((SQUARE, METALLIC_INK), stock=FLAT, **size), "roughness_texture")[32, 32, 0] > 0.5 * 255


def test_a_film_thickens_across_what_it_covers_and_rubbed_leaf_is_drawn_out(needs_device):
    size = {"stock": FLAT, "width": SIZE, "height": SIZE}
    film = worn(sheet((SQUARE, FILMED_FOIL), **size), "iridescence_thickness_texture")[..., 0]
    assert abs(film[17, 17] - 127.5) < 8 and film[46, 46] > 245 and film[4, 4] == 0  # 150 nanometres of 300, and then all
    rubbed = worn(sheet((SQUARE, replace(BURNISHED_LEAF, leaf=None)), **size), "anisotropy_texture")[..., 2]
    assert abs(rubbed[32, 32] - 0.7 * 255) < 1 and rubbed[4, 4] == 0


def test_a_varnish_is_flat_between_its_edges(needs_device):
    stroke = Path.rect(29, 0, 6, SIZE)
    coat = faces((stroke, replace(VARNISH, bowed=0)), name="clearcoat_normal_texture")[32, :, 0]
    assert abs(coat[31:33]).max() < 6 and abs(coat).max() < 20  # so that a thin stroke mirrors the lamp from side to side


def test_the_clay_under_leaf_is_a_finish_and_its_colour_is_stated(needs_device):
    whole, size = Path.rect(0, 0, SIZE, SIZE), {"stock": FLAT, "width": SIZE, "height": SIZE}
    bare = worn(sheet((whole, CLAY), **size), "color_texture")[32, 32]
    assert (bare == (0x7d, 0x2f, 0x1c)).all()
    torn = replace(MATT_LEAF, leaf=20, seed=3)
    red, blue = (worn(sheet((whole, leaf), **size), "color_texture")[..., 2] for leaf in (torn, replace(torn, clay="#7d2fff")))
    seen = metal((whole, torn), width=SIZE, height=SIZE) < 0.95
    assert (blue[seen] > red[seen]).all() and (blue[~seen] - red[~seen] < 12).all()


def test_a_face_of_the_authors_own_shapes_a_finish(needs_device):
    ridges = fills.stripes(("black", 4), ("white", 4), softness=3)
    level = Finish(GOLD, metallic=1, pressed=1)
    assert abs(faces((SQUARE, level))[20:44, 20:44]).max() < 6
    assert abs(faces((SQUARE, replace(level, skin=ridges)))[20:44, 20:44]).max() > 12


def test_a_list_of_stamps_is_laid_in_its_order(needs_device):
    small, size = Path.rect(24, 24, 16, 16), {"width": SIZE, "height": SIZE}
    assert metal([(SQUARE, WHOLE), (small, INK)], **size)[32, 32] == 0
    assert metal([(small, INK), (SQUARE, WHOLE)], **size)[32, 32] == 1


# A page, whose elements say by their colour what they are finished in.


def test_a_finish_stated_by_an_element_reaches_its_marks_and_no_others(needs_device):
    def bar(**declared):
        return box(width=SIZE, height=16, **declared)

    page = on_a_page(bar(background=GILT), bar(background="#204080"), bar(classes="gilt"), bar(border=(4, "solid", GILT), background="#204080"),
                     stylesheet=[rule(".gilt", background=GILT)])
    made = sheet((page, {GILT: WHOLE}), stock=FLAT)
    found = worn(made, "metallic_texture")[..., 0] / 255
    assert (found[:16] == 1).all() and (found[16:32] == 0).all() and (found[32:48] == 1).all()
    assert (found[48:52] == 1).all() and (found[52:60, 4:60] == 0).all() and (found[52:60, :4] == 1).all()
    assert abs(worn(made, "color_texture")[24, 32] - (0x20, 0x40, 0x80)).max() <= 1  # the rest is ink in its own colour


def test_a_border_of_any_style_is_finished_by_its_colour(needs_device):
    """Each is drawn in a way of its own: wherever the page shows the colour itself there is metal, and none where it shows another."""
    room, two = {"width": 52, "height": 44, "margin": 6, "background": "#204080"}, (6, "solid", GILT)
    bordered = [{"border": (6, style, GILT)} for style in ("solid", "dashed", "dotted", "double")]
    bordered += [{"border": two, "border_radius": "50%"}, {"border": (6, "dashed", GILT), "border_radius": "30%"},
                 {"border": two, "border_left_width": 2}, {"border": two, "border_top_color": "#c04040"},
                 {"border": (6, "dotted", GILT), "border_top_color": "#c04040"},
                 {"border": two, "border_top_color": "#c04040", "border_radius": "30%"},
                 {"paint": [paint.fill("#204080"), paint.border(GILT, 6)]}]
    for declared in bordered:
        page = on_a_page(box(**room, **declared), background="#ffffff")
        shown = flat(page)
        gilt = (shown == (0x20, 0x60, 0x40)).all(axis=2)
        other = (shown == (0x20, 0x40, 0x80)).all(axis=2) | (shown == (0xc0, 0x40, 0x40)).all(axis=2)
        found = metal((page, {GILT: WHOLE}))
        assert gilt.sum() > 100 and found[gilt].min() > 0.99, declared
        assert other.sum() > 400 and found[other].max() < 0.01, declared


def test_a_rule_for_a_kind_of_element_states_a_finish(needs_device):
    page = on_a_page(text("H", font_size=20, line_height=1.6), box(background="#204080", width=SIZE, height=16),
                     stylesheet=[rule("text", color=GILT)])
    found = metal((page, {GILT: WHOLE}))
    assert found[:32].max() == 1 and (found[32:] == 0).all()


@pytest.mark.filterwarnings("ignore:nothing on the page is drawn in")
def test_a_colour_is_inherited_and_a_span_has_its_own(needs_device):
    def lines(*said, **declared):
        return on_a_page(text(*said, font_size=20, line_height=1.6, **declared), color="#204080")

    ink = metal((lines("HHHH ", span("HHHH")), {GILT: WHOLE}))
    assert (ink == 0).all()
    spanned = metal((lines("HHHH ", span("HHHH", color=GILT)), {GILT: WHOLE}))
    assert (spanned[:32] == 0).all() and spanned[32:].max() == 1
    base = metal((lines("HHHH ", span("HHHH", color="#204080"), color=GILT), {GILT: WHOLE}))
    assert base[:32].max() == 1 and (base[32:] == 0).all()
    inherited = metal((on_a_page(box(text("HHHH", font_size=20), color=GILT)), {GILT: WHOLE}))
    assert inherited.max() == 1
    stated = on_a_page(box(background=var("metal"), width=SIZE, height=16), box(background="#ffd70080", width=SIZE, height=16),
                       variables={"metal": "gold"})
    named = metal((stated, {"#ffd700": WHOLE}))
    assert (named[:16] == 1).all() and (named[16:] == 0).all()  # written otherwise it is the same, and at another alpha another
    # The skin of a foil and a lean across it are no flat colours, and are laid through the letters of a span too.
    faces = worn(sheet((lines("HHHH ", span("HHHH", color=GILT)), {GILT: replace(WHOLE, struck=0)}), stock=FLAT), "normal_texture")
    assert abs(faces[:28, :, :2] - 128).max() <= 6 and abs(faces[32:, :, :2] - 128).max() > 6


def test_the_face_of_a_span_leans_from_side_to_side_of_its_own_letters(needs_device):
    block = Finish(GOLD, metallic=1, bowed=0.3, pressed=1)
    page = on_a_page(text(span("\u2588", color=GILT), "\u2588\u2588", font_size=30, line_height=1.6), color="#204080")
    letter = metal((page, {GILT: block}))[24] > 0.5
    first, last = numpy.flatnonzero(letter)[[0, -1]]
    lean = worn(sheet((page, {GILT: block}), stock=FLAT), "normal_texture")[24, [first + 2, last - 2], 0] - 127.5
    assert last < 0.6 * SIZE and lean[0] < -15 and lean[1] > 15


def test_an_ink_of_no_finish_is_printed_beside_a_varnish(needs_device):
    page = on_a_page(box(width=SIZE, height=24, background="#204080"), box(width=SIZE, height=24, background=GILT))
    made = sheet((page, {GILT: VARNISH}), stock=FLAT)
    gloss = worn(made, "clearcoat_texture")[..., 0]
    assert (gloss[:24] == 0).all() and (gloss[24:48] == 255).all()
    assert abs(worn(made, "clearcoat_normal_texture")[12, 32, :2] - 127.5).max() <= 6  # it lies as flat as the sheet


def test_a_canvas_is_finished_by_the_colours_it_is_drawn_in(needs_device):
    def ornament(pen):
        pen.no_stroke()
        pen.rect(0, 0, 32, 64)  # in the colour of the element
        pen.fill("black")
        pen.rect(8, 8, 8, 8)

    found = metal((on_a_page(canvas(ornament, width=SIZE, height=SIZE, color=GILT)), {GILT: WHOLE}))
    assert found[40, 20] == 1 and found[12, 12] == 0 and found[40, 50] == 0


def test_what_a_canvas_is_wiped_with_is_finished_and_colours_given_to_many_lines_are_ink(needs_device):
    def finished(draw):
        made = sheet((on_a_page(canvas(draw, width=SIZE, height=SIZE), box(background=GILT, width=1, height=1)), {GILT: WHOLE}), stock=FLAT)
        return worn(made, "metallic_texture")[4:60, 4:60, 0] / 255, worn(made, "color_texture")[4:60, 4:60], worn(made, "normal_texture")[4:60, 4:60, :2]

    assert (finished(lambda pen: pen.clear(GILT))[0] == 1).all()
    assert (finished(lambda pen: pen.clear("#c04040"))[0] == 0).all()

    def lines(pen):
        pen.stroke_width(20)
        pen.lines([(0, 16, 64, 16), (0, 48, 64, 48)], stroke=["#c04040", GILT])

    found, colors, faces = finished(lines)
    assert (found == 0).all() and abs(faces - 127.5).max() <= 6
    assert abs(colors[12, 30] - (0xc0, 0x40, 0x40)).max() <= 1 and abs(colors[44, 30] - (0x20, 0x60, 0x40)).max() <= 1

    def in_the_colour_of_the_pen(pen):
        pen.stroke(GILT)
        pen.stroke_width(20)
        pen.lines([(0, 32, 64, 32)])

    assert (finished(in_the_colour_of_the_pen)[0][20:36] == 1).all()


def test_a_shadow_is_ink_whatever_casts_it_and_whatever_its_colour(needs_device):
    room, over = {"width": 30, "height": 24, "margin": 6}, {"font_size": 20, "line_height": 1.2, "color": "#204080"}

    def on_a_canvas(pen):
        pen.no_stroke()
        pen.fill("#204080")
        with pen.layer(shadow=(24, 24, 4, color)):
            pen.rect(6, 6, 24, 20)

    for color in ("#c04040", GILT):
        for blur in (0, 5):
            cast = Shadow(18, 16, blur, color=color)
            for shadowed in (box(background="#204080", box_shadow=cast, **room),
                             box(paint=[paint.shadow(cast), paint.fill("#204080")], **room),
                             box(paint=[paint.shadow(cast), paint.fill("#204080")], border_shape=lambda width, height: Path.circle(15, 12, 12), **room),
                             box(paint=[paint.fill("#204080"), paint.shadow(replace(cast, inset=True))], **room),
                             text("HH", text_shadow=cast, **over),
                             text("HH", text_shadow=cast, move=lambda piece: {"tint": "#ffffff"}, **over),
                             canvas(on_a_canvas, width=SIZE, height=SIZE - 4)):
                page = on_a_page(shadowed, box(background=GILT, width=2, height=2, position="absolute", left=0, top=62))
                made = sheet((page, {GILT: WHOLE}), stock=FLAT)
                assert worn(made, "metallic_texture")[:60].max() == 0, (color, blur, shadowed)
                assert abs(worn(made, "normal_texture")[:60, :, :2] - 127.5).max() <= 6, (color, blur, shadowed)
                shown = flat(on_a_page(shadowed, background="#ffffff"))
                assert abs(worn(made, "color_texture") - shown)[:60].max() <= 2, (color, blur, shadowed)  # and it is there


def test_a_bevel_is_ink_and_leans_no_more_than_the_panel_it_lights(needs_device):
    for bevelled in (paint.bevel(), paint.bevel(depth=4, size=4), paint.bevel(depth=4, size=0)):
        page = on_a_page(box(paint=[paint.fill("#204080"), bevelled], width=48, height=48, margin=8),
                         box(background=GILT, width=2, height=2, position="absolute", left=0, top=0))
        made = sheet((page, {GILT: WHOLE}), stock=FLAT)
        assert worn(made, "metallic_texture")[4:].max() == 0
        assert abs(worn(made, "normal_texture")[4:, :, :2] - 127.5).max() <= 6
        assert worn(made, "color_texture")[8:56, 8:56].std(axis=(0, 1)).max() > 3  # its light and its shade are printed


def test_a_colour_that_moves_a_piece_of_a_text_answers_is_finished(needs_device):
    def moved(**answered):
        page = on_a_page(text("HH", font_size=40, line_height=1.2, color="#204080", move=lambda piece: answered),
                         box(background=GILT, width=1, height=1), background="#ffffff")
        made = sheet((page, {GILT: WHOLE}), stock=FLAT)
        return worn(made, "metallic_texture")[:46, :, 0] / 255, abs(worn(made, "normal_texture")[:46, :, :2] - 127.5).max(), flat(page)[:46]

    for answered in ({"fill": GILT}, {"fill": GILT, "move": glyphs.Move((2, 1))}, {"fill": GILT, "stroke": (GILT, 2)}):
        found, _, shown = moved(**answered)
        gilt = (shown == (0x20, 0x60, 0x40)).all(axis=2)
        assert gilt.sum() > 100 and (found[gilt] == 1).all(), answered
    # A tint is multiplied into a colour, and what comes of it is no colour that is named.
    found, leans, _ = moved(tint="#ff8080")
    assert found.max() == 0 and leans <= 6


@pytest.mark.filterwarnings("ignore:nothing on the page is drawn in")
def test_what_is_given_no_finish_is_printed_as_the_page_shows_it(needs_device):
    described = [
        box(text("ink", font_size=14, text_decoration_line="underline"), background=["#20408080", "#e0c040"], border=(2, "solid", "#902010"),
            border_radius=6, padding=3, box_shadow=Shadow(2, 2, 3, color="#00000080")),
        box(canvas(lambda pen: pen.circle(8, 8, 6), width=16, height=16, color="#308050"), rotate=0.2, opacity=0.6,
            outline=(1, "solid", "#101010")),
        box(background="#c04080", filter="blur(2px)", width=20, height=8)]
    shown = flat(on_a_page(*described, background="#ffffff"))
    assert shown.std() > 10
    assert abs(worn(sheet((on_a_page(*described), {GILT: FOIL}), stock=FLAT), "color_texture") - shown).max() <= 2


def test_what_has_no_colour_of_its_own_is_printed_in_ink_as_it_is(needs_device):
    gradient = Gradient.linear(0, 0, SIZE, 0, [("#ff0000", 0), ("#0000ff", 1)])
    page = on_a_page(box(background=gradient, width=SIZE, height=20), box(background=GILT, filter="blur(1px)", width=SIZE, height=20),
                     box(background=GILT, opacity=0.5, width=SIZE, height=20))
    made = sheet((page, {GILT: WHOLE}), stock=FLAT)
    found = worn(made, "metallic_texture")[..., 0] / 255
    assert (found[:36] == 0).all() and abs(found[50] - 0.5).max() < 0.01
    colors = worn(made, "color_texture")
    assert colors[10, 4, 0] > 200 and colors[10, 60, 2] > 200
    assert abs(colors[30, 32] - (0x20, 0x60, 0x40)).max() <= 2


def test_a_stroke_an_outline_a_shaped_element_and_a_step_are_finished_by_their_colours(needs_device):
    half = {"width": SIZE - 16, "height": 16, "margin": 8}
    for lined in ({"stroke": GILT, "stroke_width": 6}, {"outline": (6, "solid", GILT), "outline_offset": -3}):
        found = metal((on_a_page(box(background="#204080", **half, **lined)), {GILT: WHOLE}))
        assert (found[6:10, 12:52] == 1).all() and (found[13:19, 12:52] == 0).all(), lined
    for shaped in ({"background": GILT}, {"paint": [paint.fill(GILT)]}):
        reaching = box(width=32, height=32, border_shape=lambda width, height: Path.rect(0, 0, 48, 24), **shaped)
        found = metal((on_a_page(reaching), {GILT: WHOLE}))
        assert (found[:24, :48] == 1).all() and (found[25:] == 0).all() and (found[:, 49:] == 0).all(), shaped


def test_leaf_is_as_large_on_a_small_element_as_on_a_large_one(needs_device):
    torn = replace(MATT_LEAF, leaf=20, seed=3)
    low, high = (metal((on_a_page(box(background=GILT, width=SIZE, height=height)), {GILT: torn})) for height in (24, SIZE))
    assert (low[:23] == high[:23]).all() and (low[25:] == 0).all()


def test_the_colour_behind_the_words_of_a_span_is_ink(needs_device):
    leaning = Finish(GOLD, metallic=1, bowed=0.3, pressed=1)
    page = on_a_page(text("H", span("HH", color=GILT, background="#a04030"), font_size=20, line_height=1.6, color="#204080"),
                     text(span("HH", background=GILT), font_size=20, line_height=1.6, color="#204080"))
    made = sheet((page, {GILT: leaning}), stock=FLAT)
    found, faces = worn(made, "metallic_texture")[..., 0] / 255, worn(made, "normal_texture")[..., :2]
    colors = worn(made, "color_texture")
    behind, gilt = (colors == (0xa0, 0x40, 0x30)).all(axis=2), (colors == (0x20, 0x60, 0x40)).all(axis=2)
    assert behind[:32].sum() > 100 and gilt[32:].sum() > 100
    assert (found[behind] == 0).all() and (found[32:] == 0).all() and found[:32].max() == 1  # the letters on it are gold
    assert abs(faces[32:] - 127.5).max() <= 6  # what runs over gold letters does not run over what is behind them


def test_a_composition_behind_an_element_is_ink_as_large_as_its_box(needs_device):
    ramp = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(uv.x, uv.y, 0.0, 1.0); }")
    page = on_a_page(box(background=ramp, width=32, height=32),
                     box(background=fills.stripes((GILT, 4), ("#204080", 4)), width=32, height=16,
                         border_shape=lambda width, height: Path.rect(0, 0, 40, 16)))
    made = sheet((page, {GILT: WHOLE}), stock=FLAT)
    assert (worn(made, "metallic_texture") == 0).all() and abs(worn(made, "normal_texture")[..., :2] - 127.5).max() <= 6
    colors, shown = worn(made, "color_texture"), flat(page)
    assert abs(colors - shown)[:48, :32].max() <= 2 and abs(colors - shown)[32:48, :40].max() <= 2
    assert colors[2, 30, 0] > 235 and colors[30, 2, 1] > 235  # from one corner of its box to the other


def test_what_an_effect_or_a_blend_makes_of_an_element_and_a_shadow_are_ink(needs_device):
    fade = Gradient.linear(0, 0, SIZE, 0, [("black", 0), ("black", 1)])
    for effect in ({"mask_image": fade}, {"backdrop_filter": "blur(1px)"}, {"mix_blend_mode": "multiply"}):
        page = on_a_page(box(background=GILT, width=SIZE, height=32, **effect), box(background=GILT, width=SIZE, height=32))
        found = metal((page, {GILT: WHOLE}))
        assert (found[4:28] == 0).all() and (found[36:60] == 1).all(), effect
    cast = on_a_page(box(background=GILT, box_shadow=Shadow(0, 32, 0, color=GILT), width=SIZE, height=24))
    found, colors = metal((cast, {GILT: WHOLE})), worn(sheet((cast, {GILT: WHOLE}), stock=FLAT), "color_texture")
    assert (found[4:20] == 1).all() and (found[36:52] == 0).all()
    assert abs(colors[44, 32] - (0x20, 0x60, 0x40)).max() <= 1  # it is there, in ink


def test_an_effect_that_does_nothing_leaves_an_element_its_finish(needs_device):
    for rested in ({"blur": 0}, {"filter": "none"}, {"filter": "blur(0px)"}, {"filter": "opacity(1)"}, {"backdrop_filter": "none"},
                   {"mask_image": "none"}, {"mix_blend_mode": "normal"}):
        page = on_a_page(box(background=GILT, width=SIZE, height=24, **rested), box(box(background=GILT, width=SIZE, height=24), **rested))
        assert (metal((page, {GILT: WHOLE}))[:48] == 1).all(), rested


def test_the_rule_between_two_columns_is_printed_in_its_finish(needs_device):
    page = on_a_page(text("aa " * 30, font_size=10, width=SIZE, column_count=2, column_gap=12, column_rule=(4, "solid", GILT), color="#204080"))
    found = metal((page, {GILT: WHOLE}))
    assert (found[10, 30:34] == 1).all() and (found[:, :24] == 0).all()


def test_a_drawing_made_before_and_laid_on_a_canvas_is_ink(needs_device):
    def ornament(pen):
        pen.no_stroke()
        pen.fill(GILT)
        pen.rect(0, 0, 16, SIZE)

    kept = Graphics(SIZE, SIZE)
    ornament(kept)
    for draw, share in ((lambda pen: pen.draw(kept, 0, 0), 0), (ornament, 1)):
        page = on_a_page(canvas(draw, width=SIZE, height=SIZE), box(background=GILT, width=1, height=1))
        assert (metal((page, {GILT: WHOLE}))[4:60, :16] == share).all()


def test_a_page_is_printed_as_it_stands_and_a_clip_and_an_order_are_kept(needs_device):
    page = on_a_page(
        box(box(background=GILT, width=60, height=60), width=20, height=20, overflow="hidden"),
        box(background="black", width=10, height=10, position="absolute", left=0, top=0, z_index=1),
        box(background=GILT, width=10, height=10, position="absolute", left=30, top=40, translate_x=10))
    found = metal((page, {GILT: WHOLE}))
    assert found[5, 5] == 0 and found[15, 15] == 1 and found[15, 25] == 0 and found[25, 15] == 0
    assert found[45, 35] == 0 and found[45, 45] == 1


def test_a_page_that_changes_is_printed_anew_and_a_still_one_is_not(needs_device):
    page = on_a_page(box(background=GILT, width=32, height=32))
    made = sheet((page, {GILT: WHOLE}), stock=FLAT)
    plate = made.metallic_texture.source.inputs[0].maker
    first = worn(made, "metallic_texture")
    kept = plate._drawn
    assert (worn(made, "metallic_texture") == first).all() and plate._drawn is kept
    assert not wanted(made.metallic_texture.source, 1.0)  # so a sketch in which nothing else moves paints no frame for it
    page.render([box(background=GILT, width=16, height=16)])
    second = worn(made, "metallic_texture")
    afresh = worn(sheet((page, {GILT: WHOLE}), stock=FLAT), "metallic_texture")
    assert (second != first).any() and (second == afresh).all()


def test_a_lamp_that_moves_prints_nothing_and_a_page_that_changed_is_printed_once_for_each_drawing(needs_device, monkeypatch):
    dies, plates = sys.modules["sigil.finishing.dies"], sys.modules["sigil.finishing.sheet"]
    counted = Counter()

    def counting(owner, name):
        whole = getattr(owner, name)

        def counted_one(*given):
            counted[name] += 1
            return whole(*given)

        monkeypatch.setattr(owner, name, counted_one)

    counting(dies, "print_page")
    counting(plates._Plate, "_draw")
    for finish, paintings in ((INK, 7), (FOIL, 12), (RAISED_FOIL, 12), (BLIND_EMBOSS, 12), (MATT_LEAF, 13), (BURNISHED_LEAF, 13),
                              (VARNISH, 13), (FILMED_FOIL, 13)):
        page = on_a_page(box(background=GILT, width=32, height=32))
        made, world = sheet((page, {GILT: finish})), World(SIZE, SIZE)

        def under(turned):
            counted.clear()
            world.render(scene(plane(2, 2, material=made), directional_light((turned, -1, -2), intensity=2000), camera(orthographic=2.0)))
            world.image()
            return dict(counted)

        under(0)
        assert under(1) == under(2) == {}, finish
        page.render([box(background=GILT, width=16, height=16)])
        assert under(2)["print_page"] == paintings, finish
        assert under(3) == {}, finish


def test_a_kept_world_shows_a_page_that_changed_as_a_new_one_would(needs_device):
    page = on_a_page(box(background=GILT, width=32, height=32))
    shown = scene(plane(2, 2, material=sheet((page, {GILT: WHOLE}), stock=FLAT)), directional_light((0, -1, -2), intensity=2000),
                  camera(orthographic=2.0))

    def seen(world):
        world.render(shown)
        return world.image().rgba8()

    kept = World(SIZE, SIZE)
    first = seen(kept)
    page.render([box(background=GILT, width=SIZE, height=16)])
    second = seen(kept)
    assert second != first and second == seen(World(SIZE, SIZE))


def test_a_drawing_a_page_shows_that_is_made_of_others_is_right_in_every_frame(needs_device):
    dot = Graphics(16, 16)
    dot.clear("#204080")
    around = Graphics(32, 32)
    around.image(filters.blur(dot, 0.5), 0, 0, 16, 16)
    around.image(filters.blur(dot, 0.5), 16, 16, 16, 16)
    page = on_a_page(image(around))
    made = sheet((page, {GILT: FOIL}), stock=FLAT)
    first = worn(made, "color_texture")
    assert first[8, 8, 2] < 140
    assert (worn(made, "color_texture") == first).all()


def test_a_panel_pushed_down_in_one_pushed_up_goes_past_the_sheet(needs_device):
    page = on_a_page(box(box(background=GREY, width=24, height=24), background=GILT, width=48, height=48, margin=8, padding=12))
    made = sheet((page, {GILT: Finish(raised=4), GREY: Finish(raised=-4)}), stock=FLAT)
    facing = worn(made, "normal_texture")[32] / 127.5 - 1
    climbs = -facing[:, 0] / facing[:, 2]
    assert abs(climbs[:14].sum() - 4) < 0.6 and abs(climbs[:32].sum() + 4) < 0.8  # above the sheet, and then under it


def test_a_page_whose_colours_are_not_seen_takes_one_finish(needs_device):
    page = on_a_page(kit.ticker(box(background="#204080", width=20, height=20), scrolled=5, width=SIZE))
    with pytest.raises(ValueError, match=r"give the whole tree one finish"):
        metal((page, {"#204080": WHOLE}))
    found = metal((page, WHOLE))
    assert (found[:20] == 1).all() and (found[20:] == 0).all()


def test_the_sheet_is_as_large_as_what_is_on_it_and_what_it_wears_can_be_changed():
    made = sheet((Graphics(30, 40), FOIL), (Graphics(50, 20), INK), density=2)
    assert (made.color_texture.width, made.color_texture.height, made.color_texture.density) == (50, 40, 2)
    rough = replace(made, roughness_texture=None, roughness=0.3)
    assert rough.roughness == 0.3 and rough.normal_texture is made.normal_texture


def test_what_is_refused_says_what_to_write(needs_device):
    drawing = Graphics(SIZE, SIZE)
    with pytest.raises(ValueError, match=r"say how large that is, sheet\(\.\.\., width=900, height=590\)"):
        sheet((SQUARE, FOIL))
    with pytest.raises(TypeError, match=r"such as sheet\(\(title, FOIL\)\)"):
        sheet(drawing, FOIL)
    with pytest.raises(TypeError, match=r"show it in a tree, canvas\(draw\)"):
        sheet((drawing, {GOLD: FOIL}))
    with pytest.raises(TypeError, match="finishes of a page are each by a colour"):
        sheet((on_a_page(), {"gilt": FOIL}))
    with pytest.raises(ValueError, match="give it a color"):
        Finish(metallic=1)
    with pytest.raises(ValueError, match="'skin' takes flakes, pull, creases, strokes, None or a shader of sigil.fills"):
        replace(FOIL, skin="silk")
    with pytest.raises(ValueError, match="roughness"):
        replace(FOIL, roughness=2)
    with pytest.raises(TypeError, match=r"such as \(150, 300\)"):
        replace(FOIL, film=200)

    with pytest.raises(TypeError, match=r"the 'color' of a finish is one colour, such as '#ffd679'"):
        Finish(Gradient.linear(0, 0, 9, 0, [(GOLD, 0), (GREY, 1)]))
    with pytest.raises(TypeError, match=r"'stock' takes a paper, COTTON, SMOOTH or LAID"):
        sheet((drawing, FOIL), stock="cotton")
    with pytest.raises(ValueError, match=r"what nothing is stamped on has no sheet round it: say how large"):
        sheet()
    with pytest.raises(TypeError, match=r"'density' takes how many pixels a unit is drawn in, such as 2, not 'a'"):
        sheet((drawing, FOIL), density="a")
    with pytest.raises(ValueError, match="more than 0 pixels a unit"):
        sheet((drawing, FOIL), density=0)
    for given in (text("x", color=GOLD), [text("x", color=GOLD)]):
        with pytest.raises(TypeError, match=r"a die is the tree it is in: page = Tree\(480, 300\), page\.render"):
            sheet((given, {GOLD: FOIL}))
    with pytest.raises(ValueError, match="'#FFD679' is a colour that a finish is named for already, written otherwise"):
        sheet((on_a_page(), {GOLD: FOIL, "#FFD679": INK}))

    def its_own_way(graphics, placed):
        pass

    its_own_way.paints_children = True
    page = on_a_page(box(box(background=GOLD), paint=[paint.box, its_own_way]))
    with pytest.raises(ValueError, match=r"list paint\.children among its 'paint'"):
        metal((page, {GOLD: FOIL}))


def test_a_colour_named_by_a_slip_is_told_of_once(needs_device, recwarn):
    def told(finishes, *children):
        recwarn.clear()
        made = sheet((on_a_page(*children), finishes), stock=FLAT)
        for name in WORN:
            worn(made, name)
        return [str(each.message) for each in recwarn]

    gilt, inked = box(background=GOLD, width=20, height=20), box(background="#204080", width=20, height=20)
    slip, = told({"#ffd67a": FOIL}, gilt)
    assert "nothing on the page is drawn in #ffd67a" in slip and "The page has #ffd679" in slip
    beside, = told({"#ffd67b": FOIL, "#204080": INK}, gilt, inked)
    assert "in #ffd67b," in beside and "The page has #ffd679" in beside and "#204080" not in beside
    faint, = told({GOLD: FOIL}, box(background=GOLD + "80", width=20, height=20))
    assert "The page has #ffd67980" in faint
    # A page that has one of the colours need not have them all, and one with nothing on it yet has none to tell of.
    assert told({GOLD: FOIL, GREY: BLIND_EMBOSS}, gilt, inked) == [] == told({GOLD: FOIL})
