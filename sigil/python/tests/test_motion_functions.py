import math

import pytest

from sigil import motion


def test_steps_jump_where_css_says():
    inputs = (-0.5, 0.0, 0.49, 0.5, 0.99, 1.0, 1.5)
    table = {
        "steps(2)": (-0.5, 0, 0, 0.5, 0.5, 1, 1.5),
        "steps(2, end)": (-0.5, 0, 0, 0.5, 0.5, 1, 1.5),
        "steps(2, jump-start)": (0, 0.5, 0.5, 1, 1, 1, 2),
        "steps(2, jump-none)": (-1, 0, 0, 1, 1, 1, 3),
        "steps(2, jump-both)": (0, 1 / 3, 1 / 3, 2 / 3, 2 / 3, 1, 4 / 3),
        "step-start": (0, 1, 1, 1, 1, 1, 2),
        "step-end": (-1, 0, 0, 0, 0, 1, 1),
    }
    for text, outputs in table.items():
        assert [motion.ease(text)(at) for at in inputs] == pytest.approx(outputs), text
    assert motion.steps(3, "jump-none")(0.5) == motion.ease("steps(3, jump-none)")(0.5) == 0.5


def test_linear_places_its_stops_as_css_does():
    table = {
        "linear(0, 0.25 75%, 1)": {-1: -1 / 3, 0: 0, 0.375: 0.125, 0.75: 0.25, 0.875: 0.625, 1: 1, 2: 4},
        "linear(0, 0.5, 1, 0)": {1 / 3: 0.5, 2 / 3: 1, 1: 0},  # stops with no place stand evenly
        "linear(0, 1 25% 75%, 0)": {0.25: 1, 0.5: 1, 0.75: 1, 0.875: 0.5},  # held between two places
        "linear(0, 75% 1, 1)": {0.75: 1, 0.375: 0.5},  # the percentage may come first
        "linear(0, 0.2 50%, 0.8 50%, 1)": {0.25: 0.1, 0.5: 0.8, 0.75: 0.9},  # a jump takes the later stop
        "linear(0, 1 60%, 0.5 40%, 1)": {0.6: 0.5, 0.8: 0.75},  # none stands before the one ahead of it
        "linear(0.3)": {0: 0.3, 1: 0.3},
    }
    for text, values in table.items():
        for at, output in values.items():
            assert motion.ease(text)(at) == pytest.approx(output), (text, at)
    assert motion.linear(0, (1, 0.25, 0.75), 0)(0.875) == pytest.approx(0.5)


def test_a_cubic_bezier_is_the_curve_and_goes_on_along_its_tangents():
    for points in ((0.25, 0.1, 0.25, 1), (1, 0, 0, 1), (0, 1, 1, 0), (0.34, 1.56, 0.64, 1), (0, 0, 0, 0), (1, 1, 1, 1)):
        x1, y1, x2, y2 = points
        easing = motion.cubic_bezier(*points)
        assert (easing(0), easing(1)) == (0, 1)
        for along in (0.1, 0.35, 0.5, 0.8):
            x, y = (3 * (1 - along) ** 2 * along * first + 3 * (1 - along) * along**2 * second + along**3
                    for first, second in ((x1, x2), (y1, y2)))
            # An upright curve turns the last digits of x into more of y.
            assert easing(x) == pytest.approx(y, abs=2e-3 if points[:3] == (1, 0, 0) else 1e-6), points
    assert motion.ease("ease-in")(2) == pytest.approx(1 + 1 / 0.58)
    assert motion.ease("ease-out")(2) == 1
    assert motion.ease("cubic-bezier(0.5, 1, 1, 1)")(-0.5) == pytest.approx(-1)


