"""Live children: a signal or a computed where a child of an element goes, and what the tree does as it changes."""

import gc
import random
import weakref

import pytest

from sigil import _native
from sigil.elements import BoxLayout, Kind, Element, Tree, box, row, rule, text, var
from sigil.signals import computed, each, signal, when

from conftest import pixels
from test_random_trees import HEIGHT, WIDTH, Description, Node, Stacked

ENDING = dict(transition="opacity 1s linear", ending_style={"opacity": 0})
ENTERING = dict(transition="opacity 1s linear", starting_style={"opacity": 0})


def shown(description, width=100, height=100, **declared):
    """A new tree with a description in it, laid out and painted."""
    tree = Tree(width, height, **declared)
    tree.render(description)
    tree.paint()
    return tree


def did(tree, do):
    """The work a tree did for what ``do`` did, once painted."""
    tree.paint()
    before = tree.counts
    do()
    tree.paint()
    return tree.counts - before


def keys(tree, key=None):
    """The keys of what an element holds, or the surface."""
    tree.lay_out()
    return [child.key for child in (tree.root if key is None else tree.find(key)).children]


def bar(key=None, height=10, **declared):
    return box(key=key, height=height, **{"background": "#808080", **declared})


class Ordered(BoxLayout):
    """Boxes that note the key of each element whose children are given to them in order."""

    def __init__(self):
        super().__init__()
        self.orders = []

    def ordered(self, placed):
        self.orders.append(placed.key)
        super().ordered(placed)


# -- what may stand there ----------------------------------------------------------


@pytest.mark.parametrize("value, plain", [
    (lambda: bar("a"), lambda: bar("a")),
    (lambda: "words", lambda: text("words")),
    (lambda: 7, lambda: text(7)),
    (lambda: None, lambda: ()),
    (lambda: True, lambda: ()),
    (lambda: False, lambda: ()),
    (lambda: [], lambda: ()),
    (lambda: (bar(), None, ["b", [bar(height=3)]]), lambda: [bar(), text("b"), bar(height=3)]),
    (lambda: [signal(bar()), computed(lambda: [signal("deep"), None])], lambda: [bar(), text("deep")]),
    (lambda: signal(bar()), lambda: bar()),
    (lambda: {"a": bar(), "b": bar(height=3)}.values(), lambda: [bar(), bar(height=3)]),
])
def test_a_live_child_is_whatever_its_value_is_of_all_a_child_may_be(value, plain, instrument):
    def beside(*children):
        return box(bar(height=5), *children, bar(height=6, background="#ff0000"), key="page")

    fresh = pixels(shown(beside(plain()), font_family=instrument))
    for live in (signal(value()), computed(value)):
        assert pixels(shown(beside(live), font_family=instrument)) == fresh
        assert pixels(shown(row(live), font_family=instrument)) == pixels(shown(row(plain()), font_family=instrument))
        assert pixels(shown(live, font_family=instrument)) == pixels(shown(plain(), font_family=instrument))
    changed = signal(None)
    tree = shown(beside(changed), font_family=instrument)
    changed.set(value())
    assert pixels(tree) == fresh


def test_a_live_child_may_answer_a_view_of_what_it_read_and_no_iterator():
    names = signal(("a", "b"))
    for answers in (lambda: (bar(name) for name in names()), lambda: map(bar, names()), lambda: [iter([bar()])]):
        with pytest.raises(TypeError, match="in <box key='page'.*a child follows Computed.*answer a list"):
            shown(box(computed(answers), key="page"))


def test_a_bare_function_is_refused_saying_how_it_is_followed():
    with pytest.raises(TypeError, match=r"a child is an element, text or a list of them, not .*wrap it, computed\(\.\.\.\)"):
        box(lambda: bar())


def test_elements_with_live_children_are_equal_where_those_are_the_very_same():
    live = computed(lambda: bar())
    assert box(live, "a") == box(live, "a") != box(computed(lambda: bar()), "a")
    assert box(live) != box(bar()) and box(live).children == (live,)


def test_a_tree_measures_what_a_live_child_is_and_follows_nothing():
    tall, runs = signal(10), []
    tree, live = Tree(100, 100), computed(lambda: runs.append(1) or bar(height=tall()))
    assert tree.measure(box(live, width=20)) == (20, 10) and tree.measure(live, 30) == (30, 10)
    tall.set(12)
    assert tree.measure(live, 30) == (30, 12) and len(runs) == 2


# -- when, and how much ------------------------------------------------------------


@pytest.mark.parametrize("rows", [2, 60])
def test_a_condition_that_turns_true_mounts_its_element_and_states_nothing_else_whatever_the_size_of_the_tree(rows):
    is_open = signal(False)
    tree = shown(box([row([bar(width=3) for _ in range(20)], height=1) for _ in range(rows)],
                     computed(lambda: bar("panel") if is_open() else None), key="page"))
    work = did(tree, lambda: is_open.set(True))
    assert (work.stated, work.paired, work.arranged, work.recorded) == (1, 1, 1, 1)
    assert tree.root.children[0].children[-1] is tree.find("panel")
    work = did(tree, lambda: is_open.set(False))
    assert (work.stated, work.paired, work.arranged, work.recorded) == (0, 1, 1, 0) and tree.find("panel") is None


