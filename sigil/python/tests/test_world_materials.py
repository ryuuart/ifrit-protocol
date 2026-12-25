"""What a surface is made of past its colour and its shine: layers over it, light through it, and how it mirrors."""

import math
from dataclasses import fields, replace

import pytest

from sigil import Graphics, world
from sigil.painter import Painter
from sigil.world import World, camera, directional_light, lumens, material, plane, point_light, scene, sphere, texture
from sigil.world.materials import Material

#: Each amount of a material that is from 0 to 1.
SHARES = ("clearcoat", "clearcoat_roughness", "transmission", "diffuse_transmission", "anisotropy", "sheen_roughness",
          "iridescence", "specular", "roughness", "metallic")


def crossed(**look):
    """The material of a surface as the renderer reads it."""
    return scene(plane(1, 1, material=material(**look)))._staged(Painter())[0]["objects"][0]["material"]


def test_a_materials_numbers_are_refused_by_name_where_they_describe_nothing():
    for name in SHARES:
        assert getattr(material(**{name: 1}), name) == 1.0
        for refused in (-0.1, 1.1, math.nan):
            with pytest.raises(ValueError, match=f"'{name}' takes a"):
                material(**{name: refused})
    with pytest.raises(ValueError, match="'ior' takes an index of refraction, 1 or more, and 0.9 is below 1"):
        material(ior=0.9)
    with pytest.raises(ValueError, match="'iridescence_ior' takes an index of refraction, 1 or more"):
        material(iridescence_ior=0.9)
    with pytest.raises(ValueError, match="'iridescence_thickness' takes a number of nanometres, 0 or more"):
        material(iridescence_thickness=-1)
    with pytest.raises(ValueError, match="'dispersion' takes 20 over the Abbe number of a glass, 0 or more"):
        material(dispersion=-1)
    with pytest.raises(ValueError, match="'thickness' takes a number of units, 0 or more"):
        material(thickness=-1)
    for refused in (0, -1, -math.inf, math.nan):
        with pytest.raises(ValueError, match="attenuation_distance"):
            material(attenuation_distance=refused)
    for name in ("color", "emissive", "attenuation_color", "sheen_color", "specular_color"):
        with pytest.raises(ValueError):
            material(**{name: "no colour"})
        with pytest.raises(TypeError, match="a colour is CSS text, or three or four numbers"):
            material(**{name: 5})
    for refused in (-1, math.nan, math.inf):
        with pytest.raises(ValueError, match="'emissive_strength' takes a finite number"):
            material(emissive="white", emissive_strength=refused)
    assert material(anisotropy_rotation="90deg").anisotropy_rotation == pytest.approx(math.pi / 2)
    with pytest.raises(ValueError, match="'90' is not an angle for 'anisotropy_rotation'"):
        material(anisotropy_rotation="90")


def test_a_material_made_of_nothing_given_is_the_plain_one():
    assert vars(material()) == vars(Material())


#: Something given for each field of a material, as an author writes it.
GIVEN = {
    "color": "#b3262b", "color_texture": Graphics(20, 10), "emissive": "red", "emissive_strength": 3,
    "emissive_texture": Graphics(20, 10), "metallic": 1, "roughness": 0, "roughness_texture": Graphics(20, 10),
    "metallic_texture": Graphics(20, 10), "relief": Graphics(20, 10), "relief_depth": 4, "relief_shoulder": 2,
    "normal_texture": Graphics(20, 10), "unlit": 1, "double_sided": 1, "alpha_mode": "mask", "alpha_cutoff": 1,
    "specular": 0, "specular_color": (1, 0, 0), "ior": 2, "clearcoat": 1, "clearcoat_roughness": 1, "transmission": 1,
    "diffuse_transmission": 1, "thickness": 2, "attenuation_distance": 3, "attenuation_color": "red",
    "anisotropy": 1, "anisotropy_rotation": "45deg", "sheen_color": "red", "sheen_roughness": 0,
    **{name: Graphics(20, 10) for name in (
        "clearcoat_texture", "clearcoat_roughness_texture", "clearcoat_normal_texture", "transmission_texture",
        "anisotropy_texture", "sheen_color_texture", "iridescence_texture", "iridescence_thickness_texture")},
    "dispersion": 4, "iridescence": 1, "iridescence_ior": 1.33, "iridescence_thickness": 300,
}

