import base64
import json
import math
import struct
from collections import Counter

import pytest

from sigil import Path, motion, paths, shapes, solids, text
from sigil.world import Mesh

numpy = pytest.importorskip("numpy")


def triangles(mesh: Mesh):
    """A mesh's corners, normals and texture coordinates, a row a triangle."""
    points, normals, uvs, indices = (numpy.array(lane) for lane in mesh.measures)
    rows = indices.reshape(-1, 3)
    return points[rows].astype(float), normals[rows], uvs[rows]


def volume(mesh: Mesh) -> float:
    corners, _, _ = triangles(mesh)
    return float((corners[:, 0] * numpy.cross(corners[:, 1], corners[:, 2])).sum()) / 6


def gaps(mesh: Mesh) -> int:
    """How many edges of a mesh are not met by the triangle on their other side."""
    corners, _, _ = triangles(mesh)
    size = float(numpy.abs(corners).max())
    _, place = numpy.unique((corners.reshape(-1, 3) / size).round(6), axis=0, return_inverse=True)
    place = place.reshape(-1, 3)
    edges = Counter(edge for a, b in ((0, 1), (1, 2), (2, 0))
                    for edge in zip(place[:, a].tolist(), place[:, b].tolist()))
    return sum(edges[(b, a)] != count for (a, b), count in edges.items())


def solid_at(mesh: Mesh, x: float, y: float) -> bool:
    """Whether a mesh stands anywhere on the line through ``x`` and ``y`` toward the viewer."""
    corners = triangles(mesh)[0][..., :2]
    along, away = numpy.roll(corners, -1, axis=1) - corners, (x, y) - corners
    side = along[..., 0] * away[..., 1] - along[..., 1] * away[..., 0]
    return bool(((side > 0).all(axis=1) | (side < 0).all(axis=1)).any())


def lit_from_outside(mesh: Mesh) -> bool:
    """Whether every normal is on the side its triangle is seen from."""
    corners, normals, _ = triangles(mesh)
    face = numpy.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    return bool(((normals * face[:, None]).sum(axis=2) > 0).all())


def face(mesh: Mesh) -> float:
    """How large the flat face at the front is."""
    corners, normals, _ = triangles(mesh)
    flat = corners[(normals[..., 2] > 0.999).all(axis=1)]
    return float(numpy.cross(flat[:, 1] - flat[:, 0], flat[:, 2] - flat[:, 0])[:, 2].sum()) / 2


def bounds(mesh: Mesh):
    points = numpy.array(mesh.measures[0])
    return [*points.min(axis=0), *points.max(axis=0)]


def together(*paths: Path) -> Path:
    whole = Path()
    for path in paths:
        whole.extend(path)
    return whole


CLOSED = {
    "disc": shapes.circle(), "star": shapes.star(), "round star": shapes.star(5, corner_radius=0.08),
    "ring": shapes.sector(inner_radius=0.6), "part of a ring": shapes.sector(end=1, inner_radius=0.6),
    "blob": shapes.blob(3), "scooped": shapes.inset(3, 2, corner_radius=0.3, corner_shape="scoop"),
    "letters": text.layout("Rag 8%", font_size=2).outline(),
}


# -- extruding


def test_an_extruded_path_is_a_closed_solid_of_its_area_times_its_depth():
    found = {name: solids.extrude(path, 0.5) for name, path in CLOSED.items()}
    assert {name: gaps(mesh) for name, mesh in found.items()} == dict.fromkeys(CLOSED, 0)
    assert all(lit_from_outside(mesh) for mesh in found.values())
    for name, path in CLOSED.items():
        assert volume(found[name]) == pytest.approx(abs(path.area()) * 0.5, rel=4e-3), name


def test_a_solid_stands_the_way_its_path_looks_and_its_texture_with_it():
    # A flag at the top right of what is drawn: up and to the right in a scene.
    mesh = solids.extrude(shapes.xywh(10, -30, 20, 10), 4)
    assert bounds(mesh) == pytest.approx([10, 20, -2, 30, 30, 2])
    corners, normals, uvs = (lane.reshape(-1, lane.shape[-1]) for lane in triangles(mesh))
    front, back, right = normals[:, 2] > 0.9, normals[:, 2] < -0.9, normals[:, 0] > 0.9
    assert uvs[front] == pytest.approx(numpy.stack([(corners[front, 0] - 10) / 20, (30 - corners[front, 1]) / 10], 1))
    assert uvs[back, 0] == pytest.approx((30 - corners[back, 0]) / 20)
    # Down a side from the front, and to the right as the side is seen.
    assert uvs[right, 1] == pytest.approx((2 - corners[right, 2]) / 4)
    wall = numpy.argsort(corners[right, 1])
    assert uvs[right, 0][wall][0] < uvs[right, 0][wall][-1]


