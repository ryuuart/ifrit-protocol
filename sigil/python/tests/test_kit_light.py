"""The kit's light for a world: a studio's lamps, its ground and what it leaves to the sketch."""

import math

import pytest

from sigil import kit
from sigil.world import World, camera, material, sphere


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
    # Seen from above, the key comes from the left and in front, so the shadow lies to the right of the body and behind it.
    along = [image.pixel(48 + step, 48 - step)[0] for step in range(0, 46)]
    ground, dark = along[-1], min(along[14:])
    between = [value for value in along[along.index(dark, 14):] if dark + 4 < value < ground - 4]
    assert dark < ground - 25
    assert len(between) >= 3