#: The number, or the colour, that the white of each drawing stands for where none is given beside it.
BESIDE = {f"{name}_texture": {name: 1} for name in (
    "metallic", "roughness", "clearcoat", "clearcoat_roughness", "transmission", "anisotropy", "iridescence")}
BESIDE |= {"emissive_texture": {"emissive": "white"}, "sheen_color_texture": {"sheen_color": "white"},
           "iridescence_thickness_texture": {"iridescence": 1}}


def told(made):
    """Every field of a material with the type it is held as, a drawing by what tells it from another."""
    held = {name: value._identity() if hasattr(value, "_identity") else value for name, value in vars(made).items()}
    return {name: (type(value), value) for name, value in held.items()}


def test_a_variant_of_a_material_is_the_one_material_would_make():
    assert set(GIVEN) == {field.name for field in fields(Material)}
    for name, value in GIVEN.items():
        made = material(**{name: value})
        assert told(made) != told(material())
        assert told(replace(material(), **{name: value})) == told(Material(**{name: value})) == told(made)
        # Taken back out of a variant it leaves what it would be had it never been given.
        if name.endswith("_texture"):
            assert told(replace(made, **{name: None})) == told(material())
            for beside, white in BESIDE.get(name, {}).items():
                assert getattr(made, beside) == white != getattr(material(), beside)
                said = {beside: "navy" if white == "white" else 0.25}
                assert getattr(replace(material(**said), **{name: value}), beside) == said[beside]
    # What was read of one material and given to another is said there, whatever it wears.
    metal = material(metallic_texture=GIVEN["metallic_texture"])
    assert material(metallic=metal.metallic, sheen_color=metal.sheen_color).metallic == 1.0


def test_a_material_is_refused_in_the_same_words_however_it_is_made():
    drawing = Graphics(20, 10)
    for refused in (
        dict(color="no colour"), dict(sheen_color=5), dict(color_texture="title"), dict(relief=3), dict(roughness=1.1),
        dict(metallic="much"), dict(emissive_strength=-1), dict(ior=0.9), dict(thickness=-1), dict(alpha_mode="cut"),
        dict(attenuation_distance=0), dict(anisotropy_rotation="90"), dict(relief=drawing, normal_texture=drawing),
    ):
        said = []
        for make in (material, Material, lambda **given: replace(material(), **given)):
            with pytest.raises((TypeError, ValueError)) as caught:
                make(**refused)
            said.append((caught.type, str(caught.value)))
        assert said[0] == said[1] == said[2]


def test_a_material_changed_keeps_the_rest_of_what_it_is():
    glass = material(transmission=0.9, thickness=2, ior=1.4, anisotropy_rotation="45deg", sheen_color="red")
    denser = replace(glass, ior=1.6)
    assert (denser.transmission, denser.thickness, denser.ior) == (0.9, 2.0, 1.6)
    assert (denser.anisotropy_rotation, denser.sheen_color) == (math.pi / 4, "red")
    assert glass.ior == 1.4


#: Every shape with a word of its own, each made with as little as it is told.
SHAPES = {
    "plane": (1, 1), "cuboid": (1, 1, 1), "sphere": (1,), "cylinder": (1, 1), "torus": (1, 0.2),
    "curved_plane": (1, 1, 1), "heightfield": (1, 1, lambda u, v: 0.0), "lathe": ([(1, 0), (1, 1)],),
    "parametric": (lambda u, v: (u, -v, 0.0),),
    "polyhedron": ([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2)]), "dodecahedron": (1,),
    "model": (world.Mesh("sphere", (1.0,)),),
}


