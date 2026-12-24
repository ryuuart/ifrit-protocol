"""What an author's own kinds and layouts are given: values that change over time, that take variables, and that keep their class."""

from dataclasses import dataclass, field
from functools import cached_property
from typing import NamedTuple

import pytest

from sigil.elements import PAINT, Element, Kind, Layout, Place, Tree, box, text, var


@dataclass(frozen=True, slots=True)
class Slotted:
    turn: float = 0.0


@dataclass(frozen=True)
class Derived:
    turn: float = 0.0
    degrees: float = field(init=False, default=0.0)

    def __post_init__(self):
        object.__setattr__(self, "degrees", self.turn * 360.0)

    @cached_property
    def half(self):
        return self.turn / 2.0


@pytest.mark.parametrize("settings", [Slotted, Derived])
def test_a_setting_of_any_dataclass_a_layout_takes_moves(settings):
    class Ring(Layout):
        Settings = settings

        def arrange(self, root, width, height):
            root.place = Place(0, 0, width, height)
            for child in root.children:
                getattr(child.settings, "half", None)
                child.place = Place(child.settings.turn, 0, 10, 10)

    tree = Tree(100, 100, layout=Ring())
    for turn in (10.0, 20.0):
        tree.render(box(key="a", turn=turn, transition="1s linear"))
        tree.update(0.0)
    assert tree.bounds("a")[0] == 10.0
    tree.update(0.5)
    assert tree.bounds("a")[0] == 15.0
    assert getattr(tree.find("a").settings, "degrees", 5400.0) == 5400.0
    tree.update(1.0)
    assert tree.bounds("a")[0] == 20.0


def shown_between(kind, start, end, share=0.5, around=None, **declared):
    """The element of ``kind`` part of the way through a change of what it declares, in a tree that is then painted."""
    tree = Tree(100, 40)
    for changing in (start, end):
        tree.render(box(Element(kind, key="a", transition="1s linear", **changing), **(around or {}), **declared))
        tree.update(0.0)
    tree.update(share)
    tree.paint()
    return tree.find("a")


def of_kind(*names):
    kind = Kind()
    kind.name, kind.layout, kind.declares = "track", {"height": 20}, PAINT | set(names)
    return kind


@pytest.mark.parametrize("name", ["plain", "position", "gap", "width", "top", "margin", "widows", "column_count"])
def test_a_name_a_kind_declares_moves_as_its_own_though_a_layout_setting_is_called_so(name):
    placed = shown_between(of_kind(name), {name: -1.0}, {name: 0.0})
    assert placed.own[name] == -0.5
    assert getattr(placed.settings, name, None) is None
    assert placed.settings.height == "20px"


def test_a_name_a_kind_declares_moves_as_its_own_though_the_type_has_one_called_so():
    placed = shown_between(of_kind("font_size"), dict(font_size=1.0), dict(font_size=2.0), font_size=30)
    assert (placed.own["font_size"], placed.inherited["font_size"]) == (1.5, 30.0)
    # Taken back, it is not the type's that it goes to, and the type's own change is not its.
    tree = Tree(100, 40)
    kind = of_kind("font_size")
    for own, around in ((dict(font_size=2.0), 10.0), (dict(font_size=2.0), 20.0), ({}, 20.0)):
        tree.render(box(Element(kind, key="a", transition="1s linear", **own), font_size=around))
        tree.update(0.0)
        tree.update(0.5)
        placed = tree.find("a")
        assert placed.own.get("font_size") == own.get("font_size")
    assert "font_size" not in tree.find("a").own


@pytest.mark.parametrize("start, end", [
    ("#ff0000", "#0000ff"), ("#102030", "#405060"), ("#000000", "#111111"), ("red", "blue"),
    ("transparent", "#ff8800"), ("oklch(0.7 0.1 30)", "blue"), ("rgb(10 20 30)", "rgb(200 100 50)"),
    ("#ff0000", (0.0, 0.0, 1.0, 0.5)), ("currentcolor", "#00ff00"),
])
def test_two_colours_in_a_name_a_kind_declares_pass_through_the_colours_a_fill_does(start, end):
    class Bar(Kind):
        name = "bar"
        layout = {"height": 20}
        declares = PAINT | {"tint", "tints"}

        def paint(self, graphics, placed):
            for tint in (placed.own["tint"], *placed.own["tints"]):
                graphics.fill(tint)
                graphics.rect(*placed.inner)

    placed = shown_between(Bar(), dict(tint=start, tints=[start, "#ffffff"], background=start),
                           dict(tint=end, tints=[end, "#000000"], background=end), share=0.3, color="#804020")
    assert placed.own["tint"] == placed.own["background"] == placed.own["tints"][0]
    assert all(0.0 <= channel <= 1.0 for channel in placed.own["tint"])


def test_text_in_a_name_a_kind_declares_moves_by_its_numbers_and_never_by_the_digits_of_a_colour_in_it():
    kind = of_kind("mark")
    assert shown_between(kind, dict(mark="4px"), dict(mark="8px")).own["mark"] == "6px"
    assert shown_between(kind, dict(mark="#102030 4px"), dict(mark="#102030 8px")).own["mark"] == "#102030 6px"
    assert shown_between(kind, dict(mark="#102030 4px"), dict(mark="#405060 4px")).own["mark"] == "#405060 4px"
    assert shown_between(kind, dict(mark="#102030"), dict(mark="4px")).own["mark"] == "4px"


class Point(NamedTuple):
    x: float
    y: float
    colour: str = "#000000"


