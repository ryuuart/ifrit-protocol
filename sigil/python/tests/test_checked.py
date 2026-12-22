"""What the kit's modules promise alike about what they are given."""

import inspect
import math
import types

import sigil
from sigil import Path, arrange, glyphs, motion, physics, route, shapes

NAN = math.nan
LINE = Path.line(0, 0, 100, 0)
BOXES = (0, 0, 40, 20), (100, 60, 40, 20)


def refusal(call) -> str:
    """What a call says as it refuses, or nothing when it does not."""
    try:
        call()
    except (TypeError, ValueError) as refused:
        return str(refused)
    return ""


def unnamed(calls) -> list[str]:
    """The calls that answered, or refused without naming the argument at fault."""
    return [f"{index}: {name}: {said}" for index, (name, call) in enumerate(calls)
            for said in [refusal(call)] if f"'{name}'" not in said]


def test_a_number_that_is_not_one_is_refused_by_the_name_it_was_given():
    assert unnamed([
        ("radius", lambda: shapes.circle(radius=NAN)), ("radius_y", lambda: shapes.ellipse(radius_y=NAN)),
        ("width", lambda: shapes.xywh(0, 0, NAN, 1)), ("top", lambda: shapes.rect(top=NAN, right=1, bottom=1, left=0)),
        ("distance", lambda: shapes.inset(9, 9, (1, NAN))), ("corner_radius", lambda: shapes.inset(9, 9, corner_radius=NAN)),
        ("corner_shape", lambda: shapes.inset(9, 9, corner_radius=2, corner_shape=NAN)),
        ("points", lambda: shapes.polygon([(0, 0), (1, NAN), (1, 1)])), ("tension", lambda: shapes.curve([], tension=NAN)),
        ("start", lambda: shapes.sector(start=NAN)), ("radius", lambda: shapes.star(radius=NAN)),
        ("amplitude", lambda: shapes.blob(amplitude=NAN)), ("width", lambda: shapes.arrow(width=NAN)),
        ("turns", lambda: shapes.spiral(NAN)), ("stop", lambda: shapes.ticks(3, stop=NAN)),
        ("radius", lambda: arrange.ring(0, 0, NAN, 3)), ("x", lambda: arrange.on_ring(NAN, 0, 1, 0)),
        ("column_gap", lambda: arrange.cells(0, 0, 9, 9, column_gap=NAN)),
        ("y", lambda: arrange.nearest(LINE, 0, NAN)), ("offset_distance", lambda: arrange.on_path(LINE, NAN)),
        ("source", lambda: route.wire((0, NAN, 1, 1), BOXES[1])), ("bend", lambda: route.wire(*BOXES, bend=NAN)),
        ("corner_radius", lambda: route.wire(*BOXES, corner_radius=NAN)), ("stops", lambda: route.through([(NAN, 0)])),
        ("time", lambda: motion.tween(NAN, 0, 1, 1)), ("damping", lambda: motion.spring(1, 0, 1, damping=NAN)),
        ("time", lambda: motion.envelope(NAN)), ("time", lambda: motion.noise(NAN)),
        ("step", lambda: motion.random(1, 0, 1, step=NAN)), ("time", lambda: glyphs.wave(0, NAN)),
        ("time", lambda: glyphs.enter(0, NAN)), ("time", lambda: glyphs.jitter(0, NAN)),
        ("time", lambda: glyphs.scramble("ab", NAN)), ("characters", lambda: glyphs.scramble("ab", 0, characters="")),
        ("strength", lambda: physics.attract(0, 0, NAN)), ("radius", lambda: physics.attract(0, 0, radius=NAN)),
        ("radius", lambda: physics.flock(radius=math.inf)), ("frequency", lambda: physics.wind(frequency=NAN)),
        ("amount", lambda: physics.drag(NAN)), ("y", lambda: physics.gravity(NAN)),
        ("x1", lambda: physics.rope(0, 0, NAN, 0, 3)), ("width", lambda: physics.cloth(0, 0, NAN, 1, columns=2, rows=2)),
        ("at", lambda: physics.Emitter(at=(0, (0, NAN)))), ("life", lambda: physics.Emitter(at=(0, 0), life=NAN)),
        ("speed", lambda: physics.Emitter(at=(0, 0), speed=(1, NAN))),
    ]) == []


def test_more_of_a_thing_than_can_be_meant_is_refused_and_not_begun():
    assert unnamed([
        ("count", lambda: arrange.along(LINE, 10**9)), ("count", lambda: shapes.ticks(10**9)),
        ("sides", lambda: shapes.regular_polygon(10**9)), ("rows", lambda: arrange.cells(0, 0, 9, 9, rows=10**9)),
        ("octaves", lambda: motion.noise(1, octaves=2000)),
        ("rate", lambda: physics.Emitter(at=(0, 0), rate=1e9)), ("count", lambda: physics.rope(0, 0, 1, 1, 10**9)),
    ]) == []
    assert "no more than" in refusal(lambda: arrange.along(LINE, spacing=1e-9))
    assert "no more than" in refusal(lambda: shapes.spiral(1e7))


def test_an_angle_is_radians_or_text_with_its_unit_wherever_one_is_taken():
    takes = {
        "start": [lambda angle: shapes.regular_polygon(5, start=angle), lambda angle: shapes.star(start=angle),
                  lambda angle: shapes.sector(start=angle), lambda angle: shapes.spiral(start=angle),
                  lambda angle: shapes.ticks(start=angle), lambda angle: arrange.ring(0, 0, 9, 4, start=angle)],
        "stop": [lambda angle: shapes.sector(stop=angle), lambda angle: shapes.ticks(stop=angle),
                 lambda angle: arrange.ring(0, 0, 9, 4, stop=angle)],
        "angle": [lambda angle: arrange.on_ring(0, 0, 9, angle), lambda angle: physics.Emitter(at=(0, 0), angle=angle),
                  lambda angle: physics.Emitter(at=(0, 0), angle=(0, angle))],
        "rotate": [lambda angle: glyphs.Move(rotate=angle)], "skew": [lambda angle: glyphs.Move(skew=(angle, 0))],
    }
    for name, calls in takes.items():
        for index, call in enumerate(calls):
            assert call("45deg") == call("0.125turn") == call(math.pi / 4) != call(0.5), (name, index)
            assert f"'{name}'" in refusal(lambda: call("45")), (name, index)


def test_a_seed_is_a_whole_number_or_a_word():
    for call in [lambda seed: shapes.blob(seed), lambda seed: motion.random(4, seed=seed),
                 lambda seed: physics.Emitter(at=(0, 0), seed=seed)]:
        assert call("leaf") == call("leaf") != call("stone") and call(3) == call(3)
        assert "'seed'" in refusal(lambda: call(0.5))


def test_no_parameter_is_named_by_one_letter_but_a_place():
    modules = [arrange, glyphs, motion, physics, route, shapes]
    assert [f"{module.__name__}.{name}({parameter})" for module in modules for name in module.__all__
            if inspect.isfunction(getattr(module, name))
            for parameter in inspect.signature(getattr(module, name)).parameters
            if len(parameter) == 1 and parameter not in "xyz"] == []


def test_the_package_says_what_each_of_its_modules_is_for():
    modules = {name for name in sigil.__all__ if isinstance(getattr(sigil, name), types.ModuleType)}
    assert {name for name in modules if f"``sigil.{name}``" not in sigil.__doc__} == set()
    assert "curves" in modules