def test_nothing_runs_in_a_write_and_a_value_that_comes_to_the_same_changes_nothing():
    count, runs = signal(1), []
    tree = shown(box(computed(lambda: runs.append(count()) or bar(height=10 if count() > 0 else 20))))
    painted = tree.paint()
    count.set(2)
    count.set(3)
    assert runs == [1]
    assert tree.paint() is painted and runs == [1, 3]


def test_a_question_of_where_something_is_finds_what_a_live_child_has_come_to():
    height = signal(None)
    tree = shown(box(computed(lambda: height() and bar("panel", height()))))
    assert tree.find("panel") is None
    height.set(20)
    assert tree.bounds("panel") == (0, 0, 100, 20)
    height.set(30)
    assert tree.find("panel").place.height == 30 and tree.hit_test(5, 25) is tree.find("panel")


def test_one_live_child_of_a_thousand_that_changes_pairs_one_element_and_sends_no_order():
    fills = [signal("#101010") for _ in range(1000)]
    layout = Ordered()
    tree = shown(box([computed(lambda fill=fill: bar(height=1, background=fill())) for fill in fills]), layout=layout)
    layout.orders.clear()
    work = did(tree, lambda: fills[500].set("#ff0000"))
    assert (work.paired, work.stated, layout.orders) == (1, 1, [])


def test_the_items_a_list_has_in_common_with_the_one_before_are_not_paired():
    items = signal([bar(index, height=1) for index in range(100)])
    tree = shown(box(items, key="list"))
    rest = items()
    assert did(tree, lambda: items.set([*rest[:50], *rest[51:]])).paired == 1
    assert did(tree, lambda: items.set([*rest[:50], bar("new"), bar("newer"), *rest[51:]])).paired == 2
    assert keys(tree, "list") == [*range(50), "new", "newer", *range(51, 100)]
    first, *between, last = items()
    assert did(tree, lambda: items.set([bar("one"), *between, bar("other")])).paired == 2
    assert keys(tree, "list") == ["one", *range(1, 50), "new", "newer", *range(51, 99), "other"]


def test_one_live_child_that_stands_twice_in_a_list_that_changes_keeps_the_elements_of_each():
    twice, height = computed(lambda: bar(height=height())), signal(3)
    items = signal([bar("a"), twice, bar("b"), twice])
    tree = shown(box(items, key="list"))
    _, first, _, second = tree.find("list").children
    for given in ([twice, bar("b"), twice, bar("c")], [twice, twice], [bar("d"), twice, bar("e"), bar("f"), twice]):
        items.set(given)
        tree.paint()
        assert [placed for placed in tree.find("list").children if placed.key is None] == [first, second]
    height.set(4)
    assert first.place.height == second.place.height == 4


def test_several_live_children_of_one_element_that_change_in_one_frame_are_put_in_order_once():
    is_open, layout = signal(False), Ordered()
    tree = shown(box([computed(lambda index=index: bar(index, height=1) if is_open() else None) for index in range(50)],
                     key="page"), layout=layout)
    layout.orders.clear()
    did(tree, lambda: is_open.set(True))
    assert layout.orders == ["page"] and keys(tree, "page") == list(range(50))


def test_a_live_child_in_an_element_let_go_by_another_is_not_read():
    name, runs = signal("a"), []
    inside = computed(lambda: runs.append(name()) or text(name()))
    tree = shown(box(computed(lambda: box(inside) if name() == "a" else None)))
    did(tree, lambda: name.set("b"))
    assert runs == ["a"]


# -- who is who ----------------------------------------------------------------------


def test_a_condition_that_turns_false_plays_the_ending_style_and_the_element_goes_after_it():
    is_open = signal(True)
    tree = shown(box(bar("above"), computed(lambda: bar("panel", **ENDING) if is_open() else None), bar("below"), key="page"))
    tree.update(0)
    panel = tree.find("panel")
    is_open.set(False)
    tree.update(1)
    assert keys(tree, "page") == ["above", "panel", "below"] and panel.leaving and tree.find("panel") is None
    tree.update(1.5)
    assert panel.own["opacity"] == 0.5
    tree.update(2)
    assert keys(tree, "page") == ["above", "below"] and len(tree) == 4 and tree.bounds("below")[1] == 10


def test_a_keyed_element_that_comes_back_while_it_leaves_turns_back_from_where_it_is():
    is_open = signal(True)
    for description in (box(computed(lambda: bar("panel", **ENDING) if is_open() else None)),
                        box(computed(lambda: [inner] if is_open() else None))):
        inner = computed(lambda: bar("panel", **ENDING))
        is_open.set(True)
        tree = shown(description)
        tree.update(0)
        panel = tree.find("panel")
        is_open.set(False)
        tree.update(1)
        tree.update(1.25)
        is_open.set(True)
        assert tree.find("panel") is panel and not panel.leaving and panel.own["opacity"] == 0.75
        tree.update(1.25)
        tree.update(1.375)
        assert panel.own["opacity"] == pytest.approx(0.875)
        tree.update(3)
        assert pixels(tree) == pixels(shown(box(bar())))


def test_two_live_children_never_take_each_others_elements_even_with_the_same_key():
    where = signal("left")
    left, right = (computed(lambda side=side: bar("card") if where() == side else None) for side in ("left", "right"))
    for description in (box(left, right), box(computed(lambda: [left, right]))):
        where.set("left")
        tree = shown(description)
        card = tree.find("card")
        where.set("right")
        assert tree.find("card") is not card and len(tree) == 3