def test_what_is_inside_goes_by_the_fill_rule():
    square, hole = shapes.xywh(0, 0, 4, 4), shapes.xywh(1, 1, 2, 2)
    pentagram = Path.polygon([(math.sin(turn * 0.8 * math.pi), -math.cos(turn * 0.8 * math.pi)) for turn in range(5)])
    cases = [
        ("a hole drawn the same way", together(square, hole), 12, 16),
        ("a hole drawn the other way", together(square, hole.reversed()), 12, 12),
        ("two that overlap", together(square, shapes.xywh(2, 2, 4, 4)), 24, 28),
        ("two that touch along a side", together(square, shapes.xywh(4, 1, 2, 2)), 20, 20),
        ("two that touch at a corner", together(square, shapes.xywh(4, 4, 2, 2)), 20, 20),
        ("a hole that touches the outline", together(square, Path.polygon([(0, 2), (2, 1), (2, 3)])), 14, 16),
        ("an outline that crosses itself", pentagram, 0.77568, 1.12257),
        ("one left open", Path.polygon([(0, 0), (4, 0), (4, 4)], closed=False), 8, 8),
    ]
    for name, path, evenodd, nonzero in cases:
        for rule, area in (("evenodd", evenodd), ("nonzero", nonzero)):
            mesh = solids.extrude(path, 1, fill_rule=rule)
            assert (volume(mesh), gaps(mesh)) == (pytest.approx(area, rel=1e-4), 0), (name, rule)
        # Until said it is what a graphics fills of the path.
        assert volume(solids.extrude(path, 1)) == pytest.approx(nonzero, rel=1e-4), name


def test_a_bevel_takes_the_edges_off_and_leaves_the_outline_and_the_depth():
    for name, path in CLOSED.items():
        plain, bevelled = solids.extrude(path, 0.5), solids.extrude(path, 0.5, bevel_size=0.03)
        assert gaps(bevelled) == 0 and lit_from_outside(bevelled), name
        assert bounds(bevelled) == pytest.approx(bounds(plain), abs=1e-6), name
        assert volume(bevelled) < volume(plain), name
    # A chamfer all round a square is the slab between two cut pyramids.
    chamfered = solids.extrude(shapes.xywh(0, 0, 4, 4), 2, bevel_size=0.5, bevel_thickness=0.25, bevel_segments=1)
    cut = 0.25 / 3 * (16 + 9 + 12)
    assert volume(chamfered) == pytest.approx(16 * 1.5 + 2 * cut)
    # A bevel wider than a corner is round leaves the face a sharp corner; a thickness stops at the middle.
    wide = solids.extrude(shapes.inset(4, 4, corner_radius=0.3), 1, bevel_size=0.8, bevel_thickness=9)
    assert gaps(wide) == 0 and bounds(wide) == pytest.approx([0, -4, -0.5, 4, 0, 0.5], abs=1e-6)


def test_a_bevel_wider_than_the_outline_has_room_for_is_made_as_large_as_fits():
    def inset(mesh, path):
        """How far the front face stands in from the left of the outline."""
        corners, normals, _ = triangles(mesh)
        return corners[normals[..., 2] > 0.999][:, 0].min() - path.bounds()[0]

    frame = together(shapes.xywh(0, 0, 10, 10), shapes.xywh(1, 1, 8, 8))
    dumbbell = together(shapes.xywh(0, 0, 4, 4), shapes.xywh(3, 1.8, 4, 0.4), shapes.xywh(6, 0, 4, 4))
    for name, path, rule, size, fits in (("a disc", shapes.circle(), "evenodd", 1.2, 1), ("a frame", frame, "evenodd", 0.6, 0.5),
                                         ("swapped", frame, "evenodd", 3, 0.5), ("a neck", dumbbell, "nonzero", 0.3, 0.2)):
        mesh = solids.extrude(path, 1, bevel_size=size, fill_rule=rule)
        assert inset(mesh, path) == pytest.approx(fits, rel=0.01), name
        assert (gaps(mesh), lit_from_outside(mesh)) == (0, True), name
        assert bounds(mesh) == pytest.approx(bounds(solids.extrude(path, 1, fill_rule=rule)), abs=1e-6), name
    # The turn takes as much of the depth as the size that was made, and as much as it was told when it was.
    deep = [numpy.abs(triangles(solids.extrude(frame, 4, bevel_size=3, fill_rule="evenodd", **told))[0][..., 2])
            for told in ({}, {"bevel_thickness": 1.5})]
    assert [each[each > 0].min() for each in deep] == pytest.approx([1.5, 0.5], abs=0.01)


def test_a_bevel_of_no_size_takes_none_of_the_depth():
    """Told how deep the turn goes and not how wide, the faces still stand on the walls."""
    for thickness, segments in ((3, 4), (30, 4), (3, 1)):
        mesh = solids.extrude(shapes.star(radius=100), 20, bevel_thickness=thickness, bevel_segments=segments)
        assert gaps(mesh) == 0
        assert volume(mesh) == pytest.approx(volume(solids.extrude(shapes.star(radius=100), 20)))


