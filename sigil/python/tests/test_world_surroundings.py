"""What surrounds a scene: light of two colours, and a panorama that lights it, is mirrored in it and is seen."""

import math

import pytest

from sigil import Graphics, Image, Picture, Session, sketch
from sigil.compositor import solid
from sigil.painter import Painter
from sigil.signals import computed, signal
from sigil.world import World, camera, environment, material, plane, scene, sphere, texture


def panorama(*columns, width=64, height=32):
    """A panorama of colours side by side, the first at its left."""
    drawn = Graphics(width, height)
    drawn.no_stroke()
    for index, colour in enumerate(columns):
        drawn.fill(colour)
        drawn.rect(index * width / len(columns), 0, width / len(columns), height)
    return drawn


def test_an_environment_is_a_panorama_twice_as_wide_as_high():
    sky = panorama("#88aaff")
    around = environment(sky)
    assert (around.texture.source, around.intensity, around.rotation) == (sky, 1000.0, 0.0)
    assert environment(sky, rotation="90deg").rotation == pytest.approx(math.pi / 2)
    # Whatever a surface may wear may surround it, a picture and a generated fill with a size.
    for source in (Image.from_rgba8(2, 1, bytes(8)), texture(Picture(), 64, 32), texture(solid("red"), 2, 1), texture(sky, density=2)):
        assert scene(environment=source).environment.texture.source is getattr(source, "source", source)

    with pytest.raises(ValueError, match="twice as wide as it is high, not graphics 40 by 40: draw it 80 by 40"):
        environment(Graphics(40, 40))
    with pytest.raises(TypeError, match="a picture has no size of its own"):
        environment(Picture())
    with pytest.raises(TypeError, match="not the name 'sky.png': pass a drawing of them, or the image read from"):
        environment("sky.png")
    with pytest.raises(TypeError, match="an environment already"):
        environment(around)
    with pytest.raises(ValueError, match="'intensity' takes candela per square metre, 0 or more"):
        environment(sky, intensity=-1)
    with pytest.raises(ValueError, match="'45' is not an angle for 'rotation'"):
        environment(sky, rotation="45")
    assert (around.diffuse, around.specular) == (1.0, 1.0)
    for name, what in (("diffuse", "scattered"), ("specular", "mirrored")):
        with pytest.raises(ValueError, match=f"'{name}' takes how many times as much of the surroundings is {what}, 0 or more"):
            environment(sky, **{name: -1})


def test_a_scene_is_surrounded_by_ambient_light_or_by_an_environment():
    sky = panorama("#88aaff")
    # Ambient light is what a scene has unless it is given a panorama.
    assert (scene().ambient_intensity, scene().environment) == (80.0, None)
    assert scene(environment=sky).ambient_intensity is None
    assert scene(ambient_color=(1, 1, 1), environment=sky).ambient_intensity is None
    for given in (dict(ambient_intensity=80), dict(ambient_ground_color="#332211"), dict(ambient_color="red")):
        with pytest.raises(ValueError, match=f"drop {next(iter(given))}, or drop environment"):
            scene(environment=sky, **given)
    with pytest.raises(ValueError, match="drop ambient_intensity and ambient_ground_color, or drop environment"):
        scene(environment=sky, ambient_intensity=0, ambient_ground_color="red")
    with pytest.raises(TypeError, match="given by name"):
        scene(environment(sky))


def test_a_background_may_be_the_scenes_own_environment_and_no_other_panorama():
    sky, other = panorama("#88aaff"), panorama("#ff8800")
    around = environment(sky, intensity=500, rotation=1)
    for background in (around, sky, environment(sky, intensity=500, rotation=1), texture(sky)):
        assert scene(environment=around, background=background).background is around
    fine = environment(texture(sky, density=2))
    assert scene(environment=fine, background=sky).background is fine
    for background in (other, environment(sky), texture(sky, density=2),
                       environment(sky, intensity=500, rotation=1, diffuse=0.5)):
        with pytest.raises(ValueError, match="a scene has one panorama, its environment"):
            scene(environment=around, background=background)
    with pytest.raises(ValueError, match=r"give the same one as scene\(environment=...\)"):
        scene(background=sky)
    # A colour is still a colour, beside an environment or not.
    assert scene(environment=sky, background=(1, 0, 0)).background == (1, 0, 0)


def test_what_surrounds_a_scene_is_told_in_its_description():
    sky = panorama("#88aaff")

    def told(**given):
        return scene(**given).describe().splitlines()[0]

    assert told() == "scene background none, ambient #ffffff 80, tonemap tony"
    assert told(ambient_color="#88aaff", ambient_ground_color="#332211") == (
        "scene background none, ambient #88aaff 80 over #332211, tonemap tony")
    assert told(environment=sky, background="#000000") == (
        "scene background #000000, environment graphics 64 by 32, tonemap tony")
    turned = environment(sky, intensity=500, rotation="45deg")
    assert told(environment=turned, background=turned) == (
        "scene background its environment, environment graphics 64 by 32 at 500 candela per square metre "
        "turned 45deg, tonemap tony")
    assert told(environment=environment(sky, diffuse=0.15, specular=2)) == (
        "scene background none, environment graphics 64 by 32 scattered 0.15 times mirrored 2 times, tonemap tony")


