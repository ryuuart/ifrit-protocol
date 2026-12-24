import pytest

from sigil.clock import TOLERANCE, Clock


def test_moving_the_clock_stops_at_every_whole_step_then_stands_at_the_moment():
    clock = Clock(0.1)
    stops = [(round(clock.time, 9), clock.delta) for _ in clock.steps_to(0.35)]
    assert stops == [(0.1, 0.1), (0.2, 0.1), (0.3, 0.1)]
    assert clock.time == 0.35 and clock.delta == pytest.approx(0.35)
    assert clock.overstep_fraction == pytest.approx(0.5)
    # A moment that has not moved takes no step.
    assert list(clock.steps_to(0.35)) == [] and clock.delta == 0.0


def test_an_interval_near_the_step_takes_exactly_one():
    # Frames at the step's own pace, each a little early or late, as a
    # display's are: one step each, never none then two.
    clock = Clock(1 / 60)
    taken = []
    moment = 0.0
    for wobble in [0.1, -0.1, 0.2, -0.2, 0.15, -0.15] * 10:
        moment += (1 + wobble) / 60
        taken.append(len(list(clock.steps_to(moment))))
    assert taken == [1] * 60
    # Further from a whole step than the tolerance, a step is not taken.
    early = Clock(1.0)
    assert list(early.steps_to(1 - TOLERANCE - 0.01)) == []
    assert early.overstep_fraction == pytest.approx(1 - TOLERANCE - 0.01)


def test_the_overstep_fraction_is_how_far_the_moment_is_past_the_last_step():
    clock = Clock(0.5)
    readings = []
    for moment in (0.1, 0.3, 0.6, 1.2):
        list(clock.steps_to(moment))
        readings.append(round(clock.overstep_fraction, 6))
    assert readings == [0.2, 0.6, 0.2, 0.4]


def test_the_clock_set_back_or_started_elsewhere_takes_no_step_on_the_way():
    clock = Clock(0.1)
    list(clock.steps_to(1.0))
    assert list(clock.steps_to(0.2)) == [] and clock.time == 0.2
    assert [round(stop, 9) for stop in clock.steps_to(0.4)] == [0.3, 0.4]
    clock.jump(10.0)
    assert clock.time == 10.0 and [round(stop, 9) for stop in clock.steps_to(10.1)] == [10.1]
    clock.restep(0.5)
    assert [round(stop, 9) for stop in clock.steps_to(11.1)] == [10.6, 11.1]
    with pytest.raises(ValueError, match="more than zero seconds"):
        Clock(0)
