"""Lists and conditions among an element's children: which rows a change of either touches, and which element each row is."""

import contextlib
import gc
import random
from typing import NamedTuple

import pytest

from sigil import _native
from sigil.elements import Tree, box, row, text
from sigil.signals import computed, each, signal, when

from conftest import pixels
from test_elements_live_children import ENDING, Ordered, bar, did, keys, shown

MOVING = dict(transition="opacity 1s linear", starting_style={"opacity": 0}, ending_style={"opacity": 0})


def counted(component):
    """A component that notes what it is handed, and the notes."""
    ran = []

    def noting(*items):
        ran.extend(items or [None])
        return component(*items)
    return noting, ran


# -- how much ---------------------------------------------------------------------------


@pytest.mark.parametrize("count", [3, 200])
def test_adding_an_item_runs_the_component_once_and_mounts_one_element_and_removing_one_runs_none(count):
    names, (component, ran) = signal(list(range(count))), counted(lambda name: bar(height=1))
    tree = shown(box(bar(), each(names, component), key="page"))
    ran.clear()
    work = did(tree, lambda: names.set([0, "new", *range(1, count)]))
    assert ran == ["new"] and (work.stated, work.paired, work.arranged, work.recorded) == (1, 1, 1, 1)
    ran.clear()
    work = did(tree, lambda: names.set(list(range(count))))
    assert ran == [] and (work.stated, work.paired, work.arranged, work.recorded) == (0, 1, 1, 0)
    assert keys(tree, "page") == [None, *range(count)]


@pytest.mark.parametrize("count", [4, 300])
@pytest.mark.parametrize("change, ran, stated, paired", [
    # An element that looks another height up is stated and nothing is paired for it.
    (lambda held: [(0, 2), *held[1:-1], (held[-1][0], 2)], 0, 2, 0),
    (lambda held: [held[-1], *held[1:-1], held[0]], 0, 0, 0),
    (lambda held: [*held[1:], held[0]], 0, 0, 0),
    (lambda held: held[::-1], 0, 0, 0),
    (lambda held: [*held[1:], ("new", 2)], 1, 1, 1),
    (lambda held: [("new", 2), *held, ("newer", 2)], 2, 2, 2),
    (lambda held: [("new", 2), *held[1:-1], (held[-1][0], 2), ("newer", 2)], 2, 3, 2),
])
def test_the_work_of_a_change_of_a_list_is_of_the_rows_that_are_others_however_far_apart(count, change, ran, stated, paired):
    items = signal([(name, 1) for name in range(count)])
    heights = computed(lambda: dict(items()))
    component, notes = counted(lambda name: bar(height=computed(lambda: heights()[name])))
    tree = shown(box(each(computed(lambda: [name for name, _ in items()]), component), key="page"))
    placed = {each.key: each for each in tree.find("page").children}
    notes.clear()
    work = did(tree, lambda: items.set(change(items())))
    assert (len(notes), work.stated, work.paired) == (ran, stated, paired)
    assert [(each.key, each.place.height) for each in tree.find("page").children] == items()
    assert all(tree.find(name) is placed[name] for name, _ in items() if name in placed)


def test_a_reversed_list_keeps_every_mounted_element_runs_nothing_and_states_nothing():
    names, (component, ran) = signal(list(range(20))), counted(lambda name: bar(height=1))
    tree = shown(box(each(names, component), key="page"))
    before = list(tree.find("page").children)
    ran.clear()
    assert did(tree, lambda: names.set(names()[::-1])).stated == 0
    assert ran == [] and tree.find("page").children == before[::-1]


def test_an_equal_item_in_a_new_list_runs_nothing_and_has_the_very_picture_answered_again():
    cards, (component, ran) = signal([("a", 1), ("b", 1)]), counted(lambda card: bar())
    tree = shown(box(each(cards, component)))
    painted = tree.paint()
    ran.clear()
    cards.set([(*card,) for card in map(list, cards())])
    assert tree.paint() is painted and ran == []


