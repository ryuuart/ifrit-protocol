"""The scene of a sketch that is a function: things that are there from then on, and what an assignment to one writes."""

import dataclasses
import math
import random
import warnings

import pytest

from sigil import Graphics, Session, kit, on_cleanup, sketch, use_frame, use_time
from sigil import world as space
from sigil.compositor import shader
from sigil.elements import box, linear_gradient, row, text
from sigil.live import Live
from sigil.signals import computed, each, signal, when
from sigil.testing import mount
from sigil.world.values import _turned
from sigil.world.wearing import Wearing
from sigil.world import (
    Body, Group, Object, Scene, World, camera, cuboid, cylinder, directional_light, environment, fit_camera, group,
    disk_light, heightfield, instances, material, plane, point_light, quaternion, rect_light, scene, sphere, spot_light, texture, torus,
)

SIZE = 64


def standing(body, size=(SIZE, SIZE)):
    """A session of a sketch whose function is ``body``, ``size`` units large."""
    return Session(sketch(size=size, fps=10)(body))


def drawn(session):
    """The next frame of a session, as the pixels a device draws."""
    return bytes(session.frame().render("device").rgba8())


def stage_of(element):
    """What keeps the things of a scene."""
    return element.content


def counts(element):
    return stage_of(element)._renderer.counts()


def told(before, after):
    """What a renderer did between two counts, without what it did not do."""
    return {name: after[name] - before[name] for name in after if after[name] != before[name]}


def alike(one, other, by=2):
    assert len(one) == len(other)
    return max(map(lambda a, b: abs(a - b), one, other)) <= by


def afresh(*things, **settings):
    """The pixels of a scene described to a world that never drew another."""
    shown = World(SIZE, SIZE)
    shown.render(scene(*things, **settings))
    return bytes(shown.image().rgba8())


# -- a call answers the thing ------------------------------------------------------


def test_a_call_in_the_body_answers_a_thing_and_elsewhere_the_value_it_was():
    made = {}

    def page():
        made.update(body=cuboid(1, 2, 3, position=(1, 2, 3)), many=group(sphere(1)), light=point_light(),
                    seen=camera(), steel=material("red"))
        assert isinstance(made["body"], Body) and isinstance(made["body"], Object)
        return scene(made["body"], made["many"], made["light"], made["seen"])

    standing(page).frame()
    assert isinstance(made["many"], Group)
    assert tuple(made["body"].position) == (1, 2, 3) and made["body"].position == (1, 2, 3)
    assert type(cuboid(1, 2, 3)) is Object and type(group(sphere(1))) is list
    assert type(scene()) is Scene and type(material()) is space.Material


def test_a_scene_that_is_an_element_is_the_picture_a_world_makes_of_the_same_one(needs_device):
    def things():
        red = material("#c33", metallic=0.2)
        return (sphere(0.7, position=(-1, 0, 0), material=red),
                group(cuboid(1, 1, 1, rotation=(0.3, 0.5, 0.1), material=red), position=(1, 0.2, 0), scale=0.8),
                torus(0.5, 0.1, position=(0, -1, 0.5), rotation=(1.2, 0, 0)),
                directional_light((-1, -2, -1.5), shadows=True), point_light((3, 4, 5), intensity=60_000),
                camera((0, 1, 6)))

    settings = dict(background="#99a", ambient_intensity=300, tonemap="neutral")
    assert alike(drawn(standing(lambda: scene(*things(), **settings))), afresh(*things(), **settings))


def test_a_scene_is_named_by_how_many_things_it_was_given():
    named = []

    def page():
        empty = scene()
        full = scene(sphere(1), group(sphere(1), sphere(1)), key="room")
        following = scene(sphere(1), classes=computed(lambda: "wide"))
        named.extend(map(repr, (empty, full, following)))
        with pytest.raises(ValueError, match="'project' is asked of <scene key='room' with 2 children>"):
            full.project((0, 0, 0))
        return box(empty, full, following)

    standing(page).frame()
    assert named[:2] == ["<scene with 0 children>", "<scene key='room' with 2 children>"]
    assert named[2].endswith("with 1 children>")


def test_the_words_of_every_thing_are_read_as_they_were_written_or_as_they_are_unsaid():
    read = {}

    def page():
        body = cuboid(1, 1, 1, rotation=(0.1, 0.2, 0.3), scale=2, key="it")
        lamp = spot_light(color="red", outer_cone_angle="30deg")
        read.update(position=tuple(body.position), rotation=tuple(body.rotation), scale=tuple(body.scale), key=body.key,
                    four=body.quaternion, color=lamp.color, angle=lamp.outer_cone_angle, range=lamp.range,
                    fov=camera().fov, rough=body.material.roughness)
        return scene(body, lamp)

    standing(page).frame()
    assert read["position"] == (0, 0, 0) and read["scale"] == (2, 2, 2) and read["key"] == "it"
    assert read["rotation"] == (0.1, 0.2, 0.3) and read["four"] == pytest.approx(quaternion(0.1, 0.2, 0.3))
    assert (read["color"], read["range"], read["rough"]) == ("red", None, 0.5)
    assert read["angle"] == pytest.approx(math.pi / 6) and read["fov"] == pytest.approx(math.pi / 4)


def test_a_rotation_is_read_as_turns_and_as_a_quaternion_whichever_it_was_written_as():
    def page():
        body = cuboid(1, 1, 1)
        body.quaternion = quaternion(0.4, -0.7, 1.1)
        assert tuple(body.rotation) == pytest.approx((0.4, -0.7, 1.1))
        body.rotation.y = 0.2
        assert tuple(body.rotation) == pytest.approx((0.4, 0.2, 1.1))
        assert body.quaternion == pytest.approx(quaternion(0.4, 0.2, 1.1))
        with pytest.raises(TypeError, match="'quaternion' of cuboid.* is four numbers"):
            body.quaternion = (1, 2, 3)
        return scene(body)

    standing(page).frame()


def test_the_angles_of_a_camera_and_a_light_are_assigned_and_followed_as_text():
    wide = signal("40deg")

    def page():
        seen, lamp = camera(), spot_light(outer_cone_angle=wide)
        seen.fov = "0.25turn"
        assert seen.fov == pytest.approx(math.pi / 2)
        with pytest.raises(ValueError, match="a camera's fov is more than 0 and less than 180deg, not '200deg'"):
            seen.fov = "200deg"
        seen.fov = wide
        made.extend([seen, lamp])
        return scene(cuboid(1, 1, 1), lamp, seen)

    made = []
    session = standing(page)
    for angle in ("40deg", "20deg"):
        wide.set(angle)
        session.frame()
        assert all(angle in each.describe() for each in made)


def test_three_numbers_are_changed_in_place_together_and_one_by_its_index():
    def page():
        body = cuboid(1, 1, 1, position=(1, 2, 3))
        body.scale *= 1.5
        body.scale *= (1, 2, 1)
        body.position += (1, 0, 0)
        body.position -= body.scale
        body.position /= 2
        assert body.scale == (1.5, 3, 1.5) and body.position == (0.25, -0.5, 0.75)
        place = body.position
        place += (1, 1, 1)
        place[-1] = 9
        assert body.position == (1.25, 0.5, 9)
        body.quaternion = quaternion(0.2, 0, 0)
        body.rotation += (0, 0, 0.5)
        assert tuple(body.rotation) == pytest.approx((0.2, 0, 0.5))
        lamp = spot_light(target=(1, 0, 0))
        lamp.target *= 3
        assert lamp.target == (3, 0, 0)
        return scene(body, lamp)

    standing(page).frame()


def test_a_slip_with_three_numbers_or_a_part_that_follows_says_what_to_write():
    angle = signal(0.5)

    def page():
        body = cuboid(1, 1, 1, rotation=(0, angle, 0))
        with pytest.raises(AttributeError, match=r"'position' of cuboid\(\) has no 'set'.*\.position = \(1, 2, 3\)"):
            body.position.set(1, 2, 3)
        with pytest.raises(TypeError, match=r"'position' of cuboid\(\) \+= takes three numbers, not 1"):
            body.position += 1
        with pytest.raises(TypeError, match=r"'scale' of cuboid\(\) \*= takes three numbers, or one for all three"):
            body.scale *= "large"
        with pytest.raises(TypeError, match=r"'rotation' of cuboid\(\) takes no \*= while its y follows a signal, Signal\(0.5\)"):
            body.rotation *= 2
        with pytest.raises(TypeError, match=r"follows Signal\(0.5\).* write to the signal"):
            body.rotation.y += 0.1
        with pytest.raises(IndexError):
            body.position[3] = 1
        assert body.rotation.y is angle and body.position == (0, 0, 0)
        return scene(body)

    standing(page).frame()