def test_what_surrounds_a_scene_crosses_only_where_it_has_it():
    sky = panorama("#88aaff")

    def crossed(*things, **given):
        return scene(*things, **given)._staged(Painter())

    plain, wears = crossed(plane(1, 1))
    assert plain["ambient"] == {"color": (1.0, 1.0, 1.0, 1.0), "brightness": 80.0}
    assert "environment" not in plain and wears == {}
    assert crossed(ambient_ground_color="black")[0]["ambient"]["ground"] == (0.0, 0.0, 0.0, 1.0)

    # The panorama is a surface of the frame, as every drawing in a world is, and one with what else wears it.
    lowered, wears = crossed(plane(1, 1, material=material(color_texture=sky)), environment=sky, background=sky)
    assert lowered["environment"] == {"texture": "texture", "brightness": 1000.0, "diffuse": 1.0, "specular": 1.0,
                                      "rotation": 0.0, "shown": True}
    assert lowered["objects"][0]["material"]["texture"] == "texture" and wears == {"texture": "texture"}
    # An image is handed over as it is, under a name no object's can be.
    held = Image.from_rgba8(2, 1, bytes(8))
    lowered, wears = crossed(sphere(1), environment=held)
    assert not lowered["environment"]["shown"]
    assert wears == {lowered["environment"]["texture"]: held}


SIZE = 64


def shown(world, *things, **given):
    """What a world shows of things with no light but what surrounds them, held to what one made afresh shows."""
    seen = scene(*things, camera(orthographic=2.0), **{"tonemap": "none", "background": "#000000", **given})
    images = []
    for each in (world, World(SIZE, SIZE)):
        each.render(seen)
        images.append(each.image())
    assert images[0].rgba8() == images[1].rgba8()
    return images[0]


def strongest(pixel):
    """Which of red, green and blue a pixel is, or None where it is no one of them."""
    ranked = sorted(range(3), key=lambda part: -pixel[part])
    return "rgb"[ranked[0]] if pixel[ranked[0]] > pixel[ranked[1]] + 60 else None


def test_a_surface_is_lit_by_the_sky_and_the_ground_as_far_as_it_faces_each(needs_device):
    kept = World(SIZE, SIZE)
    given = dict(ambient_intensity=998, ambient_color="#ff0000", ambient_ground_color="#0000ff")
    ball = shown(kept, sphere(0.9, material=material(roughness=1.0)), **given)
    assert strongest(ball.pixel(32, 8)) == "r" and strongest(ball.pixel(32, 56)) == "b"
    red, _, blue, _ = ball.pixel(32, 32)
    assert red == pytest.approx(blue, abs=12)
    # With no ground the light is of one colour from every side again.
    even = shown(kept, sphere(0.9, material=material(roughness=1.0)), ambient_intensity=998, ambient_color="#ff0000")
    assert strongest(even.pixel(32, 56)) == "r"


def test_a_scene_is_lit_by_its_environment_and_mirrors_it(needs_device):
    kept, matte = World(SIZE, SIZE), plane(9, 9, material=material(roughness=1.0))
    white = panorama("#ffffff")
    lit = shown(kept, matte, environment=white).pixel(32, 32)[0]
    assert lit > 240 > shown(kept, matte, environment=environment(white, intensity=250)).pixel(32, 32)[0] > 90
    # The ambient light a scene has with no environment is back once there is none.
    assert shown(kept, matte).pixel(32, 32) == shown(World(SIZE, SIZE), matte, ambient_intensity=80).pixel(32, 32)

    # Straight ahead is the middle of the panorama, which a ball mirrors at its rim; what is at the panorama's edges is
    # behind the camera, and is what the middle of the ball mirrors.
    halves = panorama("#ff0000", "#0000ff", "#0000ff", "#ff0000")
    mirror = sphere(0.9, material=material(metallic=1.0, roughness=0.0))
    ball = shown(kept, mirror, environment=halves)
    assert strongest(ball.pixel(32, 32)) == "r"
    assert strongest(shown(kept, mirror, environment=environment(halves, rotation="180deg")).pixel(32, 32)) == "b"


def test_what_is_scattered_of_the_surroundings_and_what_is_mirrored_are_dialled_apart(needs_device):
    kept, white = World(SIZE, SIZE), panorama("#ffffff")
    matte = plane(9, 9, material=material(roughness=1.0, specular=0.0))
    mirror = sphere(0.9, material=material(metallic=1.0, roughness=0.0))

    def middle(thing, **dials):
        return shown(kept, thing, environment=environment(white, intensity=500, **dials)).pixel(32, 32)[0]

    # With none scattered a white surface that mirrors nothing is black, while a mirror still shows the panorama.
    assert middle(matte, diffuse=0) == 0 and middle(mirror, diffuse=0) == middle(mirror) > 150
    # With none mirrored it is the other way round.
    assert middle(mirror, specular=0) == 0 and middle(matte, specular=0) == middle(matte) > 150
    # Each is as many times as much as the panorama gives, and the intensity is of both.
    assert middle(matte, diffuse=2) > middle(matte) and middle(mirror, specular=0.5) < middle(mirror)
    for thing in (matte, mirror):
        twice = shown(kept, thing, environment=environment(white, intensity=250, diffuse=2, specular=2))
        assert twice.pixel(32, 32)[0] == pytest.approx(middle(thing), abs=1)