def test_an_empty_live_child_keeps_its_place_between_its_siblings():
    shows = [signal(None) for _ in range(3)]
    tree = shown(box(bar("first"), shows[0], bar("second"), computed(lambda: [shows[1], shows[2]]), key="page"))
    shows[2].set(bar("c"))
    assert keys(tree, "page") == ["first", "second", "c"]
    shows[0].set([bar("a"), bar("b")])
    shows[1].set(bar("d"))
    assert keys(tree, "page") == ["first", "a", "b", "second", "d", "c"]


def test_a_value_of_the_same_kind_and_key_keeps_the_mounted_element_and_plays_its_transition():
    fade = signal(1.0)
    tree = shown(box(computed(lambda: bar(opacity=fade(), transition="opacity 1s linear"))))
    placed = tree.root.children[0].children[0]
    tree.update(0)
    fade.set(0.0)
    tree.update(1)
    tree.update(1.5)
    assert tree.root.children[0].children == [placed] and placed.own["opacity"] == 0.5


def test_an_element_described_again_with_live_children_written_inline_keeps_what_they_held():
    names, runs = signal(["a", "b"]), []

    def described(note):
        return box(text(note), computed(lambda: runs.append(1) or [bar(name, **ENTERING) for name in names()]),
                   computed(lambda: bar(**ENTERING)), key="page")

    tree = shown(described("one"))
    tree.update(0)
    tree.update(2)
    held = list(tree.find("page").children)
    assert did(tree, lambda: tree.render(described("two"))).stated == 1
    assert tree.find("page").children == held and all(placed.own.get("opacity", 1) == 1 for placed in held)
    names.set(["b", "c"])
    assert keys(tree, "page") == [None, "b", "c", None] and tree.find("page").children[1] is held[2] and len(runs) == 3


def test_a_live_child_stays_the_one_it_is_where_others_come_before_it():
    kept = computed(lambda: bar(**ENTERING))
    tree = shown(box(kept, key="page"))
    placed = tree.find("page").children[0]
    tree.render(box(computed(lambda: bar(height=3)), bar(), kept, key="page"))
    assert tree.find("page").children[2] is placed
    tree.render(box(bar(), key="page"))
    assert placed not in tree.find("page").children


def test_what_was_set_on_an_element_outlasts_a_change_of_a_live_child_beside_it_and_not_a_new_description():
    is_open = signal(False)

    def described():
        return box(bar("still"), computed(lambda: bar("panel") if is_open() else None),
                   computed(lambda: box(bar("inside"))))

    tree = shown(described())
    for key in ("still", "inside"):
        tree.find(key).set(background="#ff0000")
    is_open.set(True)
    tree.paint()
    assert tree.find("panel") and tree.find("still").own["background"] == tree.find("inside").own["background"] == "#ff0000"
    tree.render(described())
    assert tree.find("still").own["background"] == tree.find("inside").own["background"] == "#808080"


def test_what_reaches_a_live_childs_elements_from_the_element_they_are_in_reaches_them_when_it_changes():
    is_open, size = signal(True), signal(10)
    live = computed(lambda: [text("a", key="a", height="1em"), bar("b", "2em", **ENDING)] if is_open() else None)
    tree = shown(box(live, font_size=size))
    assert (tree.bounds("a")[3], tree.bounds("b")[3]) == (10, 20)
    size.set(12)
    assert (tree.bounds("a")[3], tree.bounds("b")[3]) == (12, 24)
    leaves = tree.find("b")
    tree.update(0)
    is_open.set(False)
    tree.update(0)
    tree.render(box(live, font_size=5))
    assert leaves.leaving and leaves.place.height == 10


@pytest.mark.parametrize("live", [True, False])
def test_an_element_described_again_takes_what_it_was_told_of_before_what_it_holds_is_described(live):
    """Its new children are never put under a value its signal no longer has, nor glide from it."""
    size, step = signal("red"), signal(0)

    def card():
        coming = [bar("c", 5, background=var("size")),
                  bar("c", var("size")),
                  [bar("c", var("size")), bar("new", var("size"), transition="height 1s linear")]][step()]
        return box(coming, key="card", variables={"size": size})

    def described():
        return box(computed(card) if live else card(), key="page")

    kept = described()
    tree = shown(kept)
    tree.update(0)
    size.set(20)
    step.set(1)
    if not live:
        tree.render(described())
    assert tree.bounds("c")[3] == 20
    size.set(50)
    step.set(2)
    if not live:
        tree.render(described())
    tree.update(1)
    assert (tree.bounds("c")[3], tree.bounds("new")[3]) == (50, 50)


def told_by_a_variable(mode):
    """A variable that is a height and then a colour, and what takes it as the one and then as the other."""
    taken = computed(lambda: bar("b", 5, background=var("x")) if mode() else bar("a", var("x"), **ENDING))
    return box(taken, key="page", variables={"x": computed(lambda: "#ff0000" if mode() else 10)})


def told_by_a_rule(mode):
    """A rule that only a text takes no part of, there as what is of its class becomes a box or a text."""
    return box(computed(lambda: text("words", key="a", classes="c") if mode() else bar("a", classes="c")), key="page",
               stylesheet=computed(lambda: rule(".c", column_count=2) if mode() else None))


def told_by_its_own_values(mode):
    """A kept element that takes the variable for another of its own declarations."""
    return box(box(bar("a", computed(lambda: 5 if mode() else var("x")),
                       background=computed(lambda: var("x") if mode() else "#0000ff"))),
               key="page", variables={"x": computed(lambda: "#ff0000" if mode() else 10)})


