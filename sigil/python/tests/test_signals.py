"""Signals and computeds: who is told of a change, how often a function runs, and what is let go."""

from __future__ import annotations

import copy
import gc
import operator
import random
import re
import sys
import threading
import traceback
import tracemalloc
import warnings
import weakref
from collections import deque
from functools import partial

import pytest

from sigil import Graphics, color, compositor, elements, fills, kit, motion, plot, signals, world
from sigil.signals import Readable, Watcher, computed, signal, untrack
from sigil.testing import mount


class Counted:
    """A function that counts its runs."""

    def __init__(self, function):
        self.function = function
        self.runs = 0

    def __call__(self):
        self.runs += 1
        return self.function()


class Unruly:
    """A value whose ``==`` does what it is given to do."""

    def __init__(self, compare):
        self.compare = compare

    def __eq__(self, other):
        return self.compare()

    __hash__ = object.__hash__


def fail(error):
    raise error


class Refusing:
    """A value that cannot be written out."""

    def __repr__(self):
        raise ValueError("no words")


class Number:
    """A number as an array library compares it: to a boolean of its own, which has a shape."""

    def __init__(self, value, shape=()):
        self.value = value
        self.shape = shape

    def __eq__(self, other):
        return Number(self.value == other.value, self.shape)

    def __hash__(self):
        return hash(self.value)

    def item(self):
        return self.value


class Writing:
    """A value that writes a signal when it is let go."""

    def __init__(self, count):
        self.count = count

    def __del__(self):
        self.count.set(self.count.peek() + 1)


def chain_from(level, length):
    """Computeds of which each is one more than the one before, the first than ``level``."""
    links = [level]
    for _ in range(length):
        links.append(computed(lambda before=links[-1]: before() + 1))
    return links


# The public surface


def test_the_public_names_are_the_two_kinds_what_they_share_what_makes_them_and_what_follows_them():
    assert signals.__all__ == ["Computed", "ReadOnceWarning", "Readable", "Signal", "Watcher", "access", "computed", "each",
                               "error_boundary", "signal", "untrack", "when"]
    assert isinstance(signal(1), signals.Signal)
    assert isinstance(computed(lambda: 1), signals.Computed)


def test_a_signal_and_a_computed_are_readable_and_a_function_is_not():
    assert isinstance(signal(1), Readable)
    assert isinstance(computed(lambda: 1), Readable)
    assert not isinstance(lambda: 1, Readable)


def test_a_readable_of_its_own_is_not_made_and_says_what_is():
    with pytest.raises(TypeError, match=r"write signal\(value\) or computed\(function\)"):
        Readable()


@pytest.mark.parametrize("made, named", [(signal(0), "a signal"), (computed(lambda: 0), "a computed")])
@pytest.mark.parametrize("tested", [
    bool,
    lambda level: not level,
    lambda level: level and 1,
    lambda level: 1 if level else 0,
])
def test_the_truth_of_a_signal_or_a_computed_is_refused_and_says_to_call_it(made, named, tested):
    with pytest.raises(TypeError, match=rf"^{named} is neither true nor false itself: call it .*level\(\)"):
        tested(made)


@pytest.mark.parametrize("made", [signal(3), computed(lambda: 3)])
@pytest.mark.parametrize("written", [
    lambda count: f"{count} pressed",
    lambda count: f"{count:.1f}",
    lambda count: "{} pressed".format(count),
    lambda count: format(count),
])
def test_a_signal_or_a_computed_in_a_format_string_is_refused_and_says_what_to_write(made, written):
    with pytest.raises(TypeError, match=r'text\(count, " pressed"\) .* count\(\) is') as raised:
        written(made)
    assert raised.traceback[-2].frame.code.raw is written.__code__


def test_a_signal_is_still_shown_for_looking_at_it(capsys):
    count = signal(3)
    print(count)
    assert (capsys.readouterr().out, f"{count!r}", str(count), "%s" % count) == ("Signal(3)\n", *["Signal(3)"] * 3)


def test_changing_a_signal_or_a_computed_in_place_as_a_number_is_refused_and_says_what_to_write():
    level = signal(2)
    with pytest.raises(TypeError, match=r"follows Signal\(2\), or is that itself: write to the signal, as in level\.set\("):
        level += 1
    with pytest.raises(TypeError, match=r"follows Signal\(2\)"):
        level /= 2
    doubled = computed(lambda: level() * 2)
    with pytest.raises(TypeError, match=r"follows Computed\(.*: write to what its function reads"):
        doubled *= 2


def test_a_signal_and_a_computed_are_equal_to_themselves_alone_and_are_keys():
    for make in (lambda: signal(1), lambda: computed(lambda: 1)):
        one, other = make(), make()
        assert one == one and one != other
        assert {one: "one", other: "other"}[one] == "one"
        assert one in [other, one] and one not in (other,)


# Signals


def test_a_signal_answers_the_value_last_written():
    level = signal(1)
    assert level() == level.peek() == 1
    level.set(2)
    assert level() == level.peek() == 2


def test_a_write_reaches_only_those_that_read_the_signal():
    read, unread = signal(1), signal(1)
    function = Counted(lambda: read() * 10)
    total = computed(function)
    told = []
    watcher = Watcher(total, lambda: told.append("told"))
    assert watcher.read() == 10
    unread.set(2)
    assert (told, total(), function.runs) == ([], 10, 1)
    read.set(2)
    assert (told, total(), function.runs) == (["told"], 20, 2)


@pytest.mark.parametrize("value, equal", [
    (1.5, 1.5),
    ("a", "a"),
    (None, None),
    ((1, "a", (2.5, None)), (1, "a", (2.5, None))),
    (Unruly(lambda: True), object()),
    (Number(1.5), Number(1.5)),
])
def test_writing_an_equal_value_tells_nobody_and_keeps_the_value(value, equal):
    level = signal(value)
    function = Counted(level)
    total = computed(function)
    total()
    level.set(equal)
    assert total() is value
    assert function.runs == 1


class Ball:
    """What can be altered, and is equal to another at the same place."""

    def __init__(self, x):
        self.x = x

    def __eq__(self, other):
        return isinstance(other, Ball) and self.x == other.x


@pytest.mark.parametrize("make", [
    lambda: [1, 2], lambda: {"a": 1}, lambda: {1, 2}, lambda: bytearray(b"a"), lambda: Ball(1), lambda: ([1], 2),
    lambda: (Ball(1),),
])
def test_another_of_what_can_be_altered_is_taken_though_it_is_equal_and_the_same_one_is_no_change(make):
    held = signal(make())
    function = Counted(held)
    read = computed(lambda: function() and None)
    read()
    held.set(held())
    read()
    assert function.runs == 1
    other = make()
    held.set(other)
    read()
    assert held() is other and function.runs == 2


