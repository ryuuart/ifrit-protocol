import math
from collections import Counter

import pytest

from sigil import Path, curves, shapes, solids, text
from sigil.world import World, camera, cuboid, fit_camera, material, quaternion, scene, sphere

numpy = pytest.importorskip("numpy")

BENDS = [(0, 0, 0), (1, 2, 1), (3, 1, -1), (4, 4, 2), (1, 3, 5)]
#: Two turns of a screw about y, whose twist about itself is known.
HELIX = [(math.cos(turned), 0.4 * turned, math.sin(turned)) for turned in numpy.linspace(0, 4 * math.pi, 65)]


def carried(point, rotation):
    x, y, z, w = rotation
    axis, point = numpy.array((x, y, z)), numpy.array(point, float)
    return point + 2 * numpy.cross(axis, numpy.cross(axis, point) + w * point)


def lanes(mesh):
    points, normals, uvs, indices = (numpy.array(lane, float) for lane in mesh.measures)
    return points, normals, uvs, indices.astype(int).reshape(-1, 3)


def gaps(mesh) -> int:
    """How many edges of a mesh are not met by the triangle on their other side."""
    points, _, _, triangles = lanes(mesh)
    _, place = numpy.unique(points.round(6), axis=0, return_inverse=True)
    place = place.ravel()[triangles]
    edges = Counter(edge for a, b in ((0, 1), (1, 2), (2, 0))
                    for edge in zip(place[:, a].tolist(), place[:, b].tolist()) if edge[0] != edge[1])
    return sum(edges[(b, a)] != count for (a, b), count in edges.items())


def lit_from_outside(mesh) -> bool:
    points, normals, _, triangles = lanes(mesh)
    a, b, c = (points[triangles[:, corner]] for corner in range(3))
    return bool(((numpy.cross(b - a, c - a)[:, None] * normals[triangles]).sum(axis=2) > 0).all())


def volume(mesh) -> float:
    points, _, _, triangles = lanes(mesh)
    a, b, c = (points[triangles[:, corner]] for corner in range(3))
    return float((a * numpy.cross(b, c)).sum()) / 6


def test_a_curve_in_a_plane_is_the_one_shapes_draws():
    flat = [(0, 0), (10, 40), (15, 42), (80, -20), (60, 10)]
    for tension in (0.0, 0.5, 1.0, -0.4):
        for closed in (False, True):
            drawn = shapes.curve(flat, tension=tension, closed=closed)
            made = curves.curve([(x, y, 0) for x, y in flat], tension=tension, closed=closed)
            assert made.length() == pytest.approx(drawn.length(), rel=1e-3), (tension, closed)
            for share in (0.0, 0.13, 0.5, 0.77):
                x, y, _ = drawn.point_at_length(drawn.length() * share)
                found = curves.on_curve(made, f"{share * 100}%").position
                assert found == pytest.approx((x, y, 0), abs=0.1), (tension, closed, share)


def test_places_are_dealt_as_they_are_along_a_path():
    line = curves.curve([(0, 0, 0), (0, 0, 10)])
    ring = curves.curve([(math.cos(at), 0, math.sin(at)) for at in numpy.arange(12) * math.tau / 12], closed=True)
    depths = lambda places: [round(place.position[2], 3) for place in places]  # noqa: E731
    assert depths(curves.along(line, 3)) == [0, 5, 10]
    assert depths(curves.along(line, spacing=4)) == [0, 4, 8]
    assert depths(curves.along(line, spacing="50%", start=10, end=0)) == [10, 5, 0]
    assert depths([curves.on_curve(line, distance) for distance in (-3, "25%", 14)]) == [0, 2.5, 10]
    assert curves.along(line, 0) == []
    # Once round a closed curve the last stops a step short, and a distance goes on round.
    quarters = curves.along(ring, 4)
    assert [place.position for place in quarters] == [pytest.approx(at, abs=1e-3) for at in
                                                      ((1, 0, 0), (0, 0, 1), (-1, 0, 0), (0, 0, -1))]
    assert len(curves.along(ring, spacing="25%")) == 4 and len(curves.along(ring, 3, end="50%")) == 3
    assert curves.on_curve(ring, "125%").position == pytest.approx(quarters[1].position)
    gaps_between = [math.dist(one.position, other.position) for one, other in zip(quarters, quarters[1:])]
    assert max(gaps_between) - min(gaps_between) < 1e-3
    with pytest.raises(TypeError, match="a count or a spacing"):
        curves.along(line)


