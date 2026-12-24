"""What an author's own kinds and layouts are given: values that change over time, that take variables, and that keep their class."""

from dataclasses import dataclass, field
from functools import cached_property

import pytest

from sigil.elements import Layout, Place, Tree, box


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
