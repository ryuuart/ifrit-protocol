import copy
import math
import re
from collections import ChainMap, UserDict
from dataclasses import dataclass
from fractions import Fraction
from functools import partial
from typing import NamedTuple

import numpy
import pytest

from sigil import Gradient, Graphics, Path, _native, glyphs, io
from sigil.elements import (PAINT, BoxLayout, Counts, Tree, Element, Kind, LAYOUT, Layout, Place, Placed, Rule, Shadow,
                            Sheet, Span, Stroke, box, canvas, each, grid, image, linear, paint, radial, row, rule, span,
                            sweep, text, var)
from sigil.elements.fill import Linear
from sigil.filters import drop_shadow, glow
from sigil.elements.span import STATES as SPAN_STATES, flat
from sigil.elements import ink, selector, sheet as sheets, style
from sigil import text as typesetting
from sigil.elements.kind import IMAGE, TEXT
from sigil.elements.layout import length
from sigil.geometry import Transform
from sigil.masks import mask


def pixels(tree):
    """A tree's picture as the reference rasteriser draws it, a unit a pixel."""
    return _native.render_cpu(tree.paint(), int(tree.width), int(tree.height), 1.0, None, True)


def each_shown(descriptions, width=40, height=20, **declared):
    """The pixels of each description in turn on one tree, each held to those of a tree made afresh for it."""
    kept, shown = Tree(width, height, **declared), []
    for description in descriptions:
        kept.render(description)
        afresh = Tree(width, height, **declared)
        afresh.render(description)
        shown.append(pixels(kept))
        assert shown[-1] == pixels(afresh), description
    return shown


def test_a_declaration_is_read_as_the_css_the_layout_takes():
    table = {
        ("width", 30): "30px",
        ("padding", (8, 16)): "8px 16px",
        ("flex_grow", 1): "1",
        ("aspect_ratio", 1.5): "1.5",
        ("width", "50%"): "50%",
        ("grid_template_columns", "1fr 2fr"): "1fr 2fr",
        ("gap", 2.5): "2.5px",
    }
    assert {given: length(*given) for given in table} == table
    assert {"width", "padding_top", "grid_template_columns", "flex_grow"} <= LAYOUT

    # A number is given to the layout untried, so every property that takes a length takes one written in px,
    # and every one that takes a bare number takes one written bare.
    from sigil.elements import layout as layouts
    boxes = _native.Boxes()
    handle = boxes.create()
    assert layouts._LENGTHS | layouts._NUMBERS | layouts._UNSIGNED | layouts._SURFACE <= LAYOUT
    for name in layouts._LENGTHS:
        boxes.set(handle, name.replace("_", "-"), length(name, 2.5))
    for name in layouts._NUMBERS:
        boxes.set(handle, name.replace("_", "-"), length(name, 2.5))


def test_what_an_element_cannot_declare_is_refused_by_the_layout_it_is_mounted_under():
    tree = Tree(100, 50)
    with pytest.raises(TypeError, match="'colour' is not something a box declares under BoxLayout. "
                                        "BoxLayout takes align_content, .*; a box itself declares backdrop_filter, blend, .*border_color, "):
        tree.render(box(colour="red"))
    with pytest.raises(ValueError, match="on a row under BoxLayout: 'sideways' is not a value of 'flex-direction'"):
        tree.render(row(flex_direction="sideways"))
    with pytest.raises(TypeError, match="'width' takes a number or CSS text"):
        tree.render(box(width=True))
    with pytest.raises(TypeError, match="'margins' is not something a box declares under BoxLayout"):
        Tree(100, 50, margins=4)
    with pytest.raises(TypeError, match="a child is an element, text or a list of them"):
        box(object())

    # A refused description leaves nothing mounted, and the next starts afresh.
    tree.render(box(key="kept"))
    kept = tree.find("kept")
    kept.offset = (5, 5)
    with pytest.raises(TypeError, match="'colour'"):
        tree.render([box(key="kept"), box(box(colour="red"))])
    assert (len(tree), tree.root, tree.find("kept"), len(tree.layout._boxes)) == (0, None, None, 1)
    before = tree.counts
    tree.render(box(key="kept"))
    assert tree.find("kept") is not kept and tree.find("kept").offset == (0, 0)
    assert tree.bounds("kept") == (0, 0, 100, 0) and tree.counts - before == Counts(stated=2, arranged=1)

    # A refused restatement leaves the element as it was.
    tree.render(box(key="a", width=10, height=10))
    with pytest.raises(TypeError, match="'depth' is not something a box declares under BoxLayout"):
        tree.find("a").set(depth=3)
    assert tree.bounds("a") == (0, 0, 10, 10)


def test_a_layout_says_what_settings_it_takes_and_takes_them_typed():
    assert BoxLayout.settings().keys() == LAYOUT
    assert BoxLayout.Settings(width=30).width == 30
    with pytest.raises(TypeError, match="unexpected keyword argument 'colour'"):
        BoxLayout.Settings(colour="red")
    with pytest.raises(TypeError, match="'layout' takes a layout's settings"):
        box(layout={"width": 30})

    tree = Tree(100, 50)
    tree.render([box(key="typed", layout=BoxLayout.Settings(width=30, height=10)),
                 box(key="both", layout=BoxLayout.Settings(width=30, height=10), width=40)])
    assert tree.bounds("typed") == (0, 0, 30, 10)
    assert tree.bounds("both") == (0, 10, 40, 10)
    assert (tree.find("typed").settings.width, tree.find("typed").settings.display) == ("30px", "flex")


def test_elements_are_values_and_children_are_flattened():
    def channel(name):
        return row(text(name), key=name, gap=4)

    described = box("heading", [channel("a"), None], each(["b"], channel), padding=8)
    assert [child.kind.name for child in described.children] == ["text", "row", "row"]
    assert described.children[0].content == "heading"
    assert described == box("heading", channel("a"), channel("b"), padding=8)
    assert described != box("heading", channel("a"), channel("b"), padding=9)


def test_a_child_is_an_element_text_or_a_list_of_them_and_none_true_and_false_are_nothing():
    described = box(None, True, False, 0, "", [None, "a", True], (part for part in ["b"]))
    # 0 and '' are text, as every number and string is.
    assert [child.content for child in described.children] == ["0", "", "a", "b"]
    assert text("a", True, None, False, [1, "b"]).content == "a1b"
    assert span("a", True, False).parts == ("a",)
    # Children given as one value are that one child, whatever it is.
    assert [child.content for child in Element(box().kind, "ab").children] == ["ab"]
    for given in ({"a": 1}, {"a"}, frozenset("a"), b"ab", bytearray(b"ab")):
        for make in (box, text, span):
            with pytest.raises(TypeError, match=r"not .*: (bytes are not text|a dict or a set holds no)"):
                make(given)


def test_an_element_refuses_to_change_once_it_is_made_however_it_was_made():
    card = box(text("a"), key="card", width=20, fill="#ff0000")
    tree = Tree(40, 40, sheet=[rule("box", padding=1)])
    tree.render(card)
    made = {"described": card, "restated": card.restated(fill="#0000ff"), "text": text("a", wrap="pretty"),
            "stated by the rules": tree.find("card")._styled}
    for how, element in made.items():
        for name in ("children", "key", "own", "inherited", "settings", "options", "content", "kind", "_unresolved"):
            with pytest.raises(AttributeError, match=f"an element is a value and does not change, so '{name}' is "
                                                     f"not set on it"):
                setattr(element, name, getattr(element, name))
            with pytest.raises(AttributeError, match=f"so '{name}' is not taken from it"):
                delattr(element, name)
    with pytest.raises(TypeError):
        made["text"].options["wrap"] = "wrap"
    # So the very element given again says nothing new, and what is mounted is what it describes.
    tree.render(card)
    assert [child.shows for child in tree.find("card").children] == ["a"]


def test_two_elements_are_equal_only_where_they_paint_alike_under_any_sheet():
    sheet = [rule("*", fill="#ff0000", width=20, height=10)]

    def picture(element):
        tree = Tree(40, 20, sheet=sheet)
        tree.render(element)
        return tree.paint()

    alike = [(box(width=20), box(layout=BoxLayout.Settings(width=20))), (box(size=12), box(size="9pt")),
             (box(box(fill="#0000ff")), box(box(fill="#0000ff")))]
    # A name taken back with None takes it back from the rules too.
    unlike = [(box(fill=None), box()), (box(width=None), box()), (box(box(fill=None)), box(box()))]
    assert [one == other and picture(one) == picture(other) for one, other in alike] == [True] * len(alike)
    assert [one != other and picture(one) != picture(other) for one, other in unlike] == [True] * len(unlike)


def test_a_key_a_dict_cannot_hold_is_refused_where_it_is_written():
    for key in ([1], {"a": 1}, (1, [2])):
        with pytest.raises(TypeError, match=re.escape(f"'key' takes a value a dict can hold as a key, such as a "
                                                      f"number or text, not {key!r}")):
            box(key=key)


def test_a_description_is_laid_out_as_boxes():
    tree = Tree(200, 100)
    tree.render(row(box(key="a", width=30, height=20), box(key="b", flex_grow=1, height=20),
                        gap=10, padding=5, key="row"))
    assert tree.bounds("row") == (0, 0, 200, 30)
    assert tree.bounds("a") == (5, 5, 30, 20)
    assert tree.bounds("b") == (45, 5, 150, 20)
    assert tree.find("a").content == (5, 5, 30, 20)
    assert tree.bounds("missing") is None

    tree.render(grid((box(key=name, height=10) for name in "abc"), grid_template_columns="1fr 1fr", gap=20))
    assert [tree.bounds(name) for name in "abc"] == [(0, 0, 90, 10), (110, 0, 90, 10), (0, 30, 90, 10)]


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
    assert [placed.bounds[2] for placed in first] == [1, 2]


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
        "stating": ([box(key="kept"), box(colour="red")], TypeError),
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
        tree.render(box(key="again", width=5, height=5, fill="#ff0000"))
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

    # A first paint records every element once, and paints nothing it kept.
    before = tree.counts
    tree.paint()
    assert tree.counts - before == Counts(recorded=8)


CARDS = [rule(":root", size="12pt"), rule(".card", padding="0.5em", gap="0.25rem", fill="#203040"),
         rule(".title", size="1.5em", weight=700)]


def cards(titles={}, **first):
    """Three cards in a row, styled by ``CARDS``, titled as ``titles`` says, the first declaring ``first`` too."""
    return row((box(text(titles.get(name, f"Card {name}"), classes="title"), text("body", letter_spacing="0.1em"),
                    key=name, classes="card", width="6rem", **(first if name == "a" else {}))
                for name in "abc"), gap=8)


def test_a_description_equal_to_the_last_states_nothing_again_and_arranges_nothing():
    tree = Tree(400, 200, sheet=CARDS)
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
    tree = Tree(400, 200, sheet=CARDS)
    tree.render(cards())
    tree.lay_out()

    # A fill reaches nothing in the card, and moves nothing.
    before = tree.counts
    tree.render(cards(fill="#ff0000"))
    tree.lay_out()
    assert tree.counts - before == Counts(stated=1)
    assert tree.find("a").own["fill"] == "#ff0000"

    # The card that was red is described without its fill again, and one text in the next is other text,
    # which is measured anew and so laid out.
    before = tree.counts
    tree.render(cards({"b": "Card B"}))
    tree.lay_out()
    assert tree.counts - before == Counts(stated=2, arranged=1)
    assert (tree.find("b").children[0].text.text, tree.find("a").own["fill"]) == ("Card B", "#203040")


def test_the_very_element_mounted_given_again_is_passed_over_with_everything_in_it(monkeypatch):
    compared = []
    alike = Element._alike
    monkeypatch.setattr(Element, "_alike", lambda one, other: compared.append(other) or alike(one, other))
    held = box(text("Card", classes="title"), text("body"), key="held", classes="card")
    tree = Tree(400, 200, sheet=CARDS)
    tree.render([held, text("one", key="other")])

    # Another part of the description changed; the held element and what it holds are not looked into.
    compared.clear()
    before = tree.counts
    tree.render([held, text("two", key="other")])
    assert tree.counts - before == Counts(stated=1)
    assert not {id(element) for element in compared} & {id(held), *(id(child) for child in held.children)}

    # An element in it stated anew is brought back to what the very same element describes.
    body = tree.find("held").children[1]
    body.set(content="changed", ink="#ff0000")
    tree.render([held, text("two", key="other")])
    assert (body.element is held.children[1], body.shows, body.ink) == (True, "body", "#000000")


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


class Gauge(Kind):
    """An element that shows a level."""

    name = "gauge"
    declares = PAINT | {"level"}


GAUGE = Gauge()


def test_a_part_described_again_as_it_is_mounted_is_not_gone_through(monkeypatch):
    compared = []
    alike = Element._alike
    monkeypatch.setattr(Element, "_alike", lambda one, other: compared.append(one.key) or alike(one, other))

    def described(titles={}):
        return [box(cards(titles), key="cards"), box(cards(), key="others")]

    tree = Tree(400, 400, sheet=CARDS)
    tree.render(described())
    before = tree.counts
    tree.render(described())
    assert (compared, tree.counts - before) == ([], Counts())

    # Only what holds the text that changed is, down to the text itself: the surface, the box, the row and the card.
    tree.render(described({"b": "Changed"}))
    assert (compared, tree.counts - before) == ([None, "cards", None, "b", None], Counts(stated=1))
    assert tree.find("b").children[0].text.text == "Changed"


def test_whatever_one_thing_an_element_deep_in_a_description_states_otherwise_is_shown(instrument):
    def step(graphics, placed):
        graphics.clear("#00ff00")

    draw, other = (lambda graphics: graphics.clear("#ff0000")), (lambda graphics: graphics.clear("#0000ff"))
    sheet = [rule(".lit", fill="#ffff00")]
    changes = [
        (lambda: box(width=20, height=8, fill="#ff0000"), lambda: box(width=20, height=8, fill="#0000ff")),
        (lambda: box("a"), lambda: row("a")),
        (lambda: box("a", "b"), lambda: box("a")),
        (lambda: box("a"), lambda: box("a", "b")),
        (lambda: box(), lambda: box("a")),
        (lambda: box(box("a"), "b"), lambda: box(box("a", "b"))),
        (lambda: text("aa bb", width=20), lambda: text("aa bb", width=20, max_lines=1)),
        (lambda: text("aa"), lambda: text("a", span("a", ink="#ff0000"))),
        (lambda: canvas(draw, height=8), lambda: canvas(other, height=8)),
        (lambda: box(height=8), lambda: box(height=8, paint=step)),
        (lambda: box(height=8), lambda: box(height=8, classes="lit")),
        (lambda: box(height=8, classes="lit"), lambda: box(height=8, classes="lit", sheet=[rule(".lit", fill="#00f")])),
        (lambda: box(height=8, classes="lit"), lambda: box(height=8, classes="lit", fill=None)),
        (lambda: box(fill="#ff0000", layout=BoxLayout.Settings(height=4)),
         lambda: box(fill="#ff0000", layout=BoxLayout.Settings(height=8))),
    ]

    def made():
        return Tree(60, 40, family=instrument, size=10, ink="#ffffff", sheet=sheet)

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
        tree = Tree(400, 200, sheet=CARDS)
        tree.render(box(odd(), cards()))
        for _ in range(2):
            before = tree.counts
            again = odd()
            tree.render(box(again, cards()))
            # Stated again as it is not known to be the same, and nothing else is.
            assert (tree.counts - before, tree.find("odd").element is again) == (Counts(stated=1), True), number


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
        return box(box(text("a", key="leaf"), box(key="beside"), key="card", fill="#101820"), key="outer")

    for keys in (["leaf"], ["card"], ["outer"], ["leaf", "outer"], ["card", "leaf"]):
        for same in (True, False):
            tree = Tree(100, 100)
            tree.render(described())
            given = described()
            tree.render(given)
            for key in keys:
                tree.find(key).set(fill="#ff0000")
            before = tree.counts
            tree.render(given if same else described())
            assert (tree.counts - before).stated == len(keys), (keys, same)
            assert [tree.find(key).own.get("fill") for key in ("outer", "card", "leaf")] == [None, "#101820", None]
            before = tree.counts
            tree.render(given if same else described())
            assert tree.counts - before == Counts(), (keys, same)