def test_a_frame_says_how_a_body_stands_there():
    # Along x with y up is how a body stands that was never turned.
    assert curves.on_curve(curves.curve([(0, 0, 0), (1, 0, 0)])).rotation == pytest.approx((0, 0, 0, 1))
    for place in curves.along(curves.curve(BENDS, closed=True), 40) + curves.along(curves.curve(HELIX), 40):
        ways = numpy.array(place[1:])
        assert ways @ ways.T == pytest.approx(numpy.eye(3), abs=1e-9) and numpy.linalg.det(ways) > 0
        for axis, way in zip(numpy.eye(3), ways):
            assert carried(axis, place.rotation) == pytest.approx(way, abs=1e-9)
        body = cuboid(1, 1, 1, position=place.position, rotation=place.rotation)
        assert body.position == place.position and body.rotation == place.rotation


def test_a_frame_turns_about_the_curve_only_as_it_bends():
    # A curve that bends one way and then the other never turns its up over.
    wave = curves.curve([(step, math.sin(step), 0) for step in range(12)])
    assert min(place.up[1] for place in curves.along(wave, 200)) > 0.6
    assert all(place.right == pytest.approx((0, 0, 1), abs=1e-9) for place in curves.along(wave, 200))
    # Along a screw, the way toward its axis goes round the frame by the screw's torsion.
    places = curves.along(curves.curve(HELIX), 400, start="5%", end="95%")
    angles = numpy.unwrap([math.atan2(-(place.right[0] * place.position[0] + place.right[2] * place.position[2]),
                                      -(place.up[0] * place.position[0] + place.up[2] * place.position[2]))
                           for place in places])
    torsion = 0.4 / (1 + 0.4 ** 2)
    assert abs(angles[-1] - angles[0]) == pytest.approx(torsion * curves.curve(HELIX).length() * 0.9, rel=0.01)
    # Round a closed curve the end meets the start, and a frame is the same whatever part it is asked for in.
    loop = curves.curve(BENDS, closed=True)
    just_before, start = curves.on_curve(loop, loop.length() * (1 - 1e-9)), curves.on_curve(loop)
    assert numpy.array(just_before) == pytest.approx(numpy.array(start), abs=1e-6)
    assert numpy.array(curves.along(loop, 3, start="20%", end="60%")[1]) == pytest.approx(
        numpy.array(curves.on_curve(loop, "40%")), abs=1e-9)


def test_an_upright_curve_hangs_from_its_up_everywhere():
    up = numpy.array((0, 1, 0))
    for closed in (False, True):
        for place in curves.along(curves.curve(BENDS, closed=closed, upright=True), 120):
            level = up - numpy.array(place.forward) * place.forward[1]
            if numpy.linalg.norm(level) > 0.35:
                assert numpy.array(place.up) == pytest.approx(level / numpy.linalg.norm(level), abs=1e-2)
    # Straight up there is no upright to hold, and nothing is lost for it.
    assert curves.on_curve(curves.curve([(0, 0, 0), (0, 1, 0)], upright=True), "50%").right == pytest.approx((0, 0, 1))