def test_what_follows_one_signal_and_is_changed_in_place_goes_on_from_where_it_is_and_says_so_once():
    where, made = signal((1, 2, 3)), {}

    def page():
        made["body"] = sphere(1, position=where)
        return scene(made["body"])

    standing(page).frame()
    with pytest.warns(UserWarning, match="'position' of .* followed a signal") as said:
        made["body"].position += (1, 0, 0)
    assert len(said) == 1 and made["body"].position == (2, 2, 3)


def test_the_turns_of_a_rotation_are_about_the_x_the_y_and_the_z_of_what_holds_the_body_one_after_the_other(needs_device):
    def about(point, axis, angle):
        """The point turned about one of the axes, anticlockwise seen from its end."""
        first, second = (axis + 1) % 3, (axis + 2) % 3
        turned = list(point)
        turned[first] = point[first] * math.cos(angle) - point[second] * math.sin(angle)
        turned[second] = point[first] * math.sin(angle) + point[second] * math.cos(angle)
        return turned

    def page():
        return scene(group(sphere(0.3, position=(1, 0.5, -0.7)), rotation=(0.6, 0.9, 0.3)), directional_light())

    place = (1, 0.5, -0.7)
    for axis, angle in enumerate((0.6, 0.9, 0.3)):
        place = about(place, axis, angle)
    shown = drawn(standing(page))
    # The ball itself is turned too, and its facets with it.
    assert alike(shown, afresh(sphere(0.3, position=tuple(place), rotation=(0.6, 0.9, 0.3)), directional_light()))


# -- one write is one write --------------------------------------------------------