@pytest.mark.parametrize("asked", [lambda tree: tree.paint(), lambda tree: tree.find("a"), lambda tree: tree.update(0)])
@pytest.mark.parametrize("described", [told_by_a_variable, told_by_a_rule, told_by_its_own_values])
def test_what_an_element_passes_down_and_what_takes_it_change_together(described, asked, instrument):
    mode = signal(0)
    tree = shown(described(mode), font_family=instrument)
    tree.update(0)
    for now in (1, 0, 1):
        mode.set(now)
        asked(tree)
        tree.update(5 * now)
        tree.update(5 * now + 2)
        assert pixels(tree) == pixels(shown(described(mode), font_family=instrument))


def test_an_element_is_set_to_what_only_the_children_that_are_about_to_come_can_take():
    is_open = signal(False)
    tree = shown(box(computed(lambda: bar("a", 5, background=var("x")) if is_open() else bar("a", var("x"))),
                     key="page", variables={"x": 10}))
    page = tree.find("page")
    is_open.set(True)
    page.set(variables={"x": "#ff0000"})
    assert tree.find("a").own["background"] == "#ff0000" and tree.bounds("a")[3] == 5
    with pytest.raises(TypeError, match="'background' takes a colour"):
        page.set(variables={"x": 10})
    assert tree.find("a").own["background"] == "#ff0000"


def test_what_was_refused_and_is_described_plain_along_with_what_it_is_in_follows_nothing_from_then_on():
    height, plain = signal(5), signal(False)
    tree = shown(box(computed(lambda: bar("a", 7, background=var("x")) if plain() else bar("a", height, width=var("x"))),
                     key="page", variables={"x": 10}))
    height.set("nonsense")
    with pytest.raises(ValueError, match="'nonsense'"):
        tree.paint()
    plain.set(True)
    page = tree.root.children[0]
    page.set(variables={"x": "#ff0000"})
    tree.paint()
    assert tree.bounds("a")[3] == 7
    height.set("nonsense again")
    tree.paint()


def test_an_element_that_follows_nothing_and_refused_a_set_is_stated_along_with_what_it_is_in():
    taken = signal("width")
    tree = shown(box(bar("a", 5), computed(lambda: box(key="b", height=5, **{taken(): var("x")})),
                     key="page", variables={"x": 10}))
    with pytest.raises(ValueError, match="'nonsense'"):
        tree.find("a").set(height="nonsense")
    page = tree.find("page")
    taken.set("background")
    page.set(variables={"x": "#ff0000"})
    assert tree.bounds("a")[3] == 5 and tree.find("b").own.get("background") == "#ff0000"


def test_a_change_that_takes_an_element_and_what_it_holds_together_awaits_all_that_was_refused_in_it():
    mode, fill = signal(0), signal("nonsense")

    def described():
        return box(computed(lambda: [bar("a", 5, background=var("x")), bar("b", 5, background=fill)] if mode()
                            else bar("a", var("x"))),
                   key="page", variables={"x": computed(lambda: "#ff0000" if mode() else 10)})

    tree = shown(described())
    before = pixels(tree)
    mode.set(1)
    # It is what stands there now that is raised, and not what the children about to go would say.
    with pytest.raises(ValueError, match="'nonsense'"):
        tree.paint()
    assert pixels(tree) == before
    fill.set("#00ff00")
    assert pixels(tree) == pixels(shown(described()))


@pytest.mark.parametrize("live", [True, False])
def test_what_is_on_its_way_out_does_not_keep_what_is_described_from_showing(live):
    x, is_open = signal(10), signal(True)

    def described():
        child = box(bar("in", var("x")), key="leaving", **ENDING)
        return box(when(is_open, lambda: child) if live else child if is_open() else None, bar("b"), key="page",
                   variables={"x": x})

    tree = shown(described())
    tree.update(0)
    is_open.set(False)
    if not live:
        tree.render(described())
    tree.update(1)
    leaving = tree.find("page").children[0]
    x.set(20)
    tree.update(1.5)
    assert leaving.leaving and leaving.own["opacity"] == 0.5
    x.set("#ff0000")
    tree.update(1.75)
    assert keys(tree, "page") == ["b"] and len(tree) == 3 and pixels(tree) == pixels(shown(described()))


def test_what_a_live_child_brings_is_under_the_present_values_around_it_however_the_tree_is_asked():
    size, is_open = signal(10), signal(False)
    tree = shown(box(box(when(is_open, lambda: bar("new", var("size"), transition="height 1s linear"))),
                     key="page", variables={"size": size}))
    tree.update(0)
    size.set(50)
    is_open.set(True)
    assert tree.find("new")
    tree.update(1)
    assert tree.bounds("new")[3] == 50


# -- a stylesheet that comes and goes ---------------------------------------------------


def test_a_stylesheet_that_arrives_with_its_subtree_matches_nothing_outside_it_and_is_gone_with_it():
    is_open = signal(False)
    page = [rule(".lit", background="#202020")]
    alarm = [rule(":root", background="#5a1420", **ENDING), rule(".lit", background="#ffffff")]
    tree = shown(box(bar("out", background=None, classes="lit"), computed(lambda: box(
        bar("in", background=None, classes="lit"), key="alarm", stylesheet=alarm) if is_open() else None), stylesheet=page))
    before = pixels(tree)
    is_open.set(True)
    tree.update(0)
    assert [tree.find(key).own.get("background") for key in ("out", "alarm", "in")] == ["#202020", "#5a1420", "#ffffff"]
    inside, held = tree.find("in"), weakref.ref(tree.find("alarm"))
    is_open.set(False)
    tree.update(1)
    assert inside.own["background"] == "#ffffff"
    tree.update(3)
    del inside
    gc.collect()
    assert pixels(tree) == before and held() is None


