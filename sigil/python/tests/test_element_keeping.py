"""What a tree keeps from one frame to the next: a kept tree shows what one made afresh does, with less work."""

import math
import re
from dataclasses import dataclass
from functools import partial

import numpy
import pytest

from sigil import Graphics
from sigil.elements import (BoxLayout, Counts, Tree, Element, Kind, Layout, Place, Shadow, Stylesheet, box, canvas,
                            grid, image, paint, row, rule, span, text, var)
from sigil.elements import selector, style, stylesheet as stylesheets

from conftest import GAUGE, Lamp, boxed, each_shown, pixels


def test_describing_again_keeps_what_did_not_change():
    tree = Tree(200, 100)

    def described(order, wide):
        return row((box(key=name, width=40 if name == wide else 20, height=10) for name in order))

    tree.render(described("abc", "a"))
    placed = {name: tree.find(name) for name in "abc"}
    assert [tree.bounds(name)[0] for name in "abc"] == [0, 40, 60]

    tree.render(described("cab", "b"))
    # The same three, moved and restyled, not three new ones.
    assert {name: tree.find(name) for name in "abc"} == placed
    assert [tree.bounds(name)[0] for name in "cab"] == [0, 20, 40]
    assert tree.bounds("a")[2] == 20 and tree.bounds("b")[2] == 40

    tree.render(described("b", "b"))
    assert tree.find("b") is placed["b"] and tree.find("a") is None
    # The surface, the row and one box.
    assert len(tree) == 3

    # Children without keys keep their place by kind and order.
    tree.render(box(text("one"), box(), text("two")))
    first = tree.root.children[0].children
    tree.render(box(text("one"), text("three")))
    second = tree.root.children[0].children
    assert second[0] is first[0] and second[1] is first[2] and len(tree) == 4


def test_siblings_given_one_key_are_matched_in_order_among_themselves():
    from sigil.reconcile import pair

    def who(child):
        key, kind, _ = child
        return (False, kind) if key is None else (True, key)

    # Each old child is (key, kind, name); each new one is (key, kind), and is paired with the name of the old.
    table = {
        ("a1 a2", "a a"): (["a1", "a2"], []),
        ("a1 a2", "a"): (["a1"], ["a2"]),
        ("a1 b a2", "b a a"): (["b", "a1", "a2"], []),
        ("a1", "a a"): (["a1", None], []),
        ("a1 x a2", "a x a"): (["a1", "x", "a2"], []),
    }
    def children(written):
        return [(None if name == "x" else name[0], "box", name) for name in written.split()]
    answered = {}
    for old, new in table:
        was, left = pair(children(old), [(None if name == "x" else name, "box") for name in new.split()], who,
                         lambda child: who((*child, None)))
        answered[old, new] = ([None if child is None else child[2] for child in was], [child[2] for child in left])
    assert answered == table
    # Keys are compared as Python compares them, so 1, 1.0 and True are one key.
    was, left = pair([(1, "box", "one"), (True, "box", "true")], [(1.0, "box"), (1, "box")], who,
                     lambda child: who((*child, None)))
    assert ([child[2] for child in was], left) == (["one", "true"], [])

    # So a description that gives one key twice is the same elements when described again, each its own.
    tree = Tree(100, 50)
    described = lambda second: [box(key=1, width=1, height=1), box(key=second, width=2, height=2)]
    tree.render(described(1))
    first = list(tree.root.children)
    before = tree.counts
    tree.render(described(True))
    assert tree.root.children == first and tree.counts - before == Counts()
    assert [placed.place.width for placed in first] == [1, 2]


def test_a_render_that_raises_wherever_it_raises_leaves_nothing_mounted_and_the_next_starts_afresh():
    class Fragile(Kind):
        name = "fragile"
        measured = True

        def depends(self, placed):
            if placed.key == "new":
                raise RuntimeError("depends")

        def measure(self, placed, known_width, known_height, width, height):
            return (1.0, 1.0)

    class Refusing(BoxLayout):
        def __init__(self, where):
            super().__init__()
            self.where = where

        def mounted(self, placed):
            super().mounted(placed)
            if self.where == "mounted" and placed.key == "new":
                raise RuntimeError("mounted")

        def released(self, placed):
            super().released(placed)
            # Every element let go raises, those let go after the render failed among them.
            if self.where == "released":
                raise RuntimeError("released")

    failing = {
        "the description": ([box(key="kept"), object()], TypeError),
        "stating": ([box(key="kept"), box(width="wide")], ValueError),
        "the layout's mounted": ([box(key="kept"), box(key="new")], RuntimeError),
        "the layout's released": ([box(key="kept")], RuntimeError),
        "a kind's depends": ([box(key="kept"), Element(Fragile(), key="new")], RuntimeError),
    }
    answered = {}
    for where, (description, refusal) in failing.items():
        layout = Refusing(where.removeprefix("the layout's "))
        tree = Tree(100, 50, layout=layout)
        tree.render([box(key="kept"), box(box(key="gone"), key="gone")])
        tree.paint()
        with pytest.raises(refusal):
            tree.render(description)
        left = (len(tree), tree.root, tree.find("kept"), len(layout._boxes))
        layout.where = None
        tree.render(box(key="again", width=5, height=5, background="#ff0000"))
        answered[where] = (left, tree.bounds("again"), len(layout._boxes) - len(tree), pixels(tree).pixel(2, 2))
    assert answered == {where: ((0, None, None, 1), (0, 0, 5, 5), 1, (255, 0, 0, 255)) for where in failing}


def test_a_tree_counts_the_work_it_does():
    tree = Tree(200, 100)
    assert tree.counts == Counts()
    tree.render(row((box(text(name), key=name, padding=4) for name in "abc"), gap=8))
    # The surface, the row, three boxes and a text in each.
    assert len(tree) == 8

    # A first render states every element once.
    assert tree.counts == Counts(stated=8)

    # Laying out twice with nothing changed in between arranges once.
    before = tree.counts
    tree.lay_out()
    tree.lay_out()
    assert tree.counts - before == Counts(arranged=1)

    # A first paint records every element that draws something of its own, which the three texts do, and paints nothing it kept.
    before = tree.counts
    tree.paint()
    assert tree.counts - before == Counts(recorded=3)


CARDS = [rule(":root", font_size="12pt"), rule(".card", padding="0.5em", gap="0.25rem", background="#203040"),
         rule(".title", font_size="1.5em", font_weight=700)]


def cards(titles={}, **first):
    """Three cards in a row, styled by ``CARDS``, titled as ``titles`` says, the first declaring ``first`` too."""
    return row((box(text(titles.get(name, f"Card {name}"), classes="title"), text("body", letter_spacing="0.1em"),
                    key=name, classes="card", width="6rem", **(first if name == "a" else {}))
                for name in "abc"), gap=8)


def test_a_description_equal_to_the_last_states_nothing_again_and_arranges_nothing():
    tree = Tree(400, 200, stylesheet=CARDS)
    tree.render(cards())
    tree.lay_out()
    placed = [tree.find(name) for name in "abc"]
    where = [tree.bounds(name) for name in "abc"]

    before = tree.counts
    tree.render(cards())
    tree.lay_out()
    assert tree.counts - before == Counts()
    assert [tree.find(name) for name in "abc"] == placed and [tree.bounds(name) for name in "abc"] == where


def test_of_a_description_that_changes_one_element_only_that_element_is_stated():
    tree = Tree(400, 200, stylesheet=CARDS)
    tree.render(cards())
    tree.lay_out()

    # A fill reaches nothing in the card, and moves nothing.
    before = tree.counts
    tree.render(cards(background="#ff0000"))
    tree.lay_out()
    assert tree.counts - before == Counts(paired=6, stated=1)
    assert tree.find("a").own["background"] == "#ff0000"

    # The card that was red is described without its fill again, and one text in the next is other text,
    # which is measured anew and so laid out.
    before = tree.counts
    tree.render(cards({"b": "Card B"}))
    tree.lay_out()
    assert tree.counts - before == Counts(paired=8, stated=2, arranged=1)
    assert (tree.find("b").children[0].text.text, tree.find("a").own["background"]) == ("Card B", "#203040")


