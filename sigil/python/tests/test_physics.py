import math
import subprocess
import sys

import numpy as np
import pytest

from sigil import physics
from sigil.physics import Emitter, Points


def lengths(points: Points) -> np.ndarray:
    ends = points.positions[points.links]
    return np.hypot(*(ends[:, 1] - ends[:, 0]).T)


def speeds(points: Points) -> np.ndarray:
    return np.hypot(*points.velocities.T)


# Steps.


def test_the_same_seconds_give_the_same_motion_at_any_frame_rate():
    def moved(frames_a_second: int) -> Points:
        points = physics.cloth(100, 40, 80, 60, columns=5, rows=4)
        mouth = Emitter(position=((0, 200), 0), rate=70, lifetime=(0.4, 0.9), values={"size": (2, 5)})
        for _ in range(2 * frames_a_second):
            points.step(1 / frames_a_second, physics.gravity(), physics.wind(), physics.flock(), emitters=[mouth])
        return points

    reference = moved(120)
    for frames_a_second in (24, 25, 60, 144, 240):
        points = moved(frames_a_second)
        assert points.time == pytest.approx(2)
        np.testing.assert_array_equal(points.positions, reference.positions)
        np.testing.assert_array_equal(points.values["size"], reference.values["size"])


def test_what_is_left_of_a_step_waits_for_the_next_call():
    points = Points([(0, 0)], (100, 0), time_step=0.1)
    points.step(0.05)
    assert (points.time, *points.positions[0]) == (0, 0, 0)
    points.step(0.05)
    assert (points.time, *points.positions[0]) == pytest.approx((0.1, 10, 0))


# Forces.


def test_each_stock_force_accelerates_points_as_it_says():
    positions, velocities = np.array([(0.0, 0.0), (30.0, 40.0)]), np.array([(10.0, 0.0), (0.0, -6.0)])
    cases = [
        (physics.gravity(900, x=5), [(5, 900), (5, 900)]),
        (physics.drag(0.5), [(-5, 0), (0, 3)]),
        (physics.attract(30, 40, 100), [(60, 80), (0, 0)]),
        (physics.attract(30, 40, -100, radius=100), [(-30, -40), (0, 0)]),
        (physics.attract(30, 40, 100, radius=50), [(0, 0), (0, 0)]),
    ]
    for force, expected in cases:
        answered = np.broadcast_to(force(positions, velocities), (2, 2))
        np.testing.assert_allclose(answered, expected, atol=1e-9)


def test_any_function_of_positions_and_velocities_is_a_force_and_they_add_up():
    points = Points([(0, 0), (0, 0)], time_step=0.01)
    points.step(1, lambda positions, velocities: [(6, 0), (0, 6)], physics.gravity(4))
    np.testing.assert_allclose(points.velocities, [(6, 4), (0, 10)])


def test_wind_is_one_smooth_field_that_neither_gathers_points_nor_thins_them():
    places = np.random.default_rng(3).random((500, 2)) * 4000 - 2000
    still = np.zeros_like(places)
    field = physics.wind(100, seed="north")
    pushed = field(places, still)
    np.testing.assert_array_equal(pushed, physics.wind(100, seed="north")(places, still))
    assert np.abs(pushed - physics.wind(100, seed="south")(places, still)).max() > 50
    assert 50 < np.hypot(*pushed.T).mean() < 150
    assert np.abs(field(places + 1, still) - pushed).max() < 10
    spread = sum((field(places + step, still) - field(places - step, still))[:, axis]
                 for axis, step in enumerate(np.eye(2) * 0.5))
    assert np.abs(spread).max() < 1e-3


def test_neighbors_are_the_pairs_that_measuring_every_pair_finds():
    generator = np.random.default_rng(5)
    for count, spread, radius in ((0, 1, 1), (1, 1, 1), (120, 300, 40), (120, 300, 1000), (60, 5, 6)):
        positions = generator.normal(0, spread, (count, 2))
        apart = np.linalg.norm(positions[:, None] - positions[None], axis=2)
        expected = {(i, j) for i, j in np.argwhere(apart < radius).tolist() if i != j}
        first, second = physics.neighbors(positions, radius)
        found = list(zip(first.tolist(), second.tolist()))
        assert len(found) == len(expected) and set(found) == expected


