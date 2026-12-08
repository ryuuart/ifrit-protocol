import pytest

from sigil import motion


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


def test_keyframes_stagger_and_loops():
    track = motion.keyframes([(0, 0.0), ("1s", 10.0), (3, 30.0, "ease-in")])
    assert [track(t) for t in (-1, 0, 0.5, 1, 4)] == [0.0, 0.0, 5.0, 10.0, 30.0]
    assert 10.0 < track(2) < 20.0
    assert motion.stagger(3, "50ms", 0.1) == pytest.approx(0.25)
    assert motion.loop(2.5, 1) == pytest.approx(0.5)
    assert motion.ping_pong(0.75, 1) == pytest.approx(0.5)
