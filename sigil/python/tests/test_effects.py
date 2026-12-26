"""What a component does once a value is another, and once as it is mounted: when that runs in a frame, and what it may do there."""

import contextlib
import re
from functools import partial

import numpy
import pytest

from sigil import effect, on_cleanup, on_mount, sketch, use_bounds, use_frame
from sigil.elements import box, canvas, column, text
from sigil.live import Live
from sigil.signals import computed, each, signal, when
from sigil.testing import mount
from sigil.world import camera, cuboid, scene

from test_saving import NOTED, Saved

SMALL = {"size": (200, 100), "fps": 10, "target": "cpu"}
LEAVING = dict(transition="opacity 1s linear", ending_style={"opacity": 0})


def showing(body):
    """Mounts a page of one component on black."""
    return mount(lambda: column(body(), background="#000000", color="white"), **SMALL)


# -- once a change --------------------------------------------------------------------------


def test_two_writes_in_one_frame_act_once_with_the_new_value_and_the_one_before():
    level, acted = signal(1), []

    def body():
        effect(level, lambda now, before: acted.append((now, before)))
        return box()

    with showing(body) as page:
        assert acted == [(1, None)]
        level.set(2)
        level.set(3)
        assert len(acted) == 1
        page.advance(3)
        assert acted == [(1, None), (3, 1)]


def test_what_it_opened_is_closed_before_it_opens_the_next_and_as_its_component_ends():
    address, log = signal("one"), []

    def body():
        @effect(address)
        def listen(now):
            log.append(f"open {now}")
            return lambda: log.append(f"close {now}")

        return box()

    with showing(body) as page:
        address.set("two")
        page.advance(5)
        assert log == ["open one", "close one", "open two"]
    assert log == ["open one", "close one", "open two", "close two"]


def test_a_value_that_is_as_it_was_does_not_act():
    level, items, acted = signal(1), signal([1]), []

    def body():
        effect(level, lambda now: acted.append(("level", now)))
        effect(computed(lambda: level() > 5), lambda now: acted.append(("loud", now)))
        effect(items, lambda now: acted.append(("items", now)))
        return box()

    with showing(body) as page:
        assert acted == [("level", 1), ("loud", False), ("items", [1])]
        acted.clear()
        # Written and written back, in one frame, and another list that is equal, which is another all the same.
        level.set(2)
        level.set(1)
        items.set([1])
        page.advance()
        assert acted == [("items", [1])]
        level.set(3)
        page.advance()
        assert acted == [("items", [1]), ("level", 3)]


def test_what_its_source_says_is_a_change_is_one():
    samples, acted = signal(numpy.zeros(2), equals=False), []
    near = signal(0.0, equals=lambda before, new: abs(before - new) < 1)

    def body():
        effect(samples, lambda now: acted.append(now.sum()))
        effect(near, lambda now: acted.append(now))
        return box()

    with showing(body) as page:
        acted.clear()
        samples().fill(1)
        samples.set(samples())
        near.set(5.0)
        near.set(0.5)
        page.advance()
        assert acted == [2.0]


def test_what_it_reads_is_not_followed_but_for_its_source():
    source, beside, acted = signal(1), signal(1), []

    def body():
        effect(source, lambda now: acted.append((now, beside())))
        return box()

    with showing(body) as page:
        beside.set(2)
        page.advance(2)
        assert acted == [(1, 1)]
        source.set(2)
        page.advance()
        assert acted == [(1, 1), (2, 2)]


def test_the_first_action_can_be_put_off_until_the_source_is_another():
    level, acted = signal(1), []

    def body():
        @effect(level, defer=True)
        def act(now, before):
            acted.append((now, before))

        return box()

    with showing(body) as page:
        page.advance(3)
        assert acted == []
        level.set(2)
        page.advance(3)
        assert acted == [(2, 1)]


def test_it_is_given_as_much_as_it_asks_for():
    level, acted = signal(1), []

    def body():
        for name in ("one", "two"):
            effect(level, lambda name=name: acted.append(name))
        effect(level, acted.append)
        effect(level, lambda *given: acted.append(given))
        # What has a default keeps it, as in a loop, by whatever name.
        effect(level, lambda now, before="kept": acted.append((now, before)))
        return box()

    with showing(body):
        assert acted == ["one", "two", 1, (1, None), (1, "kept")]