def test_a_tube_is_a_closed_solid_lit_from_outside():
    line = curves.tube(curves.curve([(0, 0, 0), (3, 0, 0)]), 0.5, radial_segments=64)
    assert volume(line) == pytest.approx(3 * math.pi / 4, rel=0.01)
    # A square corner is mitred, so the two legs hold what a bent pipe of their length would.
    corner = curves.curve([(0, 0, 0), (3, 0, 0), (3, 3, 0)], tension=1)
    assert volume(curves.tube(corner, 0.5, radial_segments=64)) == pytest.approx(6 * math.pi / 4, rel=0.01)
    square = curves.curve([(0, 0, 0), (3, 0, 0), (3, 3, 0), (0, 3, 0)], tension=1, closed=True)
    cases = {"line": line, "corner": curves.tube(corner, 0.5), "square": curves.tube(square, 0.5),
             "bends": curves.tube(curves.curve(BENDS), 0.1), "loop": curves.tube(curves.curve(BENDS, closed=True), 0.05),
             "part": curves.tube(curves.curve(BENDS, closed=True), 0.05, start="80%", end="130%"),
             "nothing": curves.tube(curves.curve(BENDS), 0.1, end=0)}
    assert {name: (gaps(mesh), lit_from_outside(mesh)) for name, mesh in cases.items()} == {
        name: (0, True) for name in cases}
    assert gaps(curves.tube(curves.curve(BENDS), 0.1, open_ended=True)) == 2 * 16


def test_a_ribbon_is_a_sheet_that_follows_the_curve():
    # Along x it is the sheet itself: front to the viewer, the texture's top left at its own.
    straight = curves.curve([(-2, 0, 0), (2, 0, 0)])
    points, normals, uvs, _ = lanes(curves.ribbon(straight, 1))
    assert normals == pytest.approx(numpy.broadcast_to((0, 0, 1), normals.shape), abs=1e-12) and lit_from_outside(curves.ribbon(straight, 1))
    corners = {tuple(uv): tuple(point) for uv, point in zip(uvs.tolist(), points.tolist())}
    assert corners[0, 0] == pytest.approx((-2, 0.5, 0)) and corners[1, 1] == pytest.approx((2, -0.5, 0))
    # Rolled back by a quarter turn it lies flat with its front up, as a plane turned so does.
    _, normals, _, _ = lanes(curves.ribbon(straight, 1, roll="-90deg"))
    assert normals[0] == pytest.approx(carried((0, 0, 1), quaternion(-math.pi / 2)))
    assert normals[0] == pytest.approx((0, 1, 0))
    assert lit_from_outside(curves.ribbon(curves.curve(BENDS, closed=True), 0.1))


def test_an_outline_is_swept_along_a_curve_with_its_holes():
    loop, bends = curves.curve([(4 * math.cos(at), math.sin(2 * at), 4 * math.sin(at))
                                for at in numpy.arange(12) * math.tau / 12], closed=True), curves.curve(BENDS)
    letter = text.layout("B", font_size=0.4).outline()
    left, top, width, height = letter.bounds()
    letter = letter.transformed((1, 0, 0, 1, -left - width / 2, -top - height / 2))
    for name, outline in (("star", shapes.star(radius=0.1)), ("letter", letter)):
        area = solids.extrude(outline, 1)
        for way, curve, part, share, faces in (("round", loop, {}, 1, 0), ("open", bends, {}, 1, 2),
                                               ("a part of a loop", loop, {"start": "80%", "end": "130%"}, 0.5, 2),
                                               ("a part", bends, {"start": "25%", "end": "50%"}, 0.25, 2)):
            mesh = curves.sweep(curve, outline, **part)
            points, normals, uvs, _ = lanes(mesh)
            assert numpy.isfinite(points).all() and numpy.isfinite(normals).all(), (name, way)
            assert numpy.linalg.norm(normals, axis=1) == pytest.approx(1), (name, way)
            # Closed whichever way it goes, and with the holes left out of what it holds.
            assert gaps(mesh) == 0, (name, way)
            assert volume(mesh) == pytest.approx(volume(area) * curve.length() * share, rel=0.03), (name, way)
            # A face at an end is the outline itself, set across the curve there.
            shut = 0
            for distance, facing in ((part.get("start", 0), -1), (part.get("end", "100%"), 1)):
                place = curves.on_curve(curve, distance)
                ahead = numpy.array(place.forward) * facing
                flat = (abs((points - place.position) @ ahead) < 1e-6) & (normals @ ahead > 1 - 1e-6)
                shut += bool(flat.any())
            assert shut == faces, (name, way)