def test_two_bevels_that_meet_in_the_middle_leave_no_wall_between_them():
    for path in (shapes.circle(radius=100), shapes.star(radius=100)):
        mesh = solids.extrude(path, 20, bevel_size=10)
        corners, _, _ = triangles(mesh)
        across = numpy.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        assert numpy.linalg.norm(across, axis=1).min() > 1e-3
        assert gaps(mesh) == 0


def test_petals_and_letters_stand_bevelled_and_keep_their_holes():
    # Every petal of a rose comes to one middle, where the lines that stand for its curve cross near it and not on it.
    letter = text.layout("B", font_size=190).outline()
    for name, path in (("a rose", shapes.rose(radius=100)), ("a letter", letter)):
        plain, bevelled = solids.extrude(path, 26), solids.extrude(path, 26, bevel_size=60)
        assert gaps(bevelled) == 0 and lit_from_outside(bevelled), name
        assert bounds(bevelled) == pytest.approx(bounds(plain), abs=1e-3), name
        assert volume(bevelled) < 0.99 * volume(plain), name
    _, *holes = sorted(letter.subpaths(), key=lambda part: -abs(part.area()))
    middles = [(left + width / 2, -top - height / 2) for left, top, width, height in (hole.bounds() for hole in holes)]
    for mesh in (solids.extrude(letter, 26), solids.extrude(letter, 26, bevel_size=60)):
        assert [solid_at(mesh, *middle) for middle in middles] == [False, False]
        assert solid_at(mesh, letter.bounds()[0] + letter.bounds()[2] / 2, bounds(mesh)[4] - 1)


def test_a_bevel_does_not_fold_over_itself_where_a_short_side_closes_up():
    """As the face is drawn in the corners of a side come together, and go on another way than either came."""
    burst = shapes.star(9, radius=60, x=60, y=40)
    rough = shapes.star(7, inner_radius=0.55, radius=100)
    torn = Path.polygon([(x + motion.noise((x, y), -6, 6, frequency=1 / 9, seed=1), y + motion.noise((x, y), -6, 6, frequency=1 / 9, seed=2))
                         for x, y in (rough.point_at_length(rough.length() * place / 350)[:2] for place in range(350))])
    for name, path, size in (("a rounded square and a burst", paths.union(shapes.superellipse(4, radius=88), burst), 20),
                             ("a star and a burst", paths.union(rough, burst), 20), ("a torn edge", torn, 5),
                             ("round corners", shapes.star(6, inner_radius=0.4, radius=100, corner_radius=12), 25)):
        for segments in (1, 4):
            mesh = solids.extrude(path, 60, bevel_size=size, bevel_segments=segments)
            corners, normals, _ = triangles(mesh)
            across = numpy.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
            away = ((normals * across[:, None]).sum(axis=2) < 0).any(axis=1)
            assert numpy.linalg.norm(across[away], axis=1).sum() < 1e-6 * numpy.linalg.norm(across, axis=1).sum(), name
            assert gaps(mesh) == 0, name


def test_petals_that_meet_at_a_point_are_bevelled_however_many_and_however_worked():
    """What lines stray from curves, and curves worked by an operator from each other, takes no room from a bevel."""
    worked = {f"{petals} petals": shapes.rose(petals, radius=100) for petals in (5, 6, 12, 20, 5 / 2, 7 / 3)}
    # paths.union panics on the one of 12 petals, before there is an outline to extrude.
    worked |= {f"{name}, united": paths.union(path) for name, path in worked.items() if name != "12 petals"}
    worked["bitten"] = paths.subtract(shapes.rose(5, radius=100), shapes.circle(radius=22, x=30, y=9))
    worked["a figure, united"] = paths.union(shapes.lissajous(5, 4, radius=100))
    for name, path in worked.items():
        plain, bevelled = solids.extrude(path, 20), solids.extrude(path, 20, bevel_size=1)
        assert gaps(bevelled) == 0, name
        assert bounds(bevelled) == pytest.approx(bounds(plain), abs=0.02), name
        # The face stands in by the whole size along every wall, where the size of what strays would leave it be.
        corners, _, _ = triangles(solids.extrude(path, 20, parts="sides"))
        across = numpy.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        walls = numpy.linalg.norm(across, axis=1).sum() / 2 / 20
        assert face(plain) - face(bevelled) > 0.8 * walls, name