@pytest.mark.parametrize("count", [3, 300])
def test_a_changed_entry_under_a_kept_key_states_that_row_alone_and_plays_the_transition_and_not_the_starting_style(count):
    items, layout = signal({name: 1.0 for name in range(count)}), Ordered()
    component, ran = counted(lambda name: bar(height=1, opacity=computed(lambda: items()[name]), **MOVING))
    tree = shown(box(each(items, component)), layout=layout)
    tree.update(0)
    tree.update(5)
    placed = tree.find(1)
    ran.clear()
    layout.orders.clear()
    work = did(tree, lambda: items.set({**items(), 1: 0.5}))
    assert ran == [] and (work.stated, work.paired) == (1, 0) and layout.orders == []
    tree.update(5.5)
    assert tree.find(1) is placed and placed.own["opacity"] == 0.75


def test_a_row_that_read_a_signal_directly_is_described_again_when_it_changes_and_its_neighbours_are_not():
    fills = {name: signal("#101010") for name in "abc"}
    component, ran = counted(lambda name: bar(background=fills[name]()))
    tree = shown(box(each(list("abc"), component)))
    ran.clear()
    work = did(tree, lambda: fills["b"].set("#ff0000"))
    assert ran == ["b"] and (work.stated, work.paired) == (1, 1) and tree.find("b").own["background"] == "#ff0000"


def test_a_condition_does_not_run_its_component_again_while_it_goes_on_holding():
    level, (component, ran) = signal(0.0), counted(lambda: bar("panel"))
    tree = shown(box(when(computed(lambda: level() > 0.8), component), when(level, lambda: bar("any")), key="page"))
    assert keys(tree, "page") == [] and ran == []
    level.set(0.9)
    assert keys(tree, "page") == ["panel", "any"] and len(ran) == 1
    assert did(tree, lambda: level.set(1.0)).stated == 0 and len(ran) == 1
    level.set(0.5)
    assert keys(tree, "page") == ["any"] and len(ran) == 1


# -- who is who -------------------------------------------------------------------------


def test_the_row_that_leaves_is_that_of_the_group_that_lost_its_key_though_another_group_has_it_too():
    left, right = signal(["a", "b"]), signal(["a", "b"])
    tree = shown(box(each([left, right], lambda names: box(each(names, lambda name: bar(**ENDING)))), key="page"))
    tree.update(0)
    first, second = (list(group.children) for group in tree.find("page").children)
    right.set(["b"])
    tree.update(0)
    assert second[0].leaving and not first[0].leaving and tree.find("a") is first[0]
    groups = signal({"one": ["a", "b"], "two": ["a", "b"]})
    tree = shown(box(each(computed(lambda: list(groups())), lambda group: each(
        computed(lambda: groups()[group]), lambda name: bar())), key="page"))
    held = list(tree.find("page").children)
    groups.set({"one": ["b"], "two": ["a", "b"]})
    tree.paint()
    assert tree.find("page").children == held[1:]


@pytest.mark.parametrize("live", [
    lambda shows: each(computed(lambda: ["a"] if shows() else []), lambda name: bar(**MOVING)),
    lambda shows: when(shows, lambda: bar(**MOVING)),
    lambda shows: when(shows, lambda: [bar(**MOVING)]),
    lambda shows: when(shows, lambda: each(["a"], lambda name: bar(**MOVING))),
    lambda shows: when(shows, lambda: computed(lambda: bar(**MOVING))),
])
def test_a_row_and_a_conditions_element_turn_back_when_they_return_while_leaving_with_no_key_of_their_own(live):
    shows = signal(True)
    for described in (live(shows), computed(lambda: live(shows))):
        shows.set(True)
        tree = shown(box(described, key="page"))
        tree.update(0)
        tree.update(2)
        placed, = tree.find("page").children
        shows.set(False)
        tree.update(2)
        tree.update(2.25)
        assert placed.leaving and placed.own["opacity"] == 0.75
        shows.set(True)
        tree.update(2.25)
        assert tree.find("page").children == [placed] and not placed.leaving and placed.own["opacity"] == 0.75
        tree.update(2.375)
        assert placed.own["opacity"] == 0.875
        tree.update(5)
        assert pixels(tree) == pixels(shown(box(bar())))