def test_the_very_element_mounted_given_again_is_passed_over_with_everything_in_it(monkeypatch):
    compared = []
    alike = Element._alike
    monkeypatch.setattr(Element, "_alike", lambda one, other: compared.append(other) or alike(one, other))
    held = box(text("Card", classes="title"), text("body"), key="held", classes="card")
    tree = Tree(400, 200, stylesheet=CARDS)
    tree.render([held, text("one", key="other")])

    # Another part of the description changed; the held element and what it holds are not looked into.
    compared.clear()
    before = tree.counts
    tree.render([held, text("two", key="other")])
    assert tree.counts - before == Counts(paired=2, stated=1)
    assert not {id(element) for element in compared} & {id(held), *(id(child) for child in held.children)}

    # An element in it stated anew is brought back to what the very same element describes.
    body = tree.find("held").children[1]
    body.set(content="changed", color="#ff0000")
    tree.render([held, text("two", key="other")])
    assert (body.element is held.children[1], body.shows, body.color) == (True, "body", "#000000")


class Level:
    """A value of a declaration that says what it was compared with, and refuses to be when ``number`` is ``None``."""

    compared = []

    def __init__(self, number):
        self.number = number

    def __eq__(self, other):
        Level.compared.append((self.number, other.number))
        if self.number is None or other.number is None:
            raise ValueError("no answer")
        return self.number == other.number


def test_a_part_described_again_as_it_is_mounted_is_not_gone_through(monkeypatch):
    compared = []
    alike = Element._alike
    monkeypatch.setattr(Element, "_alike", lambda one, other: compared.append(one.key) or alike(one, other))

    def described(titles={}):
        return [box(cards(titles), key="cards"), box(cards(), key="others")]

    tree = Tree(400, 400, stylesheet=CARDS)
    tree.render(described())
    before = tree.counts
    tree.render(described())
    assert (compared, tree.counts - before) == ([], Counts())

    # Only what holds the text that changed is: the surface, the box, the row and the card. The text says another thing.
    tree.render(described({"b": "Changed"}))
    assert (compared, tree.counts - before) == ([None, "cards", None, "b"], Counts(paired=8, stated=1))
    assert tree.find("b").children[0].text.text == "Changed"


def test_whatever_one_thing_an_element_deep_in_a_description_states_otherwise_is_shown(instrument):
    def step(graphics, placed):
        graphics.clear("#00ff00")

    draw, other = (lambda graphics: graphics.clear("#ff0000")), (lambda graphics: graphics.clear("#0000ff"))
    stylesheet = [rule(".lit", background="#ffff00")]
    changes = [
        (lambda: box(width=20, height=8, background="#ff0000"), lambda: box(width=20, height=8, background="#0000ff")),
        (lambda: box("a"), lambda: row("a")),
        (lambda: box("a", "b"), lambda: box("a")),
        (lambda: box("a"), lambda: box("a", "b")),
        (lambda: box(), lambda: box("a")),
        (lambda: box(box("a"), "b"), lambda: box(box("a", "b"))),
        (lambda: text("aa bb", width=20), lambda: text("aa bb", width=20, max_lines=1)),
        (lambda: text("aa"), lambda: text("a", span("a", color="#ff0000"))),
        (lambda: canvas(draw, height=8), lambda: canvas(other, height=8)),
        (lambda: box(height=8), lambda: box(height=8, paint=step)),
        (lambda: box(height=8), lambda: box(height=8, classes="lit")),
        (lambda: box(height=8, classes="lit"),
         lambda: box(height=8, classes="lit", stylesheet=[rule(".lit", background="#00f")])),
        (lambda: box(height=8, classes="lit"), lambda: box(height=8, classes="lit", background=None)),
        (lambda: box(background="#ff0000", layout=BoxLayout.Settings(height=4)),
         lambda: box(background="#ff0000", layout=BoxLayout.Settings(height=8))),
    ]

    def made():
        return Tree(60, 40, font_family=instrument, font_size=10, color="#ffffff", stylesheet=stylesheet)

    for number, (first, second) in enumerate(changes):
        tree, afresh = made(), made()
        for description in (first(), first(), second()):
            tree.render(box(box(description, key="inner"), "beside", key="outer"))
            painted = pixels(tree)
        afresh.render(box(box(second(), key="inner"), "beside", key="outer"))
        assert painted == pixels(afresh), number
    # Another key is another element.
    tree.render(box(box(key="one")))
    one = tree.find("one")
    tree.render(box(box(key="two")))
    assert tree.find("one") is None and tree.find("two") is not one


def test_a_value_that_cannot_be_compared_differs_and_leaves_what_is_beside_it_as_it_is():
    arrays = (lambda: Element(GAUGE, key="odd", level=numpy.arange(3)), lambda: Element(GAUGE, key="odd", content=numpy.arange(3)),
              lambda: Element(GAUGE, key="odd", level=Level(None)))
    for number, odd in enumerate(arrays):
        tree = Tree(400, 200, stylesheet=CARDS)
        tree.render(box(odd(), cards()))
        for _ in range(2):
            before = tree.counts
            again = odd()
            tree.render(box(again, cards()))
            # Stated again as it is not known to be the same, and nothing else is.
            assert (tree.counts - before, tree.find("odd").element is again) == (Counts(paired=3, stated=1), True), number


def test_an_element_kept_and_given_again_is_known_with_nothing_of_it_compared_whatever_was_mounted_before_it():
    def held(number=1):
        return box(box(Element(GAUGE, level=Level(number)), key="holder"), key="held")

    tree = Tree(100, 100)
    tree.render([held(), text("0")])
    kept = held()
    Level.compared.clear()
    # Equal to what is mounted and not the same, it is compared once.
    tree.render([kept, text("0")])
    assert Level.compared == [(1, 1)]
    for number in range(3):
        Level.compared.clear()
        before = tree.counts
        tree.render([kept, text(f"{number}")])
        tree.render([kept, text(f"{number}")])
        assert (Level.compared, (tree.counts - before).stated) == ([], 0 if number == 0 else 1)
    # So is another given beside a change, from the next time on; and one that differs takes its place.
    again = held()
    tree.render([again, text("other")])
    Level.compared.clear()
    tree.render([again, text("another")])
    assert Level.compared == []
    tree.render([held(2), text("another")])
    assert tree.find("holder").children[0].own["level"].number == 2
    # What was given before is no longer what is mounted.
    tree.render([again, text("another")])
    assert tree.find("holder").children[0].own["level"].number == 1


def test_an_element_set_inside_a_part_given_again_is_brought_back_by_an_equal_description_and_by_the_same():
    def described():
        return box(box(text("a", key="leaf"), box(key="beside"), key="card", background="#101820"), key="outer")

    for keys in (["leaf"], ["card"], ["outer"], ["leaf", "outer"], ["card", "leaf"]):
        for same in (True, False):
            tree = Tree(100, 100)
            tree.render(described())
            given = described()
            tree.render(given)
            for key in keys:
                tree.find(key).set(background="#ff0000")
            before = tree.counts
            tree.render(given if same else described())
            assert (tree.counts - before).stated == len(keys), (keys, same)
            assert [tree.find(key).own.get("background")
                    for key in ("outer", "card", "leaf")] == [None, "#101820", None]
            before = tree.counts
            tree.render(given if same else described())
            assert tree.counts - before == Counts(), (keys, same)


