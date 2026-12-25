"""The scene the engine keeps from frame to frame, driven as the package's own modules will drive it."""

from array import array
import math

import pytest

from sigil import _native, compositor
from sigil._device import device
from sigil.painter import Painter
from sigil.world import (camera, cuboid, directional_light, instances, material, plane, point_light, quaternion, scene,
                         sphere)

SIZE = 48


def described(*things):
    """A described scene as the renderer reads it, in the same view and light each time."""
    lights = [directional_light((-1, -2, -1.5), shadows=True), point_light((3, 4, 5), intensity=60_000)]
    made = scene(*things, *lights, camera((0, 1, 9)), background="#99a", ambient_intensity=300)
    lowered, wears = made._staged(Painter())
    assert wears == {}
    return lowered


def staged(lowered):
    """A kept scene in the setting of a described one, seen through its camera and lit by its lights, and the numbers
    of those."""
    kept = _native.KeptScene()
    kept.set_setting({name: value for name, value in lowered.items() if name not in ("objects", "lights", "camera")})
    seen = kept.mount(None, [("camera", lowered["camera"]), *(("light", light) for light in lowered["lights"])])
    return kept, seen


def body(kept, lowered_object):
    """A body to mount, in a material of its own."""
    return lowered_object["mesh"], *kept.add_materials([lowered_object["material"]]), lowered_object["instances"]


def row(position=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1)):
    return [*position, *rotation, *scale]


def place(kept, *placed):
    """Places things given as pairs of a number and a row."""
    return kept.place(array("Q", [node for node, _ in placed]), array("d", [part for _, row in placed for part in row]))


@pytest.fixture
def world(needs_device):
    return _native.World(device(), SIZE, SIZE)


def shown(world):
    """What a world readied with a scene draws in a frame of the device."""
    node = compositor.Source("world")._native()
    return device().render(node, {"world": world}, SIZE, SIZE, 1.0, 0.0, 0).image()


def shown_kept(world, kept):
    world.stage_kept(kept, {}, SIZE, SIZE)
    return shown(world).rgba8()


def test_a_kept_scene_is_drawn_as_the_described_one_it_comes_to(world):
    red, glass = material("#c33"), material("#3c36")
    lowered = described(sphere(0.6, position=(-1.5, 0, 0), material=red),
                        cuboid(1, 0.5, 2, position=(1, 0.5, 0), rotation=quaternion(0.3, 4.0, -7.5), material=glass),
                        instances(sphere(0.3), [(-0.5, -1, 0), (0.5, -1, 0)]))
    objects = lowered["objects"]
    world.stage(lowered, {}, SIZE, SIZE)
    expected = shown(world).rgba8()

    kept, seen = staged(lowered)
    # The last is mounted first, in a group of its own, and all of it is put right afterwards.
    group, last = kept.mount(None, [[body(kept, objects[2])]])
    first, second = kept.mount(None, [body(kept, objects[1]), body(kept, objects[1])])
    assert len(kept) == 7
    kept.order(None, [*seen, first, second, group])
    writes = [(first, "mesh", objects[0]["mesh"]), (first, "material", body(kept, objects[0])[1]),
              (last, "instances", None), (last, "instances", objects[2]["instances"])]
    assert kept.set(writes) == []
    # Three turns are the rotation a quaternion of the same three is, and a group carries what it holds.
    assert place(kept, (first, row((-1.5, 0, 0))), (second, row((1, 0.5, 0), (0.3, 4.0, -7.5))),
                 (group, row((0, -3, 0), scale=(2, 2, 2))), (last, row((0, 1.5, 0), scale=(0.5, 0.5, 0.5)))) == []
    turned = shown_kept(world, kept)
    assert max(abs(one - other) for one, other in zip(turned, expected)) <= 2
    quaternions = array("d", [part for item in objects[:2]
                              for part in (*item["translation"], *item["rotation"], *item["scale"])])
    assert kept.place(array("Q", [first, second]), quaternions) == []
    assert shown_kept(world, kept) == expected


