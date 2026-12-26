"""A sheet that is printed and finished: what each finish puts in the drawings its material wears, and where."""

from dataclasses import replace

import numpy
import pytest

import sigil
from sigil import Gradient, Graphics, Path, filters
from sigil.elements import Shadow, Tree, box, canvas, image, paint, rule, span, text, var
from sigil.finishing import (
    BLIND_EMBOSS, BURNISHED_LEAF, COTTON, DEBOSS, FILMED_FOIL, FOIL, INK, LAID, MATT_LEAF, METALLIC_INK, RAISED_FOIL, SMOOTH,
    VARNISH, Finish, Stock, sheet,
)
from sigil.painter import Painter, sources
from sigil.world import World, camera, directional_light, plane, scene

SIZE = 64
GOLD, GREY = "#ffd679", "#8a8a8a"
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
    page = on_a_page(box(background=GOLD, width=SIZE, height=SIZE))
    for stamp in ((whole, torn), (drawing, torn), (page, {GOLD: torn})):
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
    finishes = (INK, METALLIC_INK, FOIL, RAISED_FOIL, MATT_LEAF, BURNISHED_LEAF, VARNISH, BLIND_EMBOSS, DEBOSS, FILMED_FOIL)
    for stock in (SMOOTH, COTTON, LAID):
        for finish in finishes:
            made = sheet((SQUARE, finish), stock=stock, width=SIZE, height=SIZE)
            world = World(SIZE, SIZE)
            world.render(scene(plane(2, 2, material=made), directional_light((1, -1, -1), intensity=2000), camera(orthographic=2.0)))
            world.image()


# A page, whose elements say by their colour what they are finished in.


def test_a_finish_stated_by_an_element_reaches_its_marks_and_no_others(needs_device):
    def bar(**declared):
        return box(width=SIZE, height=16, **declared)

    page = on_a_page(bar(background=GOLD), bar(background="#204080"), bar(classes="gilt"), bar(border=(4, "solid", GOLD), background="#204080"),
                     stylesheet=[rule(".gilt", background=GOLD)])
    made = sheet((page, {GOLD: WHOLE}), stock=FLAT)
    found = worn(made, "metallic_texture")[..., 0] / 255
    assert (found[:16] == 1).all() and (found[16:32] == 0).all() and (found[32:48] == 1).all()
    assert (found[48:52] == 1).all() and (found[52:60, 4:60] == 0).all() and (found[52:60, :4] == 1).all()
    assert abs(worn(made, "color_texture")[24, 32] - (0x20, 0x40, 0x80)).max() <= 1  # the rest is ink in its own colour


def test_a_colour_is_inherited_and_a_span_has_its_own(needs_device):
    def lines(*said, **declared):
        return on_a_page(text(*said, font_size=20, line_height=1.6, **declared), color="#204080")

    ink = metal((lines("HHHH ", span("HHHH")), {GOLD: WHOLE}))
    assert (ink == 0).all()
    spanned = metal((lines("HHHH ", span("HHHH", color=GOLD)), {GOLD: WHOLE}))
    assert (spanned[:32] == 0).all() and spanned[32:].max() == 1
    base = metal((lines("HHHH ", span("HHHH", color="#204080"), color=GOLD), {GOLD: WHOLE}))
    assert base[:32].max() == 1 and (base[32:] == 0).all()
    inherited = metal((on_a_page(box(text("HHHH", font_size=20), color=GOLD)), {GOLD: WHOLE}))
    assert inherited.max() == 1
    stated = on_a_page(box(background=var("metal"), width=SIZE, height=16), box(background="#ffd70080", width=SIZE, height=16),
                       variables={"metal": "gold"})
    named = metal((stated, {"#ffd700": WHOLE}))
    assert (named[:16] == 1).all() and (named[16:] == 0).all()  # written otherwise it is the same, and at another alpha another
    # The skin of a foil and a lean across it are no flat colours, and are laid through the letters of a span too.
    faces = worn(sheet((lines("HHHH ", span("HHHH", color=GOLD)), {GOLD: replace(WHOLE, struck=0)}), stock=FLAT), "normal_texture")
    assert abs(faces[:28, :, :2] - 128).max() <= 6 and abs(faces[32:, :, :2] - 128).max() > 6


def test_the_face_of_a_span_leans_from_side_to_side_of_its_own_letters(needs_device):
    block = Finish(GOLD, metallic=1, bowed=0.3, pressed=1)
    page = on_a_page(text(span("\u2588", color=GOLD), "\u2588\u2588", font_size=30, line_height=1.6), color="#204080")
    letter = metal((page, {GOLD: block}))[24] > 0.5
    first, last = numpy.flatnonzero(letter)[[0, -1]]
    lean = worn(sheet((page, {GOLD: block}), stock=FLAT), "normal_texture")[24, [first + 2, last - 2], 0] - 127.5
    assert last < 0.6 * SIZE and lean[0] < -15 and lean[1] > 15


def test_an_ink_of_no_finish_is_printed_beside_a_varnish(needs_device):
    page = on_a_page(box(width=SIZE, height=24, background="#204080"), box(width=SIZE, height=24, background=GOLD))
    made = sheet((page, {GOLD: VARNISH}), stock=FLAT)
    gloss = worn(made, "clearcoat_texture")[..., 0]
    assert (gloss[:24] == 0).all() and (gloss[24:48] == 255).all()
    assert abs(worn(made, "clearcoat_normal_texture")[12, 32, :2] - 127.5).max() <= 6  # it lies as flat as the sheet