def test_a_maker_equal_to_the_one_shown_takes_its_place():
    tree = Tree(40, 20)
    lamps = [Lamp("#ff0000"), Lamp("#ff0000")]
    for lamp in lamps:
        tree.render(box(row(image(lamp, key="lamp")), key="outer"))
        assert pixels(tree).pixel(5, 5) == (255, 0, 0, 255)
    # The lamp described last is the one shown, as it is whenever it is painted.
    lamps[1].shade, lamps[1].width = "#0000ff", 20
    assert (pixels(tree).pixel(5, 5), tree.bounds("lamp")[2]) == ((0, 0, 255, 255), 20)


def test_a_paint_step_or_a_declared_maker_or_function_equal_to_the_one_before_takes_its_place():
    @dataclass
    class Clearing:
        shade: str

        def __call__(self, graphics, *room):
            graphics.clear(self.shade)

    ways = [(Clearing, "paint", lambda step: step), (Clearing, "paint", lambda step: [step]),
            (Lamp, "background", lambda lamp: lamp), (Clearing, "background", lambda function: function),
            (Clearing, "filter", lambda function: [function])]
    # With a rule beneath its own, with an em among them and with a transition, what the element shows is not
    # the very dict it declares.
    for makes, name, given in ways:
        for beside in ({}, dict(classes="lit"), dict(border_radius="0em"), dict(transition="opacity 1s")):
            tree, made = Tree(20, 20, stylesheet=[rule(".lit", opacity=1.0)]), [makes("#ff0000"), makes("#ff0000")]
            for one in made:
                tree.render(box(box(key="held", **{name: given(one)}, **beside)))
            placed = tree.find("held")
            shown = {"paint": lambda: placed.element.painters[0], "background": lambda: placed.own["background"],
                     "filter": lambda: placed.own["filter"][0].function}[name]()
            assert shown is made[1], (makes.__name__, name, beside)

    # So one that changes after it is described is painted as it is by then.
    tree, steps = Tree(20, 20), [Clearing("#ff0000"), Clearing("#ff0000")]
    for step in steps:
        tree.render(box(box(paint=step, width=10, height=10)))
    steps[1].shade = "#0000ff"
    assert pixels(tree).pixel(5, 5) == (0, 0, 255, 255)


def test_a_bound_method_or_a_step_that_cannot_change_given_again_is_passed_over_and_no_steps_differ_from_unstated():
    class Meter:
        def step(self, graphics, placed):
            graphics.clear("#ff0000")

        def fill(self, width, height):
            return "#00ff00"

    @dataclass(frozen=True)
    class Clearing:
        shade: str

        def __call__(self, graphics, placed):
            graphics.clear(self.shade)

    def described():
        return box(box(paint=meter.step), box(background=meter.fill), box(paint=Clearing("#0000ff")))

    meter, tree = Meter(), Tree(20, 20)
    tree.render(described())
    before = tree.root.children[0].element
    tree.render(described())
    assert tree.root.children[0].element is before

    # An element with an empty list of steps paints nothing of its own, and one that states none its fill.
    tree = Tree(20, 20)
    for paint, painted in ((None, (255, 0, 0, 255)), ([], (0, 0, 0, 0)), (None, (255, 0, 0, 255))):
        tree.render(box(box(paint=paint, background="#ff0000", width=10, height=10)))
        assert pixels(tree).pixel(5, 5) == painted


def test_what_lies_deep_beside_a_change_is_compared_a_few_times_and_not_once_for_every_element_it_is_in():
    def described(depth, last):
        element = row(Element(GAUGE, key="deep", level=Level(1)), text(last))
        for _ in range(depth):
            element = box(element)
        return element

    compared = []
    for depth in (30, 60, 120):
        tree = Tree(100, 100)
        tree.render(described(depth, "a"))
        Level.compared.clear()
        before = tree.counts
        tree.render(described(depth, "b"))
        compared.append(len(Level.compared))
        assert (tree.counts - before).stated == 1
    # Twice as deep is one comparison more.
    assert compared[1] - compared[0] == compared[2] - compared[1] == 1 and compared[0] <= 10


def test_an_element_whose_kind_is_volatile_is_asked_its_size_in_a_part_that_did_not_change():
    class Growing(Kind):
        name = "growing"
        measured = True
        size = 10.0

        def depends(self, placed):
            return self.size

        def volatile(self, placed):
            return True

        def measure(self, placed, known_width, known_height, width, height):
            return (placed.depends, placed.depends)

    growing = Growing()

    def described():
        return box(row(Element(growing, key="grown")), key="outer")

    tree = Tree(100, 100)
    tree.render(described())
    kept = described()
    for size, description in ((20.0, kept), (30.0, kept), (40.0, described())):
        growing.size = size
        before = tree.counts
        tree.render(description)
        assert (tree.bounds("grown")[2:], tree.counts - before) == ((size, size), Counts(arranged=1))


def test_a_change_in_what_an_element_passes_down_states_what_is_in_it_with_the_new_value():
    def described(size=10, stylesheet=None):
        return [box(text("a", key="inside", letter_spacing="0.5em"), key="outer", font_size=size,
                    stylesheet=stylesheet),
                box(text("b", key="beside"), key="sibling")]

    tree = Tree(200, 100)
    tree.render(described())
    assert tree.find("inside").inherited["letter_spacing"] == 5

    # Its type: the text in it is stated, and an em in it is times the new size.
    before = tree.counts
    tree.render(described(size=20))
    assert tree.counts - before == Counts(paired=3, stated=2)
    assert tree.find("inside").inherited["letter_spacing"] == 10

    # Its stylesheet: what is in it is matched by the new rules.
    before = tree.counts
    tree.render(described(size=20, stylesheet=[rule("text", color="#ff0000")]))
    assert tree.counts - before == Counts(paired=3, stated=2)
    assert (tree.find("inside").color, tree.find("beside").color) == ("#ff0000", "#000000")


def test_setting_an_element_states_it_alone_unless_what_it_passes_down_changed_and_arranges_for_layout_alone():
    for count in (3, 300):
        tree = Tree(1000, 1000, stylesheet=CARDS)
        tree.render(grid((box(text(f"{index}"), key=index, classes="card", font_size=12) for index in range(count)),
                         grid_template_columns="repeat(10, 1fr)"))
        tree.lay_out()
        card = tree.find(1)
        leaf = card.children[0]

        before = tree.counts
        leaf.set(background="#ff0000", color="#00ff00")
        tree.lay_out()
        assert tree.counts - before == Counts(stated=1), count
        assert (leaf.own["background"], leaf.color) == ("#ff0000", "#00ff00")

        # A fill of the card's own reaches nothing in it, though the card
        # states type; its colour does, and the text in it is stated too.
        before = tree.counts
        card.set(background="#0000ff")
        tree.lay_out()
        assert tree.counts - before == Counts(stated=1), count
        card.set(background="#0000ff", color="#ffffff")
        tree.lay_out()
        assert tree.counts - before == Counts(stated=3), count
        assert leaf.color == "#00ff00" and tree.find(2).children[0].color == "#000000"

        before = tree.counts
        leaf.set(width=40)
        assert leaf.place.width == 40
        assert tree.counts - before == Counts(stated=1, arranged=1), count


def test_a_layout_is_asked_to_arrange_when_its_stated_does_not_say_nothing_moved():
    class Stack(Layout):
        """Every child of the root a ten unit square, one under the other."""

        def arrange(self, root, width, height):
            root.place = Place(0, 0, width, height)
            for index, child in enumerate(root.children):
                child.place = Place(0, 10 * index, 10, 10)

    for layout, arranged in ((BoxLayout(), 0), (Stack(), 1)):
        tree = Tree(100, 100, layout=layout)
        tree.render([box(key="a"), box(key="b")])
        tree.lay_out()
        before = tree.counts
        tree.render([box(key="a"), box(key="b")])
        tree.lay_out()
        assert tree.counts - before == Counts()
        # A fill moves nothing under the box layout; a layout that says nothing may have moved anything.
        tree.render([box(key="a", background="#ff0000"), box(key="b")])
        tree.lay_out()
        assert tree.counts - before == Counts(paired=2, stated=1, arranged=arranged), layout