def test_a_list_in_which_an_item_was_altered_is_written_again_as_another_list():
    one = Ball(1)
    balls = signal([one])
    furthest = computed(lambda: max(ball.x for ball in balls()))
    assert furthest() == 1
    one.x = 10
    balls.set([*balls()])
    assert furthest() == 10


def test_a_signal_that_is_told_no_value_is_equal_has_every_write_be_a_change():
    samples = signal([1, 2], equals=False)
    total = computed(lambda: sum(samples()))
    assert total() == 3
    samples()[0] = 5
    samples.set(samples())
    assert total() == 7
    # Also one that has another length now, which is what it is for.
    samples().append(1)
    samples.set(samples())
    assert total() == 8
    count, runs = signal(1, equals=False), []
    read = computed(lambda: runs.append(count()))
    read()
    count.set(1)
    read()
    assert runs == [1, 1]


def test_a_signal_asks_the_function_it_is_given_with_the_value_before_and_the_new_one():
    asked = []
    level = signal(1.0, equals=lambda before, new: asked.append((before, new)) or abs(before - new) < 0.5)
    # The first value is compared to none.
    assert asked == []
    level.set(1.2)
    assert level() == 1.0
    level.set(1.6)
    level.set(1.7)
    assert level() == 1.6 and asked == [(1.0, 1.2), (1.0, 1.6), (1.6, 1.7)]


def test_a_comparison_that_raises_or_cannot_be_told_has_said_that_the_value_changed():
    for equals in (lambda before, new: fail(ValueError("no")), lambda before, new: Refusing().missing):
        level = signal(1, equals=equals)
        with pytest.warns(UserWarning, match="equals= raised"):
            level.set(1)
        read = Counted(level)
        total = computed(read, equals=equals)
        after = Counted(total)
        last = computed(after)
        last()
        level.set(1)
        last()
        assert (read.runs, after.runs) == (2, 2)


def test_a_computed_that_is_told_its_value_is_the_same_disturbs_nobody_and_keeps_the_one_it_had():
    level = signal(10)
    height = Counted(lambda: [level()])

    @computed(equals=lambda before, new: abs(before[0] - new[0]) < 5)
    def near():
        return height()

    shown = Counted(near)
    shows = computed(shown)
    first = shows()
    level.set(12)
    assert shows() is first and (height.runs, shown.runs) == (2, 1)
    level.set(20)
    assert shows() == [20] and (height.runs, shown.runs) == (3, 2)


def test_a_computed_that_is_told_no_value_is_equal_has_its_readers_run_after_every_run():
    level = signal(1)
    sign = computed(lambda: level() > 0, equals=False)
    shown = Counted(sign)
    shows = computed(shown)
    shows()
    level.set(2)
    shows()
    assert shown.runs == 2


def test_a_comparison_follows_nothing_it_reads_and_writes_nothing():
    nearness, level, written = signal(5), signal(10), signal(0)

    def equals(before, new):
        return abs(before - new) < nearness()

    function = Counted(level)
    near = computed(function, equals=equals)
    near()
    level.set(12)
    assert near() == 10
    nearness.set(1)
    assert near() == 10 and function.runs == 2
    # Refused, and so a change.
    count = signal(1, equals=lambda before, new: written.set(9) or True)
    with pytest.warns(UserWarning, match="equals= raised RuntimeError"):
        count.set(2)
    assert (count(), written()) == (2, 0)


@pytest.mark.parametrize("equals", [True, "==", lambda: True, lambda value: True])
def test_what_cannot_compare_two_values_is_refused_where_it_is_given(equals):
    for make in (lambda: signal(1, equals=equals), lambda: computed(lambda: 1, equals=equals), lambda: computed(equals=equals)(int)):
        with pytest.raises(TypeError, match="equals= takes a function of the value before and the new one"):
            make()


def test_writing_the_same_object_tells_nobody_whatever_its_equality_says():
    value = float("nan")
    level = signal(value)
    function = Counted(level)
    total = computed(function)
    total()
    level.set(value)
    total()
    assert function.runs == 1


@pytest.mark.parametrize("compare", [
    lambda: False,
    lambda: 1,
    lambda: [True, True],
    lambda: NotImplemented,
    lambda: Number(False),
    lambda: Number(True, shape=(1,)),
    lambda: fail(ValueError("ambiguous")),
    lambda: fail(LookupError("ambiguous")),
])
def test_an_equality_that_does_not_answer_true_itself_counts_as_a_change(compare):
    level = signal(Unruly(compare))
    function = Counted(level)
    total = computed(function)
    total()
    written = Unruly(compare)
    level.set(written)
    assert total() is written
    assert function.runs == 2


def test_a_peek_at_a_signal_or_a_computed_is_no_dependency():
    level, other = signal(1), signal(10)
    doubled = computed(lambda: other() * 2)
    total = computed(lambda: level() + other.peek() + doubled.peek())
    assert total() == 31
    other.set(20)
    assert total() == 31
    assert doubled.peek() == 40
    level.set(2)
    assert total() == 62


@pytest.mark.parametrize("duplicate", [copy.copy, copy.deepcopy])
def test_a_copy_of_a_signal_or_a_computed_is_the_one_copied(duplicate):
    level = signal(1)
    doubled = computed(lambda: level() * 2)
    doubled()
    copied = duplicate({"level": level, "doubled": doubled}["doubled"])
    assert copied is doubled and duplicate(level) is level
    del copied
    gc.collect()
    level.set(5)
    assert doubled() == 10


# Computeds


def test_a_computed_runs_at_the_first_read_and_again_only_at_a_read_after_a_change():
    level = signal(1)
    function = Counted(lambda: level() + 1)
    total = computed(function)
    assert function.runs == 0
    assert [total(), total(), total.peek()] == [2, 2, 2]
    assert function.runs == 1
    level.set(2)
    level.set(3)
    assert function.runs == 1
    assert total() == 4
    assert function.runs == 2


def test_a_computed_serves_as_a_decorator():
    level = signal(3)

    @computed
    def tripled():
        return level() * 3

    assert tripled() == 9


def test_a_computed_refuses_what_is_no_function():
    with pytest.raises(TypeError, match="function of no arguments"):
        computed(3)


def test_a_branch_not_taken_is_no_dependency():
    which, left, right = signal(True), signal("left"), signal("right")
    function = Counted(lambda: left() if which() else right())
    chosen = computed(function)
    assert chosen() == "left"
    right.set("RIGHT")
    assert (chosen(), function.runs) == ("left", 1)
    which.set(False)
    assert (chosen(), function.runs) == ("RIGHT", 2)
    left.set("LEFT")
    assert (chosen(), function.runs) == ("RIGHT", 2)
    right.set("right")
    assert (chosen(), function.runs) == ("right", 3)


