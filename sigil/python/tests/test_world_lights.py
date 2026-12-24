"""Lights that have a size: a point light and a spot light that shine from a ball, and a rectangle of light."""

import math

import pytest

from sigil.world import (
    World, camera, directional_light, lumens, material, plane, point_light, rect_light, scene, sphere, spot_light,
)
from sigil.world.values import _linear

#: The light in lux under which a white matte surface shows white.
WHITE = 998 * math.pi


def test_a_light_from_a_ball_says_how_large_it_is():
    assert point_light().radius == spot_light().radius == 0.0
    assert "radius" not in point_light()._lower() and "radius" not in spot_light()._lower()
    assert point_light(radius=0.5)._lower() == {**point_light()._lower(), "radius": 0.5}
    assert spot_light(radius=0.5)._lower() == {**spot_light()._lower(), "radius": 0.5}
    assert point_light((1, 2, 3), radius=0.5, range=9, shadows=True).describe() == (
        "point light at (1 2 3) #ffffff 1e+06 lumens from a ball of radius 0.5 reaching 9 casting shadows")
    assert "lumens from a ball of radius 0.5 whole within" in spot_light(radius=0.5).describe()
    for made in (point_light, spot_light):
        for refused in (-1, math.nan, math.inf):
            with pytest.raises(ValueError, match="'radius' takes"):
                made(radius=refused)


def test_a_rectangle_of_light_is_a_light_of_a_scene():
    window = rect_light((0, 2, 3), (0, 1, 0), width=2, height=0.5, color="#ffeecc", intensity=5000, range=8)
    assert scene([window]).lights == (window,)
    assert window.describe() == ("rectangle of light 2 by 0.5 at (0 2 3) toward (0 1 0) #ffeecc 5000 lumens reaching 8")
    assert window._lower() == {
        "kind": "rect", "position": (0.0, 2.0, 3.0), "target": (0.0, 1.0, 0.0), "width": 2.0, "height": 0.5,
        "color": pytest.approx((1.0, 238 / 255, 204 / 255, 1.0)), "intensity": 5000.0, "range": 8.0,
    }
    for name in ("width", "height"):
        for refused in (0, -1, math.nan):
            with pytest.raises(ValueError, match=name):
                rect_light(**{name: refused})
    with pytest.raises(ValueError, match="a light's range is more than 0"):
        rect_light(range=0)
    with pytest.raises(ValueError, match="toward a target that is not where it stands"):
        rect_light((1, 1, 1), (1, 1, 1))


def test_what_measures_no_light_is_refused_by_name():
    size = dict(width=2, height=1)
    for made in (point_light, spot_light, rect_light, directional_light):
        for refused in (-1, math.nan, math.inf, 1e200):
            with pytest.raises(ValueError, match="'intensity' takes a finite number of lu"):
                made(intensity=refused)
        for refused in (True, "0.5"):
            with pytest.raises(TypeError, match="'intensity' takes a number of lu"):
                made(intensity=refused)
        with pytest.raises(ValueError):
            made(color="no colour")
        with pytest.raises(TypeError, match="a colour is CSS text"):
            made(color=None)
        # More light than any length is long is still light.
        assert made(intensity=1e12).intensity == 1e12
    for made in (point_light, spot_light, rect_light, directional_light):
        for refused in (math.nan, math.inf):
            with pytest.raises(ValueError, match="is three finite numbers"):
                made((refused, 0, 4))
    for far in (math.inf, 1e200, math.nan, 0, -1):
        for given in ({}, size):
            with pytest.raises(ValueError):
                lumens(100, far, **given)
    for lux in (math.nan, -1, math.inf):
        for given in ({}, size):
            with pytest.raises(ValueError, match="'illuminance' takes a finite number of lux"):
                lumens(lux, 4, **given)
    for refused in (-1, math.nan, math.inf):
        with pytest.raises(ValueError, match="'ambient_intensity' takes a finite number of candela"):
            scene(ambient_intensity=refused)


def test_the_lumens_of_a_rectangle_go_out_of_one_face():
    # Far off it is a point that sends its light one way, a quarter of the lumens a point light takes.
    assert lumens(100, 1000, width=2, height=1) == pytest.approx(lumens(100, 1000) / 4, rel=1e-5)
    # Close to, it is all a surface sees, and its light is spread over all of it.
    assert lumens(100, 1e-3, width=2, height=1) == pytest.approx(100 * 2 * 1, rel=1e-2)
    with pytest.raises(ValueError, match="give lumens\\(\\) both"):
        lumens(100, 1, width=2)
    with pytest.raises(ValueError, match="height is more than 0"):
        lumens(100, 1, width=2, height=0)


def shown(world, *things, seen_through=camera(orthographic=2.0)):
    """What a world shows of things on black with no light but their own, held to what one made afresh shows."""
    seen = scene(*things, seen_through, ambient_intensity=0.0, background="#000000", tonemap="none")
    fresh = World(world.width, world.height)
    images = []
    for each in (world, fresh):
        each.render(seen)
        images.append(each.image())
    assert images[0].rgba8() == images[1].rgba8()
    return images[0]


def test_a_rectangle_of_light_delivers_the_lux_it_is_stated_in(needs_device):
    kept, matte, near = World(33, 33), plane(9, 9, material=material(roughness=1.0)), camera((0, 0, 3))
    flat = camera(orthographic=2.0)
    for distance in (0.5, 4, 40):
        for width, height, eye in ((2, 1, near), (0.5, 3, near), (2, 1, flat)):
            size = dict(width=width, height=height)
            light = rect_light((0, 0, distance), intensity=lumens(0.4 * WHITE, distance, **size), **size)
            lit = _linear(shown(kept, matte, light, seen_through=eye).pixel(16, 16)[0] / 255)
            assert lit == pytest.approx(0.4, abs=0.03), light.describe()
    # Nothing behind it is lit, and a range ends it.
    full = dict(intensity=lumens(WHITE, 4, width=1, height=1))
    for dark in (rect_light((0, 0, 4), (0, 0, 9), **full), rect_light((0, 0, 4), range=3, **full)):
        assert shown(kept, matte, dark, seen_through=near).pixel(16, 16) == (0, 0, 0, 255)


def test_a_light_from_a_ball_is_mirrored_as_large_as_it_is(needs_device):
    kept, ball = World(64, 64), sphere(0.9, material=material("black", roughness=0.1))

    def bright(light):
        return sum(part > 128 for part in shown(kept, ball, light).rgba8()[::4])

    for made in (point_light, spot_light):
        light = dict(intensity=lumens(WHITE, 3))
        small, large = (bright(made((0, 0, 3), radius=radius, **light)) for radius in (0, 0.6))
        assert large > 2 * small > 0
        assert bright(made((0, 0, 3), **light)) == small


def test_a_rectangle_of_light_is_mirrored_as_wide_and_as_high_as_it_is_and_in_its_colour(needs_device):
    size = dict(width=1.5, height=0.5)
    light = rect_light((0, 0, 1), color="#ff0000", intensity=lumens(WHITE, 1, **size), **size)
    image = shown(World(64, 64), plane(9, 9, material=material(metallic=1.0, roughness=0.05)), light)
    lit = [image.pixel(x, y)[0] > 100 for y in range(64) for x in range(64)]
    across, up = sum(lit[32 * 64:33 * 64]), sum(lit[32::64])
    assert across > 2 * up > 16
    red, green, blue, _ = image.pixel(32, 32)
    assert red > 100 and green == blue == 0