def test_find_answers_the_first_in_the_trees_order_as_elements_are_mounted_let_go_and_reordered():
    tree = Tree(100, 100)
    nested = box(box(key="x", width=1), key="holder")
    tree.render([nested, box(key="x", width=2)])
    assert tree.find("x").element.settings["width"] == 1
    tree.render([box(key="x", width=2)])
    assert tree.find("x").element.settings["width"] == 2 and tree.find("holder") is None
    tree.render([box(key="x", width=2), nested])
    assert tree.find("x").element.settings["width"] == 2
    tree.render([nested, box(key="x", width=2)])
    assert tree.find("x").element.settings["width"] == 1


def test_offsets_set_on_several_elements_are_back_at_zero_after_the_next_render():
    tree = Tree(100, 100, background="#000000")
    described = row(box(box(key="inner", width=10, height=10, background="#00ff00"), key="a",
                        background="#ff0000", padding=5),
                    box(key="b", width=20, height=20, background="#0000ff"))
    tree.render(described)
    still = tree.paint()
    for key, moved in (("a", (3, 4)), ("inner", (1, 0)), ("b", (0, 7))):
        tree.find(key).offset = moved
    assert tree.paint() != still
    tree.render(described)
    assert [tree.find(key).offset for key in ("a", "inner", "b")] == [(0, 0)] * 3 and tree.paint() == still


def test_an_arrange_that_raises_is_asked_again_and_never_answers_places_it_did_not_give():
    class Flaky(Layout):
        def __init__(self, failures):
            self.failures = failures

        def arrange(self, root, width, height):
            if self.failures:
                self.failures -= 1
                raise RuntimeError("not placed")
            root.place = Place(0, 0, width, height)
            for child in root.children:
                child.place = Place(5, 5, 10, 10)

    once = Tree(100, 100, layout=Flaky(1))
    once.render(box(key="a"))
    with pytest.raises(RuntimeError, match="not placed"):
        once.bounds("a")
    assert once.bounds("a") == (5, 5, 10, 10)

    always = Tree(100, 100, layout=Flaky(math.inf))
    always.render(box(key="a"))
    for question in range(2):
        with pytest.raises(RuntimeError, match="not placed"):
            always.bounds("a")


def test_a_box_layout_answers_the_elements_a_change_placed_otherwise_and_no_others():
    class Answering(BoxLayout):
        def arrange(self, root, width, height):
            self.answered = super().arrange(root, width, height)
            return self.answered

    def described(first=10, lifted=None):
        return [row(box(key="a", width=first, height=10), box(key="b", width=20, height=10, z_index=lifted),
                    box(box(key="inner", width=5, height=5), key="c", width=30, height=10), key="row"),
                box(key="below", width=10, height=10)]

    layout = Answering()
    tree = Tree(200, 100, layout=layout)
    tree.render(described())
    tree.lay_out()
    assert len(layout.answered) == len(tree)

    # A wider first box: it and the two it pushes along, and not what they push holds, the row or the box below.
    tree.find("a").set(width=15)
    tree.lay_out()
    assert {placed.key for placed in layout.answered} == {"a", "b", "c"}
    # A z_index alone is a different place too.
    tree.find("b").set(z_index=1)
    tree.lay_out()
    assert [placed.key for placed in layout.answered] == ["b"] and tree.find("b").place.z_index == 1

    afresh = Tree(200, 100)
    afresh.render(described(first=15, lifted=1))
    for key in ("row", "a", "b", "c", "inner", "below"):
        assert tree.bounds(key) == afresh.bounds(key), key


def test_a_layout_that_does_not_say_what_it_placed_otherwise_paints_what_it_placed():
    class Stack(Layout):
        """Every child of the root as tall as it says, one under the other, and what each holds in its corner."""

        @dataclass(frozen=True)
        class Settings:
            tall: float = 10.0

        def arrange(self, root, width, height):
            root.place = Place(0, 0, width, height)
            top = 0.0
            for child in root.children:
                child.place = Place(0, top, width / 2, child.settings.tall)
                top += child.settings.tall
                for inner in child.children:
                    inner.place = Place(2, 2, 4, 4)

    def described(tall):
        return [box(box(background="#ff0000"), key="a", background="#00ff00", tall=tall),
                box(box(background="#0000ff"), key="b", background="#ffffff")]

    tree = Tree(40, 60, layout=Stack(), background="#000000")
    tree.render(described(10))
    pixels(tree)
    # The first moves what stands below; a resize makes both wider with nothing about either stated anew.
    for tall, width in ((30, 40), (20, 40), (20, 30)):
        tree.find("a").set(tall=tall)
        tree.resize(width, 60)
        afresh = Tree(width, 60, layout=Stack(), background="#000000")
        afresh.render(described(tall))
        assert [pixels(tree), pixels(tree)] == [pixels(afresh)] * 2, (tall, width)


def test_a_tree_nothing_changed_in_answers_the_picture_it_answered_before_and_records_nothing():
    tree = Tree(400, 200, stylesheet=CARDS)
    tree.render(cards())
    painted = tree.paint()

    before = tree.counts
    assert tree.paint() is painted
    tree.render(cards())
    tree.find("a").offset = (0, 0)
    tree.resize(400, 200)
    assert tree.paint() is painted
    assert tree.counts - before == Counts(kept=2)


def test_after_a_change_what_changed_is_recorded_and_the_rest_is_painted_from_what_was_kept():
    tree = Tree(400, 200, stylesheet=CARDS)
    tree.render(cards())
    tree.paint()

    # The card that changed is recorded; the two texts in it and the two
    # cards beside it are painted from what was kept.
    for fill in ("#ff0000", "#00ff00", "#0000ff"):
        before = tree.counts
        tree.render(cards(background=fill))
        tree.paint()
        assert tree.counts - before == Counts(paired=6, stated=1, recorded=1, kept=4), fill


def test_a_change_to_a_still_tree_records_what_changed_alone_the_first_time_too():
    def described(fill="#203040"):
        """Three sections of four rows of eight cards, the first card filled with ``fill``."""
        return [box(*(row(*(box(text("ok"), box(width=4, height=4, background="#8fb0d0"),
                                key=f"{section} {line} {column}", width=30, height=14, background=fill if section == line == column == 0 else "#304050")
                            for column in range(8)), gap=2) for line in range(4)), key=section, gap=2)
                for section in range(3)]

    tree = Tree(300, 240)
    tree.render(described())
    tree.paint()
    # The cards, and the text and the box in each: the surface, the sections and the rows draw nothing of their own.
    assert tree.counts.recorded == 3 * 4 * 8 * 3

    recorded = []
    for fill in ("#ff0000", "#00ff00", "#0000ff"):
        before = tree.counts
        tree.render(described(fill))
        shown = pixels(tree)
        recorded.append((tree.counts - before).recorded)
        afresh = Tree(300, 240)
        afresh.render(described(fill))
        assert shown == pixels(afresh), fill
    assert recorded == [1, 1, 1]


