import math

import pytest

import sigil
from sigil import Session, kit, sketch, world
from sigil.compositor import source, stack
from sigil.world import (
    Mesh, bent, box, camera, dodecahedron, facing, group, lamp, lathe, material, parametric, relief,
    scene, sheet, sphere, sun, texture, turn,
)


def test_a_scene_is_values_with_objects_told_apart_by_key_or_place():
    made = scene(
        sheet(4, 3, texture="page", key="card"),
        [sphere(1, at=(2, 0, 0)), None, sun((0, -1, 0))],
        lamp((1, 2, 3)),
        camera((0, 1, 8), fov=math.radians(30)),
        background="#102030", bloom=0.2, tonemap="aces",
    )
    assert made._keys() == ["card", "#1"]
    assert [type(light).__name__ for light in made.lights] == ["Sun", "Lamp"]
    assert made.camera.position == (0.0, 1.0, 8.0)
    assert made._surfaces() == {"page"}
    assert made.describe().splitlines() == [
        "scene background #102030, ambient #ffffff 80, tonemap aces, bloom 0.2",
        "camera at (0 1 8) toward (0 0 0) fov 30deg",
        "sun along (0 -1 0) #ffffff 10000 lux",
        "lamp at (1 2 3) #ffffff 1e+06 lumens reaching 20",
        "object card: rectangle 4 by 3 at (0 0 0)",
        "  #ffffff, wearing surface page, metallic 0 roughness 0.5",
        "object #1: sphere 1 at (2 0 0)",
        "  #ffffff, metallic 0 roughness 0.5",
    ]
    lowered = made._lower()
    assert lowered["objects"][0]["material"]["texture"] == "drawing surface page x1"
    assert lowered["background"] == pytest.approx((16 / 255, 32 / 255, 48 / 255, 1.0))

    with pytest.raises(ValueError, match="two objects in the scene are keyed 'a'"):
        scene(sheet(1, 1, key="a"), sheet(1, 1, key="a"))
    with pytest.raises(TypeError, match="made of objects, lights and a camera"):
        scene("page")
    with pytest.raises(ValueError, match="'filmic' is not a tonemap"):
        scene(tonemap="filmic")
    with pytest.raises(TypeError, match="a picture has no size of its own"):
        texture(sigil.Picture())


