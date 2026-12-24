"""``each`` and ``when`` as computeds alone: what is run for a change of the list or the condition, and what is refused."""

import gc
import re
import weakref
from collections import OrderedDict, deque

import pytest

from sigil.signals import Computed, computed, each, signal, when


def listing(items, key=None, reads=lambda item: None):
    """An ``each`` over some items whose component notes what it is handed, and the notes."""
    ran = []

    def component(item):
        ran.append(item)
        reads(item)
        return f"<{item}>"
    return each(items, component, key), ran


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


def test_an_item_known_by_a_key_runs_its_component_again_only_where_it_no_longer_equals_the_one_before():
    items = signal([{"name": "a", "level": 1}, {"name": "b", "level": 2}])
    rows, ran = listing(items, key=lambda item: item["name"])
    values(rows)
    told = []
    reader = computed(lambda: told.append(1) or rows())
    reader()
    ran.clear()
    items.set([dict(item) for item in items()])
    assert values(rows) and reader() and ran == [] and told == [1]
    items.set([{"name": "a", "level": 1}, {"name": "b", "level": 3}])
    first, _ = rows()
    assert values(rows)[1] == "<{'name': 'b', 'level': 3}>" and ran == [{"name": "b", "level": 3}] and rows()[0] is first


def test_a_row_whose_component_read_a_signal_runs_again_when_that_changes_and_no_other_row_does():
    levels = {name: signal(0) for name in "abc"}
    rows, ran = listing(list("abc"), reads=lambda name: levels[name]())
    values(rows)
    ran.clear()
    levels["b"].set(1)
    assert values(rows) and ran == ["b"]


def test_a_key_that_reads_a_signal_is_followed():
    column = signal(0)
    rows, ran = listing([("a", 1), ("b", 1)], key=lambda item: item[column()])
    assert len(values(rows)) == 2
    column.set(1)
    with pytest.raises(ValueError, match="two rows have the key 1"):
        rows()


def test_a_refused_list_leaves_the_rows_as_they_were():
    items = signal(["a", "b"])
    rows, ran = listing(items)
    values(rows)
    before = rows()
    ran.clear()
    for wrong in (["b", "x", "b"], ["x", ["unhashable"]], iter("ab"), {"a", "b"}, 7):
        items.set(wrong)
        with pytest.raises((TypeError, ValueError)):
            rows()
    items.set(["b", "a"])
    assert rows() == before[::-1] and values(rows) and ran == []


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
    (lambda: each(["a"], row, "name"), "the key of each is a function"),
    (lambda: when(lambda: True, row), r"to have what it answers followed wrap it, computed\(\.\.\.\)"),
    (lambda: when(True, row), "write component\\(\\) if value else None"),
    (lambda: when(signal(True), Drawn()), "given nothing.*give the function itself, without calling it"),
    (each(signal(iter("ab")), row), "gone through only once: give a list"),
    (each(signal({"a"}), row), "a set has no order"),
    (each(signal(lambda: ["a"]), row), r"wrap it, computed\(\.\.\.\)"),
    (each([["a"]], row), r"\['a'\] cannot be hashed.*key=lambda item"),
    (each([{"name": []}], row, lambda item: item["name"]), r"\[\], the key of \{'name': \[\]\}, cannot be hashed"),
    (each(signal(["a", "b", "a"]), row), r"two rows have the key 'a'.*by position, each\(range\(count\), component\)"),
])
def test_what_is_no_list_no_condition_or_no_component_is_refused_with_what_to_write(wrong, says):
    with pytest.raises((TypeError, ValueError), match=says):
        wrong()


def test_what_a_key_function_raises_says_of_which_item():
    rows = each(signal([{"name": "a"}, {"nme": "b"}]), row, lambda item: item["name"])
    for _ in range(2):
        with pytest.raises(KeyError, match="name") as raised:
            rows()
        assert raised.value.__notes__ == ["raised by the key= given to each, for the item {'nme': 'b'}"]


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
    rows, ran = listing(computed(lambda: state().items()), key=lambda item: item[0])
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


def test_an_item_replaced_in_a_new_list_runs_its_row_alone_and_one_altered_in_place_runs_none():
    cards = signal([{"name": "a", "on": False}, {"name": "b", "on": False}])
    rows, ran = listing(cards, key=lambda card: card["name"])
    values(rows)
    ran.clear()
    cards()[0]["on"] = True
    cards.set([*cards(), {"name": "c", "on": False}])
    assert len(values(rows)) == 3 and [card["name"] for card in ran] == ["c"]
    ran.clear()
    cards.set([{**card, "on": True} if card["name"] == "b" else card for card in cards()])
    assert values(rows) and ran == [{"name": "b", "on": True}]