def test_every_shape_is_placed_alike_and_is_made_of_the_one_material_it_is_given():
    steel = material("#888888", metallic=1)
    for name, own in SHAPES.items():
        make = getattr(world, name)
        made = make(*own, position=(1, 2, 3), rotation=(0, 0, 1, 0), scale=2, key="it", material=steel)
        assert made.material is steel, name
        assert (made.position, made.rotation, made.scale, made.key) == (
            (1.0, 2.0, 3.0), (0.0, 0.0, 1.0, 0.0), (2.0, 2.0, 2.0), "it"), name
        assert vars(make(*own).material) == vars(Material()), name


def test_a_shape_is_given_a_material_and_none_of_what_one_is_made_of():
    for name, own in SHAPES.items():
        make = getattr(world, name)
        for loose in (dict(color="red"), dict(roughness=0.3), dict(color_texture=Graphics(4, 4))):
            with pytest.raises(TypeError, match=f"unexpected keyword argument '{next(iter(loose))}'"):
                make(*own, **loose)
        drawing = Graphics(4, 4)
        for given, part in (("red", "color"), ((1, 0, 0), "color"), (dict(color="red"), "color"),
                            (drawing, "color_texture"), (world.texture(drawing), "color_texture")):
            with pytest.raises(TypeError, match=rf"'material' takes a Material, not .*: give material=material\({part}="):
                make(*own, material=given)


def test_a_material_tells_what_it_has_and_nothing_of_what_it_has_not():
    plain = "#ffffff, metallic 0 roughness 0.5"
    assert material().describe() == plain
    # What does nothing on its own says nothing.
    assert material(clearcoat_roughness=0.4, thickness=2, attenuation_color="red", attenuation_distance=3,
                    anisotropy_rotation=1, sheen_roughness=0.2).describe() == plain
    for look, told in (
        (dict(clearcoat=1, clearcoat_roughness=0.1), "clearcoat 1 roughness 0.1"),
        (dict(transmission=0.9), "transmission 0.9"),
        (dict(transmission=1, diffuse_transmission=0.5, thickness=2, attenuation_color="#ff0000",
              attenuation_distance=3), "transmission 1, diffuse transmission 0.5, 2 thick, #ff0000 through 3"),
        (dict(anisotropy=0.5), "anisotropy 0.5"),
        (dict(anisotropy=0.5, anisotropy_rotation="45deg"), "anisotropy 0.5 turned 45deg"),
        (dict(sheen_color="#0000ff"), "sheen #0000ff roughness 1"),
        # An alpha says nothing in these colours.
        (dict(sheen_color="#0000ff80", specular_color="#ff000080"), "mirroring #ff0000, sheen #0000ff roughness 1"),
        (dict(transmission=1, attenuation_color="#ff000080", attenuation_distance=3), "transmission 1, #ff0000 through 3"),
        (dict(transmission=1, thickness=1, dispersion=4), "transmission 1, 1 thick, dispersion 4"),
        (dict(iridescence=0.5), "iridescence 0.5 in a film 400nm thick of ior 1.3"),
        (dict(specular=0.5, specular_color="#ff0000", ior=1.33), "specular 0.5, mirroring #ff0000, ior 1.33"),
    ):
        assert material(**look).describe() == f"{plain}, {told}"
        assert material(unlit=True, **look).describe() == f"{plain}, {told}, unlit"


def test_the_alpha_of_a_material_is_read_as_its_mode_says():
    for look, crosses, told in (
        (dict(), "opaque", ""),
        (dict(alpha_mode="blend"), "blend", ", blended"),
        (dict(alpha_mode="mask"), 0.5, ", cut under alpha 0.5"),
        (dict(alpha_mode="mask", alpha_cutoff=0.2), 0.2, ", cut under alpha 0.2"),
        # A cutoff says nothing where nothing is cut.
        (dict(alpha_cutoff=0.2), "opaque", ""),
    ):
        assert crossed(**look)["alpha"] == crosses
        assert material(**look).describe() == f"#ffffff, metallic 0 roughness 0.5{told}"
    with pytest.raises(ValueError, match="'cut' is not an 'alpha_mode': use opaque, blend, or mask"):
        material(alpha_mode="cut")
    with pytest.raises(ValueError, match="'alpha_cutoff' takes a number from 0 to 1"):
        material(alpha_cutoff=1.5)


