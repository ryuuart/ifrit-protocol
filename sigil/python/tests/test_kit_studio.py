"""The kit's studio: its lamps, what is mirrored of them, the ground and what it leaves to the sketch."""

import math
from dataclasses import replace

import pytest

from sigil import kit, shapes
from sigil.kit import LIGHT_PANELS, LightPanel
from sigil.signals import signal
from sigil.solids import lathe
from sigil.testing import mount
from sigil.world import World, camera, cuboid, directional_light, material, model, plane, scene, sphere

SIDE = LightPanel("-60deg", "20deg", 5, 1.6, 3, "#ff0000", 3000)
OVERHEAD = LightPanel("150deg", "80deg", 4, 3, 1, "#00ff00", 2000)


def seen(made, wide=96, high=96):
    world = World(wide, high)
    world.render(made)
    return world.image()


def middle_of(image, where):
    """The middle of what is bright, each place counted as much as it is."""
    lights = {(x, y): max(image.pixel(x, y)[:3]) for x in range(image.width) for y in range(image.height)}
    counted = {place: light - where for place, light in lights.items() if light > where}
    return [sum(place[axis] * light for place, light in counted.items()) / sum(counted.values()) for axis in (0, 1)]


# -- the lamps --------------------------------------------------------------------


def test_each_panel_is_a_lamp_that_stands_where_it_says_and_faces_the_subject():
    key, over = kit.studio_lamps({"Side": SIDE, "Overhead": OVERHEAD}, reach=3, target=(0, 1, 0))
    assert key.position == pytest.approx((-15 * math.sin(math.radians(60)) * math.cos(math.radians(20)),
                                          1 + 15 * math.sin(math.radians(20)), 15 * 0.5 * math.cos(math.radians(20))))
    assert key.target == over.target == (0, 1, 0)
    assert (key.width, key.height, over.width, over.height) == pytest.approx((4.8, 9, 9, 3))
    assert SIDE.direction == pytest.approx([(at - middle) / 15 for at, middle in zip(key.position, key.target)])
    assert [lamp.shadows for lamp in kit.studio_lamps()] == [panel.shadows for panel in LIGHT_PANELS.values()]


@pytest.mark.parametrize("reach", (0.5, 40))
def test_a_panel_brings_its_subject_the_light_it_says_whatever_that_reaches(reach, needs_device):
    def lit(lamp):
        return seen(scene(plane(reach / 10, reach / 10, material=material(roughness=1, specular=0)), lamp,
                          camera((0, 0, reach), fov=0.05), ambient_intensity=0, tonemap="none"), 8, 8).pixel(4, 4)[0]

    told = LightPanel(0, 0, 5, 2, 4, illuminance=1500)
    assert lit(kit.studio_lamps({"One": told}, reach=reach)) == pytest.approx(
        lit(directional_light((0, 0, -1), intensity=1500)), abs=1)


# -- what is mirrored -------------------------------------------------------------


@pytest.mark.parametrize("turn", (0, "50deg"))
@pytest.mark.parametrize("panel", (SIDE, OVERHEAD), ids=("side", "overhead"))
def test_the_panorama_shows_a_panel_where_its_lamp_stands_with_its_edges_where_that_ends(panel, turn, needs_device):
    lamp, = kit.studio_lamps({"One": panel}, reach=1, turn=turn)
    around = kit.studio_surroundings({"One": panel}, turn=turn, ceiling="black", wall="black", ground="black")
    # An eye where the subject is, turned to the lamp, sees the panel in the middle, level and upright.
    image = seen(scene(camera((0, 0, 0), lamp.position, fov="60deg"), environment=around, background=around, tonemap="none"), 200, 200)
    unit = 100 / math.tan(math.radians(30)) / panel.distance
    across, up = lamp.width / 2 * unit, lamp.height / 2 * unit
    channel = panel.color.index(1.0)
    for x, y in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        assert image.pixel(int(100 + x * (across - 3)), int(100 + y * (up - 3)))[channel] > 100
        assert max(image.pixel(int(100 + x * (across + 3)), int(100 + y * (up - 3)))[:3]) < 10
        assert max(image.pixel(int(100 + x * (across - 3)), int(100 + y * (up + 3)))[:3]) < 10


