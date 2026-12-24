"""What an author's own kinds and layouts are given: values that change over time, that take variables, and that keep their class."""

from dataclasses import dataclass, field
from functools import cached_property

import pytest

from sigil.elements import PAINT, Element, Kind, Layout, Place, Tree, box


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
    placed = shown_between(of_kind("size"), dict(size=1.0), dict(size=2.0), size=30)
    assert (placed.own["size"], placed.inherited["size"]) == (1.5, 30.0)
    # Taken back, it is not the type's that it goes to, and the type's own change is not its.
    tree = Tree(100, 40)
    kind = of_kind("size")
    for own, around in ((dict(size=2.0), 10.0), (dict(size=2.0), 20.0), ({}, 20.0)):
        tree.render(box(Element(kind, key="a", transition="1s linear", **own), size=around))
        tree.update(0.0)
        tree.update(0.5)
        placed = tree.find("a")
        assert placed.own.get("size") == own.get("size")
    assert "size" not in tree.find("a").own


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

    placed = shown_between(Bar(), dict(tint=start, tints=[start, "#ffffff"], fill=start),
                           dict(tint=end, tints=[end, "#000000"], fill=end), share=0.3, ink="#804020")
    assert placed.own["tint"] == placed.own["fill"] == placed.own["tints"][0]
    assert all(0.0 <= channel <= 1.0 for channel in placed.own["tint"])


def test_text_in_a_name_a_kind_declares_moves_by_its_numbers_and_never_by_the_digits_of_a_colour_in_it():
    kind = of_kind("mark")
    assert shown_between(kind, dict(mark="4px"), dict(mark="8px")).own["mark"] == "6px"
    assert shown_between(kind, dict(mark="#102030 4px"), dict(mark="#102030 8px")).own["mark"] == "#102030 6px"
    assert shown_between(kind, dict(mark="#102030 4px"), dict(mark="#405060 4px")).own["mark"] == "#405060 4px"
    assert shown_between(kind, dict(mark="#102030"), dict(mark="4px")).own["mark"] == "4px"