# -- refused -----------------------------------------------------------------------------


def test_a_refusal_deep_in_a_live_child_leaves_every_element_the_one_it_was_and_the_picture_as_it_was():
    step = signal(0)

    @computed
    def held():
        """An earlier element that loses a child, one that is another colour, and a later one with a wrong grandchild."""
        now = step()
        return [box(None if now else bar("lost", **ENDING), bar("turned", rotate=now), key="earlier", padding=now),
                None if now else bar("dropped", 4),
                text(f"step {now}", key="words"),
                box(box(bar("deep", height="nonsense" if now == 1 else 5 + now)), key="later")]

    tree = shown(box(held, key="page"))
    tree.update(0)
    before, mounted = pixels(tree), {key: tree.find(key) for key in ("lost", "dropped", "turned", "words", "deep", "later")}
    step.set(1)
    with pytest.raises(ValueError, match="in <box key='page'.*a child follows Computed.*'nonsense'"):
        tree.paint()
    assert {key: tree.find(key) for key in mounted} == mounted and pixels(tree) == before
    assert keys(tree, "earlier") == ["lost", "turned"] and not mounted["lost"].leaving and len(tree) == 10
    assert did(tree, lambda: None).stated == 0
    step.set(2)
    tree.update(1)
    assert mounted["lost"].leaving and tree.find("dropped") is None and tree.find("deep") is mounted["deep"]
    tree.update(3)
    assert pixels(tree) == pixels(shown(box(box(bar(rotate=2), padding=2), text("step 2"), box(box(bar(height=7))))))


def test_an_element_that_came_back_in_a_refused_change_goes_on_leaving():
    step = signal(0)
    tree = shown(box(computed(lambda: None if step() == 1 else [bar("panel", **ENDING),
                                                                step() == 2 and bar("bad", "nonsense")]), key="page"))
    tree.update(0)
    panel = tree.find("panel")
    step.set(1)
    tree.update(0)
    tree.update(0.5)
    step.set(2)
    with pytest.raises(ValueError, match="'nonsense'"):
        tree.update(0.5)
    assert panel.leaving and tree.find("panel") is None and panel.own["opacity"] == 0.5
    tree.update(0.75)
    assert panel.own["opacity"] == 0.25
    step.set(3)
    assert tree.find("panel") is panel and not panel.leaving
    step.set(1)
    tree.update(1)
    tree.update(5)
    assert keys(tree, "page") == []


def test_what_an_element_follows_it_follows_still_after_a_refused_change():
    step, fill, wide = signal(0), signal("#ff0000"), signal(20)
    tree = shown(box(computed(lambda: [bar("card", background=fill, width=wide if step() else 10),
                                       bar(height="nonsense" if step() == 1 else 1)]), key="page"))
    fill.set("#00ff00")
    step.set(1)
    with pytest.raises(ValueError, match="'nonsense'"):
        tree.paint()
    tree.paint()
    assert (tree.find("card").own["background"], tree.bounds("card")[2]) == ("#00ff00", 10)
    # What only the refused part follows has it tried again, and what is refused as it was is not raised again.
    wide.set(30)
    assert tree.bounds("card")[2] == 10
    fill.set("#0000ff")
    tree.lay_out()
    assert tree.find("card").own["background"] == "#0000ff"
    step.set(2)
    assert tree.bounds("card")[2] == 30


def test_a_computed_that_raises_is_named_with_the_element_it_stands_in_and_leaves_its_children():
    count = signal(1)
    tree = shown(box(computed(lambda: [computed(lambda: bar("card", height=10 / count()))]), key="page"))
    before = pixels(tree)
    count.set(0)
    with pytest.raises(RuntimeError, match="in <box key='page'.*a child follows Computed.*ZeroDivisionError") as raised:
        tree.bounds("card")
    assert isinstance(raised.value.__cause__, ZeroDivisionError) and str(raised.value).count("a child follows") == 1
    assert tree.bounds("card")[3] == 10 and pixels(tree) == before
    count.set(2)
    assert tree.bounds("card")[3] == 5


@pytest.mark.parametrize("came", [
    lambda count: computed(lambda: bar("new", 10 / count())),
    lambda count: box(computed(lambda: [computed(lambda: bar("new", 10 / count()))])),
    lambda count: bar("new", computed(lambda: 10 / count())),
    lambda count: bar("new", computed(lambda: 10 if count() else "nonsense")),
    lambda count: box(bar(), when(count, lambda: None), bar("new", computed(lambda: 10 / count()))),
])
def test_what_came_and_was_refused_is_tried_again_when_what_it_follows_changes(came):
    is_open, count = signal(False), signal(0)
    tree = shown(box(bar("old"), computed(lambda: is_open() and came(count)), key="page"))
    is_open.set(True)
    with pytest.raises((RuntimeError, ValueError), match="ZeroDivisionError|'nonsense'"):
        tree.paint()
    # It is not tried again while nothing changes.
    tree.paint()
    assert tree.find("new") is None and tree.bounds("old")[3] == 10
    is_open.set(False)
    tree.paint()
    count.set(1)
    assert did(tree, lambda: None).paired == 0 and tree.find("new") is None
    count.set(0)
    is_open.set(True)
    with pytest.raises((RuntimeError, ValueError)):
        tree.paint()
    count.set(1)
    assert tree.bounds("new")[3] == 10
    assert did(tree, lambda: count.set(2)).paired <= 2