def test_a_small_part_that_filters_what_is_beneath_it_filters_all_of_it_from_the_first_paint(needs_device):
    from sigil.painter import Painter
    from sigil.session import ComposedFrame

    def described(fill):
        return row(box(box(width=30, height=30, backdrop_filter="invert(1)"), width=40, height=40),
                   box(width=20, height=20, background=fill))

    tree = Tree(80, 40, background="#ff0000")
    for fill, beside in (("#203040", (32, 48, 64, 255)), ("#406080", (64, 96, 128, 255))):
        tree.render(described(fill))
        painter = Painter()
        shown = ComposedFrame(80, 40, 0.0, 0, painter.surfaces, painter.composition(tree)).render("auto")
        # The surface's red shows through the box that holds the filter, and is inverted.
        assert [shown.pixel(*at) for at in ((15, 15), (35, 35), (50, 10))] == \
            [(0, 255, 255, 255), (255, 0, 0, 255), beside], fill


def test_an_element_faded_turned_or_moved_is_not_recorded_again_nor_what_holds_it():
    tree = Tree(400, 200, stylesheet=CARDS)
    tree.render(cards())
    first = tree.find("a")
    tree.paint()
    for name, change in (("faded", lambda: first.set(opacity=0.5)),
                         ("turned", lambda: first.set(rotate="10deg")),
                         ("moved by its transform", lambda: first.set(translate_x=6)),
                         ("moved by its offset", lambda: setattr(first, "offset", (0, 5)))):
        before = tree.counts
        change()
        tree.paint()
        moved = tree.counts - before
        # The card, the two beside it and the row they are in are painted from what was kept, the row where the card
        # is another in it written again.
        assert (moved.recorded, moved.kept) == (0, 3), name


def test_a_canvas_and_an_element_with_its_own_steps_are_painted_every_time_and_what_stands_beside_them_is_kept():
    called = {"canvas": 0, "step": 0}

    def draw(graphics):
        called["canvas"] += 1
        graphics.clear("#ff0000")

    def step(graphics, placed):
        called["step"] += 1
        placed.paint_own(graphics)

    tree = Tree(200, 100)
    tree.render(row(canvas(draw, width=20, height=20), box(width=20, height=20, background="#00ff00", paint=step),
                    box(text("still"), key="still", background="#0000ff")))
    for frame in range(3):
        before = tree.counts
        tree.paint()
    # Neither drew anything else than before, so what holds them is as it was, and the whole is answered again.
    assert tree.counts - before == Counts(recorded=2, kept=1)
    assert called == {"canvas": 3, "step": 3}


def test_an_image_that_shows_a_maker_shows_what_the_maker_has_each_time():
    dial = Graphics(40, 20)
    dial.clear("#336699")
    tree = Tree(200, 60)
    tree.render(row(image(dial, width=40, height=20), box(width=20, height=20, background="#00ff00")))
    assert "#336699" in tree.paint().transcript()
    dial.clear("#996633")
    shown = tree.paint().transcript()
    assert "#996633" in shown and "#336699" not in shown


def test_an_image_that_shows_a_composition_shows_what_it_makes_each_time(needs_device):
    from sigil.compositor import Shown
    from sigil.painter import Painter
    from sigil.session import ComposedFrame

    dial = Graphics(40, 20)
    tree = Tree(100, 40)
    tree.render(row(image(Shown(dial), width=40, height=20), box(width=20, height=20, background="#00ff00")))
    for colour, red in (("#ff0000", 255), ("#0000ff", 0)):
        dial.clear(colour)
        painter = Painter()
        frame = ComposedFrame(100, 40, 0.0, 0, painter.surfaces, painter.composition(tree))
        assert frame.render("auto").pixel(10, 10)[0] == red, colour


def test_a_box_filled_with_a_maker_shows_what_the_maker_has_each_frame_and_what_stands_beside_it_is_kept(needs_device):
    from sigil.painter import Painter
    from sigil.session import ComposedFrame

    dial = Graphics(40, 20)
    tree = Tree(100, 40)
    tree.render(row(box(width=40, height=20, background=dial), box(width=20, height=20, background="#00ff00")))
    for colour, red in (("#ff0000", 255), ("#0000ff", 0), ("#ff0000", 255)):
        dial.clear(colour)
        before = tree.counts
        painter = Painter()
        frame = ComposedFrame(100, 40, 0.0, 0, painter.surfaces, painter.composition(tree))
        assert frame.render("auto").pixel(10, 10)[0] == red, colour
    # The filled box is recorded; the green one is painted from what was kept.
    assert (tree.counts - before).recorded == 1


def test_an_image_of_a_maker_takes_the_size_the_maker_has_at_each_render_and_paint():
    shown = Tree(40, 20, background="#ff0000")
    shown.render(box())

    def described():
        return row(image(shown, key="shown"), box(key="beside", width=10, height=10, background="#00ff00"),
                   align_items="start")

    tree = Tree(200, 60)
    kept = described()
    tree.render(kept)
    pixels(tree)
    for size, description in (((80, 30), kept), ((60, 40), described()), ((50, 20), None)):
        # The very description, an equal one, then a paint alone: the image is as large as what it shows is then.
        shown.resize(*size)
        if description is None:
            tree.paint()
        else:
            tree.render(description)
        afresh = Tree(200, 60)
        afresh.render(described())
        assert [tree.bounds("shown"), tree.bounds("beside")] == [afresh.bounds("shown"), afresh.bounds("beside")]
        assert [pixels(tree), pixels(tree)] == [pixels(afresh)] * 2, size


def test_a_layout_that_answers_what_it_placed_otherwise_has_an_element_it_left_at_the_first_place_located():
    class Anchored(Layout):
        """Each element where it says, answering only those whose place is not the one they had."""

        @dataclass(frozen=True)
        class Settings:
            at: tuple = (0.0, 0.0, 0.0, 0.0)

        def arrange(self, root, width, height):
            changed = []

            def give(placed, place):
                if placed.place != place:
                    placed.place = place
                    changed.append(placed)
                for child in placed.children:
                    give(child, Place(*child.settings.at))

            give(root, Place(0, 0, width, height))
            return changed

    def described(anchored):
        # The anchor stands at its panel's corner with no size: the place an element has before it is placed.
        inside = [box(box(key="dot", at=(10, 10, 20, 20), background="#ff0000"), key="anchor")] if anchored else []
        return box(*inside, key="panel", at=(40, 40, 100, 100), background="#0000ff")

    tree = Tree(200, 200, layout=Anchored())
    tree.render(described(False))
    pixels(tree)
    tree.render(described(True))
    afresh = Tree(200, 200, layout=Anchored())
    afresh.render(described(True))
    assert [tree.bounds("anchor"), tree.bounds("dot")] == [(40, 40, 0, 0), (50, 50, 20, 20)]
    assert pixels(tree) == pixels(afresh)


def test_a_measure_that_raises_under_the_box_layout_is_asked_again_by_the_next_question():
    class Block(Kind):
        name = "block"
        measured = True
        failures = 0

        def depends(self, placed):
            return placed.element.content

        def measure(self, placed, known_width, known_height, width, height):
            if self.failures:
                self.failures -= 1
                raise RuntimeError("not measured")
            return (float(placed.element.content), 10.0)

    measuring = Block()

    def described(first):
        return row(*(Element(measuring, content=wide, key=key) for key, wide in (("a", first), ("b", 40), ("c", 50))))

    tree = Tree(300, 100)
    tree.render(described(30))
    tree.lay_out()
    tree.find("a").set(content=60)
    measuring.failures = 1
    with pytest.raises(RuntimeError, match="not measured"):
        tree.lay_out()
    afresh = Tree(300, 100)
    afresh.render(described(60))
    assert [tree.bounds(key) for key in "abc"] == [afresh.bounds(key) for key in "abc"]