def test_css_text_is_read_in_any_case_and_refused_when_css_refuses_it():
    assert motion.ease(" Ease-Out ") is motion.ease("ease-out")
    assert motion.ease("CUBIC-BEZIER( .42,0 , 1,1 )")(0.5) == motion.ease("ease-in")(0.5)
    for text in ("steps()", "steps(0)", "steps(1.5)", "steps(1, jump-none)", "steps(3, middle)", "steps(3, end, end)",
                 "cubic-bezier(0, 0, 1)", "cubic-bezier(-0.1, 0, 1, 1)", "cubic-bezier(0, nan, 1, 1)", "linear()",
                 "linear(0, 50%)", "linear(0, 10% 1 20%)", "linear(0, 1 10% 20% 30%)", "spring(1)", "steps", ""):
        with pytest.raises(ValueError, match="is not an easing"):
            motion.ease(text)


def test_every_named_easing_begins_at_zero_and_lands_on_one():
    for name, easing in motion.EASINGS.items():
        if name == "step-start":
            continue
        assert (easing(0.0), easing(1.0)) == pytest.approx((0, 1), abs=1e-12), name
        if not name.startswith(("linear", "ease", "step")):
            assert (easing(-3.0), easing(3.0)) == pytest.approx((0, 1), abs=1e-12), name
        if name.endswith("-in") and name != "ease-in":
            arriving, both = motion.ease(name[:-3] + "-out"), motion.ease(name + "-out")
            assert easing(0.3) == pytest.approx(1 - arriving(0.7)), name
            assert both(0.15) == pytest.approx(easing(0.3) / 2) and both(0.85) == pytest.approx(1 - easing(0.3) / 2)
    assert motion.ease("bounce-out")(1 / 2.75) == pytest.approx(1)
    assert motion.ease("back-out")(0.6) > 1 and max(motion.ease("elastic-out")(at / 50) for at in range(50)) > 1.3


def test_waves_are_the_oscillators_and_agree_on_their_cycle():
    eighths = [index / 8 for index in range(8)]
    table = {
        motion.sine: (0, math.sqrt(0.5), 1, math.sqrt(0.5), 0, -math.sqrt(0.5), -1, -math.sqrt(0.5)),
        motion.triangle: (0, 0.5, 1, 0.5, 0, -0.5, -1, -0.5),
        motion.sawtooth: (0, 0.25, 0.5, 0.75, -1, -0.75, -0.5, -0.25),
        motion.square: (1, 1, 1, 1, -1, -1, -1, -1),
    }
    for wave, values in table.items():
        assert [wave(time) for time in eighths] == pytest.approx(values), wave.__name__
        assert [wave(time - 5) for time in eighths] == pytest.approx(values), wave.__name__
        assert wave(0.8, 10, 40, period="500ms", phase=0.25) == pytest.approx(
            wave(0.85, 10, 40, frequency=2) if wave is motion.square else 25 + 15 * wave(0.85))
        assert wave(7.3, frequency=0) == wave(3.1, period=0) == wave(0)
        with pytest.raises(ValueError, match="not both"):
            wave(0, frequency=1, period=1)
    assert [motion.square(time, 0, 1, duty=0.25) for time in (0, 0.2, 0.25, 0.9)] == [1, 1, 0, 0]


def test_a_time_is_held_between_steps_and_the_steps_are_counted():
    times = (-0.1, 0, 0.24, 0.25, 0.6, 3)
    assert [motion.hold(time, frequency=4) for time in times] == [-0.25, 0, 0, 0.25, 0.5, 3]
    assert [motion.step_index(time, period="250ms") for time in times] == [-1, 0, 0, 1, 2, 12]
    assert (motion.hold(1.7), motion.step_index(1.7)) == (1, 1) and type(motion.step_index(1.7)) is int
    for rate in (24, 60, 100):  # a clock that ticks at the rate takes one step a tick, rounding or not
        ticks = [tick / rate for tick in range(2000)]
        assert [motion.step_index(time, frequency=rate) for time in ticks] == list(range(2000))
        held = [motion.hold(time, period=0.3) for time in ticks]
        assert [motion.hold(time, period=0.3) for time in held] == held
    with pytest.raises(ValueError, match="not both"):
        motion.hold(1, frequency=1, period=1)
    for name in ("frequency", "period"):
        with pytest.raises(ValueError, match=f"'{name}'"):
            motion.step_index(1, **{name: 0})