def test_a_frame_of_a_kept_scene_costs_what_was_written(world):
    lowered = described(*(sphere(0.2, key=str(index)) for index in range(100)))
    kept, _ = staged(lowered)
    nodes = kept.mount(None, [body(kept, item) for item in lowered["objects"]])
    assert place(kept, *((node, row((index % 10 - 4.5, index // 10 - 4.5, 0))) for index, node in enumerate(nodes))) == []
    before = shown_kept(world, kept)
    counts = world.counts()
    assert (counts["meshes"], counts["painted"]) == (1, 100)

    assert shown_kept(world, kept) == before
    assert world.counts() == counts
    place(kept, (nodes[45], row((0, 0, 2))))
    assert shown_kept(world, kept) != before
    assert world.counts() == {**counts, "placed": counts["placed"] + 1, "measured": counts["measured"] + 1}


def test_a_thing_let_go_is_told_and_stops_no_other(world):
    lowered = described(sphere(0.5), sphere(0.5))
    kept, _ = staged(lowered)
    gone, stays = kept.mount(None, [body(kept, item) for item in lowered["objects"]])
    kept.release([gone])
    assert place(kept, (gone, row()), (stays, row((1, 0, 0)))) == [gone]
    assert kept.set([(gone, "mesh", ("sphere", 1.0)), (stays, "mesh", ("sphere", 1.0))]) == [gone]
    ball = described(sphere(1, position=(1, 0, 0)))
    world.stage(ball, {}, SIZE, SIZE)
    expected = shown(world).rgba8()
    assert shown_kept(world, kept) == expected


def test_what_a_kept_scene_wears_is_given_as_a_described_one_s_is(world):
    red = _native.Image.from_rgba8(1, 1, bytes((255, 0, 0, 255)))
    lowered = described(plane(30, 30, material=material(unlit=True)))
    kept, _ = staged(lowered)
    made = lowered["objects"][0]["material"]
    node, = kept.mount(None, [body(kept, {**lowered["objects"][0], "material": {**made, "texture": "page"}})])
    with pytest.raises(ValueError, match=f"node {node} is textured with 'page', which has been given no pixels"):
        shown_kept(world, kept)
    world.stage_kept(kept, {"page": red}, SIZE, SIZE)
    assert shown(world).rgba8()[:4] == bytes((255, 0, 0, 255))
    both, = kept.add_materials([{**made, "texture": "page", "normal_texture": "page"}])
    kept.set([(node, "material", both)])
    with pytest.raises(ValueError, match="the texture 'page' is worn both as colour and as a map of numbers"):
        world.stage_kept(kept, {"page": red}, SIZE, SIZE)


def test_what_cannot_be_is_refused_whole_and_says_what():
    kept = _native.KeptScene()
    lowered = described(sphere(1))
    ball = body(kept, lowered["objects"][0])
    group, held, alone = kept.mount(None, [[ball], ball])
    with pytest.raises(ValueError, match=f"node {held} takes a position"):
        place(kept, (alone, row((1, 0, 0))), (held, row((math.nan, 0, 0))))
    with pytest.raises(ValueError, match="nine numbers a thing, or ten with a rotation of four, not 8 for 1"):
        kept.place(array("Q", [alone]), array("d", [0.0] * 8))
    with pytest.raises(ValueError, match="'colour' is not a property of a thing: use mesh, material, instances, light, camera, visible, cast_shadow or receive_shadow"):
        kept.set([(alone, "colour", "red")])
    made = lowered["objects"][0]["material"]
    with pytest.raises(ValueError, match=f"material {ball[1]} has a roughness of 2"):
        kept.set_materials([(ball[1], {**made, "roughness": 2.0})])
    with pytest.raises(ValueError, match="material 2 of those added has a roughness of 2"):
        kept.add_materials([made, {**made, "roughness": 2.0}])
    with pytest.raises(ValueError, match=f"node {alone}"):
        kept.mount(alone, [ball])
    with pytest.raises(ValueError, match=f"node {alone}"):
        kept.order(None, [group])
    with pytest.raises(TypeError, match="a thing to mount is a body"):
        kept.mount(None, [("sphere", 1.0)])
    endless = []
    endless.append(endless)
    with pytest.raises(ValueError, match="200 deep in each other at the most"):
        kept.mount(None, endless)
    with pytest.raises(ValueError, match="exposure"):
        kept.set_setting({"background": (0, 0, 0, 1), "ambient": lowered["ambient"], "exposure": 0.0, "bloom": None,
                          "tonemap": "tony"})
    with pytest.raises(ValueError, match="a kept scene's setting has no 'objects': what stands in the scene is mounted"):
        kept.set_setting(lowered)
    kept.release([group])
    with pytest.raises(ValueError, match=f"node {held}"):
        kept.release([held])
    assert len(kept) == 1


def test_a_material_is_written_once_for_all_that_wear_it(world):
    lowered = described(*(sphere(0.4, position=(index - 1.5, 0, 0)) for index in range(4)))
    kept, _ = staged(lowered)
    objects = lowered["objects"]
    made = objects[0]["material"]
    shared, = kept.add_materials([made])
    nodes = kept.mount(None, [(item["mesh"], shared, None) for item in objects])
    place(kept, *((node, row(item["translation"])) for node, item in zip(nodes, objects)))
    shown_kept(world, kept)
    counts = world.counts()
    assert counts["painted"] == 1

    red = {**made, "color": (1.0, 0.0, 0.0, 1.0), "roughness": 0.2}
    assert kept.set_materials([(shared, red)]) == []
    found = shown_kept(world, kept)
    assert world.counts() == {**counts, "painted": counts["painted"] + 1}
    world.stage({**lowered, "objects": [{**item, "material": red} for item in objects]}, {}, SIZE, SIZE)
    assert shown(world).rgba8() == found

    # Let go of, it stays on those that wear it, and is no longer one to write or to wear.
    kept.release_materials([shared])
    assert shown_kept(world, kept) == found
    assert kept.set_materials([(shared, made)]) == [shared]
    with pytest.raises(ValueError, match=f"material {shared} is not of this scene"):
        kept.mount(None, [(objects[0]["mesh"], shared, None)])
    assert shown_kept(world, kept) == found


def test_an_image_goes_on_being_worn_when_the_first_to_wear_it_leaves(world):
    red = _native.Image.from_rgba8(1, 1, bytes((255, 0, 0, 255)))

    def stage(*keys):
        made = scene(*(plane(2, 2, key=key, material=material(color_texture=red, unlit=True)) for key in keys), camera((0, 0, 5)))
        world.stage(*made._staged(Painter()), SIZE, SIZE)
        return shown(world).rgba8()

    both = stage("first", "second")
    counts = world.counts()
    assert stage("second") == both
    assert world.counts() == counts


def test_a_light_and_a_camera_are_mounted_and_written_as_a_body_is(world):
    def lowered(turn, height):
        # A point of the group's space, which is turned about y, in the scene's.
        def carried(x, y, z):
            return (x * math.cos(turn) + z * math.sin(turn), y, z * math.cos(turn) - x * math.sin(turn))

        made = scene(cuboid(1, 2, 1), point_light(carried(2, 1, 3), intensity=90_000), camera(carried(0, height, 9)))
        return made._staged(Painter())[0]

    first = lowered(0.0, 1.0)
    kept, (eye, lamp) = staged(first)
    kept.mount(None, [body(kept, first["objects"][0])])
    rig, = kept.mount(None, [[]])
    kept.order(rig, [eye, lamp])
    before = shown_kept(world, kept)
    counts = world.counts()
    assert counts["lights"] == 1
    for turn, height in ((0.0, 1.0), (0.4, 1.0), (0.4, 3.0)):
        assert place(kept, (rig, row(rotation=(0, turn, 0)))) == []
        assert kept.set([(eye, "camera", {**first["camera"], "position": (0, height, 9)})]) == []
        world.stage(lowered(turn, height), {}, SIZE, SIZE)
        expected = shown(world).rgba8()
        found = shown_kept(world, kept)
        assert max(abs(one - other) for one, other in zip(found, expected)) <= 1
        assert (found == before) == (turn == 0.0)

    counts = world.counts()
    dim = {**first["lights"][0], "intensity": 10_000.0}
    assert kept.set([(lamp, "light", dim)]) == []
    assert shown_kept(world, kept) != found
    assert world.counts() == {**counts, "lights": counts["lights"] + 1}

    other, = kept.mount(None, [("camera", {**first["camera"], "position": (0, 0, 4)})])
    with pytest.raises(ValueError, match="the scene has 2 cameras"):
        world.stage_kept(kept, {}, SIZE, SIZE)
    kept.look_through(other)
    assert shown_kept(world, kept) != found
    with pytest.raises(ValueError, match=f"node {lamp} is a light, and a scene is seen through a camera"):
        kept.look_through(lamp)
    with pytest.raises(ValueError, match=f"node {lamp} is a light, which is placed by its own position"):
        place(kept, (lamp, row()))