def test_a_neck_too_narrow_to_see_leaves_the_parts_beside_it_their_bevel():
    square = shapes.xywh(0, 0, 100, 100)
    for name, path in (("corners that overlap", together(square, shapes.xywh(99.95, 99.95, 100, 100))),
                       ("a strand", together(square, shapes.xywh(99, 50, 2, 0.1), shapes.xywh(100.3, 0, 100, 100)))):
        plain, bevelled = solids.extrude(path, 20), solids.extrude(path, 20, bevel_size=20)
        assert gaps(bevelled) == 0 and bounds(bevelled) == pytest.approx(bounds(plain)), name
        assert face(bevelled) == pytest.approx(2 * 60 ** 2, rel=1e-3), name
    # One that can be seen holds the size down, however large the size asked for is.
    path = together(square, shapes.xywh(98, 98, 100, 100))
    assert face(solids.extrude(path, 20, bevel_size=20)) > 2 * 95 ** 2
    assert face(solids.extrude(square, 20, bevel_size=1e7)) < 1


def test_what_was_drawn_stays_whatever_the_tolerance():
    """Only what the lines that stand for curves enclose between them is left out."""
    speck = shapes.xywh(40, 40, 1.9, 1.9).reversed()
    three = together(*(Path.polygon([(-50, -9), (50, -9), (50, 0), (-50, 0)]).transformed(
        (math.cos(turn), math.sin(turn), -math.sin(turn), math.cos(turn), 0.5 * math.sin(turn), -0.5 * math.cos(turn)))
        for turn in (0, math.tau / 3, 2 * math.tau / 3)))
    for name, path in (("a hole", together(shapes.xywh(0, 0, 100, 100), speck)),
                       ("a round hole", together(shapes.circle(radius=50, x=40, y=40), shapes.circle(radius=0.9, x=40, y=40).reversed())),
                       ("between straight lines", three)):
        assert face(solids.extrude(path, 5, tolerance=1)) == pytest.approx(
            face(solids.extrude(path, 5, tolerance=0.01)), rel=1e-4 if "round" not in name else 0.02), name
        assert len(triangles(solids.extrude(path, 5, tolerance=1))[0]) > 0
    mesh = solids.extrude(together(shapes.circle(radius=50), shapes.circle(radius=0.9).reversed()), 5, tolerance=1)
    assert not solid_at(mesh, 0.1, 0.05)


def test_a_finely_worked_outline_is_extruded():
    """Lines pushed about by noise fold back beside themselves, nearer than can be stepped between them."""
    worked = {}
    for name, shape in (("star", shapes.star(7, inner_radius=0.55, radius=100)),
                        ("superellipse", shapes.superellipse(4, radius=88)), ("blob", shapes.blob(3, radius=90))):
        for places in (100, 350, 850):
            points = [shape.point_at_length(shape.length() * place / places)[:2] for place in range(places)]
            worked[name, places, "place by place"] = Path.polygon(
                [(x + motion.noise((x, y), -6, 6, frequency=1 / 9, seed=1), y + motion.noise((x, y), -6, 6, frequency=1 / 9, seed=2))
                 for x, y in points])
            # paths.displace panics on the star of so many places, before there is an outline to extrude.
            if (name, places) != ("star", 850):
                worked[name, places, "as a line"] = paths.displace(
                    Path.polygon(points), lambda along: motion.noise(along, -3.2, 3.2, frequency=1 / 9, seed=3))
    for name, path in worked.items():
        mesh = solids.extrude(path, 26)
        assert gaps(mesh) == 0, name
        assert volume(mesh) == pytest.approx(abs(paths.union(path).area()) * 26, rel=1e-3), name
    for name in (("star", 350, "as a line"), ("superellipse", 100, "as a line"), ("blob", 100, "place by place")):
        assert gaps(solids.extrude(worked[name], 26, bevel_size=5)) == 0, name


def test_walls_that_turn_less_than_the_crease_are_lit_as_one_curve():
    def turns(mesh):
        """How far the light on a wall turns at most between a corner and its own face."""
        corners, normals, _ = triangles(mesh)
        face = numpy.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        face /= numpy.linalg.norm(face, axis=1)[:, None]
        return numpy.degrees(numpy.arccos(numpy.clip((normals * face[:, None]).sum(axis=2), -1, 1)).max())

    assert turns(solids.extrude(shapes.star(), 1)) == pytest.approx(0, abs=0.1)
    assert turns(solids.extrude(shapes.regular_polygon(8), 1)) == pytest.approx(0, abs=0.1)
    assert turns(solids.extrude(shapes.regular_polygon(8), 1, crease_angle=1)) == pytest.approx(22.5, abs=0.1)
    # On a disc every wall is lit from its middle outward.
    corners, normals, _ = triangles(solids.extrude(shapes.circle(), 1, parts="sides"))
    assert numpy.abs(normals[..., :2] - corners[..., :2]).max() < 0.01


