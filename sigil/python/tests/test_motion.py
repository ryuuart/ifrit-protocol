import math

import numpy as np
import pytest

from sigil import arrange, color, motion


def test_a_tween_holds_its_ends_and_eases_between():
    assert motion.tween(-1, 10, 20, "500ms", delay=0.25) == 10
    assert motion.tween(0.25, 10, 20, "500ms", delay=0.25) == 10
    assert motion.tween(0.5, 10, 20, "500ms", delay=0.25, easing="linear") == pytest.approx(15)
    assert motion.tween(9, 10, 20, "500ms", delay=0.25) == 20
    assert motion.tween(0.5, (0, 0), (10, 20), 1, easing="linear") == (5, 10)


def test_the_css_easings_are_the_css_curves():
    values = {name: round(motion.ease(name)(0.5), 3) for name in ("linear", "ease", "ease-in", "ease-out", "ease-in-out")}
    assert values == {"linear": 0.5, "ease": 0.802, "ease-in": 0.315, "ease-out": 0.685, "ease-in-out": 0.5}
    with pytest.raises(ValueError, match="'bouncy' is not an easing"):
        motion.ease("bouncy")


def test_a_spring_is_a_function_of_time_that_comes_to_rest():
    under = [motion.spring(t / 10, 0, 1, stiffness=200, damping=8) for t in range(40)]
    assert under[0] == 0 and max(under) > 1.0
    assert motion.spring(10, 0, 1, stiffness=200, damping=8) == pytest.approx(1, abs=1e-6)
    critical = [motion.spring(t / 10, 0, 1, stiffness=100, damping=20) for t in range(40)]
    assert max(critical) <= 1.0 and critical[-1] == pytest.approx(1, abs=1e-3)
    over = motion.spring(3, 0, 1, stiffness=100, damping=60)
    assert 0.9 < over <= 1.0


def test_a_spring_that_nothing_pulls_goes_as_far_as_its_velocity_carries_it():
    assert motion.spring(3, 5, 9, stiffness=0) == 5
    assert motion.spring(3, 5, 9, stiffness=0, damping=0, velocity=2) == 11
    assert motion.spring(100, 0, 9, stiffness=0, damping=4, velocity=2) == pytest.approx(0.5)
    # A spring that hardly pulls is all but the same.
    assert motion.spring(3, 0, 9, stiffness=1e-9, damping=4, velocity=2) == pytest.approx(
        motion.spring(3, 0, 9, stiffness=0, damping=4, velocity=2), abs=1e-6)
    for name, value in (("mass", 0), ("stiffness", -1), ("mass", math.nan)):
        with pytest.raises(ValueError, match=f"'{name}'"):
            motion.spring(1, 0, 1, **{name: value})


def test_a_spring_is_said_by_its_period_and_damping_ratio():
    pace = math.tau / 0.8
    for ratio in (0.25, 1, 1.2):
        for time in (0.1, 0.5, 2):
            assert motion.spring(time, 0, 0.9, period="800ms", damping_ratio=ratio) == pytest.approx(
                motion.spring(time, 0, 0.9, stiffness=pace**2, damping=2 * ratio * pace))
    # With nothing slowing it a swing takes the period, whatever the mass.
    assert motion.spring(0.8, 0, 1, period=0.8, damping_ratio=0, mass=3) == pytest.approx(0)
    assert motion.spring(0.4, 0, 1, period=0.8, damping_ratio=0, mass=3) == pytest.approx(2)
    # A period alone comes to rest without going past.
    assert motion.spring(0.3, 0, 1, period=0.8) == motion.spring(0.3, 0, 1, period=0.8, damping_ratio=1)
    assert motion.spring(0.3, 0, 1) == motion.spring(0.3, 0, 1, stiffness=170, damping=26)
    for both in (dict(stiffness=1, period=1), dict(damping=1, damping_ratio=1)):
        with pytest.raises(ValueError, match="not both"):
            motion.spring(1, 0, 1, **both)
    with pytest.raises(ValueError, match="'period'"):
        motion.spring(1, 0, 1, period=0)