def test_an_envelope_rises_settles_holds_and_is_let_go_from_where_it_is():
    note = dict(attack=0.1, decay="200ms", sustain=0.5, release=0.4)
    values = {-1: 0, 0: 0, 0.05: 0.5, 0.1: 1, 0.2: 0.75, 0.3: 0.5, 0.9: 0.5, 1: 0.5, 1.2: 0.25, 1.4: 0, 9: 0}
    assert [motion.envelope(time, 1, **note) for time in values] == pytest.approx(list(values.values()))
    assert motion.envelope(9, **note) == 0.5  # never let go
    assert motion.envelope(0.25, 0.05, **note) == pytest.approx(0.25)  # let go while it rose
    assert [motion.envelope(time, 1) for time in (-0.1, 0, 0.9, 1)] == [0, 1, 1, 0]
    assert motion.envelope(0.5, attack=1, easing="quad-in") == 0.25


def test_an_envelope_of_less_than_no_time_is_let_go_at_once():
    assert [motion.envelope(time, -5, release=2) for time in (-1, 0, 1, 2)] == [
        motion.envelope(time, 0, release=2) for time in (-1, 0, 1, 2)] == [0, 1, 0.5, 0]


def test_a_decay_loses_the_same_share_in_every_time_constant():
    levels = [motion.decay(time, "500ms") for time in (-1, 0, 0.5, 1)]
    assert levels == pytest.approx([0, 1, math.exp(-1), math.exp(-2)])
    assert 0 < motion.decay(20, 0.5) < 1e-15
    assert motion.decay(1, math.inf) == 1
    with pytest.raises(ValueError, match="'time_constant'"):
        motion.decay(1, 0)


def test_chance_answers_the_same_for_the_same_seed_and_index():
    # Written out, so a change that would move every sketch's draws is seen.
    assert [round(motion.random(index, 0, 100)) for index in range(6)] == [88, 91, 83, 56, 9, 78]
    assert motion.random(-3, seed="x") == motion.random(-3, seed="x") != motion.random(-3, seed="y")
    draws = [motion.random(index, seed=4) for index in range(4000)]
    assert 0 <= min(draws) < 0.01 and 0.99 < max(draws) < 1
    assert sum(draws) / 4000 == pytest.approx(0.5, abs=0.02)
    following = sum((draw - 0.5) * (after - 0.5) for draw, after in zip(draws, draws[1:])) / 4000 * 12
    seeds = sum((draw - 0.5) * (motion.random(index, seed=5) - 0.5) for index, draw in enumerate(draws)) / 4000 * 12
    assert abs(following) < 0.05 and abs(seeds) < 0.05
    assert {motion.random(index, 1, 6, step=1) for index in range(200)} == {1, 2, 3, 4, 5, 6}
    assert max(motion.random(index, 0, 0.3, step=0.1) for index in range(200)) == pytest.approx(0.3)
    assert {motion.random_item(index, "abc") for index in range(50)} == set("abc")


def test_a_range_is_two_numbers_so_a_die_is_not_mistaken_for_one():
    for call in (lambda: motion.random(1, 6), lambda: motion.random(1, high=6)):
        with pytest.raises(TypeError, match="takes an index and then a low and a high"):
            call()


def test_an_octave_adds_a_tremble_as_strong_as_the_falloff_says():
    def roughness(**options) -> float:
        wander = [motion.noise(time / 50, **options) for time in range(400)]
        return sum(abs(before - 2 * here + after) for before, here, after in zip(wander, wander[1:], wander[2:]))

    alone = roughness()
    assert roughness(num_octaves=4, falloff=0) == pytest.approx(alone)
    assert alone < roughness(num_octaves=4, falloff=0.3) < roughness(num_octaves=4, falloff=0.8)


def test_noise_wanders_without_a_jump_and_stays_in_its_range():
    for octaves in (1, 4):
        values = [motion.noise(step / 200, 10, 20, frequency=2, seed="shake", num_octaves=octaves)
                  for step in range(-4000, 4000)]
        assert 10 <= min(values) < 12.5 and 17.5 < max(values) <= 20
        assert max(abs(after - value) for value, after in zip(values, values[1:])) < 0.35
    assert motion.noise(1.3, seed=1) != motion.noise(1.3, seed=2)