def test_what_a_tree_paints_after_any_change_is_what_a_tree_made_afresh_paints(instrument):
    """After each change, the tree's picture is pixel for pixel that of a new tree given the same state."""
    shade = {"canvas": "#ff0000", "dash": None}

    def draw(graphics):
        graphics.clear(shade["canvas"])

    def echo(graphics, placed):
        # A step that sets a drawing setting and then paints another element, which it reaches.
        graphics.stroke_dasharray(shade["dash"])
        framed = next(child for child in placed.parent.children if child.key == "framed")
        paint.subtree(graphics, framed, framed.origin)

    stylesheet = [rule(".lit", background="#405060", border_color="#c0d0e0"), rule("text", color="#e0e0e0")]
    knobs = {"titles": {}, "fills": {}, "order": "abc", "lifted": None, "hidden": None, "overflow": None,
             "faded": None, "turned": None, "lit": "a", "indent": 0.0, "stepped": False, "size": (260, 120)}
    magenta = paint.fill("#ff00ff")

    def card(knobs, key):
        declared = dict(key=key, width=48, height=40, padding=4, border_width=1, border_color="#808080",
                        background=knobs["fills"].get(key, "#203040"), classes="lit" if knobs["lit"] == key else None,
                        z_index=knobs["lifted"] if key == "b" else None,
                        display=knobs["hidden"] if key == "c" else None,
                        opacity=knobs["faded"] if key == "a" else None,
                        rotate=knobs["turned"] if key == "b" else None,
                        margin_left=-8 if key == "b" else None)
        if declared["background"] == "rule":
            # Not declared at all, so a rule that fills fills it: None would take the rule's fill back.
            del declared["background"]
        return box(text(knobs["titles"].get(key, f"card {key}"), text_indent=knobs["indent"] if key == "a" else 0.0),
                   text("body", font_size=8), **declared)

    def described(knobs):
        cards = (card(knobs, key) for key in knobs["order"])
        return [row(cards, key="row", gap=4, padding=4, height=56, overflow=knobs["overflow"]),
                row(canvas(draw, width=20, height=20),
                    box(height=24, flex_grow=1, background="#00ffff", key="beside",
                        paint=magenta if knobs["stepped"] else None),
                    box(width=16, height=16, border_width=2, border_color="#ffff00", key="framed"),
                    box(width=16, height=16, paint=echo), gap=4)]

    def made(knobs, actions):
        tree = Tree(*knobs["size"], font_family=instrument, font_size=10, background="#101820", stylesheet=stylesheet)
        tree.render(described(knobs))
        for action in actions:
            action(tree)
        return tree

    def described_anew(**changed):
        def step(live, knobs, actions):
            knobs.update(changed)
            actions.clear()
            live.render(described(knobs))
        return step

    def acted(action):
        def step(live, knobs, actions):
            actions.append(action)
            action(live)
        return step

    def resized(width, height):
        def step(live, knobs, actions):
            knobs["size"] = (width, height)
            live.resize(width, height)
        return step

    def shaded(**changed):
        """What a canvas or a step reads when it paints, changed with nothing about its element changed."""
        def step(live, knobs, actions):
            shade.update(changed)
        return step

    steps = {
        "one text": described_anew(titles={"a": "first"}),
        "a fill": described_anew(fills={"b": "#802020"}),
        "a fill left to a rule": described_anew(fills={"b": "#802020", "a": "rule"}),
        "a fill taken back from a rule": described_anew(fills={"b": "#802020", "a": None}),
        "a text's indent alone": described_anew(indent=6.0),
        "a child added": described_anew(order="abcd"),
        "one removed": described_anew(order="acd"),
        "reordered by key": described_anew(order="dca"),
        "reordered and one added back": described_anew(order="dbca"),
        "z_index": described_anew(lifted=1),
        "display none": described_anew(hidden="none"),
        "display back": described_anew(hidden=None),
        "overflow hidden": described_anew(overflow="hidden"),
        "overflow visible": described_anew(overflow=None),
        "opacity 0": described_anew(faded=0),
        "opacity back": described_anew(faded=None),
        "a rotate": described_anew(turned="90deg"),
        "an offset": acted(lambda tree: setattr(tree.find("a"), "offset", (3, 2))),
        "a set of a fill": acted(lambda tree: tree.find("d").set(background="#208020")),
        "a set of a width": acted(lambda tree: tree.find("d").set(width=60)),
        "a class toggled": described_anew(lit="c"),
        "the root's type size": acted(lambda tree: tree.root.set(font_size=14)),
        "a resize": resized(300, 130),
        "a canvas that draws otherwise": shaded(canvas="#0000ff"),
        "a dash a step sets": shaded(dash=(3, 2)),
        "a set inside": acted(lambda tree: tree.find("c").children[0].set(content="third")),
        "described again as it was": described_anew(),
        "steps given to an element that had none": described_anew(stepped=True),
    }
    live = made(knobs, [])
    actions = []
    pixels(live)
    for name, step in steps.items():
        step(live, knobs, actions)
        afresh = pixels(made(knobs, actions))
        # Painted once after the change, and once more, from what the first painting kept.
        assert [pixels(live), pixels(live)] == [afresh, afresh], name


def test_what_is_mounted_is_changed_in_place_with_no_new_description(instrument):
    tree = Tree(200, 100, font_family=instrument, font_size=10, line_height=1.0)
    tree.render(row(box(text("abc", key="label"), key="a", width=30, height=20), box(key="b", width=30, height=20)))
    a, label = tree.find("a"), tree.find("label")

    a.set(width=50, background="#ff0000", font_size=20)
    assert tree.find("a") is a and tree.bounds("a") == (0, 0, 50, 20)
    assert tree.bounds("b") == (50, 0, 30, 20)
    # The type an element states reaches the text in it.
    assert tree.find("label") is label and boxed(label) == (0, 0, 50, 20)
    assert [line.width for line in label.text.lines] == [36]
    assert "#ff0000" in tree.paint().transcript()

    label.set(content="abcde", font_size=10)
    assert label.text.text == "abcde" and [line.width for line in label.text.lines] == [30]
    assert boxed(label) == (0, 0, 50, 10)
    # Taking a declaration back leaves what was changed inside the element as it is.
    a.set(width=None, background=None)
    assert label.text.text == "abcde" and tree.bounds("a") == (0, 0, 30, 20) and "#ff0000" not in tree.paint().transcript()

    tree.resize(100, 50)
    assert boxed(tree.root) == (0, 0, 100, 50) and tree.find("a") is a

    tree.render(row(box(key="b")))
    with pytest.raises(ValueError, match="no longer mounted"):
        a.set(width=10)


def test_none_says_nothing_so_what_a_rule_or_the_element_round_it_states_shows_through(instrument):
    ruled = rule(".track", color="#e6edf3", font_size=20, letter_spacing="0.1em", background="#203040",
                 border="2px solid #ff0000", padding_left=7, width=90, rotate=0.1, variables=dict(accent="#00ff00"),
                 box_shadow=Shadow(0, 2, 4))
    # One of each group: type, paint, settings of the layout, and what each kind declares of its own.
    stated = dict(color="#ff00ff", font_size=11, letter_spacing=3, background=var("accent", "#0000ff"),
                  border="5px dashed #0000ff",
                  border_top_width=1, padding=1, width=60, rotate=0.4, variables=dict(accent="#ffff00"),
                  box_shadow=Shadow(0, 0, 9), transition="opacity 1s")
    makes = [(partial(text, "one", key="one", classes="track"), rule("text", text_box_trim="trim-both"),
              dict(text_box_trim="none")),
             (partial(Element, GAUGE, "one", key="one", classes="track"), rule("gauge", level=0.75), dict(level=0.25))]

    def shown(stylesheet, element, *restated):
        tree = Tree(120, 60, font_family=instrument, color="#808080", stylesheet=stylesheet)
        tree.render(row(element))
        placed = tree.find("one")
        for again in restated:
            placed.set(**again)
        return pixels(tree), boxed(placed), placed.own, placed.inherited, placed.settings

    for make, of_kind, own in makes:
        for stylesheet in (None, [ruled, of_kind]):
            without = shown(stylesheet, make())
            for name, value in {**stated, **own}.items():
                assert make(**{name: None}) == make() and shown(stylesheet, make(**{name: None})) == without, name
                described = shown(stylesheet, make(**{name: value}))
                assert described == shown(stylesheet, make(), {name: value}) != without or name == "transition", name
                # Taken back, whether it was described or set, the element is what it is described as without it.
                assert shown(stylesheet, make(**{name: value}), {name: None}) == without, name
                assert shown(stylesheet, make(), {name: value}, {name: None}) == without, name

    # Of an object of the layout's settings it takes back the field, and every side's where it is of them all.
    held = box(key="one", layout=BoxLayout.Settings(width=70, padding_left=3))
    assert shown(None, held, dict(width=None)) == shown(None, box(key="one", padding_left=3))
    assert shown(None, held, dict(padding=None)) == shown(None, box(key="one", width=70))
    assert box(layout=BoxLayout.Settings(width=70), width=None) == box(width=70)