def test_the_fallback_of_a_list_leaves_as_the_first_row_comes_and_turns_back_where_that_goes_meanwhile():
    names, (nothing, ran) = signal([]), counted(lambda: bar(height=3, **MOVING))
    for described in (lambda: each(names, lambda name: bar(), fallback=nothing),
                      lambda: computed(lambda: each(names(), lambda name: bar(), fallback=nothing))):
        names.set([])
        tree = shown(box(described(), key="page"))
        tree.update(0)
        tree.update(2)
        none, = tree.find("page").children
        assert none.key is None
        names.set(["a"])
        tree.update(2)
        tree.update(2.25)
        assert none.leaving and none.own["opacity"] == 0.75 and tree.find("a")
        names.set([])
        tree.update(2.25)
        assert tree.find("page").children == [none] and not none.leaving
        tree.update(5)
        assert pixels(tree) == pixels(shown(box(bar(height=3))))
    assert len(ran) >= 2


def test_an_element_without_a_key_that_a_plain_computed_answers_again_is_another():
    shows = signal(True)
    tree = shown(box(computed(lambda: bar(**MOVING) if shows() else None), key="page"))
    tree.update(0)
    tree.update(2)
    placed, = tree.find("page").children
    shows.set(False)
    tree.update(2)
    shows.set(True)
    tree.update(2.25)
    assert len(tree.find("page").children) == 2 and placed.leaving


def test_a_row_of_several_elements_turns_back_whole():
    names = signal(["a", "b"])
    tree = shown(box(each(names, lambda name: [bar(**MOVING), bar(height=3, **MOVING)]), key="page"))
    tree.update(0)
    tree.update(2)
    held = list(tree.find("page").children)
    names.set(["b"])
    tree.update(2)
    tree.update(2.5)
    assert [placed.leaving for placed in tree.find("page").children] == [True, True, False, False]
    names.set(["a", "b"])
    tree.paint()
    assert tree.find("page").children == held and not any(placed.leaving for placed in held)


def test_an_element_alone_in_its_row_is_known_by_the_rows_key_and_one_of_several_by_its_own():
    several, names = signal(False), signal(["a", "b"])
    tree = shown(box(each(names, lambda name: [bar(), several() and bar(f"{name} two")]),
                     each(names, lambda name: bar(f"own {name}")), when(several, lambda: bar()), key="page"))
    assert keys(tree, "page") == ["a", "b", "own a", "own b"] and tree.find("a").key == "a"
    kept = tree.find("a")
    several.set(True)
    assert keys(tree, "page") == [None, "a two", None, "b two", "own a", "own b", None]
    assert tree.find("a") is None and kept.key is None and tree.find("a two") and tree.hit_test(5, 5) is tree.find("page")
    several.set(False)
    assert tree.find("a") is kept and tree.hit_test(5, 5) is kept
    names.set(["b"])
    assert tree.find("a") is None and tree.find("b") is tree.find("page").children[0]


def test_a_live_list_and_a_condition_written_inline_go_on_holding_what_they_held():
    names, is_open = signal(["a", "b"]), signal(True)

    def described(swapped):
        lists = [each(names, lambda name: bar(**MOVING)), when(is_open, lambda: bar(height=3, **MOVING)),
                 computed(lambda: bar(height=4, **MOVING))]
        return box(lists[::-1] if swapped else lists, key="page")

    tree = shown(described(False))
    tree.update(0)
    tree.update(5)
    a, b, alarm, last = tree.find("page").children
    # Each is matched with one of its own sort, whatever stands before it.
    assert did(tree, lambda: tree.render(described(True))).stated == 0
    assert tree.find("page").children == [last, alarm, a, b] and alarm.own.get("opacity", 1) == 1


def test_a_list_whose_call_was_left_in_shows_the_same_frames_as_one_that_is_followed():
    names = signal(["a", "b", "c"])

    def card(name):
        return row(bar(width=len(name) * 10), **MOVING)

    followed = shown(box(each(names, card)))
    called = shown(computed(lambda: box(each(names(), card))))
    time = 0
    for written in (["a", "c"], ["c", "a", "dd"], [], ["dd", "a"], ["a", "b", "c"], ["a", "b", "c"], ["cc"]):
        names.set(written)
        for _ in range(3):
            time += 0.4
            for tree in (followed, called):
                tree.update(time)
            assert pixels(followed) == pixels(called)