def test_a_plain_material_crosses_with_none_of_the_layers():
    assert set(crossed()) == {
        "color", "texture", "emissive", "emissive_texture", "metallic", "roughness", "surface_texture",
        "normal_texture", "unlit", "double_sided", "alpha",
    }
    assert crossed(clearcoat_roughness=0.4, thickness=2, anisotropy_rotation=1, sheen_roughness=0.2) == crossed()
    red, white = (1.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0, 1.0)
    for look, layer in (
        (dict(clearcoat=0.5), {"clearcoat": {"factor": 0.5, "roughness": 0.0}}),
        (dict(diffuse_transmission=0.5), {"transmission": {
            "factor": 0.0, "diffuse": 0.5, "thickness": 0.0, "attenuation_distance": math.inf,
            "attenuation_color": white, "dispersion": 0.0}}),
        (dict(anisotropy=1, anisotropy_rotation=2), {"anisotropy": {"strength": 1.0, "rotation": 2.0}}),
        (dict(sheen_color="red"), {"sheen": {"color": red, "roughness": 1.0}}),
        (dict(iridescence=0.5, iridescence_ior=1.4), {"iridescence": {"factor": 0.5, "ior": 1.4, "thickness": 400.0}}),
        (dict(specular=0, specular_color="red", ior=2), {"specular": 0.0, "specular_color": red, "ior": 2.0}),
    ):
        assert crossed(**look) == {**crossed(), **layer}


def test_the_drawings_of_a_materials_layers_are_named_only_where_it_wears_them():
    drawing = Graphics(20, 10)
    for look, layers, worn in (
        (dict(clearcoat_texture=drawing), {"clearcoat"}, {"layer_texture"}),
        (dict(clearcoat_roughness_texture=drawing), {"clearcoat"}, {"layer_texture"}),
        (dict(transmission_texture=drawing), {"transmission"}, {"layer_texture"}),
        (dict(clearcoat_normal_texture=drawing), {"clearcoat"}, {"clearcoat_normal_texture"}),
        (dict(anisotropy_texture=drawing), {"anisotropy"}, {"anisotropy_texture"}),
        (dict(sheen_color_texture=drawing), {"sheen"}, {"sheen_texture"}),
        (dict(iridescence_texture=drawing), {"iridescence"}, {"iridescence_texture"}),
        (dict(iridescence_thickness_texture=drawing), {"iridescence"}, {"iridescence_texture"}),
        # Three amounts are one map, whichever of them are drawn.
        (dict(clearcoat_texture=drawing, clearcoat_roughness_texture=drawing, transmission_texture=drawing),
         {"clearcoat", "transmission"}, {"layer_texture"}),
    ):
        got = crossed(**look)
        assert set(got) - set(crossed()) == layers | worn
        assert all(isinstance(got[name], str) for name in worn)
    # A drawing given with no number beside it stands for all of what it draws.
    assert crossed(clearcoat_texture=drawing)["clearcoat"] == {"factor": 1.0, "roughness": 0.0}
    assert crossed(clearcoat_texture=drawing, clearcoat=0.4)["clearcoat"]["factor"] == 0.4
    assert crossed(clearcoat_texture=drawing, clearcoat_roughness_texture=drawing)["clearcoat"]["roughness"] == 1.0
    assert crossed(anisotropy_texture=drawing)["anisotropy"] == {"strength": 1.0, "rotation": 0.0}
    assert crossed(sheen_color_texture=drawing)["sheen"]["color"] == (1.0, 1.0, 1.0, 1.0)


