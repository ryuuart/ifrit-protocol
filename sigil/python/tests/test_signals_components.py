"""``each`` and ``when`` as computeds alone: what is run for a change of the list or the condition, and what is refused."""

import gc
import re
import weakref
from collections import OrderedDict, deque

import pytest

from sigil.signals import Computed, computed, each, signal, when


def listing(items, reads=lambda item: None):
    """An ``each`` over some items whose component notes what it is handed, and the notes."""
    ran = []

    def component(item):
        ran.append(item)
        reads(item)
        return f"<{item}>"
    return each(items, component), ran


def values(rows):
    """What each row answers."""
    return [row() for row in rows()]


def test_the_component_runs_once_for_each_item_and_a_plain_collection_is_gone_through_as_one_that_is_followed():
    for items in (["a", "b"], ("a", "b"), {"a": 1, "b": 2}, {"a": 1, "b": 2}.keys(), {1: "a", 2: "b"}.values(),
                  signal(["a", "b"]), computed(lambda: ("a", "b"))):
        rows, ran = listing(items)
        assert isinstance(rows, Computed) and ran == []
        assert values(rows) == ["<a>", "<b>"] == values(rows) and ran == ["a", "b"]
    rows, ran = listing(range(3))
    assert values(rows) == ["<0>", "<1>", "<2>"]
    rows, ran = listing({"a": 1}.items())
    assert values(rows) == ["<('a', 1)>"]


def test_adding_an_item_runs_the_component_once_and_removing_or_moving_one_runs_it_not_at_all():
    items = signal(["a", "b", "c"])
    rows, ran = listing(items)
    values(rows)
    before = rows()
    ran.clear()
    items.set(["a", "b", "x", "c"])
    assert values(rows) == ["<a>", "<b>", "<x>", "<c>"] and ran == ["x"]
    assert [rows()[place] for place in (0, 1, 3)] == before
    ran.clear()
    items.set(["c", "a"])
    assert rows() == [before[2], before[0]] and values(rows) == ["<c>", "<a>"] and ran == []


def test_the_keys_of_a_dictionary_name_the_rows_and_each_looks_up_what_it_shows():
    levels, ran = signal({"a": 1, "b": 2}), []
    rows = each(levels, lambda name: ran.append(name) or computed(lambda: levels()[name]))
    assert [row()() for row in rows()] == [1, 2]
    before = rows()
    told = []
    reader = computed(lambda: told.append(1) or rows())
    reader()
    ran.clear()
    levels.set({"b": 3, "a": 1})
    assert [row()() for row in rows()] == [3, 1] and rows() == before[::-1] and ran == []
    levels.set({"b": 4, "a": 1})
    assert reader() and rows()[0]()() == 4 and told == [1, 1]


def test_a_row_whose_component_read_a_signal_runs_again_when_that_changes_and_no_other_row_does():
    levels = {name: signal(0) for name in "abc"}
    rows, ran = listing(list("abc"), reads=lambda name: levels[name]())
    values(rows)
    ran.clear()
    levels["b"].set(1)
    assert values(rows) and ran == ["b"]


def test_a_refused_list_leaves_the_rows_as_they_were():
    items = signal(["a", "b"])
    rows, ran = listing(items)
    values(rows)
    before = rows()
    ran.clear()
    for wrong in (["b", "x", ["b"]], [["unhashable"]], iter("ab"), {"a", "b"}, 7):
        items.set(wrong)
        with pytest.raises((TypeError, ValueError)):
            rows()
    items.set(["b", "a"])
    assert rows() == before[::-1] and values(rows) and ran == []


def test_two_equal_items_are_two_rows_each_of_which_stays_the_one_it_was():
    items = signal([*"hello"])
    rows, ran = listing(items)
    assert values(rows) == [f"<{letter}>" for letter in "hello"] and len({*rows()}) == 5 == len(ran)
    before = rows()
    items.set([*"helo"])
    assert rows() == [before[0], before[1], before[2], before[4]]
    items.set([*"lleh"])
    after = rows()
    # The row of the letter that went is another again, since nothing shows it.
    assert after[0] is before[2] and after[2:] == [before[1], before[0]] and after[1] not in before
    items.set([1, True, 1.0])
    assert values(rows) == ["<1>", "<True>", "<1.0>"]