def test_a_spring_kept_is_where_the_function_of_time_has_it_however_it_is_stepped():
    for tuning in ({}, dict(period=0.8, damping_ratio=0.25), dict(period=0.8), dict(period=0.8, damping_ratio=1.5),
                   dict(stiffness=0, damping=3), dict(stiffness=0, damping=0)):
        kept = motion.Spring(2, 5, **tuning)
        for frame in range(1, 61):
            kept = kept.step(10, 1 / 60)
            assert kept.value == pytest.approx(motion.spring(frame / 60, 2, 10, velocity=5, **tuning)), tuning
        once = motion.Spring(2, 5, **tuning).step(10, 1)
        assert (once.value, once.velocity) == pytest.approx((kept.value, kept.velocity)), tuning


def test_a_spring_sent_elsewhere_keeps_its_velocity():
    moving = motion.Spring(0, period="800ms", damping_ratio=0.6).step(100, 0.1)
    assert moving.velocity > 0
    turned = moving.step(moving.value, 0.01)
    assert turned.value > moving.value and turned.velocity < moving.velocity
    assert moving.step(0, 0) is moving
    rested = moving.step(-20, 60)
    assert (rested.value, rested.velocity) == pytest.approx((-20, 0))
    both = motion.Spring(np.array([0.0, 5.0])).step(np.array([1.0, 1.0]), 0.1)
    assert both.value.tolist() == pytest.approx([motion.spring(0.1, 0, 1), motion.spring(0.1, 5, 1)])
    with pytest.raises(ValueError, match="not both"):
        motion.Spring(stiffness=1, period=1)


def test_a_move_is_between_two_of_anything_that_has_a_between():
    place = arrange.Placement(0, 10, 1), arrange.Placement(10, 20, 3)
    cases = [
        ((0, 4), 1), (((0, 4), (8, 8)), (2, 5)), (([0, 4], [8, 8]), [2, 5]), (place, arrange.Placement(2.5, 12.5, 1.5)),
        ((np.float32(0), np.float32(4)), 1), (("red", "blue"), color.mix("red", "blue", 0.25)),
        (((0, "red"), (4, "blue")), (1, color.mix("red", "blue", 0.25))),
    ]
    for (start, end), between in cases:
        for moved in (motion.lerp(start, end, 0.25), motion.tween(0.25, start, end, 1, easing="linear"),
                      motion.keyframes([(0, start), (1, end)])(0.25)):
            assert moved == between and type(moved) is type(between) or moved == pytest.approx(between), start
    halfway = motion.lerp(np.array([0.0, 2.0]), np.array([1.0, 4.0]), 0.5)
    assert halfway.tolist() == [0.5, 3.0]
    with pytest.raises(TypeError, match="nothing between"):
        motion.lerp(None, None, 0.5)


def test_keyframes_pass_through_every_frame_and_hold_the_first_and_the_last():
    track = motion.keyframes([(0, 0.0), ("1s", 10.0), (3, 30.0, "ease-in")])
    assert [track(time) for time in (-1, 0, 0.5, 1, 4)] == [0.0, 0.0, 5.0, 10.0, 30.0]


def test_a_frame_with_an_easing_shapes_the_stretch_that_arrives_at_it():
    track = motion.keyframes([(0, 0.0), (1, 10.0), (3, 30.0, "ease-in")])
    assert track(2) == pytest.approx(10 + 20 * motion.ease("ease-in")(0.5))


def test_a_stagger_is_the_delay_of_the_item_at_an_index():
    assert motion.stagger(3, "50ms", 0.1) == pytest.approx(0.25)