def test_the_parts_of_an_extrusion_are_the_whole_of_it():
    path = CLOSED["ring"]
    whole = solids.extrude(path, 0.5, bevel_size=0.05)
    parts = [solids.extrude(path, 0.5, bevel_size=0.05, parts=part) for part in ("front", "sides", "back")]
    assert sum(len(mesh.measures[3]) for mesh in parts) == len(whole.measures[3])
    assert sum(volume(mesh) for mesh in parts) == pytest.approx(volume(whole), rel=1e-5)
    assert volume(solids.extrude(path, 0.5, bevel_size=0.05, parts=("sides", "back"))) \
        == pytest.approx(volume(parts[1]) + volume(parts[2]), rel=1e-5)
    # With no depth the front alone is the shape, flat.
    assert bounds(solids.extrude(path, 0, parts="front"))[2::3] == [0, 0]


def test_the_same_arguments_answer_the_same_mesh():
    assert solids.extrude(shapes.star(), 0.4) is solids.extrude(shapes.star(), 0.4)
    assert solids.lathe([(0, 0), (1, 1)]) is solids.lathe([(0, 0), (1, 1)])


def test_a_wall_stands_as_near_its_curve_as_the_tolerance_says():
    """And one so near that it would take more lines than are ever seen is refused, not waited for."""
    def apart(**options):
        corners, _, _ = triangles(solids.extrude(shapes.circle(radius=10), 1, parts="sides", **options))
        middles = (corners[..., :2] + numpy.roll(corners[..., :2], 1, axis=1)) / 2
        return (10 - numpy.hypot(*middles.reshape(-1, 2).T)).max()

    # The path itself stands off the circle it draws by as much again.
    assert apart(tolerance=0.001) <= 0.004 < apart(tolerance=0.02) <= 0.021
    ball = Path.from_svg("M 0 10 A 10 10 0 0 0 0 -10")
    rings = [len(solids.lathe(ball, segments=3, tolerance=tolerance).measures[0]) for tolerance in (0.02, 0.001)]
    assert rings[1] > 3 * rings[0]
    with pytest.raises(ValueError, match="'tolerance' of 1e-09 would cut one curve"):
        solids.extrude(shapes.circle(), 1, tolerance=1e-9)


def test_what_encloses_nothing_or_stands_at_no_number_is_refused():
    line = Path.from_svg("M 0 0 L 4 0")
    cases = [
        (lambda: solids.extrude(line, 1), "encloses nothing"),
        (lambda: solids.lathe([(0, 0), (0, 1)]), "holds no triangles"),
        (lambda: solids.lathe([(1, 0), (math.nan, 1)]), "'profile'"),
        (lambda: solids.lathe([(1, 0), (1, 1)], segments=2), "'segments' is at least 3, not 2"),
        (lambda: solids.extrude(shapes.star(), math.inf), "'depth'"),
        (lambda: solids.extrude(shapes.star(), 1, crease_angle="wide"), "'wide' is not an angle for 'crease_angle'"),
    ]
    for made, said in cases:
        with pytest.raises(ValueError, match=said):
            made()


# -- turning


def test_a_profile_turned_is_the_solid_it_draws_from_whichever_end():
    cone = [(1, 0), (0, 3)]
    ball = Path.from_svg("M 0 1 A 1 1 0 0 0 0 -1")
    ring = shapes.xywh(2, -1, 1, 1)
    cases = [("a cylinder", [(0, 0), (1, 0), (1, 2), (0, 2)], 2 * math.pi), ("a cone", [(0, 0), *cone], math.pi),
             ("a ball", ball, 4 / 3 * math.pi), ("a washer", ring, 5 * math.pi),
             ("a washer by its points", [(2, 0), (3, 0), (3, 1), (2, 1), (2, 0)], 5 * math.pi)]
    for name, profile, holds in cases:
        for way in (profile, profile.reversed() if isinstance(profile, Path) else profile[::-1]):
            mesh = solids.lathe(way, segments=200)
            assert (volume(mesh), gaps(mesh)) == (pytest.approx(holds, rel=5e-3), 0), name
            assert lit_from_outside(mesh), name


def test_a_part_of_a_turn_runs_from_start_to_end():
    quarter = solids.lathe([(2, 0), (2, 1)], start=0, end="90deg")
    assert bounds(quarter) == pytest.approx([0, 0, 0, 2, 1, 2], abs=1e-6)
    corners, _, uvs = (lane.reshape(-1, lane.shape[-1]) for lane in triangles(quarter))
    assert uvs[:, 0] == pytest.approx(numpy.arctan2(corners[:, 0], corners[:, 2]) / (math.pi / 2), abs=1e-6)
    assert uvs[:, 1] == pytest.approx(1 - corners[:, 1])
    # All the way round, the middle of a texture is toward the viewer and its right is to the right.
    corners, _, uvs = (lane.reshape(-1, lane.shape[-1]) for lane in triangles(solids.lathe([(2, 0), (2, 1)])))
    assert corners[numpy.isclose(uvs[:, 0], 0.5)][:, 2] == pytest.approx(2)
    assert corners[numpy.isclose(uvs[:, 0], 0.75)][:, 0] == pytest.approx(2)


