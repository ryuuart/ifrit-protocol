import math

import pytest

import sigil
from sigil import Graphics, Path, Session, kit, sketch, solids
from sigil.page import Page, div, image
from sigil.compositor import shader, solid, stack
from sigil.painter import Painter
from sigil.world import (
    Mesh, World, camera, cuboid, curved_plane, directional_light, dodecahedron, fit_camera, group, heightfield, lathe,
    lumens, material, model, parametric, plane, point_light, quaternion, scene, sphere, spot_light, texture,
)
from sigil.world import setting, values


def test_a_scene_is_values_with_objects_told_apart_by_key_or_place():
    page = Graphics(40, 30)
    made = scene(
        plane(4, 3, material=material(color_texture=page), key="card"),
        [sphere(1, position=(2, 0, 0)), None, directional_light((0, -1, 0))],
        point_light((1, 2, 3)),
        camera((0, 1, 8), fov=math.radians(30)),
        background="#102030", bloom=0.2, tonemap="aces",
    )
    assert made._keys == ["card", "#1"]
    assert [type(light).__name__ for light in made.lights] == ["DirectionalLight", "PointLight"]
    assert made.camera.position == (0.0, 1.0, 8.0)
    assert made.describe().splitlines() == [
        "scene background #102030, ambient #ffffff 80, tonemap aces, bloom 0.2",
        "camera at (0 1 8) toward (0 0 0) fov 30deg",
        "directional light along (0 -1 0) #ffffff 10000 lux",
        "point light at (1 2 3) #ffffff 1e+06 lumens",
        "object card: rectangle 4 by 3 at (0 0 0)",
        "  #ffffff, wearing graphics 40 by 30, metallic 0 roughness 0.5",
        "object #1: sphere 1 at (2 0 0)",
        "  #ffffff, metallic 0 roughness 0.5",
    ]
    # What a scene wears is a surface of whatever paints it: the drawing,
    # made at the size it is worn at.
    painter = Painter()
    lowered, wears = made._staged(painter)
    assert lowered["objects"][0]["material"]["texture"] == "texture"
    assert wears == {"texture": "texture"}
    assert sorted(painter.surfaces) == ["graphics", "texture"]
    worn = painter.surfaces["texture"]
    assert (worn.describe(), worn.width, worn.height, worn.density) == ("source graphics", 40.0, 30.0, 1.0)
    assert lowered["background"] == pytest.approx((16 / 255, 32 / 255, 48 / 255, 1.0))

    with pytest.raises(ValueError, match="two objects in the scene are keyed 'a'"):
        scene(plane(1, 1, key="a"), plane(1, 1, key="a"))
    with pytest.raises(TypeError, match="made of objects, lights and a camera"):
        scene("page")
    with pytest.raises(ValueError, match="'filmic' is not a tonemap"):
        scene(tonemap="filmic")
    with pytest.raises(TypeError, match="a picture has no size of its own"):
        texture(sigil.Picture())
    with pytest.raises(TypeError, match="the maker itself, not the name 'page'"):
        texture("page")