def test_one_body_moved_among_a_hundred_writes_one_transform(needs_device):
    bodies = []

    def page():
        bodies.extend(cuboid(0.2, 0.2, 0.2, position=(index % 10 - 4.5, index // 10 - 4.5, 0)) for index in range(100))
        page.scene = scene(bodies, camera((0, 0, 14)))
        return page.scene

    session = standing(page)
    before, first = drawn(session), counts(page.scene)
    assert (first["meshes"], first["painted"]) == (1, 1), "equal shapes share one mesh and what nothing was said of one material"
    bodies[45].position.x += 0.5
    assert drawn(session) != before
    assert told(first, counts(page.scene)) == {"placed": 1}


def test_each_word_assigned_writes_what_it_is_of_and_nothing_else(needs_device):
    made = {}

    def page():
        steel = material("#888888")
        made.update(steel=steel, one=sphere(1, position=(-1.2, 0, 0), material=steel),
                    other=sphere(1, position=(1.2, 0, 0), material=steel), lamp=point_light((0, 3, 3)))
        made["scene"] = scene(made["one"], made["other"], made["lamp"])
        return made["scene"]

    session = standing(page)
    drawn(session)

    def writes(assign):
        before = counts(made["scene"])
        assign()
        drawn(session)
        return told(before, counts(made["scene"]))

    assert writes(lambda: setattr(made["steel"], "color", "#c33")) == {"painted": 1}, "on both that wear it"
    assert writes(lambda: setattr(made["lamp"], "intensity", 5000)) == {"lights": 1}
    assert writes(lambda: setattr(made["one"], "scale", 1.5))["placed"] == 1
    assert writes(lambda: setattr(made["one"].scale, "x", 1.5)) == {}, "it was that already"
    assert "meshes" in writes(lambda: setattr(made["one"], "mesh", space.Mesh("sphere", (0.5,))))


def test_a_scene_that_nothing_changes_is_not_drawn_again():
    made = {}

    def page():
        made["body"] = sphere(1)
        return box(scene(made["body"], directional_light()))

    session = standing(page)
    session.frame()
    assert not session.instance.wants()
    made["body"].position.y = 1
    assert session.instance.wants()


def test_a_size_that_is_not_finite_is_refused_where_it_is_written():
    def page():
        ball = sphere(1, scale=2)
        for wrong in (math.nan, math.inf, (1, math.nan, 1)):
            with pytest.raises(ValueError, match=r"a scale is (one finite number, or three|three finite numbers), not"):
                ball.scale = wrong
        assert ball.scale == (2, 2, 2)
        return scene(ball, sphere(1))

    standing(page).frame()
    with pytest.raises(ValueError, match="a scale is one finite number"):
        sphere(1, scale=math.inf)
    with pytest.raises(ValueError, match="a scale is one finite number"):
        sphere(1).replace(scale=math.nan)


@pytest.mark.parametrize("word, wrong, said", [
    ("scale", (1e39, 1, 1), "a scale of three finite numbers"),
    ("position", (1e39, 0, 0), "a position"),
])
def test_what_the_renderer_refuses_of_one_body_is_refused_of_that_alone_and_the_others_are_as_was_assigned(
        needs_device, word, wrong, said):
    made = {}

    def page():
        made.update(good=sphere(0.4), wrong=sphere(0.4, key="wrong"), last=sphere(0.4, position=(1, 0, 0)),
                    lamp=point_light((0, 0, 3)))
        made["good"].quaternion = made["last"].quaternion = quaternion(0.1, 0, 0)
        made["wrong"].quaternion = quaternion(0, 0, 0)
        return scene(*made.values())

    session = standing(page)
    drawn(session)
    made["good"].position.y = 1
    setattr(made["wrong"], word, wrong)
    made["last"].position.y = -1
    made["lamp"].intensity = 90_000
    with pytest.raises(ValueError, match=rf"the placing of sphere\(key='wrong'\) takes {said}"):
        session.frame()
    turned = quaternion(0.1, 0, 0)
    expected = afresh(sphere(0.4, position=(0, 1, 0), rotation=turned), sphere(0.4),
                      sphere(0.4, position=(1, -1, 0), rotation=turned), point_light((0, 0, 3), intensity=90_000))
    assert alike(drawn(session), expected)


# -- what follows a signal ---------------------------------------------------------


def test_a_part_of_a_place_that_follows_a_signal_leaves_the_others_as_they_were_written(needs_device):
    angle, made = signal(0.0), {}

    def page():
        body = made["body"] = cuboid(1, 1, 1, rotation=(0.3, 0, 0.1))
        body.rotation.y = angle
        made["scene"] = scene(body, directional_light())
        return made["scene"]

    session = standing(page)
    drawn(session)
    for turned in (0.7, 1.4):
        angle.set(turned)
        before = counts(made["scene"])
        after = drawn(session)
        assert told(before, counts(made["scene"])) == {"placed": 1}
        assert alike(after, afresh(cuboid(1, 1, 1, rotation=(0.3, turned, 0.1)), directional_light()))
    body = made["body"]
    assert (body.rotation.x, body.rotation.z) == (0.3, 0.1) and body.rotation.y is angle
    # Another part is assigned with nothing ended.
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        body.rotation.x = 1.0
    assert alike(drawn(session), afresh(cuboid(1, 1, 1, rotation=(1.0, 1.4, 0.1)), directional_light()))


def test_one_of_the_four_numbers_of_a_quaternion_follows_a_signal(needs_device):
    turned, made = signal(1.0), {}

    def page():
        made["body"] = cuboid(1, 1, 1)
        made["body"].quaternion = (0, turned, 0, 1)
        made["other"] = cuboid(1, 1, 1, position=(1, 1, 0), rotation=(turned, 0, 0, 1))
        with pytest.raises(TypeError, match=r"'rotation' of cuboid\(\) is three numbers, or the four of a quaternion"):
            made["body"].rotation = (0, turned)
        with pytest.raises(TypeError, match=r"'quaternion' takes a number, not 'far'"):
            made["body"].quaternion = (0, turned, "far", 1)
        return scene(made["body"], made["other"], directional_light())

    session = standing(page)
    for now in (1.0, 0.4):
        turned.set(now)
        assert alike(drawn(session), afresh(cuboid(1, 1, 1, rotation=(0, now, 0, 1)), cuboid(
            1, 1, 1, position=(1, 1, 0), rotation=(now, 0, 0, 1)), directional_light()))
    assert made["body"].quaternion == (0, 0.4, 0, 1)
    with pytest.warns(UserWarning, match="'rotation' of .* followed a signal"):
        made["body"].rotation.x = 0.1
    assert made["body"].rotation.x == 0.1


def test_a_signal_goes_wherever_a_plain_value_does(needs_device):
    amount, shade = signal(1.0), signal("#c33")

    def things(value, colour):
        def of(function):
            return computed(lambda: function(value())) if callable(value) else function(value)

        return (
            sphere(of(lambda a: 0.5 * a), position=(value, 0, 0), material=material(colour, roughness=of(lambda a: a / 4))),
            cuboid(1, value, 1, position=of(lambda a: (-a, 0, 0)), rotation=of(lambda a: quaternion(a, 0, 0)),
                   scale=of(lambda a: a / 2)),
            group(cylinder(0.3, 1, position=(0, value, 0)), rotation=(0, 0, value), scale=of(lambda a: a / 2)),
            point_light((0, value, 3), color=colour, intensity=of(lambda a: 60_000 * a)),
            spot_light(target=of(lambda a: (a, 0, 0)), outer_cone_angle=of(lambda a: a / 3), intensity=90_000),
            camera((0, value, 6), fov=of(lambda a: 0.6 + a / 10)),
        )

    def settings(value):
        def of(function):
            return computed(lambda: function(value())) if callable(value) else function(value)

        return dict(exposure=of(lambda a: a), ambient_intensity=of(lambda a: 100 * a), background="#223344")

    session = standing(lambda: scene(*things(amount, shade), **settings(amount)))
    assert alike(drawn(session), afresh(*things(1.0, "#c33"), **settings(1.0)))
    amount.set(1.5)
    shade.set("#3c6")
    assert alike(drawn(session), afresh(*things(1.5, "#3c6"), **settings(1.5)))


def test_a_plain_value_over_a_followed_one_ends_that_and_says_so_once():
    where, made = signal((1, 2, 3)), {}

    def page():
        made["body"] = sphere(1, position=where)
        return scene(made["body"])

    standing(page).frame()
    body = made["body"]
    assert (body.position.x, body.position.y) == (1, 2), "a part of three that follow one signal is its number"
    with pytest.warns(UserWarning, match=r"'position' of sphere\(\) followed a signal, and the plain value"):
        body.position.y = 5
    assert body.position == (1, 5, 3), "the others are where they were"
    body.position.x = computed(lambda: where()[0] * 2)
    with pytest.warns(UserWarning, match=r"'position.x' of sphere\(\) followed a signal"):
        body.position.x = 0
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        body.position.x = 1


def test_what_a_signal_cannot_be_names_the_thing_and_leaves_it_as_it_was():
    much, made = signal(0.5), {}

    def page():
        made["steel"] = material(roughness=much)
        return scene(sphere(1, material=made["steel"]))

    session = standing(page)
    session.frame()
    much.set(3.0)
    with pytest.raises(ValueError, match=r"in material\(\), 'roughness': 'roughness' takes a number from 0 to 1"):
        session.frame()
    assert "roughness 0.25" not in session.frame().transcript(), "what it was is what shows"
    much.set(0.25)
    assert "roughness 0.25" in session.frame().transcript()


def test_a_shape_is_made_anew_as_what_it_was_given_changes(needs_device):
    high, made = signal(0.2), {}

    def page():
        made["scene"] = scene(heightfield(2, 2, computed(lambda: lambda u, v: high() * u), rotation=(0.4, 0.6, 0)),
                              directional_light())
        return made["scene"]

    session = standing(page)
    drawn(session)
    high.set(1.0)
    assert alike(drawn(session), afresh(heightfield(2, 2, lambda u, v: u, rotation=(0.4, 0.6, 0)), directional_light()))


# -- materials ---------------------------------------------------------------------


def test_a_material_read_of_a_body_is_that_bodys_own_and_one_given_to_several_is_shared():
    def page():
        page.one, page.other = sphere(1), sphere(1)
        page.steel = material("#888888")
        page.third, page.fourth = sphere(1, material=page.steel), sphere(1, material=page.steel)
        page.one.material.color = "red"
        assert page.third.material is page.fourth.material is page.steel
        return scene(page.one, page.other, page.third, page.fourth)

    session = standing(page)
    session.frame()
    assert page.other.material.color == "white"
    page.other.material = page.steel
    page.steel.color = "#336699"
    said = session.frame().transcript()
    assert said.count("#336699") == 3 and said.count("#ff0000") == 1
    # A variant is another of the same.
    assert dataclasses.replace(page.steel, roughness=0.9).color == "#336699"


def test_what_a_material_wears_is_drawn_again_as_it_changes(needs_device):
    def page():
        paint = Graphics(8, 8)
        page.paint = paint
        paint.clear("#ff0000")
        return scene(plane(3, 3, material=material(color_texture=paint, unlit=True)), camera(orthographic=2))

    session = standing(page)
    assert drawn(session)[:3] == b"\xff\x00\x00"
    page.paint.clear("#0000ff")
    assert drawn(session)[:3] == b"\x00\x00\xff"


def test_a_material_is_made_ready_for_the_renderer_only_as_it_becomes_another_and_told_when_its_drawing_has_another_name(
        needs_device, monkeypatch):
    readied = []
    whole = Wearing.material
    monkeypatch.setattr(Wearing, "material", lambda wearing, made: readied.append(made.roughness) or whole(wearing, made))
    first, paint = signal(True), Graphics(8, 8)
    made = {}

    def worn(name, x, drawing, roughness):
        look = material(color_texture=drawing, roughness=roughness, unlit=True)
        made[name] = plane(1, 1, position=(x, 0, 0), material=look)
        return made[name]

    def filled(color):
        # Of two that are alike but for a number the names say only which comes first.
        return texture(shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return params.color; }", color=color), 8, 8)

    def page():
        paint.clear("#ff0000")
        return scene(when(first, lambda: worn("green", -1, filled("#00ff00"), 0.1)), worn("blue", 0, filled("#0000ff"), 0.2),
                     worn("painted", 1, paint, 0.3), camera(orthographic=2))

    element = []
    session = standing(lambda: element.append(page()) or element[0])
    bands = [SIZE * (SIZE // 2) + x for x in (6, SIZE // 2, SIZE - 6)]

    def seen():
        frame = drawn(session)
        return [frame[4 * at:4 * at + 3].hex() for at in bands]

    assert seen() == ["00ff00", "0000ff", "ff0000"]
    assert sorted(set(readied)) == [0.1, 0.2, 0.3]
    readied.clear()
    before = counts(element[0])
    # What is drawn is another, by the same name, and a body that wears one moves.
    paint.clear("#ffff00")
    assert seen() == ["00ff00", "0000ff", "ffff00"]
    made["blue"].position.z = -1
    assert seen() == ["00ff00", "0000ff", "ffff00"]
    assert not readied and "painted" not in told(before, counts(element[0]))

    first.set(False)
    assert seen() == ["000000", "0000ff", "ffff00"]
    assert not readied and told(before, counts(element[0]))["painted"] == 1

    before = counts(element[0])
    made["blue"].material.roughness = 0.4
    assert seen() == ["000000", "0000ff", "ffff00"]
    assert readied == [0.4] and told(before, counts(element[0]))["painted"] == 1


def test_what_a_layer_wears_is_drawn_and_dialled_as_a_signal_says(needs_device):
    amount, worn = signal(1.0), signal(None)
    masks = {}
    for name, half in (("left", 0), ("right", 32)):
        mask = masks[name] = Graphics(64, 64)
        mask.clear("#000000")
        mask.no_stroke()
        mask.fill("#ffffff")
        mask.rect(half, 0, 32, 64)

    def things(coat, drawing):
        look = material("#444444", roughness=1.0, clearcoat=coat, clearcoat_roughness=0.3, clearcoat_texture=drawing,
                        anisotropy=0.5, anisotropy_texture=drawing, sheen_color="#336699", sheen_color_texture=drawing)
        return plane(2, 2, material=look), point_light((0, 0, 1.5), intensity=2_000), camera(orthographic=2.0)

    session = standing(lambda: scene(*things(amount, worn), ambient_intensity=0.0))
    seen = []
    # Given, changed for another, dialled down, and taken off again.
    for coat, name in ((1.0, None), (1.0, "left"), (1.0, "right"), (0.4, "right"), (0.4, None), (1.0, "left")):
        amount.set(coat)
        worn.set(masks.get(name))
        seen.append(drawn(session))
        assert alike(seen[-1], afresh(*things(coat, masks.get(name)), ambient_intensity=0.0))
    assert len({bytes(each) for each in seen}) == 5 and seen[5] == seen[1]


def test_a_drawing_given_to_a_kept_material_later_is_one_given_at_once_and_one_taken_away_was_never_given(needs_device):
    half = Graphics(64, 64)
    half.no_stroke()
    half.fill("#ffffff")
    half.rect(0, 0, 32, 64)
    around = Graphics(64, 32)
    around.clear("#9999aa")

    def things(look):
        return sphere(1, material=look), point_light((1, 1, 3), intensity=20_000), camera((0, 0, 4), fov=0.6)

    settings = dict(environment=environment(around, intensity=400))
    plain = dict(color="#882222", roughness=0.6)
    bare = afresh(*things(material(**plain)), **settings)
    for word in ("emissive_texture", "metallic_texture", "clearcoat_texture", "clearcoat_roughness_texture",
                 "transmission_texture", "sheen_color_texture", "iridescence_texture", "iridescence_thickness_texture", "anisotropy_texture"):
        whole, worn = afresh(*things(material(**plain, **{word: half})), **settings), signal(None)

        looks = []

        def page():
            looks[:] = material(**plain), material(**plain, **{word: half}), material(**plain, **{word: worn})
            return row(scene(*things(look), **settings, width=SIZE, height=SIZE) for look in looks)

        session = standing(page, (3 * SIZE, SIZE))

        def seen():
            pixels = drawn(session)
            return [b"".join(pixels[4 * SIZE * (3 * line + at):][:4 * SIZE] for line in range(SIZE)) for at in range(3)]

        before = seen()
        given, taken, _ = looks
        assert [alike(each, other) for each, other in zip(before, (bare, whole, bare))] == [True] * 3, word
        setattr(given, word, half), setattr(taken, word, None), worn.set(half)
        assert [alike(each, other) for each, other in zip(seen(), (whole, bare, whole))] == [True] * 3, word
        worn.set(None)
        assert alike(seen()[2], bare) and not alike(whole, bare, 8), word


def test_an_amount_left_out_is_read_as_what_it_comes_to_and_is_said_once_it_is_assigned():
    half = Graphics(8, 8)

    def page():
        plain, plated = material(), material(metallic_texture=half)
        assert (plain.metallic, plain.roughness, plain.sheen_color, plated.metallic) == (0, 0.5, "black", 1)
        plain.metallic_texture = half
        assert plain.metallic == 1 and dataclasses.replace(plain, metallic_texture=None).metallic == 0
        plain.metallic_texture = None
        plain.metallic, plain.roughness = plated.metallic, plain.roughness * 0.5
        assert (plain.metallic, plain.roughness) == (1, 0.25)
        return scene(sphere(1, material=plain))

    standing(page).frame()


# -- what comes and goes -----------------------------------------------------------


def test_a_body_made_by_a_row_ends_with_the_row(needs_device):
    names, ended, made = signal(["a", "b", "c"]), [], {}

    def ball(name):
        on_cleanup(lambda: ended.append(name))
        body = made[name] = sphere(0.4, position=("abc".index(name) - 1, 0, 0))

        @use_frame
        def rise(frame):
            body.position.y += 0.1

        return body

    def page():
        page.scene = scene(each(names, ball), directional_light(), camera())
        return page.scene

    session = standing(page)
    drawn(session)
    assert len(stage_of(page.scene)._kept) == 5
    names.set(["c", "a"])
    after = drawn(session)
    assert ended == ["b"] and len(stage_of(page.scene)._kept) == 4
    assert alike(after, afresh(*(sphere(0.4, position=tuple(made[name].position)) for name in "ca"), directional_light(),
                               camera()))
    names.set([])
    drawn(session)
    assert sorted(ended) == ["a", "b", "c"]


def test_a_row_ends_in_the_frame_it_is_gone_from_though_the_scene_is_not_seen():
    names, ended = signal(["a", "b"]), []

    def ball(name):
        on_cleanup(lambda: ended.append(name))
        return sphere(1)

    session = standing(lambda: box(scene(group(each(names, ball)), display="none")))
    session.frame()
    names.set(["a"])
    session.frame()
    assert ended == ["b"]


def test_what_a_condition_holds_stands_only_while_it_does_and_follows_nothing_after(needs_device):
    lit, asked = signal(True), []

    def lamp():
        time = use_time()

        def bright():
            asked.append(time())
            return 50_000.0

        return point_light((0, 0, 3), intensity=computed(bright))

    session = standing(lambda: scene(sphere(1), when(lit, lamp), background="#000", ambient_intensity=0))
    assert any(drawn(session)[index] > 9 for index in range(0, SIZE * SIZE * 4, 4))
    lit.set(False)
    assert max(drawn(session)[0::4]) <= 1
    count = len(asked)
    drawn(session)
    assert len(asked) == count


def test_a_thing_changes_its_place_from_one_group_to_another(needs_device):
    left = signal(True)

    def page():
        ball = sphere(0.5)
        one = computed(lambda: ball if left() else None)
        other = computed(lambda: None if left() else ball)
        return scene(group(one, position=(-1, 0, 0)), group(other, position=(1, 0, 0)), directional_light())

    session = standing(page)
    assert alike(drawn(session), afresh(sphere(0.5, position=(-1, 0, 0)), directional_light()))
    left.set(False)
    assert alike(drawn(session), afresh(sphere(0.5, position=(1, 0, 0)), directional_light()))


def test_a_group_that_goes_as_its_own_list_is_told_of_lets_go_of_its_things_and_comes_back_with_them(needs_device):
    state, reach, asked = signal({"open": True, "count": 0}), signal(0.5), []

    def across():
        asked.append(reach())
        return reach()

    def page():
        knob = sphere(0.4, position=(computed(across), 0, 0))
        held = group(computed(lambda: [knob] if state()["count"] >= 0 else []), position=(0, 0.5, 0))
        page.scene = scene(computed(lambda: held if state()["open"] else None), directional_light())
        return page.scene

    session = standing(page)
    drawn(session)
    for count, shown in enumerate((False, True, False, True), 1):
        state.set({"open": shown, "count": count})
        reach.set(0.5 + count / 10)
        asked.clear()
        there = [group(sphere(0.4, position=(reach.peek(), 0, 0)), position=(0, 0.5, 0))] if shown else []
        assert alike(drawn(session), afresh(*there, directional_light()))
        assert bool(asked) is shown, "what a thing that is gone follows is not worked out"
        reach.set(reach.peek() + 0.01)
        session.frame()
        assert session.instance.wants() is False and len(stage_of(page.scene)._kept) == (3 if shown else 1)


def test_a_thing_refused_a_second_place_goes_on_in_its_first_and_stands_in_the_other_once_it_has_left_that():
    given, made = signal((True, False)), {}

    def page():
        ball = sphere(0.5, key="ball")
        made["one"], made["other"] = (group(computed(lambda index=index: ball if given()[index] else None))
                                      for index in range(2))
        made["scene"] = scene(made["one"], made["other"])
        return made["scene"]

    session = standing(page)
    session.frame()

    def held():
        root = stage_of(made["scene"])._root.things
        return tuple(len(root[made[name]].holds.things) for name in ("one", "other"))

    given.set((True, True))
    with pytest.raises(ValueError, match=r"sphere\(key='ball'\) comes into group\(\), and stands in another already"):
        session.frame()
    assert held() == (1, 0)
    given.set((True, 1))
    session.frame()
    assert held() == (1, 0), "it is said once"
    given.set((False, 1))
    session.frame()
    assert held() == (0, 1)
    # One it is no longer given does not take it.
    given.set((True, 1))
    with pytest.raises(ValueError, match="stands in another already"):
        session.frame()
    given.set((False, 1))
    session.frame()
    given.set((False, False))
    session.frame()
    assert held() == (0, 0)


@pytest.mark.parametrize("first", ["left", "right"])
def test_a_thing_goes_from_one_scene_to_another_and_back_whichever_was_written_first(first):
    there = signal("left")

    def page():
        ball = sphere(0.5)
        for side in ("left", "right"):
            made[side] = scene(computed(lambda side=side: ball if there() == side else None))
        return box(made[first], made["right" if first == "left" else "left"])

    made = {}
    session = standing(page)
    for side in ("left", "right", "left", "right"):
        there.set(side)
        session.frame()
        assert {each: list(stage_of(made[each])._root.things) != [] for each in made} == {
            each: each == side for each in made}


def test_a_thing_goes_to_another_scene_in_the_frame_the_component_of_its_own_ends(needs_device):
    first = signal(True)

    def page():
        ball = sphere(0.5)
        other = scene(computed(lambda: None if first() else ball), directional_light())
        return box(when(first, lambda: scene(computed(lambda: ball))), other)

    session = standing(page)
    drawn(session)
    first.set(False)
    assert alike(drawn(session), afresh(sphere(0.5), directional_light()))


# -- cameras -----------------------------------------------------------------------


def test_a_scene_is_seen_through_the_camera_it_states_and_through_the_only_one_there_is(needs_device):
    def page():
        page.near, page.far = camera((0, 0, 3)), camera((0, 0, 9))
        page.scene = scene(cuboid(1, 1, 1), page.near, camera=page.far)
        return page.scene

    session = standing(page)
    assert alike(drawn(session), afresh(cuboid(1, 1, 1), camera((0, 0, 9))))
    page.scene.camera = page.near
    assert alike(drawn(session), afresh(cuboid(1, 1, 1), camera((0, 0, 3))))
    page.near.position.z = 5
    assert alike(drawn(session), afresh(cuboid(1, 1, 1), camera((0, 0, 5))))
    page.scene.camera = None
    assert alike(drawn(session), afresh(cuboid(1, 1, 1), camera((0, 0, 5))))


@pytest.mark.parametrize("held", [None, False, True])
def test_a_scene_looks_through_a_camera_that_stands_in_another(needs_device, held):
    """The other names it too, holds it from the start, or comes to."""
    comes = signal(held is not False)

    def page():
        page.seen = camera((0, 0, 9))
        other = (scene(sphere(1), camera=page.seen) if held is None
                 else scene(sphere(1), computed(lambda: page.seen if comes() else None)))
        return box(scene(cuboid(1, 1, 1), directional_light(), camera=page.seen, height=SIZE, flex_shrink=0), other)

    session = standing(page)
    assert alike(drawn(session), afresh(cuboid(1, 1, 1), directional_light(), camera((0, 0, 9))))
    comes.set(True)
    session.frame()
    page.seen.position.z = 4
    assert alike(drawn(session), afresh(cuboid(1, 1, 1), directional_light(), camera((0, 0, 4))))
    if held is not None:
        comes.set(False)
        page.seen.position.z = 6
        assert alike(drawn(session), afresh(cuboid(1, 1, 1), directional_light(), camera((0, 0, 6))))


def test_a_camera_worked_out_of_what_changes_goes_with_it(needs_device):
    time, high = signal(0.0), signal(2.0)
    around = standing(lambda: scene(cuboid(1, 1, 1), kit.orbit_camera(time)))
    drawn(around)
    time.set(3.0)
    assert alike(drawn(around), afresh(cuboid(1, 1, 1), kit.orbit_camera(3.0)))
    fitted = standing(lambda: scene(cuboid(1, 1, 1), fit_camera(high)))
    drawn(fitted)
    high.set(3.0)
    assert alike(drawn(fitted), afresh(cuboid(1, 1, 1), fit_camera(3.0)))


def test_several_cameras_with_none_named_are_refused():
    with pytest.raises(ValueError, match=r"a scene with 2 cameras in it is told which one .*scene\(\.\.\., camera=\.\.\.\)"):
        standing(lambda: scene(camera(), camera((1, 0, 5)))).frame()


# -- the element -------------------------------------------------------------------


def test_a_scene_fills_what_holds_it_and_is_as_large_as_it_says(needs_device):
    def page():
        page.whole, page.part = scene(sphere(1)), scene(sphere(1), width=20, height=10, flex_shrink=0)
        return box(page.whole, page.part, box(height=14, flex_shrink=0))

    standing(page).frame()
    assert page.whole.bounds == (0, 0, 64, 40) and page.part.bounds == (0, 40, 20, 10)


def test_the_element_paints_the_background_and_the_scene_stands_over_it(needs_device):
    def page():
        return scene(plane(1, 1, material=material("#0000ff", unlit=True)), camera(orthographic=2),
                     background=linear_gradient("90deg", "#ff0000", "#00ff00"), border_radius=20)

    pixels = drawn(standing(page))

    def at(x, y):
        return pixels[4 * (y * SIZE + x):][:4]

    assert at(32, 32) == b"\x00\x00\xff\xff"
    assert at(4, 32)[0] > 200 and at(60, 32)[1] > 200 and at(0, 0)[0] < 50


def test_the_surroundings_are_seen_where_they_are_the_background_too(needs_device):
    def around():
        sky = Graphics(64, 32)
        sky.clear("#4488cc")
        return environment(sky, intensity=2000)

    def page():
        given = around()
        page.scene = scene(sphere(1), environment=given, background=given)
        return page.scene

    given = around()
    session = standing(page)
    assert alike(drawn(session), afresh(sphere(1), environment=given, background=given))
    assert page.scene.exposure == 1.0 and page.scene.tonemap == "tony"
    page.scene.exposure = 0.5
    assert alike(drawn(session), afresh(sphere(1), environment=given, background=given, exposure=0.5))


def test_a_scene_follows_how_many_places_of_a_pixel_it_is_told_to_look_in(needs_device):
    def things():
        return (cuboid(1, 1, 1, rotation=(0.3, 0.5, 0.1)), plane(9, 9, position=(0, 0, -1)),
                spot_light((1, 2, 5), radius=0.5, intensity=90_000, shadows=True))

    many = signal(None)

    def page():
        page.scene = scene(*things(), samples=many)
        return page.scene

    session = standing(page)
    for samples in (None, 1, 4, 16, None):
        many.set(samples)
        assert drawn(session) == afresh(*things(), samples=samples), samples


# -- refusals ----------------------------------------------------------------------


def refused(body, error, match):
    with pytest.raises(error, match=match):
        standing(body).frame()


@pytest.mark.parametrize("wrong, says", [(lambda ball: text("bad"), "an element is beside a scene and not in it"),
                                         (lambda ball: [ball, ball], "is twice in scene")])
def test_a_list_of_a_scene_that_cannot_be_shown_is_told_of_for_as_long_as_that_has_the_one_before(wrong, says):
    names, reports = signal(["a"]), []
    page = lambda: scene(each(names, lambda name: wrong(sphere(1)) if name == "bad" else sphere(1, key=name)), camera())
    live = Live(sketch=sketch(size=(SIZE, SIZE), fps=10)(page), report=reports.append)
    live.step(0.1)
    names.set(["a", "bad"])
    for _ in range(10):
        live.step(0.1)
        assert says in live.error and len(reports) == 1
    names.set(["a", "c"])
    live.step(0.1)
    live.step(0.1)
    assert live.error is None and len(reports) == 1


def test_what_cannot_be_is_refused_where_it_is_written_with_what_to_write():
    refused(lambda: sphere(1), TypeError, r"returns the one element .* not sphere\(\): .*stand in a scene, scene\(\.\.\.\)")
    refused(lambda: box(sphere(1)), TypeError, r"not sphere\(\): .*stand in a scene, scene\(\.\.\.\)")
    refused(lambda: scene(text("a")), TypeError, r"an element is beside a scene and not in it")
    refused(lambda: scene(material("red")), TypeError, r"a material is worn by a body")
    refused(lambda: scene(sphere), TypeError, "call it")

    def one_by_one(_):
        yield sphere(1)
        yield directional_light()

    refused(lambda: scene(each(signal([1]), one_by_one)), TypeError,
            r"a component answered <generator .*: return a list of the things, and do not yield them")
    refused(lambda: scene(sphere(1, material="red")), TypeError, r"give material=material\(color=\.\.\.\)")
    refused(lambda: scene(environment=Graphics(4, 2), ambient_intensity=5), ValueError, "drop ambient_intensity")
    refused(lambda: scene(tonemap="film"), ValueError, "'film' is not a tonemap")
    refused(lambda: scene(exposure=-1), ValueError, "a scene's exposure is more than 0")
    refused(lambda: box(when(signal(True), lambda: sphere(1))), TypeError, r"stand in a scene")

    def twice():
        ball = sphere(1)
        return scene(ball, group(ball))

    refused(twice, ValueError, r"sphere\(\) is given to .*, and stands in another already")

    def misspelt():
        sphere(1).positon = (0, 0, 0)

    refused(misspelt, AttributeError, r"sphere\(\) takes no 'positon': did you mean 'position'\?")

    def of_a_world():
        World(4, 4).render(scene())

    refused(of_a_world, TypeError, r"in the body of a component a scene is an element")

    def replaced():
        sphere(1).replace(position=(0, 0, 0))

    refused(replaced, TypeError, r"replace\(\) makes another .*: assign to it")

    def made_in_a_frame():
        @use_frame
        def late(frame):
            sphere(1)

        return scene()

    refused(made_in_a_frame, RuntimeError, r"sphere\(\.\.\.\) is called inside a function under @use_frame")

    def assigned_in_a_computed():
        ball = sphere(1)
        ball.scale = computed(lambda: setattr(ball, "position", (1, 1, 1)))
        return scene(ball)

    refused(assigned_in_a_computed, RuntimeError, r"'position' of sphere\(\) is assigned inside the function of a computed")
    standing(lambda: scene(one_by_one(1), each(signal([1]), lambda _: [*one_by_one(1)]))).frame()
    with pytest.raises(TypeError, match=r"scene\(\) was given 'width', which is of an element"):
        scene(width=5)


# -- instances ---------------------------------------------------------------------


def test_one_body_at_many_places_moves_as_one_and_follows_the_arrays_it_is_given(needs_device):
    spread, made = signal(1.0), {}

    def places(by):
        return [(-by, 0, 0), (by, 0, 0)]

    def page():
        made["many"] = instances(sphere(0.3, material=material("#c33")), computed(lambda: places(spread())))
        return scene(made["many"], directional_light())

    def described(by, position):
        many = instances(sphere(0.3, material=material("#c33")), places(by)).replace(position=position)
        return afresh(many, directional_light())

    session = standing(page)
    assert alike(drawn(session), described(1.0, (0, 0, 0)))
    spread.set(1.4)
    made["many"].position.y = 0.5
    assert alike(drawn(session), described(1.4, (0, 0.5, 0)))
    with pytest.raises(AttributeError, match="give instances.. a computed of the places"):
        made["many"].instances = None


@pytest.mark.parametrize("given", [None, "white"])
def test_a_body_given_to_instances_shares_its_material_with_them_and_takes_no_other_assignment(needs_device, given):
    made, places = {}, [(-1, 0, 0), (1, 0, 0)]

    def page():
        dot = made["dot"] = sphere(0.4, material=given and material(given), key="dot")
        made["many"] = instances(dot, places)
        return scene(made["many"], directional_light())

    session = standing(page)
    drawn(session)
    made["dot"].material.color = "red"
    assert alike(drawn(session), afresh(instances(sphere(0.4, material=material("red")), places), directional_light()))
    for word, value in {"scale": 2, "position": (1, 0, 0), "material": material("blue")}.items():
        with pytest.raises(AttributeError, match=rf"'{word}' of sphere.* given to instances\(\).* as in many\.{word} = "):
            setattr(made["dot"], word, value)
    with pytest.raises(AttributeError, match=r"as in many\.position\.x = "):
        made["dot"].position.x = 1


def test_instances_of_a_mesh_and_of_a_body_made_at_the_top_of_the_file_are_a_body_too(needs_device):
    top, places = sphere(0.4, material=material("red")), [(-1, 0, 0), (1, 0, 0)]

    def page():
        page.one, page.two = instances(space.Mesh("sphere", (0.3,)), places), instances(top, places)
        page.one.position.y = 1
        page.two.material.color = "blue"
        assert isinstance(page.one, Body) and isinstance(page.two, Body)
        return scene(page.one, page.two, directional_light())

    assert alike(drawn(standing(page)), afresh(
        instances(sphere(0.3), places).replace(position=(0, 1, 0)),
        instances(sphere(0.4, material=material("blue")), places), directional_light()))
    assert top.material.color == "red"


# -- what is hidden -----------------------------------------------------------------


KINDS = {
    "body": lambda **given: sphere(0.6, position=(0, 0, 1), **given),
    "group": lambda **given: group(group(sphere(0.6), point_light((0, 0, 3), intensity=50_000)), **given),
    "many": lambda **given: instances(sphere(0.3), [(-0.5, 0, 1), (0.5, 0, 1)], color=["#c33", "#3c6"], **given),
    "directional light": lambda **given: directional_light((0, -1, -1), shadows=True, **given),
    "point light": lambda **given: point_light((0, 1, 3), intensity=90_000, shadows=True, **given),
    "spot light": lambda **given: spot_light((0, 1, 4), intensity=90_000, shadows=True, **given),
    "rectangle of light": lambda **given: rect_light((0, 1, 4), intensity=90_000, **given),
    "disc of light": lambda **given: disk_light((0, 1, 4), intensity=90_000, **given),
}


@pytest.mark.parametrize("kind", KINDS)
def test_a_hidden_thing_of_each_kind_leaves_the_picture_that_is_without_it_and_nothing_is_made_as_it_comes_back(
        needs_device, kind):
    shown, made = signal(True), {}

    def page(*things):
        made["scene"] = scene(cuboid(4, 0.2, 4, position=(0, -1, 0), rotation=(0.4, 0, 0)), *things,
                              directional_light((-1, -2, -1), shadows=True), background="#99a", ambient_intensity=200)
        return made["scene"]

    without = drawn(standing(page))
    session = standing(lambda: page(KINDS[kind](visible=shown)))
    whole = drawn(session)
    assert whole != without
    shown.set(False)
    assert drawn(session) == without
    before = counts(made["scene"])
    shown.set(True)
    assert drawn(session) == whole
    assert told(before, counts(made["scene"])).keys() <= {"measured"}


def test_a_thing_may_come_hidden_and_be_shown_by_an_assignment(needs_device):
    made = {}

    def page():
        made.update(ball=sphere(0.8, visible=False), lamp=point_light((0, 0, 3), intensity=60_000, visible=False))
        assert (made["ball"].visible, made["lamp"].visible) == (False, False)
        return scene(made["ball"], made["lamp"], background="#000", ambient_intensity=300)

    session = standing(page)
    empty = drawn(session)
    assert max(empty[0::4]) <= 1
    made["ball"].visible = True
    dim = drawn(session)
    made["lamp"].visible = True
    assert sum(drawn(session)) > sum(dim) > sum(empty)
    assert "hidden" not in made["ball"].describe()
    made["ball"].visible = False
    assert made["ball"].describe().startswith("hidden object sphere")


def test_a_hidden_light_is_not_counted_among_the_ten_suns_a_scene_can_have(needs_device):
    every = signal(False)

    def suns(count):
        others = [directional_light((-1, -2, -1), visible=every) for _ in range(count - 1)]
        return scene(sphere(1), directional_light((-1, -2, -1)), *others, background="#000")

    alone = drawn(standing(lambda: suns(1)))
    session = standing(lambda: suns(11))
    assert drawn(session) == alone
    every.set(True)
    with pytest.raises(ValueError, match="the scene has 11 suns"):
        drawn(session)
    every.set(False)
    assert drawn(session) == alone


def test_what_is_hidden_goes_on_running_and_is_told_where_it_is_while_what_a_condition_leaves_out_ends():
    there, heard, asked = signal(True), [], {}

    def turned(name, **given):
        body = sphere(0.5, position=(1, 0, 0), **given)

        @use_frame
        def turn(frame):
            heard.append(name)
            body.position.x += 1
            asked[name] = body.to_global(), body.bounds.center

        on_cleanup(lambda: heard.append(f"{name} ends"))
        return body

    session = standing(lambda: scene(turned("hidden", visible=there), when(there, lambda: turned("left out"))))
    session.frame()
    there.set(False)
    session.frame()
    heard.clear()
    session.frame()
    assert heard == ["hidden"]
    at = asked["hidden"][0]
    session.frame()
    assert asked["hidden"] == ((at[0] + 1, 0, 0), (at[0] + 1, 0, 0))
    there.set(True)
    session.frame()
    session.frame()
    assert asked["hidden"][0][0] > asked["left out"][0][0], "the one that was left out began again where it begins"


def test_the_box_of_a_group_goes_round_what_is_hidden_in_it():
    def page():
        held = group(sphere(1), sphere(1, position=(4, 0, 0), visible=False))

        @use_frame
        def ask(frame):
            assert held.bounds.max == pytest.approx((5, 1, 1))

        return scene(held)

    standing(page).frame()


def test_visible_is_asked_only_the_truth_and_not_given_as_text():
    level, made = signal(3), {}

    def page():
        made["ball"] = sphere(1, visible=level)
        for make in (sphere, point_light):
            with pytest.raises(TypeError, match="'visible' of a thing in a scene takes True or False, or a signal or a "
                                                "computed of that, not 'hidden'"):
                make(*[1][:make is sphere], visible="hidden")
        with pytest.raises(AttributeError, match=r"camera\(\) takes no 'visible'"):
            camera().visible = False
        with pytest.raises(ValueError, match=r"'visible' is given to sphere\(\), which instances\(\) draws at many places"):
            instances(sphere(1, visible=False), [(0, 0, 0)])
        made["scene"] = scene(made["ball"])
        return made["scene"]

    session = standing(page)
    session.frame()
    stage = stage_of(made["scene"])
    assert not stage._wants(0.0)
    level.set(4)
    assert not stage._wants(0.0), "a level that is another and as true changes nothing"
    level.set(0)
    assert stage._wants(0.0)


@pytest.mark.parametrize("make", [lambda: sphere(1, visible=False), lambda: group(sphere(1), visible=False),
                                  lambda: instances(sphere(1), [(0, 0, 0)], visible=False),
                                  lambda: spot_light(visible=False)])
def test_a_value_is_not_hidden_but_left_out(make):
    with pytest.raises(TypeError, match="'visible' is given to .*leave the thing out of a frame that does not show it"):
        make()


# -- what part a thing has in the shadows ---------------------------------------------


OVERHEAD = {
    "sun": lambda **soft: directional_light((0, -1, 0), intensity=2_000, shadows=True, angular_size=soft.get("size", 0.0)),
    "lamp": lambda **soft: point_light((0, 6, 0), intensity=900_000, shadows=True, radius=soft.get("size", 0.0)),
    "spot": lambda **soft: spot_light((0, 6, 0), intensity=900_000, shadows=True, radius=soft.get("size", 0.0)),
    "rectangle": lambda **soft: rect_light((0, 6, 0), width=soft.get("size", 0.05), height=soft.get("size", 0.05),
                                           intensity=300_000, shadows=True),
    "disc": lambda **soft: disk_light((0, 6, 0), radius=soft.get("size", 0.03), intensity=300_000, shadows=True),
}
#: The bodies above the ground, left and right, as one body each and as one drawn at both places.
APART = ((-0.8, 1.5, 0), (0.8, 1.5, 0))


def ground(*things, lit=OVERHEAD["lamp"], floor=None, **soft):
    """Things over a floor that is seen from under them, four units across."""
    return scene(cuboid(8, 0.2, 8, **(floor or {})), *things, lit(**soft), background="#000", ambient_intensity=60, tonemap="none",
                 camera=camera((0, 1, 0), up=(0, 0, -1), orthographic=4))


def under(pixels):
    """How bright the floor is under the left body, under the right one, and between them."""
    return [pixels[4 * (SIZE // 2 * SIZE + x) + 1] for x in (SIZE // 2 - 15, SIZE // 2 + 15, SIZE // 2)]


def shaded(pixels):
    left, right, between = under(pixels)
    return left < 0.75 * between, right < 0.75 * between


@pytest.mark.parametrize("soft", [{}, {"size": 0.1}], ids=["hard", "soft"])
@pytest.mark.parametrize("light", OVERHEAD)
def test_one_told_to_cast_no_shadow_leaves_the_ground_under_it_lit_while_its_neighbours_shadow_stands(needs_device, light, soft):
    casts, made = signal(True), {}

    def page():
        made["scene"] = ground(sphere(0.4, position=APART[0], cast_shadow=casts), sphere(0.4, position=APART[1]),
                               lit=OVERHEAD[light], **soft)
        return made["scene"]

    session = standing(page)
    both = drawn(session)
    assert shaded(both) == (True, True)
    casts.set(False)
    one = drawn(session)
    assert shaded(one) == (False, True) and abs(under(one)[1] - under(both)[1]) <= 3
    before = counts(made["scene"])
    casts.set(True)
    assert drawn(session) == both
    assert told(before, counts(made["scene"])) == {}, "nothing is made anew for it"


@pytest.mark.parametrize("light", OVERHEAD)
def test_one_told_to_take_no_shadow_is_as_bright_under_anothers_as_beside_it(needs_device, light):
    many = lambda: instances(sphere(0.4), APART)

    def pixels(over=lambda: None, **floor):
        return drawn(standing(lambda: ground(over(), lit=OVERHEAD[light], floor=floor)))

    assert shaded(pixels(many)) == (True, True)
    assert shaded(pixels(lambda: group(many(), cast_shadow=False))) == (False, False)
    alone = pixels(receive_shadow=False)
    assert alike(pixels(many, receive_shadow=False), alone)


def test_a_group_says_it_for_what_it_holds_and_a_child_may_say_otherwise_in_a_function_and_in_a_class(needs_device):
    """What a sketch that is a class is told of a group is what one that is a function is told."""
    def over():
        return group(group(sphere(0.4, position=APART[0]), sphere(0.4, position=APART[1], cast_shadow=True)), cast_shadow=False)

    kept = drawn(standing(lambda: ground(over())))
    assert shaded(kept) == (False, True)
    assert alike(kept, afresh_of(lambda: ground(over())))


def afresh_of(make):
    shown = World(SIZE, SIZE)
    shown.render(make())
    return bytes(shown.image().rgba8())


def test_what_is_assigned_to_a_body_that_stands_and_taken_back_is_in_the_next_picture(needs_device):
    made = {}

    def page():
        made.update(left=sphere(0.4, position=APART[0]), right=sphere(0.4, position=APART[1]))
        made["held"] = group(made["left"], made["right"])
        made["scene"] = ground(made["held"])
        return made["scene"]

    session = standing(page)
    assert shaded(drawn(session)) == (True, True)
    before = counts(made["scene"])
    for thing, says, expected in (("held", False, (False, False)), ("left", True, (True, False)), ("held", True, (True, True)),
                                  ("left", False, (False, True)), ("left", None, (True, True)), ("held", None, (True, True))):
        made[thing].cast_shadow = says
        assert made[thing].cast_shadow is says
        assert shaded(drawn(session)) == expected, (thing, says)
    assert told(before, counts(made["scene"])) == {}
    made["left"].cast_shadow = False
    assert "casting no shadow" in made["left"].describe() and "shadow" not in made["right"].describe()


def test_what_it_says_of_the_shadows_is_asked_only_the_truth_and_of_what_can_have_a_part_in_them():
    def page():
        with pytest.raises(TypeError, match="'cast_shadow' of a thing in a scene takes True or False"):
            sphere(1, cast_shadow="none")
        with pytest.raises(ValueError, match=r"'receive_shadow' is given to the body .* write instances\(\.\.\., receive_shadow="):
            instances(sphere(1, receive_shadow=False), [(0, 0, 0)])
        with pytest.raises(TypeError, match="Did you mean 'cast_shadow'"):
            sphere(1, cast_shadows=False)
        return scene(sphere(1, cast_shadow=None))

    standing(page).frame()
    assert sphere(1, cast_shadow=0).cast_shadow is False
    with pytest.raises(ValueError, match="'cast_shadow' is given to the body"):
        instances(sphere(1, cast_shadow=False), [(0, 0, 0)])


# -- a kept picture is a fresh one --------------------------------------------------


@dataclasses.dataclass
class Told:
    """What a random history says a thing is, to be described afresh."""

    kind: str
    position: list
    rotation: list
    scale: float
    color: str
    holds: list
    # What a signal adds to each part of its place that follows it.
    follows: dict = dataclasses.field(default_factory=dict)
    visible: bool = True
    cast_shadow: bool | None = None
    receive_shadow: bool | None = None

    @property
    def shades(self):
        return dict(cast_shadow=self.cast_shadow, receive_shadow=self.receive_shadow)

    @property
    def place(self):
        return tuple(self.follows.get(axis, lambda: self.position[axis])() for axis in range(3))


def shape(kind, **given):
    return {"ball": lambda: sphere(0.5, **given), "block": lambda: cuboid(0.7, 0.9, 0.5, **given),
            "ring": lambda: torus(0.5, 0.15, **given)}[kind]()


def described(told):
    """What a sketch that is a class writes for it, but for the lights in it: nothing of what is hidden."""
    if not told.visible:
        return None
    placed = dict(position=told.place, rotation=tuple(told.rotation), scale=told.scale, **told.shades)
    if told.kind == "group":
        return group([described(each) for each in told.holds if each.kind != "lamp"], **placed)
    return shape(told.kind, material=material(told.color, roughness=0.5), **placed)


def lamps(told, around=()):
    """The lights in it, which are no part of a group there: each stands where the groups ``around`` it, the nearest
    first, carry it."""
    if not told.visible:
        return []
    if told.kind == "group":
        return [lamp for each in told.holds for lamp in lamps(each, (told, *around))]
    if told.kind != "lamp":
        return []
    place = told.place
    for each in around:
        carried = _turned(tuple(part * each.scale for part in place), quaternion(*each.rotation))
        place = tuple(part + by for part, by in zip(carried, each.place))
    return [point_light(place, color=told.color, intensity=40_000)]


def test_a_group_that_opens_and_closes_holds_the_same_bodies_again_with_what_was_assigned_meanwhile(needs_device):
    is_open, made = signal(True), []

    def fold(*things):
        return group(when(is_open, lambda: group(*things, position=(0.5, 0, 0))))

    around = lambda: (directional_light((-1, -2, -1.5)), camera((0, 0, 8)))

    def page():
        made.extend(shape(kind, material=material("#c33", roughness=0.5)) for kind in ("ball", "block"))
        return scene(fold(*made), *around(), background="#556")

    session = standing(page)
    session.frame()
    for turn in (1, 2):
        is_open.set(False)
        assert alike(drawn(session), afresh(*around(), background="#556"), 3)
        made[1].position = (turn, 1, 0)
        is_open.set(True)
        expected = afresh(group([shape("ball", material=material("#c33", roughness=0.5)),
                                 shape("block", material=material("#c33", roughness=0.5), position=(turn, 1, 0))],
                                position=(0.5, 0, 0)), *around(), background="#556")
        assert alike(drawn(session), expected, 3)


def test_a_group_that_opens_before_another_with_its_body_shuts_holds_that_in_the_frame_it_does():
    first, second = signal(True), signal(False)

    def page():
        ball = sphere(1, key="ball")
        return scene(*(when(is_open, lambda key=key: group(ball, key=key))
                       for is_open, key in ((first, "one"), (second, "other"))))

    with mount(page, size=(SIZE, SIZE), fps=10) as mounted:
        second.set(True)
        with pytest.raises(ValueError, match="stands in another already"):
            mounted.advance()
        mounted.advance()
        assert mounted.children(mounted.find(key="one")) == [mounted.find(key="ball")] and not mounted.find_all(key="other")
        first.set(False)
        mounted.advance()
        assert mounted.children(mounted.find(key="other")) == [mounted.find(key="ball")] and not mounted.find_all(key="one")


def test_a_row_whose_body_stands_in_another_group_is_told_of_until_it_has_that():
    first, second = signal(True), signal(False)

    def page():
        ball = sphere(1, key="ball")
        return scene(*(group(when(is_open, lambda: ball), key=key) for is_open, key in ((first, "one"), (second, "other"))))

    with mount(page, size=(SIZE, SIZE), fps=10) as mounted:
        second.set(True)
        with pytest.raises(ValueError, match=r"comes into group\(.*stands in another already"):
            mounted.advance()
        for _ in range(10):
            mounted.advance()
            assert "stands in another already" in mounted._live.error and "raised for the row of when(" in mounted._live.error
        first.set(False)
        mounted.advance()
        mounted.advance()
        assert mounted.children(mounted.find(key="other")) == [mounted.find(key="ball")] and mounted._live.error is None


def test_equal_items_are_bodies_of_their_own_in_a_scene(needs_device):
    colors, made = signal(["#c33", "#36c", "#c33"]), []

    def ball(color):
        made.append(color)
        return shape("ball", material=material(color, roughness=0.5), position=(2 * len(made) - 4, 0, 0))

    around = lambda: (directional_light((-1, -2, -1.5)), camera((0, 0, 8)))
    session = standing(lambda: scene(each(colors, ball), *around(), background="#556"))
    session.frame()
    for listed, places in ((["#36c", "#c33"], (0, 2)), (["#c33", "#36c"], (2, 0))):
        colors.set(listed)
        session.frame()
        expected = afresh(*(shape("ball", material=material(color, roughness=0.5), position=(place, 0, 0))
                            for color, place in zip(listed, places)), *around(), background="#556")
        assert alike(drawn(session), expected, 3) and len(made) == 3


@pytest.mark.filterwarnings("ignore:.*followed a signal")
@pytest.mark.parametrize("seed", range(6))
def test_after_any_history_the_picture_is_that_of_the_scene_described_afresh(needs_device, seed):
    chance = random.Random(seed)
    lists, model_of, shift = {}, {}, signal(0.0)
    numbers = iter(range(10_000))

    def told(depth=0):
        kind = chance.choice(["ball", "block", "ring", "lamp"] + ["group"] * (depth < 2))
        return Told(kind, [chance.uniform(-2, 2) for _ in range(3)], [chance.uniform(-3, 3) for _ in range(3)],
                    chance.uniform(0.4, 1.2), chance.choice(["#c33", "#3c6", "#36c", "#eee"]), [],
                    visible=chance.random() < 0.8, cast_shadow=chance.choice([None, None, False, True]),
                    receive_shadow=chance.choice([None, None, False, True]))

    def component(number):
        """A row: the thing its number is told of, whose own things are the rows of a list of its own."""
        said, depth = model_of[number]
        placed = dict(position=tuple(said.position), rotation=tuple(said.rotation), scale=said.scale, visible=said.visible)
        if said.kind == "group":
            lists[number] = signal([])
            made = group(each(lists[number], component), **placed, **said.shades)
        elif said.kind == "lamp":
            made = point_light(tuple(said.position), color=said.color, intensity=40_000, visible=said.visible)
        else:
            made = shape(said.kind, material=material(said.color, roughness=0.5), **placed, **said.shades)
        things[number] = made
        return made

    things = {}
    root = Told("group", [0, 0, 0], [0, 0, 0], 1, "", [])
    model_of[-1] = root, 0
    lists[-1] = signal([])
    page = lambda: scene(each(lists[-1], component), directional_light((-1, -2, -1.5), shadows=True), camera((0, 0, 8)), background="#556")
    session = standing(page)
    session.frame()

    def holders():
        found, waiting = [], [(-1, root)]
        while waiting:
            number, said = waiting.pop()
            found.append((number, said))
            waiting += [(each, model_of[each][0]) for each in lists[number].peek() if each in lists]
        return found

    for step in range(24):
        for _ in range(chance.randint(1, 4)):
            number, holder = chance.choice(holders())
            inside = list(lists[number].peek())
            act = chance.random()
            if act < 0.45 or not inside:
                if sum(len(each.holds) for _, each in holders()) > 14:
                    continue
                new = next(numbers)
                model_of[new] = told(model_of[number][1] + 1), model_of[number][1] + 1
                place = chance.randint(0, len(inside))
                inside.insert(place, new)
                holder.holds.insert(place, model_of[new][0])
                lists[number].set(inside)
            elif act < 0.6:
                place = chance.randrange(len(inside))
                del inside[place], holder.holds[place]
                lists[number].set(inside)
            elif act < 0.7:
                order = list(range(len(inside)))
                chance.shuffle(order)
                holder.holds[:] = [holder.holds[each] for each in order]
                lists[number].set([inside[each] for each in order])
            else:
                chosen = chance.choice(inside)
                if chosen not in things:
                    continue
                said, thing = model_of[chosen][0], things[chosen]
                axis = chance.randrange(3)
                value = chance.uniform(-2, 2)
                said.position[axis] = value
                said.follows.pop(axis, None)
                setattr(thing.position, "xyz"[axis], value)
                if chance.random() < 0.3:
                    said.follows[axis] = lambda value=value: value + shift.peek()
                    setattr(thing.position, "xyz"[axis], computed(lambda value=value: value + shift()))
                if chance.random() < 0.4:
                    thing.visible = said.visible = not said.visible
                if said.kind != "lamp" and chance.random() < 0.4:
                    word = chance.choice(["cast_shadow", "receive_shadow"])
                    setattr(said, word, chance.choice([None, False, True]))
                    setattr(thing, word, getattr(said, word))
                if said.kind != "lamp":
                    said.rotation[axis] = value
                    setattr(thing.rotation, "xyz"[axis], value)
                    said.scale = chance.uniform(0.4, 1.2)
                    thing.scale = said.scale
                if said.kind not in ("lamp", "group"):
                    said.color = chance.choice(["#c33", "#3c6", "#36c", "#eee"])
                    thing.material.color = said.color
        if chance.random() < 0.5:
            shift.set(chance.uniform(-1, 1))
        if chance.random() < 0.4:
            expected = afresh(described(root), *lamps(root), directional_light((-1, -2, -1.5), shadows=True), camera((0, 0, 8)), background="#556")
            assert alike(drawn(session), expected, 3), (seed, step)


@pytest.mark.parametrize("seed", range(6))
def test_things_that_go_anywhere_and_come_back_are_drawn_as_the_scene_described_afresh(needs_device, seed):
    chance = random.Random(seed)
    # Every holder reads the one signal that says what each of them holds, so all are told of every change.
    groups, bodies, state = ["g0", "g1", "g2"], ["ball", "block", "ring", "lamp"], signal({})
    model = {name: Told("group" if name in groups else name, [chance.uniform(-1, 1) for _ in range(3)],
                        [chance.uniform(-3, 3) for _ in range(3)], chance.uniform(0.6, 1.1),
                        chance.choice(["#c33", "#3c6", "#36c"]), []) for name in groups + bodies}
    roots = ["root", "beside"]
    model |= {name: Told("group", [0, 0, 0], [0, 0, 0], 1, "", []) for name in roots}
    things = {}

    def holds(name):
        return computed(lambda: [things[each] for each in state().get(name, ())])

    def page():
        for name, said in model.items():
            placed = dict(position=tuple(said.position), rotation=tuple(said.rotation), scale=said.scale)
            if name in groups:
                things[name] = group(holds(name), **placed)
            elif name == "lamp":
                things[name] = point_light(tuple(said.position), color=said.color, intensity=40_000)
            elif name not in roots:
                things[name] = shape(name, material=material(said.color, roughness=0.5), **placed)
        return row(scene(holds(name), directional_light((-1, -2, -1.5)), camera((0, 0, 6)), background="#556")
                   for name in sides)

    sides = chance.sample(roots, 2)
    session = standing(page, (2 * SIZE, SIZE))
    session.frame()
    for step in range(16):
        held = {name: [] for name in (*roots, *groups)}
        for name in chance.sample(groups + bodies, 7):
            # A group stands in the scene or in one before it, so that none comes to be in itself.
            within = [*roots, *(groups[:groups.index(name)] if name in groups else groups)]
            if chance.random() < 0.75:
                held[chance.choice(within)].append(name)
        state.set(held)
        for name, each in held.items():
            model[name].holds[:] = [model[one] for one in each]
        moved = chance.choice(groups + bodies)
        model[moved].position[0] = things[moved].position.x = chance.uniform(-1, 1)
        pixels = drawn(session)
        for side, name in enumerate(sides):
            shown = b"".join(pixels[4 * SIZE * (2 * line + side):][:4 * SIZE] for line in range(SIZE))
            expected = afresh(described(model[name]), *lamps(model[name]), directional_light((-1, -2, -1.5)),
                              camera((0, 0, 6)), background="#556")
            assert alike(shown, expected, 3), (seed, step, name)