def a_kept_row_that_raised():
    items, height = signal(["a", "b", "c"]), signal(10)

    def component(name):
        return bar(name, 30 / (height() - 5) if name == "b" else 5)

    return (lambda: box(each(items, component), key="page"), lambda: (items.set(["c", "b", "a", "d"]), height.set(5)),
            lambda tree: height.set(20))


def a_signal_that_a_kept_element_begins_to_follow():
    step, height = signal(0), signal("nonsense")
    return (lambda: box(computed(lambda: bar("card", height if step() else 5))), lambda: step.set(1),
            lambda tree: height.set(20))


def a_variable_of_an_element_that_came_around_the_refused_one():
    is_open, height = signal(False), signal("nonsense")
    return (lambda: box(computed(lambda: is_open() and box(bar("in", var("height")), key="around",
                                                           variables={"height": height}))),
            lambda: is_open.set(True), lambda tree: height.set(20))


def a_variable_of_the_element_the_live_child_stands_in(mend):
    is_open, height = signal(False), signal("nonsense")
    child = computed(lambda: is_open() and bar("in", var("height")))

    def described(value=height):
        return box(child, key="page", variables={"height": value})

    return (described, lambda: is_open.set(True),
            {"written": lambda tree: height.set(20),
             "set": lambda tree: (height.set(20), tree.find("page").set(variables={"height": 20})),
             "described": lambda tree: (height.set(20), tree.render(described(20)))}[mend])


@pytest.mark.parametrize("given", [
    a_kept_row_that_raised, a_signal_that_a_kept_element_begins_to_follow,
    a_variable_of_an_element_that_came_around_the_refused_one,
    lambda: a_variable_of_the_element_the_live_child_stands_in("written"),
    lambda: a_variable_of_the_element_the_live_child_stands_in("set"),
    lambda: a_variable_of_the_element_the_live_child_stands_in("described"),
])
def test_a_refused_change_is_taken_once_whatever_was_in_its_way_is_mended(given):
    described, refused, mend = given()
    tree = shown(described())
    before = pixels(tree)
    refused()
    with pytest.raises((ValueError, RuntimeError), match="'nonsense'|ZeroDivisionError"):
        tree.paint()
    assert pixels(tree) == before
    mend(tree)
    fresh = shown(described())
    assert pixels(tree) == pixels(fresh) and len(tree) == len(fresh)


@pytest.mark.parametrize("given", [
    lambda value: (value, None), lambda value: (bar("a", value), None), lambda value: (computed(lambda: bar("a", value())), None),
    lambda value: (value, bar("b")),
])
def test_a_value_that_is_refused_is_refused_of_a_description_that_comes_to_it_and_shown_by_one_after_it_is_mended(given):
    """A kept tree does not take the children or the value it had for those its signal has."""
    height = signal(5)
    live, beside = given(height)
    whole = live is height
    good, bad, mended = (bar("a"), bar("a", "nonsense"), bar("a", 7)) if whole else (5, "nonsense", 7)
    height.set(good)

    def described(words):
        return box(text(words), box(live, beside, key="page"))

    tree = shown(described("one"))
    height.set(bad)
    with pytest.raises(ValueError, match="'nonsense'"):
        tree.paint()
    # What holds it is as it was described, and is passed over.
    tree.render(described("two"))
    with pytest.raises(ValueError, match="'nonsense'"):
        tree.paint()
    tree.paint()
    with pytest.raises(ValueError, match="'nonsense'"):
        tree.render(box(text("two"), box(live, beside, key="page", padding=1)))
    assert tree.root is None
    height.set(mended)
    tree.render(described("two"))
    assert tree.bounds("a")[3] == 7
    height.set(bad)
    with pytest.raises(ValueError, match="'nonsense'"):
        tree.paint()
    height.set(mended)
    tree.render(box(text("two"), box(live, beside, key="page", padding=1)))
    assert tree.bounds("a")[3] == 7 and not tree._refused


def test_what_goes_on_being_refused_is_raised_once_and_again_when_it_is_written_or_refused_for_another_reason():
    child, fill, height = signal(bar("a")), signal("#ff0000"), signal("nonsense")
    tree = shown(box(child, bar("beside", background=fill), key="page"))
    child.set(bar("a", height))
    with pytest.raises(ValueError, match="'nonsense'"):
        tree.paint()
    for colour in ("#00ff00", "#0000ff"):
        fill.set(colour)
        tree.paint()
        assert tree.find("beside").own["background"] == colour and tree.bounds("a")[3] == 10
    height.set("rubbish")
    with pytest.raises(ValueError, match="'rubbish'"):
        tree.paint()
    child.set(bar("a", "rubbish"))
    with pytest.raises(ValueError, match="'rubbish'"):
        tree.paint()
    assert did(tree, lambda: None).stated == 0
    child.set(bar("a", 20))
    assert tree.bounds("a")[3] == 20 and not tree._refused