def test_a_turn_of_few_segments_has_flat_sides():
    def ways(mesh):
        return len(numpy.unique(numpy.array(mesh.measures[1]).round(4) + 0.0, axis=0))

    profile = [(0, 0), (1, 0), (0, 2)]
    assert ways(solids.lathe(profile, segments=6)) == 6 + 1
    corners, normals, _ = triangles(solids.lathe(profile, segments=6))
    along = corners[:, 1] - corners[:, 0]
    assert numpy.abs((normals[:, 0] * along).sum(axis=1)).max() < 1e-6
    # Under a wider crease two sides that meet are lit as one there, and share their corners.
    assert len(solids.lathe(profile, segments=6, crease_angle=2).measures[0]) \
        < len(solids.lathe(profile, segments=6).measures[0])


def test_a_superellipsoid_is_a_ball_an_eight_sided_solid_or_a_box_rounded_over():
    # Of its three exponents that have a volume in few words: a ball, eight flat faces, and nearly the whole box.
    for exponent, size in ((2, 4 / 3 * math.pi), (1, 4 / 3), (40, 8)):
        solid = solids.superellipsoid((2, 3, 5), exponent, width_segments=96, height_segments=64)
        assert volume(solid) == pytest.approx(size * 30, rel=0.01)
        assert gaps(solid) == 0
        assert bounds(solid) == pytest.approx([-2, -3, -5, 2, 3, 5])
        assert lit_from_outside(solid)
    points, normals, uvs, _ = (numpy.array(lane) for lane in solids.superellipsoid((22, 30, 22), 3).measures)
    shares = numpy.abs(points / (22, 30, 22))
    assert (shares ** 3).sum(axis=1) == pytest.approx(1, abs=1e-5)
    # Every point faces the way the solid grows fastest there, the top and the bottom straight up and down.
    grows = numpy.sign(points) * shares ** 2 / (22, 30, 22)
    assert normals == pytest.approx(grows / numpy.linalg.norm(grows, axis=1)[:, None], abs=1e-3)
    # The middle of a texture is toward the viewer, and its right to the right.
    middle = points[(numpy.abs(uvs - (0.5, 0.5)) < 1e-6).all(axis=1)]
    assert middle == pytest.approx(numpy.array([[0, 0, 22]]))
    assert points[(numpy.abs(uvs - (0.75, 0.5)) < 1e-6).all(axis=1)] == pytest.approx(numpy.array([[22, 0, 0]]))
    assert solids.superellipsoid([22, 30, 22], 3) is solids.superellipsoid((22, 30, 22), 3.0)
    for refused, problem, said in (
        (dict(radii=(1, 1)), TypeError, "three numbers, along x, y and z"),
        (dict(radii=(1, 0, 1)), ValueError, "'radii' are more than 0"),
        (dict(radii=(1, 1, 1), exponent=0.5), ValueError, "'exponent' is at least 1"),
        (dict(radii=(1, 1, 1), width_segments=2), ValueError, "'width_segments' is at least 3"),
    ):
        with pytest.raises(problem, match=said):
            solids.superellipsoid(**refused)


# -- reading


#: A tent: a square floor with a corner to each side of the roof's ridge, so no two sides are alike.
POINTS = [(0, 0, 0), (2, 0, 0), (2, 0, 2), (0, 0, 2), (0.5, 1, 1)]
FACES = [(0, 1, 2, 3), (4, 1, 0), (4, 2, 1), (4, 3, 2), (4, 0, 3)]
TRIANGLES = [(0, 1, 2), (0, 2, 3), *FACES[1:]]
HOLDS = 4 / 3


def ply(order: str) -> bytes:
    form = {"": "ascii", "<": "binary_little_endian", ">": "binary_big_endian"}[order]
    head = "\n".join(["ply", f"format {form} 1.0", "comment a tent", "element vertex 5",
                      *(f"property float {axis}" for axis in "xyz"), "property uchar red", "element face 5",
                      "property list uchar int vertex_indices", "end_header", ""])
    if not order:
        return (head + "\n".join([*(f"{x} {y} {z} 9" for x, y, z in POINTS),
                                  *(" ".join(map(str, (len(face), *face))) for face in FACES)])).encode()
    return head.encode() + b"".join([struct.pack(order + "3fB", *point, 9) for point in POINTS]
                                    + [struct.pack(f"{order}B{len(face)}i", len(face), *face) for face in FACES])