def test_a_body_swept_along_a_curve_that_turns_straight_back_is_closed_at_the_turn():
    # Up is kept at the turn and right becomes left, so a flag that comes and one that goes stand mirrored there.
    flag = Path.polygon([(0, -0.3), (0.4, -0.3), (0.4, 0), (0.1, 0), (0.1, 0.3), (0, 0.3)])
    pole = [(-3, 0, 0), (3, 0, 0)]
    for name, path, part, long in (("sharp", curves.curve([*pole, pole[0]], tension=1), {}, 12),
                                   ("slowing", curves.curve([*pole, pole[0]]), {}, 12),
                                   ("round and round", curves.curve([*pole, (0, 0, 0)], tension=1, closed=True), {}, 12),
                                   ("from the turn on", curves.curve([*pole, pole[0]], tension=1), {"start": "50%"}, 6),
                                   ("past it", curves.curve([*pole, pole[0]], tension=1), {"start": "25%"}, 9)):
        mesh = curves.sweep(path, flag, **part)
        assert gaps(mesh) == 0 and lit_from_outside(mesh), name
        assert volume(mesh) == pytest.approx(abs(flag.area()) * long, rel=1e-3), name


def test_an_outline_swept_along_a_line_is_the_one_extruded():
    """Seen along the curve from its start it is what is drawn, and its faces wear a texture as an extrusion's do."""
    flag = Path.polygon([(0, -2), (3, -2), (3, -1), (1, -1), (1, 1), (0, 1)])
    swept = curves.sweep(curves.curve([(0, 0, 2), (0, 0, -2)]), flag, segments=1)
    extruded = solids.extrude(flag, 4)
    assert volume(swept) == pytest.approx(volume(extruded)) and lit_from_outside(swept)

    def worn(mesh, way):
        points, normals, uvs, _ = lanes(mesh)
        face = normals[:, 2] * way > 0.99
        return sorted(map(tuple, numpy.concatenate([points[face], uvs[face]], axis=1).round(5).tolist()))

    for way in (1, -1):
        assert worn(swept, way) == [pytest.approx(row) for row in worn(extruded, way)]
    # Walls that meet at an edge are lit each by itself.
    _, normals, _, _ = lanes(swept)
    assert numpy.abs(normals).max(axis=1) == pytest.approx(1)


def test_a_hole_swept_along_a_curve_can_be_looked_through():
    washer = shapes.circle(radius=0.5)
    washer.extend(shapes.circle(radius=0.3).reversed())
    points, normals, _, _ = lanes(curves.sweep(curves.curve([(0, 0, 0), (0, 0, -3)]), washer))
    away = numpy.hypot(points[:, 0], points[:, 1])
    assert away.min() == pytest.approx(0.3, rel=0.01) and away.max() == pytest.approx(0.5, rel=0.01)
    # The wall of the hole faces the middle and the outside away from it.
    walls = abs(normals[:, 2]) < 0.1
    out = (normals[walls, :2] * points[walls, :2]).sum(axis=1) / away[walls]
    assert out == pytest.approx(numpy.where(away[walls] < 0.4, -1, 1), abs=0.01)


def test_a_texture_is_wrapped_round_a_swept_circle_as_round_a_tube():
    bends = curves.curve(BENDS, closed=True)
    tube, swept = (lanes(mesh) for mesh in (curves.tube(bends, 0.1, radial_segments=96),
                                            curves.sweep(bends, shapes.circle(radius=0.1))))
    for place, facing, uv in list(zip(*swept[:3]))[::7]:
        same = numpy.abs(tube[2][:, 0] - uv[0]) < 1e-9
        nearest = numpy.flatnonzero(same)[numpy.abs(tube[2][same, 1] - uv[1]).argmin()]
        assert tube[0][nearest] == pytest.approx(place, abs=0.01) and tube[1][nearest] == pytest.approx(facing, abs=0.05)