def test_what_an_element_shows_is_set_only_where_it_shows_something():
    class Badge(Kind):
        name = "badge"

        def paint(self, graphics, placed):
            graphics.fill(placed.shows or "#000000")
            graphics.rect(0, 0, 5, 5)

    tree = Tree(60, 60)
    tree.render([box("a", key="box"), row(key="row"), grid(box(), key="grid"), text("a", key="text"),
                 Element(Badge(), "held", key="badge", width=5, height=5)])
    before = pixels(tree)
    for name in ("box", "row", "grid"):
        with pytest.raises(TypeError, match=f"^'content' is what an element shows, and a {name} shows nothing of its "
                                            f"own: .* its children, which are given where it is described"):
            tree.find(name).set(content=[text("b")])
    assert pixels(tree) == before
    # A kind that paints something of its own is told what, whatever it holds.
    tree.find("badge").set(content="#ff0000")
    assert pixels(tree) != before


def test_an_element_let_go_refuses_what_layout_would_give_it_as_it_refuses_a_statement():
    tree = Tree(100, 50)
    tree.render(box(text("a", key="label"), key="a", width=10, height=10))
    a, label = tree.find("a"), tree.find("label")
    tree.render(box(key="b"))
    asked = {"place": lambda placed: placed.place, "origin": lambda placed: placed.origin,
             "padding": lambda placed: placed.padding,
             "border": lambda placed: placed.border, "inner": lambda placed: placed.inner,
             "content": lambda placed: placed.content, "outline": lambda placed: placed.outline,
             "transform": lambda placed: placed.transform, "text": lambda placed: placed.text,
             "offset": lambda placed: setattr(placed, "offset", (1, 1)), "set": lambda placed: placed.set(width=1)}
    refused = {}
    for name, ask in asked.items():
        for placed in (a, label):
            try:
                ask(placed)
            except ValueError as refusal:
                refused.setdefault(name, []).append(str(refusal))
    assert refused == {name: [f"'{name}' is asked of an element no longer mounted: a later description left it "
                              f"out, or a render that raised let everything go"] * 2 for name in asked}
    # A render that raises lets every element go.
    b = tree.find("b")
    with pytest.raises(ValueError, match="'wide' is not"):
        tree.render(box(width="wide"))
    with pytest.raises(ValueError, match="'place' is asked of an element no longer mounted"):
        b.place


def test_a_tree_is_not_described_while_it_paints_or_lays_out():
    tree = Tree(100, 50)

    def renders(graphics, placed):
        tree.render(box())

    def sets(graphics, placed):
        placed.set(background="red")

    class Painting(Kind):
        name = "painting"

        def paint(self, graphics, placed):
            tree.render(box())

    class Arranging(BoxLayout):
        def arrange(self, root, width, height):
            tree.render(box())

    described = {
        "a paint step": box(key="a", paint=renders),
        "a paint step that sets": box(key="a", paint=sets),
        "a canvas": canvas(lambda graphics: tree.render(box()), key="a", width=10, height=10),
        "a kind's paint": Element(Painting(), key="a"),
    }
    refused = {}
    for where, description in described.items():
        tree.render(description)
        try:
            tree.paint()
        except RuntimeError as refusal:
            # What is mounted is what was described: the refusal changed nothing.
            refused[where] = (str(refusal), tree.find("a").element is description)
    inside = ("is called from inside the tree's painting (a paint step, a canvas's function or a kind's paint): "
              "a tree is described between its renders, lay-outs and paints, never inside one")
    assert refused == {where: (f"'{'placed.set' if where.endswith('sets') else 'Tree.render'}' {inside}", True)
                       for where in described}

    tree = Tree(100, 50, layout=Arranging())
    tree.render(box(key="a"))
    with pytest.raises(RuntimeError, match=re.escape("'Tree.render' is called from inside the tree's layout (its "
                                                     "layout's arrange or a kind's measure): a tree is described")):
        tree.lay_out()
    assert tree.find("a") is not None


def test_a_variable_stated_otherwise_reaches_whatever_takes_it_on_a_kept_tree(instrument):
    def described(accent="#ff8000", gutter=4, inner=None, **declared):
        return box(box(text("ab", color=var("accent"), font_size=8),
                       box(width=8, height=8, background=var("accent", "#808080")),
                       padding=var("gutter"), key="held", variables=inner),
                   variables=dict(accent=accent, gutter=gutter), font_family=instrument, **declared)

    each_shown([described(), described("#0080ff"), described("#0080ff", 9), described("#0080ff", 9, dict(accent="#0f0")),
                described("#111", 9, dict(accent="#0f0")), described("#111", 9), described(None, None),
                described(classes="card"), described()], stylesheet=[rule(".card", background=var("accent"))])

    tree = Tree(40, 20)
    tree.render(described())
    held, before = tree.find("held"), tree.counts
    tree.render(described())
    assert tree.counts - before == Counts()
    tree.root.children[0].set(variables=dict(accent="#0080ff", gutter=6))
    assert held.padding == (6,) * 4 and held.children[1].own["background"] == held.children[0].color == "#0080ff"

    # A declaration that takes one changes over time as if it were written there, and so do its first and its last state.
    def moving(accent, *, there=True):
        return box(box(key="it", background=var("accent"), transition="1s linear", width=10, height=10,
                       starting_style=dict(background=var("dim")), ending_style=dict(background=var("dim")))
                   if there else None, variables=dict(accent=accent, dim="#000000"))

    tree = Tree(40, 20)
    seen = []
    for now, description in ((0, moving("#ffffff")), (0.5, None), (1, None), (1, moving("#ff0000")), (1.5, None),
                             (2, None), (2, moving("#ff0000", there=False)), (2.5, None)):
        if description is not None:
            tree.render(description)
            tree.update(now)
        else:
            tree.update(now)
            seen.append(tree.root.children[0].children[0].own["background"])
    assert seen == [pytest.approx((0.5, 0.5, 0.5, 1)), "#ffffff", pytest.approx((1, 0.5, 0.5, 1)), "#ff0000",
                    pytest.approx((0.5, 0, 0, 1))]