def test_a_component_that_takes_two_is_handed_its_place_and_only_the_rows_that_moved_are_told_of_another():
    items, ran = signal([*"abc"]), []

    def placed(name, place):
        return computed(lambda: ran.append(name) or f"{name}{place()}")

    rows = each(items, placed)
    shown = [row()() for row in rows()]
    assert shown == ["a0", "b1", "c2"] == [row()() for row in rows()] and ran == [*"abc"]
    held, ran[:] = rows()[2], []
    items.set([*"bac"])
    assert [row()() for row in rows()] == ["b0", "a1", "c2"] and sorted(ran) == ["a", "b"]
    items.set(["b", ["c"]])
    with pytest.raises(TypeError):
        rows()
    assert held()() == "c2"
    items.set([*"b"])
    assert [row()() for row in rows()] == ["b0"] and held()() == "c2"
    assert [row()() for row in each("xy".split() + ["z"], placed)()] == ["xy0", "z1"]


def row(name):
    return name


class Drawn:
    """An element, as far as it is no function."""


@pytest.mark.parametrize("wrong, says", [
    (lambda: each(iter("ab"), row), r"gone through only once: give a list, such as \[\*items\]"),
    (lambda: each((name for name in "ab"), row), "gone through only once: give a list"),
    (lambda: each({"a", "b"}, row), "a set has no order: give a list"),
    (lambda: each(frozenset("ab"), row), "a set has no order"),
    (lambda: each(lambda: ["a"], row), r"to have what it answers followed wrap it, computed\(\.\.\.\)"),
    (lambda: each("Bass", row), r"it is one text: give a list, \['Bass'\], or \[\*text\] for a row of each letter"),
    (each(signal("Bass"), row), r"it is one text: give a list, \['Bass'\]"),
    (lambda: each(b"Bass", row), r"give a list, such as \[\*items\]"),
    (lambda: each(7, row), "give a list, or a signal or a computed that holds one"),
    (lambda: each(["a"], Drawn()), "given one item.*give the function itself, without calling it"),
    (lambda: each(["a"], row, fallback=Drawn()), "for its fallback=.*given nothing.*give the function itself"),
    (each(signal(False), row), "give a list, or a signal or a computed that holds one"),
    (lambda: when(lambda: True, row), r"to have what it answers followed wrap it, computed\(\.\.\.\)"),
    (lambda: when(True, row), "write component\\(\\) if value else None"),
    (lambda: when(signal(True), Drawn()), "given nothing.*give the function itself, without calling it"),
    (lambda: when(signal(True), row, fallback=Drawn()), "for its fallback=.*give the function itself, without calling it"),
    (each(signal(iter("ab")), row), "gone through only once: give a list"),
    (each(signal({"a"}), row), "a set has no order"),
    (each(signal(lambda: ["a"]), row), r"wrap it, computed\(\.\.\.\)"),
    (each([["a"]], row), r"\['a'\] cannot be hashed.*the keys of a dictionary.*computed\(lambda: cards\(\)\[name\]"),
])
def test_what_is_no_list_no_condition_or_no_component_is_refused_with_what_to_write(wrong, says):
    with pytest.raises((TypeError, ValueError), match=says):
        wrong()


def test_a_condition_runs_its_component_as_it_comes_to_hold_and_not_again_while_it_goes_on():
    level, ran = signal(0), []
    panel = when(level, lambda: ran.append(level.peek()) or "panel")
    assert panel() is None and ran == []
    level.set(4)
    shown = panel()
    assert shown() == "panel"
    level.set(5)
    assert panel() is shown and shown() and ran == [4]
    level.set(0)
    assert panel() is None
    level.set(6)
    assert panel()() == "panel" and panel() is not shown and ran == [4, 6]


def test_the_fallback_of_a_condition_runs_as_it_ceases_to_hold_and_at_the_start_where_it_does_not():
    level, ran = signal(0), []
    panel = when(level, lambda: ran.append("panel") or "panel", fallback=lambda: ran.append("none") or "none")
    shown = panel()
    assert shown() == "none" and repr(shown).startswith("the fallback of when(")
    level.set(0.0)
    assert panel() is shown and ran == ["none"]
    level.set(2)
    assert panel()() == "panel"
    level.set(3)
    level.set(0)
    assert panel()() == "none" and panel() is not shown and ran == ["none", "panel", "none"]