def test_each_weight_of_a_flock_does_what_it_is_named_for():
    def flown(**weights: float) -> Points:
        birds = Points()
        birds.emit(Emitter(position=((0, 160), (0, 160)), speed=100, lifetime=math.inf, seed="birds"), 60)
        unweighed = {"separation": 0, "alignment": 0, "cohesion": 0}
        birds.step(3, physics.flock(**unweighed | weights, radius=400, separation_radius=60, max_speed=100))
        return birds

    def nearest(birds: Points) -> float:
        apart = np.linalg.norm(birds.positions[:, None] - birds.positions[None], axis=2)
        return (apart + np.eye(len(birds)) * 1e9).min(axis=1).mean()

    def agreement(birds: Points) -> float:
        return np.hypot(*birds.velocities.mean(axis=0)) / 100

    alone = flown()
    np.testing.assert_allclose(speeds(alone), 100)
    assert nearest(flown(separation=3)) > 1.2 * nearest(alone)
    assert agreement(flown(alignment=3)) > 0.9 > 0.3 > agreement(alone)
    assert flown(cohesion=3).positions.std() < 0.7 * alone.positions.std()


def test_a_force_with_no_reach_does_nothing_and_a_wind_with_no_gusts_blows_one_way():
    positions, velocities = np.array([(0.0, 0.0), (30.0, 40.0)]), np.array([(10.0, 0.0), (0.0, -6.0)])
    np.testing.assert_array_equal(physics.attract(30, 40, 100, radius=0)(positions, velocities), np.zeros((2, 2)))
    alone = {"separation": 0, "alignment": 0, "cohesion": 0}
    for none, reach in (({"radius": 0, "separation_radius": 0}, {}), ({"separation_radius": 0}, {"separation": 0}),
                        ({"radius": 0}, {"alignment": 0, "cohesion": 0})):
        np.testing.assert_allclose(physics.flock(**none)(positions, velocities),
                                   physics.flock(**(alone if not reach else reach))(positions, velocities))
    steady = physics.wind(100, frequency=0)(positions, velocities)
    np.testing.assert_allclose(steady[0], steady[1])
    assert np.hypot(*steady[0]) > 0


def test_a_drag_slows_a_point_and_never_turns_it_however_strong():
    for amount in (0, 0.5, 10, 119, 121, 400, 1e4, 1e6):
        points = Points([(0, 0)], (100, 0))
        speeds_seen = [100.0]
        for _ in range(30):
            points.step(1 / 60, physics.drag(amount))
            speeds_seen.append(points.velocities[0, 0])
        assert speeds_seen == sorted(speeds_seen, reverse=True) and speeds_seen[-1] >= 0, amount
        # The same as the speed that is lost at that rate at every moment.
        assert speeds_seen[-1] == pytest.approx(100 * math.exp(-amount / 2), abs=1e-6), amount
    falling = Points([(0, 0)])
    falling.step(5, physics.gravity(300), physics.drag(400))
    np.testing.assert_allclose(falling.velocities, [(0, 0.75)])


def test_no_more_is_pushed_by_a_flock_than_its_force_allows():
    positions = np.random.default_rng(2).random((40, 2)) * 80
    velocities = np.random.default_rng(3).normal(0, 100, (40, 2))
    for most in (20, 240):
        pushed = np.hypot(*physics.flock(max_force=most)(positions, velocities).T)
        assert pushed.max() == pytest.approx(most)


# Points that come and go.