# -- when in a frame ------------------------------------------------------------------------


def test_what_it_writes_is_in_that_very_picture():
    def page_of(began):
        level, double = signal(began), signal(0)

        def body():
            wide = box(height=10, background="white", transition="width 1s")
            # In the other order than they lead to one another.
            effect(double, lambda now: setattr(wide, "width", now))
            effect(level, lambda now: double.set(2 * now))
            return box(wide, text(double), when(computed(lambda: double() > 20), lambda: text("much")))

        return level, body

    level, body = page_of(5)
    with showing(body) as page:
        # The first picture is as of one that began with what the effects write, and nothing in it takes time to be so.
        assert page.find("10").bounds and page.find_all("much") == []
        with showing(lambda: box(box(width=10, height=10, background="white"), text(10))) as began:
            assert page.image() == began.image()
        level.set(20)
        page.advance()
        assert page.find("40") and page.find("much")
        page.advance(seconds=1)
        with showing(page_of(20)[1]) as began:
            assert page.image() == began.image()


def test_it_is_called_after_rows_the_layout_and_use_bounds_and_before_the_drawings():
    ran, names = [], signal(["a"])

    def body():
        holder = box(each(names, lambda name: box(height=10)), flex_direction="column", width=50, flex_shrink=0)
        at = use_bounds(holder)
        follows = box(height=computed(lambda: at().height), flex_shrink=0)

        @use_frame
        def grow(frame):
            if frame.time > 0.05:
                names.set(["a", "b", "c"])
                ran.append(("frame", follows.bounds.height))

        effect(names, lambda now: ran.append(("effect", holder.bounds.height, follows.bounds.height, at().height)))
        return box(holder, follows, canvas(lambda pen: ran.append(("drawing", at().height)), width=5, height=5))

    with showing(body) as page:
        ran.clear()
        page.advance()
        assert ran == [("frame", 10), ("effect", 30, 30, 30), ("drawing", 30)]


def test_a_thing_it_asks_after_is_where_this_picture_has_it():
    asked, turn = [], signal(0)

    def body():
        dot = box(width=10, height=10, key="dot", transition="left 1s linear", position="absolute", left=0)

        @use_frame
        def move(frame):
            if frame.time > 0.05:
                dot.left = 100
            turn.set(turn() + 1)

        effect(turn, lambda: asked.append(dot.bounds.x))
        return box(dot)

    with showing(body) as page:
        for _ in range(8):
            page.advance()
            assert asked[-1] == pytest.approx(page.find(key="dot").bounds.x)
        assert asked[-1] > 50


def test_where_a_thing_is_seen_is_a_source_and_acts_once_that_has_come_to_rest():
    width, acted = signal(10), []

    def body():
        card = box(width=width, height=10)
        at = use_bounds(card)
        beside = box(width=computed(lambda: at().width / 2), height=10)
        effect(use_bounds(beside), lambda now: acted.append(now.width))
        return box(card, beside)

    with showing(body) as page:
        assert acted == [5]
        width.set(30)
        page.advance(3)
        assert acted == [5, 15]


def test_several_act_in_the_order_they_were_given_and_one_whose_source_is_written_before_its_turn_once():
    first, second, acted = signal(0), signal(0), []

    def body():
        effect(first, lambda now: (acted.append(("first", now)), second.set(10 + now)))
        effect(second, lambda now: acted.append(("second", now)))
        return box()

    with showing(body) as page:
        assert acted == [("first", 0), ("second", 10)]
        acted.clear()
        second.set(1)
        first.set(1)
        page.advance()
        assert acted == [("first", 1), ("second", 11)]