def gltf(**changes) -> dict:
    """The tent as a glTF document, its data within it."""
    points = b"".join(struct.pack("<3f", *point) for point in POINTS)
    index = b"".join(struct.pack("<3H", *triangle) for triangle in TRIANGLES)
    document = {
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 5, "type": "VEC3"},
                      {"bufferView": 1, "componentType": 5123, "count": 18, "type": "SCALAR"}],
        "bufferViews": [{"buffer": 0, "byteLength": 60}, {"buffer": 0, "byteOffset": 60, "byteLength": 36}],
        "buffers": [{"byteLength": 96, "uri": "data:application/octet-stream;base64,"
                                              + base64.b64encode(points + index).decode()}],
    }
    return document | changes


def packed(document: dict) -> bytes:
    """A document and its data in one binary file."""
    data = base64.b64decode(document["buffers"][0].pop("uri").split(",")[1])
    written = json.dumps(document).encode()
    written += b" " * (-len(written) % 4)
    chunks = struct.pack("<II", len(written), 0x4E4F534A) + written + struct.pack("<II", len(data), 0x004E4942) + data
    return b"glTF" + struct.pack("<II", 2, 12 + len(chunks)) + chunks


def written(tmp_path, name: str, data):
    file = tmp_path / name
    file.write_bytes(data if isinstance(data, bytes) else json.dumps(data).encode() if isinstance(data, dict)
                     else data.encode())
    return file


def test_every_kind_of_file_answers_the_mesh_it_holds(tmp_path):
    corners = [[POINTS[index] for index in triangle] for triangle in TRIANGLES]
    files = {
        "tent.obj": "\n".join([*("v %g %g %g" % point for point in POINTS),
                               *("f " + " ".join(str(index + 1) for index in face) for face in FACES)]),
        "back.obj": "\n".join([*("v %g %g %g 1 0 0" % point for point in POINTS), "s 1", "usemtl canvas",
                               *("f " + " ".join(f"{index - 5}//" for index in face) for face in FACES)]),
        "text.stl": "solid tent\n" + "".join("facet normal 0 0 0\nouter loop\n" + "".join(
            "vertex %g %g %g\n" % point for point in facet) + "endloop\nendfacet\n" for facet in corners) + "endsolid",
        # A binary one may begin with the word a text one does.
        "bytes.stl": b"solid".ljust(80) + struct.pack("<I", 6) + b"".join(
            struct.pack("<12fH", 0, 0, 0, *(part for point in facet for part in point), 0) for facet in corners),
        "text.ply": ply(""), "little.ply": ply("<"), "big.ply": ply(">"),
        "tent.gltf": gltf(), "tent.glb": packed(gltf()),
    }
    for name, data in files.items():
        mesh = solids.read(written(tmp_path, name, data))
        assert (volume(mesh), gaps(mesh)) == (pytest.approx(HOLDS), 0), name
        assert bounds(mesh) == [0, 0, 0, 2, 1, 2] and lit_from_outside(mesh), name
        # Each side is flat, and shares its corners with no other.
        assert len(mesh.measures[0]) == 4 + 4 * 3, name


def test_an_obj_keeps_its_normals_and_its_texture_the_right_way_up(tmp_path):
    file = written(tmp_path, "sheet.obj", """
        v 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nvt 0 0\nvt 1 0\nvt 1 0.75\nvt 0 0.75\nvn 0 0.6 0.8
        f 1/1/1 2/2/1 \\\n 3/3/1 4/4/1""")
    points, normals, uvs, _ = solids.read(file).measures
    assert numpy.array(normals) == pytest.approx(numpy.array([(0, 0.6, 0.8)] * 4))
    assert dict(zip(points, uvs)) == {(0, 0, 0): (0, 1), (1, 0, 0): (1, 1), (1, 1, 0): (1, 0.25), (0, 1, 0): (0, 0.25)}


def test_a_face_with_a_dent_is_filled_as_it_is_drawn(tmp_path):
    arrow = [(0, 0), (2, 1), (0, 2), (0.5, 1)]
    file = written(tmp_path, "arrow.obj", "\n".join([*(f"v {x} {y} {x + y}" for x, y in arrow), "f 4 1 2 3"]))
    corners, _, _ = triangles(solids.read(file))
    face = numpy.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    assert (face[:, 2] > 0).all() and face[:, 2].sum() / 2 == pytest.approx(1.5)


def test_a_gltf_stands_where_its_nodes_put_it(tmp_path):
    half = math.sqrt(0.5)
    nodes = [{"children": [1, 2], "translation": [10, 0, 0]},
             {"mesh": 0, "rotation": [0, half, 0, half], "scale": [1, 2, 1]},
             # Moved by a matrix that mirrors it, given a column at a time.
             {"mesh": 0, "matrix": [-1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 5, 0, 1]},
             {"mesh": 0}]
    file = written(tmp_path, "nodes.gltf", gltf(nodes=nodes))
    mesh = solids.read(file)
    assert volume(mesh) == pytest.approx(HOLDS * 3) and gaps(mesh) == 0 and lit_from_outside(mesh)
    assert bounds(mesh) == pytest.approx([8, 0, -2, 12, 6, 2])
    # Made to a size, it is as long as that and stands about its origin.
    assert bounds(solids.read(file, size=3)) == pytest.approx([-1, -1.5, -1, 1, 1.5, 1])