def test_a_canvas_is_finished_by_the_colours_it_is_drawn_in(needs_device):
    def ornament(pen):
        pen.no_stroke()
        pen.rect(0, 0, 32, 64)  # in the colour of the element
        pen.fill("black")
        pen.rect(8, 8, 8, 8)

    found = metal((on_a_page(canvas(ornament, width=SIZE, height=SIZE, color=GOLD)), {GOLD: WHOLE}))
    assert found[40, 20] == 1 and found[12, 12] == 0 and found[40, 50] == 0


def test_what_is_given_no_finish_is_printed_as_the_page_shows_it(needs_device):
    described = [
        box(text("ink", font_size=14, text_decoration_line="underline"), background=["#20408080", "#e0c040"], border=(2, "solid", "#902010"),
            border_radius=6, padding=3, box_shadow=Shadow(2, 2, 3, color="#00000080")),
        box(canvas(lambda pen: pen.circle(8, 8, 6), width=16, height=16, color="#308050"), rotate=0.2, opacity=0.6,
            outline=(1, "solid", "#101010")),
        box(background="#c04080", filter="blur(2px)", width=20, height=8)]
    plain = on_a_page(*described, background="#ffffff")
    painter = Painter()
    composed = painter.composition(plain)
    shown = sigil.device().render(composed._native(), sources(painter.surfaces, 1.0), SIZE, SIZE, 1.0).image()
    shown = numpy.frombuffer(shown.rgba8(), dtype=numpy.uint8).reshape(SIZE, SIZE, 4)[..., :3].astype(float)
    assert shown.std() > 10
    assert abs(worn(sheet((on_a_page(*described), {GOLD: FOIL}), stock=FLAT), "color_texture") - shown).max() <= 2


def test_what_has_no_colour_of_its_own_is_printed_in_ink_as_it_is(needs_device):
    gradient = Gradient.linear(0, 0, SIZE, 0, [("#ff0000", 0), ("#0000ff", 1)])
    page = on_a_page(box(background=gradient, width=SIZE, height=20), box(background=GOLD, filter="blur(1px)", width=SIZE, height=20),
                     box(background=GOLD, opacity=0.5, width=SIZE, height=20))
    made = sheet((page, {GOLD: WHOLE}), stock=FLAT)
    found = worn(made, "metallic_texture")[..., 0] / 255
    assert (found[:36] == 0).all() and abs(found[50] - 0.5).max() < 0.01
    colors = worn(made, "color_texture")
    assert colors[10, 4, 0] > 200 and colors[10, 60, 2] > 200
    assert abs(colors[30, 32] - (255, 214, 121)).max() <= 2


def test_a_page_is_printed_as_it_stands_and_a_clip_and_an_order_are_kept(needs_device):
    page = on_a_page(
        box(box(background=GOLD, width=60, height=60), width=20, height=20, overflow="hidden"),
        box(background="black", width=10, height=10, position="absolute", left=0, top=0, z_index=1),
        box(background=GOLD, width=10, height=10, position="absolute", left=30, top=40, translate_x=10))
    found = metal((page, {GOLD: WHOLE}))
    assert found[5, 5] == 0 and found[15, 15] == 1 and found[15, 25] == 0 and found[25, 15] == 0
    assert found[45, 35] == 0 and found[45, 45] == 1


def test_a_page_that_changes_is_printed_anew_and_a_still_one_is_not(needs_device):
    page = on_a_page(box(background=GOLD, width=32, height=32))
    made = sheet((page, {GOLD: WHOLE}), stock=FLAT)
    plate = made.metallic_texture.source.inputs[0].maker
    first = worn(made, "metallic_texture")
    kept = plate._drawn
    assert (worn(made, "metallic_texture") == first).all() and plate._drawn is kept
    page.render([box(background=GOLD, width=16, height=16)])
    second = worn(made, "metallic_texture")
    afresh = worn(sheet((page, {GOLD: WHOLE}), stock=FLAT), "metallic_texture")
    assert (second != first).any() and (second == afresh).all()


def test_a_kept_world_shows_a_page_that_changed_as_a_new_one_would(needs_device):
    page = on_a_page(box(background=GOLD, width=32, height=32))
    shown = scene(plane(2, 2, material=sheet((page, {GOLD: WHOLE}), stock=FLAT)), directional_light((0, -1, -2), intensity=2000),
                  camera(orthographic=2.0))

    def seen(world):
        world.render(shown)
        return world.image().rgba8()

    kept = World(SIZE, SIZE)
    first = seen(kept)
    page.render([box(background=GOLD, width=SIZE, height=16)])
    second = seen(kept)
    assert second != first and second == seen(World(SIZE, SIZE))


def test_a_drawing_a_page_shows_that_is_made_of_others_is_right_in_every_frame(needs_device):
    dot = Graphics(16, 16)
    dot.clear("#204080")
    around = Graphics(32, 32)
    around.image(filters.blur(dot, 0.5), 0, 0, 16, 16)
    around.image(filters.blur(dot, 0.5), 16, 16, 16, 16)
    page = on_a_page(image(around))
    made = sheet((page, {GOLD: FOIL}), stock=FLAT)
    first = worn(made, "color_texture")
    assert first[8, 8, 2] < 140
    assert (worn(made, "color_texture") == first).all()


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
    with pytest.raises(ValueError, match="'skin' takes flakes, pull, creases, strokes or None"):
        replace(FOIL, skin="silk")
    with pytest.raises(ValueError, match="roughness"):
        replace(FOIL, roughness=2)
    with pytest.raises(TypeError, match=r"such as \(150, 300\)"):
        replace(FOIL, film=200)

    def its_own_way(graphics, placed):
        pass

    its_own_way.paints_children = True
    page = on_a_page(box(box(background=GOLD), paint=[paint.box, its_own_way]))
    with pytest.raises(ValueError, match=r"list paint\.children among its 'paint'"):
        metal((page, {GOLD: FOIL}))