def test_the_shine_of_a_lamp_and_what_is_mirrored_of_its_panel_lie_on_one_place_and_turn_together(needs_device):
    def met(turn, **half):
        ball = sphere(1, material=material("white", metallic=1, roughness=0.15))
        made = kit.studio(ball, camera((0, 0, 9), fov=0.25), panels={"One": replace(SIDE, color="white")}, reach=30, turn=turn,
                          ground="black", background="black", **half)
        return middle_of(seen(made), 120)

    places = []
    for turn in (0, "45deg"):
        lamp = met(turn, environment=None, ambient_intensity=0)
        mirrored = met(turn, lamps=None)
        assert lamp == pytest.approx(mirrored, abs=2)
        places.append(lamp)
    # A turn to the right carries both to the right.
    assert places[1][0] > places[0][0] + 10


def test_a_panel_is_mirrored_as_bright_as_its_face_is_up_to_white(needs_device):
    def face(panel, **said):
        around = kit.studio_surroundings({"One": panel}, **said)
        return seen(scene(camera((0, 0, 0), panel.direction, fov=0.05), environment=around, background=around, tonemap="none",
                          exposure=0.3), 8, 8).pixel(4, 4)[0]

    small, large = LightPanel(0, 0, 5, 1, 1, illuminance=30), LightPanel(0, 0, 5, 2, 2, illuminance=30)
    assert face(small) > face(large) > face(replace(large, illuminance=15)) > 0
    # What is brighter than white is as white as white.
    assert face(replace(small, illuminance=9000)) == face(replace(small, illuminance=4000))
    # Another white is another scale, on which a panel that is no brighter than it shows as it did.
    assert face(large, white=5200) == pytest.approx(face(large), abs=2)


def test_what_a_mirror_sees_below_is_the_ground():
    def drawn(**said):
        return kit.studio(**said).environment.texture

    assert drawn(ground="#336699") is not drawn()
    assert drawn(floor=0) is drawn()


# -- the whole and its parts ------------------------------------------------------


def test_a_panel_that_is_left_out_is_gone_from_the_lamps_and_from_the_panorama():
    fewer = {name: panel for name, panel in LIGHT_PANELS.items() if name != "Key"}
    assert len(kit.studio(panels=fewer).lights) == len(kit.studio().lights) - 1
    assert kit.studio(panels=fewer).environment.texture is not kit.studio().environment.texture
    assert kit.studio(panels={}).lights == () and kit.studio(panels={}).environment is not None


def test_each_half_of_a_studio_is_left_out_or_given_in_its_place_or_asked_for_alone():
    lamps, around = kit.studio_lamps(turn="20deg"), kit.studio_surroundings(turn="20deg")
    both = kit.studio(turn="20deg")
    assert [*both.lights] == lamps
    assert (both.environment.texture, both.environment.rotation) == (around.texture, pytest.approx(math.radians(20)))
    unlit, unmirrored = kit.studio(lamps=None), kit.studio(environment=None)
    assert unlit.lights == () and unlit.environment is not None
    assert len(unmirrored.lights) == len(LIGHT_PANELS) and unmirrored.environment is None
    own = kit.studio(lamps=directional_light(), environment=around)
    assert len(own.lights) == 1 and own.environment is around


def test_a_studio_that_is_described_again_is_given_the_drawing_it_had():
    assert kit.studio().environment.texture is kit.studio(turn=1).environment.texture


def test_a_studio_in_a_function_turns_its_lamps_and_its_panorama_with_a_signal(needs_device):
    turn, made = signal(0.0), {}

    def page():
        made["lamp"], = kit.studio_lamps({"Side": SIDE}, reach=1, turn=turn)
        made["around"] = kit.studio_surroundings({"Side": SIDE}, turn=turn)
        return kit.studio(sphere(1), camera((0, 0, 6)), panels={"Side": SIDE}, turn=turn, width=40, height=40)

    def stands():
        x, _, z = made["lamp"].position
        x, z = (part() if callable(part) else part for part in (x, z))
        return math.degrees(math.atan2(x, z)), math.degrees(made["around"]().rotation)

    with mount(page, size=(40, 40)):
        assert stands() == pytest.approx((-60, 0))
        turn.set(math.radians(90))
        assert stands() == pytest.approx((30, 90))