def test_the_same_arguments_answer_the_same_mesh():
    assert curves.sweep(curves.curve(BENDS), shapes.star()) is curves.sweep(curves.curve(BENDS), shapes.star())
    assert curves.tube(curves.curve(BENDS), 0.1) is curves.tube(curves.curve(list(BENDS)), 0.1)


def test_what_a_curve_cannot_be_made_of_is_named():
    cases = [
        (lambda: curves.curve([(1, 2, 3), (1, 2, 3)]), "at least 2 points, not 1"),
        (lambda: curves.curve([(0, 0, 0), (1, 0, 0)], closed=True), "at least 3 points"),
        (lambda: curves.curve([(0, 0, 0), (1, 0, 0)], up=(0, 0, 0)), "up is a direction"),
        (lambda: curves.along(curves.curve(BENDS), spacing=0), "more than zero"),
        (lambda: curves.tube(curves.curve(BENDS), -1), "'radius'"),
        (lambda: curves.tube(curves.curve(BENDS), 1, radial_segments=2), "'radial_segments'"),
        (lambda: curves.sweep(curves.curve(BENDS), Path.from_svg("M 0 0 L 4 0")), "encloses nothing"),
        (lambda: curves.project(curves.curve(BENDS), camera((0, 0, 0), (0, 0, 0)), 10, 10), "away from it"),
    ]
    for call, said in cases:
        with pytest.raises(ValueError, match=said):
            call()
    # One that turns straight back on itself is a curve still.
    back = curves.tube(curves.curve([(0, 0, 0), (1, 0, 0), (0, 0, 0)]), 0.1)
    assert numpy.isfinite(lanes(back)[0]).all()


def test_a_curve_is_projected_where_a_camera_sees_it():
    # From straight in front, a unit at the target is a hundredth of a picture that shows a hundred of them.
    line = curves.curve([(-10, 0, 0), (10, 20, 0)])
    for seen in (fit_camera(100), camera((0, 0, 50), orthographic=100)):
        assert curves.project(line, seen, 400, 200).bounds() == pytest.approx((180, 60, 40, 40), abs=1e-3)
    # What passes the camera is left out on both sides of it, and what is all behind it wholly.
    assert curves.project(line, camera((0, 0, -5), (0, 0, -9)), 400, 200).to_svg() == ""
    through = curves.curve([(1, 0, -9), (1, 0, 9), (-1, 0, 9), (-1, 0, -9)], tension=1)
    assert curves.project(through, camera((0, 0, 0), (0, 0, -1)), 100, 100).to_svg().count("M") == 2
    ring = curves.curve([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0)], closed=True)
    assert curves.project(ring, fit_camera(4), 100, 100).to_svg().rstrip().endswith("Z")
    assert isinstance(curves.project(ring, fit_camera(4), 100, 100), Path)


def test_a_projected_curve_lies_on_what_the_world_shows_of_it(needs_device):
    bends = curves.curve([(-1.5, -0.8, 1), (-0.5, 1, -1), (1, 0.4, 1.2), (1.6, -0.9, -2)])
    seen = camera((2, 1.5, 5), (0, 0, 0), up=(0.2, 1, 0))
    world = World(240, 160)
    for share in ("0%", "30%", "100%"):
        marker = sphere(0.05, position=curves.on_curve(bends, share).position, material=material("white", unlit=True))
        world.render(scene(marker, seen, background="black", tonemap="none"))
        image = world.image()
        light = numpy.frombuffer(image.rgba8(), numpy.uint8).reshape(image.height, image.width, 4)[..., 0].astype(float)
        down, across = numpy.indices(light.shape) + 0.5
        middle = ((across * light).sum() / light.sum(), (down * light).sum() / light.sum())
        path = curves.project(bends, seen, 240, 160)
        assert min(math.dist(path.point_at_length(path.length() * step / 2000)[:2], middle)
                   for step in range(2001)) < 0.6