def test_the_fallback_of_a_list_is_its_one_row_while_that_is_empty_and_runs_as_it_comes_to_be():
    items, ran = signal(None), []
    rows = each(items, lambda item: ran.append(item) or item, fallback=lambda: ran.append("none") or "nothing")
    shown, = rows()
    assert shown() == "nothing" and repr(shown).startswith("the fallback of each(Signal(None), ")
    items.set([])
    assert rows() == [shown] and values(rows) and ran == ["none"]
    items.set(["a", None])
    assert values(rows) == ["a", None] and ran == ["none", "a", None]
    items.set([])
    assert values(rows) == ["nothing"] and rows() != [shown] and ran == ["none", "a", None, "none"]
    assert each(None, row)() == [] == each(signal(None), row)() == each([], row)()


def test_a_condition_that_raises_brings_nothing_anew_once_it_holds_again():
    level = signal(1)
    panel = when(computed(lambda: 1 / level() > 0), lambda: "panel")
    shown = panel()
    level.set(0)
    with pytest.raises(ZeroDivisionError):
        panel()
    level.set(2)
    assert panel() is shown


def test_what_a_component_read_runs_it_again_while_the_condition_holds():
    is_open, name = signal(True), signal("a")
    panel = when(is_open, name)
    assert panel()() == "a"
    name.set("b")
    assert panel()() == "b"


def test_a_list_a_condition_and_a_row_say_what_they_are():
    items = signal(["Drums", "Bass"])
    rows = each(items, row)
    assert repr(rows) == "each(Signal(['Drums', 'Bass']), row)"
    assert repr(rows()[1]) == "row 'Bass' of each(Signal(['Drums', 'Bass']), row)"
    panel = when(signal(True), row)
    assert repr(panel) == "when(Signal(True), row)" and repr(panel()) == "the row of when(Signal(True), row)"
    assert len(repr(each(list(range(1000)), row))) < 200 and len(repr(each(["a" * 1000], row)()[0])) < 300


def test_a_row_no_longer_listed_and_a_list_nobody_holds_are_let_go_at_once():
    gc.disable()
    try:
        items = signal(["a", "b"])
        rows = each(items, row)
        first, second = (weakref.ref(each) for each in rows())
        items.set(["b"])
        rows()
        assert first() is None and second() is not None
        del rows
        assert second() is None
    finally:
        gc.enable()


# A list altered in place


@pytest.mark.parametrize("held, alter, says", [
    (["a"], lambda held: held.append("b"), "[*items(), item]"),
    (["a"], lambda held: held.pop(), "[*items(), item]"),
    ({"a": 1}, lambda held: held.update(b=2), "{**items(), name: item}"),
    ({"a"}, lambda held: held.add("b"), "{*items(), item}"),
    (bytearray(b"a"), lambda held: held.append(1), "items() + more"),
    (deque("a"), lambda held: held.append("b"), "deque([*items(), item])"),
])
def test_what_was_altered_in_place_and_is_handed_back_is_refused_and_another_is_taken(held, alter, says):
    items = signal(held)
    count = computed(lambda: len(items()))
    before = count()
    alter(items())
    for _ in range(2):
        with pytest.raises(ValueError, match=f"altered in place.*{re.escape(says)}"):
            items.set(items())
    assert count() == before
    # Equal to the one altered, and a change to whoever read it before.
    items.set(type(held)(held))
    assert count() == len(held) != before
    items.set(items())


@pytest.mark.parametrize("made", [dict, OrderedDict])
@pytest.mark.parametrize("view", [lambda held: held.keys(), lambda held: held.items(), lambda held: held.values()])
def test_a_view_of_a_dictionary_that_was_altered_is_taken_as_another_and_refused_where_it_is_the_one_held(made, view):
    state = made(a=1)
    items = signal(view(state))
    rows, _ = listing(items)
    assert len(values(rows)) == 1
    state["b"] = 2
    with pytest.raises(ValueError, match=r"altered in place.*such as \[\*items\(\)\]"):
        items.set(items())
    items.set(view(state))
    assert len(values(rows)) == 2


def test_a_dictionary_that_is_replaced_has_a_row_for_each_of_its_items_through_a_computed():
    state = signal({"a": 1, "b": 2})
    rows, ran = listing(computed(lambda: state().items()))
    values(rows)
    ran.clear()
    state.set({**state(), "b": 3, "c": 4})
    assert len(values(rows)) == 3 and ran == [("b", 3), ("c", 4)]


def test_a_list_written_again_unaltered_is_no_change():
    pages, ran = [["a"], ["b", "c"]], []
    shown = signal(pages[0])
    count = computed(lambda: ran.append(1) or len(shown()))
    count()
    shown.set(pages[0])
    assert count() == 1 and ran == [1]
    shown.set(pages[1])
    shown.set(pages[1])
    assert count() == 2 and ran == [1, 1]