def test_turns_and_shapes_are_what_their_words_say():
    # A quarter turn about y carries the right of a plane straight away
    # from the viewer; turns about x, y and z are made in that order.
    x, y, z, w = quaternion(0, math.pi / 2, 0)
    assert (x, y, z, w) == pytest.approx((0, math.sqrt(0.5), 0, math.sqrt(0.5)))
    assert quaternion(axis=(0, 2, 0), angle=math.pi / 2) == pytest.approx((x, y, z, w))
    assert quaternion(math.pi / 2, math.pi / 2, 0) == pytest.approx((0.5, 0.5, -0.5, 0.5))

    # A curved plane is as wide along its curve as a flat one, and its edges
    # go away from the viewer when the angle is positive.
    curved = curved_plane(2.0, 1.0, math.pi, width_segments=8).mesh
    positions, normals, uvs, indices = curved.measures
    assert curved.kind == "triangles" and len(positions) == 18 and len(indices) == 8 * 6
    radius = 2.0 / math.pi
    assert positions[0] == pytest.approx((-radius, 0.5, -radius))
    assert positions[4] == pytest.approx((0.0, 0.5, 0.0))
    assert normals[0] == pytest.approx((-1.0, 0.0, 0.0), abs=1e-9)
    assert uvs[0] == (0.0, 0.0) and uvs[-1] == (1.0, 1.0)
    assert curved_plane(2.0, 1.0, 0.0).mesh.kind == "rectangle"

    # A relief with no depth faces the viewer everywhere, and what a mesh
    # given without normals faces is left to be worked out as it is shown.
    positions, normals, _, _ = heightfield(2, 2, lambda u, v: 0.0, width_segments=2, height_segments=2).mesh.measures
    assert positions[0] == (-1.0, 1.0, 0.0) and all(normal == pytest.approx((0, 0, 1)) for normal in normals)
    assert Mesh.triangles([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [0, 1, 2]).measures[1] is None
    with pytest.raises(ValueError, match="whole triangles over its 3 points"):
        Mesh.triangles([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [0, 1, 5])

    # A profile turned in a scene is the mesh solids makes of it, a path's as
    # much as that of pairs; a surface faces the side from which u runs right
    # and v down; a solid's faces are flat and face outward.
    for profile in ([(1, 0), (1, 2)], Path.from_svg("M 1 0 L 1 -2")):
        assert lathe(profile).mesh is solids.lathe(profile)
        assert lathe(profile, segments=4, position=(1, 0, 0)).mesh is solids.lathe(profile, segments=4)
    positions, normals, _, _ = parametric(lambda u, v: (u, -v, 0.0), width_segments=2, height_segments=2).mesh.measures
    assert all(normal == pytest.approx((0, 0, 1)) for normal in normals)
    # Where a side of the plane is drawn together to a point, as at a ball's
    # poles, the surface still faces away from its middle there.
    ball = parametric(lambda u, v: (math.sin(math.pi * v) * math.sin(math.tau * u), math.cos(math.pi * v),
                                    math.sin(math.pi * v) * math.cos(math.tau * u)), width_segments=8,
                      height_segments=4)
    positions, normals, _, _ = ball.mesh.measures
    assert all(normal == pytest.approx(point, abs=1e-2) for point, normal in zip(positions, normals))
    positions, normals, _, indices = dodecahedron(1.0).mesh.measures
    assert len(positions) == 12 * 5 and len(indices) == 12 * 3 * 3
    assert all(math.hypot(*point) == pytest.approx(1.0) for point in positions)
    assert all(sum(a * b for a, b in zip(point, normal)) > 0.7 for point, normal in zip(positions, normals))

    # A group places its objects as one body: scaled, turned, then moved.
    arm, hand = group(sphere(1, position=(1, 0, 0), key="arm"), cuboid(1, 1, 1, position=(0, 2, 0)),
                      position=(0, 0, 5), rotation=(0, 0, math.pi / 2), scale=2, key="body")
    assert arm.position == pytest.approx((0, 2, 5)) and arm.scale == (2.0, 2.0, 2.0) and arm.key == "body/arm"
    assert hand.position == pytest.approx((-4, 0, 5)) and hand.key == "body/#1"
    assert hand.rotation == pytest.approx(quaternion(0, 0, math.pi / 2))
    moved = arm.replace(position=(1, 1, 1), key="elsewhere")
    assert (moved.position, moved.key, moved.scale) == ((1.0, 1.0, 1.0), "elsewhere", arm.scale)

    # A three-point rig is a key in front, a fill across and a light behind.
    key, fill, back = kit.three_point(0.0, "30deg")
    assert key.direction == pytest.approx((0, -0.5, -math.cos(math.radians(30))))
    assert fill.direction[0] < 0 and back.direction[2] > 0

    # A camera in orbit starts in front of what it looks at, goes on to the right
    # and is back after a period; one turned back goes the other way.
    middle = (1.0, 2.0, 3.0)
    for time, place in ((0, (1, 3, 8)), (1.5, (6, 3, 3)), (3, (1, 3, -2)), (6, (1, 3, 8)), (-1.5, (-4, 3, 3))):
        seen = kit.orbit_camera(time, 5, 1, period=6, target=middle, fov=0.7)
        assert (seen.position, seen.target, seen.fov) == (pytest.approx(place), middle, 0.7)
        assert kit.orbit_camera(-time, 5, 1, period=-6, target=middle).position == pytest.approx(place)
    assert kit.orbit_camera(0, 5, 1, azimuth="90deg").position == pytest.approx((5, 1, 0))
    with pytest.raises(ValueError, match="radius is more than 0 units, not 0"):
        kit.orbit_camera(0, 0)
    with pytest.raises(ValueError, match="number of seconds that is not 0, not 0"):
        kit.orbit_camera(0, period=0)
    with pytest.raises(ValueError, match="an orbit's time is a finite number"):
        kit.orbit_camera(math.nan)
    with pytest.raises(ValueError, match="an orbit's height is a finite number"):
        kit.orbit_camera(0, height=math.inf)

    # A camera that faces a height sees exactly that height at its target.
    seen = fit_camera(4.0, fov=math.radians(90))
    assert seen.position == pytest.approx((0.0, 0.0, 2.0))

    # An object holds the material it is given, and a plain one of its own where it is given none.
    steel = material("#888888", metallic=1.0)
    assert cuboid(1, 1, 1, material=steel).material is steel
    assert cuboid(1, 1, 1).material.describe() == "#ffffff, metallic 0 roughness 0.5"


def flat(*things, **settings):
    """A scene seen with no perspective and no tonemap, two units from bottom to top."""
    return scene(*things, camera(orthographic=2.0), tonemap="none", **settings)


def test_a_world_wears_another_maker(needs_device):
    @sketch(size=(64, 64))
    class Worn:
        def setup(self):
            self.world = World(64, 64)

        def draw(self):
            canvas = self.context.canvas
            canvas.clear("#ff0000")
            canvas.no_stroke()
            canvas.fill("#00ff00")
            canvas.rect(0, 0, 32, 32)
            self.world.render(flat(plane(1, 1, material=material(color_texture=canvas, unlit=True))))
            return stack(solid("#0000ff"), self.world)

    frame = Session(Worn).frame(0.0)
    # The canvas is on the plane, so it is not also laid over the frame.
    assert str(frame.composition).splitlines() == ["stack", "  solid #0000ffff", "  source world"]
    assert frame.needs_device
    assert "object #0: rectangle 1 by 1" in frame.transcript()
    image = frame.render()
    # The plane covers the middle half of the frame with the canvas the
    # right way up, and the frame's background shows around it.
    assert image.pixel(22, 22) == (0, 255, 0, 255)
    assert image.pixel(42, 42) == (255, 0, 0, 255)
    assert image.pixel(4, 4) == (0, 0, 255, 255)
    with pytest.raises(ValueError, match="a world in it, which only a graphics device draws"):
        frame.render("cpu")
    with pytest.raises(ValueError, match="a graphics device renders, not a picture"):
        frame.picture()


def test_a_page_shows_a_world(needs_device, needs_page_engine):
    @sketch(size=(64, 64))
    class Figure:
        def setup(self):
            self.face = Graphics(8, 8)
            self.world = World(32, 32)
            self.page = Page(64, 64)

        def draw(self):
            self.face.clear("#ff0000")
            worn = material(color_texture=self.face, unlit=True)
            self.world.render(flat(plane(1, 1, material=worn), background="#000000"))
            self.page.render(div(image(self.world), padding=16))
            return self.page

    image_ = Session(Figure).render(0.0)
    # The world is a 32 unit figure 16 units in; its plane fills its middle half.
    assert image_.pixel(32, 32) == (255, 0, 0, 255)
    assert image_.pixel(18, 18) == (0, 0, 0, 255)
    assert image_.pixel(4, 4) == (0, 0, 0, 0)


def test_a_maker_that_shows_itself_is_refused(needs_device, needs_page_engine):
    @sketch(size=(32, 32))
    class Loop:
        def setup(self):
            self.world = World(32, 32)
            self.page = Page(32, 32)

        def draw(self):
            self.page.render(image(self.world, width=32, height=32))
            self.world.render(flat(plane(1, 1, material=material(color_texture=self.page))))
            return self.page

    with pytest.raises(ValueError, match="shown inside itself"):
        Session(Loop).frame(0.0)


def test_a_cuboid_with_a_radius_is_rounded_and_without_one_is_sharp(needs_device):
    assert cuboid(1, 2, 3).mesh._lower() == cuboid(1, 2, 3, radius=0).mesh._lower() == ("box", 1.0, 2.0, 3.0)
    assert cuboid(1, 2, 3, radius=0.25).mesh.describe() == "box 1 by 2 by 3 rounded 0.25"
    for refused in (-0.1, math.inf, math.nan):
        with pytest.raises(ValueError, match="^'radius' takes "):
            cuboid(1, 1, 1, radius=refused)
    for refused in ("5px", None, True, [1]):
        with pytest.raises(TypeError, match="^'radius' takes how round the edges of a cuboid are, 0 or more, .*, not "):
            cuboid(1, 1, 1, radius=refused)
    shown = World(64, 64)

    def drawn(body):
        shown.render(scene(body, directional_light((0, 0, -1), intensity=0.4 * WHITE), camera(orthographic=2.0),
                           background="black", ambient_intensity=0, tonemap="none", samples=1))
        return shown.image()

    stone = material(roughness=1.0)
    sharp, round_, ball = (drawn(cuboid(1.5, 1.5, 1.5, radius=radius, material=stone)) for radius in (0, 0.3, 9))
    corner, edge, middle = (9, 9), (9, 32), (32, 32)
    assert light(sharp, *corner) == light(sharp, *edge) == light(sharp, *middle) == pytest.approx(0.4, abs=0.02)
    assert light(round_, *corner) == 0 and light(round_, *middle) == light(sharp, *middle)
    assert 0 < light(round_, *edge) < 0.75 * light(round_, *middle)
    # As far as the flat runs it is lit alike, and from there on less and less.
    along = [light(round_, x, 32) for x in range(32, 56)]
    assert all(near >= far - 0.004 for near, far in zip(along, along[1:]))
    assert max(near - far for near, far in zip(along[:-2], along[1:-1])) < 0.1
    whole = drawn(sphere(0.75, material=stone))
    assert sum(abs(light(ball, x, 32) - light(whole, x, 32)) for x in range(64)) / 64 < 0.01


def test_a_mesh_far_from_its_own_origin_is_shaded_as_the_same_mesh_near_it(needs_device):
    def drawn(normals, off):
        side = range(25)
        points = [(column / 12 - 1 + off, 1 - row / 12 + off, 0.1 * math.sin(column / 2 + row / 3) + off)
                  for row in side for column in side]
        corners = [row * 25 + column for row in side[:-1] for column in side[:-1]]
        indices = [corner + step for corner in corners for step in (0, 25, 1, 1, 25, 26)]
        world = World(64, 64)
        shape = model(Mesh.triangles(points, indices, normals), position=(-off, -off, -off))
        world.render(flat(shape, directional_light((-2, -1, -1))))
        rows = world.image().rgba8()
        # The rim, whose points are in fewer triangles, is left out.
        return b"".join(rows[(row * 64 + 8) * 4:(row * 64 + 56) * 4] for row in range(8, 56))

    # The way the wave itself faces, for the points to be told.
    slope = [0.1 * math.cos(column / 2 + row / 3) for row in range(25) for column in range(25)]
    told = [(-each * 6, each * 4, 1.0) for each in slope]
    for off in (0.0, 1e4, 1e5):
        apart = max(abs(one - other) for one, other in zip(drawn(None, off), drawn(told, off)))
        assert apart <= 8, f"{off} off"


def test_a_mesh_given_point_by_point_is_read_once_however_many_frames_show_it(needs_device, monkeypatch):
    from sigil import _native

    read = []
    triangles = _native.Triangles
    monkeypatch.setattr(_native, "Triangles", lambda *lists: read.append(len(lists[0])) or triangles(*lists))
    mesh = Mesh.triangles([(-1, -1, 0), (1, -1, 0), (-1, 1, 0)], [0, 1, 2])
    # The points are kept as they were given, so nothing changes them under a mesh read once.
    assert all(part is None or isinstance(part, tuple) for part in mesh.measures)

    @sketch(size=(32, 32))
    class Shown:
        def setup(self):
            self.world = World(32, 32)

        def draw(self):
            moved = self.context.clock.time / 1000
            self.world.render(flat(model(mesh, position=(moved, 0, 0), material=material(unlit=True))))
            return self.world

    session = Session(Shown)
    for step in range(5):
        image = session.frame(step / 60).render()
        assert image.pixel(4, 27) == (255, 255, 255, 255) and image.pixel(27, 4)[3] == 0
    assert read == [3]


def test_light_falls_on_a_world(needs_device):
    lit = scene(sphere(0.9), directional_light((1, 0, -0.3), intensity=8000), camera(orthographic=2.0),
                ambient_intensity=0.0, background="#000000", tonemap="none")
    shown = World(64, 64)
    shown.render(lit)
    image = shown.image()
    assert image.pixel(12, 32)[0] > image.pixel(52, 32)[0] + 60


def light(image, x, y):
    """A grey pixel of an image as light."""
    part = image.pixel(x, y)[0] / 255
    return part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4


#: The light in lux under which a white matte surface shows white.
WHITE = 998 * math.pi


def matte(*lights, **settings):
    """A white matte plane that fills the frame, under the lights and nothing else."""
    return flat(plane(9, 9, material=material(roughness=1.0)), *lights,
                **{"ambient_intensity": 0.0, "background": "#000000", **settings})


def test_a_point_light_reaches_as_far_as_its_range(needs_device):
    shown = World(32, 32)
    far = dict(intensity=0.5 * WHITE * 4 * math.pi * 300 ** 2)
    shown.render(matte(point_light((0, 0, 300), **far)))
    assert light(shown.image(), 16, 16) == pytest.approx(0.5, abs=0.03)
    shown.render(matte(point_light((0, 0, 300), range=200, **far)))
    assert light(shown.image(), 16, 16) == 0
    assert spot_light(range=9).describe().endswith("lumens reaching 9 whole within 24deg and gone by 30deg")
    assert "reaching" not in spot_light().describe()
    assert point_light(range=math.inf) == point_light(range=None)
    with pytest.raises(ValueError, match="a light's range is more than 0, or None"):
        point_light(range=0)


def test_every_angle_of_a_scene_is_read_from_text_as_from_radians():
    sixty = math.radians(60)
    for made in (lambda angle: camera(fov=angle), lambda angle: fit_camera(2, fov=angle),
                 lambda angle: kit.orbit_camera(0, azimuth=angle, fov=angle), lambda angle: curved_plane(2, 1, angle).mesh.describe(),
                 lambda angle: spot_light((0, 1, 0), inner_cone_angle=0, outer_cone_angle=angle),
                 lambda angle: directional_light((0, -1, 0), angular_size=angle),
                 lambda angle: material("#888888", anisotropy=1, anisotropy_rotation=angle).describe()):
        assert made("60deg") == made(sixty) != made("50deg")
    assert quaternion("60deg", "0.5rad", "10grad") == pytest.approx(quaternion(sixty, 0.5, math.pi / 20))
    assert quaternion(axis=(0, 1, 0), angle="60deg") == pytest.approx(quaternion(0, sixty, 0))
    with pytest.raises(TypeError, match=r"a rotation is three turns .* in radians, or .* such as quaternion\('90deg', 0, 0\)"):
        cuboid(1, 1, 1, rotation=("90deg", 0, 0))


def test_a_camera_whose_lens_or_depth_shows_nothing_is_refused_by_name():
    for made in (camera, lambda **given: fit_camera(2, **given), lambda **given: kit.orbit_camera(0, **given)):
        for far in (0, -1, math.nan, math.inf):
            with pytest.raises(ValueError, match="a camera's far is a finite number of more than 0"):
                made(far=far)
        for near in (0, -1, math.nan):
            with pytest.raises(ValueError, match="a camera's near is a finite number of more than 0"):
                made(near=near)
        with pytest.raises(ValueError, match="a camera's near is less than its far"):
            made(near=2, far=1)
        for fov in (0, -1, math.pi, "0deg", "180deg"):
            with pytest.raises(ValueError, match="a camera's fov is more than 0 and less than 180deg"):
                made(fov=fov)
        for fov in (math.nan, math.inf):
            with pytest.raises(ValueError, match="'fov' takes a finite number"):
                made(fov=fov)
        with pytest.raises(ValueError, match="'40' is not an angle for 'fov': write a number of radians, or text ending in deg"):
            made(fov="40")
    assert camera(near=-5, orthographic=3).near == -5


def test_what_lies_past_a_cameras_far_is_lit_as_the_rest_is(needs_device):
    shown = World(32, 32)
    for distance in (500, 3000):
        lamps = [point_light((0, 0, 100), range=400, intensity=lumens(0.4 * WHITE, 100)),
                 spot_light((0, 0, 100), outer_cone_angle=0.5, intensity=lumens(0.4 * WHITE, 100))]
        for one in lamps:
            seen = camera((0, 0, distance), fov=2 * math.atan(100 / distance))
            shown.render(scene(plane(9e4, 9e4, material=material(roughness=1.0)), one, seen, ambient_intensity=0.0,
                               background="#000000", tonemap="none"))
            assert light(shown.image(), 16, 16) == pytest.approx(0.4, abs=0.03), (distance, one.describe())


def test_a_light_is_stated_by_what_it_delivers(needs_device):
    shown = World(32, 32)

    def lit(light_):
        shown.render(matte(light_))
        return light(shown.image(), 16, 16)

    # Lights of every kind that deliver as much light a surface alike, however far off those with a place stand.
    steady = lit(directional_light((0, 0, -1), intensity=0.4 * WHITE))
    assert steady == pytest.approx(0.4, abs=0.03)
    for distance in (4, 400):
        assert lit(point_light((0, 0, distance),
                               intensity=lumens(0.4 * WHITE, distance))) == pytest.approx(steady, abs=0.01)
        narrow = spot_light((0, 0, distance), outer_cone_angle=0.2, intensity=lumens(0.4 * WHITE, distance))
        assert lit(narrow) == pytest.approx(steady, abs=0.01)
    with pytest.raises(ValueError, match="more than 0 units away, not 0"):
        lumens(100, 0)


def test_a_spots_cone_is_told_by_its_two_angles(needs_device):
    told = spot_light(inner_cone_angle="8deg", outer_cone_angle="22deg")
    assert (told.inner_cone_angle, told.outer_cone_angle) == pytest.approx((math.radians(8), math.radians(22)))
    assert told.describe().endswith("whole within 8deg and gone by 22deg")
    assert spot_light(outer_cone_angle="0.125turn") == spot_light(outer_cone_angle=math.pi / 4)
    for refused in (dict(outer_cone_angle=0), dict(outer_cone_angle="90deg"), dict(outer_cone_angle=math.nan),
                    dict(inner_cone_angle=-0.1), dict(inner_cone_angle="31deg"), dict(inner_cone_angle="8")):
        with pytest.raises(ValueError, match=next(iter(refused))):
            spot_light(**refused)

    # A little off the axis a cone that is whole that far out is as bright as
    # in its middle, and one that softens from its middle on is not.
    shown = World(32, 32)

    def off(**cone):
        shown.render(matte(spot_light((0, 0, 4), outer_cone_angle=0.2, intensity=lumens(0.5 * WHITE, 4), **cone)))
        return light(shown.image(), 25, 16) / light(shown.image(), 16, 16)

    assert off() == pytest.approx(1, abs=0.05) and off(inner_cone_angle=0) < 0.8


def test_the_edge_of_a_body_is_smooth_at_one_pixel_a_unit_unless_the_scene_says_otherwise(needs_device):
    board = plane(4, 4, position=(-2, 0, 0), rotation=(0, 0, 1 / 32), material=material("black", unlit=True))
    shown = World(64, 64)

    def steps(pixel_ratio=1, **settings):
        """The greys between the board and what is behind it."""
        shown.render(scene(board, camera(orthographic=2.0), background="white", **settings))
        return {*shown.image(pixel_ratio).rgba8()[::4]} - {0, 255}

    assert len(steps()) >= 6 and steps() == steps(samples=16) and steps(2) == steps(2, samples=4)
    assert 0 < len(steps(samples=4)) <= 3 and not steps(samples=1)
    assert scene(samples=4).describe() == "scene background none, ambient #ffffff 80, tonemap tony, samples 4\n" + \
        camera().describe()
    for refused in (0, 2, 8, 32, True, "many"):
        with pytest.raises(ValueError, match="looks at each pixel in 1, 4 or 16 places, not .*: leave samples out"):
            scene(samples=refused)


def test_a_frame_of_very_many_pixels_is_not_refined_unless_the_scene_says_so(needs_device):
    board = plane(4, 4, position=(-2, 0, 0), rotation=(0, 0, 1 / 32), material=material("black", unlit=True))

    def steps(height, **settings):
        """The greys between the board and what is behind it."""
        shown = World(4096, height)
        shown.render(scene(board, camera(orthographic=0.5), background="white", **settings))
        return {*shown.image().rgba8()[::4]} - {0, 255}

    assert len(steps(2048)) > 3 >= len(steps(2049)) > 0
    assert len(steps(2049, samples=16)) > 3


def test_an_exposure_brightens_the_light_in_a_scene(needs_device):
    assert scene(exposure=0.5).describe().startswith("scene background none, ambient #ffffff 80, tonemap tony, "
                                                     "exposure 0.5")
    shown = World(32, 32)
    for exposure in (1.0, 0.5, 3.0):
        shown.render(matte(directional_light((0, 0, -1), intensity=0.2 * WHITE), exposure=exposure))
        assert light(shown.image(), 16, 16) == pytest.approx(0.2 * exposure, abs=0.03)
    # At an exposure of 998 a light of 1 shows a white surface at a part in pi of white.
    for bright in (1, 2):
        shown.render(matte(point_light((0, 0, 4), intensity=lumens(bright, 4)), exposure=998))
        assert light(shown.image(), 16, 16) == pytest.approx(bright / math.pi, abs=0.02)
    for refused in (0, -1, math.inf, math.nan):
        with pytest.raises(ValueError, match="exposure is more than 0"):
            scene(exposure=refused)


def test_a_tonemap_brings_bright_light_into_range(needs_device):
    # A surface that gives off this much and is lit by nothing shows it as it is, but for the curve.
    given = (1.2, 0.5, 0.125)
    glow = [1.055 * (part / 2) ** (1 / 2.4) - 0.055 for part in given]
    glowing = plane(9, 9, material=material("black", emissive=glow, emissive_strength=2, roughness=1.0))
    luminance = 0.2126 * given[0] + 0.7152 * given[1] + 0.0722 * given[2]
    # The neutral curve lets a little go from every colour, brings the brightest part under white and pales the rest.
    peak, pressed = given[0] - 0.04, 1 - 0.24 ** 2 / (given[0] - 0.04 + 0.24 - 0.76)
    pale = 1 - 1 / (0.15 * (peak - pressed) + 1)
    wanted = {
        "none": (1.0, 0.5, 0.125),
        "reinhard": [part / (1 + part) for part in given],
        "reinhard-luminance": [part / (1 + luminance) for part in given],
        "neutral": [(part - 0.04) * pressed / peak * (1 - pale) + pressed * pale for part in given],
    }
    shown = World(16, 16)
    for tonemap, want in wanted.items():
        shown.render(scene(glowing, camera(orthographic=2.0), ambient_intensity=0.0, tonemap=tonemap))
        got = [values._linear(part / 255) for part in shown.image().pixel(8, 8)[:3]]
        assert got == pytest.approx(want, abs=0.012), tonemap

    # What is not lit is not brought into range, and neither is the background.
    orange = World(16, 16)
    unlit = plane(1, 9, position=(0.5, 0, 0), material=material("#ff9433", unlit=True))
    for tonemap in setting.TONEMAPS:
        orange.render(scene(unlit, camera(orthographic=2.0), background="#339966", tonemap=tonemap, exposure=3))
        image_ = orange.image()
        assert image_.pixel(12, 8) == pytest.approx((255, 148, 51, 255), abs=1), tonemap
        assert image_.pixel(3, 8) == pytest.approx((51, 153, 102, 255), abs=1), tonemap


def test_a_surface_is_lit_as_its_drawings_say(needs_device):
    # A drawing of heights: a white square raised from black ground.
    raised = Graphics(64, 64)
    raised.clear("#000000")
    raised.no_stroke()
    raised.fill("#ffffff")
    raised.rect(16, 16, 32, 32)
    slab = plane(2, 2, material=material(relief=raised, relief_depth=6, relief_shoulder=8, roughness=1.0))
    assert slab.material.describe() == ("#ffffff, metallic 0 roughness 1, raised 6 where graphics 64 by 64 is white, "
                                        "over a shoulder of 8")
    shown = World(64, 64)

    def lit(direction):
        shown.render(scene(slab, directional_light(direction, intensity=1500), camera(orthographic=2.0),
                           ambient_intensity=0.0, background="#000000", tonemap="none"))
        return shown.image()

    from_left, from_above = lit((1, 0, -1)), lit((0, -1, -1))
    assert from_left.pixel(16, 32)[0] > from_left.pixel(47, 32)[0] + 40
    assert from_above.pixel(32, 16)[0] > from_above.pixel(32, 47)[0] + 40

    # A drawing of where the surface is metal: its left half. With nothing
    # around it to mirror, metal under a light is the darker half.
    metal = Graphics(2, 2)
    metal.clear("#000000")
    metal.no_stroke()
    metal.fill("#ffffff")
    metal.rect(0, 0, 1, 2)
    plated = plane(2, 2, material=material(metallic_texture=metal, roughness=1.0))
    assert plated.material.metallic == 1.0
    shown = World(64, 64)
    shown.render(scene(plated, directional_light((0, 0, -1), intensity=1500), camera(orthographic=2.0),
                       ambient_intensity=0.0, background="#000000", tonemap="none"))
    image = shown.image()
    assert image.pixel(56, 32)[0] > image.pixel(8, 32)[0] + 25


HALVES = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return select(vec4<f32>(0.0, 0.0, 1.0, 1.0), vec4<f32>(1.0, 1.0, 0.0, 1.0), uv.x < 0.5);
}
"""


def test_one_drawing_may_be_a_colour_and_the_way_a_surface_faces(needs_device):
    level = Graphics(64, 32)
    level.clear("#8080ff")

    def seen(**look):
        shown = World(32, 32)
        shown.render(scene(plane(2, 2, material=material(roughness=1, **look)), camera(orthographic=2.0),
                           tonemap="none", environment=level))
        return shown.image().pixel(16, 16)

    # It says that the surface faces the way it does, so what is worn beside it is lit as it was.
    for look in ({}, {"color_texture": level}):
        plain = seen(**look)
        assert max(plain) > 60
        assert seen(normal_texture=level, **look) == pytest.approx(plain, abs=2)


def test_a_drawing_a_scene_wears_is_kept_once_and_changes_still(needs_device):
    from sigil.elements import box
    from sigil.live import Live
    from sigil.session import device
    from sigil.sketch import as_sketch

    def kept(worn):
        pen = Graphics(16, 16)
        pen.clear("#00ff00")

        def page():
            return box(scene(plane(1, 1, material=material(color_texture=pen if worn else None, unlit=True)),
                             camera((0, 0, 2), (0, 0, 0)), tonemap="none", width=32, height=32))

        live = Live(sketch=as_sketch(sketch(size=(32, 32))(page)), target="device")
        # What the scene has a copy of, and what an earlier sketch kept, is let go of after eight frames.
        for _ in range(20):
            live.touch()
            live.step(1 / 60)
        assert live.error is None
        surfaces = device()._kept()["surfaces"]
        if worn:
            assert live.image.pixel(16, 16) == (0, 255, 0, 255)
            pen.clear("#ff00ff")
            live.touch()
            live.step(1 / 60)
            assert live.image.pixel(16, 16) == (255, 0, 255, 255)
        return surfaces

    assert kept(worn=True) == kept(worn=False)


def test_what_a_world_wears_is_read_on_the_device_it_renders_on(needs_device):
    worn = Graphics(16, 16)
    worn.clear("#00ff00")
    shown = World(32, 32)
    shown.render(flat(plane(1, 1, material=material(color_texture=worn, unlit=True)), background="#000000"))
    assert shown.image().pixel(16, 16) == (0, 255, 0, 255)
    # Drawing further on the same graphics shows the next time the world is.
    worn.fill("#ff00ff")
    worn.rect(0, 0, 16, 16)
    assert shown.image().pixel(16, 16) == (255, 0, 255, 255)

    # Another drawing in its place shows as itself, whether it is the same
    # as the one before it or not.
    for colour, pixel in (("#ff00ff", (255, 0, 255, 255)), ("#00ffff", (0, 255, 255, 255))):
        other = Graphics(16, 16)
        other.clear(colour)
        shown.render(flat(plane(1, 1, material=material(color_texture=other, unlit=True)), background="#000000"))
        assert shown.image().pixel(16, 16) == pixel
    shown.render(flat(plane(1, 1, material=material(color_texture=worn, unlit=True)), background="#000000"))

    # The scene around a drawing changes while the drawing stays, and the
    # same scene asked for again is the same frame.
    assert shown.image().pixel(1, 1) == (0, 0, 0, 255)
    shown.render(flat(plane(1, 1, material=material(color_texture=worn, unlit=True)), background="#ff0000"))
    assert shown.image().pixel(1, 1) == (255, 0, 0, 255)
    assert shown.image().pixel(1, 1) == (255, 0, 0, 255)
    assert shown.image().pixel(16, 16) == (255, 0, 255, 255)
    shown.render(flat(plane(1, 1, material=material(color_texture=worn, unlit=True)), background="#000000"))

    # A composition a drawing shows is a texture of the same device, so a
    # world wears a drawing that shows one: here a shader's two halves.
    worn.image(shader(HALVES), 0, 0, 16, 16)
    image = shown.image()
    assert image.pixel(12, 16) == (255, 255, 0, 255)
    assert image.pixel(20, 16) == (0, 0, 255, 255)

    # What a drawing shows is made as fine as the drawing is worn: sixteen
    # units across at a density of two is thirty-two pixels.
    sized = Graphics(16, 16)
    sized.image(shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(frame.resolution.x / 255.0, 0.0, 0.0, 1.0); }"),
                0, 0, 16, 16)
    fine = World(32, 32)
    fine.render(flat(plane(1, 1, material=material(color_texture=texture(sized, density=2), unlit=True)),
                     background="#000000"))
    assert fine.image().pixel(16, 16) == (32, 0, 0, 255)

    # A world worn by a world is one too, and a density is pixels a unit
    # of the texture, which changes how fine it is and not where it lies.
    outer = World(32, 32)
    outer.render(flat(plane(2, 2, material=material(color_texture=texture(shown, density=2), unlit=True))))
    image = outer.image()
    assert image.pixel(12, 16) == (255, 255, 0, 255)
    assert image.pixel(20, 16) == (0, 0, 255, 255)
    assert image.pixel(2, 2) == (0, 0, 0, 255)

    @sketch(size=(32, 32))
    class Worn:
        def draw(self):
            return outer

    frame = Session(Worn).frame(0.0)
    assert sorted(frame.surfaces) == ["composition", "graphics", "texture", "texture 2", "world", "world 2"]
    # The world shown is painted after the one it wears, so it is the second.
    assert str(frame.composition) == "source world 2"
    assert "surface texture 2\n  composition 32 by 32 at density 2\n    source world\n" in frame.transcript()