class Extent(NamedTuple):
    width: float
    height: float
    colour: str = "#000000"


class Dot(Kind):
    name = "dot"
    layout = {"height": 40}
    declares = PAINT | {"at", "marks"}

    def paint(self, graphics, placed):
        at = placed.own["at"]
        graphics.fill(at.colour)
        graphics.circle(at.x, at.y, 8)


def test_a_tuple_with_names_a_kind_declares_keeps_them_while_it_changes_and_where_it_takes_a_variable():
    dot = Dot()
    placed = shown_between(dot, dict(at=Point(10, 20), marks=[Point(0, 0)]),
                           dict(at=Point(80, 20, "#ffffff"), marks=[Point(4, 8)]))
    assert placed.own["at"][:2] == (45.0, 20.0) and placed.own["at"].x == 45.0
    assert placed.own["marks"][0].y == 4.0
    # Two named otherwise have nothing between them, and one without names is given those of the other.
    other = of_kind("at")
    assert shown_between(other, dict(at=Extent(10, 20)), dict(at=Point(80, 20))).own["at"] == Point(80, 20)
    assert shown_between(other, dict(at=(10, 20, "#000000")), dict(at=Point(80, 20))).own["at"].x == 45.0

    tree = Tree(100, 40, variables=dict(across=3, accent="#ff0000"))
    tree.render(box(Element(dot, key="a", at=Point(var("across"), 20, var("accent")))))
    tree.paint()
    assert tree.find("a").own["at"] == Point(3, 20, "#ff0000") and tree.find("a").own["at"].x == 3


def test_a_tuple_with_names_a_layout_takes_keeps_them_while_it_changes():
    @dataclass(frozen=True)
    class Stands:
        at: tuple = (0.0, 0.0)

    class Pinned(Layout):
        Settings = Stands

        def arrange(self, root, width, height):
            root.place = Place(0, 0, width, height)
            for child in root.children:
                child.place = Place(child.settings.at.x, child.settings.at.y, 10, 10)

    class Where(NamedTuple):
        x: float
        y: float

    tree = Tree(100, 100, layout=Pinned())
    for across in (10, 30):
        tree.render(box(key="a", at=Where(across, var("down", 6)), transition="1s linear"))
        tree.update(0.0)
    tree.update(0.5)
    assert tree.bounds("a") == (20, 6, 10, 10)


def test_a_dictionary_a_kind_declares_takes_variables_in_its_values_as_a_list_does_in_its_parts():
    dial = of_kind("marks", "level")
    tree = Tree(100, 40, variables=dict(accent="#ff0000", deep=dict(low=var("accent"))))
    tree.render(box(
        Element(dial, key="a", marks=dict(low=var("accent"), high=[1, dict(at=var("none", 4))], plain=2)),
        Element(dial, key="b", marks=var("deep")),
        Element(dial, key="c", marks=dict(low=var("missing"), high=1), level=1),
        Element(dial, key="d", marks=[var("missing")], level=1),
    ))
    assert tree.find("a").own["marks"] == dict(low="#ff0000", high=(1, dict(at=4)), plain=2)
    assert tree.find("b").own["marks"] == dict(low="#ff0000")
    assert "marks" not in tree.find("c").own and "marks" not in tree.find("d").own
    with pytest.raises(TypeError):
        tree.find("a").own["marks"]["low"] = "#00ff00"


def test_a_dictionary_that_takes_a_variable_follows_it_where_the_element_is_not_described_otherwise():
    dial = of_kind("marks")
    tree = Tree(100, 40)
    for accent in ("#ff0000", "#00ff00"):
        tree.render(box(Element(dial, key="a", marks=dict(low=var("accent"))), variables=dict(accent=accent)))
        assert tree.find("a").own["marks"]["low"] == accent


def test_a_kind_that_shares_its_name_with_text_is_laid_out_as_any_other():
    def laid_out(name):
        kind = of_kind()
        kind.name = name
        tree = Tree(100, 60, font_size=10)
        for width in (20, 30):
            tree.render(box(box(float="left", width=width, height=40), Element(kind, key="own", gap=width),
                            text("words", key="words")))
            tree.paint()
        with pytest.raises(TypeError, match=f"on a {name} under BoxLayout: 'column_count' says how a text is set"):
            Tree(100, 60).render(box(Element(kind, column_count=2)))
        return tree.bounds("own"), tree.bounds("words")

    assert laid_out("text") == laid_out("track")


def test_a_paint_step_with_a_number_that_moves_is_carried_by_a_kind_that_declares_the_number():
    seen = []

    def needle(graphics, placed):
        seen.append(placed.own["level"])

    kind = of_kind("level")
    tree = Tree(100, 40)
    for start, level in ((0.0, 8.0), (2.0, 4.0)):
        tree.render(Element(kind, key="dial", level=level, paint=needle, transition="level 1s linear",
                            starting_style=dict(level=0)))
        for time in (0.0, 0.5, 1.0):
            tree.update(start + time)
            tree.paint()
    assert seen == [0.0, 4.0, 8.0, 8.0, 6.0, 4.0]


def test_a_variable_changes_at_once_and_the_declaration_that_takes_it_moves():
    tree = Tree(100, 40)
    for level in (0.0, 1.0):
        tree.render(box(box(key="a", opacity=var("level"), transition="1s linear"),
                        variables=dict(level=level), transition="variables 1s"))
        tree.update(0.0)
    tree.update(0.5)
    placed = tree.find("a")
    assert (placed.own["opacity"], placed.inherited["variables"]["level"]) == (0.5, 1.0)
