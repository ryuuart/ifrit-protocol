"""The functions a body has called in every frame: when each runs, what it is given, and what comes of what it changes."""

import math

import pytest

from sigil import Frame, Session, sketch, use_frame, use_time
from sigil.elements import box, text
from sigil.signals import computed, each, signal
from sigil.testing import mount

RED, BLACK = (255, 0, 0, 255), (0, 0, 0, 255)


SMALL = {"size": (120, 60), "fps": 10, "target": "cpu"}


def test_a_frame_function_is_called_before_the_first_picture_and_once_in_every_frame():
    told = []

    def page():
        @use_frame
        def tell(frame):
            told.append((round(frame.time, 6), round(frame.delta, 6)))
        told.append("body")
        return box()

    with mount(page, **SMALL) as mounted:
        mounted.advance(3)
        assert told == ["body", (0.0, 0.0), (0.1, 0.1), (0.2, 0.1), (0.3, 0.1)]


def test_what_a_frame_function_changes_is_in_that_very_picture():
    def page():
        square, level = box(width=10, height=10, background="#ff0000"), signal(0)
        follows = box(width=10, height=10, background="#ff0000", translate_x=level)

        @use_frame
        def move(frame):
            square.translate_x = 100 * frame.time
            level.set(100 * frame.time)
        return box(square, follows, background="#000000")

    with mount(page, **SMALL) as mounted:
        for moment in range(5):
            image = mounted.image()
            for row in (5, 15):
                assert image.pixel(10 * moment + 5, row) == RED
                assert moment == 0 or image.pixel(5, row) == BLACK
            mounted.advance()


def test_the_frame_says_the_time_the_size_the_pointer_and_the_keys():
    told = []

    def page():
        @use_frame
        def tell(frame):
            told.append(frame)
        return box()

    with mount(page, **SMALL) as mounted:
        mounted.pointer(30, 20, True)
        mounted.key("a", True)
        mounted.advance()
        first, second = told
        assert isinstance(first, Frame) and first.size == (120, 60) and first.size.width == 120
        assert not first.pointer.pressed and not first.keys.pressed("a")
        assert (second.pointer.x, second.pointer.y, second.pointer.inside, second.pointer.pressed) == (30, 20, True, True)
        assert second.keys.pressed("a") and second.keys.held == {"a"} and not second.keys.pressed("b")
        # A frame is what was so then, whatever comes after.
        mounted.key("a", False)
        mounted.advance()
        assert second.keys.pressed("a") and not told[2].keys.pressed("a")


def test_a_stepped_function_is_called_for_every_whole_step_with_the_time_of_the_step():
    told = []

    def page():
        @use_frame(time_step=0.04)
        def step(frame):
            told.append((round(frame.time, 6), frame.delta))
        return box()

    session = Session(sketch(page))
    session.frame(0.0)
    # Not at the beginning: no step has passed.
    assert told == []
    session.frame(0.1)
    assert told == [(0.04, 0.04), (0.08, 0.04)]
    # A frame at the time of the last has none again.
    session.frame(0.1)
    session.frame(0.2)
    assert [time for time, _ in told] == [0.04, 0.08, 0.12, 0.16, 0.2]


def test_steps_of_several_lengths_run_in_the_order_of_their_times_and_before_the_frame():
    told = []

    def page():
        @use_frame
        def shown(frame):
            told.append("frame")

        @use_frame(time_step=0.05)
        def slow(frame):
            told.append(("slow", round(frame.time, 6)))

        @use_frame(time_step=0.025)
        def quick(frame):
            told.append(("quick", round(frame.time, 6)))

        @use_frame
        def last(frame):
            told.append("last")
        return box()

    with mount(page, **SMALL) as mounted:
        assert told == ["frame", "last"]
        told.clear()
        mounted.advance()
        # At one time they are taken in the order they were given.
        assert told == [("quick", 0.025), ("slow", 0.05), ("quick", 0.05), ("quick", 0.075), ("slow", 0.1), ("quick", 0.1),
                        "frame", "last"]


def test_the_same_time_at_24_and_at_60_frames_a_second_finds_the_same_discs():
    def page():
        discs = [box(position="absolute", width=8, height=8, border_radius=4, background="#ff0000") for _ in range(5)]
        places = [[10.0 + 20 * number, 5.0 * number, 90.0 - 30 * number, 0.0] for number in range(5)]
        page.places = places

        @use_frame(time_step=1 / 240)
        def fall(frame):
            for place in places:
                place[3] += 200 * frame.delta
                for axis, room in ((0, 112), (1, 52)):
                    place[axis] += place[axis + 2] * frame.delta
                    if not 0 <= place[axis] <= room:
                        place[axis], place[axis + 2] = min(max(place[axis], 0), room), -0.9 * place[axis + 2]

        @use_frame
        def show(frame):
            for disc, (x, y, _, _) in zip(discs, places):
                disc.translate_x, disc.translate_y = x, y
        return box(discs, background="#000000")

    found = []
    for rate in (24, 60):
        with mount(page, **{**SMALL, "fps": rate}) as mounted:
            mounted.advance(seconds=2)
            found.append((mounted.time, page.places, bytes(mounted.image().rgba8())))
    assert found[0] == found[1] and found[0][0] == 2.0