def test_any_drawing_of_a_layer_brings_the_layer_and_a_number_that_says_how_it_is_brings_none():
    drawing = Graphics(20, 10)
    for name in GIVEN:
        layer = name.split("_")[0]
        if name.endswith("_texture") and layer in ("clearcoat", "transmission", "anisotropy", "sheen", "iridescence"):
            assert layer in crossed(**{name: drawing}), name
    for amount in ("clearcoat", "transmission", "anisotropy", "iridescence"):
        drawings = {name: drawing for name in GIVEN if name.startswith(amount) and name.endswith("_texture")}
        assert drawings and amount not in crossed(**{amount: 0}, **drawings)
    assert crossed(clearcoat_roughness=0.4, thickness=2, dispersion=4, anisotropy_rotation=1, sheen_roughness=0.2,
                   iridescence_ior=1.6, iridescence_thickness=300) == crossed()


def test_a_material_tells_what_is_drawn_of_its_layers():
    drawing, said = Graphics(20, 10), "graphics 20 by 10"
    for look, told in (
        (dict(clearcoat_texture=drawing), f"clearcoat 1 roughness 0, coated where {said} is white"),
        (dict(clearcoat_roughness_texture=drawing), f"clearcoat 1 roughness 1, its coat rough as {said} is white"),
        (dict(clearcoat_normal_texture=drawing), f"clearcoat 1 roughness 0, its coat facing as {said} says"),
        (dict(transmission_texture=drawing), f"transmission 1, seen through where {said} is white"),
        (dict(anisotropy_texture=drawing), f"anisotropy 1, along the ways {said} says"),
        (dict(sheen_color_texture=drawing), f"sheen #ffffff roughness 1, its sheen coloured by {said}"),
        (dict(iridescence_texture=drawing, iridescence_thickness=320, iridescence_thickness_texture=drawing),
         f"iridescence 1 in a film 320nm thick of ior 1.3, its film where {said} is white, "
         f"its film thick as {said} is white"),
        # Of a layer that is said to be none it says nothing.
        (dict(clearcoat=0, clearcoat_normal_texture=drawing), ""),
    ):
        assert material(**look).describe() == ", ".join(filter(None, ("#ffffff, metallic 0 roughness 0.5", told)))


#: The light in lux under which a white matte surface shows white.
WHITE = 998 * math.pi

SIZE = 64


def shown(world, *things):
    """What a world shows of things on black with no light but their own, held to what one made afresh shows."""
    seen = scene(*things, camera(orthographic=2.0), ambient_intensity=0.0, background="#000000", tonemap="none")
    images = []
    for each in (world, World(SIZE, SIZE)):
        each.render(seen)
        images.append(each.image())
    assert images[0].rgba8() == images[1].rgba8()
    return images[0]


#: A light in front of a ball, a little of which a rough black ball gives back.
FRONT = point_light((0, 0, 4), intensity=lumens(WHITE, 3))


def test_a_clear_layer_shines_over_a_rough_surface(needs_device):
    kept = World(SIZE, SIZE)
    rough = material("black", roughness=1.0)
    bare = shown(kept, sphere(0.9, material=rough), FRONT)
    coated = shown(kept, sphere(0.9, material=replace(rough, clearcoat=1, clearcoat_roughness=0.2)), FRONT)
    assert coated.pixel(32, 32)[0] > bare.pixel(32, 32)[0] + 60
    # In light dim enough that no shine is cut off at white.
    dim = point_light((0, 0, 4), intensity=lumens(0.08 * WHITE, 3))

    def shine(x, **coat):
        return shown(kept, sphere(0.9, material=replace(rough, **coat)), dim).pixel(x, 32)[0]

    whole = shine(32, clearcoat=1, clearcoat_roughness=0.2)
    assert shine(32) + 20 < shine(32, clearcoat=0.5, clearcoat_roughness=0.2) < whole - 20
    # A rougher layer spreads its shine wider, and it is dimmer in the middle.
    assert shine(32, clearcoat=1, clearcoat_roughness=0.6) < whole - 20
    # Taken off again, nothing of it is left.
    assert shown(kept, sphere(0.9, material=replace(rough, clearcoat=0)), FRONT).rgba8() == bare.rgba8()