def test_turns_and_shapes_are_what_their_words_say():
    # A quarter turn about y carries the right of a sheet straight away
    # from the viewer; turns about x, y and z are made in that order.
    x, y, z, w = turn(0, math.pi / 2, 0)
    assert (x, y, z, w) == pytest.approx((0, math.sqrt(0.5), 0, math.sqrt(0.5)))
    assert turn(about=(0, 2, 0), angle=math.pi / 2) == pytest.approx((x, y, z, w))
    assert turn(math.pi / 2, math.pi / 2, 0) == pytest.approx((0.5, 0.5, -0.5, 0.5))

    # A bent sheet is as wide along its curve as a flat one, and its edges
    # go away from the viewer when the angle is positive.
    kind, positions, normals, uvs, indices = bent(2.0, 1.0, math.pi, columns=8).mesh._lower()
    assert kind == "triangles" and len(positions) == 18 and len(indices) == 8 * 6
    radius = 2.0 / math.pi
    assert positions[0] == pytest.approx((-radius, 0.5, -radius))
    assert positions[4] == pytest.approx((0.0, 0.5, 0.0))
    assert normals[0] == pytest.approx((-1.0, 0.0, 0.0), abs=1e-9)
    assert uvs[0] == (0.0, 0.0) and uvs[-1] == (1.0, 1.0)
    assert bent(2.0, 1.0, 0.0).mesh.kind == "rectangle"

    # A relief with no depth faces the viewer everywhere, and a mesh
    # given without normals faces the way its triangles are wound.
    _, positions, normals, _, _ = relief(2, 2, lambda u, v: 0.0, columns=2, rows=2).mesh._lower()
    assert positions[0] == (-1.0, 1.0, 0.0) and all(normal == pytest.approx((0, 0, 1)) for normal in normals)
    _, _, normals, _, _ = Mesh.triangles([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [0, 1, 2])._lower()
    assert normals == [(0.0, 0.0, 1.0)] * 3
    with pytest.raises(ValueError, match="whole triangles over its 3 points"):
        Mesh.triangles([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [0, 1, 5])

    # A lathe sweeps its profile about y with the outside away from the
    # axis; a surface faces the side from which u runs right and v down;
    # a solid's faces are flat and face outward.
    _, positions, normals, uvs, indices = lathe([(1, 0), (1, 2)], segments=4).mesh._lower()
    assert positions[0] == pytest.approx((1, 0, 0)) and positions[1] == pytest.approx((0, 0, 1))
    assert normals[0] == pytest.approx((1, 0, 0)) and uvs[0] == (0.0, 1.0) and len(indices) == 4 * 6
    _, positions, normals, _, _ = parametric(lambda u, v: (u, -v, 0.0), columns=2, rows=2).mesh._lower()
    assert all(normal == pytest.approx((0, 0, 1)) for normal in normals)
    _, positions, normals, _, indices = dodecahedron(1.0).mesh._lower()
    assert len(positions) == 12 * 5 and len(indices) == 12 * 3 * 3
    assert all(math.hypot(*point) == pytest.approx(1.0) for point in positions)
    assert all(sum(a * b for a, b in zip(point, normal)) > 0.7 for point, normal in zip(positions, normals))

    # A group places its objects as one body: scaled, turned, then moved.
    arm, hand = group(sphere(1, at=(1, 0, 0), key="arm"), box(1, 1, 1, at=(0, 2, 0)),
                      at=(0, 0, 5), rotate=(0, 0, math.pi / 2), scale=2, key="body")
    assert arm.at == pytest.approx((0, 2, 5)) and arm.scale == (2.0, 2.0, 2.0) and arm.key == "body/arm"
    assert hand.at == pytest.approx((-4, 0, 5)) and hand.key == "body/#1"
    assert hand.rotation == pytest.approx(turn(0, 0, math.pi / 2))
    moved = arm.placed(at=(1, 1, 1), key="elsewhere")
    assert (moved.at, moved.key, moved.scale) == ((1.0, 1.0, 1.0), "elsewhere", arm.scale)

    # A three-point rig is a key in front, a fill across and a light behind.
    key, fill, back = kit.three_point(0.0, math.radians(30))
    assert key.direction == pytest.approx((0, -0.5, -math.cos(math.radians(30))))
    assert fill.direction[0] < 0 and back.direction[2] > 0

    # A camera that faces a height sees exactly that height at its target.
    seen = facing(4.0, fov=math.radians(90))
    assert seen.position == pytest.approx((0.0, 0.0, 2.0))

    # A material given with changes is that material, changed.
    steel = material("#888888", metallic=1.0)
    assert box(1, 1, 1, material=steel, roughness=0.1).material.describe() == "#888888, metallic 1 roughness 0.1"


def flat(*things, **settings):
    """A scene seen with no perspective and no tonemap, two units from bottom to top."""
    return scene(*things, camera(orthographic=2.0), tonemap="none", **settings)


def test_a_world_wears_what_the_sketch_drew(needs_device):
    @sketch(size=(64, 64), background="#0000ff")
    class Worn:
        def draw(self, pen):
            pen.background("#ff0000")
            pen.no_stroke()
            pen.fill("#00ff00")
            pen.rect(0, 0, 32, 32)

        def world(self, ctx):
            return flat(sheet(1, 1, texture="canvas", unlit=True))

    frame = Session(Worn).frame(0.0)
    # The canvas is on the sheet, so it is not also laid over the frame.
    assert str(frame.composition).splitlines() == ["stack", "  solid #0000ffff", "  source world"]
    assert frame.needs_device
    assert "surface canvas" in frame.transcript() and "object #0: rectangle 1 by 1" in frame.transcript()
    image = frame.render()
    # The sheet covers the middle half of the frame with the canvas the
    # right way up, and the frame's background shows around it.
    assert image.pixel(22, 22) == (0, 255, 0, 255)
    assert image.pixel(42, 42) == (255, 0, 0, 255)
    assert image.pixel(4, 4) == (0, 0, 255, 255)
    with pytest.raises(ValueError, match="a world in it, which only a graphics device draws"):
        frame.render("cpu")
    with pytest.raises(ValueError, match="a graphics device renders, not a picture"):
        frame.picture()


def test_a_world_is_a_surface_a_composition_reads(needs_device):
    @sketch(size=(64, 64))
    class Composed:
        def draw(self, pen):
            pen.background("#ffffff")

        def world(self, ctx):
            pen = ctx.pen(8, 8)
            pen.background("#ff0000")
            return flat(sheet(1, 1, texture=pen, unlit=True), background="#000000")

        def compose(self, ctx):
            return stack(source("canvas"), source("world"))

    image = Session(Composed).render(0.0)
    assert image.pixel(32, 32) == (255, 0, 0, 255)
    assert image.pixel(4, 4) == (0, 0, 0, 255)

    with pytest.raises(KeyError, match="wears a surface named 'page' and none was drawn"):
        world.render(flat(sheet(1, 1, texture="page")), {}, 64, 64)


def test_light_falls_on_a_world(needs_device):
    lit = scene(sphere(0.9), sun((1, 0, -0.3), illuminance=8000), camera(orthographic=2.0),
                ambient=0.0, background="#000000", tonemap="none")
    image = world.render(lit, {}, 64, 64)
    assert image.pixel(12, 32)[0] > image.pixel(52, 32)[0] + 60


def test_a_surface_is_lit_as_its_drawings_say(needs_device):
    # A drawing of heights: a white square raised from black ground.
    raised = sigil.Pen(64, 64)
    raised.background("#000000")
    raised.no_stroke()
    raised.fill("#ffffff")
    raised.rect(16, 16, 32, 32)
    slab = sheet(2, 2, relief=raised, relief_depth=6, relief_shoulder=8, roughness=1.0)
    assert slab.material.describe() == ("#ffffff, metallic 0 roughness 1, raised 6 where picture 64 by 64 is white, "
                                        "over a shoulder of 8")
    lit = lambda direction: world.render(  # noqa: E731
        scene(slab, sun(direction, illuminance=1500), camera(orthographic=2.0), ambient=0.0,
              background="#000000", tonemap="none"), {}, 64, 64)
    from_left, from_above = lit((1, 0, -1)), lit((0, -1, -1))
    assert from_left.pixel(16, 32)[0] > from_left.pixel(47, 32)[0] + 40
    assert from_above.pixel(32, 16)[0] > from_above.pixel(32, 47)[0] + 40

    # A drawing of where the surface is metal: its left half. With nothing
    # around it to mirror, metal under a light is the darker half.
    metal = sigil.Pen(2, 2)
    metal.background("#000000")
    metal.no_stroke()
    metal.fill("#ffffff")
    metal.rect(0, 0, 1, 2)
    plated = sheet(2, 2, metallic_texture=metal, roughness=1.0)
    assert plated.material.metallic == 1.0
    image = world.render(scene(plated, sun((0, 0, -1), illuminance=1500), camera(orthographic=2.0), ambient=0.0,
                               background="#000000", tonemap="none"), {}, 64, 64)
    assert image.pixel(56, 32)[0] > image.pixel(8, 32)[0] + 25
    # A map is worked out again only when what it is made from changes.
    (name, (_, first)), = world._kept_maps.items()
    world.render(scene(plated, camera(orthographic=2.0)), {}, 64, 64)
    assert world._kept_maps[name][1] is first


def test_a_picture_that_has_not_changed_is_not_drawn_again(needs_device):
    pen = sigil.Pen(16, 16)
    pen.background("#00ff00")
    worn = texture(pen)
    made = flat(sheet(1, 1, texture=worn, unlit=True))
    world.render(made, {}, 32, 32)
    (name, (_, _, first)), = world._rasters.items()
    world.render(made, {}, 32, 32)
    assert world._rasters[name][2] is first
    # Drawing further on the same picture is a change.
    pen.background("#ff00ff")
    image = world.render(made, {}, 32, 32)
    assert world._rasters[name][2] is not first
    assert image.pixel(16, 16) == (255, 0, 255, 255)
    world.render(flat(), {}, 32, 32)
    assert world._rasters == {} and world._kept_maps == {}