def test_what_rough_metal_mirrors_more_than_once_is_dialled_with_what_is_scattered(needs_device):
    kept, white = World(SIZE, SIZE), panorama("#ffffff")

    def middle(rough, **dials):
        ball = sphere(0.9, material=material(metallic=1.0, roughness=rough))
        return shown(kept, ball, environment=environment(white, intensity=500, **dials)).pixel(32, 32)[0]

    dark = [middle(rough, specular=0) for rough in (0.0, 0.5, 1.0)]
    assert dark[0] == 0 and dark[2] > dark[1] + 20 > 60
    assert middle(1.0, diffuse=2) > middle(1.0) + 20 and middle(0.0, diffuse=2) == middle(0.0)
    assert [middle(rough, diffuse=0, specular=0) for rough in (0.0, 0.5, 1.0)] == [0, 0, 0]


def test_the_dials_of_an_environment_may_be_followed_and_the_background_is_still_the_same_one(needs_device):
    level, turn, runs = signal(1.0), signal(0.0), []
    halves = panorama("#ff0000", "#0000ff", "#0000ff", "#ff0000")

    @sketch(size=(SIZE, SIZE))
    def lit():
        runs.append(1)
        around = environment(halves, intensity=500, rotation=turn, diffuse=level, specular=computed(lambda: 2 * level()))
        return scene(sphere(0.6, material=material(roughness=0.4)), camera(orthographic=2.0),
                     environment=around, background=around, tonemap="none")

    session = Session(lit)

    def seen(amount, turned):
        level.set(amount)
        turn.set(turned)
        got = bytes(session.frame().render("device").rgba8())
        around = environment(halves, intensity=500, rotation=turned, diffuse=amount, specular=2 * amount)
        fresh = Session(sketch(size=(SIZE, SIZE))(lambda: scene(
            sphere(0.6, material=material(roughness=0.4)), camera(orthographic=2.0),
            environment=around, background=around, tonemap="none")))
        assert bytes(fresh.frame().render("device").rgba8()) == got
        return got

    before = seen(1.0, 0.0)
    assert len({before, seen(0.25, 0.0), seen(0.25, math.pi)}) == 3
    assert seen(1.0, 0.0) == before and runs == [1]
    with pytest.raises(RuntimeError, match="'environment' follows .*'diffuse' takes how many times as much"):
        level.set(-1.0)
        session.frame()


def test_an_environment_is_turned_anticlockwise_seen_from_above(needs_device):
    # Green behind the camera, red to its left, blue to its right and black straight ahead.
    around = panorama("#00ff00", "#ff0000", "#ff0000", "#000000", "#000000", "#0000ff", "#0000ff", "#00ff00")
    kept, mirror = World(SIZE, SIZE), sphere(0.9, material=material(metallic=1.0, roughness=0.0))
    for turned, seen in (("0deg", "g"), ("90deg", "r"), ("-90deg", "b")):
        ball = shown(kept, mirror, environment=environment(around, rotation=turned))
        assert strongest(ball.pixel(32, 32)) == seen, turned


def test_an_environment_given_as_the_background_is_seen_behind_everything(needs_device):
    kept = World(SIZE, SIZE)
    halves = panorama("#ff0000", "#0000ff", "#0000ff", "#ff0000")
    hidden = shown(kept, environment=halves)
    assert hidden.pixel(4, 4) == (0, 0, 0, 255)
    image = shown(kept, environment=halves, background=halves)
    assert strongest(image.pixel(32, 32)) == "b" and image.pixel(32, 32)[3] == 255
    behind = environment(halves, rotation="180deg")
    assert strongest(shown(kept, environment=behind, background=behind).pixel(32, 32)) == "r"
    assert shown(kept, environment=halves).rgba8() == hidden.rgba8()


def test_a_panorama_drawn_on_further_is_what_surrounds_the_scene_from_then_on(needs_device):
    kept, sky = World(SIZE, SIZE), panorama("#ff0000")
    matte = plane(9, 9, material=material(roughness=1.0))
    assert strongest(shown(kept, matte, environment=sky).pixel(32, 32)) == "r"
    sky.fill("#0000ff")
    sky.rect(0, 0, 64, 32)
    assert strongest(kept.image().pixel(32, 32)) == "b"
    assert strongest(shown(kept, matte, environment=sky).pixel(32, 32)) == "b"
    # An image is one too, and another in its place is seen at once.
    for colour, part in ((bytes((0, 255, 0, 255)), "g"), (bytes((255, 0, 0, 255)), "r")):
        image = Image.from_rgba8(64, 32, colour * 64 * 32)
        assert strongest(shown(kept, matte, environment=image).pixel(32, 32)) == part