def test_steps_of_two_lengths_are_taken_in_the_order_of_their_times_at_any_frame_rate():
    def page():
        page.state, page.steps = state, steps = {"place": 0.0, "speed": 1.0}, []

        @use_frame(time_step=1 / 240)
        def move(frame):
            state["place"] += state["speed"] * frame.delta
            steps.append(frame.time)

        @use_frame(time_step=0.5)
        def turn(frame):
            state["speed"] *= -1.5
            steps.append(frame.time)
        return box()

    found = []
    for rate in (10, 24, 30, 60):
        with mount(page, fps=rate) as mounted:
            mounted.advance(seconds=1.5)
        # The two that fall on one time are a rounding apart.
        assert all(before <= after + 1e-9 for before, after in zip(page.steps, page.steps[1:]))
        found.append((page.state, page.steps))
    assert all(each == found[0] for each in found)
    assert found[0][0]["place"] == pytest.approx(0.5 - 1.5 * 0.5 + 2.25 * 0.5)


def test_a_step_is_taken_no_more_than_a_little_before_its_time():
    told = []

    def page():
        use_frame(time_step=1)(lambda frame: told.append(frame.time))
        return box()

    with mount(page, fps=1) as mounted:
        for passed, taken in ((0.75, []), (0.24, []), (0.007, [1.0]), (0.006, [1.0])):
            mounted.advance(seconds=passed)
            assert told == taken


def test_uneven_frames_at_the_pace_of_a_step_have_one_each():
    told = []

    def page():
        use_frame(time_step=1 / 60)(lambda frame: told.append(frame.time))
        return box()

    with mount(page, fps=30) as mounted:
        for number, late in enumerate([0.1, -0.1, 0.2, -0.2, 0.15, -0.15] * 5, 1):
            mounted.advance(seconds=(number + late) / 60 - mounted.time)
            assert len(told) == number


def test_a_sketch_played_again_finds_what_it_found():
    def page():
        dot = box(width=6, height=6, background="#ff0000", transition="background 200ms")
        speed = [0.0]

        @use_frame(time_step=1 / 100)
        def push(frame):
            speed[0] += math.sin(frame.time * 7) * frame.delta

        @use_frame
        def show(frame):
            dot.translate_x = 50 + 40 * speed[0]
            dot.background = "#ff0000" if speed[0] > 0.1 else "#0000ff"
        return box(dot, background="#000000")

    def played():
        with mount(page, **SMALL) as mounted:
            return [(mounted.advance(), bytes(mounted.image().rgba8())) for _ in range(20)]

    assert played() == played()


def test_a_frame_function_changes_what_the_body_made_and_makes_nothing():
    def page():
        @use_frame
        def make(frame):
            box()
        return box()

    def nested():
        @use_frame
        def make(frame):
            use_frame(print)
        return box()

    for body, says in ((page, r"is called inside a function under @use_frame.*call it in the body.*"
                              r"circle.translate_x = 5; .*when\(condition, component\).*each\("),
                       (nested, "use_frame is called inside a function under @use_frame.*call it in the body")):
        with pytest.raises(RuntimeError, match=says), mount(body):
            pass


@pytest.mark.parametrize("place", ["computed", "outside"])
def test_use_frame_is_called_in_the_body_alone(place):
    def page():
        def watch():
            use_frame(lambda frame: None)
            return "watched"
        return box(text(computed(lambda: watch() and "")))

    with pytest.raises(RuntimeError, match=r"use_frame.* is called .*the body"):
        use_frame(print) if place == "outside" else mount(page).__enter__()


def test_what_cannot_be_called_with_a_frame_is_refused_with_what_to_write():
    def none():
        @use_frame
        def tick():
            pass
        return box()

    def zero():
        use_frame(time_step=0)(lambda frame: None)
        return box()

    def called():
        use_frame()
        return box()

    for body, said in ((none, r"write def tick\(frame\)"), (zero, "more than zero seconds"),
                       (called, r"write @use_frame, or @use_frame\(time_step=1 / 240\)")):
        with pytest.raises((TypeError, ValueError), match=said), mount(body):
            pass


def test_a_step_that_raises_is_not_taken_again():
    told = []

    def page():
        @use_frame(time_step=0.05)
        def step(frame):
            told.append(round(frame.time, 6))
            if len(told) == 1:
                raise ValueError("once")
        return box()

    with mount(page, **SMALL) as mounted:
        with pytest.raises(ValueError, match="once"):
            mounted.advance()
        mounted.advance(seconds=0.01)
        assert told == [0.05, 0.1]


def test_a_frame_function_is_called_no_more_once_the_sketch_has_ended():
    told = []

    def page():
        @use_frame
        def tell(frame):
            told.append(1)
        return box(rotate=use_time())

    session = Session(sketch(page))
    session.frame(0.0)
    owner = session.instance.owner
    assert len(owner.frames) == 1
    session.finish()
    assert told == [1] and owner.frames == []