def test_a_mesh_is_read_once_for_all_that_ask_for_it_alike_and_again_when_its_file_has_changed(tmp_path):
    triangle = "v 0 0 0\nv {} 0 0\nv 0 1 0\nf 1 2 3\n"
    file = written(tmp_path, "corner.obj", triangle.format(1).encode())
    mesh = solids.read(file)
    assert solids.read(str(file)) is mesh and solids.read(file, size=3) is not mesh
    assert solids.read(file, size=3) is solids.read(file, size=3.0)
    written(tmp_path, "corner.obj", triangle.format(125).encode())
    assert bounds(solids.read(file))[3] == 125
    # One that may name other files is read at every call, since those may have changed.
    named = written(tmp_path, "corner.gltf", gltf(nodes=[{"mesh": 0}]))
    assert solids.read(named) is not solids.read(named)


def test_what_a_file_holds_that_is_not_read_is_named(tmp_path):
    def changed(change) -> dict:
        document = gltf()
        change(document)
        return document

    squeezed = {"KHR_draco_mesh_compression": {"bufferView": 0, "attributes": {"POSITION": 0}}}
    cases = [
        ("a.fbx", b"", "it reads .glb, .gltf, .obj, .stl, .ply"),
        ("draco.gltf", changed(lambda d: (d["accessors"][0].pop("bufferView"),
                                          d["meshes"][0]["primitives"][0].update(extensions=squeezed))),
         "KHR_draco_mesh_compression"),
        ("needs.gltf", gltf(extensionsRequired=["EXT_mesh_gpu_instancing"]), "needs EXT_mesh_gpu_instancing"),
        ("meshopt.gltf", changed(lambda d: d["bufferViews"][0].update(extensions={"EXT_meshopt_compression": {}})),
         "EXT_meshopt_compression"),
        ("sparse.gltf", changed(lambda d: d["accessors"][0].update(sparse={"count": 1})), "sparse"),
        ("far.gltf", gltf(buffers=[{"byteLength": 96, "uri": "https://example.com/a.bin"}]),
         "https://example.com/a.bin"),
        ("old.gltf", gltf(asset={"version": "1.0"}), "glTF 1.0"),
        ("lines.gltf", changed(lambda d: d["meshes"][0]["primitives"][0].update(mode=1)), "holds no triangles"),
        ("short.glb", packed(gltf())[:-20], "ends before accessor 1"),
        ("cloud.ply", ply("").split(b"element face")[0] + b"end_header\n" + ply("").split(b"end_header\n")[1],
         "points and no faces"),
        ("strips.ply", ply("").replace(b"element face", b"element tristrips"), "strips"),
        ("cut.stl", b"\0" * 90, "no number of facets"),
        ("line.obj", "v 0 0 0\nv 1 0 0\nf 1 1 1", "holds no triangles"),
        ("unplaced.obj", "v 0 0 0\nv 1 0 0\nv 0 1 0\nvt nan 0\nf 1/1 2/1 3/1",
         "a texture coordinate that is not a number"),
        ("far.obj", "v 0 0 0\nv 1 0 0\nf 1 2 3", "not given"),
        ("curve.obj", "v 0 0 0\nsurf 0 1 0 1 1", "curved surfaces"),
    ]
    for name, data, said in cases:
        with pytest.raises(ValueError) as problem:
            solids.read(written(tmp_path, name, data))
        assert name in str(problem.value) and said in str(problem.value), name


def test_a_mesh_with_no_normals_is_smooth_up_to_the_crease(tmp_path):
    # A ball's own points are its normals.
    ball = solids.lathe(Path.from_svg("M 0 1 A 1 1 0 0 0 0 -1"), segments=48)
    points, _, _, indices = ball.measures
    file = written(tmp_path, "ball.obj", "\n".join(
        [*("v %.7g %.7g %.7g" % point for point in points),
         *("f %d %d %d" % tuple(index + 1 for index in indices[at:at + 3]) for at in range(0, len(indices), 3))]))
    found, normals, _, _ = (numpy.array(lane) for lane in solids.read(file).measures)
    assert numpy.abs(normals - found).max() < 0.02
    flat = solids.read(file, crease_angle=0)
    assert len(flat.measures[0]) > 3 * len(found)


def test_a_superellipsoid_of_more_faces_than_one_call_makes_is_refused():
    with pytest.raises(ValueError, match="'width_segments' times 'height_segments' is at most 1000000"):
        solids.superellipsoid((1, 1, 1), width_segments=100_000, height_segments=11)