def test_two_that_write_each_other_are_left_at_the_bound_and_warned_of_once():
    one, other, acted = signal(0), signal(0), []

    def body():
        effect(one, lambda now: (acted.append(now), other.set(now + 1)))
        effect(other, lambda now: one.set(now + 1))
        return box(text(one))

    with pytest.warns(UserWarning, match="were left at that after 100 rounds"), showing(body) as page:
        assert 40 <= len(acted) <= 100
        before = len(acted)
        page.advance(3)
        assert len(acted) > before
        [warned] = page.warnings
        assert warned.filename == __file__ and len(re.findall(r"on line \d+", str(warned.message))) == 2


@pytest.mark.parametrize("gives, called", [
    (lambda levels, name, count: effect(levels[name], partial(pass_on, levels, name)), "effect(Signal("),
    (lambda levels, name, count: on_mount(partial(count.set, name + 1)), "on_mount(set) on line"),
])
def test_what_goes_on_in_many_rows_from_one_line_is_named_by_that_line_once(gives, called):
    levels, count = [signal(0) for _ in range(3)], signal(0)

    def named(name):
        gives(levels, name, count)
        return box()

    # Three rows whose effects write one another, or a row that has the next one come.
    with pytest.warns(UserWarning, match="was left at that after 100 rounds"), showing(
            lambda: box(each(computed(lambda: range(max(3, count() + 1))), named))) as page:
        said = str(page.warnings[0].message)
        assert said.startswith(called) and len(re.findall(r"on line \d+", said)) == 1 and "functools" not in said


def pass_on(levels, name, now):
    """Has the next of three act, the last the first one."""
    levels[(name + 1) % 3].set(now + 1)


def test_nothing_is_laid_out_for_an_effect_where_nothing_changed():
    def body():
        effect(signal(1), lambda now: None)
        return box(width=10, height=10)

    with showing(body) as page:
        before = page.counts
        assert page.advance(10) == 0
        assert (page.counts - before).arranged == 0


# -- whose it is ----------------------------------------------------------------------------


def test_one_of_a_row_ends_with_its_row_and_rests_while_that_is_on_its_way_out():
    names, level, log = signal(["a", "b"]), signal(0), []

    def named(name):
        @effect(level)
        def act(now):
            log.append(f"{name} {now}")
            return lambda: log.append(f"{name} ends {now}")

        return box(key=name, width=10, height=10, **LEAVING)

    with showing(lambda: box(each(names, named))) as page:
        page.advance()
        assert log == ["a 0", "b 0"]
        log.clear()
        names.set(["b"])
        level.set(1)
        page.advance()
        assert log == ["b ends 0", "b 1"] and page.leaving()
        # One that is back acts for what is another since, and once.
        level.set(2)
        names.set(["b", "a"])
        page.advance()
        assert log[2:] == ["a ends 0", "a 2", "b ends 1", "b 2"] or log[2:] == ["b ends 1", "b 2", "a ends 0", "a 2"]
        log.clear()
        names.set(["b"])
        page.advance(3)
        assert log == []
        page.advance(seconds=1)
        assert log == ["a ends 2"]
        level.set(3)
        page.advance()
        assert log == ["a ends 2", "b ends 2", "b 3"]


def test_cleanups_of_a_component_and_of_its_effects_are_called_the_last_given_first():
    log = []

    def body():
        on_cleanup(lambda: log.append("file"))
        effect(signal(1), lambda: lambda: log.append("effect"))
        on_mount(lambda: lambda: log.append("mount"))
        on_cleanup(lambda: log.append("last"))
        return box()

    with showing(body):
        assert log == []
    assert log == ["last", "mount", "effect", "file"]


# -- once, as it is mounted -----------------------------------------------------------------


def test_on_mount_is_called_once_in_a_hundred_frames_and_what_it_assigns_is_in_the_first_picture():
    ran, time = [], signal(0.0)

    def body(fits):
        words = text("Sigil", font_size=20)
        bar = box(height=4, background="white", transition="width 1s")

        @on_mount
        def fit():
            ran.append(words.bounds.width)
            bar.width = words.bounds.width

        if not fits:
            bar.width = 0
        use_frame(lambda frame: time.set(frame.time))
        return column(words, bar, text(time, font_size=1), align_items="flex-start")

    with showing(lambda: body(True)) as page:
        assert len(ran) == 1 and ran[0] > 10
        bar = page.children(page.children(page.children()[0])[0])[1]
        assert bar.bounds.width == ran[0] == bar.computed_style.width
        page.advance(100)
        assert len(ran) == 1