def test_points_that_cannot_be_added_leave_the_others_as_they_were():
    points = Points([(0, 0), (1, 0), (2, 0)])
    points.add([(3, 0)], size=4)
    refused = {"velocities": {"velocities": [(0, 0)] * 2}, "lifetime": {"lifetime": [1, 2]}, "age": {"age": [1, 2]},
               "size": {"size": [1, 2]}, "ink": {"ink": np.eye(2)}}
    for name, options in refused.items():
        with pytest.raises(ValueError, match=f"'{name}' is one for all or one for each of the 3 points added"):
            points.add([(0, 0)] * 3, **options)
    assert {len(each) for each in (points.positions, points.velocities, points.pinned, points.ages, points.lifetimes,
                                   *points.values.values())} == {4} and set(points.values) == {"size"}
    points.step(0.1, physics.gravity())


def test_a_pair_is_a_tuple_or_a_list():
    ranges = {"position": [[0, 10], [0, 10]], "angle": ["-90deg", "0deg"], "speed": [10, 20],
              "values": {"size": [1, 2]}}
    pairs = {"position": ((0, 10), (0, 10)), "angle": (-math.pi / 2, 0), "speed": (10, 20), "values": {"size": (1, 2)}}
    born = []
    for given in (ranges, pairs):
        points = Points()
        points.emit(Emitter(**given), 20)
        points.connect(0, 1, given["speed"])
        born.append(points)
    np.testing.assert_array_equal(born[0].positions, born[1].positions)
    np.testing.assert_array_equal(born[0].velocities, born[1].velocities)
    np.testing.assert_array_equal(born[0].lengths, born[1].lengths)


def test_an_emitter_keeps_its_rate_and_bears_points_within_what_it_says():
    points = Points()
    mouth = Emitter(position=((10, 20), 5), rate=50, angle=(-0.5, 0.5), speed=(80, 90), lifetime=9,
                    values={"size": (2, 3), "kind": 4})
    points.step(2, emitters=[mouth])
    assert len(points) == 100
    # Born one after another, not a step's worth at a time.
    np.testing.assert_allclose(points.ages, 2 - np.arange(1, 101) / 50, atol=1e-9)
    born = points.positions - points.velocities * points.ages[:, None]
    np.testing.assert_allclose(born[:, 1], 5, atol=1e-9)
    headings = np.arctan2(points.velocities[:, 1], points.velocities[:, 0])
    for numbers, low, high in ((born[:, 0], 10, 20), (headings, -0.5, 0.5), (speeds(points), 80, 90),
                               (points.values["size"], 2, 3)):
        # Within the range, and near both ends of it.
        assert [numbers.min(), numbers.max()] == pytest.approx([low, high], abs=(high - low) / 4)
        assert low - 1e-9 <= numbers.min() and numbers.max() <= high + 1e-9
    assert set(points.values["kind"]) == {4}


def test_a_point_is_retired_at_the_end_of_its_life_and_takes_its_numbers_with_it():
    points = Points([(0, 0)])
    points.add([(1, 0), (2, 0), (3, 0)], lifetime=[0.5, 2, 1], size=[10, 20, 30], ink=np.eye(3))
    np.testing.assert_array_equal(points.values["size"], [0, 10, 20, 30])
    points.step(0.25)
    np.testing.assert_allclose(points.progress, [0, 0.5, 0.125, 0.25])
    points.step(0.5)
    np.testing.assert_array_equal(points.positions[:, 0], [0, 2, 3])
    np.testing.assert_array_equal(points.values["size"], [0, 20, 30])
    np.testing.assert_array_equal(points.values["ink"], [(0, 0, 0), (0, 1, 0), (0, 0, 1)])


def test_removing_a_point_takes_its_links_and_leaves_the_others_joining_what_they_joined():
    points = physics.rope(0, 0, 50, 0, 6)
    points.keep(points.positions[:, 0] != 20)
    np.testing.assert_array_equal(points.positions[points.links][:, :, 0], [(0, 10), (30, 40), (40, 50)])


# Links and constraints.


def test_a_rope_hangs_from_what_holds_it_at_its_own_length():
    points = physics.rope(0, 0, 100, 0, 11, iterations=30)
    points.step(12, physics.gravity(), physics.drag(2))
    np.testing.assert_array_equal(points.positions[0], (0, 0))
    np.testing.assert_allclose(points.positions[-1], (0, 100), atol=2)
    np.testing.assert_allclose(lengths(points), 10, rtol=0.03)