def test_a_branch_dropped_tells_no_watcher():
    which, left = signal(True), signal("left")
    chosen = computed(lambda: left() if which() else "right")
    told = []
    watcher = Watcher(chosen, lambda: told.append("told"))
    assert watcher.read() == "left"
    which.set(False)
    assert watcher.read() == "right"
    told.clear()
    left.set("LEFT")
    assert told == []


def test_what_a_dropped_branch_read_is_not_worked_out_again():
    which, divisor = signal(True), signal(2)
    function = Counted(lambda: 10 / divisor())
    quotient = computed(function)
    shown = computed(lambda: quotient() if which() else None)
    assert shown() == 5
    which.set(False)
    divisor.set(0)
    assert shown() is None
    assert function.runs == 1


def test_a_run_that_answers_an_equal_value_does_not_disturb_its_readers():
    level = signal(1)
    parity = computed(lambda: level() % 2)
    function = Counted(lambda: ["even", "odd"][parity()])
    word = computed(function)
    assert word() == "odd"
    level.set(3)
    assert (word(), function.runs) == ("odd", 1)
    level.set(4)
    assert (word(), function.runs) == ("even", 2)


def test_a_computed_keeps_its_value_when_a_run_answers_an_equal_one():
    level = signal(1)
    row = computed(lambda: [level() % 2])
    first = row()
    level.set(3)
    assert row() is first


def test_a_reader_never_sees_a_computed_out_of_step():
    a = signal(1)
    seen = []
    doubled = Counted(lambda: a() * 2)
    b = computed(doubled)

    def both():
        seen.append((a(), b()))
        return seen[-1]

    c = computed(both)
    c()
    a.set(5)
    assert c() == (5, 10)
    assert seen == [(1, 2), (5, 10)]
    assert doubled.runs == 2


def test_a_stale_computed_read_inside_another_is_brought_up_to_date_first():
    a, which = signal(1), signal(False)
    function = Counted(lambda: a() * 2)
    b = computed(function)
    assert b() == 2
    c = computed(lambda: b() if which() else 0)
    assert c() == 0
    a.set(2)
    which.set(True)
    assert c() == 4
    assert function.runs == 2


def test_a_chain_of_any_length_read_once_is_marked_by_one_write_and_read_from_its_far_end():
    level = signal(0)
    chain = chain_from(level, 5000)
    for link in chain:
        link()
    told = []
    watcher = Watcher(chain[-1], lambda: told.append("told"))
    assert watcher.read() == 5000
    level.set(1)
    assert told == ["told"]
    assert watcher.read() == chain[-1]() == 5001


def test_a_chain_too_long_for_its_first_read_says_which_and_what_to_do():
    chain = chain_from(signal(0), 5000)
    chain[-1].__init__(lambda before=chain[-2]: before() + 1)
    with pytest.raises(RecursionError) as caught:
        chain[-1]()
    [note] = caught.value.__notes__
    assert "Computed(<lambda>: not worked out)" in note and "from its near end first" in note
    assert [link() for link in chain][-1] == 5000


# Errors


def test_a_computed_that_reads_itself_says_so():
    total = computed(lambda: total() + 1)
    with pytest.raises(RuntimeError, match="reads itself"):
        total()
    peeking = computed(lambda: peeking.peek() + 1)
    with pytest.raises(RuntimeError, match="reads itself"):
        peeking()


def test_computeds_that_read_each_other_say_so_until_they_no_longer_do():
    looped = signal(True)
    first = computed(lambda: second() if looped() else 5)
    second = computed(lambda: third())
    third = computed(lambda: first())
    for reader in (first, second, third, first):
        with pytest.raises(RuntimeError, match="reads itself"):
            reader()
    looped.set(False)
    assert [third(), second(), first()] == [5, 5, 5]
    looped.set(True)
    for reader in (second, first, third):
        with pytest.raises(RuntimeError, match="reads itself"):
            reader()


def test_a_computed_that_answers_for_its_own_loop_is_kept_up_to_date():
    level = signal(1)

    def otherwise():
        try:
            return total()
        except RuntimeError:
            return 0

    fallback = computed(otherwise)
    total = computed(lambda: fallback() + level())
    assert total() == 1
    level.set(2)
    assert total() == 2


def test_an_answer_of_none_takes_the_place_of_an_error():
    broken = signal(True)
    quiet = computed(lambda: fail(ValueError("no")) if broken() else None)
    with pytest.raises(ValueError):
        quiet()
    broken.set(False)
    assert quiet() is None