def test_noise_at_a_place_is_smooth_every_way_and_stays_in_its_range():
    places = [(x / 7, y / 7) for x in range(-140, 140) for y in range(-70, 70)]
    values = [motion.noise(place, 10, 20, num_octaves=2) for place in places]
    assert 10 <= min(values) < 12.5 and 17.5 < max(values) <= 20
    for step in ((1e-4, 0, 0), (0, 1e-4, 0), (0, 0, 1e-4)):
        for place in ((-0.3, 1.99995, 4.2), (2.99995, -7.5, 0.99995)):
            moved = tuple(at + by for at, by in zip(place, step))
            assert motion.noise(moved) == pytest.approx(motion.noise(place), abs=1e-3)
    # The two coordinates are not one another's, and one alone is a place on the line.
    assert motion.noise((1.3, 2.6)) != motion.noise((2.6, 1.3))
    assert motion.noise((1.3,), num_octaves=3) == motion.noise(1.3, num_octaves=3)
    assert motion.noise((1.3, 2.6), frequency=2) == motion.noise((2.6, 5.2))
    with pytest.raises(ValueError, match="'time'"):
        motion.noise((1.0, math.nan))
    with pytest.raises(ValueError, match="'time' is a number or a tuple of coordinates"):
        motion.noise(())


def test_a_place_of_a_grid_draws_by_chance_as_an_index_does():
    draws = [motion.random((column, row), seed=4) for column in range(-40, 40) for row in range(-40, 40)]
    assert len(set(draws)) == 6400 and sum(draws) / 6400 == pytest.approx(0.5, abs=0.02)
    assert motion.random((3,)) == motion.random(3)
    assert motion.random_item((3, 4), "abc") == motion.random_item((3, 4), "abc")


def test_arrays_of_coordinates_answer_as_each_place_does():
    numpy = pytest.importorskip("numpy")
    across, down = numpy.linspace(-3, 3, 13), numpy.linspace(-2, 9, 7)[:, None]
    column, row = numpy.arange(-6, 7), numpy.arange(-3, 4)[:, None]
    with numpy.errstate(all="raise"):
        field = motion.noise((across, down, 0.7), 2, 5, frequency=3, num_octaves=3)
        cells = motion.random((column, row, -2), 1, 6, step=1)
    assert field.shape == cells.shape == (7, 13)
    for y in range(7):
        for x in range(13):
            place = float(across[x]), float(down[y, 0]), 0.7
            assert field[y, x] == pytest.approx(motion.noise(place, 2, 5, frequency=3, num_octaves=3))
            assert cells[y, x] == motion.random((int(column[x]), int(row[y, 0]), -2), 1, 6, step=1)


def test_an_array_of_times_answers_as_each_time_does():
    numpy = pytest.importorskip("numpy")
    times = numpy.linspace(-3, 3, 41)
    signals = [
        *(lambda time, wave=wave: wave(time, 2, 5, period=0.7, phase=0.1)
          for wave in (motion.sine, motion.square, motion.sawtooth, motion.triangle)),
        lambda time: motion.noise(time, 2, 5, frequency=3, seed="a", num_octaves=3),
        lambda time: motion.hold(time, frequency=3), lambda time: motion.step_index(time, frequency=3),
        lambda time: motion.decay(time, 0.4), lambda time: motion.smoothstep(-1, 2, time),
        lambda time: motion.smoothstep(2, -1, time), lambda time: motion.smoothstep(0, 0, time),
    ]
    with numpy.errstate(all="raise"):
        for signal in signals:
            assert signal(times).tolist() == pytest.approx([signal(float(time)) for time in times])
        whole = numpy.arange(-20, 20)
        assert motion.random(whole, 1, 6, step=1).tolist() == [motion.random(int(at), 1, 6, step=1) for at in whole]


def test_smoothstep_is_the_shader_function():
    assert [motion.smoothstep(2, 4, value) for value in (1, 2, 2.5, 3, 4, 9)] == [0, 0, 0.15625, 0.5, 1, 1]