def test_what_is_refused_in_one_pass_is_raised_together_and_each_that_is_not_shows():
    first, second, third = signal(1), signal(1), signal(1)
    tree = shown(box(computed(lambda: bar("a", first())), bar("b", second), computed(lambda: bar("c", third()))))
    first.set("nonsense")
    second.set("rubbish")
    third.set(7)
    with pytest.raises(ValueError) as raised:
        tree.paint()
    assert all(word in "".join([str(raised.value), *raised.value.__notes__]) for word in ("nonsense", "rubbish"))
    assert [tree.bounds(key)[3] for key in "abc"] == [1, 1, 7]


def test_a_live_child_that_goes_awaits_nothing():
    is_open, count, runs = signal(True), signal(0), []
    inside = signal(None)
    tree = shown(box(computed(lambda: box(inside) if is_open() else None)))
    inside.set(computed(lambda: runs.append(1) or bar(height=10 / count())))
    with pytest.raises(RuntimeError):
        tree.paint()
    is_open.set(False)
    tree.paint()
    count.set(1)
    assert did(tree, lambda: None).paired == 0 and runs == [1]


def test_a_refusal_as_a_live_child_is_first_mounted_leaves_the_tree_to_be_described_again():
    height = signal("nonsense")
    tree = Tree(100, 100)
    with pytest.raises(ValueError, match="in <box key='page'.*a child follows Computed"):
        tree.render(box(computed(lambda: bar("card", height())), key="page"))
    assert tree.root is None and len(tree) == 0
    height.set(5)
    tree.render(box(computed(lambda: bar("card", height()))))
    assert tree.bounds("card")[3] == 5


def test_a_refused_description_leaves_nothing_following_what_it_did_even_while_the_error_is_held():
    fill, other, runs = signal("#ff0000"), signal("#00ff00"), []
    tree = shown([box(key="a", height=5, background=fill), computed(lambda: runs.append(fill()) or bar())])
    with pytest.raises(ValueError, match="'nonsense'") as held:
        tree.render([box(key="a", height=5, background=other), computed(lambda: runs.append(fill()) or bar()),
                     bar(height="nonsense")])
    ran = len(runs)
    tree.render(bar("b"))
    fill.set("#0000ff")
    other.set("#0000ff")
    assert did(tree, lambda: None).stated == 0 and len(runs) == ran and held.value


def test_one_live_child_refused_does_not_keep_another_from_changing():
    first, second = signal(1), signal(1)
    tree = shown(box(computed(lambda: bar("a", first())), computed(lambda: bar("b", second())), key="page"))
    first.set("nonsense")
    second.set(7)
    with pytest.raises(ValueError):
        tree.lay_out()
    assert tree.bounds("b")[3] == 7 and tree.bounds("a")[3] == 1


def test_a_change_that_was_cut_short_is_taken_when_the_tree_is_next_asked():
    class Halting(Kind):
        name = "halting"
        measured = True
        halt = True

        def depends(self, placed):
            if self.halt:
                raise KeyboardInterrupt

        def measure(self, placed, *room):
            return (5, 5)

    halting, is_open = Halting(), signal(False)
    tree = shown(box(computed(lambda: [bar("a", 1 + is_open()), is_open() and Element(halting, key="late")]), key="page"))
    is_open.set(True)
    with pytest.raises(KeyboardInterrupt):
        tree.paint()
    assert tree.root.children[0].children[0].element.declared["height"] == 1 and len(tree) == 3
    halting.halt = False
    assert keys(tree, "page") == ["a", "late"]


# -- let go ------------------------------------------------------------------------------


def test_what_leaves_follows_nothing_and_what_is_let_go_is_kept_alive_by_nothing():
    is_open, word, runs = signal(True), signal("a"), []
    inside = computed(lambda: runs.append(word()) or text(word()))
    tree = shown(box(computed(lambda: box(inside, key="panel", **ENDING) if is_open() else None)))
    tree.update(0)
    gone = weakref.ref(tree.find("panel"))
    is_open.set(False)
    tree.update(1)
    word.set("b")
    tree.update(1.5)
    assert runs == ["a"] and gone().leaving
    is_open.set(True)
    assert tree.find("panel") is gone() and gone().children[0].shows == "b"
    is_open.set(False)
    tree.update(2)
    tree.update(4)
    gc.collect()
    assert gone() is None
    word.set("c")
    tree.paint()
    assert runs == ["a", "b"]
    dropped = weakref.ref(tree)
    del tree
    gc.collect()
    assert dropped() is None


# -- kept equals fresh -----------------------------------------------------------------------