def test_an_error_reaches_every_reader_without_another_run_until_a_change():
    level, unread = signal(0), signal(0)
    function = Counted(lambda: 10 // level())
    quotient = computed(function)
    outer = Counted(lambda: quotient() + 1)
    more = computed(outer)
    for reader in (quotient, quotient.peek, more, more, quotient):
        with pytest.raises(ZeroDivisionError):
            reader()
    unread.set(1)
    with pytest.raises(ZeroDivisionError):
        quotient()
    assert (function.runs, outer.runs) == (1, 1)
    level.set(5)
    assert more() == 3
    assert (function.runs, outer.runs) == (2, 2)
    level.set(0)
    with pytest.raises(ZeroDivisionError):
        more()


def test_a_kept_error_does_not_grow_with_its_readers():
    broken = computed(lambda: fail(ValueError("no")))

    def depth():
        with pytest.raises(ValueError) as caught:
            broken()
        return len(caught.traceback)

    depth()
    assert depth() == depth()


@pytest.mark.parametrize("error", [KeyboardInterrupt, RecursionError, MemoryError])
def test_what_cuts_a_run_short_is_not_kept(error):
    level = signal(1)
    cut = [True]
    inner = computed(lambda: fail(error()) if cut[0] else level())
    outer = computed(lambda: inner() + 1)
    with pytest.raises(error):
        outer()
    cut[0] = False
    assert outer() == 2
    cut[0] = True
    level.set(2)
    with pytest.raises(error) as caught:
        outer()
    # Only of the stack is there something to say.
    assert hasattr(caught.value, "__notes__") == (error is RecursionError)
    cut[0] = False
    assert outer() == 3
    level.set(3)
    assert outer() == 4


def test_a_kept_error_holds_nothing_of_those_that_were_given_it():
    level = signal(0)
    quotient = computed(lambda: 1 // level())
    told = []

    class Held(Exception):
        pass

    gone = []

    def show():
        held = Held()
        watcher = Watcher(quotient, lambda: told.append("told"))
        gone.extend([weakref.ref(held), weakref.ref(watcher)])
        try:
            raise held
        except Held:
            for read in (watcher.read, quotient, quotient.peek):
                with pytest.raises(ZeroDivisionError):
                    read()

    show()
    show()
    gc.collect()
    assert [reference() for reference in gone] == [None] * 4
    level.set(1)
    assert told == []


def test_a_kept_error_is_parted_from_what_was_handled_through_what_it_was_raised_from():
    def convert():
        try:
            fail(KeyError("inner"))
        except KeyError as error:
            raise ValueError("outer") from error

    broken = computed(convert)
    held = LookupError("handled by the reader")
    try:
        raise held
    except LookupError:
        with pytest.raises(ValueError):
            broken()
    with pytest.raises(ValueError) as caught:
        broken()
    assert isinstance(caught.value.__cause__, KeyError)
    assert caught.value.__cause__.__context__ is None


def test_a_kept_error_still_says_what_its_function_was_handling():
    def failing():
        try:
            fail(KeyError("inner"))
        except KeyError:
            raise ValueError("outer")

    broken = computed(failing)
    try:
        fail(LookupError("handled by the first reader"))
    except LookupError:
        with pytest.raises(ValueError):
            broken()
    with pytest.raises(ValueError) as caught:
        broken()
    assert isinstance(caught.value.__context__, KeyError)


def test_every_reader_of_an_error_is_shown_the_line_that_raised_it():
    def failing():
        raise ValueError("no")

    broken = computed(failing)
    for read in (broken, broken, broken.peek, Watcher(broken, lambda: None).read):
        with pytest.raises(ValueError) as caught:
            read()
        assert traceback.extract_tb(caught.value.__traceback__)[-1].name == "failing"


def test_an_error_given_to_a_reader_is_as_it_was_raised():
    class Missing(Exception):
        __slots__ = ("place",)

        def __init__(self, name, *, place):
            super().__init__(f"no {name}")
            self.name = name
            self.place = place

    def missing():
        error = Missing("row", place=3)
        error.add_note("a note")
        raise error from KeyError("row")

    broken = computed(missing)
    for _ in range(2):
        with pytest.raises(Missing) as caught:
            broken()
        error = caught.value
        assert str(error) == "no row"
        assert (error.name, error.place, error.__notes__) == ("row", 3, ["a note"])
        assert isinstance(error.__cause__, KeyError) and error.__suppress_context__
        error.add_note("a reader's own")

    for raised in (
        FileNotFoundError(2, "no such file", "a.png"),
        UnicodeDecodeError("ascii", b"abc", 1, 2, "no"),
        ExceptionGroup("several", [ValueError("one")]),
        StopIteration("done"),
    ):
        with pytest.raises(type(raised)) as caught:
            computed(lambda: fail(raised))()
        assert str(caught.value) == str(raised) and caught.value is not raised


@pytest.mark.parametrize("error", [RecursionError, MemoryError])
def test_an_answer_given_for_a_run_cut_short_is_not_kept(error):
    level, cut = signal(1), [True]
    inner = computed(lambda: fail(error()) if cut[0] else level())

    def otherwise():
        try:
            return inner()
        except error:
            return "cut short"

    guarded = computed(otherwise)
    outer = computed(lambda: [guarded()])
    told = []
    watcher = Watcher(outer, lambda: told.append("told"))
    assert (guarded(), outer()) == ("cut short", ["cut short"])
    # Told at once, since no write will tell of it.
    assert (watcher.read(), told) == (["cut short"], ["told"])
    cut[0] = False
    assert (outer(), guarded(), watcher.read()) == ([1], 1, [1])
    level.set(2)
    assert (outer(), guarded(), told) == ([2], 2, ["told", "told"])


def test_a_computed_no_longer_reads_itself_once_a_run_that_did_was_cut_short():
    looped, cut = signal(True), [True]
    first = computed(lambda: second())

    def body():
        if not looped():
            return 5
        with pytest.raises(RuntimeError, match="reads itself"):
            first()
        if cut[0]:
            raise KeyboardInterrupt
        return 1

    second = computed(body)
    with pytest.raises(KeyboardInterrupt):
        second()
    cut[0] = False
    looped.set(False)
    assert (second(), first()) == (5, 5)


def test_a_computed_no_longer_reads_itself_once_a_run_that_did_answered_for_one_cut_short():
    looped, cut = signal(True), [True]
    inner = computed(lambda: fail(MemoryError()) if cut[0] else 1)
    first = computed(lambda: second())

    def body():
        if not looped():
            return 5
        with pytest.raises(RuntimeError, match="reads itself"):
            first()
        with pytest.raises(MemoryError):
            inner()
        return 1

    second = computed(body)
    assert second() == 1
    cut[0] = False
    looped.set(False)
    assert (second(), first()) == (5, 5)


def test_a_computed_no_longer_reads_itself_though_what_it_read_answers_as_before():
    looped = signal(False)

    def body():
        if looped():
            with pytest.raises(RuntimeError, match="reads itself"):
                first()
        return 5

    first, second = computed(lambda: second()), computed(body)
    assert (first(), second()) == (5, 5)
    looped.set(True)
    assert second() == 5
    looped.set(False)
    assert first() == 5


def test_a_write_inside_a_computed_is_refused_and_names_the_signal():
    level = signal(7)
    writing = computed(lambda: level.set(8))
    with pytest.raises(RuntimeError, match=r"Signal\(7\).*a computed only reads"):
        writing()
    assert level() == 7
    level.set(9)
    assert level() == 9


def test_a_write_is_refused_inside_a_computed_that_another_or_a_watcher_reads():
    level = signal(7)
    inner = computed(lambda: 1)
    outer = computed(lambda: (inner(), level.set(8)))
    with pytest.raises(RuntimeError, match="only reads"):
        Watcher(outer, lambda: None).read()
    assert level() == 7


@pytest.mark.parametrize("value", [list(range(100_000)), "a" * 100_000, Refusing()])
def test_the_refusal_of_a_write_is_short_and_is_what_is_raised(value):
    level = signal(value)
    with pytest.raises(RuntimeError, match="a computed only reads") as caught:
        computed(lambda: level.set(1))()
    assert len(str(caught.value)) < 300


# Interruptions, and what runs when a value is let go


def interrupted(number, act):
    """Runs ``act``, interrupted at one step the module takes in it; whether it takes so many."""
    left = number

    def step(frame, event, argument):
        nonlocal left
        if frame.f_code.co_filename != signals.values.__file__ or frame.f_code.co_name == "__del__":
            return None
        if event in ("call", "line"):
            left -= 1
            if left < 0:
                sys.settrace(None)
                raise KeyboardInterrupt
        return step

    before = sys.gettrace()
    sys.settrace(step)
    try:
        act()
    except KeyboardInterrupt:
        pass
    finally:
        sys.settrace(before)
    return left < 0


# Python reports, and goes on, where one falls in the closing of a generator.
@pytest.mark.filterwarnings("ignore::pytest.PytestUnraisableExceptionWarning")
def test_an_interruption_at_any_step_leaves_every_reader_in_step():
    number, going = 0, True
    while going:
        level, other = signal(1), signal(10)
        near = computed(lambda: level() + 1)
        middle = computed(lambda: near() + (other() if level() % 2 else 0))
        far = computed(lambda: middle() * 2)
        marked = set()
        watchers = {
            source: Watcher(source, lambda source=source: marked.add(source))
            for source in (level, near, far)
        }
        shown = {}

        def show():
            for source, watcher in watchers.items():
                if source not in shown or source in marked:
                    marked.discard(source)
                    try:
                        shown[source] = watcher.read()
                    except BaseException:
                        # What was not shown is still to be.
                        marked.add(source)
                        raise

        def act():
            show()
            level.set(2)
            show()
            other.set(20)
            level.set(3)
            show()

        going = interrupted(number, act)
        for value in (level.peek(), 4, 5):
            level.set(value)
            show()
            expected = value + 1, value + 1 + (other.peek() if value % 2 else 0)
            assert (near(), middle(), far()) == (*expected, expected[1] * 2), number
            assert shown == {level: value, near: near(), far: far()}, number
        number += 1
    assert number > 100


def test_a_write_by_a_value_let_go_reaches_the_computed_that_let_it_go():
    count, size = signal(0), signal(1)
    row = computed(lambda: (size(), count(), Writing(count)))
    row()
    size.set(2)
    row()
    assert count() == 1
    assert row()[:2] == (2, 1)


def test_a_write_by_a_value_let_go_reaches_one_that_was_being_asked_whether_it_must_run():
    count, size = signal(0), signal(1)

    class Alike(Writing):
        def __eq__(self, other):
            return True

    row = computed(lambda: (size(), Alike(count))[1])
    beside = computed(lambda: (count(), row())[0])
    assert beside() == 0
    # Row answers as before, and what it answered is let go after count was asked.
    size.set(2)
    beside()
    assert beside() == count() == 1


def test_a_reader_let_go_while_a_write_marks_the_others_is_passed_over():
    level = signal(1)
    held = [computed(level) for _ in range(5)]
    last = held.pop()
    for reader in (*held, last):
        reader()

    def step(frame, event, argument):
        if frame.f_code.co_name != "_mark":
            return None
        if held and frame.f_locals.get("reader") is not None:
            held.pop()
        return step

    del reader
    before = sys.gettrace()
    sys.settrace(step)
    try:
        level.set(2)
    finally:
        sys.settrace(before)
    assert held == [] and last() == 2


# What each says it is


# What each says it is


def test_a_signal_says_its_value():
    assert repr(signal("a")) == "Signal('a')"


def test_a_computed_says_its_value_where_known_without_running():
    level = signal(2)

    def halved():
        return 10 / level()

    function = Counted(halved)
    function.__name__ = "halved"
    total = computed(function)
    assert repr(total) == "Computed(halved: not worked out)"
    assert function.runs == 0
    total()
    assert repr(total) == "Computed(halved: 5.0)"
    level.set(0)
    assert repr(total) == "Computed(halved: not worked out)"
    with pytest.raises(ZeroDivisionError):
        total()
    assert repr(total).startswith("Computed(halved: raises ZeroDivisionError(")
    assert function.runs == 2


def test_a_computed_says_that_it_is_being_worked_out():
    total = computed(lambda: repr(total))
    assert total() == "Computed(<lambda>: being worked out)"


def test_a_watcher_says_what_it_watches():
    watcher = Watcher(signal(1), lambda: None)
    assert repr(watcher) == "Watcher(Signal(1))"
    watcher.close()
    assert repr(watcher) == "Watcher(closed)"


def test_saying_what_a_signal_is_is_no_read():
    level = signal(1)
    function = Counted(lambda: repr(level))
    total = computed(function)
    total()
    level.set(2)
    assert (total(), function.runs) == ("Signal(1)", 1)


# Watchers


def test_a_watcher_is_told_once_until_it_reads_again():
    level = signal(1)
    told = []
    watcher = Watcher(level, lambda: told.append("told"))
    level.set(2)
    assert told == []
    assert watcher.read() == 2
    level.set(3)
    level.set(4)
    assert told == ["told"]
    assert watcher.read() == 4
    level.set(4)
    assert told == ["told"]
    level.set(5)
    assert told == ["told", "told"]


def test_what_an_author_of_a_plug_in_keeps_is_worked_out_again_only_after_a_change():
    class Printed:
        def __init__(self, source):
            self.stale, self.runs = True, 0
            self.watcher = Watcher(source, self.mark)

        def mark(self):
            self.stale = True

        def line(self):
            if self.stale:
                self.stale = False
                self.runs += 1
                self.kept = f"{self.watcher.read():.1f}"
            return self.kept

    level = signal(1)
    printed = Printed(computed(lambda: level() / 2))
    assert (printed.line(), printed.line(), printed.runs) == ("0.5", "0.5", 1)
    level.set(2)
    level.set(3)
    assert (printed.line(), printed.runs) == ("1.5", 2)
    printed.watcher.close()
    level.set(5)
    assert (printed.line(), printed.runs) == ("1.5", 2)


def test_no_function_runs_during_a_write():
    level = signal(1)
    function = Counted(lambda: level() % 2)
    parity = computed(function)
    told = []
    watcher = Watcher(parity, lambda: told.append(function.runs))
    assert watcher.read() == 1
    level.set(3)
    assert (told, function.runs) == ([1], 1)
    assert watcher.read() == 1
    assert function.runs == 2


def test_no_function_runs_during_a_write_though_a_watcher_that_is_told_asks_for_it():
    level = signal(1)
    function = Counted(lambda: 1)
    stale = computed(function)
    refused = []

    def tell():
        for read in (stale, stale.peek, Watcher(stale, lambda: None).read):
            with pytest.raises(RuntimeError, match="while watchers are being told"):
                read()
            refused.append(read)

    watcher = Watcher(level, tell)
    watcher.read()
    level.set(2)
    assert (len(refused), function.runs) == (3, 0)


def test_a_watcher_whose_read_is_cut_short_is_told_at_once_and_reads_again():
    level, cut = signal(0), [False]
    total = computed(lambda: fail(MemoryError()) if cut[0] else level())
    told = []
    watcher = Watcher(total, lambda: told.append("told"))
    watcher.read()
    level.set(1)
    cut[0] = True
    told.clear()
    with pytest.raises(MemoryError):
        watcher.read()
    assert told == ["told"]
    cut[0] = False
    assert watcher.read() == 1
    level.set(2)
    assert told == ["told", "told"]


def test_a_write_passes_by_the_watchers_already_told():
    level = signal(0)
    watchers = [Watcher(level, lambda: None) for _ in range(100)]
    for watcher in watchers:
        watcher.read()
    assert len(level._readers) == 100
    level.set(1)
    assert len(level._readers) == 0
    watchers[0].read()
    assert len(level._readers) == 1


def test_a_watcher_refuses_what_it_cannot_watch_or_tell():
    with pytest.raises(TypeError, match="a signal or a computed, not 3"):
        Watcher(3, int)
    with pytest.raises(TypeError, match="a function of no arguments, not None"):
        Watcher(signal(0), None)


@pytest.mark.filterwarnings("error::pytest.PytestUnraisableExceptionWarning")
def test_what_could_not_be_made_is_let_go_in_silence():
    for make in (signals.Computed, Watcher, lambda: computed(3), lambda: Watcher(3, int)):
        with pytest.raises(TypeError):
            make()
    gc.collect()


def test_a_watcher_told_once_is_not_told_again_though_another_reads_the_computed():
    level = signal(1)
    total = computed(lambda: level() + 1)
    told = []
    watcher = Watcher(total, lambda: told.append("told"))
    watcher.read()
    level.set(2)
    total()
    level.set(3)
    assert told == ["told"]


def test_a_watcher_that_reads_a_stale_computed_gets_the_present_value_and_listens():
    level = signal(1)
    total = computed(lambda: level() + 1)
    total()
    level.set(2)
    told = []
    watcher = Watcher(total, lambda: told.append("told"))
    assert watcher.read() == 3
    level.set(3)
    assert told == ["told"]


def test_a_watcher_of_a_computed_that_raises_listens_all_the_same():
    level = signal(0)
    quotient = computed(lambda: 10 // level())
    told = []
    watcher = Watcher(quotient, lambda: told.append("told"))
    with pytest.raises(ZeroDivisionError):
        watcher.read()
    level.set(2)
    assert told == ["told"]
    assert watcher.read() == 5


def test_a_watcher_reached_by_two_ways_is_told_once():
    level = signal(1)
    left, right = computed(lambda: level() + 1), computed(lambda: level() - 1)
    both = computed(lambda: left() + right())
    told = []
    watcher = Watcher(both, lambda: told.append("told"))
    watcher.read()
    level.set(2)
    assert told == ["told"]
    assert watcher.read() == 4


def test_a_watchers_read_is_no_dependency_of_the_computed_it_is_made_in():
    level = signal(1)
    watcher = Watcher(level, lambda: None)
    function = Counted(watcher.read)
    total = computed(function)
    assert total() == 1
    level.set(2)
    assert (total(), function.runs) == (1, 1)


def test_reads_and_writes_while_watchers_are_told_are_refused():
    level, other = signal(1), signal(1)
    current, stale = computed(other), computed(other)
    current()
    refused = []

    def tell():
        attempts = (
            lambda: other.set(2), other, other.peek, current, current.peek,
            stale, stale.peek, watcher.read,
        )
        for attempt in attempts:
            with pytest.raises(RuntimeError, match="while watchers are being told"):
                attempt()
            refused.append(attempt)

    watcher = Watcher(level, tell)
    watcher.read()
    level.set(2)
    assert len(refused) == 8
    # Nothing was altered by the attempts, and the graph works on.
    assert (other(), current(), stale()) == (1, 1, 1)
    other.set(3)
    assert (level(), current(), stale()) == (2, 3, 3)
    level.set(3)
    assert len(refused) == 8


def test_an_error_out_of_a_telling_leaves_the_write_after_every_watcher_was_told():
    level = signal(1)
    total = computed(lambda: level() * 2)
    told = []
    first = Watcher(level, lambda: fail(ValueError("first")))
    second = Watcher(total, lambda: told.append("told"))
    first.read(), second.read()
    with pytest.raises(ValueError, match="first"):
        level.set(2)
    assert (told, level(), total()) == (["told"], 2, 4)

    third = Watcher(level, lambda: fail(KeyError("third")))
    first.read(), third.read()
    with pytest.raises(ExceptionGroup) as caught:
        level.set(3)
    assert [type(error) for error in caught.value.exceptions] == [ValueError, KeyError]


def test_an_interruption_out_of_a_telling_leaves_the_write_after_every_watcher_was_told():
    level = signal(1)
    told = []
    watchers = [
        Watcher(level, lambda: fail(KeyboardInterrupt())),
        Watcher(level, lambda: fail(ValueError())),
        Watcher(level, lambda: told.append("told")),
    ]
    for watcher in watchers:
        watcher.read()
    with pytest.raises(BaseExceptionGroup) as caught:
        level.set(2)
    assert [type(error) for error in caught.value.exceptions] == [KeyboardInterrupt, ValueError]
    assert told == ["told"]
    # The graph is as after any other write.
    assert (watchers[2].read(), level()) == (2, 2)


def test_a_closed_watcher_is_told_nothing_and_holds_nothing():
    class Held:
        def tell(self):
            told.append("told")

    told = []
    level = signal(1)
    held, total = Held(), computed(lambda: level() + 1)
    watcher = Watcher(total, held.tell)
    watcher.read()
    watcher.close()
    watcher.close()
    level.set(2)
    assert told == []
    gone = [weakref.ref(held), weakref.ref(total)]
    del held, total
    gc.collect()
    assert [reference() for reference in gone] == [None, None]
    with pytest.raises(RuntimeError, match="closed"):
        watcher.read()


def test_a_watcher_may_close_itself_and_others_while_it_is_told():
    level = signal(1)
    told = []

    def tell(name):
        told.append(name)
        first.close()
        second.close()

    first = Watcher(level, lambda: tell("first"))
    second = Watcher(level, lambda: tell("second"))
    third = Watcher(level, lambda: told.append("third"))
    for watcher in (first, second, third):
        watcher.read()
    level.set(2)
    # The one closed before its turn is passed over.
    assert told == ["first", "third"]
    third.read()
    level.set(3)
    assert told == ["first", "third", "third"]


def test_a_watcher_let_go_while_another_is_told_is_not_told():
    level = signal(0)
    told, held = [], []
    first = Watcher(level, lambda: (told.append("first"), held.clear()))
    held.append(Watcher(level, lambda: told.append("let go")))
    first.read(), held[0].read()
    level.set(1)
    assert told == ["first"]


def test_a_watcher_closed_by_the_function_it_reads_stays_closed():
    level = signal(1)
    told = []

    def closing():
        watcher.close()
        return level()

    total = computed(closing)
    watcher = Watcher(total, lambda: told.append("told"))
    assert watcher.read() == 1
    assert len(total._readers) == 0
    level.set(2)
    assert told == []


# What is let go


@pytest.mark.filterwarnings("error::pytest.PytestUnraisableExceptionWarning")
def test_a_watcher_that_never_read_is_let_go_in_silence_with_what_it_tells():
    class Held:
        def __init__(self):
            self.watcher = Watcher(level, self.tell)

        def tell(self):
            pass

    level = signal(0)
    keep = Watcher(level, int)
    keep.read()
    Held()
    gc.collect()


def test_a_computed_or_a_watcher_nobody_holds_is_collected():
    level = signal(1)
    total = computed(lambda: level() + 1)
    more = computed(lambda: total() + 1)
    told = []
    watcher = Watcher(more, lambda: told.append("told"))
    assert watcher.read() == 3
    gone = [weakref.ref(watcher), weakref.ref(more), weakref.ref(total)]
    del watcher, more, total
    gc.collect()
    assert [reference() for reference in gone] == [None, None, None]
    level.set(2)
    assert told == []


def test_a_computed_keeps_what_it_reads():
    level = signal(1)
    total = computed(lambda: computed(lambda: level() + 1)() * 10)
    assert total() == 20
    gc.collect()
    level.set(2)
    assert total() == 30


def test_a_signal_no_longer_read_is_let_go():
    which = signal(True)
    rows = [signal("row")]
    shown = computed(lambda: rows[0]() if which() else "none")
    shown()
    gone = weakref.ref(rows[0])
    rows.clear()
    which.set(False)
    assert shown() == "none"
    gc.collect()
    assert gone() is None


@pytest.mark.parametrize("leave", ["dropped", "watcher dropped", "closed", "reads another"])
def test_a_signal_does_not_grow_with_its_past_readers(leave):
    level, which = signal(1), signal(True)
    held = []

    def pass_by(count):
        for _ in range(count):
            if leave == "dropped":
                computed(level)()
            elif leave == "watcher dropped":
                Watcher(level, held.clear).read()
            elif leave == "closed":
                watcher = Watcher(level, held.clear)
                watcher.read()
                watcher.close()
            else:
                which.set(True)
                switching()
                which.set(False)
                switching()

    switching = computed(lambda: level() if which() else 0)
    pass_by(10_000)
    gc.collect()
    tracemalloc.start()
    try:
        before = tracemalloc.get_traced_memory()[0]
        pass_by(10_000)
        gc.collect()
        grown = tracemalloc.get_traced_memory()[0] - before
    finally:
        tracemalloc.stop()
    assert grown < 10_000


# Everything at once


def test_every_computed_of_a_random_graph_equals_its_function_worked_out_afresh():
    for seed in range(300):
        choose = random.Random(seed)
        inputs = [signal(choose.randrange(4)) for _ in range(choose.randint(1, 5))]
        # Each node reads earlier ones: a first, and one of two more by its value.
        recipes = []
        nodes = list(inputs)
        runs = []

        def work_out(recipe, read):
            first, left, right, modulus = recipe
            chosen = read(left) if read(first) % 2 else read(right)
            if chosen == 5:
                raise ValueError("five")
            return (read(first) + chosen) % modulus

        for index in range(choose.randint(1, 15)):
            recipe = (*(choose.randrange(len(nodes)) for _ in range(3)), choose.randint(1, 7))
            recipes.append(recipe)

            def function(recipe=recipe, index=index):
                runs.append(index)
                return work_out(recipe, lambda node: nodes[node]())

            nodes.append(computed(function))

        def afresh(node):
            if node < len(inputs):
                return inputs[node].peek()
            return work_out(recipes[node - len(inputs)], afresh)

        def answer(read, *arguments):
            try:
                return read(*arguments)
            except ValueError as error:
                return str(error)

        told = set()
        watchers = {
            node: Watcher(nodes[node], lambda node=node: told.add(node))
            for node in range(len(nodes)) if choose.random() < 0.3
        }
        shown = {node: answer(watcher.read) for node, watcher in watchers.items()}
        runs.clear()

        for _ in range(30):
            for _ in range(choose.randint(1, 3)):
                choose.choice(inputs).set(choose.randrange(4))
            assert runs == [], "a write ran a function"
            # A watcher not told shows what it would show if it read again.
            for node in watchers:
                if node not in told:
                    assert shown[node] == answer(afresh, node), (seed, node)
            order = list(range(len(nodes)))
            choose.shuffle(order)
            for node in order[: choose.randint(0, len(order))]:
                assert answer(nodes[node]) == answer(afresh, node), (seed, node)
            assert len(runs) == len(set(runs)), "a function ran twice for one round of writes"
            for node in list(told):
                if choose.random() < 0.7:
                    told.discard(node)
                    shown[node] = answer(watchers[node].read)
                    assert shown[node] == answer(afresh, node), (seed, node)
            runs.clear()
        for node in order:
            assert answer(nodes[node]) == answer(afresh, node), (seed, node)


@pytest.mark.parametrize("extended", [
    signals.Signal, signals.Computed, signals.Signal[float], Readable, Readable[float],
])
def test_a_class_that_extends_a_signal_a_computed_or_what_they_share_is_refused_where_it_is_written(extended):
    with pytest.raises(TypeError, match="Dial extends (Signal|Computed|Readable),.*holds a signal"):
        class Dial(extended):
            pass


# What is read without being followed


def test_what_is_read_inside_untrack_is_not_followed_however_deep():
    x, y, z = signal(1), signal(10), signal(100)
    inner = computed(lambda: y() * 2)

    def helper():
        return x() + untrack(lambda: inner()) + inner()

    function = Counted(lambda: z() + untrack(helper))
    total = computed(function)
    assert total() == 141
    x.set(2)
    y.set(20)
    assert (total(), function.runs) == (141, 1)
    z.set(200)
    # What it is worked out from then is what there is now.
    assert (total(), function.runs) == (282, 2)
    assert inner() == 40


def test_what_a_function_reads_after_untrack_is_followed_again_also_where_that_raised():
    x, y = signal(1), signal(2)

    @computed
    def total():
        with pytest.raises(LookupError):
            untrack(lambda: x() and fail(LookupError()))
        return y()

    assert total() == 2
    y.set(3)
    assert total() == 3


def test_a_signal_is_written_inside_untrack_where_it_may_be_round_it_and_not_in_a_computed():
    count, function = signal(1), signal(None)
    assert untrack(lambda: untrack(lambda: count.set(count() + 1)) or count()) == 2
    with pytest.raises(RuntimeError, match="a computed only reads"):
        computed(lambda: untrack(lambda: count.set(5)))()
    assert count() == 2 and function() is None


def test_a_computed_that_reads_itself_through_untrack_is_refused_and_recovers():
    around = signal(True)
    one = computed(lambda: untrack(two) if around() else 1)
    two = computed(lambda: one())
    with pytest.raises(RuntimeError, match="reads itself"):
        one()
    around.set(False)
    assert (one(), two()) == (1, 1)


def test_untrack_takes_a_function_and_nothing_is_read_in_it_while_watchers_are_told():
    with pytest.raises(TypeError, match=r"not 3: give it without calling it"):
        untrack(signal(3)())
    count = signal(3)
    assert untrack(count) == 3
    watcher = Watcher(count, lambda: untrack(count))
    watcher.read()
    with pytest.raises(RuntimeError, match="while watchers are being told"):
        count.set(4)


def test_a_function_of_equals_that_raises_is_warned_of_once_by_its_line_and_what_is_new_is_a_change():
    def alike(before, new):
        return before.nothing == new
    line = alike.__code__.co_firstlineno + 1
    level, other = signal(1, equals=alike), signal(1, equals=alike)
    doubled = computed(lambda: level() * 2)
    doubled()
    with warnings.catch_warnings(record=True) as given:
        warnings.simplefilter("always")
        level.set(2), level.set(3), other.set(2)
    assert (doubled(), other()) == (6, 2)
    [warning] = given
    assert (warning.filename, warning.lineno) == (__file__, line)
    assert "equals= raised AttributeError: 'int' object has no attribute 'nothing'" in str(warning.message)


def test_a_function_of_equals_that_writes_or_answers_what_is_not_true_or_false_is_warned_of():
    noted = signal(0)

    class Neither:
        def __bool__(self):
            raise ValueError("neither")

    for equals, said in ((lambda before, new: noted.set(new), "RuntimeError"),
                         (lambda before, new: Neither(), "ValueError: neither"), (operator.gt, "TypeError")):
        level = signal("a", equals=equals)
        with pytest.warns(UserWarning, match=f"equals= raised {said}") as given:
            level.set(2)
        assert given[0].filename == __file__ and level() == 2
    assert noted() == 0


# A signal where only a plain value goes


@pytest.mark.parametrize("call", [
    lambda given: elements.linear_gradient("red", "blue", spread_method=given),
    lambda given: elements.radial_gradient("red", "blue", shape=given),
    lambda given: elements.radial_gradient("red", "blue", size=given),
    lambda given: color.mix("red", "blue", 0.5, given), lambda given: motion.steps(3, given),
    lambda given: compositor.layer(Graphics(4, 4), blend_mode=given), lambda given: Graphics(4, 4).arc(0, 0, 1, 1, 0, 1, given),
    lambda given: fills.turbulence(0.1, type=given),
    lambda given: plot.line([1, 2, 3], curve=given), lambda given: plot.area([1, 2, 3], curve=given),
    lambda given: kit.chart([1, 2, 3], curve=given),
    lambda given: world.scene(world.cuboid(1, 1, 1), tonemap=given).content._lower()])
def test_a_signal_where_only_one_of_some_words_goes_is_refused_by_what_it_is(call):
    with pytest.raises((TypeError, ValueError), match=r"Signal\('any'\)") as refused:
        call(signal("any"))
    # A refusal that puts the signal into its own words would be refused for that, in place of what was wrong.
    assert "f-string" not in str(refused.value)


# A function where a value goes


@pytest.mark.parametrize("held, said", [
    (0, "holds a number and is set to a function, which set() does not call: hand it the new value, as in count.set(count() + 1)"),
    (1.5, "holds a number"), (True, "holds a number"), ("a", "holds a text and is set to a function"),
    (["a"], "as in items.set([*items(), item])"), ({"a": 1}, "as in items.set({**items(), name: item})"),
    ({1}, "as in items.set({*items(), item})"), (frozenset({1}), "as in items.set(items() | {item})"),
    ((1, 2), "as in items.set((*items(), item))"), (deque([1]), "as in items.set(deque([*items(), item]))")])
@pytest.mark.parametrize("function", [lambda before: before, lambda: 1, len, [].count, [].copy])
def test_a_function_that_works_a_value_out_is_refused_at_its_line_where_a_value_is_held(held, said, function):
    count = signal(held)
    with pytest.raises(TypeError, match=re.escape(said)) as raised:
        count.set(function)
    assert raised.traceback[0].frame.code.path.name == "test_signals.py"
    assert count() is held


def test_a_function_that_is_a_value_itself_is_taken_where_a_text_or_a_number_was_held():
    def paint(width, height):
        return "#00ff00"

    def eased(time):
        return time * time

    held = signal("#ff0000")
    for function in (paint, max, partial(eased)):
        held.set("#ff0000")
        held.set(function)
        assert held() is function


def test_a_signal_given_to_set_in_the_place_of_its_value_is_refused():
    count, other = signal(1), signal(2)
    for given in (other, computed(other)):
        with pytest.raises(TypeError, match=r"itself: hand set\(\) the value that holds now, as in count\.set\(other\(\)\)"):
            count.set(given)


def test_a_signal_that_holds_a_function_or_nothing_takes_another():
    ease = signal(len)
    ease.set(max)
    assert ease() is max
    chosen = signal(None)
    chosen.set(len)
    assert chosen() is len


# -- threads -------------------------------------------------------------------------------


def on_another_thread(function):
    """What ``function`` raises on a thread of its own, which is named ``reader``."""
    raised = []

    def run():
        try:
            function()
        except Exception as error:
            raised.append(error)

    thread = threading.Thread(target=run, name="reader")
    thread.start()
    thread.join()
    return raised


def test_a_signal_set_or_read_on_another_thread_raises_there_names_feed_and_keeps_its_value():
    level = signal(2)
    doubled = computed(lambda: level() * 2)
    ran = Counted(lambda: level() + 1)
    never_read, watcher = computed(ran), Watcher(level, lambda: None)
    assert doubled() == 4
    for function, said in ((lambda: level.set(5), "Signal(2) is set"), (level, "Signal(2) is read"), (level.peek, "Signal(2) is read"),
                           (doubled, "is read"), (doubled.peek, "is read"), (never_read, "is read"), (watcher.read, "is read")):
        error, = on_another_thread(function)
        assert type(error) is RuntimeError and said in str(error)
        assert "on the thread 'reader'" in str(error) and "Feed(source, on_message=" in str(error)
    assert level() == 2 and doubled() == 4 and ran.runs == 0


def test_a_signal_that_another_thread_made_is_refused_in_the_sketch_as_one_to_make_in_the_body():
    made = []
    assert not on_another_thread(lambda: made.append(signal(1)))
    with pytest.raises(RuntimeError, match="which runs the sketch, and was made on another.*make it in the body"):
        with mount(lambda: elements.text(made[0]), size=(20, 20), target="cpu") as page:
            page.advance()


def test_a_thread_that_reads_while_a_computed_is_worked_out_leaves_what_that_depends_on_as_it_is():
    level, other = signal(1), signal(1)

    @computed
    def reads_level_alone():
        assert on_another_thread(other)
        return level()

    assert reads_level_alone() == 1
    level.set(2)
    assert reads_level_alone() == 2 and [*reads_level_alone._sources] == [level]


def test_a_computed_of_an_async_function_is_refused_at_its_line():
    async def fetched():
        return 1

    async def fetched_one_by_one():
        yield 1

    for function in (fetched, fetched_one_by_one, partial(fetched)):
        with pytest.raises(TypeError, match="is an async def.*given to a Feed") as raised:
            computed(function)
        assert raised.traceback[0].path.name == "test_signals.py"
    with pytest.raises(TypeError, match="is an async def"):
        @computed(equals=False)
        async def later():
            return 1