def test_a_rope_and_a_cloth_of_few_points_are_those_points():
    for count in (0, 1, 2):
        rope = physics.rope(0, 0, 10, 0, count)
        assert (len(rope), len(rope.links), int(rope.pinned.sum())) == (count, max(count - 1, 0), min(count, 1))
        rope.step(0.1, physics.gravity())
    assert len(physics.cloth(0, 0, 9, 9, columns=0, rows=0)) == 0


def test_a_rope_longer_than_its_span_sags_evenly_between_two_ends():
    points = physics.rope(0, 0, 100, 0, 11, length=130, pins=(0, -1), iterations=30)
    points.step(12, physics.gravity(), physics.drag(2))
    np.testing.assert_array_equal(points.positions[[0, -1]], [(0, 0), (100, 0)])
    assert points.positions[5, 1] == points.positions[:, 1].max() > 30
    np.testing.assert_allclose(points.positions[:, 1], points.positions[::-1, 1], atol=1)


def test_a_cloth_links_each_point_to_its_neighbours_and_hangs_by_the_points_that_hold():
    points = physics.cloth(10, 20, 60, 40, columns=4, rows=3, pins=(0, 3))
    assert len(points) == 12 and len(points.links) == 3 * 3 + 4 * 2
    np.testing.assert_allclose(lengths(points), 20)
    held = points.positions[[0, 3]].copy()
    points.step(4, physics.gravity(), physics.drag(1))
    np.testing.assert_array_equal(points.positions[[0, 3]], held)
    np.testing.assert_allclose(lengths(points), 20, rtol=0.1)


def test_a_point_that_holds_pulls_the_rest_to_where_it_is_put():
    points = physics.rope(0, 0, 0, 40, 5)
    points.positions[0] = (300, 0)
    points.step(8, physics.gravity(), physics.drag(3))
    np.testing.assert_allclose(points.positions[:, 0], 300, atol=1)


def test_a_link_may_be_a_range_that_acts_only_outside_it():
    points = Points([(0, 0), (4, 0), (0, 50), (15, 50), (0, 90), (90, 90)])
    points.connect([0, 2, 4], [1, 3, -1], (10, 20))
    points.step(points.time_step)
    np.testing.assert_allclose(lengths(points), [10, 15, 20])
    np.testing.assert_allclose(points.positions[:2, 0], [-3, 7])


def test_a_link_that_is_cut_holds_no_more():
    points = physics.rope(0, 0, 0, 30, 4)
    points.disconnect(points.links[:, 1] == 2)
    points.step(1, physics.gravity(100))
    assert points.positions[1, 1] < 12 and points.positions[2, 1] > 60
    np.testing.assert_allclose(lengths(points), 10, rtol=0.05)


def test_a_constraint_is_any_function_of_positions_and_takes_the_speed_it_stops():
    points = Points([(0, 0), (0, 80)], (30, 0))
    points.pinned[1] = True
    points.step(3, physics.gravity(), constraints=[lambda positions: np.minimum(positions, (np.inf, 50))])
    np.testing.assert_allclose(points.positions, [(90, 50), (0, 80)])
    np.testing.assert_allclose(points.velocities, [(30, 0), (0, 0)], atol=1e-9)


def test_an_index_that_names_no_point_is_refused():
    with pytest.raises(IndexError):
        physics.rope(0, 0, 10, 0, 3).connect(0, 3)


def test_the_package_is_imported_without_numpy_and_points_ask_for_it_by_name():
    program = """
import sys
sys.modules["numpy"] = None
import sigil
from sigil import physics, solids
for make in (physics.Points, lambda: solids.lathe([(1, 0), (1, 1)])):
    try:
        make()
    except ImportError as missing:
        assert "NumPy" in str(missing)
    else:
        raise SystemExit("made without NumPy")
"""
    finished = subprocess.run([sys.executable, "-X", "utf8", "-c", program], capture_output=True, text=True, encoding="utf-8")
    assert finished.returncode == 0, finished.stderr