def test_smoothstep_over_an_array_keeps_its_shape_and_its_kind_of_number():
    numpy = pytest.importorskip("numpy")
    field = numpy.array([[1, 2, 2.5], [3, 4, 9]], "float32")
    curve = motion.smoothstep(2, 4, field)
    assert curve.tolist() == [[0, 0, 0.15625], [0.5, 1, 1]] and curve.dtype == field.dtype
    assert field.tolist() == [[1, 2, 2.5], [3, 4, 9]]
    step = motion.smoothstep(3, 3, field)
    assert step.tolist() == [[0, 0, 0], [1, 1, 1]] and step.dtype == field.dtype


def test_smoothstep_over_an_array_of_whole_numbers_answers_as_each_does():
    numpy = pytest.importorskip("numpy")
    # The types of a picture's pixels and of sound do not hold every difference between two of them.
    for kind, edges in {"uint8": [(10, 20), (20, 10), (-5, 300), (7, 7)], "int8": [(-100, 100), (-300, 0)],
                        "uint16": [(100, 60000)], "int16": [(-20000, 20000), (20000, -20000)]}.items():
        most = numpy.iinfo(kind)
        values = numpy.array([most.min, 0, 5, 7, 15, 25, most.max], kind)
        for low, high in edges:
            assert motion.smoothstep(low, high, values).tolist() == pytest.approx(
                [motion.smoothstep(low, high, int(value)) for value in values]), (kind, low, high)
            assert [motion.smoothstep(low, high, value) for value in values] == pytest.approx(
                [motion.smoothstep(low, high, int(value)) for value in values]), (kind, low, high)


def test_octaves_never_weigh_nothing_together():
    for falloff in (-1, -0.5, math.nan, math.inf, 1e300):
        with pytest.raises(ValueError, match="'falloff' takes"):
            motion.noise(0.3, num_octaves=2, falloff=falloff)
    assert -1 <= motion.noise(0.3, num_octaves=motion.chance.OCTAVES, falloff=2.0**24) <= 1
    for octaves, refused in ((0, ValueError), (2.5, TypeError)):
        with pytest.raises(refused, match="'num_octaves'"):
            motion.noise(0.3, num_octaves=octaves)


def test_what_chance_cannot_draw_from_is_refused_by_name():
    numpy = pytest.importorskip("numpy")
    refused = {
        "'time' is a number or a tuple of coordinates": [
            lambda: motion.noise("0.5"), lambda: motion.noise([1, 2]), lambda: motion.noise((1, None))],
        "'time' takes a finite number": [lambda: motion.noise(math.nan), lambda: motion.noise((1, math.inf))],
        "'index' is a number or a tuple of coordinates": [
            lambda: motion.random("3"), lambda: motion.random([1, 2]), lambda: motion.random_item((1, None), "abc"),
            lambda: motion.random(())],
        "'index' takes a whole number, or a tuple of them": [
            lambda: motion.random(0.5), lambda: motion.random((1, 2.5)), lambda: motion.random_item(2.0, "abc"),
            lambda: motion.random(numpy.array([1.0, 1.5])), lambda: motion.random(numpy.array([1.0, math.nan]))],
        "'index' takes a finite number": [lambda: motion.random(math.nan)],
        "'index' of random_item is one": [lambda: motion.random_item(numpy.arange(3), "abc")],
        "'items'": [lambda: motion.random_item(1, "")],
        "'low' takes": [lambda: motion.random(1, math.nan, 2), lambda: motion.noise(1, "0")],
        "'high' takes": [lambda: motion.random(1, 0, math.inf), lambda: motion.noise(1, 0, None)],
        "'step'": [lambda: motion.random(1, 0, 1, step=0), lambda: motion.random(1, 0, 1, step="1")],
        "'frequency'": [lambda: motion.noise(1, frequency=math.nan), lambda: motion.noise(1, frequency=None)],
    }
    for message, calls in refused.items():
        for call in calls:
            with pytest.raises((TypeError, ValueError), match=message):
                call()
    # An array holds whole numbers whatever type it holds them in.
    assert motion.random(numpy.array([3.0, -4.0])).tolist() == [motion.random(3), motion.random(-4)]