def test_a_stagger_sets_out_from_its_origin_and_each_item_waits_for_its_neighbour():
    turns = {"first": [0, 1, 2, 3, 4], "last": [4, 3, 2, 1, 0], "center": [2, 1, 0, 1, 2], "edges": [0, 1, 2, 1, 0],
             1: [1, 0, 1, 2, 3]}
    for origin, delays in turns.items():
        begun = [motion.stagger(index, 2, 1, count=5, origin=origin) for index in range(5)]
        assert begun == [1 + 2 * turn for turn in delays], origin
    assert [motion.stagger(index, 1, count=4, origin="center") for index in range(4)] == [1, 0, 0, 1]
    assert [motion.stagger(index, 1, count=4, origin="edges") for index in range(4)] == [0, 1, 1, 0]
    with pytest.raises(TypeError, match="'count'"):
        motion.stagger(1, 1, origin="edges")
    with pytest.raises(ValueError, match="'origin'"):
        motion.stagger(1, 1, count=4, origin="middle")
    # From an item that is not there none would begin at the start.
    for origin, count in ((4, 4), (-1, 4), (1.5, 4), (-1, None), (0.5, None)):
        with pytest.raises(ValueError, match="'origin' is the index of an item, a whole number from 0"):
            motion.stagger(1, 1, count=count, origin=origin)


def test_a_stagger_is_stated_by_the_time_all_its_items_spread_over():
    for origin, delays in {"first": [0, 1, 2, 3, 4], "last": [4, 3, 2, 1, 0], "center": [4, 2, 0, 2, 4],
                           "edges": [0, 2, 4, 2, 0], 1: [4 / 3, 0, 4 / 3, 8 / 3, 4]}.items():
        begun = [motion.stagger(index, total="4s", start=1, count=5, origin=origin) for index in range(5)]
        assert begun == pytest.approx([1 + delay for delay in delays]), origin
    # One item alone has nothing to spread over.
    assert motion.stagger(0, total=4, count=1) == 0
    with pytest.raises(ValueError, match="'each' item and the next or the 'total' of them, not both"):
        motion.stagger(1, 1, total=4, count=5)
    with pytest.raises(TypeError, match="'total' takes the 'count' of the items"):
        motion.stagger(1, total=4)
    with pytest.raises(TypeError, match="'each' item and the next, or the 'total'"):
        motion.stagger(1)
    for wrong in (-1, "-100ms", math.inf):
        with pytest.raises(ValueError, match="'total' takes"):
            motion.stagger(1, total=wrong, count=5)


def test_a_stagger_takes_a_list_of_when_its_items_begin():
    cues = [0, "430ms", 0.9, 1.12]
    assert [motion.stagger(index, cues) for index in range(4)] == [0, 0.43, 0.9, 1.12]
    assert [motion.stagger(index, cues, 1, origin="last") for index in range(4)] == [2.12, 1.9, 1.43, 1]
    assert [motion.stagger(index, np.array([0.0, 2.0, 5.0]), origin="center") for index in range(3)] == [2, 0, 2]
    # A stagger inside a cue starts at it.
    assert motion.stagger(2, "50ms", motion.stagger(1, cues)) == pytest.approx(0.53)
    for given, refusal in (((4, cues), "'index' is from 0 to 3"), ((0, []), "'each' is a list .* holds none"),
                           ((0.5, cues), "'each' holds the times of whole turns from 0 to 3, and none for 0.5"),
                           ((1, [0, -1]), "'each' takes")):
        with pytest.raises(ValueError, match=refusal):
            motion.stagger(*given)
    with pytest.raises(ValueError, match="'each' holds the times of 4 items, where the 'count' is 3"):
        motion.stagger(1, cues, count=3)
    with pytest.raises(ValueError, match="not both"):
        motion.stagger(1, cues, total=2)


def test_beats_on_cues_or_over_a_total_are_fitted_to_progress():
    def beats(progress, **options):
        return [motion.beat(progress, index, 3, duration=2, **options) for index in range(3)]

    # Moves of 2, the last begun at 6, take 8 in all, in whatever order the cues are written.
    assert beats(0.5, each=[0, 3, 6]) == [1, 0.5, 0]
    assert beats(0.5, each=[0, 6, 3]) == [1, 0, 0.5]
    assert beats(0.5, total=6) == [1, 0.5, 0]
    assert beats(1, each=[0, 6, 3]) == [1, 1, 1]
    assert motion.beat(0.5, 0, 1, total=6, duration=2) == 0.5