def test_on_mount_of_a_row_measures_it_in_its_first_picture_and_is_not_called_again_where_it_is_back_while_leaving():
    names, ran = signal(["a"]), []

    def named(name):
        shown = text(name * 5, **LEAVING)
        on_mount(lambda: ran.append((name, shown.bounds.y > 0, shown.bounds.width > 0)))
        return shown

    with showing(lambda: column(box(height=10), each(names, named))) as page:
        assert ran == [("a", True, True)]
        names.set(["b", "a"])
        page.advance(3)
        assert ran == [("a", True, True), ("b", True, True)]
        names.set(["a"])
        page.advance(3)
        assert page.leaving()
        names.set(["a", "b"])
        page.advance(3)
        assert len(ran) == 2
        # One that had gone is another row.
        names.set(["a"])
        page.advance(seconds=2)
        names.set(["a", "b"])
        page.advance()
        assert [name for name, *_ in ran] == ["a", "b", "b"]


def test_what_a_body_refuses_to_be_asked_names_on_mount_and_a_thing_that_stands_nowhere_is_refused_there_too():
    def asks():
        card = box()
        return box(card, width=card.bounds.width)

    with pytest.raises(ValueError, match="under @use_frame, or once in one given to on_mount"), mount(asks):
        pass

    def shut():
        card = box()
        on_mount(lambda: card.bounds)
        return box(when(signal(False), lambda: card))

    with pytest.raises(ValueError, match="stands nowhere on the frame"), mount(shut):
        pass


def test_on_mount_measures_a_body_of_a_scene_and_an_effect_moves_another_in_that_picture(needs_device):
    seen, turned = [], signal(0)

    def body():
        ball, mark = cuboid(1, 1, 1, position=(2, 0, 0)), cuboid(1, 1, 1)

        @on_mount
        def stand():
            seen.append(ball.bounds.center[0])
            mark.position.x = ball.bounds.center[0] + 1

        @effect(turned, defer=True)
        def follow(now):
            mark.position.x = now

        return scene(ball, mark, camera((0, 0, 5)), key="stage")

    with mount(body, size=(60, 60), fps=10, pixel_ratio=0.5) as page:
        assert seen == [2] and page.find_all(selector="cuboid")[1].position.x == 3
        turned.set(1)
        page.advance()
        assert page.find_all(selector="cuboid")[1].bounds.center[0] == 1


# -- what goes wrong ------------------------------------------------------------------------


def test_one_that_raises_keeps_no_other_from_acting_and_the_next_frame_goes_on():
    level, acted = signal(0), []

    def body():
        @effect(level)
        def bad(now):
            if now == 1:
                raise LookupError("no such line")

        effect(level, acted.append)
        return box(text(level))

    with showing(body) as page:
        level.set(1)
        with pytest.raises(LookupError, match="no such line") as raised:
            page.advance()
        assert acted == [0, 1]
        assert any("raised by effect(Signal(" in note and "bad), which is given here" in note for note in raised.value.__notes__)
        page.advance()
        assert page.find("1") and acted == [0, 1]


def test_a_cleanup_that_raises_is_told_and_keeps_the_next_action_from_nothing():
    level, acted = signal(0), []

    def body():
        def end():
            raise OSError("closed already")

        effect(level, lambda now: (acted.append(now), end if now == 0 else None)[1])
        return box()

    with showing(body) as page:
        level.set(1)
        with pytest.raises(OSError, match="closed already"):
            page.advance()
        assert acted == [0, 1]
        page.advance()