def test_levels_shown_by_position_keep_every_bar_two_equal_ones_included():
    levels = signal([0.5, 0.5, 0.1])
    tree = shown(row(each(range(3), lambda index: bar(height=5, width=computed(lambda: 10 * levels()[index]), **MOVING)),
                     key="page"))
    held = list(tree.find("page").children)
    assert did(tree, lambda: levels.set([0.5, 0.2, 0.2])).stated == 2
    assert tree.find("page").children == held and [placed.place.width for placed in held] == [5, 2, 2]


def test_an_item_that_holds_signals_moves_with_its_row_never_run_again():
    class Disc:
        def __init__(self):
            self.x = signal(0)

    component, ran = counted(lambda disc: bar(translate_x=disc.x))
    discs = [Disc(), Disc()]
    tree = shown(box(each(discs, component)))
    discs[1].x.set(5)
    tree.paint()
    assert ran == discs and tree.find(discs[1]).own["translate_x"][0] == 5


# -- what a component made of its own -----------------------------------------------------


def pressed(gone_for):
    """A list of rows that each hold a signal of their own, ``b``'s written, and what has it be gone from the list a while."""
    names, held = signal(["a", "b"]), {}

    def component(name):
        if name == "bad":
            raise ValueError("no such row")
        held.setdefault(name, []).append(signal(0))
        return text(computed(lambda count=held[name][-1]: f"{name} {count()}"), **MOVING)

    tree = shown(box(each(names, component), key="page"))
    tree.update(0)
    tree.update(2)
    held["b"][-1].set(5)
    names.set(gone_for)
    return tree, names, held


@pytest.mark.parametrize("meanwhile", [["a"], ["a", "bad"], ["bad"], ["a", ["unhashable"]]])
def test_a_row_shown_all_along_or_still_leaving_as_it_comes_back_keeps_the_signals_its_component_made(meanwhile):
    tree, names, held = pressed(meanwhile)
    placed = tree.root.children[0].children[1]
    if meanwhile == ["a"]:
        tree.update(2.5)
        assert placed.leaving
    else:
        with pytest.raises(RuntimeError, match="no such row|cannot be hashed"):
            tree.update(2.5)
        assert not placed.leaving
    # Another list between, refused or not, which has no such row either.
    names.set([*meanwhile, "c"])
    with contextlib.suppress(RuntimeError):
        tree.update(2.5)
    names.set(["b", "a"])
    tree.update(2.5)
    assert tree.find("b") is placed and placed.shows == "b 5" and len(held["b"]) == 1
    held["b"][0].set(6)
    tree.paint()
    assert placed.shows == "b 6"


def test_a_row_that_looked_up_what_is_refused_is_the_one_it_was_once_that_is_as_before():
    items = signal({"a": 5})
    component, ran = counted(lambda name: bar(height=computed(lambda: items()[name])))
    tree = shown(box(each(items, component), key="page"))
    items.set({"a": "nonsense"})
    with pytest.raises(ValueError, match="'nonsense'"):
        tree.paint()
    ran.clear()
    items.set({"a": 5})
    assert tree.bounds("a")[3] == 5 and ran == []


@pytest.mark.parametrize("around", [lambda rows: rows, lambda rows: when(signal(True), lambda: box(rows, key="group"))])
def test_a_row_that_comes_back_once_its_element_has_gone_starts_over_at_once(around):
    names, shows, (component, ran) = signal(["a", "b"]), signal(True), counted(lambda name: bar())
    rows = each(names, component)
    tree = shown(box(computed(lambda: around(rows) if shows() else None), key="page"))
    ran.clear()
    gc.disable()
    try:
        # The first two go with all that is around them, and the second is not in the list as that returns.
        shows.set(False)
        tree.paint()
        names.set(["a"])
        shows.set(True)
        tree.paint()
        names.set(["a", "b"])
        tree.paint()
        assert ran == ["b"]
        # Nor does an error that is held, with all it came through, have the row be there still.
        names.set(["a", "b", ["b"]])
        with pytest.raises(RuntimeError) as held:
            tree.paint()
        names.set(["a"])
        tree.paint()
        names.set(["a", "b"])
        tree.paint()
        assert ran == ["b", "b"] and held
    finally:
        gc.enable()