def test_classes_or_a_stylesheet_stated_anew_restyle_what_they_reach_and_leave_nothing_of_a_rule_that_no_longer_matches():
    stylesheet = [rule(".lit", background="#ff0000", padding=10, opacity=0.5), rule(".wide", width=80)]

    def described(classes=None, inner=None):
        return box(box(box(key="leaf", height=10), key="card", classes=classes, stylesheet=inner), key="outer")

    def painted(tree):
        return (tree.paint().transcript(), tree.bounds("card"), tree.bounds("leaf"))

    def plain(**declared):
        tree = Tree(100, 100)
        tree.render(box(box(box(key="leaf", height=10), key="card", **declared), key="outer"))
        return painted(tree)

    lit = plain(background="#ff0000", padding=10, opacity=0.5)
    bare = plain()
    tree = Tree(100, 100, stylesheet=stylesheet)
    changes = [
        (lambda: tree.render(described()), bare),
        (lambda: tree.find("card").set(classes="lit"), lit),
        (lambda: tree.find("card").set(classes=None), bare),
        (lambda: tree.render(described("lit")), lit),
        (lambda: tree.render(described("wide")), plain(width=80)),
        (lambda: tree.render(described()), bare),
        (lambda: tree.render(described(inner=[rule(":root", background="#00ff00")])), plain(background="#00ff00")),
        (lambda: tree.find("card").set(stylesheet=[rule("box", padding=4)]), plain(padding=4)),
        (lambda: tree.find("card").set(stylesheet=None), bare),
        (lambda: tree.find("outer").set(stylesheet=[rule("box", padding=2)]), None),
    ]
    for step, (change, expected) in enumerate(changes):
        change()
        if expected is not None:
            assert painted(tree) == expected, step
    # A stylesheet stated anew on an element reaches everything in it.
    assert [tree.find(key).settings.padding for key in ("outer", "card", "leaf")] == ["2px", "2px", "2px"]

    # A stylesheet stated anew that an element inside refuses leaves the element and all it holds as they were.
    tree = Tree(200, 200)
    tree.render(box(box(key="first", height=10), box(key="second", height=10, classes="leaf"), key="holder"))
    before = {key: (tree.find(key).element, tree.find(key).own, tree.find(key).settings, tree.find(key).rules,
                    tree.bounds(key)) for key in ("holder", "first", "second")}
    with pytest.raises(ValueError, match="in the rule '.leaf': .*'bogus' is not a value of 'width'"):
        tree.find("holder").set(stylesheet=[rule("box", background="#ff0000", padding=7), rule(".leaf", width="bogus")])
    assert {key: (tree.find(key).element, tree.find(key).own, tree.find(key).settings, tree.find(key).rules,
                  tree.bounds(key)) for key in ("holder", "first", "second")} == before


def test_what_an_element_matched_is_kept_with_it_so_restating_it_looks_nothing_up_however_many_classes(monkeypatch):
    built = []
    making = stylesheets.Matched.__init__
    monkeypatch.setattr(stylesheets.Matched, "__init__", lambda matched,
                        *given: built.append(1) or making(matched, *given))
    tree = Tree(100, 100, stylesheet=[rule(".item", padding=1)])
    count = stylesheets._KEPT + 100

    def described(opacity):
        return box([box(key=index, opacity=opacity, classes=f"item own{index}") for index in range(count)])

    tree.render(described(0.5))
    before, stated = len(built), tree.counts.stated
    tree.render(described(0.25))
    assert (len(built) - before, tree.counts.stated - stated) == (0, count)


def test_matching_costs_a_lookup_and_an_equal_stylesheet_built_anew_each_frame_is_not_indexed_again(monkeypatch):
    # A rule is parsed and read once, when it is written, and never again however often it matches.
    readings, parsings = [], []
    reader, parser = style.READ["opacity"], stylesheets.parsed
    monkeypatch.setitem(style.READ, "opacity", lambda name, value: readings.append(value) or reader(name, value))
    monkeypatch.setattr(stylesheets, "parsed", lambda selector: parsings.append(selector) or parser(selector))
    faded = rule(".faded", opacity=0.5)
    tree = Tree(100, 100, stylesheet=[faded])
    for frame in range(3):
        tree.render([box(classes="faded"), text("a", classes="faded")])
        tree.paint()
    assert (readings, parsings) == ([0.5], [".faded"])
    monkeypatch.undo()

    many = Stylesheet(rule(f".class{index}", font_size=index) for index in range(1000))
    many = Stylesheet(many, rule("text", color="#ff0000"), rule(":root", font_size=12))
    # An element is looked up by its classes, its kind and whether it is the root, never against every rule.
    assert len(list(many._candidates("text", frozenset({"class5"}), False))) == 2
    assert len(list(many._candidates("box", frozenset(), True))) == 1

    def described():
        return box([text("a", classes="class5"), text("b", classes="class5")], key="holder",
                   stylesheet=[rule(".class5", color="#000005")])

    tree = Tree(100, 100, stylesheet=many)
    tree.render(described())
    holder = tree.find("holder")
    scope, first = holder._scope, holder.element.stylesheet
    # The holder, and the two texts, which are one kind with the same classes.
    assert len(scope._matched) == 2 and first._index is not None
    # The same scope, with what it matched, and the stylesheet built anew is
    # never indexed, whether or not the holder is stated anew with it.
    for again, stated in ((described(), 0), (described().replace(background="#ffffff"), 1)):
        before = tree.counts
        tree.render(again)
        assert ((tree.counts - before).stated, holder._scope is scope, again.stylesheet._index) == (stated, True, None)
    assert [child.inherited["color"] for child in holder.children] == ["#000005", "#000005"]
    # Where no stylesheet is in force an element is styled by its own keywords, not a copy of them.
    tree = Tree(100, 100)
    tree.render(box(key="b", background="#ff0000"))
    placed = tree.find("b")
    assert (placed._scope, placed.rules, placed.own is placed.element._own) == (None, (), True)

    # What a scope keeps is bounded: classes made new each frame let the earliest go.
    tree = Tree(100, 100, stylesheet=[rule(".lit", background="#ff0000")])
    for frame in range(stylesheets._KEPT + 50):
        tree.render(box(key="b", classes=["lit", f"step{frame}"]))
    assert len(tree.root._scope._matched) <= stylesheets._KEPT and tree.find("b").own == {"background": "#ff0000"}


def test_a_tree_let_go_on_another_thread_is_let_go_on_its_own(monkeypatch):
    import gc
    import sys
    import threading

    from sigil import _bound

    # What earlier work left to the collector is let go here first.
    gc.collect()
    _bound.release()
    raised = []
    monkeypatch.setattr(sys, "unraisablehook", raised.append)
    tree = Tree(120, 60, padding=8)
    tree.render(row(text("held"), box(width=20, height=20, background="#58a6ff")))
    tree.paint()
    # A tree holds itself in cycles, so the collector lets it go on
    # whichever thread it runs on: here, one the tree was not made on.
    held = [tree]
    del tree

    def let_go():
        held.clear()
        gc.collect()

    thread = threading.Thread(target=let_go)
    thread.start()
    thread.join()
    assert [str(problem.exc_value) for problem in raised] == []
    # Its boxes waited for the thread that made them, and are let go there.
    assert (_bound.release(), _bound.release()) == (1, 0)
    assert raised == []


def test_an_element_is_found_by_its_key_as_elements_come_go_and_move():
    tree, leaves = Tree(100, 100), dict(transition="opacity 1s", ending_style={"opacity": 0})
    a, b = (lambda **declared: box(box(key="twice", height=1), key="a", **declared)), box(box(key="twice", height=2), key="b")

    def first():
        return tree.find("twice").element.declared["height"]

    tree.render([a(), b])
    assert first() == 1 and tree.find("none") is None
    tree.render([b, a()])
    assert first() == 2
    tree.render([a()])
    assert first() == 1 and tree.find("b") is None
    tree.render([a(**leaves), b])
    tree.update(0)
    assert first() == 1
    tree.render([b])
    assert tree.root.children[0].leaving and first() == 2 and tree.find("a") is None
    tree.render([a(**leaves), b])
    assert first() == 1 and tree.find("a") is tree.root.children[0]
    tree.render(None)
    assert tree.find("twice") is None