def test_a_source_that_raises_is_told_once_and_acts_once_it_answers_again():
    level, acted = signal(1), []

    def body():
        effect(computed(lambda: 10 // level()), acted.append)
        return box()

    with showing(body) as page:
        level.set(0)
        with pytest.raises(ZeroDivisionError) as raised:
            page.advance()
        assert any("raised by what effect(" in note for note in raised.value.__notes__)
        page.advance(3)
        level.set(5)
        page.advance()
        assert acted == [10, 2]


@pytest.mark.parametrize("call, said", [
    (lambda: effect(3, print), "effect() follows a signal or a computed, not 3"),
    (lambda: effect(lambda: 3, print), ": to have what a function answers followed wrap it, as in effect(computed(lambda: level() > 0.8), act)"),
    (lambda: effect(print), "so the signal comes first, as in @effect(level) over the function that acts or effect(level, act); to have"),
    (lambda: effect((signal(1), signal(2)), print), "take one computed of them, as in effect(computed(lambda: (address(), port())), act)"),
    (lambda: effect([signal(1)], print), "take one computed of them"),
    (lambda: effect((), print), "write effect(level, act) for a signal named level"),
    (lambda: effect(signal(1), 3), "effect() takes a function that is given the new value and the one before, not 3"),
    (lambda: effect(signal(1), lambda one, two, three: None), "and asks for more: give what is missing where it is written, as in lambda now: act("),
    (lambda: on_mount(3), "on_mount() takes a function that is given nothing, not 3"),
    (lambda: on_mount(lambda now: None), "by on_mount(), and asks for more: give what is missing where it is written, as in lambda: act(name)"),
    (lambda: on_mount(signal(1)), "on_mount() takes a function that is given nothing"),
])
def test_what_is_no_source_or_no_function_is_refused_where_it_is_given(call, said):
    with pytest.raises(TypeError, match=re.escape(said)), mount(lambda: (call(), box())[1]):
        pass


def test_a_function_that_would_never_run_is_refused():
    async def listen(now):
        pass

    with pytest.raises(TypeError, match="which is an async def"), mount(lambda: (effect(signal(1), listen), box())[1]):
        pass
    with pytest.raises(TypeError, match=r"answers what listen\(\) made"), mount(
            lambda: (effect(signal(1), lambda now: listen(now)), box())[1]):
        pass


def test_what_it_may_not_do_says_what_to_write():
    def made(function):
        return lambda: (effect(signal(1), function), box())[1]

    for function, said in (
            (lambda: on_cleanup(print), "whose cleanup is what it answers: write return file.close"),
            (lambda: box() and None, "inside a function given to effect or on_mount"),
            (lambda: effect(signal(2), print), r"effect\(\) is called inside a function given to effect or on_mount.*call it in the body"),
            (lambda: open(__file__, encoding="utf-8"), "answers <_io.TextIOWrapper .*, which nothing would close: answer the function that does, as in return file.close")):
        with pytest.raises((RuntimeError, TypeError), match=said), mount(made(function)):
            pass


def test_each_is_for_the_body_of_a_function_and_a_class_is_told_what_to_write():
    with pytest.raises(RuntimeError, match=r"compares the value with that of before in update\(self\)"):
        effect(signal(1), print)
    with pytest.raises(RuntimeError, match=r"asks self.context.tree in update\(self\)"):
        on_mount(print)


# -- over a save ----------------------------------------------------------------------------


KEPT = """
    from sigil import effect, on_mount

    @sketch(size=(20, 20), fps=10)
    def page():
        count = signal(1)

        @use_frame
        def go(frame):
            count.set(count() + (frame.time > 0.25))

        @effect(count)
        def act(now, before):
            note(("one", now, before))

        on_mount(lambda: note("mounted"))
        return box(text(count))
"""


def test_a_save_of_its_function_alone_goes_on_with_it_and_one_that_runs_the_body_acts_again(tmp_path):
    NOTED.clear()
    saved = Saved(tmp_path, KEPT)
    assert saved.log == [("one", 1, None), "mounted"]
    saved.step(2)
    saved.save(('note(("one"', 'note(("two"'))
    assert saved.log == []
    assert saved.step().log == [("two", 2, 1)]
    # The value goes over, and the new body mounts anew.
    saved.save(("box(text(count))", "box(text(count), width=5)"))
    assert saved.step().log == [("two", 3, None), "mounted"] 