def test_what_mirrors_nothing_and_is_black_is_not_seen(needs_device):
    kept = World(SIZE, SIZE)
    black = material("black", roughness=0.4)
    plain = shown(kept, sphere(0.9, material=black), FRONT)
    assert plain.pixel(32, 32)[0] > 60
    assert shown(kept, sphere(0.9, material=replace(black, specular=0)), FRONT).pixel(32, 32)[:3] == (0, 0, 0)
    red, green, blue, _ = shown(kept, sphere(0.9, material=replace(black, specular_color="red")), FRONT).pixel(32, 32)
    assert red > 60 and (green, blue) == (0, 0)
    assert shown(kept, sphere(0.9, material=replace(black, ior=2)), FRONT).pixel(32, 32)[0] > plain.pixel(32, 32)[0] + 20


def test_what_is_behind_is_seen_through_a_surface_that_lets_light_through(needs_device):
    kept = World(SIZE, SIZE)
    behind = plane(9, 9, position=(0, 0, -1), material=material("#ffff00", unlit=True))
    smooth = material(roughness=0.0)
    assert shown(kept, behind, plane(1, 1, material=smooth)).pixel(32, 32)[:3] == (0, 0, 0)
    red, green, blue, _ = shown(kept, behind, plane(1, 1, material=replace(smooth, transmission=1))).pixel(32, 32)
    assert red > 200 and green > 200 and blue < 40
    # Two units of a body that takes the green out leave the red.
    body = replace(smooth, transmission=1, thickness=2, attenuation_color="#ff0000", attenuation_distance=1)
    red, green, blue, _ = shown(kept, behind, plane(1, 1, material=body)).pixel(32, 32)
    assert red > 200 and green < 40 and blue < 40
    # What comes through as much of the body as is stated has the colour that is stated.
    white = plane(9, 9, position=(0, 0, -1), material=material("white", unlit=True))
    body = replace(body, ior=1.0, attenuation_color="#60c0ff", attenuation_distance=2)
    red, green, blue, _ = shown(kept, white, plane(1, 1, material=body)).pixel(32, 32)
    assert (red, green, blue) == pytest.approx((0x60, 0xC0, 0xFF), abs=4)


def test_light_on_the_back_of_a_leaf_comes_out_at_its_front(needs_device):
    kept, back = World(SIZE, SIZE), directional_light((0, 0, 1), intensity=WHITE / 2)
    assert shown(kept, plane(1, 1), back).pixel(32, 32)[:3] == (0, 0, 0)
    assert shown(kept, plane(1, 1, material=material(diffuse_transmission=1)), back).pixel(32, 32)[0] > 100


def test_a_shine_is_drawn_out_the_way_it_is_told(needs_device):
    kept, near = World(SIZE, SIZE), point_light((0, 0, 2), intensity=lumens(0.02 * WHITE, 2))

    def away(**look):
        """How bright brushed metal is to the right of the middle of its shine, above it, and up to the right of it."""
        brushed = material("#cccccc", metallic=1.0, roughness=0.2, **look)
        image = shown(kept, plane(9, 9, material=brushed), near)
        return [image.pixel(*at)[0] for at in ((43, 32), (32, 20), (40, 23), (40, 40))]

    across, up, *_ = away()
    assert across == pytest.approx(up, abs=4)
    across, up, *_ = away(anisotropy=0.7)
    assert across > up + 40
    # Drawn out less, it is spread less thin.
    assert away(anisotropy=0.35)[0] > across + 20
    across, up, *_ = away(anisotropy=0.7, anisotropy_rotation="90deg")
    assert up > across + 40
    # Anticlockwise from the way the texture runs, which is to the right.
    *_, rising, falling = away(anisotropy=0.7, anisotropy_rotation="45deg")
    assert rising > falling + 40