# -- equal items ---------------------------------------------------------------------------


def test_equal_items_are_rows_of_their_own_and_the_element_found_by_one_is_the_first():
    names, (component, ran) = signal([*"hello"]), counted(lambda name: bar(**MOVING))
    tree = shown(box(each(names, component), key="page"))
    tree.update(0)
    tree.update(2)
    had = list(tree.find("page").children)
    assert keys(tree, "page") == [*"hello"] and ran == [*"hello"] and tree.find("l") is had[2]
    names.set([*"helo"])
    tree.update(2)
    assert tree.find("page").children == had and [placed.leaving for placed in had] == [False, False, False, True, False]
    names.set([*"hello"])
    tree.update(2.5)
    assert tree.find("page").children == had and not had[3].leaving and ran == [*"hello"]


def test_a_list_described_anew_keeps_the_element_of_each_equal_item_and_takes_one_that_leaves_last():
    names = signal([*"aba"])
    tree = shown(box(computed(lambda: each(names(), lambda name: bar(**MOVING))), key="page"))
    tree.update(0)
    tree.update(2)
    first, middle, last = tree.find("page").children
    names.set([*"ab"])
    tree.update(2)
    assert last.leaving and not first.leaving
    names.set([*"ba"])
    tree.update(2.25)
    assert not first.leaving and last.leaving and [each for each in tree.find("page").children if not each.leaving] == [middle, first]
    names.set([*"baa"])
    tree.update(2.5)
    assert {*tree.find("page").children} == {first, middle, last} and not last.leaving


# -- refused ----------------------------------------------------------------------------


def test_a_list_with_an_item_no_row_is_known_by_is_refused_by_name_and_its_rows_stay_as_they_were():
    names, (component, ran) = signal(["a", "b"]), counted(lambda name: bar(**MOVING))
    tree = shown(box(each(names, component), key="page"))
    tree.update(0)
    tree.update(2)
    before, held = pixels(tree), list(tree.find("page").children)
    names.set(["b", "a", ["b"]])
    with pytest.raises(RuntimeError, match=r"in <box key='page'.*each\(Signal.*\['b'\] cannot be hashed"):
        tree.paint()
    assert tree.find("page").children == held and pixels(tree) == before
    ran.clear()
    names.set(["b", "a"])
    assert keys(tree, "page") == ["b", "a"] and ran == [] and tree.find("page").children == held[::-1]


@pytest.mark.parametrize("wrong, says", [
    (lambda: 1 / 0, "ZeroDivisionError"), (lambda: {"a": 1}, "a child is an element"),
    (lambda: bar(height="nonsense"), "'nonsense'"), (lambda: (bar() for _ in range(2)), "answer a list"),
])
def test_a_component_that_is_refused_names_its_list_and_its_key_and_leaves_the_whole_list(wrong, says):
    names = signal(["a", "b"])
    tree = shown(box(each(names, lambda name: wrong() if name == "bad" else bar(**MOVING)), key="page"))
    tree.update(0)
    tree.update(2)
    before, held = pixels(tree), list(tree.find("page").children)
    names.set(["b", "c", "bad"])
    with pytest.raises((TypeError, ValueError, RuntimeError),
                       match=rf"in <box key='page'.*row 'bad' of each\(Signal\(\['b', 'c', 'bad'\]\).*{says}"):
        tree.paint()
    assert tree.find("page").children == held and not held[0].leaving and pixels(tree) == before
    assert tree.find("c") is None
    names.set(["b", "c"])
    tree.update(2)
    assert tree.find("b") is held[1] and tree.find("c") and tree.find("a") is None and held[0].leaving


# -- kept equals fresh ------------------------------------------------------------------


class Card(NamedTuple):
    name: str
    height: int
    fill: str
    parts: tuple = ()


def written(cards):
    """The same description with nothing live in it."""
    return [drawn(card, [bar(height=1, background=part, **ENDING) for part in card.parts]) for card in cards]


def drawn(card, parts):
    several = card.height > 5
    return [box(parts, padding=1, height=card.height, background=card.fill, **ENDING),
            several and bar(f"{card.name} more", 2, **ENDING)]


def live(cards):
    return drawn(cards, each(cards.parts, lambda part: bar(height=1, background=part, **ENDING)))