def test_beats_are_a_stagger_fitted_to_progress():
    def beats(progress, count=3, **options):
        return [motion.beat(progress, index, count, **options) for index in range(count)]

    # Three moves of 2, begun 1 apart, take 4 in all.
    assert beats(0.5, each=1, duration=2) == [1, 0.5, 0]
    assert beats(0.75, each="100ms", duration="200ms") == pytest.approx([1, 1, 0.5])
    assert beats(0.5, each=1, duration=2, origin="last") == [0, 0.5, 1]
    assert beats(1 / 3, each=1, duration=2, origin="edges") == pytest.approx([0.5, 0, 0.5])
    for origin in ("first", "last", "center", "edges", 1):
        for count in (4, 5) if origin == 1 else (1, 4, 5):
            assert beats(0, count, origin=origin) == beats(-1, count, origin=origin) == [0] * count
            assert beats(1, count, origin=origin) == beats(2, count, origin=origin) == [1] * count
            assert min(beats(0.999, count, origin=origin)) < 1  # the last of them lands at the end and no sooner
    assert beats(0.5, each=1, duration=0) == [1, 1, 0]


def test_progress_through_a_period_repeats_from_its_start_or_there_and_back():
    assert [motion.loop(time, 1) for time in (0, 0.5, 1, 2.5)] == [0, 0.5, 0, 0.5]
    assert [motion.ping_pong(time, 1) for time in (0, 0.25, 0.5, 0.75, 1)] == [0, 0.5, 1, 0.5, 0]


def test_a_value_is_carried_from_one_range_to_another_and_past_its_ends():
    assert [motion.remap(value, 10, 20, 0, 1) for value in (5, 10, 15, 20)] == [-0.5, 0, 0.5, 1]
    assert motion.remap(3, 1, 2, 100, 0) == -100
    assert motion.remap(7, 4, 4, 5, 6) == 5


def test_a_spring_no_number_can_follow_is_refused_and_so_is_one_that_is_pushed():
    for given in ({"damping_ratio": -1}, {"damping": -1}, {"period": 1, "damping_ratio": -0.5}):
        with pytest.raises(ValueError, match=f"'{list(given)[-1]}' of a spring is 0 or more"):
            motion.spring(0.3, 0, 1, **given)
    for given in ({"period": 1, "damping_ratio": 1e200}, {"period": 1e-200}, {"damping": 1e300}, {"mass": 1e-300}):
        with pytest.raises(ValueError):
            motion.spring(0.3, 0, 1, **given)
    assert motion.spring(0.0, 0, 1, damping=0) == 0.0


def test_a_run_of_items_that_cannot_be_is_refused_by_name():
    for count in (0, -2):
        with pytest.raises(ValueError, match="'count' is at least 1"):
            motion.stagger(0, 1, count=count, origin="last")
        with pytest.raises(ValueError, match="'count' is at least 1"):
            motion.beat(0.5, 0, count)
    with pytest.raises(TypeError, match="'count' takes a whole number"):
        motion.stagger(1, 1, count=2.5, origin="center")
    with pytest.raises(ValueError, match="'index' takes a finite number"):
        motion.stagger(math.nan, 1)
    for given in ({"duration": -1}, {"duration": math.inf}, {"each": -0.1}):
        with pytest.raises(ValueError, match=f"'{next(iter(given))}'"):
            motion.beat(0.5, 0, 3, **given)


def test_a_stagger_has_a_turn_for_each_item_there_is_and_no_other():
    for origin in ("first", "last", "center", "edges", 1):
        for index in (-1, 3, 9):
            with pytest.raises(ValueError, match="'index' is from 0 to 2 where the 'count' is 3"):
                motion.stagger(index, 1, count=3, origin=origin)
        with pytest.raises(ValueError, match="'index' is from 0 to 2"):
            motion.beat(0.5, 3, 3, origin=origin)
    with pytest.raises(ValueError, match="'index' is 0 or more, not -1"):
        motion.stagger(-1, 1)
    assert motion.stagger(1.5, 2, count=3) == 3 and motion.stagger(np.int64(2), 1, count=3) == 2