@dataclass
class Lamp:
    """A maker of one colour, equal to another of the same."""

    shade: str
    width: float = 10
    height: float = 10

    def _paint(self, painter):
        graphics = Graphics(self.width, self.height)
        graphics.clear(self.shade)
        return graphics._paint(painter)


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
            (Lamp, "fill", lambda lamp: lamp), (Clearing, "fill", lambda function: function),
            (Clearing, "filter", lambda function: [function])]
    # With a rule beneath its own, with an em among them and with a transition, what the element shows is not
    # the very dict it declares.
    for makes, name, given in ways:
        for beside in ({}, dict(classes="lit"), dict(border_radius="0em"), dict(transition="opacity 1s")):
            tree, made = Tree(20, 20, sheet=[rule(".lit", opacity=1.0)]), [makes("#ff0000"), makes("#ff0000")]
            for one in made:
                tree.render(box(box(key="held", **{name: given(one)}, **beside)))
            placed = tree.find("held")
            shown = {"paint": lambda: placed.element.painters[0], "fill": lambda: placed.own["fill"],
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
        return box(box(paint=meter.step), box(fill=meter.fill), box(paint=Clearing("#0000ff")))

    meter, tree = Meter(), Tree(20, 20)
    tree.render(described())
    before = tree.root.children[0].element
    tree.render(described())
    assert tree.root.children[0].element is before

    # An element with an empty list of steps paints nothing of its own, and one that states none its fill.
    tree = Tree(20, 20)
    for paint, painted in ((None, (255, 0, 0, 255)), ([], (0, 0, 0, 0)), (None, (255, 0, 0, 255))):
        tree.render(box(box(paint=paint, fill="#ff0000", width=10, height=10)))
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


def test_a_filter_read_from_text_refuses_to_be_written_into_as_every_element_with_the_text_shares_it():
    first = box(filter="blur(4px)").own["filter"][0]
    with pytest.raises(TypeError):
        first.named["deviation"] = 99
    assert box(filter="blur(4px)").own["filter"][0].named == {"deviation": 4.0}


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
    def described(size=10, sheet=None):
        return [box(text("a", key="inside", letter_spacing="0.5em"), key="outer", size=size, sheet=sheet),
                box(text("b", key="beside"), key="sibling")]

    tree = Tree(200, 100)
    tree.render(described())
    assert tree.find("inside").inherited["letter_spacing"] == 5

    # Its type: the text in it is stated, and an em in it is times the new size.
    before = tree.counts
    tree.render(described(size=20))
    assert tree.counts - before == Counts(stated=2)
    assert tree.find("inside").inherited["letter_spacing"] == 10

    # Its sheet: what is in it is matched by the new rules.
    before = tree.counts
    tree.render(described(size=20, sheet=[rule("text", ink="#ff0000")]))
    assert tree.counts - before == Counts(stated=2)
    assert (tree.find("inside").ink, tree.find("beside").ink) == ("#ff0000", "#000000")


def test_setting_an_element_states_it_alone_unless_what_it_passes_down_changed_and_arranges_for_layout_alone():
    for count in (3, 300):
        tree = Tree(1000, 1000, sheet=CARDS)
        tree.render(grid((box(text(f"{index}"), key=index, classes="card", size=12) for index in range(count)),
                         grid_template_columns="repeat(10, 1fr)"))
        tree.lay_out()
        card = tree.find(1)
        leaf = card.children[0]

        before = tree.counts
        leaf.set(fill="#ff0000", ink="#00ff00")
        tree.lay_out()
        assert tree.counts - before == Counts(stated=1), count
        assert (leaf.own["fill"], leaf.ink) == ("#ff0000", "#00ff00")

        # A fill of the card's own reaches nothing in it, though the card states type; its ink does, and the
        # text in it is stated too.
        before = tree.counts
        card.set(fill="#0000ff")
        tree.lay_out()
        assert tree.counts - before == Counts(stated=1), count
        card.set(fill="#0000ff", ink="#ffffff")
        tree.lay_out()
        assert tree.counts - before == Counts(stated=3), count
        assert leaf.ink == "#00ff00" and tree.find(2).children[0].ink == "#000000"

        before = tree.counts
        leaf.set(width=40)
        assert leaf.bounds[2] == 40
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
        tree.render([box(key="a", fill="#ff0000"), box(key="b")])
        tree.lay_out()
        assert tree.counts - before == Counts(stated=1, arranged=arranged), layout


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
    tree = Tree(100, 100, fill="#000000")
    described = row(box(box(key="inner", width=10, height=10, fill="#00ff00"), key="a", fill="#ff0000", padding=5),
                    box(key="b", width=20, height=20, fill="#0000ff"))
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


def test_a_place_is_a_tuple_with_names():
    place = Place(1, 2, 30, 40, z=1)
    assert place == (1, 2, 30, 40, (0, 0, 0, 0), (0, 0, 0, 0), 1)
    assert (place.x, place.y, place.width, place.height, place.z) == (1, 2, 30, 40, 1)
    assert place._replace(z=0) == Place(1, 2, 30, 40) and Place() == (0, 0, 0, 0, (0, 0, 0, 0), (0, 0, 0, 0), 0)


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
    assert [placed.key for placed in layout.answered] == ["b"] and tree.find("b").place.z == 1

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
        return [box(box(fill="#ff0000"), key="a", fill="#00ff00", tall=tall),
                box(box(fill="#0000ff"), key="b", fill="#ffffff")]

    tree = Tree(40, 60, layout=Stack(), fill="#000000")
    tree.render(described(10))
    pixels(tree)
    # The first moves what stands below; a resize makes both wider with nothing about either stated anew.
    for tall, width in ((30, 40), (20, 40), (20, 30)):
        tree.find("a").set(tall=tall)
        tree.resize(width, 60)
        afresh = Tree(width, 60, layout=Stack(), fill="#000000")
        afresh.render(described(tall))
        assert [pixels(tree), pixels(tree)] == [pixels(afresh)] * 2, (tall, width)


def test_a_tree_nothing_changed_in_answers_the_picture_it_answered_before_and_records_nothing():
    tree = Tree(400, 200, sheet=CARDS)
    tree.render(cards())
    painted = tree.paint()

    before = tree.counts
    assert tree.paint() is painted
    tree.render(cards())
    tree.find("a").offset = (0, 0)
    tree.resize(400, 200)
    assert tree.paint() is painted
    assert tree.counts - before == Counts(kept=2)


def test_after_a_change_what_changed_and_what_holds_it_are_recorded_and_the_rest_is_painted_from_what_was_kept():
    tree = Tree(400, 200, sheet=CARDS)
    tree.render(cards())
    tree.paint()

    # The surface, the row and the card that changed are recorded; the two
    # texts in it and the two cards beside it are painted from what was kept.
    for frame, fill in enumerate(("#ff0000", "#00ff00", "#0000ff")):
        before = tree.counts
        tree.render(cards(fill=fill))
        tree.paint()
        if frame:
            assert tree.counts - before == Counts(stated=1, recorded=3, kept=4), fill


def test_the_first_change_to_a_still_tree_records_the_part_it_is_in_and_what_holds_it():
    def described(fill="#203040"):
        """Three sections of four rows of eight cards, the first card filled with ``fill``."""
        return [box(*(row(*(box(text("ok"), box(width=4, height=4, fill="#8fb0d0"), key=f"{section} {line} {column}",
                                width=30, height=14, fill=fill if section == line == column == 0 else "#304050")
                            for column in range(8)), gap=2) for line in range(4)), key=section, gap=2)
                for section in range(3)]

    tree = Tree(300, 240)
    tree.render(described())
    tree.paint()
    assert tree.counts.recorded == 1 + 3 * (1 + 4 * (1 + 8 * 3))

    recorded = []
    for fill in ("#ff0000", "#00ff00", "#0000ff"):
        before = tree.counts
        tree.render(described(fill))
        shown = pixels(tree)
        recorded.append((tree.counts - before).recorded)
        afresh = Tree(300, 240)
        afresh.render(described(fill))
        assert shown == pixels(afresh), fill
    # The surface, the section, the row and the card are recorded each
    # time. The first time so are the text and the box in the card, which
    # was one recording, and the two other sections, from their rows'.
    assert recorded == [8, 4, 4]


def test_a_small_part_that_filters_what_is_beneath_it_filters_all_of_it_from_the_first_paint(needs_device):
    from sigil.painter import Painter
    from sigil.session import Frame

    def described(fill):
        return row(box(box(width=30, height=30, backdrop_filter="invert(1)"), width=40, height=40),
                   box(width=20, height=20, fill=fill))

    tree = Tree(80, 40, fill="#ff0000")
    for fill, beside in (("#203040", (32, 48, 64, 255)), ("#406080", (64, 96, 128, 255))):
        tree.render(described(fill))
        painter = Painter()
        shown = Frame(80, 40, 0.0, 0, painter.surfaces, painter.composition(tree)).render("auto")
        # The surface's red shows through the box that holds the filter, and is inverted.
        assert [shown.pixel(*at) for at in ((15, 15), (35, 35), (50, 10))] == \
            [(0, 255, 255, 255), (255, 0, 0, 255), beside], fill


def test_an_element_faded_turned_or_moved_is_not_recorded_again_and_what_holds_it_is():
    tree = Tree(400, 200, sheet=CARDS)
    tree.render(cards())
    first = tree.find("a")
    tree.paint()
    # The first change records the card and the two beside it apart, and keeps what they record.
    first.set(opacity=0.9)
    tree.paint()
    for name, change in (("faded", lambda: first.set(opacity=0.5)),
                         ("turned", lambda: first.set(rotate="10deg")),
                         ("moved by its transform", lambda: first.set(translate_x=6)),
                         ("moved by its offset", lambda: setattr(first, "offset", (0, 5)))):
        before = tree.counts
        change()
        tree.paint()
        moved = tree.counts - before
        # The surface and the row are recorded; the card and the two beside it are painted from what was kept.
        assert (moved.recorded, moved.kept) == (2, 3), name


def test_a_canvas_and_an_element_with_its_own_steps_are_painted_every_time_and_what_stands_beside_them_is_kept():
    called = {"canvas": 0, "step": 0}

    def draw(graphics):
        called["canvas"] += 1
        graphics.clear("#ff0000")

    def step(graphics, placed):
        called["step"] += 1
        placed.paint_own(graphics)

    tree = Tree(200, 100)
    tree.render(row(canvas(draw, width=20, height=20), box(width=20, height=20, fill="#00ff00", paint=step),
                    box(text("still"), key="still", fill="#0000ff")))
    for frame in range(3):
        before = tree.counts
        tree.paint()
    # The surface and the row hold what is painted every time, so they are recorded with it; the box beside
    # them, and the text it holds, are painted from what was kept.
    assert tree.counts - before == Counts(recorded=4, kept=1)
    assert called == {"canvas": 3, "step": 3}


def test_an_image_that_shows_a_maker_shows_what_the_maker_has_each_time():
    dial = Graphics(40, 20)
    dial.clear("#336699")
    tree = Tree(200, 60)
    tree.render(row(image(dial, width=40, height=20), box(width=20, height=20, fill="#00ff00")))
    assert "#336699" in tree.paint().transcript()
    dial.clear("#996633")
    shown = tree.paint().transcript()
    assert "#996633" in shown and "#336699" not in shown


def test_an_image_that_shows_a_composition_shows_what_it_makes_each_time(needs_device):
    from sigil.compositor import Shown
    from sigil.painter import Painter
    from sigil.session import Frame

    dial = Graphics(40, 20)
    tree = Tree(100, 40)
    tree.render(row(image(Shown(dial), width=40, height=20), box(width=20, height=20, fill="#00ff00")))
    for colour, red in (("#ff0000", 255), ("#0000ff", 0)):
        dial.clear(colour)
        painter = Painter()
        frame = Frame(100, 40, 0.0, 0, painter.surfaces, painter.composition(tree))
        assert frame.render("auto").pixel(10, 10)[0] == red, colour


def test_a_box_filled_with_a_maker_shows_what_the_maker_has_each_frame_and_what_stands_beside_it_is_kept(needs_device):
    from sigil.painter import Painter
    from sigil.session import Frame

    dial = Graphics(40, 20)
    tree = Tree(100, 40)
    tree.render(row(box(width=40, height=20, fill=dial), box(width=20, height=20, fill="#00ff00")))
    for colour, red in (("#ff0000", 255), ("#0000ff", 0), ("#ff0000", 255)):
        dial.clear(colour)
        before = tree.counts
        painter = Painter()
        frame = Frame(100, 40, 0.0, 0, painter.surfaces, painter.composition(tree))
        assert frame.render("auto").pixel(10, 10)[0] == red, colour
    # The surface, the row and the filled box are recorded; the green box is painted from what was kept.
    assert (tree.counts - before).recorded == 3


def test_an_image_of_a_maker_takes_the_size_the_maker_has_at_each_render_and_paint():
    shown = Tree(40, 20, fill="#ff0000")
    shown.render(box())

    def described():
        return row(image(shown, key="shown"), box(key="beside", width=10, height=10, fill="#00ff00"),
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


def test_a_text_whose_room_changes_by_less_than_the_unit_its_box_is_rounded_to_is_painted_in_the_lines_it_then_has(
        instrument):
    # Two words 27 units across, in a box half the surface wide, which is rounded to 27 units either way.
    def made(width):
        tree = Tree(width, 40, family=instrument, size=10, ink="#ffffff")
        tree.render(box(text("aa bb", height=24, key="words"), width="50%"))
        return tree

    tree = made(54.2)
    pixels(tree)
    for width, lines in ((53.8, 2), (54.2, 1)):
        tree.resize(width, 40)
        assert (tree.bounds("words"), len(tree.find("words").text.lines)) == ((0, 0, 27, 24), lines)
        assert pixels(tree) == pixels(made(width)), width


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
        inside = [box(box(key="dot", at=(10, 10, 20, 20), fill="#ff0000"), key="anchor")] if anchored else []
        return box(*inside, key="panel", at=(40, 40, 100, 100), fill="#0000ff")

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


def test_a_chain_of_elements_as_deep_as_a_sketch_nests_them_is_rendered_laid_out_and_painted():
    def chain(fill):
        element = box(key="leaf", width=4, height=4, fill=fill)
        for depth in range(250):
            element = box(element, padding=0)
        return element

    tree = Tree(20, 20)
    tree.render(chain("#ff0000"))
    tree.paint()
    tree.render(chain("#00ff00"))
    tree.find("leaf").set(fill="#0000ff")
    tree.paint()
    afresh = Tree(20, 20)
    afresh.render(chain("#0000ff"))
    assert pixels(tree) == pixels(afresh)


def test_what_a_tree_paints_after_any_change_is_what_a_tree_made_afresh_paints(instrument):
    """After each change, the tree's picture is pixel for pixel that of a new tree given the same state."""
    shade = {"canvas": "#ff0000", "dash": None}

    def draw(graphics):
        graphics.clear(shade["canvas"])

    def echo(graphics, placed):
        # A step that sets a drawing setting and then paints another element, which it reaches.
        graphics.dash(shade["dash"])
        framed = next(child for child in placed.parent.children if child.key == "framed")
        paint.subtree(graphics, framed, framed.bounds[:2])

    sheet = [rule(".lit", fill="#405060", border_color="#c0d0e0"), rule("text", ink="#e0e0e0")]
    knobs = {"titles": {}, "fills": {}, "order": "abc", "lifted": None, "hidden": None, "overflow": None,
             "faded": None, "turned": None, "lit": "a", "indent": 0.0, "stepped": False, "size": (260, 120)}
    magenta = paint.fill("#ff00ff")

    def card(knobs, key):
        declared = dict(key=key, width=48, height=40, padding=4, border_width=1, border_color="#808080",
                        fill=knobs["fills"].get(key, "#203040"), classes="lit" if knobs["lit"] == key else None,
                        z_index=knobs["lifted"] if key == "b" else None,
                        display=knobs["hidden"] if key == "c" else None,
                        opacity=knobs["faded"] if key == "a" else None,
                        rotate=knobs["turned"] if key == "b" else None,
                        margin_left=-8 if key == "b" else None)
        if declared["fill"] == "rule":
            # Not declared at all, so a rule that fills fills it: None would take the rule's fill back.
            del declared["fill"]
        return box(text(knobs["titles"].get(key, f"card {key}"), indent=knobs["indent"] if key == "a" else 0.0),
                   text("body", size=8), **declared)

    def described(knobs):
        cards = (card(knobs, key) for key in knobs["order"])
        return [row(cards, key="row", gap=4, padding=4, height=56, overflow=knobs["overflow"]),
                row(canvas(draw, width=20, height=20),
                    box(height=24, flex_grow=1, fill="#00ffff", key="beside", paint=magenta if knobs["stepped"] else None),
                    box(width=16, height=16, border_width=2, border_color="#ffff00", key="framed"),
                    box(width=16, height=16, paint=echo), gap=4)]

    def made(knobs, actions):
        tree = Tree(*knobs["size"], family=instrument, size=10, fill="#101820", sheet=sheet)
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
        "a set of a fill": acted(lambda tree: tree.find("d").set(fill="#208020")),
        "a set of a width": acted(lambda tree: tree.find("d").set(width=60)),
        "a class toggled": described_anew(lit="c"),
        "the root's type size": acted(lambda tree: tree.root.set(size=14)),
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


def test_text_is_set_in_what_it_inherits_and_wraps_at_its_box(instrument):
    # Every letter of the instrument advances 0.6 em and a space 0.3 em.
    tree = Tree(200, 100, family=instrument, size=10, line_height=1.0)
    tree.render(box(
        text("abcde", key="plain"),
        box(text("abcde", key="large"), text("abcde", key="own", size=30), size=20, ink="#ff0000"),
        key="column", align_items="start",
    ))
    assert tree.bounds("plain") == (0, 0, 30, 10)
    # The inner box is as wide as its widest text, and stretches the other to it.
    assert tree.bounds("large") == (0, 10, 90, 20)
    assert [line.width for line in tree.find("large").text.lines] == [60]
    assert tree.bounds("own") == (0, 30, 90, 30)
    assert tree.find("plain").ink == "#000000" and tree.find("own").ink == "#ff0000"
    assert tree.find("large").text.text == "abcde" and len(tree.find("large").text.glyphs) == 5

    # Two words of 30 and a space of 3 do not fit in 40: the text wraps and the box grows down.
    tree.render(box(text("abcde abcde", key="wrapped"), width=40, key="narrow"))
    assert tree.bounds("wrapped") == (0, 0, 40, 20)
    assert [line.width for line in tree.find("wrapped").text.lines] == [30, 30]
    assert tree.bounds("narrow") == (0, 0, 40, 20)

    # The same element with other text is the same placed element, measured anew.
    wrapped = tree.find("wrapped")
    tree.render(box(text("abcde", key="wrapped"), width=40, key="narrow"))
    assert tree.find("wrapped") is wrapped and tree.bounds("wrapped") == (0, 0, 40, 10)


def test_each_element_paints_at_its_rectangle():
    tree = Tree(100, 60, fill="#000000")
    tree.render(row(
        box(key="a", width=20, height=20, fill="#ff0000"),
        box(key="b", width=20, height=20, fill="#00ff00", border_width=2, border_color="#0000ff"),
        canvas(lambda graphics: graphics.clear("#ffffff"), key="c", width=20, height=20, padding=5),
        gap=10, padding=10,
    ))

    expected = Graphics(100, 60)
    expected.no_stroke()
    expected.fill("#000000")
    expected.rect(0, 0, 100, 60)
    with expected.state():
        expected.translate(10, 10)
        expected.fill("#ff0000")
        expected.rect(0, 0, 20, 20)
    with expected.state():
        expected.translate(40, 10)
        expected.fill("#00ff00")
        expected.rect(0, 0, 20, 20)
        expected.no_fill()
        expected.stroke("#0000ff")
        expected.stroke_weight(2)
        expected.rect(1, 1, 18, 18)
    inner = Graphics(10, 10)
    inner.clear("#ffffff")
    expected.draw(inner.finish(), 75, 15)
    assert tree.paint().transcript() == expected.finish().transcript()


def test_a_sketch_moves_and_repaints_an_element_between_layout_and_paint():
    seen = []

    def marked(graphics, placed):
        seen.append(placed.bounds)
        placed.paint_own(graphics)
        graphics.no_stroke()
        graphics.fill("#ffffff")
        graphics.rect(0, 0, 4, 4)

    tree = Tree(100, 40)
    described = row(box(key="a", width=20, height=20, fill="#ff0000"),
               box(key="b", width=20, height=20, fill="#00ff00", paint=marked))
    tree.render(described)
    still = tree.paint()

    tree.find("b").offset = (0, 10)
    moved = tree.paint()
    assert moved != still and seen == [(20, 0, 20, 20)] * 2
    # Layout did not move: the offset is paint's alone, and it is hit where it is painted.
    assert tree.bounds("b") == (20, 0, 20, 20)
    assert tree.hit(25, 25) is tree.find("b") and tree.hit(25, 5) is None
    assert tree.hit(5, 5) is tree.find("a") and tree.hit(90, 5) is None

    # Describing again puts the element back where layout has it.
    tree.render(described)
    assert tree.find("b").offset == (0, 0) and tree.paint() == still


def test_an_element_is_painted_and_hit_where_its_transform_puts_it():
    tree = Tree(100, 60)
    described = row(box(key="a", width=20, height=10, fill="#ff0000", rotate="90deg"),
                    box(key="b", width=20, height=10, fill="#00ff00", translate_x="50%", translate_y=30),
                    box(key="c", width=20, height=10, fill="#0000ff", scale_x=2, transform_origin="left top"),
                    align_items="start")
    tree.render(described)
    # Layout never hears of a transform: the boxes stand as if none were stated.
    assert [tree.bounds(key) for key in "abc"] == [(0, 0, 20, 10), (20, 0, 20, 10), (40, 0, 20, 10)]

    expected = Graphics(100, 60)
    expected.no_stroke()
    for left, fill, moved in ((0, "#ff0000", Transform.rotate(math.pi / 2, about=(10, 5))),
                              (20, "#00ff00", Transform.translate(10, 30)),
                              (40, "#0000ff", Transform.scale(2, 1))):
        with expected.state():
            expected.translate(left, 0)
            expected.apply(moved)
            expected.fill(fill)
            expected.rect(0, 0, 20, 10)
    assert tree.paint().transcript() == expected.finish().transcript()
    assert tree.find("b").transform == Transform.translate(10, 30)
    assert tree.find("b").transform.apply(0, 0) == (10, 30)

    # A quarter turn about its centre stands the first box on end, and it is hit there.
    assert tree.hit(10, 14) is tree.find("a") and tree.hit(1, 5) is None
    assert tree.hit(35, 35) is tree.find("b") and tree.hit(25, 5) is None
    assert tree.hit(75, 5) is tree.find("c")

    # The lanes combine in one order however they are written: sheared, scaled, turned, then slid.
    lanes = dict(translate_x=7, rotate=0.5, scale=2, scale_y=0.5, skew_x=0.25, skew_y="10deg", transform_origin=(0, 0))
    tree.render(box(key="all", width=20, height=10, **dict(reversed(lanes.items()))))
    assert tree.find("all").transform == (
        Transform.translate(7, 0) @ Transform.rotate(0.5) @ Transform.scale(2, 1) @ Transform.skew(0.25)
        @ Transform.skew(0, math.radians(10)))

    refused = {
        ("rotate", "20 degrees"): "'20 degrees' is not an angle for 'rotate'",
        ("skew_x", True): "'skew_x' takes a number of radians or CSS angle text",
        ("translate_x", "wide"): "'wide' is not a length for 'translate_x'",
        ("scale", "2"): "'scale' takes a number",
        ("transform_origin", 5): "'transform_origin' takes two parts, across then down",
    }
    for (name, value), sentence in refused.items():
        with pytest.raises((TypeError, ValueError), match=sentence):
            box(**{name: value})


def test_a_point_of_a_box_is_written_as_css_writes_one():
    written = {
        "left bottom": (0, 1), "bottom left": (0, 1), "right top": (1, 0), "top right": (1, 0), ("bottom", "left"): (0, 1),
        "center top": (0.5, 0), "top center": (0.5, 0), "center left": (0, 0.5), "left center": (0, 0.5),
        "top": (0.5, 0), "bottom": (0.5, 1), "left": (0, 0.5), "right": (1, 0.5), "center": (0.5, 0.5), "25%": (0.25, 0.5),
        "25% bottom": (0.25, 1), "right 75%": (1, 0.75), "center center": (0.5, 0.5),
    }
    for value, (across, down) in written.items():
        assert box(transform_origin=value).own["transform_origin"] == ((across, True), (down, True)), value
    for value in ("top 25%", "25% left", "left right", "top bottom", "left left"):
        with pytest.raises(ValueError, match="'transform_origin' takes a place across and then one down"):
            box(transform_origin=value)
    with pytest.raises(TypeError, match="'transform_origin' takes two parts"):
        box(transform_origin="left top center")


def test_a_box_casts_its_shadows_round_itself_and_into_itself():
    tree = Tree(60, 40, fill="#000000", padding=10)
    # A see-through box, a green shadow to its right over a wider white one, and a blue one four units into it.
    tree.render(box(key="a", width=20, height=20, fill="#ff000080", box_shadow=[
        Shadow(10, 0, color="#00ff00"), Shadow(16, 0, color="#ffffff"), Shadow(spread=4, color="#0000ff", inset=True)]))
    image = pixels(tree)
    ground, see_through, blue, green, white = (0, 0, 0, 255), (128, 0, 0, 255), (0, 0, 255, 255), (0, 255, 0, 255), (255, 255, 255, 255)
    assert [image.pixel(x, 20) for x in (5, 10, 13, 14, 25, 26, 29, 30, 39, 40, 45, 46)] == [
        ground, blue, blue, see_through, see_through, blue, blue, green, green, white, white, ground]
    # Shadows are paint: the box stands where it stood.
    assert tree.bounds("a") == (10, 10, 20, 20)

    # A shadow is grown by its spread and softened by its blur: half strength where a
    # sharp one would end, two units out from the box, and fading either side of there.
    tree.render(box(width=20, height=20, box_shadow=Shadow(blur=8, spread=2, color="#ffffff")))
    image = pixels(tree)
    red = [image.pixel(x, 20)[0] for x in (30, 31, 32, 36, 45)]
    assert red[0] > red[1] > 128 > red[2] > red[3] > 0 and red[4] == 0

    with pytest.raises(TypeError, match="'box_shadow' takes a Shadow or a list of them"):
        box(box_shadow=(0, 4, 8, "#000000"))
    with pytest.raises(ValueError, match="a shadow's blur is zero or more"):
        Shadow(blur=-1)


def test_corners_are_rounded_together_or_one_by_one():
    tree = Tree(40, 40)
    read = {
        8: 8.0, (8,): 8.0, (8, 8, 8, 8): 8.0,
        (8, 2): (8.0, 2.0, 8.0, 2.0),
        (8, 2, 4): (8.0, 2.0, 4.0, 2.0),
        (20, 0, 0, 0): (20.0, 0.0, 0.0, 0.0),
    }
    assert {given: box(border_radius=given).own["border_radius"] for given in read} == read

    tree.render(box(width=40, height=40, fill="#ffffff", border_radius=(20, 0, 0, 0)))
    image = pixels(tree)
    # The top left corner is cut away and the other three are square.
    assert [image.pixel(x, y)[3] for x, y in ((1, 1), (38, 1), (38, 38), (1, 38), (20, 20))] == [0, 255, 255, 255, 255]

    # Radii too large for the box are scaled down together.
    tree.render(box(key="pill", width=40, height=20, fill="#ffffff", border_radius=(100, 100, 0, 0)))
    assert pixels(tree).pixel(20, 1)[3] == 255 and pixels(tree).pixel(1, 1)[3] == 0

    # A border wider on one side follows the corners on both its edges: the
    # inner edge is rounded by what the widths beside a corner leave of its radius.
    tree.render(box(width=40, height=40, fill="#0000ff", border_radius=12, border_width=(4, 12, 4, 4),
                    border_color="#ff0000"))
    image = pixels(tree)
    red, blue = (255, 0, 0, 255), (0, 0, 255, 255)
    assert image.pixel(1, 1)[3] == 0
    assert [image.pixel(x, y) for x, y in ((2, 20), (5, 5), (8, 8), (26, 20), (27, 5), (30, 20), (38, 20))] == [
        red, red, blue, blue, blue, red, red]

    # Text that is not a length is a value it does not take; what is not text or a number is a type it does not.
    with pytest.raises(ValueError, match="'border_radius' takes a length, or up to four"):
        box(border_radius="8%")
    with pytest.raises(TypeError, match="'border_radius' takes a length, or up to four"):
        box(border_radius=(1, 2, 3, 4, 5))
    with pytest.raises(ValueError, match="'border_radius' takes radii of zero or more"):
        box(border_radius=-2)


def test_a_border_lies_between_the_outline_and_the_edge_inside_it_whatever_its_width():
    green, red = (0, 255, 0, 255), (255, 0, 0, 255)
    tree = Tree(60, 60)
    # A border wider than twice the radius keeps the outline's corner outside and is square inside.
    tree.render(box(width=40, height=40, fill="#ff0000", border_radius=4, border_width=10, border_color="#00ff00"))
    image = pixels(tree)
    assert [image.pixel(x, y) for x, y in ((0, 0), (20, 5), (10, 10), (20, 20))] == [(0, 0, 0, 0), green, red, red]

    # Inside, each corner gives up the width of the side beside it in each direction: with radius 20, a right
    # border of 16 and a top border of 4, the inner top right corner is 4 across and 16 down.
    tree.render(box(width=60, height=60, fill="#ff0000", border_radius=20, border_width=(4, 16, 4, 4),
                    border_color="#00ff00"))
    image = pixels(tree)
    assert [image.pixel(x, y) for x, y in ((42, 5), (43, 8), (42, 14), (43, 30))] == [green, green, red, red]

    # A border step as wide as half the box or wider covers the box and nothing past it.
    def green_pixels(width):
        tree = Tree(100, 100, padding=40)
        tree.render(box(width=20, height=20, paint=[paint.border("#00ff00", width)]))
        image = numpy.frombuffer(pixels(tree).rgba8(), numpy.uint8).reshape(100, 100, 4)
        return int((image[..., 1] > 128).sum())

    assert {width: green_pixels(width) for width in (10, 20, 30)} == {10: 400, 20: 400, 30: 400}


def test_what_a_box_holds_is_cut_to_the_room_inside_its_border_in_the_directions_its_overflow_says():
    green, blue = (0, 255, 0, 255), (0, 0, 255, 255)
    tree = Tree(100, 80)
    tree.render(box(box(width=200, height=200, fill="#0000ff"), width=100, height=80, border_radius=20, border_width=6,
                    border_color="#00ff00", overflow="hidden"))
    image = pixels(tree)
    # The border stays over what runs past it, round the corner too, and inside it the child shows.
    assert [image.pixel(x, y) for x, y in ((97, 40), (50, 77), (8, 8), (50, 40))] == [green, green, green, blue]

    # 'clip' cuts in its own direction alone; 'hidden' or 'scroll' in either direction cuts in both.
    def cut(**overflow):
        tree = Tree(100, 100)
        tree.render(box(box(key="held", width=200, height=200, fill="#0000ff", flex_shrink=0),
                        key="frame", width=50, height=50, **overflow))
        image = pixels(tree)
        return tuple(image.pixel(x, y)[3] == 0 and tree.hit(x, y) is None for x, y in ((75, 25), (25, 75)))

    cuts = {"overflow_x hidden": cut(overflow_x="hidden"), "overflow_y hidden": cut(overflow_y="hidden"),
            "overflow scroll": cut(overflow="scroll"), "overflow_x clip": cut(overflow_x="clip"),
            "overflow_y clip": cut(overflow_y="clip"), "overflow visible": cut(overflow="visible")}
    assert cuts == {"overflow_x hidden": (True, True), "overflow_y hidden": (True, True),
                    "overflow scroll": (True, True), "overflow_x clip": (True, False),
                    "overflow_y clip": (False, True), "overflow visible": (False, False)}

    # A point in the border hits the box, not what runs under it; a point inside the border hits what it holds.
    tree = Tree(100, 100)
    tree.render(box(box(box(key="held", width=200, height=200, flex_shrink=0, margin=-30), key="frame", width=60,
                        height=60, border_width=10, overflow="hidden")))
    assert (tree.hit(3, 30).key, tree.hit(30, 30).key, tree.hit(70, 30)) == ("frame", "held", None)

    # Cut across alone, what runs far below the box is painted and hit along all its length.
    tree = Tree(100, 200)
    tree.render(box(box(box(key="tall", width=20, height=150, fill="#ff0000", flex_shrink=0), width=40, height=40,
                        overflow_x="clip"), padding=10))
    image = numpy.frombuffer(pixels(tree).rgba8(), numpy.uint8).reshape(200, 100, 4)
    assert (int((image[..., 3] > 128).sum()), tree.hit(20, 155).key) == (3000, "tall")

    # Turned and drawn four pixels a unit, a cut in one direction stands where a rectangle just covering what it
    # holds would cut it.
    def drawn(**overflow):
        tree = Tree(200, 200)
        tree.render(box(box(box(width=300, height=300, fill="#ff0000", margin_left=-100, margin_top=-100,
                                flex_shrink=0), width=60, height=60, rotate="30deg", margin_left=70, margin_top=70,
                            **overflow)))
        return numpy.frombuffer(_native.render_cpu(tree.paint(), 200, 200, 4.0, None, True).rgba8(), numpy.uint8)

    def covered(graphics, placed):
        with graphics.layer(clip=Path.rect(0, -400, 60, 860)):
            graphics.no_stroke()
            graphics.fill("#ff0000")
            graphics.rect(-100, -100, 300, 300)

    tree = Tree(200, 200)
    tree.render(box(box(width=60, height=60, rotate="30deg", margin_left=70, margin_top=70, paint=[covered])))
    expected = numpy.frombuffer(_native.render_cpu(tree.paint(), 200, 200, 4.0, None, True).rgba8(), numpy.uint8)
    assert int(numpy.abs(drawn(overflow_x="clip").astype(int) - expected).max()) <= 2


def test_a_box_shadow_fades_as_one_gaussian_of_half_its_blur_whatever_its_corners():
    sigma = 6.0

    def edge(radius):
        tree = Tree(180, 240, padding=40)
        tree.render(box(width=100, height=160, fill="#ffffff", border_radius=radius,
                        box_shadow=Shadow(0, 0, 2 * sigma, color="#000000")))
        image = pixels(tree)
        return [image.pixel(x, 120)[3] for x in range(15, 40)]

    gaussian = [255 * 0.5 * math.erfc((40 - x - 0.5) / (sigma * math.sqrt(2))) for x in range(15, 40)]
    for radius in (0, (0.01, 0, 0, 0)):
        assert max(abs(found - expected) for found, expected in zip(edge(radius), gaussian)) <= 2, radius


def test_a_spread_shadow_grows_its_corners_as_css_does_and_a_box_with_no_room_casts_its_spread():
    from sigil.elements import outline

    # A radius smaller than the spread grows by the spread times 1 + (radius / spread - 1) cubed.
    grown = {(4, 10): 11.84, (0, 10): 0.0, (20, 10): 30.0, (4, -10): 0.0, (20, -5): 15.0}
    assert {given: round(outline.grown(*given), 2) for given in grown} == grown
    top_left, top_right, (across, down), bottom_left = outline.grown((4, 0, (4, 20), 20), 10)
    assert [round(radius, 2) for radius in (top_left, top_right, across, down, bottom_left)] == [
        11.84, 0.0, 11.84, 30.0, 30.0]

    tree = Tree(80, 80, padding=40)
    tree.render(box(width=0, height=0, box_shadow=Shadow(spread=10, color="#000000")))
    image = numpy.frombuffer(pixels(tree).rgba8(), numpy.uint8).reshape(80, 80, 4)
    assert int((image[..., 3] == 255).sum()) == 400 and int((image[..., 3] > 0).sum()) == 400

    # A sharp shadow's curved edge is smoothed as a filled outline's is: the shadow of a box at (20, 20)
    # spread 10 has a corner of 11.84 at (10, 10), which crosses the pixels beside (17, 10) in part.
    tree = Tree(80, 80, padding=20)
    tree.render(box(width=40, height=40, border_radius=4, box_shadow=Shadow(spread=10, color="#000000")))
    image = pixels(tree)
    assert [0 < image.pixel(x, y)[3] < 255 for x, y in ((17, 10), (10, 17))] == [True, True]


def test_a_fill_is_laid_against_the_box_it_fills():
    red, blue, half = (255, 0, 0), (0, 0, 255), (128, 0, 128)

    def colours(fill, points, width=100, height=40, **declared):
        tree = Tree(width, height)
        tree.render(box(width=width, height=height, fill=fill, **declared))
        image = pixels(tree)
        return [image.pixel(x, y)[:3] for x, y in points]

    def near(found, expected, within=10):
        return all(abs(a - b) <= within for pixel, wanted in zip(found, expected, strict=True)
                   for a, b in zip(pixel, wanted))

    # Stops with no place are spread between the ones beside them; one placed behind another stands with it.
    stops = {
        ("#f00", "#0f0", "#00f"): ((0.0, "#f00"), (0.5, "#0f0"), (1.0, "#00f")),
        (("#f00", 0.2), "#0f0", ("#00f", "80%"), "#fff"): ((0.2, "#f00"), (0.5, "#0f0"), (0.8, "#00f"), (1.0, "#fff")),
        (("#f00", 0.6), ("#0f0", 0.3), "#00f"): ((0.6, "#f00"), (0.6, "#0f0"), (1.0, "#00f")),
    }
    assert {given: linear(*given).stops for given in stops} == stops
    # A fill is a value: the same words are the same fill.
    assert linear("90deg", "#f00", "#00f") == linear("to right", "#f00", "#00f") == Linear(math.pi / 2, stops=(
        (0.0, "#f00"), (1.0, "#00f")))
    assert box(fill=linear("#f00", "#00f")) == box(fill=linear("to bottom", "#f00", "#00f"))

    ends = ((0, 20), (50, 20), (99, 20))
    assert near(colours(linear("to right", "#ff0000", "#0000ff"), ends), [red, half, blue])
    assert near(colours(linear("#ff0000", "#0000ff"), ((50, 0), (50, 20), (50, 39))), [red, half, blue])
    # Toward a corner the first and last colours reach the corners and the half way colour the other two,
    # whatever shape layout gave the box.
    corner = linear("to bottom right", "#ff0000", "#0000ff")
    assert near(colours(corner, ((0, 0), (99, 39), (99, 0), (0, 39))), [red, blue, half, half])
    assert near(colours(corner, ((0, 0), (39, 99), (39, 0), (0, 99)), width=40, height=100), [red, blue, half, half])
    # A stop's place holds its colour up to there.
    assert near(colours(linear("to right", ("#ff0000", 0.5), "#0000ff"), ((25, 20), (48, 20))), [red, red])

    # An ellipse takes the box's proportions and a circle does not.
    centre_and_sides = ((50, 20), (99, 20), (50, 39), (75, 20), (50, 30))
    assert near(colours(radial("#ff0000", "#0000ff", size="farthest-side"), centre_and_sides),
                [red, blue, blue, half, half])
    assert near(colours(radial("#ff0000", "#0000ff", shape="circle", size="closest-side"),
                        ((50, 20), (70, 20), (50, 39), (60, 20))), [red, blue, blue, half])
    assert near(colours(radial("#ff0000", "#0000ff", at="left top", shape="circle", size="farthest-side"),
                        ((0, 0), (99, 0), (50, 0))), [red, blue, half])

    # Round the centre, clockwise from straight up, or from where it is told to start.
    green, white = (0, 255, 0), (255, 255, 255)
    wheel = ("#ff0000", ("#00ff00", 0.25), ("#0000ff", 0.5), ("#ffffff", 0.75), "#ffffff")
    assert near(colours(sweep(*wheel), ((51, 1), (98, 20), (50, 38), (2, 20))), [red, green, blue, white], within=24)
    assert near(colours(sweep(*wheel, start="90deg"), ((98, 21), (50, 38), (2, 20), (50, 1))),
                [red, green, blue, white], within=24)

    # The seam beneath: a function of the box's size that answers a paint.
    def across(width, height):
        return Gradient.linear(0, 0, width, 0, [(0, "#ff0000"), (1, "#0000ff")])

    assert colours(across, ends) == colours(linear("to right", "#ff0000", "#0000ff"), ends)
    # A fill laid against the box keeps to the box's rounded corners.
    assert colours(radial("#ff0000", "#0000ff"), ((1, 1),), border_radius=12) == [(0, 0, 0)]

    with pytest.raises(ValueError, match="a gradient needs at least two stops"):
        linear("to right", "#ff0000")
    with pytest.raises(ValueError, match="'to middle' is not a direction"):
        linear("to middle", "#ff0000", "#0000ff")
    with pytest.raises(TypeError, match="a stop is a colour, or \\(colour, place\\), not 3"):
        linear("#ff0000", 3)
    with pytest.raises(ValueError, match="'30em' is not where a stop stands"):
        linear(("#ff0000", "30em"), "#0000ff")
    with pytest.raises(ValueError, match="'huge' is not how far a radial fill reaches"):
        radial("#ff0000", "#0000ff", size="huge")
    with pytest.raises(ValueError, match="'square' is not a shape of a radial fill"):
        radial("#ff0000", "#0000ff", shape="square")


def test_several_fills_lie_the_first_on_top_each_blended_with_those_beneath_it():
    red, half = "#ff0000", linear("to right", "#00ff00", ("#00ff00", 0.5), ("transparent", 0.5), "transparent")

    def both(**declared):
        """The colours of the two halves of a box over a blue ground."""
        picture = each_shown([box(width=40, height=20, **declared)], fill="#0000ff")[0]
        return picture.pixel(10, 10)[:3], picture.pixel(30, 10)[:3]

    assert both(fill=[half, red]) == ((0, 255, 0), (255, 0, 0)) == both(paint=paint.fill([half, red]))
    assert both(fill=[red, half]) == ((255, 0, 0),) * 2
    # A blend is with the fills beneath alone: the ground under the element is no part of it.
    assert both(fill=[half, red], fill_blend=["screen"]) == ((255, 255, 0), (255, 0, 0))
    assert both(fill=[red], fill_blend="screen") == ((255, 0, 0),) * 2
    assert both(fill=[half, "transparent"], fill_blend="screen") == ((0, 255, 0), (0, 0, 255))
    # One for each, or repeated where there are fewer.
    assert both(fill=["#0000ff", half, red], fill_blend="screen, normal") == ((0, 255, 255), (255, 0, 255))
    assert both(fill=["#0000ff", half, red], fill_blend="screen") == ((255, 255, 255), (255, 0, 255))
    assert both(fill=[]) == ((0, 0, 255),) * 2

    text_of_two = "linear-gradient(to right, #0f0 50%, #0000 50%), linear-gradient(#f00, #f00)"
    assert both(fill=text_of_two) == ((0, 255, 0), (255, 0, 0)) == both(paint=paint.fill(text_of_two))
    assert box(fill=text_of_two).own["fill"] == box(fill=text_of_two.split(", l")[0:1] + ["linear-gradient(#f00, #f00)"]).own["fill"]
    # A colour is no list, nor is a surface's name with its size.
    assert (box(fill=[1, 0, 0]).own["fill"], box(fill=["feed", 64, 36]).own["fill"]) == ((1, 0, 0), ("feed", 64, 36))
    for wrong in (dict(fill=[red, "nothing"]), dict(fill_blend="overly"), dict(fill_blend=[])):
        with pytest.raises(ValueError, match="'fill"):
            box(**wrong)

    each_shown([box(width=20, height=20, **declared) for declared in (
        dict(fill=[half, red]), dict(fill=[half, red], fill_blend="screen"), dict(fill=[red, half], fill_blend="screen"),
        dict(fill=red, fill_blend="screen"), dict(fill=[half, "currentcolor"], ink="#ffff00"), {})])

    # As many colours as before are mixed each with its own; any other list takes the place of the one before.
    tree = Tree(40, 20)
    for now, fill, shown in ((0.0, [red, "#00ff00"], None), (1.0, ["#0000ff", "#00ff00"], None),
                             (1.5, None, ((0.5, 0, 0.5, 1), (0, 1, 0, 1))), (9.0, [half] * 4, None), (9.5, None, (Linear,) * 4)):
        if fill is not None:
            tree.render(box(key="it", width=40, height=20, fill=fill, transition="1s linear"))
        tree.update(now)
        if shown is not None:
            painted = tree.find("it").own["fill"]
            assert (tuple(map(type, painted)) if shown[0] is Linear else painted) == shown
    tree.render(box(key="it", width=40, height=20, fill=red, transition="1s linear"))
    tree.update(10.0)
    assert tree.find("it").own["fill"] == red


def test_stops_outside_zero_and_one_stand_where_they_are_written_as_css_lays_them():
    def colours(fill, points, **declared):
        tree = Tree(100, 60)
        tree.render(box(width=100, height=60, fill=fill, **declared))
        image = pixels(tree)
        return [image.pixel(x, y)[:3] for x, y in points]

    def near(found, expected, within=3):
        return all(abs(a - b) <= within for pixel, wanted in zip(found, expected, strict=True)
                   for a, b in zip(pixel, wanted))

    # Red at -0.5 and blue at 1.5: the box shows the middle half of the colours between them.
    quarter, three_quarters, half = (191, 0, 64), (64, 0, 191), (128, 0, 128)
    beyond = (("#ff0000", -0.5), ("#0000ff", 1.5))
    assert near(colours(linear("to right", *beyond), ((0, 30), (99, 30))), [quarter, three_quarters])
    # A radial fill runs from its centre, where the colour is that at zero, to beyond its edge.
    circle = dict(shape="circle", size="closest-side")
    assert near(colours(radial(("#ff0000", -1), ("#0000ff", 1), **circle), ((50, 30),)), [half])
    assert near(colours(radial("#ff0000", ("#0000ff", 2), **circle), ((50, 30), (80, 30))), [(255, 0, 0), half])
    # Round the centre, the turn shows the stretch from zero to one.
    assert near(colours(sweep(*beyond), ((51, 1),)), [quarter], within=6)


def test_what_a_placed_element_holds_of_its_paint_is_taken_back_as_a_declaration():
    tree = Tree(100, 100, size=10)
    sides = {f"border_{side}_{what}": value for side in ("top", "right", "bottom", "left")
             for what, value in (("color", "#0f0"), ("style", "double"))}
    every = dict(fill=[linear("#f00", "#00f"), "currentcolor"], fill_blend="screen, normal", border_radius=("1em", 2), box_shadow=Shadow(1, 2, 3),
                 border_color=("#0f0", (1, 0, 0), "currentcolor"), border_style="solid dashed", **sides,
                 outline_color="currentcolor", outline_style="dotted", outline_width="0.1em", outline_offset="-1em",
                 stroke=[Stroke("#f00", width="1em", dasharray=("1em", 2)), "currentcolor"], stroke_width="0.2em",
                 stroke_linecap="round", stroke_linejoin="bevel", stroke_miterlimit=2, stroke_dasharray="1em 2 3",
                 stroke_dashoffset="1em", stroke_start=0.25, stroke_end=1.5, stroke_corners="1em",
                 stroke_alignment="outside",
                 shape=ROUND, opacity=0.5, blend="multiply", blur="0.2em", translate_x="50%", translate_y="1em",
                 rotate="45deg", scale=2, scale_x=0.5, scale_y=1.5, skew_x=0.1, skew_y="5deg",
                 transform_origin=("left", "1em"), filter="blur(2px)", backdrop_filter=["invert(1)", glow],
                 mask_image=linear("#000", "#0000"), mask_mode="luminance", mask_size=("1em", "50%"),
                 corner_shape="bevel round", offset_path='path("M0 0 L50 0")', offset_distance="50%",
                 offset_rotate="reverse 45deg")
    assert every.keys() == PAINT
    tree.render(box(key="a", **every))
    own = tree.find("a").own
    for name in PAINT:
        tree.render(box(key="b", **{name: own[name]}))
        assert tree.find("b").own[name] == own[name], name


def test_an_element_and_what_it_holds_meet_the_picture_as_one_group():
    tree = Tree(40, 40, fill="#808080")
    tree.render(box(box(width=10, height=10, fill="#ffffff"), key="group", width=20, height=20, fill="#ff0000",
                    opacity=0.5, blend="multiply", blur=2))
    expected = Graphics(40, 40)
    expected.no_stroke()
    expected.fill("#808080")
    expected.rect(0, 0, 40, 40)
    with expected.layer(opacity=0.5, blend="multiply", blur=2):
        expected.fill("#ff0000")
        expected.rect(0, 0, 20, 20)
        expected.fill("#ffffff")
        expected.rect(0, 0, 10, 10)
    assert tree.paint().transcript() == expected.finish().transcript()

    # Multiplied into mid grey, red keeps half its red and nothing else.
    tree.render(box(width=20, height=20, fill="#ff0000", blend="multiply"))
    assert pixels(tree).pixel(10, 10) == (128, 0, 0, 255) and pixels(tree).pixel(30, 30) == (128, 128, 128, 255)

    # An element faded to nothing is not painted, and neither is what it holds.
    tree.render(box(box(width=10, height=10, fill="#ffffff"), opacity=0))
    plain = Tree(40, 40, fill="#808080")
    plain.render([])
    assert tree.paint().transcript() == plain.paint().transcript()

    with pytest.raises(ValueError, match="'blur' takes a blur of zero or more"):
        box(blur=-1)
    with pytest.raises(TypeError, match="'blend' takes the name of a blend"):
        box(blend=3)


def test_siblings_are_painted_and_hit_in_the_order_of_their_z_index():
    tree = Tree(40, 20)

    def described(lifted):
        return row(box(key="a", width=20, height=20, fill="#ff0000", z_index=lifted),
                   box(key="b", width=20, height=20, fill="#00ff00", margin_left=-10))

    tree.render(described(None))
    assert pixels(tree).pixel(15, 10) == (0, 255, 0, 255) and tree.hit(15, 10) is tree.find("b")
    tree.render(described(1))
    assert pixels(tree).pixel(15, 10) == (255, 0, 0, 255) and tree.hit(15, 10) is tree.find("a")
    # It moves nothing, and it is the layout's depth for the element.
    assert tree.bounds("b") == (10, 0, 20, 20)
    assert (tree.find("a").place.z, tree.find("a").settings.z_index, tree.find("b").place.z) == (1.0, "1", 0.0)

    with pytest.raises(ValueError, match="on a box under BoxLayout: 'top' is not a value of 'z-index'"):
        tree.render(box(z_index="top"))


def test_what_layout_leaves_out_or_a_box_cuts_off_is_neither_painted_nor_hit(instrument):
    tree = Tree(60, 20, family=instrument, size=10)
    tree.render(row(box(text("abc"), key="gone", width=20, height=20, fill="#ff0000", display="none"),
                    box(key="shown", width=20, height=20, fill="#00ff00")))
    assert tree.bounds("shown") == (0, 0, 20, 20) and tree.hit(5, 5) is tree.find("shown")
    shown = tree.paint().transcript()
    assert "#ff0000" not in shown and "glyph" not in shown

    # What a box holds is cut to the box when it says so, and is then hit only inside it.
    def described(overflow):
        return box(box(key="inside", width=40, height=10, fill="#ff0000"),
                   key="frame", width=20, height=20, overflow=overflow)

    tree.render(described("visible"))
    assert pixels(tree).pixel(30, 5) == (255, 0, 0, 255) and tree.hit(30, 5) is tree.find("inside")
    tree.render(described("hidden"))
    assert pixels(tree).pixel(30, 5)[3] == 0 and tree.hit(30, 5) is None
    assert tree.hit(10, 5) is tree.find("inside") and tree.hit(10, 15) is tree.find("frame")


def test_an_image_element_takes_its_source_size_and_shows_a_maker():
    dial = Graphics(40, 20)
    dial.clear("#336699")
    tree = Tree(200, 60)
    tree.render(row(image(dial, key="natural"), image(dial, key="scaled", width=80), align_items="start"))
    assert tree.bounds("natural") == (0, 0, 40, 20)
    assert tree.bounds("scaled") == (40, 0, 80, 40)
    assert isinstance(tree.find("scaled"), Placed)

    shown = tree.picture().transcript()
    assert shown.count("#336699") == 2

    tree.render(image(object(), width=10, height=10))
    with pytest.raises(TypeError, match="an image element shows an image, a maker or a composition"):
        tree.paint()


def test_an_element_shows_a_composition_made_at_the_size_of_its_room(needs_device):
    from sigil.compositor import shader
    from sigil.painter import Painter
    from sigil.session import Frame

    # Red on the left half of whatever it fills, blue on the right, and as
    # green as it was made wide.
    halves = shader("""
    fn shade(uv: vec2<f32>) -> vec4<f32> {
        let side = select(vec3<f32>(0.0, 0.0, 1.0), vec3<f32>(1.0, 0.0, 0.0), uv.x < 0.5);
        return vec4<f32>(side.r, frame.resolution.x / 255.0, side.b, 1.0);
    }
    """)

    def over(graphics, placed):
        graphics.image(halves, 0, 0, placed.place.width, placed.place.height)

    tree = Tree(100, 40)
    tree.render(row(image(halves, key="element", width=40, height=20, padding=5, border_radius=4),
                    box(key="painted", width=60, height=40, paint=over)))
    painter = Painter()
    frame = Frame(100, 40, 0.0, 0, painter.surfaces, painter.composition(tree))
    # One composition, shown at two sizes: the element's content and the painted box.
    assert {(made.width, made.height) for made in frame.composed().values()} == {(30.0, 10.0), (60.0, 40.0)}
    drawn = frame.render("auto")
    assert drawn.pixel(10, 10) == (255, 30, 0, 255) and drawn.pixel(30, 10) == (0, 30, 255, 255)
    assert drawn.pixel(2, 2)[3] == 0, "the padding is left clear"
    assert drawn.pixel(50, 30) == (255, 60, 0, 255) and drawn.pixel(90, 30) == (0, 60, 255, 255)

    # With no painter at work the picture names a composition nothing makes.
    assert tree.paint().surfaces()[0].startswith("unpainted composition")


def test_an_image_is_fitted_to_the_room_its_element_has():
    room = (0, 0, 60, 60)
    fitted = {
        "fill": (0, 0, 60, 60),
        "contain": (0, 15, 60, 30),
        "cover": (-30, 0, 120, 60),
        "none": (10, 20, 40, 20),
    }
    assert {fit: IMAGE.fitted(fit, (40, 20), room) for fit in fitted} == fitted

    dial = Graphics(40, 20)
    dial.clear("#336699")
    tree = Tree(60, 60)
    tree.render(image(dial, key="shown", width=60, height=60, fit="contain"))
    image_ = pixels(tree)
    # All of the source shows, as large as fits, with the room left over above and below it.
    assert tree.bounds("shown") == (0, 0, 60, 60)
    assert [image_.pixel(30, y)[3] for y in (5, 20, 40, 55)] == [0, 255, 255, 0]

    # A source that runs over its room is cut to it, and to its rounded corners.
    tree.render(image(dial, width=60, height=60, fit="cover", padding=10, border_radius=30))
    image_ = pixels(tree)
    assert [image_.pixel(x, y)[3] for x, y in ((30, 30), (30, 5), (12, 12), (5, 30))] == [255, 0, 0, 0]

    with pytest.raises(ValueError, match="'fit' takes the way an image fits its box, one of fill, contain, cover, "
                                         "none, not 'stretch'"):
        image(dial, width=60, height=60, fit="stretch")


def test_text_casts_the_shadows_it_inherits(instrument):
    tree = Tree(100, 40, family=instrument, size=10, line_height=1.0, ink="#ffffff")
    tree.render(box(text("ab", key="shadowed"), text("ab", key="own", text_shadow=Shadow(0, 2, blur=4, color="#00ff00")),
                    text_shadow=[Shadow(1, 1, color="#ff0000"), Shadow(2, 2, color="#0000ff")], align_items="start"))
    lines = [line.strip() for line in tree.paint().transcript().splitlines()]
    colours = [next(word for word in line.split() if word.startswith("#")) for line in lines if line.startswith("glyphs")]
    # The last listed lies deepest, the text itself on top; a shadow moves nothing.
    assert colours == ["#0000ff", "#ff0000", "#ffffff", "#00ff00", "#ffffff"]
    assert sum(line.startswith("layer blur 2") for line in lines) == 1
    assert tree.bounds("shadowed") == (0, 0, 12, 10) and tree.bounds("own") == (0, 10, 12, 10)

    with pytest.raises(ValueError, match="'text_shadow' takes shadows with no spread and no inset"):
        text("ab", text_shadow=Shadow(spread=2))


def test_a_text_sets_its_spans_apart_as_one_paragraph(instrument):
    def colours(tree):
        lines = [line.strip() for line in tree.paint().transcript().splitlines()]
        return [next(word for word in line.split() if word.startswith("#")) for line in lines if line.startswith("glyphs")]

    # Text no span sets apart is its string, however it was written; a span among a box's children is text.
    assert text("a", "b", 3) == text("ab3") and text(span("ab")).content == "ab"
    assert box(span("a", weight=700)).children[0] == text(span("a", weight=700))
    # A span lies under the spans inside it, and its ink is the colour its stretch is set in.
    mixed = span("a", span("bc", span("d", ink="#0000ff"), size=20, ink="#ff0000"), "e", [None, "f"])
    assert flat(mixed) == ("abcdef", ((1, 4, {"size": 20, "color": "#ff0000"}), (3, 4, {"color": "#0000ff"})))
    assert flat(span("a", span("", ink="#ff0000"))) == ("a", ())

    tree = Tree(200, 60, family=instrument, size=10, line_height=1.0, ink="#ffffff", align_items="start")
    tree.render([text(mixed, key="mixed"), text("ab ", span("cd ef", ink="#00ff00"), key="broken", width=40),
                 text("a", span("b", ink="#00ff00"), key="shadowed", text_shadow=Shadow(1, 1, color="#ff00ff"))])
    placed = tree.find("mixed")
    # One paragraph: the span's size sets its own glyphs and the line they are on.
    assert [glyph.advance for glyph in placed.text.glyphs] == [6, 12, 12, 12, 6, 6]
    assert placed.bounds == (0, 0, 54, 20)
    # A span runs on over a line break.
    assert [(line.start, line.end) for line in tree.find("broken").text.lines] == [(0, 6), (6, 8)]
    # The ink paints what no span inks; a shadow is cast in its own colour by every span.
    assert colours(tree) == ["#ffffff", "#ff0000", "#0000ff", "#ffffff",
                             "#ffffff", "#00ff00", "#00ff00",
                             "#ff00ff", "#ff00ff", "#ffffff", "#00ff00"]

    # An ink stated anew sets nothing again, and the spans keep theirs.
    set_before = placed.text
    placed.set(ink="#ffff00")
    assert placed.text is set_before and colours(tree)[:4] == ["#ffff00", "#ff0000", "#0000ff", "#ffff00"]
    placed.set(content=span("ab", span("c", weight=700)))
    assert placed.text.text == "abc" and isinstance(placed.element.content, Span)

    with pytest.raises(TypeError, match="a span states type and ink, and 'fill' is neither"):
        span("a", fill="#ff0000")
    with pytest.raises(TypeError, match="a span's 'ink' takes a colour, not 3"):
        span("a", ink=3)
    with pytest.raises(TypeError, match="a part of a text is a string, a number or a span"):
        text("a", object())


def test_text_stands_in_columns_that_break_at_the_height_layout_gives(instrument):
    han = f"'Sigil Instrument Han Sans', '{instrument}'"
    passage = "\u4e2d\u3042\u4e2d\u3042ab"
    tree = Tree(400, 100, family=han, size=10, line_height=2.0, ink="#ffffff", flex_direction="row", align_items="start")
    tree.render([
        text(passage, key="free", writing_mode="vertical-rl"),
        text(passage, key="broken", writing_mode="vertical-rl", height=25),
        text(passage, key="roomy", writing_mode="vertical-rl", height=25, width=100),
        text(passage, key="from the left", writing_mode="vertical-lr", height=25, width=100),
        text("a\nb", key="paragraphs", paragraph_spacing=5),
    ])
    # A Han character and a kana advance a whole em and a Latin letter six tenths of one.
    assert tree.bounds("free") == (0, 0, 20, 52)
    # Two fit a column of twenty-five, and the element is as wide as its columns.
    assert tree.bounds("broken") == (20, 0, 60, 25)
    assert [(line.left, line.bottom) for line in tree.find("broken").text.lines] == [(40, 20), (20, 20), (0, 12)]
    lines = [line.strip() for line in tree.paint().transcript().splitlines() if "glyphs" in line]
    # Each text is five runs; where a run is drawn from ends its line.
    drawn = [lines[index * 5].rsplit(" at ", 1)[-1] for index in (1, 2, 3)]
    # Columns that stack from the right start at the right of a room wider than they need.
    assert drawn == ["(20, 0)", "(120, 0)", "(180, 0)"]
    assert tree.bounds("paragraphs") == (280, 0, 6, 45)

    with pytest.raises(ValueError, match="'writing_mode' takes horizontal-tb, vertical-rl or vertical-lr, not 'sideways'"):
        text("a", writing_mode="sideways")


def test_text_paints_the_lines_it_was_measured_to_have_whatever_whole_units_its_box_is_rounded_to(instrument):
    # Five letters and a space are 3.3 em, 33.198 at this size: they fit a third of 100 on one line, and would
    # not fit the 33 units the first and last boxes are rounded to.
    tree = Tree(100, 50, family=instrument, size=10.06, line_height=1.0, align_items="start", flex_direction="row")
    tree.render([text("aaaa a", key=index, flex_grow=1, flex_basis=0) for index in range(3)])
    assert [tree.bounds(index) for index in range(3)] == [(0, 0, 33, 11), (33, 0, 34, 11), (67, 0, 33, 11)]
    assert [len(tree.find(index).text.lines) for index in range(3)] == [1, 1, 1]
    runs = [line.strip() for line in tree.paint().transcript().splitlines() if line.strip().startswith("glyphs")]
    assert [run.split(" from ")[0] for run in runs] == ["glyphs 6 size 10.06"] * 3


def test_a_text_paints_the_lines_its_box_was_made_for_inside_its_padding_and_whatever_rooms_it_had_before(instrument):
    def painted(tree):
        placed = tree.find("t")
        return len(placed.text.lines), placed.inner[3], tree.paint().transcript()

    # 'on a' at this size is 24.15 wide: one line in a room 24.45 wide, two in one 23.85 wide.
    narrow = lambda inner, **declared: box(text("on a", key="t", **declared), width=inner + 2.6, padding=1.3)
    # Two words of four letters and a space are 51 wide: two to a line in a room of 60, one in a room of 50.
    padded = lambda inner, **declared: box(text("aaaa aaaa aaaa aaaa", key="t", **declared), width=inner,
                                           align_items="stretch")
    for size, rooms, described, lines in [
        (11.5, (23.85,), narrow, 2), (11.5, (23.85, 24.45, 23.85), narrow, 2),
        (11.5, (23.85, 80, 24.45, 23.85), narrow, 2), (11.5, (24.45, 23.85, 24.45), narrow, 1),
        (10, (60,), lambda room: padded(room, padding=5), 4), (10, (60,), lambda room: padded(room, border_width=5), 4),
        (10, (60,), lambda room: padded(room, padding_right=10), 4), (10, (50, 60, 50), padded, 4),
    ]:
        live = Tree(140, 80, family=instrument, size=size, line_height=1.0)
        for room in rooms:
            live.render(described(room))
            live.paint()
        fresh = Tree(140, 80, family=instrument, size=size, line_height=1.0)
        fresh.render(described(rooms[-1]))
        # As many lines as its box was made for, the picture of a tree that only ever had the last room.
        assert painted(live) == painted(fresh), rooms
        assert painted(live)[:2] == (lines, math.ceil(lines * size)), rooms


def test_a_text_set_in_a_room_rounded_to_whole_units_is_aligned_in_the_room_it_is_painted_in(instrument):
    def edges(align, inner):
        tree = Tree(140, 40, family=instrument, size=10)
        tree.render(box(text("on a", key="t", align=align), width=inner + 2.6, padding=1.3))
        placed = tree.find("t")
        set_text, x, _ = TEXT.placed(placed)
        glyphs = set_text.glyphs
        room_x, _, room_width, _ = placed.inner
        return (x + glyphs[0].x - room_x, room_x + room_width - (x + glyphs[-1].x + glyphs[-1].advance))

    for inner in (43.6, 43.5, 44.0, 44.4):
        # The last glyph of text aligned to the end ends where its box's room does, and centred text is as far
        # from either side.
        assert edges("end", inner)[1] == pytest.approx(0.0, abs=0.01), inner
        before, after = edges("center", inner)
        assert before == pytest.approx(after, abs=0.01), inner
        assert edges("start", inner)[0] == pytest.approx(0.0, abs=0.01), inner


def test_a_texts_box_is_never_shorter_or_narrower_than_what_is_set_in_it_wherever_it_stands(instrument):
    han = f"'Sigil Instrument Han Sans', '{instrument}'"
    for size in (13.7, 9.3, 10.0, 18.6):
        for offset in (0.0, 0.3, 0.6, 0.5, 0.9):
            for mode in ("horizontal-tb", "vertical-rl"):
                tree = Tree(200, 200, family=han, size=size, line_height=1.0, align_items="start",
                            flex_direction="row" if mode == "horizontal-tb" else "column")
                spacer = box(height=offset, width=10) if mode == "horizontal-tb" else box(width=offset, height=10)
                tree.render(box(spacer, text("ab中", key="t", writing_mode=mode),
                                flex_direction="column" if mode == "horizontal-tb" else "row", align_items="start"))
                placed = tree.find("t")
                set_text = placed.text
                _, _, width, height = placed.inner
                assert width >= set_text.width and height >= set_text.height, (size, offset, mode, placed.inner)


def test_a_text_whose_room_comes_back_to_a_length_it_had_finds_it_set(instrument, monkeypatch):
    from sigil.elements import kind as kinds

    lengths = []
    set_at = typesetting._Paragraph.layout
    monkeypatch.setattr(typesetting._Paragraph, "layout",
                        lambda paragraph, extent=None, flow=None: (lengths.append(extent), set_at(paragraph, extent, flow))[1])
    tree = Tree(400, 100, family=instrument, size=10)
    for frame in range(40):
        lengths.clear()
        # A room that moves among eight lengths and back, as an animation that repeats does.
        tree.render(box(text("signal steady", key="a"), text("and strong", key="b"), width=96 + frame % 8))
        tree.paint()
        if frame >= 8:
            assert lengths == [], frame
        assert all(len(tree.find(key).state["settings"]) <= kinds._KEPT for key in "ab")


def test_a_changed_text_is_made_ready_once_and_set_only_at_the_lengths_layout_asks_about(instrument, monkeypatch):
    made, lengths = [], []
    ready, set_at = typesetting._Paragraph.__init__, typesetting._Paragraph.layout
    monkeypatch.setattr(typesetting._Paragraph, "__init__",
                        lambda paragraph, text, **how: (made.append(text), ready(paragraph, text, **how))[1])
    monkeypatch.setattr(typesetting._Paragraph, "layout",
                        lambda paragraph, extent=None, flow=None: (lengths.append(extent), set_at(paragraph, extent, flow))[1])
    tree = Tree(200, 100, family=instrument, size=10, line_height=1.0)
    for label in ("one", "two"):
        made.clear(), lengths.clear()
        tree.render(box(text(f"signal {label}", key="label"), width=45.5))
        tree.lay_out()
        # Laid out, the text is set at the room its box gives it, the one question layout asks of it here.
        assert (made, lengths) == ([f"signal {label}"], [45.5])
        # Painted in a room rounded to whole units, it is painted as it was set.
        tree.paint()
        assert tree.find("label").inner[2] == 46 and lengths == [45.5]
    # Its box moving it sets nothing.
    tree.render(box(text("signal two", key="label"), width=45.5, padding_top=5))
    tree.paint()
    assert lengths == [45.5]


def test_what_a_text_keeps_of_how_it_was_set_is_bounded_however_its_width_moves(instrument):
    from sigil.elements import kind as kinds

    tree = Tree(400, 100, family=instrument, size=10)
    for frame in range(60):
        tree.render(box(text("signal steady and strong", key="label"), width=40 + frame))
        tree.paint()
        assert len(tree.find("label").state["settings"]) <= kinds._KEPT
    # What is kept is what the last frames asked for.
    assert 40 + 59 in tree.find("label").state["settings"]


def test_a_text_measures_as_wide_as_its_lines_with_their_indent_and_never_less_than_nothing(instrument):
    tree = Tree(400, 100, family=instrument, size=10, line_height=1.0, flex_direction="row", align_items="start")
    tree.render([text("ab cd", key="indented", indent=20), text("il", key="drawn together", letter_spacing=-8)])
    # Five characters of 6, 6, 3, 6 and 6, after an indent of 20, on one line.
    assert tree.bounds("indented") == (0, 0, 47, 10)
    assert len(tree.find("indented").text.lines) == 1
    # Two letters of 6 each spaced by -8 run back past where they start: they take no room, and are painted.
    together = tree.find("drawn together")
    assert [line.width for line in together.text.lines] == [-4]
    assert TEXT.measure(together, None, None, math.inf, math.inf)[0] == 0
    assert together.bounds[2] == 0 and "glyphs 2" in tree.paint().transcript()


def test_a_spans_ink_stated_anew_is_painted_with_nothing_set_again(instrument, monkeypatch):
    def colours(tree):
        lines = [line.strip() for line in tree.paint().transcript().splitlines()]
        return [next(word for word in line.split() if word.startswith("#")) for line in lines if line.startswith("glyphs")]

    tree = Tree(200, 60, family=instrument, size=10, ink="#ffffff", align_items="start")
    described = lambda ink: text("ab ", span("cd", ink=ink, underline=True), " ef", key="inked", width=40)
    tree.render(described("#ff0000"))
    # Two lines: the span's run among the first's, and the second's.
    assert colours(tree) == ["#ffffff", "#ff0000", "#ffffff", "#ffffff"]
    set_before = tree.find("inked").text
    lengths = []
    set_at = typesetting._Paragraph.layout
    monkeypatch.setattr(typesetting._Paragraph, "layout",
                        lambda paragraph, extent=None, flow=None: (lengths.append(extent), set_at(paragraph, extent, flow))[1])
    tree.render(described("#00ff00"))
    assert colours(tree) == ["#ffffff", "#00ff00", "#ffffff", "#ffffff"] and lengths == []
    # The text as it is placed is in the inks its spans state now, its lines and glyphs as they were set.
    placed = tree.find("inked").text
    assert placed.lines == set_before.lines and placed.glyphs == set_before.glyphs
    assert "fill rect" in tree.paint().transcript() and "#00ff00" in tree.paint().transcript().split("fill rect")[-1]
    # A span that states an ink where it stated none is set again.
    tree.render(text("ab ", span("cd", underline=True), " ef", key="inked", width=40))
    assert set(colours(tree)) == {"#ffffff"} and len(lengths) > 0


def test_how_a_text_is_set_is_refused_where_it_is_written_naming_what_was_written():
    refused = {
        lambda: text("a", wrap="nowrap"): "'wrap' takes wrap, balance or pretty, not 'nowrap'",
        lambda: text("a", writing_mode="sideways"): "'writing_mode' takes horizontal-tb, vertical-rl or vertical-lr",
        lambda: text("a", max_lines=-1): "'max_lines' takes",
        lambda: text("a", max_lines=1.5): "'max_lines' takes a whole number of lines, such as 2, not 1.5",
        lambda: text("a", max_lines=True): "'max_lines' takes a whole number of lines",
        lambda: text("a", ellipsis=3): "'ellipsis' takes the text that ends text not all set",
        lambda: text("a", hanging=1): "'hanging' takes True or False, not 1",
        lambda: text("a", indent="far"): "'indent' takes a number of units",
        lambda: text("a", indent=math.inf): "'indent' takes",
        lambda: text("a", paragraph_spacing=-1): "'paragraph_spacing' takes",
        lambda: text("a", align="middle"): "'align' takes one of start, center, end, left, right, justify, not 'middle'",
        lambda: text("a", features="liga"): "'features' takes CSS's settings as text: 'liga' is not a list of "
                                            "feature settings",
        lambda: rule(".x", variations='"wght"'): "in the rule '.x': 'variations' takes CSS's settings as text: ",
    }
    for call, sentence in refused.items():
        with pytest.raises((TypeError, ValueError), match=re.escape(sentence)):
            call()
    # What is taken is held as it is set by, a number of lines as a whole number.
    taken = text("a", wrap="balance", max_lines=2.0, indent=numpy.float32(4), paragraph_spacing=Fraction(1, 2),
                 features='"liga" 0, "tnum"', variations="normal")
    assert {name: taken.options[name] for name in ("max_lines", "indent", "paragraph_spacing")} == {
        "max_lines": 2, "indent": 4.0, "paragraph_spacing": 0.5}
    assert type(taken.options["max_lines"]) is int


def test_a_tree_is_a_maker_a_session_shows():
    from sigil import sketch
    from sigil.session import Session

    @sketch(size=(64, 32))
    class Shown:
        def setup(self):
            self.tree = Tree(64, 32, fill="#102030")

        def draw(self):
            self.tree.render(box(width=10, height=10, fill="#ffffff"))
            return self.tree

    frame = Session(Shown).run_to(0.0)
    image = frame.render("cpu")
    assert (image.width, image.height) == (64, 32)
    pixels = image.rgba8()
    assert tuple(pixels[:4]) == (255, 255, 255, 255) and tuple(pixels[-4:]) == (0x10, 0x20, 0x30, 255)


def test_what_is_mounted_is_changed_in_place_with_no_new_description(instrument):
    tree = Tree(200, 100, family=instrument, size=10, line_height=1.0)
    tree.render(row(box(text("abc", key="label"), key="a", width=30, height=20), box(key="b", width=30, height=20)))
    a, label = tree.find("a"), tree.find("label")

    a.set(width=50, fill="#ff0000", size=20)
    assert tree.find("a") is a and tree.bounds("a") == (0, 0, 50, 20)
    assert tree.bounds("b") == (50, 0, 30, 20)
    # The type an element states reaches the text in it.
    assert tree.find("label") is label and label.bounds == (0, 0, 50, 20)
    assert [line.width for line in label.text.lines] == [36]
    assert "#ff0000" in tree.paint().transcript()

    label.set(content="abcde", size=10)
    assert label.text.text == "abcde" and [line.width for line in label.text.lines] == [30]
    assert label.bounds == (0, 0, 50, 10)
    # Taking a declaration back leaves what was changed inside the element as it is.
    a.set(width=None, fill=None)
    assert label.text.text == "abcde" and tree.bounds("a") == (0, 0, 30, 20) and "#ff0000" not in tree.paint().transcript()

    tree.resize(100, 50)
    assert tree.root.bounds == (0, 0, 100, 50) and tree.find("a") is a

    tree.render(row(box(key="b")))
    with pytest.raises(ValueError, match="no longer mounted"):
        a.set(width=10)


def test_an_element_let_go_refuses_what_layout_would_give_it_as_it_refuses_a_statement():
    tree = Tree(100, 50)
    tree.render(box(text("a", key="label"), key="a", width=10, height=10))
    a, label = tree.find("a"), tree.find("label")
    tree.render(box(key="b"))
    asked = {"bounds": lambda placed: placed.bounds, "padding": lambda placed: placed.padding,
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
    with pytest.raises(TypeError):
        tree.render(box(colour="red"))
    with pytest.raises(ValueError, match="'bounds' is asked of an element no longer mounted"):
        b.bounds


def test_a_tree_is_not_described_while_it_paints_or_lays_out():
    tree = Tree(100, 50)

    def renders(graphics, placed):
        tree.render(box())

    def sets(graphics, placed):
        placed.set(fill="red")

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


def test_a_sketch_writes_a_kind_of_its_own_against_the_same_interface():
    class Meter(Kind):
        name = "meter"
        layout = {"height": "8px"}
        declares = PAINT | {"level"}
        measured = True

        def depends(self, placed):
            return placed.element.own["level"]

        def measure(self, placed, known_width, known_height, width, height):
            return (100 * placed.depends, 0)

        def paint(self, graphics, placed):
            # The box is painted before a kind is asked: this is the content alone.
            x, y, width, height = placed.inner
            graphics.no_stroke()
            graphics.fill(placed.ink)
            graphics.rect(x, y, width, height)

    METER = Meter()

    def meter(level, **declared):
        return Element(METER, level=level, **declared)

    tree = Tree(200, 50, ink="#00ff00")
    tree.render(box(meter(0.5, key="half", fill="#222222", padding=2), meter(0.25, key="quarter"),
                        align_items="start"))
    assert tree.bounds("half") == (0, 0, 54, 8)
    assert tree.find("half").inner == (2, 2, 50, 4)
    assert tree.bounds("quarter") == (0, 8, 25, 8)

    expected = Graphics(200, 50)
    expected.no_stroke()
    expected.fill("#222222")
    expected.rect(0, 0, 54, 8)
    expected.fill("#00ff00")
    expected.rect(2, 2, 50, 4)
    with expected.state():
        expected.translate(0, 8)
        expected.rect(0, 0, 25, 8)
    assert tree.paint().transcript() == expected.finish().transcript()

    # The same placed element measures anew when what its size depends on changes.
    tree.find("quarter").set(level=1.0)
    assert tree.bounds("quarter") == (0, 8, 100, 8)
    with pytest.raises(TypeError, match="'level' is not something a box declares"):
        tree.render(box(level=1))


def test_a_tree_places_by_whatever_layout_it_is_given(instrument):
    from dataclasses import dataclass

    from sigil.elements import Layout, Place

    class Fan(Layout):
        """Every element at its stated size, or its content's; children fanned out by a step from the corner.

        A child with a ``lift`` stands that much nearer than its siblings.
        """

        @dataclass(frozen=True)
        class Settings:
            width: float = 0.0
            height: float = 0.0
            lift: float = 0.0

        def __init__(self, step):
            self.step = step
            self.told = []

        def mounted(self, placed):
            self.told.append(("mounted", placed.key))

        def released(self, placed):
            self.told.append(("released", placed.key))

        def arrange(self, root, width, height):
            root.place = Place(0, 0, width, height)
            self.fan(root)

        def fan(self, placed):
            for index, child in enumerate(placed.children):
                kind = child.element.kind
                size = kind.measure(child, None, None, float("inf"), float("inf")) if kind.measured else (
                    child.settings.width, child.settings.height)
                child.place = Place(index * self.step[0], index * self.step[1], *size, z=child.settings.lift)
                self.fan(child)

    fan = Fan((10, 5))
    tree = Tree(100, 50, layout=fan, family=instrument, size=10, line_height=1.0)
    tree.render([box(text("abc", key="label"), key="a", width=20, height=20, fill="#ff0000"),
                     box(key="b", width=20, height=20)])
    assert tree.bounds("a") == (0, 0, 20, 20)
    assert tree.bounds("b") == (10, 5, 20, 20)
    assert tree.bounds("label") == (0, 0, 18, 10)
    assert tree.hit(25, 20) is tree.find("b")
    assert "#ff0000" in tree.paint().transcript()

    tree.render([box(key="b", width=20, height=20)])
    assert tree.bounds("b") == (0, 0, 20, 20)
    assert fan.told == [("mounted", None), ("mounted", "a"), ("mounted", "label"), ("mounted", "b"),
                        ("released", "label"), ("released", "a")]

    # A layout's settings are its own: the box layout's are not this one's, and the refusal says what is.
    assert Fan.settings() == {"width": "float", "height": "float", "lift": "float"}
    with pytest.raises(TypeError, match="'padding' is not something a box declares under Fan. "
                                        "Fan takes height, lift, width; a box itself declares"):
        tree.render(box(padding=4))

    # A setting named as a declaration of type would never reach its layout, so the tree refuses the layout.
    class Sized(Layout):
        @dataclass(frozen=True)
        class Settings:
            size: float = 0.0

    with pytest.raises(TypeError, match="Sized names a setting size, which every element already declares"):
        Tree(100, 50, layout=Sized())

    # The nearer of two that overlap is painted last and is the one a point hits.
    tree.render([box(key="near", width=20, height=20, lift=1, fill="#00ff00"),
                 box(key="far", width=20, height=20, fill="#0000ff")])
    assert tree.hit(15, 10) is tree.find("near")
    painted = tree.paint().transcript()
    assert painted.index("#0000ff") < painted.index("#00ff00")


GROUND, RED, GREEN, BLUE, WHITE = (0, 0, 0, 255), (255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255), (255, 255, 255, 255)
ROUND = _native.Path.circle(0, 0, 1)


def test_an_elements_shape_is_the_outline_its_painting_and_its_clip_follow():
    # A box forty units a side at (10, 10) whose shape is a circle: its
    # corner at (12, 12) lies in the box and outside the circle.
    tree = Tree(60, 60, fill="#000000", padding=10)
    tree.render(box(key="a", width=40, height=40, fill="#ff0000", border_width=4, border_color="#00ff00", shape=ROUND))
    image = pixels(tree)
    assert [image.pixel(*point) for point in ((30, 30), (17, 30), (12, 30), (30, 12), (12, 12), (47, 47))] == [
        RED, RED, GREEN, GREEN, GROUND, GROUND]
    # A shape is paint: the box stands where it stood, and its outline is a path from its own corner.
    assert tree.bounds("a") == (10, 10, 40, 40)
    assert tree.find("a").outline.bounds() == pytest.approx((0, 0, 40, 40))

    # A shadow is the shape's: cast outward it shows only outside the shape, and cast inward only inside it.
    tree.render(box(width=40, height=40, shape=ROUND, box_shadow=[
        Shadow(6, 0, color="#ffffff"), Shadow(6, 0, color="#0000ff", inset=True)]))
    image = pixels(tree)
    assert [image.pixel(*point) for point in ((53, 30), (30, 30), (13, 30), (12, 12))] == [WHITE, GROUND, BLUE, GROUND]

    # What the element holds is cut to the shape where the element cuts off what runs over.
    held = box(width=40, height=40, fill="#0000ff")
    tree.render(box(held, width=40, height=40, shape=ROUND, overflow="hidden"))
    assert [pixels(tree).pixel(*point) for point in ((30, 30), (12, 12))] == [BLUE, GROUND]
    tree.render(box(held, width=40, height=40, shape=ROUND))
    assert pixels(tree).pixel(12, 12) == BLUE

    # Only a box is grown, and only a box has a border of a width a side.
    tree.render(box(width=40, height=40, shape=ROUND, box_shadow=Shadow(spread=2)))
    with pytest.raises(ValueError, match="a shadow cast by a shape other than the box takes no spread"):
        tree.paint()
    tree.render(box(width=40, height=40, shape=ROUND, border_width=(2, 4), border_color="#00ff00"))
    with pytest.raises(ValueError, match="a border round a shape other than the box is one width on every side"):
        tree.paint()


def test_a_shape_is_a_path_stretched_over_the_box_or_a_function_of_its_size():
    tree = Tree(60, 60, fill="#000000", padding=10)
    # A triangle written two units by one covers the half of the box above its falling diagonal.
    tree.render(box(width=40, height=40, fill="#ff0000", shape=_native.Path.polygon([(3, 7), (5, 7), (3, 8)])))
    image = pixels(tree)
    assert [image.pixel(*point) for point in ((15, 15), (45, 45))] == [RED, GROUND]

    asked = []

    def left_half(width, height):
        asked.append((width, height))
        return _native.Path.rect(0, 0, width / 2, height)

    tree.render(box(width=40, height=20, fill="#ff0000", shape=left_half))
    image = pixels(tree)
    assert [image.pixel(*point) for point in ((20, 20), (40, 20))] == [RED, GROUND]
    assert set(asked) == {(40, 20)}

    with pytest.raises(TypeError, match="'shape' takes a path, which is stretched over the box, or a function"):
        box(shape="circle")
    tree.render(box(width=40, height=20, fill="#ff0000", shape=lambda width, height: (width, height)))
    with pytest.raises(TypeError, match="a shape answers a path for a box's width and height"):
        tree.paint()


def test_an_element_is_painted_by_the_steps_it_states():
    def usual(**stated):
        tree = Tree(60, 60, fill="#000000", padding=10, ink="#ffffff")
        tree.render(box(text("7"), key="a", width=40, height=40, fill="#ff0000", border_width=4,
                        border_color="#00ff00", box_shadow=Shadow(4, 4, color="#0000ff"), **stated))
        return tree

    # An element that states no steps is painted by its box and then what it shows.
    assert bytes(pixels(usual(paint=[paint.box, paint.content])).rgba8()) == bytes(pixels(usual()).rgba8())

    # The steps it states are all that paints it, each over the one before:
    # here the fill it declares is not among them.
    order = []

    def mark(graphics, placed):
        order.append(placed.key)
        graphics.no_stroke()
        graphics.fill("#ffffff")
        graphics.rect(0, 0, 6, 6)

    tree = usual(paint=[paint.fill("#0000ff"), paint.fill("#00ff00", ROUND), mark])
    image = pixels(tree)
    assert [image.pixel(*point) for point in ((12, 12), (47, 12), (30, 30))] == [WHITE, BLUE, GREEN]
    assert order == ["a"]

    # A border of a stated width is painted inside the outline and takes no room.
    tree = Tree(60, 60, fill="#000000", padding=10)
    tree.render(box(key="a", width=40, height=40, paint=[paint.fill("#ff0000"), paint.border("#00ff00", 4)]))
    image = pixels(tree)
    assert [image.pixel(*point) for point in ((12, 30), (15, 30))] == [GREEN, RED]
    assert tree.find("a").inner == (0, 0, 40, 40)

    # A shadow step places each shadow where it belongs: outside the outline, or inside it.
    tree.render(box(width=40, height=40, paint=[
        paint.shadow(Shadow(6, 0, color="#ffffff"), Shadow(6, 0, color="#0000ff", inset=True), shape=ROUND)]))
    image = pixels(tree)
    assert [image.pixel(*point) for point in ((53, 30), (30, 30), (13, 30))] == [WHITE, GROUND, BLUE]

    # What an element holds is painted over its steps, unless the list says where: a step after that lies over it.
    held = box(width=40, height=40, fill="#0000ff")
    tree.render(box(held, key="a", width=40, height=40, paint=[paint.fill("#ff0000"), mark]))
    assert [pixels(tree).pixel(*point) for point in ((12, 12), (30, 30))] == [BLUE, BLUE]
    tree.render(box(held, key="a", width=40, height=40, paint=[paint.fill("#ff0000"), paint.children, mark]))
    assert [pixels(tree).pixel(*point) for point in ((12, 12), (30, 30))] == [WHITE, BLUE]

    with pytest.raises(TypeError, match="'paint' takes a function of a graphics and the placed element, or a list"):
        box(paint="red")
    with pytest.raises(TypeError, match="'shadow' takes a Shadow or a list of them"):
        paint.shadow((0, 4, 8))
    with pytest.raises(TypeError, match="a border's width is a number of zero or more"):
        paint.border("#00ff00", "thick")


def test_what_an_author_draws_of_an_element_starts_in_its_ink_and_type_whether_a_step_a_canvas_or_a_kind(instrument):
    def drawn(graphics, placed=None):
        graphics.text("ab", 0, 20)
        graphics.rect(0, 30, 10, 10)

    class Drawn(Kind):
        name = "drawn"

        def paint(self, graphics, placed):
            drawn(graphics)

    kind, size = Drawn(), dict(width=80, height=60)
    ways = {"canvas": lambda: canvas(drawn, **size), "step": lambda: box(paint=drawn, **size),
            "steps": lambda: box(paint=[lambda graphics, placed: graphics.fill("#ffffff"), drawn], **size),
            "layer": lambda: box(paint=paint.layer(drawn), **size),
            "text": lambda: text("", paint=[paint.box, drawn], **size),
            "kind": lambda: Element(kind, **size), "kind's step": lambda: Element(kind, paint=paint.content, **size)}
    kept = Tree(80, 60, family=instrument)
    for ink, size_of_type in (("#2040ff", 18), ("#e0a020", 9)):
        shown = {}
        for name, way in ways.items():
            afresh = Tree(80, 60, family=instrument)
            for tree in (kept, afresh):
                tree.render(box(way(), ink=ink, size=size_of_type))
            shown[name] = bytes(pixels(kept).rgba8())
            assert shown[name] == bytes(pixels(afresh).rgba8()), name
        assert len(set(shown.values())) == 1, [name for name in shown if shown[name] != shown["canvas"]]


def test_a_layer_of_steps_is_painted_apart_and_laid_down_as_one_blended_faded_or_cut():
    red, green = paint.fill("#ff0000"), paint.fill("#00ff00")
    whole = Path.rect(0, 0, 40, 40)

    def painted(*steps, held=(), at=(20, 20), **declared):
        tree = Tree(40, 40)
        tree.render(box(*held, width=40, height=40, paint=list(steps), **declared))
        return pixels(tree).pixel(*at)

    assert painted(red, paint.layer(green, blend="screen")) == (255, 255, 0, 255)
    # Steps in one layer do not show through each other, and what one sets is not the next one's.
    assert painted(paint.layer(red, green, opacity=0.5)) == painted(paint.layer(green, opacity=0.5))
    assert painted(paint.layer(lambda graphics, placed: graphics.no_fill(),
                               lambda graphics, placed: graphics.rect(0, 0, 40, 40)), ink="#0000ff") == (0, 0, 255, 255)

    # Cut to the element's own outline whatever the step's shape is, or to a shape in its box.
    square = paint.fill("#ff0000", lambda width, height: whole)
    for clip, declared in ((True, dict(border_radius=20)), (True, dict(shape=ROUND)), (ROUND, {})):
        cut = paint.layer(square, clip=clip)
        assert (painted(cut, at=(2, 2), **declared), painted(cut, **declared)) == ((0, 0, 0, 0), (255, 0, 0, 255))
    assert painted(paint.layer(square), at=(2, 2), border_radius=20) == (255, 0, 0, 255)

    # What the element holds, painted in a layer, is not painted again after it, nor are its strokes.
    held = [box(width=40, height=40, fill="#0000ff")]
    assert painted(red, paint.layer(paint.children, opacity=0.0), held=held) == (255, 0, 0, 255)
    assert painted(red, paint.layer(paint.layer(paint.strokes), opacity=0.0), at=(1, 20), stroke="#0000ff",
                   stroke_width=8) == (255, 0, 0, 255)
    for wrong in (lambda: paint.layer("red"), lambda: paint.layer(red, clip="outline"),
                  lambda: paint.layer(red, blend="overly")):
        with pytest.raises((TypeError, ValueError), match="a layer holds steps|'clip' takes|'overly'"):
            wrong()


def test_a_bevel_lights_the_edge_of_an_outline_toward_the_light_and_shades_the_one_away_from_it():
    def edges(**declared):
        """The left, top, right and bottom edge of a grey box, and its middle."""
        tree = Tree(40, 40)
        tree.render(box(width=40, height=40, **declared))
        picture = pixels(tree)
        return [picture.pixel(x, y)[0] for x, y in ((0, 20), (20, 0), (39, 20), (20, 39), (20, 20))]

    left, top, right, bottom, middle = edges(paint=[paint.fill("#808080"), paint.bevel()])
    assert left == top > middle == 128 > right == bottom
    turned = edges(paint=[paint.fill("#808080"), paint.bevel(azimuth=0, depth=2, size=0, highlight="#fff", shadow="#000")])
    assert turned == [0, 128, 255, 128, 128]
    # It is two shadows an element may declare, and follows a shape it is handed.
    assert edges(paint=[paint.fill("#808080"), paint.bevel(depth=3, size=4, azimuth="90deg")]) == edges(
        fill="#808080", box_shadow=[Shadow(0, 3, 4, color="#00000080", inset=True),
                                    Shadow(0, -3, 4, color="#ffffffb3", inset=True)])
    inner = lambda width, height: Path.rect(10, 10, 20, 20)
    assert edges(paint=[paint.fill("#808080"), paint.bevel(shape=inner)]) == [128] * 5
    with pytest.raises(ValueError, match="'azimuth'"):
        paint.bevel(azimuth="sideways")


def test_a_length_is_a_number_of_units_or_text_that_names_px_pt_em_or_rem():
    # An element of size 10 in a root of size 20: an em is 10, a rem 20, and a point 96/72 of a unit.
    widths = {30: 30, "30px": 30, "30pt": 40, "1.5em": 15, "0.75rem": 15, " 2e1px ": 20}
    tree = Tree(200, 100, size=20, align_items="start")
    tree.render([box(key=str(given), width=given, height=1, size=10) for given in widths])
    assert {given: tree.bounds(str(given))[2] for given in widths} == widths

    # A number is any that Python reads as one: numpy's, or a fraction.
    for number in (numpy.int64(12), numpy.float32(12), Fraction(12)):
        tree = Tree(200, 100, size=number, align_items="start")
        tree.render(text(span("a", size=number, word_spacing=number), key="a", size=number, letter_spacing=number,
                         word_spacing=number, line_height=numpy.float32(1), border_radius=number, blur=number,
                         translate_x=number, box_shadow=Shadow(number, number)))
        placed = tree.find("a")
        assert (placed.inherited["size"], placed.own["border_radius"], placed.own["translate_x"]) == (12, 12, (12, False))

    # A tree that states no size has a root of 16.
    tree = Tree(200, 100, align_items="start")
    tree.render(box(key="a", width="1rem", height="1em"))
    assert tree.bounds("a")[2:] == (16, 16)


def test_in_size_an_em_is_times_the_size_it_is_in_and_in_the_roots_own_size_times_16(instrument):
    sizes = {"2em": 20, "2rem": 32, 15: 15, "15pt": 20}
    tree = Tree(300, 100, family=instrument, line_height=1.0, align_items="start")
    tree.render(box((text("abcde", key=str(given), size=given) for given in sizes), size=10, align_items="start"))
    assert {given: tree.find(str(given)).inherited["size"] for given in sizes} == sizes
    # Text is measured in the size it resolved to: five letters of 0.6 em, a line of one em.
    assert [tree.bounds(str(given))[2:] for given in sizes] == [(3 * size, size) for size in sizes.values()]

    roots = {"1.5em": 24, "1.5rem": 24, "12pt": 16}
    for given, size in roots.items():
        tree = Tree(100, 100, size=given, padding="1rem")
        tree.render(box(key="a", width="1rem", height="1em"))
        assert (tree.root.inherited["size"], tree.bounds("a")) == (size, (size, size, size, size))


def test_every_declaration_that_takes_a_length_takes_them():
    # An element of size 10 in a root of size 20: an em is 10, a rem 20, and six points are 8.
    tree = Tree(400, 200, size=20)

    def placed(**declared):
        tree.render(box(key="it", **{"size": 10, **declared}))
        return tree.find("it")

    settings = {
        ("padding", "0.5rem 1.5em"): "10px 15px",
        ("padding", ("0.5rem", 24)): "10px 24px",
        ("margin_left", "-1em"): "-10px",
        ("width", "6pt"): "8px",
        ("grid_template_columns", "1fr 2em"): "1fr 20px",
        ("grid_template_columns", "repeat(2, 10em)"): "repeat(2, 100px)",
        ("grid_template_columns", "minmax(4rem, 1fr)"): "minmax(80px, 1fr)",
    }
    assert {(name, value): getattr(placed(**{name: value}).settings, name) for name, value in settings} == settings

    own = {
        ("border_radius", "0.5em"): 5.0,
        ("border_radius", ("1em", "6pt", 0)): (10.0, 8.0, 0.0, 8.0),
        ("blur", "0.1rem"): 2.0,
        ("translate_x", "1em"): (10.0, False),
        ("translate_y", "6pt"): (8.0, False),
        ("transform_origin", ("1em", "50%")): ((10.0, False), (0.5, True)),
        ("box_shadow", Shadow("1em", "1rem", "6pt", "-0.5em")): (Shadow(10, 20, 8, -5),),
    }
    assert {(name, value): placed(**{name: value}).own[name] for name, value in own} == own

    inherited = {
        # In ``size`` itself an em is times the size the element is in, the root's.
        ("size", "1.5em"): 30.0,
        ("letter_spacing", "6pt"): 8.0,
        ("word_spacing", "0.5rem"): 10.0,
        ("text_shadow", Shadow("1em", "0.1rem")): (Shadow(10, 2),),
    }
    assert {(name, value): placed(**{name: value}).inherited[name] for name, value in inherited} == inherited

    # On a span in a text of size 10, whose own size an em of its spacing is times.
    spanned = {
        ("size", "1.5em"): 15.0,
        ("size", "1rem"): 20.0,
        ("size", "12pt"): 16.0,
        ("letter_spacing", "0.5em"): 5.0,
        ("letter_spacing", "6pt"): 8.0,
        ("word_spacing", "1em"): 10.0,
        ("word_spacing", "0.5rem"): 10.0,
        ("word_spacing", "3pt"): 4.0,
    }

    def shows(name, value):
        tree.render(text("a", span("b", **{name: value}), key="it", size=10))
        return tree.find("it").shows.parts[1].style[name]

    assert {(name, value): shows(name, value) for name, value in spanned} == spanned

    # The settings a kind starts its elements from, read as the element's own are.
    class Started(Kind):
        name = "started"
        layout = {"width": "2em", "height": "6pt", "padding": "0.5rem 1em"}

    tree.render(Element(Started(), key="it", size=10))
    started = tree.find("it").settings
    assert (started.width, started.height, started.padding) == ("20px", "8px", "10px 10px")


def test_a_percentage_is_taken_in_box_properties_transforms_and_a_gradients_at_and_stops_and_nowhere_else():
    tree = Tree(200, 100)
    tree.render(box(key="a", width="50%", height=10, translate_x="50%", transform_origin=("0%", "100%")))
    assert tree.bounds("a") == (0, 0, 100, 10) and tree.find("a").transform == Transform.translate(50, 0)
    laid = radial(("#000000", "20%"), "#ffffff", at=("25%", "75%"))
    assert (laid.stops[0][0], laid.at) == (0.2, ((0.25, True), (0.75, True)))

    refused = {
        lambda: box(size="50%"): "'50%' is not a length for 'size'",
        lambda: box(letter_spacing="10%"): "'10%' is not a length for 'letter_spacing'",
        lambda: box(word_spacing="10%"): "'10%' is not a length for 'word_spacing'",
        lambda: box(border_radius="50%"): "'border_radius' takes a length",
        lambda: box(blur="5%"): "'5%' is not a length for 'blur'",
        lambda: span("a", size="50%"): "'50%' is not a length for 'size'",
        lambda: Shadow("10%"): "a shadow's x is a length",
    }
    for call, sentence in refused.items():
        with pytest.raises((TypeError, ValueError), match=sentence):
            call()


def test_line_height_is_a_multiple_of_the_size_of_each_text_or_a_length_for_all_of_them(instrument):
    tree = Tree(200, 400, family=instrument, size=10, align_items="start")
    heights = lambda **stated: [tree.bounds(key)[3] for key in ("same", "larger")
                                if tree.render(box(text("a", key="same"), text("a", key="larger", size=20), **stated))
                                is None]
    assert heights(line_height=2) == [20, 40]
    # A length is inherited as what it came to where it was stated.
    assert heights(line_height="24px") == heights(line_height="18pt") == heights(line_height="2.4rem") == [24, 24]
    assert heights(line_height="1.5em") == [15, 15]
    assert heights(line_height=var("tall"), variables={"tall": "3em"}) == [30, 30]
    tree.render(text("a", key="own", size=20, line_height="1.5em"))
    assert tree.bounds("own")[3] == 30

    for value in ("2", "tall", "150%", "1.2 em", ""):
        for call in (lambda: text("a", line_height=value), lambda: box(line_height=value),
                     lambda: span("a", line_height=value), lambda: Tree(10, 10, line_height=value)):
            with pytest.raises(ValueError, match="'line_height' takes a multiple of the size, a number such as 1.2, a len"):
                call()
    for value in (-1, "-2px", "-0.5em"):
        with pytest.raises(ValueError, match="'line_height' takes .*is below 0"):
            text("a", line_height=value)


def test_a_span_states_a_line_height_as_a_text_does_its_ems_times_its_own_size(instrument):
    tree = Tree(200, 400, family=instrument, size=10, line_height=1.0, align_items="start")

    def height(**stated):
        tree.render(text("a ", span("b", **stated), key="a"))
        return tree.bounds("a")[3]

    assert (height(), height(line_height=3), height(line_height="40px")) == (10, 30, 40)
    assert (height(size=20, line_height="2em"), height(line_height="5rem")) == (40, 50)
    tree.render(text("a ", span("b", size=20, line_height="normal"), key="a", line_height="12px"))
    fresh = Tree(200, 400, family=instrument, size=10, align_items="start")
    fresh.render(text(span("b", size=20), key="a"))
    assert tree.bounds("a")[3] == fresh.bounds("a")[3] > 12


def test_line_height_passes_between_two_lengths_and_jumps_between_a_length_and_a_number(instrument):
    tree = Tree(200, 400, family=instrument, size=10, align_items="start")

    def halfway(start, end):
        tree.render(None)
        for value in (start, end):
            tree.render(text("a", key="a", line_height=value, transition="line_height 1s linear"))
            tree.update(0.0)
        tree.update(0.25)
        return tree.bounds("a")[3]

    assert halfway("20px", "40px") == 25
    assert halfway(1, 5) == 20
    assert halfway("20px", 4) == 40


def test_a_normal_line_height_is_the_face_s_own_whatever_it_is_in(instrument):
    tree = Tree(100, 100, family=instrument, size=10, align_items="start")
    tree.render(text("a", key="a"))
    unasked = tree.bounds("a")[3]
    tree.render(box(text("a", key="a", line_height="normal"), line_height=4))
    assert tree.bounds("a")[3] == unasked != 40


def test_spacing_and_text_shadows_in_ems_are_times_the_size_that_states_them_and_inherited_in_units(instrument):
    tree = Tree(300, 100, family=instrument, line_height=1.0, ink="#ffffff", align_items="start")
    tree.render(box(text("ab", key="near"), box(text("ab", key="far"), size=40),
                    size=10, letter_spacing="0.1em", word_spacing="0.5em", text_shadow=Shadow("0.1em", "0.2em"),
                    align_items="start"))
    near, far = tree.find("near"), tree.find("far")
    assert [(placed.inherited["letter_spacing"], placed.inherited["word_spacing"], placed.inherited["text_shadow"])
            for placed in (near, far)] == [(1.0, 5.0, (Shadow(1, 2),))] * 2
    # A letter of 0.6 em advances by the spacing besides, whatever size it is set in.
    assert [glyph.advance for glyph in near.text.glyphs] == [7, 7]
    assert [glyph.advance for glyph in far.text.glyphs] == [25, 25]


def test_a_spans_size_in_ems_is_times_the_size_of_the_text_or_span_it_is_in(instrument):
    tree = Tree(300, 100, family=instrument, line_height=1.0, size=20, align_items="start")
    tree.render(text("a", span("b", span("c", size="0.5em"), size="2em", letter_spacing="0.1em"),
                     span("d", size="1rem"), key="mixed", size=10))
    # The text is 10; the outer span 2em of that, spaced by a tenth of its own 20; the span in it half of 20,
    # spaced as the span round it is; the last a rem, the root's 20.
    assert [glyph.advance for glyph in tree.find("mixed").text.glyphs] == [6, 14, 8, 12]


def test_when_the_size_an_em_or_rem_is_times_changes_every_length_from_it_changes(instrument):
    tree = Tree(300, 100, family=instrument, line_height=1.0, align_items="start")

    def described(size):
        return box(box(key="inner", width="2em", height="1rem", border_radius="0.5em"),
                   text("ab", key="label", size="1.5em"), key="outer", size=size, align_items="start")

    def lengths():
        inner, label = tree.find("inner"), tree.find("label")
        return (inner.bounds[2:], inner.own["border_radius"], label.bounds[2:])

    tree.render(described(10))
    inner = tree.find("inner")
    assert lengths() == ((20, 16), 5.0, (18, 15))
    # By a new description of the element round them.
    tree.render(described(20))
    assert tree.find("inner") is inner and lengths() == ((40, 16), 10.0, (36, 30))
    # By stating the size anew on what is mounted.
    tree.find("outer").set(size=40)
    assert lengths() == ((80, 16), 20.0, (72, 60))
    # By stating the root's size anew, which a rem is times; a new description restates the root as the tree has it.
    tree.root.set(size=32)
    assert lengths() == ((80, 32), 20.0, (72, 60))
    tree.render(described(40))
    assert lengths() == ((80, 16), 20.0, (72, 60))


def test_a_paint_or_type_declaration_a_span_or_a_shadow_given_what_is_not_a_length_is_refused_where_written():
    refused = {
        lambda: text("a", size="big"): "'big' is not a length for 'size'",
        lambda: box(letter_spacing=True): "'letter_spacing' takes a length",
        lambda: box(word_spacing="1ex"): "'1ex' is not a length for 'word_spacing'",
        lambda: box(blur="soft"): "'soft' is not a length for 'blur'",
        lambda: box(translate_y="2vh"): "'2vh' is not a length for 'translate_y'",
        lambda: span("a", size="big"): "'big' is not a length for 'size'",
        lambda: Shadow(blur="soft"): "a shadow's blur is a length",
        lambda: Tree(100, 100, size="big"): "'big' is not a length for 'size'",
        # Where no type is, an em or a rem has nothing to be times.
        lambda: radial("#000000", "#ffffff", at=("1em", "50%")): "'1em' is not a length for 'at'",
        lambda: paint.shadow(Shadow("1em")): "a shadow a step paints is in units",
    }
    for call, sentence in refused.items():
        with pytest.raises((TypeError, ValueError), match=sentence):
            call()


def test_a_layout_setting_the_layout_cannot_take_is_refused_when_the_tree_is_rendered():
    refusals = {
        ("width", "1em wide"): "'16px wide' is not a value of 'width', which is '1em wide' with its lengths in px",
        ("padding", "1ex"): "'1ex' is not a value of 'padding'",
        ("padding", "1e400em"): "'padding' takes numbers no further than 16777216 from zero, not '1e400em'",
        ("width", "1e400pt"): "'width' takes numbers no further than 16777216 from zero, not '1e400pt'",
    }
    for (name, value), sentence in refusals.items():
        written = box(**{name: value})
        with pytest.raises(ValueError, match=f"on a box under BoxLayout: {re.escape(sentence)}"):
            Tree(100, 100).render(box(written))
    # A part of a tuple is a number or text, never another tuple.
    with pytest.raises(TypeError, match=re.escape("'padding' takes a number or CSS text, not (1, 2)")):
        Tree(100, 100).render(box(padding=(8, (1, 2))))


def test_every_number_an_element_declares_out_of_its_range_is_refused_when_written_or_rendered_naming_it():
    nan, inf = math.nan, math.inf
    refused = [
        # Type: a size is zero or more, a weight from 1 to 1000, a width of the face and a line height zero or more.
        (lambda: text("a", size=-16), "size"), (lambda: text("a", size=nan), "size"),
        (lambda: text("a", size="1e400em"), "size"), (lambda: Tree(100, 100, size="-1em"), "size"),
        (lambda: text("a", letter_spacing=nan), "letter_spacing"), (lambda: text("a", word_spacing=inf), "word_spacing"),
        (lambda: text("a", line_height=-1), "line_height"), (lambda: text("a", line_height=nan), "line_height"),
        (lambda: text("a", weight=0), "weight"), (lambda: text("a", weight=nan), "weight"),
        (lambda: text("a", weight=1001), "weight"), (lambda: text("a", stretch=-1), "stretch"),
        (lambda: span("a", size=-1), "size"), (lambda: span("a", weight=2000), "weight"),
        # Layout: padding, borders, gaps and sizes are zero or more, an aspect ratio above zero, and every length
        # within what layout's single precision holds.
        (lambda: box(padding=-10), "padding"), (lambda: box(padding="-10px"), "padding"),
        (lambda: box(padding=(1, "-1em")), "padding"), (lambda: box(gap=-10), "gap"),
        (lambda: box(border_width=-3), "border_width"), (lambda: box(width=-5), "width"),
        (lambda: box(padding=1e40), "padding"), (lambda: box(width=1e40), "width"),
        (lambda: box(width="1e400px"), "width"), (lambda: box(width=nan), "width"),
        (lambda: box(aspect_ratio=0), "aspect_ratio"), (lambda: box(aspect_ratio=-1), "aspect_ratio"),
        (lambda: box(flex_grow=-1), "flex_grow"), (lambda: box(z_index=nan), "z_index"),
        (lambda: box(grid_template_columns="repeat(2, -10px)"), "grid_template_columns"),
        (lambda: box(layout=BoxLayout.Settings(min_height=-1)), "min_height"),
        # Paint: a blur is zero or more, and every number is finite and within the same reach.
        (lambda: box(opacity=nan), "opacity"), (lambda: box(blur=inf), "blur"), (lambda: box(blur=1e30), "blur"),
        (lambda: box(rotate=inf), "rotate"), (lambda: box(rotate="infdeg"), "rotate"), (lambda: box(scale=nan), "scale"),
        (lambda: box(translate_x=inf), "translate_x"), (lambda: box(translate_x="nan%"), "translate_x"),
        (lambda: box(border_radius=inf), "border_radius"), (lambda: box(border_radius=(1, nan)), "border_radius"),
        (lambda: box(transform_origin=(nan, 0)), "transform_origin"),
        (lambda: Shadow(nan, 0, 2), "x"), (lambda: Shadow(0, 0, 2, inf), "spread"),
        (lambda: linear(("#f00", nan), "#00f"), "a stop"), (lambda: linear(nan, "#f00", "#00f"), "linear"),
        (lambda: sweep("#f00", "#00f", start=inf), "start"),
        (lambda: box(classes="a", sheet=[rule(".a", padding=-1)]), "padding"), (lambda: rule(".a", size=-1), "size"),
    ]
    for make, name in refused:
        # Refused when written or when rendered, never later: laying out and painting see only numbers in range.
        with pytest.raises(ValueError, match=re.escape(name)):
            Tree(100, 100).render(box(make()))

    # However far an integer or a fraction is written, it is out of range, not other than a number.
    beyond = "takes numbers no further than 16777216 from zero"
    signed = ("z_index", "rotate", "translate_x", "letter_spacing")
    for far in (10 ** 400, -10 ** 400, Fraction(10 ** 400)):
        for name in signed if far < 0 else ("width", "padding", "size", "opacity", "border_radius", "blur",
                                            "weight") + signed:
            with pytest.raises(ValueError, match=f"'{name}' {beyond}"):
                Tree(100, 100).render(box(**{name: far}))
            with pytest.raises(ValueError, match=f"'{name}' {beyond}"):
                Tree(100, 100).render(box(classes="a", sheet=[rule(".a", **{name: far})]))
            tree = Tree(100, 100)
            tree.render(box(key="a"))
            with pytest.raises(ValueError, match=f"'{name}' {beyond}"):
                tree.find("a").set(**{name: far})
        with pytest.raises(ValueError, match=f"'x' {beyond}"):
            Shadow(far)
        with pytest.raises(ValueError, match=f"'a stop' {beyond}"):
            linear(("#f00", far), "#00f")

    # What CSS clamps is clamped: an opacity is read from 0 to 1.
    tree = Tree(100, 100)
    tree.render([box(key="over", opacity=10), box(key="under", opacity=-1)])
    assert (tree.find("over").own["opacity"], tree.find("under").own["opacity"]) == (1.0, 0.0)


def test_every_number_declaration_takes_what_python_reads_as_a_number_but_a_truth_value():
    from decimal import Decimal

    declared = {"width": 12, "padding": 12, "flex_grow": 12, "z_index": 12, "rotate": 12, "scale": 12, "opacity": 1,
                "size": 12, "blur": 12, "line_height": 12, "weight": 500, "stretch": 2, "letter_spacing": 12}
    read = {"width": "12px", "padding": "12px", "flex_grow": "12", "z_index": "12", "rotate": 12.0, "scale": 12.0,
            "opacity": 1.0, "size": 12.0, "blur": 12.0, "line_height": 12.0, "weight": 500.0, "stretch": 2.0,
            "letter_spacing": 12.0}

    def placed(**given):
        tree = Tree(100, 100)
        tree.render(box(key="a", **given))
        found = tree.find("a")
        return {name: getattr(found.settings, name) if name in LAYOUT else found.own.get(name, found.inherited.get(name))
                for name in given}

    for kind in (numpy.float32, numpy.int64, numpy.float64, Fraction, Decimal, float):
        given = {name: kind(str(value)) if kind in (Fraction, Decimal) else kind(value) for name, value in declared.items()}
        assert placed(**given) == read, kind
    for name in declared:
        for truth in (True, numpy.bool_(True), numpy.bool_(False)):
            with pytest.raises(TypeError, match=f"'{name}' takes"):
                Tree(100, 100).render(box(**{name: truth}))
    # A stop's place and a direction are numbers too.
    assert linear(numpy.float32(0.5), ("#f00", Fraction(1, 4)), "#00f") == linear(0.5, ("#f00", 0.25), "#00f")

    # A setting written as numpy's number and then otherwise is read again each time, as Python's is.
    tree = Tree(100, 100)
    for padding in (numpy.float32(4), (4, 8), "2px 6px", numpy.int64(3), [1, 2], 5):
        tree.render(box(box(key="card", padding=padding, margin=padding)))
        expected = Tree(100, 100)
        expected.render(box(box(key="card", padding=padding, margin=padding)))
        assert tree.find("card").padding == expected.find("card").padding, padding
        assert tree.bounds("card") == expected.bounds("card"), padding


def test_a_measured_size_that_is_not_a_finite_number_is_refused_naming_the_kind_and_one_below_zero_is_none():
    class Block(Kind):
        name = "block"
        measured = True

        def depends(self, placed):
            return placed.element.content

        def measure(self, placed, known_width, known_height, width, height):
            return placed.element.content

    block = Block()
    tree = Tree(100, 100, align_items="start")
    tree.render(Element(block, content=(-10.0, 5.0), key="a"))
    assert tree.bounds("a") == (0, 0, 0, 5)
    tree.render(Element(block, content=(math.nan, 5.0), key="a"))
    with pytest.raises(ValueError, match="a block measured its content as \\(nan, 5.0\\)"):
        tree.lay_out()


def test_an_animated_length_is_read_once_a_frame_and_what_the_box_layout_keeps_of_values_is_bounded():
    tree = Tree(400, 100, align_items="start")
    layout = tree.layout
    told = []

    class Told:
        """The layout's boxes, with every value given to one told."""

        def __init__(self, boxes):
            self.boxes = boxes

        def __getattr__(self, name):
            return getattr(self.boxes, name)

        def set(self, handle, name, value):
            told.append((name, value))
            return self.boxes.set(handle, name, value)

    layout._boxes = Told(layout._boxes)
    frames = 3000
    for frame in range(frames):
        tree.render(box(key="a", width=frame / 10, height=f"{frame / 1000}em",
                        grid_template_columns=f"repeat(2, {frame}px)", display="grid"))
        tree.lay_out()
    last = tree.find("a").settings
    assert (last.width, last.height) == (f"{(frames - 1) / 10:g}px", f"{16 * (frames - 1) / 1000:g}px")
    # A length is given to the layout once a frame, by the box it is given to, whether written as a number or in ems.
    assert sum(name == "width" for name, _ in told) == frames + frames   # the element's own, and the surface's
    assert sum(name == "height" for name, _ in told) == frames + frames
    # CSS text is tried once before it is given, and what the layout keeps of the text it tried stays bounded.
    assert sum(name == "grid-template-columns" for name, _ in told) == 2 * frames
    assert len(layout._accepted) <= layout._accepted.bound


def test_a_layout_of_a_sketchs_own_is_given_its_settings_as_written():
    sizes = []

    class Strip(Layout):
        @dataclass(frozen=True)
        class Settings:
            reach: object = 10.0
            caption: str = ""

        def read(self, element, em=16.0, rem=16.0):
            sizes.append((em, rem))
            return super().read(element, em, rem)

        def arrange(self, root, width, height):
            root.place = Place(0, 0, width, height)

    tree = Tree(100, 100, layout=Strip(), size=10)
    tree.render(box(key="a", reach="2em", caption="set in 12pt type, 2em wide", size=20))
    assert vars(tree.find("a").settings) == {"reach": "2em", "caption": "set in 12pt type, 2em wide"}
    # It is told the sizes an em and a rem there are times: the element's own type and the root's.
    assert sizes[-1] == (20, 10)

    # What a kind starts its elements from lies beneath what a rule and the element state, as under the box layout.
    class Started(Kind):
        name = "started"
        layout = {"reach": 20.0}

    started = Started()
    tree = Tree(100, 100, layout=Strip(), sheet=[rule(".far", reach=40.0)])
    tree.render([Element(started, key="own", reach=60.0), Element(started, key="ruled", classes="far"),
                 Element(started, key="unstated")])
    assert [tree.find(key).settings.reach for key in ("own", "ruled", "unstated")] == [60.0, 40.0, 20.0]


def test_the_surface_is_the_trees_width_by_height_at_its_corner_whatever_it_or_a_rule_states():
    stated = [dict(margin=20), dict(position="absolute", left=30, top=5), dict(max_width=50), dict(min_width=400),
              dict(sheet=[rule(":root", width=10, height=10)]), dict(inset=7, position="relative"), dict(padding=10, box_sizing="content-box"),
              dict(sheet=[rule("*", margin=8)]), dict(sheet=[rule(":root", margin_left=8, max_height=5)])]
    for declared in stated:
        tree = Tree(200, 100, **declared)
        tree.render(box(key="a", flex_grow=1))
        assert tree.root.bounds == (0, 0, 200, 100), declared
    # What it states of its own room stands: the padding still holds what it holds in.
    tree = Tree(200, 100, padding=10)
    tree.render(box(key="a", flex_grow=1))
    assert tree.bounds("a") == (10, 10, 180, 80)


def test_a_placed_element_holds_its_declarations_as_the_tree_made_them_every_length_in_units():
    tree = Tree(200, 100, size=20)
    tree.render([box(key="relative", width="1rem", height=10, size=10, translate_x="1em", fill="#ff0000"),
                 box(key="plain", width=20, height=10, translate_x=10, fill="#ff0000")])
    relative, plain = tree.find("relative"), tree.find("plain")
    # The element is the description as it was written.
    assert relative.element.own == {"translate_x": ("1em", False), "fill": "#ff0000"}
    assert relative.element.settings == {"width": "1rem", "height": 10}
    assert (relative.own, relative.settings.width) == ({"translate_x": (10.0, False), "fill": "#ff0000"}, "20px")
    # An element that states no em or rem is placed with its own declarations, not a copy of them.
    assert plain.own is plain.element._own
    assert relative.transform == plain.transform == Transform.translate(10, 0)

    # What is painted is the same whichever way a length was written.
    def painted(**declared):
        return Tree(100, 100, size=20).picture(box(**declared)).transcript()

    assert painted(width="2.5rem", height="30pt", size=10, fill="#ffffff", border_radius="1em", blur="0.1rem",
                   box_shadow=Shadow("0.5em", "6pt", "1em")) == \
        painted(width=50, height=40, size=10, fill="#ffffff", border_radius=10, blur=2, box_shadow=Shadow(5, 8, 10))


def test_every_element_takes_classes_in_one_text_or_a_list_and_two_that_differ_only_in_classes_are_not_equal():
    written = [
        ("title", {"title"}),
        ("  title   lit ", {"title", "lit"}),
        (("title", "lit"), {"title", "lit"}),
        (["card-header", "_x", "-y"], {"card-header", "_x", "-y"}),
        ((name for name in ("a", "b")), {"a", "b"}),
        (None, set()),
        ("", set()),
    ]
    assert [box(classes=given).classes for given, _ in written] == [names for _, names in written]
    source = Graphics(2, 2)
    makers = [box, row, grid, lambda **declared: text("a", **declared), lambda **declared: canvas(print, **declared),
              lambda **declared: image(source, **declared)]
    for make in makers:
        assert make(classes="a b").classes == {"a", "b"}
        assert make(classes="a b") == make(classes=["b", "a"])
        assert make(classes="a") != make(classes="b") != make()
    refused = {"1x": "'1x' is not a class name", ("a b",): "'a b' is not a class name", (3,): "3 is not a class name",
               5: "'classes' takes names in one text"}
    for given, sentence in refused.items():
        with pytest.raises((TypeError, ValueError), match=sentence):
            box(classes=given)


def test_every_inherited_declaration_is_refused_where_it_is_written_naming_itself():
    wrong = {
        "family": (123, "'family' takes the name of a font family"),
        "italic": ("yes", "'italic' takes True or False, not 'yes'"),
        "underline": (1, "'underline' takes True or False, not 1"),
        "strikethrough": ("no", "'strikethrough' takes True or False"),
        "variations": (3, "'variations' takes CSS's settings as text"),
        "features": (["tnum"], "'features' takes CSS's settings as text"),
        "align": ("middle", "'align' takes one of start, center, end, left, right, justify, not 'middle'"),
        "weight": ("heavy", "'weight' takes a weight"),
        "ink": ("nope", "'ink' takes a colour"),
        "size": ("big", "'big' is not a length for 'size'"),
        "line_height": ("tall", "'line_height' takes a multiple of the size, a number such as 1.2, a length as text"),
        "stretch": ("wide", "'stretch' takes a multiple"),
        "letter_spacing": ("wide", "'wide' is not a length for 'letter_spacing'"),
        "word_spacing": ("wide", "'wide' is not a length for 'word_spacing'"),
        "text_shadow": ("soft", "'text_shadow' takes a Shadow"),
        "text_stroke": ("red", "'text_stroke' takes a width and a colour, such as '2px #000000'"),
        "paint_order": ("under", "'paint_order' takes 'normal', 'fill' or 'stroke', whichever is painted first"),
        "image_rendering": ("crisp", "'image_rendering' takes"),
        "variables": ("accent", "'variables' takes a dictionary of names and their values"),
        "font_optical_sizing": ("no", "'font_optical_sizing' takes whether a face made for several sizes is set in the "
                                      "drawing for its size: 'no' is not a way to size a face optically"),
        "font_kerning": (False, "'font_kerning' takes how letters are kerned as text, such as 'normal', not False"),
        "font_smooth": ("no", "'font_smooth' takes whether the edges of letters are smoothed: 'no' is not a way"),
        "text_spacing_trim": ("trim", "'text_spacing_trim' takes whether full-width marks give up their blank halves: "
                                      "'trim' is not"),
        "lang": ("??", "'lang' takes a language's tag: '??' is not the tag of a language"),
        "line_break": ("never", "'line_break' takes how strictly the rules of where a line may break are kept: 'never'"),
        "no_line_start": (3, "'no_line_start' takes the characters no line starts with as text"),
        "no_line_end": (["a"], "'no_line_end' takes the characters no line ends with as text"),
        "hanging_punctuation": ("some", "'hanging_punctuation' takes which marks hang past the edges of the lines: "
                                        "'some' does not say which"),
        "line_margin": ((1, -2), "'line_margin' takes a length of zero or more, or two, before every line and after it"),
        "text_orientation": ("up", "'text_orientation' takes how the characters of a column stand: 'up' is not a way"),
        "text_align_last": ("middle", "'text_align_last' takes where the last line of a paragraph sits: 'middle' is not"),
        "text_justify": ("letters", "'text_justify' takes where a justified line opens: 'letters' is not a way"),
        "text_box_edge": ("cap", "'text_box_edge' takes what of the letters a text is cut back to: 'cap' does not say"),
        "text_combine_upright": ("digits 5", "'text_combine_upright' takes what is set across a column in the room of "
                                             "one character: 'digits 5' does not say"),
    }
    assert wrong.keys() == style.INHERITED
    for name, (value, sentence) in wrong.items():
        writers = [(lambda: text("a", **{name: value}), ""), (lambda: box(**{name: value}), ""),
                   (lambda: rule(".x", **{name: value}), "in the rule '.x': ")]
        if name in SPAN_STATES:
            writers.append((lambda: span("a", **{name: value}), "a span's " if name == "ink" else ""))
        for write, prefix in writers:
            with pytest.raises((TypeError, ValueError), match="^" + re.escape(prefix + sentence)):
                write()


def test_a_tree_whose_text_is_set_by_another_rule_of_its_lines_shows_what_a_new_one_does(instrument):
    words = "(\u201caa\u201d), \u300cbb\u300d\u3001\u300ccc\u300d\u3002 aa-aa bb, cc." * 3
    settings = {
        "font_optical_sizing": ["none", "auto"], "font_kerning": ["none", "optical"],
        "text_spacing_trim": ["space-all", "normal"], "lang": ["ja", "en"], "line_break": ["anywhere", "strict"],
        "no_line_start": ["ab", ""], "no_line_end": [",.b", ""], "hanging_punctuation": ["first allow-end last", "none"],
        "line_margin": [4, (0, "0.5em"), "0.25rem", 0], "font_smooth": ["never", "auto"],
    }

    def described(**stated):
        # One states it, one takes it from the box it is in, and one has it from a rule.
        return [box(text(words, key="inherits"), text(words, key="larger", size=14), width=83.5, **stated),
                box(text(words, key="states", **stated), width=61),
                box(text(words, key="ruled", classes="ruled"), width=70)]

    def shown(tree):
        return [tree.bounds(key) for key in ("inherits", "larger", "states", "ruled")], tree.paint().transcript()

    for name, values in settings.items():
        kept, seen = Tree(200, 900, family=instrument, size=10), []
        for value in values:
            sheet = [rule(".ruled", **{name: value})]
            seen.append([])
            for tree in (kept, Tree(200, 900, family=instrument, size=10)):
                tree.render(box(*described(**{name: value}), sheet=sheet))
                seen[-1].append(shown(tree))
            assert seen[-1][0] == seen[-1][1], (name, value)
        # A face with no optical sizes and no forms for a language is set alike either way.
        assert name in ("font_optical_sizing", "lang") or seen[0] != seen[-1], name


def test_the_characters_of_a_column_stand_as_the_text_or_a_span_in_it_says_on_a_tree_kept_and_a_new_one(instrument):
    def described(orientation, combined):
        return [box(text("aa", key="column", writing_mode="vertical-rl", text_orientation=orientation)),
                box(text("a", span("12", text_combine_upright=combined), "a", key="number", writing_mode="vertical-rl"),
                    text_orientation="upright")]

    kept, seen = Tree(200, 400, family=instrument, size=10), []
    for stated in (("mixed", "none"), ("upright", "none"), ("upright", "all"), ("sideways", "digits 2")):
        fresh = Tree(200, 400, family=instrument, size=10)
        for tree in (kept, fresh):
            tree.render(described(*stated))
        assert [kept.bounds(key) for key in ("column", "number")] == [fresh.bounds(key) for key in ("column", "number")]
        assert kept.paint().transcript() == fresh.paint().transcript()
        seen.append([kept.bounds(key)[3] for key in ("column", "number")])
    assert seen[0][0] == seen[3][0] != seen[1][0]
    # Two digits in the room of one character leave the column shorter by one.
    assert seen[2][1] < seen[1][1] and seen[2][1] == seen[3][1]


def test_how_the_lines_of_a_text_are_set_is_stated_by_it_by_a_rule_or_by_what_it_is_in(instrument):
    def described(**stated):
        trim = {name: stated.pop(name) for name in ("text_box_trim",) if name in stated}
        return [box(text("aa bb aa bb aa bb", key="inherits", **trim), width=60, **stated),
                box(text("aa bb aa bb aa bb", key="states", **trim, **stated), width=60),
                box(text("aa bb aa bb aa bb", key="ruled", classes="ruled"), width=60,
                    sheet=[rule(".ruled", **trim, **stated)])]

    declared = dict(family=instrument, size=10, line_height=2.0)
    kept, seen = Tree(200, 400, **declared), []
    for stated in ({}, {"align": "justify"}, {"align": "justify", "text_align_last": "justify"},
                   {"align": "justify", "text_align_last": "justify", "text_justify": "inter-character"},
                   {"text_align_last": "end"}, {"text_box_trim": "trim-both"},
                   {"text_box_trim": "trim-both", "text_box_edge": "cap alphabetic"}, {}):
        fresh, asked = Tree(200, 400, **declared), typesetting.layout("aa bb aa bb aa bb", width=60, **declared, **stated)
        for tree in (kept, fresh):
            tree.render(described(**stated))
        for key in ("inherits", "states", "ruled"):
            assert kept.bounds(key) == fresh.bounds(key)
            assert kept.bounds(key)[3] == math.ceil(asked.height)
            shown = TEXT.placed(kept.find(key))[0]
            assert [glyph.x for glyph in shown.glyphs] == [glyph.x for glyph in asked.glyphs], (key, stated)
        assert kept.paint().transcript() == fresh.paint().transcript()
        seen.append((asked.height, *(glyph.x for glyph in asked.glyphs)))
    assert len(set(seen)) == len(seen) - 1 and seen[0] == seen[-1]

    # A text in a room its lines do not fill has its last line where text_align_last says, in the rounded room too.
    tree = Tree(100.5, 40, family=instrument, size=10)
    tree.render(text("a", key="a", text_align_last="right"))
    line = TEXT.placed(tree.find("a"))[0].lines[0]
    assert line.left + line.width == pytest.approx(tree.bounds("a")[2])


def test_a_trimmed_text_shares_its_baseline_and_only_a_text_is_trimmed(instrument):
    tree = Tree(200, 100, family=instrument, size=10, line_height=3, flex_direction="row", align_items="baseline")
    tree.render([text("a", key="whole"), text("a", key="cut", text_box_trim="trim-both", text_box_edge="cap alphabetic")])
    lines = {key: tree.bounds(key)[1] + TEXT.placed(tree.find(key))[0].baseline for key in ("whole", "cut")}
    assert lines["whole"] == pytest.approx(lines["cut"], abs=0.5) and tree.bounds("cut")[3] < 10
    with pytest.raises(ValueError, match="^'text_box_trim' takes which ends of a text are cut back to its letters: 'all'"):
        text("a", text_box_trim="all")
    with pytest.raises(TypeError, match="text_box_trim"):
        tree.render(box(text_box_trim="trim-both"))


def test_a_text_is_outlined_over_its_fill_or_under_it_and_what_it_holds_and_a_span_in_it_alike(instrument):
    def inks(**stated):
        """How much of the picture is of the ink and of the outline, on a tree kept and on a new one."""
        [shown] = each_shown([box(text("O", span("O", ink="#ff0000"), size=40), **stated)], 80, 60, family=instrument,
                             ink="#ff0000", fill="#000000")
        channels = numpy.frombuffer(bytes(shown.rgba8()), numpy.uint8).reshape(-1, 4).astype(int)
        return channels[:, 0].sum() // 255, channels[:, 2].sum() // 255

    plain, over = inks(), inks(text_stroke="4px #0000ff")
    under = inks(text_stroke="4px #0000ff", paint_order="stroke")
    assert plain[1] == 0 and over[0] < plain[0] == under[0] and over[1] > under[1] > 0
    # However it is written it is the same line, its ems times the type and its colour the ink where it states none.
    for written in ("#0000ff 4px", (4, "#0000ff"), ("#0000ff", "4px"), "0.25em #0000ff", (4, (0, 0, 1)),
                    Stroke("#0000ff", 4), "4px blue", (var("wide"), "#0000ff")):
        assert inks(text_stroke=written, size=16, variables={"wide": 4}) == over, written
    assert inks(text_stroke=4)[1] == 0 and inks(text_stroke=4)[0] > plain[0]
    assert inks(text_stroke="none") == inks(text_stroke="0 blue") == plain
    assert inks(text_stroke="4px blue", paint_order="stroke fill") == under
    assert inks(text_stroke=Stroke("#0000ff", 4, linejoin="round", dasharray=(3, 3))) != over

    # A shadow is of the letters with their outline.
    def cast(**stated):
        [shown] = each_shown([text("O", size=40, ink="#ff0000", text_shadow=Shadow(40, 0, color="#0000ff"), **stated)],
                             90, 60, family=instrument, fill="#000000")
        return numpy.frombuffer(bytes(shown.rgba8()), numpy.uint8).reshape(60, 90, 4)[:, 42:]

    assert cast()[..., 2].sum() < cast(text_stroke="4px #00ff00")[..., 2].sum()
    assert cast(text_stroke="4px #00ff00")[..., 1].sum() == 0

    for wrong, sentence in (((1, 2), "takes a width and a colour"), ("1px 2px red", "takes a width and a colour"),
                            ("-1px red", "takes a width of zero or more"), (linear("red", "blue"), "takes a width"),
                            (Stroke(linear("red", "blue"), 1), "not laid against a box"),
                            (Stroke("red", 1, start=0.5), "takes no 'start'")):
        with pytest.raises((TypeError, ValueError), match=f"^'text_stroke'.*{sentence}"):
            text("a", text_stroke=wrong)


def test_a_text_stroke_takes_time_to_change_as_what_it_is_made_of_does(instrument):
    tree = Tree(60, 60, family=instrument, size=40)
    for stroke in ("2px #000000", "6px #ff0000"):
        tree.render(text("O", key="a", text_stroke=stroke, transition="text_stroke 1s linear"))
        tree.update(0.0)
    tree.update(0.5)
    [shown] = tree.find("a").inherited["text_stroke"]
    assert (shown.width, shown.paint) == (4.0, pytest.approx((0.5, 0, 0, 1)))


def test_a_text_whose_pieces_move_draws_each_as_its_function_answers_and_is_laid_out_as_it_stands_still(instrument):
    declared = dict(family=instrument, ink="#ffffff")
    words = ("abc de ", span("fg", ink="#ff0000"))

    def lettered(**stated):
        return box(text(*words, key="text", size=20, padding=3, width=60, **stated), text("after", key="after"))

    # Pieces that stay are painted as the text is, its shadows and its outline with them.
    dressed = dict(text_stroke="2px #0000ff", text_shadow=[Shadow(2, 3, 2, color="#00ff00"), Shadow(1, 1)])
    for stated in ({}, dressed, {**dressed, "paint_order": "stroke"}, dict(ink=Gradient.linear(0, 0, 50, 0, [
            (0, "#ff0000"), (1, "#0000ff")])), dict(writing_mode="vertical-rl", height=70)):
        for by in ("glyphs", "words", "lines"):
            still, moved = each_shown([lettered(**stated), lettered(**stated, move=lambda piece: None, by=by)], 90, 90,
                                      **declared)
            shown = [numpy.frombuffer(bytes(one.rgba8()), numpy.uint8).astype(int) for one in (still, moved)]
            assert numpy.abs(shown[0] - shown[1]).max() <= 2, (stated, by)

    # Each piece is asked for once, in the order of the text, and drawn as sigil.glyphs draws it.
    asked = []

    def answers(piece):
        asked.append((piece.index, piece.count))
        return [glyphs.Move((3, 5), rotate="20deg"), dict(paint="#00ff00", transform_origin="baseline"), None,
                dict(move=glyphs.Move(opacity=0.5), tint="#ff0000"), glyphs.Move(opacity=0),
                dict(stroke=("#ff00ff", 2), paint_order="stroke")][piece.index % 6]

    def by_hand(graphics, placed):
        graphics.translate(*placed.inner[:2])
        for piece in glyphs.split(placed.text):
            given = answers(piece)
            piece.draw(graphics, **(given if isinstance(given, dict) else {} if given is None else {"move": given}))

    shown = [bytes(one.rgba8()) for one in each_shown([lettered(move=answers), lettered(paint=by_hand)], 90, 90, **declared)]
    assert shown[0] == shown[1]
    assert asked[:7] == [(index, 7) for index in range(7)]

    # The ink by its name is what the piece is painted in already.
    named, unsaid = each_shown([lettered(move=lambda piece: dict(paint="currentColor", stroke=("currentcolor", 1))),
                                lettered(move=lambda piece: dict(stroke=("currentcolor", 1)))], 90, 90, **declared)
    assert bytes(named.rgba8()) == bytes(unsaid.rgba8())

    # A kept tree lays nothing out for another function, and paints what a new one does.
    tree = Tree(90, 90, **declared)
    tree.render(lettered())
    still = [tree.bounds(key) for key in ("text", "after")]
    seen, arranged = set(), tree.counts.arranged
    for frame in range(4):
        def swings(piece, frame=frame):
            return glyphs.wave(piece.index, frame / 7, glyphs.Move((0, 9)))

        fresh = Tree(90, 90, **declared)
        for each_tree in (tree, fresh):
            each_tree.render(lettered(move=swings))
        assert pixels(tree) == pixels(fresh)
        assert [tree.bounds(key) for key in ("text", "after")] == still
        assert tree.find("text").depends == fresh.find("text").depends
        assert tree.counts.arranged == arranged
        seen.add(bytes(pixels(tree).rgba8()))
        # The same function is taken to answer what it did, and the picture is the one before.
        tree.render(lettered(move=swings))
        assert tree.paint() is tree.paint()
    assert len(seen) == 4


def test_what_moves_the_pieces_of_a_text_is_refused_by_name_where_it_is_none(instrument):
    for given, sentence in ((dict(move=glyphs.Move()), "'move' takes a function that is given each piece of the text"),
                            (dict(move=len, by="letters"), "'by' takes glyphs, words or lines, not 'letters'"),
                            (dict(by="words"), "'by' says which pieces 'move' is given")):
        with pytest.raises((TypeError, ValueError), match=f"^{sentence}"):
            text("a", **given)
    with pytest.raises(TypeError, match="'move' is given to text.* itself, not a declaration a rule states"):
        rule("text", move=len)
    for answered, sentence in ((3, "a text's 'move' answers a sigil.glyphs.Move"),
                               (dict(moved=1), "a text's 'move' answers what a piece's draw takes, .* 'moved' is not one"),
                               (dict(move=(1, 2)), "what a text's 'move' answers has a sigil.glyphs.Move under 'move'"),
                               (dict(paint_order="under"), "'paint_order' takes")):
        tree = Tree(20, 20, family=instrument)
        tree.render(text("a", move=lambda piece: answered))
        with pytest.raises((TypeError, ValueError), match=f"^{sentence}"):
            tree.paint()


def test_a_line_margin_in_ems_is_times_the_type_that_states_it_as_other_lengths_of_type_are(instrument):
    tree = Tree(200, 400, family=instrument, size=10, line_height=1.0)
    tree.render([box(text("a", key="inherits", size=30), line_margin="1em"),
                 box(text("a", key="states", size=30, line_margin=("1em", 0))),
                 text("a", key="rem", size=30, line_margin="1rem")])
    assert [tree.bounds(key)[3] for key in ("inherits", "states", "rem")] == [40, 60, 40]


def test_what_is_of_the_lines_of_a_whole_text_is_refused_of_a_span():
    for name, value in (("line_margin", 3), ("no_line_start", "a"), ("no_line_end", "a"),
                        ("hanging_punctuation", "first")):
        with pytest.raises(TypeError, match=f"^'{name}' is of a whole text and its lines"):
            span("a", **{name: value})


def test_set_and_a_rule_refuse_what_an_element_is_given_beside_its_declarations_saying_what_it_is():
    tree = Tree(50, 50)
    tree.render(box(text("a", key="text"), key="box"))
    written = {placed: placed.element for placed in (tree.find("box"), tree.find("text"))}
    given = {"key": "it names the element among its siblings", "paint": "it is the steps the element is painted by",
             "layout": "each of them is stated by its own name", "options": "its kind's own settings",
             "children": "they are what the element holds"}
    for name, sentence in given.items():
        for placed in written:
            with pytest.raises(TypeError, match=f"^'{name}' is given to an element where it is described, not set: "
                                                f".*{sentence}"):
                placed.set(**{name: 1})
        with pytest.raises(TypeError, match=f"^in the rule '.x': '{name}' is given to an element itself, not a "
                                            f"declaration a rule states: .*{sentence}"):
            rule(".x", **{name: 1})
    # Every option text(...) takes beside its declarations.
    for name in text.__kwdefaults__:
        with pytest.raises(TypeError, match=rf"^'{name}' is given to text\(\.\.\.\) where it is described, not set"):
            tree.find("text").set(**{name: 1})
        with pytest.raises(TypeError, match=rf"^in the rule '.x': '{name}' is given to text\(\.\.\.\) itself, "
                                            rf"not a declaration a rule states: it says how that one text is set or drawn"):
            rule(".x", **{name: 1})
    assert {placed: placed.element for placed in written} == written


def test_a_selector_and_a_text_of_class_names_are_read_once_for_each_text_within_a_bound():
    assert selector.parsed(".a, text.b") is selector.parsed(".a, text.b")
    assert box(classes="a b").classes is box(classes="a b").classes is text("x", classes="a b").classes
    for index in range(selector._PARSED.bound + 10):
        rule(f".made{index}")
        box(classes=f"made{index}")
    assert len(selector._PARSED) <= selector._PARSED.bound and len(selector._CLASSES) <= selector._CLASSES.bound


def test_what_is_read_where_it_is_written_is_read_once_while_each_frame_asks_for_it_again_however_many(monkeypatch):
    read, tried = [], []
    reading = ink.colors.rgba
    monkeypatch.setattr(ink.colors, "rgba", lambda colour: read.append(colour) or reading(colour))
    tree = Tree(400, 400)
    scratch, boxes = tree.layout._scratch, tree.layout._boxes

    class Told:
        """The layout's boxes, with every value tried on the box no element has told."""

        def __getattr__(self, name):
            return getattr(boxes, name)

        def set(self, handle, name, value):
            if handle == scratch:
                tried.append(value)
            return boxes.set(handle, name, value)

    tree.layout._boxes = Told()
    count = 2000

    def described(frame):
        return row([box(width=f"{(index + frame) % count / 100:.2f}%", height=2,
                        fill=f"#{index:06x}", classes=f"cell{index}") for index in range(count)], flex_wrap="wrap")

    # Each frame describes as many colours, widths and classes as there are cells, each again the next frame.
    for frame in range(3):
        read.clear(), tried.clear()
        tree.render(described(frame))
        if frame == 0:
            assert 0 < len(read) <= count and len(tried) >= count
        else:
            assert (len(read), len(tried)) == (0, 0), frame


def test_a_declaration_written_again_reads_as_it_did_and_a_number_never_as_another_that_equals_it(monkeypatch):
    written = {"size": ["1.25em", "12pt", 16], "weight": [700], "fill": ["#ff0000", "linear-gradient(red, blue)"],
               "border_color": ["red blue", "currentcolor"], "rotate": ["45deg", 1], "line_height": ["normal", 2],
               "translate_x": ["50%", "1em", 4], "opacity": [1, 0], "blend": ["multiply"], "mask_image": ["none"]}
    pairs = [(name, value) for name, values in written.items() for value in values]
    read = []
    for name, reader in list(style.READ.items()):
        monkeypatch.setitem(style.READ, name, lambda name, value, reader=reader: read.append(name) or reader(name, value))
    # Nothing is kept from what other tests wrote.
    monkeypatch.setattr(style, "_READINGS", type(style._READINGS)(style._READINGS.default_factory))
    first = [box(**{name: value}) for name, value in pairs]
    assert len(read) == len(pairs)
    again = [box(**{name: value}) for name, value in pairs]
    assert len(read) == len(pairs)
    for before, after in zip(first, again):
        assert ((before.own, before.inherited, before._unresolved)
                == (after.own, after.inherited, after._unresolved)), before.declared
    # A truth value equals a whole number and is no number, whichever is written first and however often.
    for _ in range(2):
        assert box(opacity=1).own == {"opacity": 1.0}
        with pytest.raises(TypeError, match="^'opacity' takes a number, not True$"):
            box(opacity=True)
        with pytest.raises(ValueError, match="^'bogus' is not a length for 'size'"):
            text("a", size="bogus")
    # Text made anew for every element does not grow what is kept without end.
    kept = style._READINGS["letter_spacing"]
    for index in range(kept.bound + 10):
        box(letter_spacing=f"{index}px")
    assert len(kept) <= kept.bound and box(letter_spacing="3px").inherited == {"letter_spacing": 3.0}


def test_what_an_element_does_not_state_is_empty_and_takes_nothing_that_would_show_in_another():
    plain = box(text("a"), key="plain", classes="card")
    assert (plain.settings, plain.own, plain.inherited, plain.declared) == ({}, {}, {}, {})
    for held in (plain.settings, plain.own, plain.inherited, plain.declared):
        for write in (lambda: held.update(width=1), lambda: held.setdefault("width", 1),
                      lambda: held.__setitem__("width", 1), lambda: held.__ior__({"width": 1})):
            with pytest.raises(TypeError, match="read, never written"):
                write()
    assert box().settings == {} and box() == Element(box().kind)


def test_what_an_element_states_refuses_to_be_written_into_and_a_tree_that_mounted_it_shows_what_a_new_one_does():
    element = box(key="b", width=8, height=8, fill="#ff0000", ink="#00ff00", starting_style=dict(opacity=0.0))
    chart = Element(GAUGE, level=1, options={"marks": [1, 2]})
    tree = Tree(40, 40)
    tree.render(element)
    before = tree.bounds("b"), pixels(tree).rgba8()
    for name, value in (("settings", 20), ("own", "#0000ff"), ("inherited", "#0000ff"), ("declared", 20)):
        held = getattr(element, name)
        for write in (lambda: held.update(width=value), lambda: held.setdefault("height", value),
                      lambda: held.__setitem__(next(iter(held)), value), lambda: held.__ior__({"width": value}),
                      lambda: held.__delitem__(next(iter(held))), lambda: held.pop("width", None),
                      lambda: held.popitem(), lambda: held.clear()):
            with pytest.raises(TypeError, match="read, never written"):
                write()
        with pytest.raises(AttributeError):
            setattr(element, name, {})
    for held, name in ((element.own["starting_style"], "opacity"), (element.declared["starting_style"], "opacity"),
                       (chart.options, "marks")):
        with pytest.raises(TypeError):
            held[name] = 1
    assert chart.options == {"marks": (1, 2)}
    assert (element.settings, element.inherited) == ({"width": 8, "height": 8}, {"ink": "#00ff00"})
    fresh = Tree(40, 40)
    for each in (tree, fresh):
        each.render(element)
        assert (each.bounds("b"), pixels(each).rgba8()) == before


def _with_a_list_to_edit():
    """Ways a list or a dictionary a sketch goes on to edit is given to a box: each the declarations, and the edit."""
    ways = {}

    def way(name, given, edit):
        ways[name] = (given, edit)

    padding, fill, corners = [4, 12], [1.0, 0.0, 0.0], [2, 4]
    way("a setting", dict(padding=padding), lambda: padding.__setitem__(1, 20))
    way("a colour", dict(fill=fill), lambda: fill.__setitem__(slice(3), [0.0, 0.0, 1.0]))
    way("radii", dict(border_radius=corners, fill="#ff0000"), lambda: corners.append(9))
    sides, side = [], [1.0, 0.0, 0.0]
    sides += [side, "#00ff00"]
    way("a colour in a list of sides", dict(border_width=3, border_color=sides), lambda: side.__setitem__(2, 1.0))
    border = [3, "solid", [0.0, 1.0, 0.0]]
    way("a border in one value", dict(border=border), lambda: border[2].__setitem__(0, 1.0))
    shade = [0.0, 0.0, 1.0]
    way("a shadow's colour", dict(box_shadow=[Shadow(3, 3, color=shade)]), lambda: shade.__setitem__(0, 1.0))
    strokes = [Stroke("#ff0000", 2)]
    way("strokes", dict(stroke=strokes), lambda: strokes.append(Stroke("#0000ff", 6)))
    inside = [4, 12]
    way("a layout's settings", dict(layout=BoxLayout.Settings(padding=inside)), lambda: inside.__setitem__(1, 20))
    starting, room = {}, [4, 12]
    starting.update(padding=room, fill="#ff0000")
    way("a starting style", dict(padding=8, transition="all 1s", starting_style=starting),
        lambda: (room.__setitem__(1, 20), starting.update(fill="#0000ff")))
    outline = Path.rect(0, 0, 20, 30)
    way("a path", dict(shape=outline, fill="#ff0000"), lambda: outline.extend(Path.rect(40, 50, 20, 30)))
    kinds = {"a dictionary": dict, "a chain of dictionaries": ChainMap, "a dictionary of a class of its own": UserDict}
    for kind, made in kinds.items():
        accents = made({"accent": "#ff0000"})
        way(f"variables in {kind}", dict(variables=accents, fill=var("accent")),
            lambda accents=accents: accents.__setitem__("accent", "#0000ff"))
    return ways


# A layout's settings object, and what an element starts from, are given where it is described.
@pytest.mark.parametrize("stated, name", [
    (stated, name) for stated in ("made", "restated", "set", "ruled") for name in _with_a_list_to_edit()
    if (stated, name) not in {("set", "a layout's settings"), ("ruled", "a layout's settings"),
                              ("set", "a starting style")}])
def test_a_list_edited_after_it_is_given_changes_no_element_and_a_kept_tree_shows_what_a_new_one_does(stated, name):
    given, edit = _with_a_list_to_edit()[name]

    def shown(tree):
        if "starting_style" in given:
            tree.update(0.0)
            tree.update(0.5)
        return tree.bounds("inside"), pixels(tree).rgba8()

    def holding(**declared):
        return box(box(key="inside", width=8, height=8, fill="#808080"), key="held", width=40, height=30, **declared)

    sheet = [rule(".ruled", **given)] if stated == "ruled" else None
    element = holding(classes="ruled") if stated == "ruled" else holding() if stated == "set" else holding(**given)
    if stated == "restated":
        element = element.restated(opacity=0.5)
    kept = Tree(60, 60, sheet=sheet)
    kept.render(element)
    if stated == "set":
        kept.find("held").set(**given)
        element = kept.find("held").element
    fresh = Tree(60, 60, sheet=sheet)
    fresh.render(element)
    before = shown(fresh)

    edit()
    if stated != "set":
        kept.render(element)
    fresh = Tree(60, 60, sheet=sheet)
    fresh.render(element)
    again = Tree(60, 60, sheet=sheet)
    again.render(element.restated(opacity=element.declared.get("opacity")))
    assert shown(kept) == shown(fresh) == shown(again) == before


def test_a_list_a_filter_is_given_is_held_as_the_tuple_it_was():
    tint = [0.0, 0.0, 1.0]
    step, = box(filter=partial(drop_shadow, color=tint)).own["filter"]
    tint[0] = 1.0
    assert step.named["color"] == (0.0, 0.0, 1.0)


def test_a_layouts_settings_object_a_sketch_can_edit_is_copied_and_one_it_cannot_is_held_as_it_is():
    class Row(Layout):
        @dataclass
        class Settings:
            at: float = 0.0

        def arrange(self, root, width, height):
            root.place = Place(0, 0, width, height)
            for child in root.children:
                child.place = Place(child.settings.at, 0, 5, 5)

    stated = Row.Settings(at=10.0)
    tree = Tree(40, 40, layout=Row())
    for at in (10.0, 20.0):
        stated.at = at
        element = box(key="b", layout=stated)
        stated.at = 0.0
        fresh = Tree(40, 40, layout=Row())
        for each in (tree, fresh):
            each.render(element)
            assert each.bounds("b") == (at, 0, 5, 5)
    frozen = BoxLayout.Settings(padding=(4, 12))
    assert box(layout=frozen)._typed is frozen
    # A list in one is read as the tuple of the same is.
    assert box(layout=BoxLayout.Settings(padding=[4, 12])) == box(layout=frozen)


def test_a_list_and_the_tuple_of_the_same_describe_equal_elements_and_the_same_element_again_is_passed_over():
    padding = [4, 12]
    element = box(box(key="inside", width=8, height=8), padding=padding, fill=[1, 0, 0])
    assert element == box(box(key="inside", width=8, height=8), padding=(4, 12), fill=(1, 0, 0))
    assert element.settings == {"padding": (4, 12)} and element.declared["fill"] == (1, 0, 0)
    tree = Tree(60, 60)
    tree.render(element)
    mounted, before = tree.root.children[0].element, tree.counts
    tree.render(element)
    tree.render(box(box(key="inside", width=8, height=8), padding=padding, fill=[1, 0, 0]))
    assert tree.counts - before == Counts() and tree.root.children[0].element is mounted is element
    # The list edited, an element made of it is another.
    padding[1] = 20
    tree.render(box(box(key="inside", width=8, height=8), padding=padding, fill=[1, 0, 0]))
    assert (tree.counts - before).stated == 1 and tree.bounds("inside")[:2] == (20, 4)


def test_what_is_held_of_a_value_is_tuples_all_the_way_down_and_everything_else_as_it_is():
    from sigil.elements.held import held

    class Pair(NamedTuple):
        first: object
        second: object

    maker, plain, named = Lamp("#ff0000"), (1, ("a", None)), Pair(1, 2)
    assert held(plain) is plain and held(named) is named and held(maker) is maker
    deep = held([1, [maker, {"b": [2]}], (3, [4])])
    assert deep == (1, (maker, {"b": (2,)}), (3, (4,))) and deep[1][0] is maker
    with pytest.raises(TypeError):
        deep[1][1]["b"] = 3
    remade = held(Pair([1], 2))
    assert remade == Pair((1,), 2) and type(remade) is Pair
    drawn = Path.circle(4, 4, 3)
    assert held(drawn) == drawn and held(drawn) is not drawn


def test_a_maker_takes_by_name_what_it_does_not_give_an_element_itself_and_refuses_what_it_does():
    drawn = canvas(lambda graphics: None, children=[None, "a"], options={"b": 1}, key="c", width=3)
    assert ([child.content for child in drawn.children], drawn.options, drawn.key, drawn.settings) == (
        ["a"], {"b": 1}, "c", {"width": 3})
    assert box("a", content="b").content == "b"
    for make in (lambda: box(children=[]), lambda: row(kind=1), lambda: text("a", content="b"),
                 lambda: image("a.png", content="b")):
        with pytest.raises(TypeError, match="got multiple values for"):
            make()


def test_a_rule_is_a_selector_and_the_declarations_an_element_takes_and_does_not_change():
    title = rule(".title", size="12pt", ink="#ff0000", padding=8)
    assert isinstance(title, Rule) and title.selector == ".title"
    # Read as an element reads them.
    assert dict(title.declared) == {"size": 16.0, "ink": "#ff0000", "padding": 8}
    assert title == rule(".title", size=16, ink="#ff0000", padding=8) != rule(".title", size=17)
    assert Rule(".title", size=16) == rule(".title", size=16)
    with pytest.raises(AttributeError, match="a rule is a value"):
        title.selector = ".other"
    with pytest.raises(TypeError):
        title.declared["size"] = 3
    for own in ("key", "paint", "classes", "sheet", "layout", "content"):
        with pytest.raises(TypeError, match=f"in the rule '.title': '{own}' is given to an element itself"):
            rule(".title", **{own: 1})


def test_a_sheet_is_rules_in_order_flattened_and_applies_to_the_element_it_is_given_to_and_everything_in_it():
    first, second, third = rule(".a", ink="#000001"), rule(".b", ink="#000002"), rule(".c", ink="#000003")
    assert Sheet(first, [second, Sheet(third)]).rules == (first, second, third)
    assert Sheet(first, second) == Sheet([first, second]) != Sheet(second, first)
    with pytest.raises(AttributeError, match="a sheet is a value"):
        Sheet(first).rules = ()
    with pytest.raises(TypeError, match="a sheet holds rules and sheets"):
        Sheet(".a")

    def ink(sheet_on, key):
        tree = Tree(100, 100)
        tree.render([box(box(classes="a", key="inside"), classes="a", key="holder", sheet=sheet_on),
                     box(classes="a", key="beside")])
        return tree.find(key).inherited["ink"]

    # A sheet, a rule, or rules and sheets in a list.
    for sheet_on in (Sheet(first), first, [first], (first, Sheet(second)), [second, [first]]):
        assert (ink(sheet_on, "holder"), ink(sheet_on, "inside"), ink(sheet_on, "beside")) == \
            ("#000001", "#000001", "#000000"), sheet_on


def test_a_selector_is_kinds_star_classes_and_root_and_any_other_form_is_refused_when_the_rule_is_written():
    class Dial(Kind):
        name = "dial"

    dial = Dial()

    def matched(selector):
        tree = Tree(100, 100, sheet=[rule(selector, opacity=0.5)])
        tree.render([text("t", key="text"), text("t", key="title", classes="title"),
                     box(key="card", classes="card lit"), row(key="row", classes="title"),
                     Element(dial, key="dial", classes="lit")])
        return {placed.key or "root" for placed in tree._walk(tree.root) if "opacity" in placed.own}

    matches = {
        "text": {"text", "title"},
        ".title": {"title", "row"},
        "text.title": {"title"},
        "*": {"root", "text", "title", "card", "row", "dial"},
        "*.title": {"title", "row"},
        ".card.lit": {"card"},
        # A sketch's own kind, by its name.
        "dial": {"dial"},
        "dial.lit": {"dial"},
        ".lit": {"card", "dial"},
        ".lit.title": set(),
        ":root": {"root"},
        "box:root": {"root"},
        "text:root": set(),
        "row, .card": {"row", "card"},
        "grid": set(),
    }
    assert {selector: matched(selector) for selector in matches} == matches
    # The root of a tree's sheet is the surface, whose own declarations are the tree's keywords.
    tree = Tree(100, 100, size=10, sheet=[rule(":root", size=20, ink="#ff0000")])
    tree.render(text("t", key="t"))
    assert (tree.root.inherited["size"], tree.find("t").inherited["ink"]) == (10, "#ff0000")

    refused = {
        ".a .b": "a combinator in '.a .b'",
        ".a>.b": "a combinator in '.a>.b'",
        "text + text": "a combinator",
        ".a ~ .b": "a combinator",
        "#title": "an id in '#title'",
        "[lang]": "an attribute in '[lang]'",
        ".a:hover": "the pseudo-class ':hover'",
        ":nth-child(2)": "the pseudo-class ':nth-child(2)'",
        # The form refused, never the ':root' beside it, which is matched.
        ":root:hover": "the pseudo-class ':hover'",
        ".a:root:first-child": "the pseudo-class ':first-child'",
        "::before": "a pseudo-element",
        ".a,": "an empty alternative",
        "": "an empty alternative",
        ".1a": "'.1a', which is written in none of the forms matched:",
        "*|text": "'*|text', which is written in none of the forms matched:",
    }
    for selector, sentence in refused.items():
        with pytest.raises(ValueError, match=f"the selector '.*' has {re.escape(sentence)}") as refusal:
            rule(selector, size=10)
        assert str(refusal.value).count("which") == 1, selector
        assert "which is not matched: " in str(refusal.value) or "none of the forms" in sentence, selector


def test_a_matching_rule_is_written_beneath_the_elements_own_keywords_and_over_what_its_kind_starts_from():
    tree = Tree(100, 100, sheet=[rule(".t", size=32, fill="#ff0000", padding=4), rule("row", flex_direction="column"),
                                 rule("image", fit="cover")])
    tree.render([text("a", key="own", classes="t", size=10, padding=2), text("a", key="ruled", classes="t"),
                 text("a", key="taken", classes="t", fill=None, padding=None, size=None),
                 row(key="row"), image(Graphics(2, 2), key="image")])
    found = {key: tree.find(key) for key in ("own", "ruled", "taken", "row", "image")}
    assert {key: (placed.inherited["size"], placed.own.get("fill"), placed.settings.padding)
            for key, placed in found.items() if key in ("own", "ruled", "taken")} == {
        "own": (10, "#ff0000", "2px"), "ruled": (32, "#ff0000", "4px"), "taken": (16.0, None, None)}
    # The kind starts a row running across; a rule beats that, and is sorted by the kind as its own keywords are.
    assert found["row"].settings.flex_direction == "column"
    assert found["image"].own == {"fit": "cover"}


def test_a_rule_that_states_a_normal_line_height_takes_the_place_of_the_one_the_text_is_in(instrument):
    tree = Tree(100, 100, family=instrument, line_height=3, sheet=[rule(".face", line_height="normal")])
    tree.render([text("a", key="ruled", classes="face"), text("a", key="own", line_height="normal"), text("a", key="in")])
    ruled, own, within = (tree.bounds(key)[3] for key in ("ruled", "own", "in"))
    assert ruled == own < within


def test_none_in_a_rule_takes_a_name_back_from_the_rules_weaker_than_it():
    under = [rule(".t", ink="#ff0000", fill="#00ff00", padding=4, border_left_color="#0000ff", border_left_width=2)]
    over = [rule(".t", ink=None, fill=None, padding=None, border=None)]

    def described(*rules, **declared):
        return box(text("a", key="t", classes="t", **declared), ink="#253b40", sheet=rules)

    def found(*rules, **declared):
        tree = Tree(100, 100)
        tree.render(described(*rules, **declared))
        placed = tree.find("t")
        return (placed.ink, dict(placed.own), placed.settings.padding, placed.border)

    assert found(*under, *over) == found() == ("#253b40", {}, None, (0, 0, 0, 0))
    # A stronger rule, or the element itself, states it again.
    assert found(*under, *over, rule(".t", ink="#111111"))[0] == "#111111"
    assert found(*over, *under)[0] == "#ff0000" and found(*under, *over, ink="#222222")[0] == "#222222"
    # What the element's kind starts from is no rule's to take back.
    tree = Tree(100, 100, sheet=[rule("row", flex_direction=None)])
    tree.render(row(box(width=10), box(width=10, key="second")))
    assert tree.bounds("second")[0] == 10

    each_shown([described(*under), described(*under, *over), described(*under, rule(".t")), described(*over, *under)])
    assert rule(".t", fill=None) != rule(".t") and repr(rule(".t", fill=None)) == "rule('.t', fill=None)"
    with pytest.raises(TypeError, match="'key' is given to an element itself"):
        rule(".t", key=None)


def test_currentcolor_is_the_ink_in_force_as_a_fill_and_that_of_the_element_it_is_in_as_an_ink(instrument):
    red, green, blue = (255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255)

    def described(around, **declared):
        return box(box(width=10, height=10, **declared), ink=around)

    shown = each_shown([described("#ff0000", fill="currentcolor"), described("#0000ff", fill="currentcolor"),
                        described("#ff0000", fill="currentColor", ink="#00ff00"),
                        described("#ff0000", paint=paint.fill("currentcolor")),
                        described(Gradient.linear(0, 0, 1, 0, [(0, "#00f"), (1, "#00f")]), fill="currentcolor")])
    assert [picture.pixel(5, 5) for picture in shown] == [red, blue, green, red, blue]

    # It stands over the ink a rule states, and a rule that says it over a weaker one's.
    label = rule(".label", ink="#00ff00", size=20)
    tree = Tree(100, 100, ink="#ff0000", sheet=[label, rule("text.label", ink="currentcolor")])
    tree.render(box(text("a", key="ruled", classes="label"), box(key="own", classes="label", ink="currentcolor"),
                    box(box(key="far", ink="currentcolor"), classes="label")))
    assert [tree.find(key).ink for key in ("ruled", "own", "far")] == ["#ff0000", "#ff0000", "#00ff00"]
    assert Tree(10, 10, ink="currentcolor").picture(box(width=10, height=10, fill="currentcolor")).transcript() == \
        Tree(10, 10).picture(box(width=10, height=10, fill="#000000")).transcript()

    # On its way from one size to another, and from one colour to the ink, it is what the ink is.
    def moving(size, fill):
        return box(box(key="it", ink="currentcolor", size=size, letter_spacing="1em", width=10, height=10, fill=fill,
                       transition="1s linear"), ink="#ff0000")

    tree = Tree(40, 20)
    for now, description in ((0.0, moving(10, "#0000ff")), (1.0, moving(20, "currentcolor")), (1.5, None)):
        if description is not None:
            tree.render(description)
        tree.update(now)
    placed = tree.find("it")
    assert (placed.ink, placed.inherited["size"], placed.inherited["letter_spacing"]) == ("#ff0000", 15, 15)
    assert placed.own["fill"] == pytest.approx((0.5, 0, 0.5, 1))



def test_a_stop_of_a_gradient_may_be_the_ink_wherever_that_is_a_colour():
    lime = (0, 255, 0, 255)

    def described(ink, **declared):
        return box(width=10, height=10, ink=ink, **declared)

    same = [f"{kind}-gradient(currentcolor, currentColor)" for kind in ("linear", "radial", "conic")]
    same += [make("currentcolor", ("currentcolor", 1)) for make in (linear, radial, sweep)]
    same += [radial(("currentcolor", -0.5), "currentcolor"), linear("currentcolor", ("#00ff00", "4px"))]
    shown = each_shown([described("#00ff00", fill=fill) for fill in same]
                       + [described((0, 1, 0), stroke=fill, stroke_width=20) for fill in same])
    assert [picture.pixel(5, 5) for picture in shown] == [lime] * (2 * len(same))
    clear = each_shown([described("#00ff00", fill="lime", mask_image=linear("currentcolor", "currentcolor")),
                        described("#00ff0000", fill="lime", mask_image=linear("currentcolor", "currentcolor"))])
    assert [picture.pixel(5, 5) for picture in clear] == [lime, (0, 0, 0, 0)]

    # Kept from one frame to the next, it follows the ink.
    fading = linear("currentcolor", "#0000ff")
    kept = Tree(10, 10)
    for ink in ("#ff0000", "#00ff00", "#00ff0080", "#ff0000"):
        assert kept.picture(described(ink, fill=fading)).transcript() == \
            Tree(10, 10).picture(described(ink, fill=fading)).transcript(), ink

    with pytest.raises(ValueError, match="a stop 'currentcolor', and the ink there is no colour but"):
        Tree(10, 10).picture(described(Gradient.linear(0, 0, 1, 0, [(0, "red"), (1, "blue")]), fill=fading))
    with pytest.raises(ValueError, match="there is no element here whose ink that is"):
        mask(Graphics(10, 10), fading)
    with pytest.raises(TypeError, match="a stop is a colour"):
        io.image([[0.0]], colors=["currentcolor", "red"])

def test_a_declaration_takes_the_variable_stated_nearest_it_or_its_fallback():
    def found(*held, key="it", **declared):
        tree = Tree(100, 100, **declared)
        tree.render(list(held))
        return tree.find(key)

    def swatch(**declared):
        return box(key="it", **{"fill": var("accent", "#808080"), **declared})

    warm, cool = dict(accent="#ff8000"), dict(accent="#0080ff")
    assert found(swatch()).own["fill"] == "#808080"
    assert found(box(box(swatch())), variables=warm).own["fill"] == "#ff8000"
    assert found(box(swatch(), variables=cool), variables=warm).own["fill"] == "#0080ff"
    assert found(swatch(variables=cool), variables=warm).own["fill"] == "#0080ff"
    # Others stated further out are still in force, and None has the name take no value here.
    both = found(box(swatch(width=var("wide")), variables=cool), variables=dict(warm, wide=30))
    assert (both.own["fill"], both.bounds[2]) == ("#0080ff", 30)
    assert found(box(swatch(), variables=dict(accent=None)), variables=warm).own["fill"] == "#808080"
    # With neither a value nor a fallback it is as if taken back, from a rule too.
    assert "fill" not in found(swatch(fill=var("accent"), classes="lit"), sheet=[rule(".lit", fill="#fff")]).own

    # Wherever a value is written, of every group, and in a list; read where it is taken, so an em is times the type there.
    placed = found(box(key="it", padding=(var("gutter"), 8), fill=[var("accent"), "#000"], ink=var("accent"),
                       border=(2, "solid", var("accent")), box_shadow=var("lift"), size=var("size"), height=10,
                       border_radius=var("gutter")),
                   size=10, variables=dict(warm, gutter="1em", size="2em", lift=[Shadow(0, 1, 2)]))
    assert placed.padding == (20, 8, 20, 8) and placed.inherited["size"] == 20 and placed.own["border_radius"] == 20
    assert (placed.own["fill"], placed.ink, placed.own["border_color"], placed.own["box_shadow"]) == (
        ("#ff8000", "#000"), "#ff8000", "#ff8000", (Shadow(0, 1, 2),))
    # Not drawn, a side has no width, though what says so is a variable.
    assert found(box(key="it", border_width=4, border_style=var("edge")), variables=dict(edge="none")).border == (0,) * 4

    # A variable may take others of its own element, and one that comes round to itself has no value.
    taken = dict(accent=var("warm"), warm="#ff8000", one=var("other", "#111"), other=var("one", "#222"), alone=var("far"))
    fills = [found(swatch(fill=var(name, "#333"), variables=taken), variables=dict(far="#444")).own["fill"]
             for name in ("accent", "one", "other", "alone")]
    assert fills == ["#ff8000", "#333", "#333", "#444"]
    assert found(swatch(fill=var("no", var("accent"))), variables=warm).own["fill"] == "#ff8000"
    # What an element paints itself reads those in force where it stands.
    assert dict(found(swatch(), variables=warm).inherited["variables"]) == warm

    # A rule states them and takes them, name over name; what reads wrong is refused naming the declaration.
    sheet = [rule(".card", variables=dict(warm, gutter=4)), rule("box.card", variables=cool, padding=var("gutter"))]
    card = found(swatch(classes="card"), sheet=sheet)
    assert (card.own["fill"], card.padding) == ("#0080ff", (4,) * 4)
    with pytest.raises(ValueError, match="'fill' takes a colour"):
        found(swatch(), variables=dict(accent="nothing"))
    with pytest.raises(ValueError, match="'nothing' is not a value of 'padding'"):
        found(swatch(padding=var("gutter")), variables=dict(gutter="nothing"), sheet=[rule("box", width=var("wide", 3))])
    for wrong in (lambda: var("--accent"), lambda: var(3), lambda: box(variables={"a b": 1})):
        with pytest.raises(ValueError, match="takes the name of a variable"):
            wrong()
    assert box(fill=var("a")) == box(fill=var("a")) != box(fill=var("a", "red"))


def test_a_variable_stated_otherwise_reaches_whatever_takes_it_on_a_kept_tree(instrument):
    def described(accent="#ff8000", gutter=4, inner=None, **declared):
        return box(box(text("ab", ink=var("accent"), size=8), box(width=8, height=8, fill=var("accent", "#808080")),
                       padding=var("gutter"), key="held", variables=inner),
                   variables=dict(accent=accent, gutter=gutter), family=instrument, **declared)

    each_shown([described(), described("#0080ff"), described("#0080ff", 9), described("#0080ff", 9, dict(accent="#0f0")),
                described("#111", 9, dict(accent="#0f0")), described("#111", 9), described(None, None),
                described(classes="card"), described()], sheet=[rule(".card", fill=var("accent"))])

    tree = Tree(40, 20)
    tree.render(described())
    held, before = tree.find("held"), tree.counts
    tree.render(described())
    assert tree.counts - before == Counts()
    tree.root.children[0].set(variables=dict(accent="#0080ff", gutter=6))
    assert held.padding == (6,) * 4 and held.children[1].own["fill"] == held.children[0].ink == "#0080ff"

    # A declaration that takes one changes over time as if it were written there, and so do its first and its last state.
    def moving(accent, *, there=True):
        return box(box(key="it", fill=var("accent"), transition="1s linear", width=10, height=10,
                       starting_style=dict(fill=var("dim")), ending_style=dict(fill=var("dim"))) if there else None,
                   variables=dict(accent=accent, dim="#000000"))

    tree = Tree(40, 20)
    seen = []
    for now, description in ((0, moving("#ffffff")), (0.5, None), (1, None), (1, moving("#ff0000")), (1.5, None),
                             (2, None), (2, moving("#ff0000", there=False)), (2.5, None)):
        if description is not None:
            tree.render(description)
            tree.update(now)
        else:
            tree.update(now)
            seen.append(tree.root.children[0].children[0].own["fill"])
    assert seen == [pytest.approx((0.5, 0.5, 0.5, 1)), "#ffffff", pytest.approx((1, 0.5, 0.5, 1)), "#ff0000",
                    pytest.approx((0.5, 0, 0, 1))]


def test_among_matching_rules_the_more_specific_wins_then_the_nearer_sheet_then_the_later():
    def ink(outer, inner, classes):
        tree = Tree(100, 100, sheet=outer)
        tree.render(box(text("t", key="t", classes=classes), sheet=inner))
        return tree.find("t").inherited["ink"]

    one, two = "#000001", "#000002"
    cases = [
        # A class beats a kind, written before it or after.
        (((rule(".a", ink=one), rule("text", ink=two)), (), "a"), one),
        # A kind beside a class beats the class alone.
        (((rule("text.a", ink=one), rule(".a", ink=two)), (), "a"), one),
        # Of two as specific, the later.
        (((rule(".a", ink=one), rule(".a", ink=two)), (), "a"), two),
        # '*' weighs nothing.
        (((rule("text", ink=one), rule("*", ink=two)), (), ""), one),
        (((rule(".a", ink=one), rule("*.a", ink=two)), (), "a"), two),
        # A comma list weighs the alternative that matched.
        (((rule(".a.b.c, .b", ink=one), rule("text.b", ink=two)), (), "b"), two),
        (((rule("text.b", ink=two), rule(".a.b.c, .b", ink=one)), (), "a b c"), one),
        # The nearer sheet, however early its rule.
        (((rule(".a", ink=one),), (rule(".a", ink=two), rule(".z", ink=one)), "a"), two),
        # Specificity before nearness.
        (((rule("text.a", ink=one),), (rule(".a", ink=two),), "a"), one),
    ]
    assert [ink(*case) for case, _ in cases] == [expected for _, expected in cases]

    def holder_ink(inner):
        tree = Tree(100, 100)
        tree.render(box(key="holder", classes="a", sheet=inner))
        return tree.find("holder").inherited["ink"]

    # ':root' counts as a class does, each time it is written.
    held = [
        ((rule(":root", ink=one), rule(".a", ink=two)), two),
        ((rule(":root:root", ink=one), rule(".a", ink=two)), one),
        ((rule(".a.a", ink=one), rule(".a", ink=two)), one),
        ((rule(":root.a", ink=one), rule(".a.a", ink=two)), two),
    ]
    assert [holder_ink(inner) for inner, _ in held] == [expected for _, expected in held]


def test_type_a_rule_states_is_inherited_and_its_ems_and_rems_resolve_as_if_written_on_the_element():
    tree = Tree(200, 100, sheet=[rule(":root", size="12pt"), rule(".big", size=30), rule(".double", size="2em"),
                                 rule(".pad", padding="1em", width="1rem", letter_spacing="0.5em")])
    tree.render(box(text("a", key="inherits"), box(text("a", key="double", classes="double"), size=10),
                    box(key="pad", classes="pad", size=20), classes="big"))
    assert tree.root.inherited["size"] == 16.0
    assert tree.find("inherits").inherited["size"] == 30
    assert tree.find("double").inherited["size"] == 20
    pad = tree.find("pad")
    assert (pad.settings.padding, pad.settings.width, pad.inherited["letter_spacing"]) == ("20px", "16px", 10.0)
    # A rem is times the size a ':root' rule of the tree's sheet states, unless the tree's own keywords state one.
    for declared, rem in {(): 16.0, (("size", 8),): 8.0}.items():
        tree = Tree(100, 100, sheet=[rule(":root", size="12pt")], **dict(declared))
        tree.render(box(key="b", width="1rem"))
        assert tree.find("b").settings.width == f"{rem:g}px"


def test_a_rules_wrong_value_is_refused_where_an_elements_is_naming_the_selector():
    written = {
        lambda: rule(".x", opacity="x"): "in the rule '.x': 'opacity' takes a number, not 'x'",
        lambda: rule(".x", blend="overly"): "in the rule '.x': 'blend' takes the name of a blend",
        lambda: rule(".x", fill="#ff000"): "in the rule '.x': 'fill' takes a colour",
        lambda: rule(".x", fill=5): "in the rule '.x': 'fill' takes a colour",
        lambda: rule(".x", border_color=(1, 0)): "in the rule '.x': 'border_color' takes a colour",
        lambda: rule(".x", ink="nope"): "in the rule '.x': 'ink' takes a colour",
        lambda: rule(".x", size="big"): "in the rule '.x': 'big' is not a length for 'size'",
        lambda: rule(".x", box_shadow="soft"): "in the rule '.x': ",
        lambda: rule(".x", rotate="far"): "in the rule '.x': ",
        lambda: rule(".x", shape=3): "in the rule '.x': ",
        lambda: rule(".x", letter_spacing="wide"): "in the rule '.x': ",
    }
    for call, sentence in written.items():
        with pytest.raises((TypeError, ValueError), match=sentence):
            call()

    def rendered(sheet, element):
        Tree(100, 100, sheet=sheet).render(element)

    refused = [
        (rule(".x", padd=3), box(classes="x"), "in the rule '.x': 'padd' is not something a box declares"),
        (rule(".x", padding="1ex"), box(classes="x"),
         "in the rule '.x': on a box under BoxLayout: '1ex' is not a value of 'padding'"),
        (rule("*", fit="cover"), box(), "in the rule '\\*': 'fit' is not something a box declares"),
        # The element's own setting is refused as it is without rules.
        (rule(".x", padding=2), box(classes="x", padd=1), "^'padd' is not something a box declares"),
    ]
    for stated, element, sentence in refused:
        with pytest.raises((TypeError, ValueError), match=sentence):
            rendered([stated], element)
    # A setting the element's own keyword replaces is not read.
    rendered([rule(".x", padding="1ex")], box(classes="x", padding=2))

    # An element's own colour or blend is refused where it is written, as a rule's is.
    for declared, sentence in {(("blend", "overly"),): "'blend' takes the name of a blend, such as 'multiply', "
                                                      "not 'overly': ",
                               (("fill", "#ff000"),): "'fill' takes a colour, a paint or a fill laid against the box, "
                                                      "not '#ff000'"}.items():
        with pytest.raises(ValueError, match=re.escape(sentence)):
            box(**dict(declared))
    with pytest.raises(ValueError, match="a shadow's color is a colour, not '#12'"):
        Shadow(color="#12")
    # A colour that is not text or numbers, such as a gradient or a function of the box's size, is a paint as written.
    assert box(fill=Gradient.linear(0, 0, 1, 0, [(0, "#f00"), (1, "#00f")])).own["fill"] is not None

    # How an image fits its box is refused where it is written, as every other declaration is.
    picture = _native.Image.from_rgba8(1, 1, bytes(4))
    with pytest.raises(ValueError, match="in the rule '.x': 'fit' takes the way an image fits its box"):
        rule(".x", fit="squash")
    with pytest.raises(ValueError, match="^'fit' takes the way an image fits its box"):
        image(picture, fit="squash")


def test_a_fill_border_colour_or_ink_taken_where_written_is_painted_and_any_other_is_refused_there_naming_it():
    gradient = Gradient.linear(0, 0, 40, 0, [(0, "#f00"), (1, "#00f")])
    picture = _native.Image.from_rgba8(1, 1, bytes(4))
    maker = Graphics(4, 4)
    # Colours in every form, a surface named with its size, a gradient, an image and a composition are
    # painted by all three; a fill laid against the box is the fill's alone.
    colours = ["#ff0000", (1, 0, 0), [1, 0, 0], (1.0, 0.0, 0.0, 0.5), [numpy.float32(1), Fraction(0), 0, 1]]
    paints = colours + [("feed", 40, 40), ["feed", 40.0, 40.0], gradient, picture, maker]
    taken = {"fill": paints + [linear("#f00", "#00f"), lambda width, height: "#ff0000"],
             "border_color": paints, "ink": paints}
    for name, values in taken.items():
        for value in values:
            tree = Tree(40, 40)
            tree.render(box(text("a"), width=40, height=40, border_width=2, **{name: value}))
            tree.paint()
            if isinstance(value, (tuple, list)) and isinstance(value[0], str) and value[0] == "feed":
                assert "surface feed 40 by 40" in tree.paint().transcript(), (name, value)
            assert box(**{name: value}) == box(**{name: value}), (name, value)

    # Anything else is refused where it is written, on an element, in a rule and through set, naming it.
    refused = {"fill": [(1, 2), ("feed", "x", 40), [1, "a", 0], (True, 0, 0), object(), 5],
               "border_color": [linear("#f00", "#00f"), lambda width, height: "#ff0000", (1, 2), object()],
               "ink": [radial("#f00", "#00f"), lambda width, height: "#ff0000", ("feed", 40, -1), object()]}
    for name, values in refused.items():
        for value in values:
            with pytest.raises((TypeError, ValueError), match=f"^'{name}' takes "):
                box(**{name: value})
            with pytest.raises((TypeError, ValueError), match=f"^in the rule '.x': '{name}' takes "):
                rule(".x", **{name: value})
            tree = Tree(40, 40)
            tree.render(box(key="a"))
            with pytest.raises((TypeError, ValueError), match=f"'{name}' takes "):
                tree.find("a").set(**{name: value})


def test_placed_rules_are_the_rules_that_matched_weakest_first_and_the_placed_element_holds_what_was_written():
    kind, title, both = rule("text", ink="#000001"), rule(".title", size=32, padding=4), rule("text.title", fill="#ff0000")
    tree = Tree(100, 100, sheet=[both, title, kind, rule(".other", size=1)])
    tree.render(text("a", key="t", classes="title"))
    placed = tree.find("t")
    assert placed.rules == (kind, title, both)
    assert (placed.own, placed.inherited["size"], placed.inherited["ink"], placed.settings.padding) == \
        ({"fill": "#ff0000"}, 32, "#000001", "4px")
    assert (placed.element.own, placed.element.inherited, placed.element.settings) == ({}, {}, {})
    tree.render(text("a", key="t"))
    assert placed.rules == (kind,)


def test_classes_or_a_sheet_stated_anew_restyle_what_they_reach_and_leave_nothing_of_a_rule_that_no_longer_matches():
    sheet = [rule(".lit", fill="#ff0000", padding=10, opacity=0.5), rule(".wide", width=80)]

    def described(classes=None, inner=None):
        return box(box(box(key="leaf", height=10), key="card", classes=classes, sheet=inner), key="outer")

    def painted(tree):
        return (tree.paint().transcript(), tree.bounds("card"), tree.bounds("leaf"))

    def plain(**declared):
        tree = Tree(100, 100)
        tree.render(box(box(box(key="leaf", height=10), key="card", **declared), key="outer"))
        return painted(tree)

    lit = plain(fill="#ff0000", padding=10, opacity=0.5)
    bare = plain()
    tree = Tree(100, 100, sheet=sheet)
    changes = [
        (lambda: tree.render(described()), bare),
        (lambda: tree.find("card").set(classes="lit"), lit),
        (lambda: tree.find("card").set(classes=None), bare),
        (lambda: tree.render(described("lit")), lit),
        (lambda: tree.render(described("wide")), plain(width=80)),
        (lambda: tree.render(described()), bare),
        (lambda: tree.render(described(inner=[rule(":root", fill="#00ff00")])), plain(fill="#00ff00")),
        (lambda: tree.find("card").set(sheet=[rule("box", padding=4)]), plain(padding=4)),
        (lambda: tree.find("card").set(sheet=None), bare),
        (lambda: tree.find("outer").set(sheet=[rule("box", padding=2)]), None),
    ]
    for step, (change, expected) in enumerate(changes):
        change()
        if expected is not None:
            assert painted(tree) == expected, step
    # A sheet stated anew on an element reaches everything in it.
    assert [tree.find(key).settings.padding for key in ("outer", "card", "leaf")] == ["2px", "2px", "2px"]

    # A sheet stated anew that an element inside refuses leaves the element and all it holds as they were.
    tree = Tree(200, 200)
    tree.render(box(box(key="first", height=10), box(key="second", height=10, classes="leaf"), key="holder"))
    before = {key: (tree.find(key).element, tree.find(key).own, tree.find(key).settings, tree.find(key).rules,
                    tree.bounds(key)) for key in ("holder", "first", "second")}
    with pytest.raises(ValueError, match="in the rule '.leaf': .*'bogus' is not a value of 'width'"):
        tree.find("holder").set(sheet=[rule("box", fill="#ff0000", padding=7), rule(".leaf", width="bogus")])
    assert {key: (tree.find(key).element, tree.find(key).own, tree.find(key).settings, tree.find(key).rules,
                  tree.bounds(key)) for key in ("holder", "first", "second")} == before


def test_what_an_element_matched_is_kept_with_it_so_restating_it_looks_nothing_up_however_many_classes(monkeypatch):
    built = []
    making = sheets.Matched.__init__
    monkeypatch.setattr(sheets.Matched, "__init__", lambda matched, *given: built.append(1) or making(matched, *given))
    tree = Tree(100, 100, sheet=[rule(".item", padding=1)])
    count = sheets._KEPT + 100

    def described(opacity):
        return box([box(key=index, opacity=opacity, classes=f"item own{index}") for index in range(count)])

    tree.render(described(0.5))
    before, stated = len(built), tree.counts.stated
    tree.render(described(0.25))
    assert (len(built) - before, tree.counts.stated - stated) == (0, count)


def test_matching_costs_a_lookup_and_an_equal_sheet_built_anew_each_frame_is_not_indexed_again(monkeypatch):
    # A rule is parsed and read once, when it is written, and never again however often it matches.
    readings, parsings = [], []
    reader, parser = style.READ["opacity"], sheets.parsed
    monkeypatch.setitem(style.READ, "opacity", lambda name, value: readings.append(value) or reader(name, value))
    monkeypatch.setattr(sheets, "parsed", lambda selector: parsings.append(selector) or parser(selector))
    faded = rule(".faded", opacity=0.5)
    tree = Tree(100, 100, sheet=[faded])
    for frame in range(3):
        tree.render([box(classes="faded"), text("a", classes="faded")])
        tree.paint()
    assert (readings, parsings) == ([0.5], [".faded"])
    monkeypatch.undo()

    many = Sheet(rule(f".class{index}", size=index) for index in range(1000))
    many = Sheet(many, rule("text", ink="#ff0000"), rule(":root", size=12))
    # An element is looked up by its classes, its kind and whether it is the root, never against every rule.
    assert len(list(many._candidates("text", frozenset({"class5"}), False))) == 2
    assert len(list(many._candidates("box", frozenset(), True))) == 1

    def described():
        return box([text("a", classes="class5"), text("b", classes="class5")], key="holder",
                   sheet=[rule(".class5", ink="#000005")])

    tree = Tree(100, 100, sheet=many)
    tree.render(described())
    holder = tree.find("holder")
    scope, first = holder._scope, holder.element.sheet
    # The holder, and the two texts, which are one kind with the same classes.
    assert len(scope._matched) == 2 and first._index is not None
    # The same scope, with what it matched, and the sheet built anew is never indexed, whether or not the holder
    # is stated anew with it.
    for again, stated in ((described(), 0), (described().restated(fill="#ffffff"), 1)):
        before = tree.counts
        tree.render(again)
        assert ((tree.counts - before).stated, holder._scope is scope, again.sheet._index) == (stated, True, None)
    assert [child.inherited["ink"] for child in holder.children] == ["#000005", "#000005"]
    # Where no sheet is in force an element is styled by its own keywords, not a copy of them.
    tree = Tree(100, 100)
    tree.render(box(key="b", fill="#ff0000"))
    placed = tree.find("b")
    assert (placed._scope, placed.rules, placed.own is placed.element._own) == (None, (), True)

    # What a scope keeps is bounded: classes made new each frame let the earliest go.
    tree = Tree(100, 100, sheet=[rule(".lit", fill="#ff0000")])
    for frame in range(sheets._KEPT + 50):
        tree.render(box(key="b", classes=["lit", f"step{frame}"]))
    assert len(tree.root._scope._matched) <= sheets._KEPT and tree.find("b").own == {"fill": "#ff0000"}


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
    tree.render(row(text("held"), box(width=20, height=20, fill="#58a6ff")))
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


def test_an_element_is_measured_as_a_box_of_its_width_would_hold_it_before_it_is_described(instrument):
    tree = Tree(200, 100, padding=30, gap=9, align_items="center", family=instrument, size=20,
                sheet=[rule(".small", size=10), rule("box", padding=5), rule("*", margin=0)])
    tree.render(box(key="mounted"))
    mounted, before = tree.find("mounted"), tree.counts
    words = "aaaa " * 9
    measured = {
        "a word": (text("aaaa"), None), "by a rule": (text("aaaa", classes="small"), None),
        "broken": (text(words), 110), "a box": (box(text("aaaa"), row(box(width=70, height=8))), None),
        "a share": (box(width="50%", height=8), 100), "grown": (box(flex_grow=1), 40),
        "out of the flow": (box(position="absolute", width=20, height=30), None)}
    for name, (element, width) in measured.items():
        placed = Tree(200, 100, family=instrument, size=20, sheet=tree._declared["sheet"])
        placed.render(box(element.restated(), position="absolute", padding=0, width=width))
        assert tree.measure(element, width) == placed.root.children[0].children[0].bounds[2:], name
        # Measured again after others, it is as large.
        assert tree.measure(element, width) == Tree(200, 100, family=instrument, size=20,
                                                    sheet=tree._declared["sheet"]).measure(element, width), name
    assert tree.measure(text("aaaa")) == (48, tree.measure("aaaa")[1])
    # As wide as it wants, and no wider than the surface as it is now.
    assert 110 < tree.measure(text(words))[0] <= 200 < tree.measure(box(width=300))[0]
    tree.resize(80, 100)
    assert tree.measure(text(words))[0] <= 80
    # What changes over time is as large as it comes to.
    assert tree.measure(box(width=30, height=4, transition="1s", starting_style=dict(width=0))) == (30, 10)
    assert tree.find("mounted") is mounted and tree.counts - before == Counts()

    with pytest.raises(TypeError, match="one element"):
        tree.measure([box(), box()])
    with pytest.raises(TypeError, match="under BoxLayout, not under Layout"):
        Tree(10, 10, layout=Layout()).measure(box())


def test_the_box_layout_rounds_every_edge():
    tree = Tree(100, 100)
    tree.render([box(width=10.4, height=10.6), box(width=33.33, height=5)])
    tree.lay_out()
    assert [placed.bounds for placed in tree.root.children] == [(0, 0, 10, 11), (0, 11, 33, 5)]
    # How wide a box comes out depends on where it starts: one 10.4 wide from 0.4 ends at 10.8.
    tree.render(row(box(width=0.4), box(width=10.4), gap=0))
    tree.lay_out()
    assert tree.root.children[0].children[1].bounds == (0, 0, 11, 0)


def test_a_rem_is_times_the_size_any_rule_states_for_the_surface():
    for sheet in ([rule(":root", size=20)], [rule("box", size=20)], [rule("*", size=20)], []):
        tree = Tree(200, 100, sheet=sheet)
        tree.render(box(width="2rem", height=10))
        tree.lay_out()
        assert tree.root.children[0].bounds[2] == (40 if sheet else 32), sheet


def test_a_canvas_starts_in_the_type_and_ink_of_its_element_and_follows_them(instrument):
    set_in = []

    def draw(graphics):
        graphics.no_stroke()
        graphics.rect(0, 0, 10, 10)
        set_in.append(graphics.text_layout("Hamburg").width)

    def described(ink, size):
        return box(canvas(draw, width=10, height=10), ink=ink, size=size, family=instrument, letter_spacing="0.1em")

    warm, cool = each_shown([described("#ff0000", 10), described("#0000ff", 20)])
    assert (warm.pixel(5, 5), cool.pixel(5, 5)) == ((255, 0, 0, 255), (0, 0, 255, 255))
    for size, width in zip((10, 20), sorted(set(set_in))):
        assert width == typesetting.layout("Hamburg", family=instrument, size=size, letter_spacing=size / 10).width


def test_an_element_copied_is_itself_as_any_value_that_does_not_change_is():
    described = box(text("a"), classes="held")
    assert copy.copy(described) is described and copy.deepcopy([described])[0] is described