def test_a_list_of_equal_items_paints_as_one_made_afresh_after_any_run_of_changes():
    fills = {"a": "#ff0000", "b": "#00ff00", "c": "#0000ff"}
    for seed in range(20):
        pick, now, names = random.Random(seed), 0.0, signal([])

        def described():
            rows = lambda: each(names, lambda name: bar(height=2, background=fills[name], **(ENDING if name != "c" else {})),
                                fallback=lambda: bar(height=5, **ENDING))
            return box(rows() if seed % 2 else computed(lambda: names() is None or rows()), key="page", width=50)
        tree = shown(described())
        for _ in range(12):
            listed = [name for name in names() if pick.random() < 0.8]
            listed[pick.randrange(len(listed) + 1):0] = pick.choices("abc", k=pick.randrange(4))
            names.set(pick.choice([listed, sorted(listed), []]))
            now += pick.choice([0.25, 2])
            tree.update(now)
        tree.update(now + 5)
        assert pixels(tree) == pixels(shown(described())), seed


def test_a_tree_of_lists_paints_as_one_made_afresh_after_any_run_of_changes_and_refusals():
    fills = ["#ff0000", "#00ff00", "#0000ff", "#ffffff"]
    refused = turned = 0
    for seed in range(40):
        pick, now, spare = random.Random(seed), 0.0, "abcdefgh"
        # What is listed, by name, and the card each row looks up.
        names, held, cards = signal([]), {}, []
        inline = seed % 2

        def hold(card):
            held.setdefault(card.name, signal(card)).set(card)

        def described(note):
            follows = each(names, lambda name: live(held[name]()))
            return box(text(note), when(names, lambda: bar("some", 3, **ENDING)), follows, key="page", width=50)
        tree = shown(described("0"))
        for number in range(14):
            listed = list(cards)
            for _ in range(pick.randrange(1, 4)):
                chance = pick.random()
                if chance < 0.4:
                    left = [name for name in spare if name not in {card.name for card in listed}]
                    if left:
                        listed.insert(pick.randrange(len(listed) + 1), Card(pick.choice(left), pick.randrange(4, 9),
                                                                          pick.choice(fills)))
                elif chance < 0.6 and listed:
                    del listed[pick.randrange(len(listed))]
                elif chance < 0.7:
                    pick.shuffle(listed)
                elif listed:
                    place = pick.randrange(len(listed))
                    listed[place] = listed[place]._replace(height=pick.randrange(4, 9), parts=tuple(
                        pick.sample(fills, pick.randrange(4))))
            if cards and listed and pick.random() < 0.25:
                before = tree.paint()
                bad = pick.choice([Card("bad", 5, "nonsense"), listed[-1]._replace(name="z", parts=("nonsense",))])
                for card in (*listed, bad):
                    if card.name not in names():
                        hold(card)
                names.set([card.name for card in (*listed, bad)])
                with pytest.raises((TypeError, ValueError, RuntimeError)):
                    tree.lay_out()
                refused += 1
                assert picture(tree.paint()) == picture(before), (seed, number)
            leaving = {placed for placed in tree._mounted.values() if placed.leaving}
            cards = listed
            for card in cards:
                hold(card)
            names.set([card.name for card in cards])
            if inline and pick.random() < 0.3:
                tree.render(described(str(number)))
            tree.paint()
            turned += sum(not placed.leaving and not placed._released for placed in leaving)
            assert set(keys(tree, "page")) >= {card.name for card in listed if card.height <= 5}
            if pick.random() < 0.5:
                now += 0.25
                tree.update(now)
                continue
            for _ in range(2):
                now += 5
                tree.update(now)
            note = tree.find("page").children[0].shows
            fresh = shown(box(text(note), bar("some", 3) if listed else None, written(listed), key="page", width=50))
            assert picture(tree.paint()) == picture(fresh.paint()), (seed, number)
            assert len(tree) == len(fresh) and not tree._moving
            for placed in tree._walk(tree.root):
                assert placed.key is None or placed.key in fills or tree.find(placed.key) is placed
    assert refused > 50 and turned > 20


def picture(painted):
    return bytes(_native.render_cpu(painted, 100, 100, 1.0, None, True).rgba8())