def test_a_studio_has_a_ground_only_where_it_is_told_how_high_and_takes_what_a_scene_does():
    assert len(kit.studio(sphere(1)).objects) == 1
    ground, = kit.studio(floor=-1.5).objects
    assert ground.position == (0, -1.5, 0)
    assert (kit.studio().tonemap, kit.studio(tonemap="aces", exposure=2).tonemap) == ("neutral", "aces")


def test_what_a_studio_cannot_be_made_of_is_refused_by_name():
    for reach in (0, -1, math.nan, math.inf):
        with pytest.raises(ValueError, match="studio"):
            kit.studio(reach=reach)
    with pytest.raises(ValueError, match="a light panel's width is more than 0, not 0"):
        LightPanel(0, 0, 5, 0, 1)
    with pytest.raises(ValueError, match="illuminance"):
        replace(SIDE, illuminance=-1)
    with pytest.raises(TypeError, match="a mapping of a name to each LightPanel"):
        kit.studio(panels=[SIDE])
    with pytest.raises(ValueError, match="'white' is more than 0"):
        kit.studio_surroundings(white=0)


# -- how a subject looks in it ----------------------------------------------------


def shaded(body, **said):
    """How much darker each place of the ground is for a body over it, seen from above, fifty pixels to a unit."""
    view = camera((0, 12, 0.01), (0, 0, 0), orthographic=4)
    bare, under = (seen(kit.studio(*things, view, reach=1, floor=0, **said), 200, 200) for things in ((), (body,)))
    return {(x, y): bare.pixel(x, y)[0] - under.pixel(x, y)[0] for x in range(200) for y in range(200)}


def test_a_body_in_a_studio_throws_a_shadow_with_a_soft_edge_on_its_ground(needs_device):
    lost = shaded(sphere(0.5, position=(0, 0.6, 0), material=material("#222222")))
    # The key comes from in front and from the left, so the shadow lies behind the body and to the right.
    behind = [lost[at, 200 - at] for at in range(130, 200)]
    assert max(behind) > 40 and behind[-1] < 10
    assert len([dark for dark in behind if 10 < dark < max(behind) - 4]) >= 6


def test_a_shadow_in_a_studio_falls_where_the_line_from_the_lamp_through_the_body_meets_the_ground(needs_device):
    key = {"Key": LIGHT_PANELS["Key"]}
    (x, y, z), = (lamp.position for lamp in kit.studio_lamps(key, reach=1))
    beyond = 0.9 / (y - 0.9)
    lost = shaded(sphere(0.3, position=(0, 0.9, 0), material=material("#222222")), panels=key)
    # The body is over the middle, and its shadow clear of it.
    shadow = {place: dark for place, dark in lost.items() if dark > 15 and place[1] < 76}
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
    # A speck is darker than what is on both sides of it, along a line or down one, where all three are of the body.
    specks = [min(before, after) - here for down in range(4, 196) for across in range(4, 196)
              for here, before, after in ((light[down][across], light[down][across - 4], light[down][across + 4]),
                                          (light[down][across], light[down - 4][across], light[down + 4][across]))
              if 128 not in light[down][across - 4:across + 5] and 128 not in (row[across] for row in light[down - 4:down + 5])]
    assert len(specks) > 20000
    assert max(specks) < 10


def test_a_studio_shows_a_face_that_is_turned_to_the_viewer_in_the_colour_it_was_given(needs_device):
    for lean in (0, math.radians(14)):
        shown = World(64, 64)
        shown.render(kit.studio(cuboid(1.6, 1.6, 0.4, rotation=(-lean, 0, 0), material=material(kit.PALETTE.warm, roughness=0.5)),
                                camera((0, 0, 6), fov=0.3), reach=1.2, floor=-1.2))
        red, green, blue = shown.image().pixel(32, 32)[:3]
        assert red > 205 and max(green, blue) < 70
