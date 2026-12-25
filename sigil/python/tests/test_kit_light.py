"""The kit's light for a world: a studio's lamps, its ground and what it leaves to the sketch."""

import math

import pytest

from sigil import kit, shapes
from sigil.solids import lathe
from sigil.world import World, camera, cuboid, material, model, sphere


def test_a_studio_lights_a_subject_of_any_size_alike():
    def delivered(reach):
        key, _ = kit.studio(reach=reach).lights
        return key.intensity / sum(part * part for part in key.position), key.radius / math.hypot(*key.position)

    assert delivered(0.5) == pytest.approx(delivered(2)) and delivered(40) == pytest.approx(delivered(2))
    for reach in (0, -1, math.nan, math.inf):
        with pytest.raises(ValueError, match="studio"):
            kit.studio(reach=reach)


def test_a_studio_has_a_ground_only_where_it_is_told_how_high_and_takes_what_a_scene_does():
    assert len(kit.studio(sphere(1)).objects) == 1
    ground, = kit.studio(floor=-1.5).objects
    assert ground.position == (0, -1.5, 0)
    assert (kit.studio().tonemap, kit.studio(tonemap="aces", exposure=2).tonemap) == ("neutral", "aces")
    assert kit.studio().environment == kit.studio().environment is not None
    assert kit.studio(environment=None).environment is None


def test_a_body_in_a_studio_throws_a_shadow_with_a_soft_edge_on_its_ground(needs_device):
    shown = World(96, 96)
    shown.render(kit.studio(sphere(0.5, position=(0, 0.9, 0), material=material("#222222")),
                            camera((0, 12, 0.01), (0, 0, 0), orthographic=5), reach=1, floor=0))
    image = shown.image()
    # Seen from above, the key comes from in front and a little to the left, so the shadow lies behind the body and to the right.
    across = [image.pixel(x, 28)[0] for x in range(96)]
    ground, dark = min(across[20], across[90]), min(across[40:80])
    between = [value for value in across[across.index(dark):90] if dark + 4 < value < ground - 4]
    assert dark < ground - 20
    assert len(between) >= 3


def test_a_shadow_in_a_studio_falls_where_the_line_from_the_lamp_through_the_body_meets_the_ground(needs_device):
    room = kit.studio(sphere(0.3, position=(0, 0.9, 0), material=material("#222222")),
                      camera((0, 12, 0.01), (0, 0, 0), orthographic=4), reach=1, floor=0)
    x, y, z = room.lights[0].position
    beyond = 0.9 / (y - 0.9)
    shown = World(200, 200)
    shown.render(room)
    image = shown.image()
    # Seen from above, fifty pixels to a unit, the shadow is clear of the body, which is over the middle.
    ground = image.pixel(5, 5)[0]
    lost = {(across, down): ground - image.pixel(across, down)[0] for across in range(200) for down in range(76)}
    shadow = {place: dark for place, dark in lost.items() if dark > 15}
    falls = [sum((place[axis] + 0.5) * dark for place, dark in shadow.items()) / sum(shadow.values()) / 50 - 2 for axis in (0, 1)]
    assert falls == pytest.approx([-x * beyond, -z * beyond], abs=0.1)


def test_a_round_body_in_a_studio_has_no_specks_of_its_own_shadow_where_the_light_grazes_it(needs_device):
    vase = lathe(shapes.curve([(0.36, 0.95), (0.5, 0.6), (0.66, 0.2), (0.48, -0.3), (0.22, -0.65), (0.36, -0.95)]))
    shown = World(200, 200)
    shown.render(kit.studio(model(vase, rotation=(math.radians(14), math.radians(-35), 0),
                                  material=material("#f4f2ed", roughness=0.7, double_sided=True)),
                            camera((0.2, 4, 11.5), (0.2, 0.5, 0), orthographic=1), reach=4.4, background="#808080"))
    image = shown.image()
    light = [[image.pixel(across, down)[0] for across in range(200)] for down in range(200)]
    # A speck is darker than what is on both sides of it, along a line or down one.
    specks = [min(before, after) - here for down in range(4, 196) for across in range(4, 196)
              for here, before, after in ((light[down][across], light[down][across - 4], light[down][across + 4]),
                                          (light[down][across], light[down - 4][across], light[down + 4][across]))]
    assert max(specks) < 10


def test_a_studio_shows_a_face_that_is_turned_to_the_viewer_in_the_colour_it_was_given(needs_device):
    for lean in (0, math.radians(14)):
        shown = World(64, 64)
        shown.render(kit.studio(cuboid(1.6, 1.6, 0.4, rotation=(-lean, 0, 0), material=material(kit.PALETTE.warm, roughness=0.5)),
                                camera((0, 0, 6), fov=0.3), reach=1.2, floor=-1.2))
        red, green, blue = shown.image().pixel(32, 32)[:3]
        assert red > 205 and max(green, blue) < 70