class Live(Description):
    """A random description in which some of the children stand in live children, one in another among them."""

    def __init__(self, seed, layout):
        self.present, self.plain = False, layout is BoxLayout
        super().__init__(seed, layout)

    def node(self, depth):
        found = super().node(depth)
        if found.kind == "row" and self.random.random() < 0.2:
            found.declared["stylesheet"] = self.random.choice(self.PAINT["stylesheet"])
        if self.random.random() < 0.2:
            found.declared.update(transition="opacity 1s linear", ending_style={"opacity": 0})
        if depth < 3 and self.random.random() < 0.4:
            return self.live(found, depth)
        return found

    def live(self, *held):
        """A node that is a live child, kept from one description to the next or written anew in each."""
        held, depth = list(held[:-1]), held[-1]
        self.named += 1
        node = Node("live", f"live {self.named}", held=held + [self.node(depth + 1) for _ in range(self.random.randrange(2))])
        node.shows, node.move = signal(0), None
        if self.random.random() < 0.5:
            node.move = self.answering(node)
        return node

    def answering(self, node):
        def answer():
            node.shows()
            found = [self.element(each) for each in node.held]
            return found if len(found) != 1 or node.named_alone else found[0]
        node.named_alone = self.random.random() < 0.5
        return computed(answer)

    def element(self, node):
        if node.kind == "live":
            if self.present:
                return [self.element(each) for each in node.held]
            return self.answering(node) if node.move is None else node.move
        found = super().element(node)
        # Some stand without a key, and are matched by their kind.
        return found if self.keyed(node) else self.unkeyed(node)

    @staticmethod
    def keyed(node):
        return int(node.key.split()[1]) % 3 > 0

    def unkeyed(self, node):
        kept, node.key = node.key, None
        try:
            return super().element(node)
        finally:
            node.key = kept

    def within(self, nodes):
        """Every list among some nodes that is not in a live child of theirs, and the live children there."""
        lists, lives, left = [nodes], [], [nodes]
        while left:
            for node in left.pop():
                if node.kind == "live":
                    lives.append(node)
                elif node.kind in ("box", "row"):
                    lists.append(node.held)
                    left.append(node.held)
        return lists, lives

    def lives(self):
        found, left = [], [self.nodes]
        while left:
            inside = self.within(left.pop())[1]
            found += inside
            left += [node.held for node in inside]
        return found

    def keys(self, nodes):
        """The keys of the nodes in some, however deep."""
        found = []
        for node in nodes:
            if node.kind != "live" and self.keyed(node):
                found.append(node.key)
            found += self.keys(node.held)
        return found

    def alter(self, nodes):
        """Changes a thing or two of some nodes, and answers what puts them back."""
        lists = self.within(nodes)[0]
        before = [(listed, list(listed), [dict(node.declared) for node in listed]) for listed in lists]
        for _ in range(self.random.randrange(1, 4)):
            listed = self.random.choice(lists)
            chance = self.random.random()
            if chance < 0.3 and len(listed) < 5:
                listed.insert(self.random.randrange(len(listed) + 1), self.node(1))
            elif chance < 0.6 and listed:
                del listed[self.random.randrange(len(listed))]
            elif chance < 0.7:
                self.random.shuffle(listed)
            elif listed and (node := self.random.choice(listed)).kind != "live":
                name = self.random.choice(list(self.choices))
                node.declared[name] = self.random.choice(self.choices[name])

        def back():
            for listed, nodes, declared in before:
                listed[:] = nodes
                for node, stated in zip(nodes, declared):
                    node.declared.clear()
                    node.declared.update(stated)
        return back

    def forget(self, nodes):
        """What was set on elements that were described again is taken back."""
        gone = set(self.keys(nodes))
        self.done = [(key, stated) for key, stated in self.done if key not in gone]

    def tree(self, family):
        made = Tree(WIDTH, HEIGHT, layout=self.layout(), font_family=family, font_size=10, background="#101820")
        self.describe(made)
        for key, stated in self.done:
            made.find(key).set(**stated)
        return made

    def afresh(self, family):
        self.present = True
        try:
            return self.tree(family)
        finally:
            self.present = False


def picture(tree):
    return bytes(_native.render_cpu(tree.paint(), WIDTH, HEIGHT, 1.0, None, True).rgba8())


@pytest.mark.parametrize("layout", [BoxLayout, Stacked])
def test_a_tree_with_live_children_paints_as_one_made_afresh_after_any_run_of_writes_and_refusals(layout, instrument):
    written = refused = left = 0
    for seed in range(60):
        described = Live(seed, layout)
        pick, live, now = described.random, described.tree(instrument), 0.0
        for number in range(16):
            chance, lives = pick.random(), described.lives()
            if chance < 0.45 and lives:
                node, written = pick.choice(lives), written + 1
                described.forget(node.held)
                described.alter(node.held)
                described.forget(node.held)
                node.shows.set(node.shows() + 1)
            elif chance < 0.65 and lives:
                node, before = pick.choice(lives), picture(live)
                back = described.alter(node.held)
                bad = Node("box", "node 1000000", {"rotate": "nonsense" if pick.random() < 0.5 else "1deg",
                                                   ("height" if layout is BoxLayout else "nonsense"): "nonsense"})
                pick.choice(described.within(node.held)[0]).append(bad)
                node.shows.set(node.shows() + 1)
                with pytest.raises((TypeError, ValueError, RuntimeError), match="nonsense"):
                    live.lay_out()
                back()
                refused += 1
                assert picture(live) == before, (seed, number)
                described.forget(node.held)
                node.shows.set(node.shows() + 1)
            elif chance < 0.75:
                described.alter(described.nodes)
                described.done.clear()
                described.describe(live)
            elif keys := described.keys(described.nodes):
                key = pick.choice(keys)
                if not live.find(key).leaving:
                    stated = described.restated(["background", "color", "border_color", "translate_x", "font_size"])
                    live.find(key).set(**stated)
                    described.done.append((key, stated))
            left += sum(placed.leaving for placed in live._mounted.values())
            if pick.random() < 0.4:
                now += 0.25
                live.update(now)
            else:
                for _ in range(2):
                    now += 5
                    live.update(now)
                fresh = described.afresh(instrument)
                assert picture(live) == picture(fresh), (seed, number)
                assert len(live) == len(fresh) and not live._moving, (seed, number)
                assert {placed.key for placed in live._walk(live.root)} == {placed.key for placed in fresh._walk(fresh.root)}
                assert all(live.find(placed.key) is placed for placed in live._walk(live.root) if placed.key is not None)
    assert written > 200 and refused > 100 and left > 50