def test_velvet_shines_along_its_edge(needs_device):
    kept, black = World(SIZE, SIZE), material("black", roughness=1.0)
    lit = point_light((0, 0, 40), intensity=lumens(WHITE, 40))
    bare = shown(kept, sphere(0.9, material=black), lit)
    fibres = replace(black, sheen_color="#0000ff", sheen_roughness=0.5)
    velvet = shown(kept, sphere(0.9, material=fibres), lit)
    gained = [velvet.pixel(x, 32)[2] - bare.pixel(x, 32)[2] for x in (32, 32 + 24)]
    assert gained[1] > gained[0] + 10
    assert velvet.pixel(56, 32)[0] <= bare.pixel(56, 32)[0]
    # The rougher the fibres, the further in from the edge they shine.
    rougher = shown(kept, sphere(0.9, material=replace(fibres, sheen_roughness=1.0)), lit)
    assert rougher.pixel(32, 32)[2] > velvet.pixel(32, 32)[2] + 10


def left_half(color="white", size=64):
    """A square drawing whose left half is of a colour and whose right half is black."""
    drawing = Graphics(size, size)
    drawing.clear("black")
    drawing.no_stroke()
    drawing.fill(color)
    drawing.rect(0, 0, size / 2, size)
    return drawing


def test_a_coat_is_drawn_on_half_a_surface_and_shines_there_alone(needs_device):
    kept = World(SIZE, SIZE)
    near = point_light((0, 0, 1.5), intensity=lumens(0.05 * WHITE, 1.5))
    board = material("#444", roughness=1.0, specular=0.0)

    def columns(look):
        image = shown(kept, plane(2, 2, material=look), near)
        return [image.pixel(x, 32)[0] for x in range(SIZE)]

    coated = replace(board, clearcoat=1, clearcoat_roughness=0.3)
    bare, whole = columns(board), columns(coated)
    for size in (64, 16):
        # A drawing lies over the whole surface whatever size it is, beside one of another size too.
        half = columns(replace(coated, clearcoat_texture=texture(left_half(size=size)),
                               transmission=0, transmission_texture=texture(left_half())))
        assert half[:30] == pytest.approx(whole[:30], abs=2) and half[35:] == pytest.approx(bare[35:], abs=2)
    assert whole[31] > bare[31] + 30


def test_two_amounts_of_one_map_are_drawn_at_any_two_sizes(needs_device):
    kept = World(SIZE, SIZE)

    def seen(rough, metal):
        return shown(kept, plane(2, 2, material=material("#888", roughness_texture=left_half(size=rough),
                                                         metallic_texture=left_half(size=metal))), FRONT)

    alike = seen(64, 64)
    for sizes in ((64, 16), (16, 64)):
        other = seen(*sizes)
        for x in (1, 12, 24, 40, 52, 62):
            for y in (1, 30, 62):
                assert other.pixel(x, y) == pytest.approx(alike.pixel(x, y), abs=2)


def test_a_film_turns_its_colour_with_its_thickness_as_it_is_drawn(needs_device):
    kept = World(SIZE, SIZE)
    around = Graphics(64, 32)
    around.clear("white")

    def seen(x, **film):
        """The colour of a mirror before white surroundings, which is that of its film."""
        look = material("#d0d0d0", metallic=1, roughness=0.05, iridescence_ior=1.33, **film)
        for each in (kept, World(SIZE, SIZE)):
            each.render(scene(plane(2, 2, material=look), camera(orthographic=2.0), background="#000000", tonemap="none",
                              environment=around))
        assert kept.image().rgba8() == each.image().rgba8()
        return kept.image().pixel(x, 32)[:3]

    thick, thin = (seen(8, iridescence=1, iridescence_thickness=each) for each in (560, 280))
    assert max(abs(one - other) for one, other in zip(thick, thin)) > 25
    halves = left_half()
    halves.fill("#808080")
    halves.rect(32, 0, 32, 64)
    for x, want in ((8, thick), (56, thin)):
        assert seen(x, iridescence_thickness=560, iridescence_thickness_texture=halves) == pytest.approx(want, abs=3)
