"""What an editor is told of the values a kind, a layout and a paint step are handed.

A method written over one of these takes the types of the one it is written
over, so they are held where the package states them: a checker reads the
same annotations as :func:`typing.get_type_hints` does here.
"""

import dataclasses
import typing
from collections.abc import Sequence
from typing import Any

import pytest

from sigil import Graphics, Path
from sigil.elements import (LAYOUT, BoxLayout, BoxSettings, Element, Kind, Layout, Place, Placed, Tree, box, canvas, column, grid,
                            image, paint, row, text)
from sigil.signals import Computed, Signal

SIZE = tuple[float, float]
RECTANGLE = tuple[float, float, float, float]
NONE = type(None)


def hints(function) -> dict[str, object]:
    return typing.get_type_hints(function)


# -- a kind --------------------------------------------------------------------


@pytest.mark.parametrize("name, answered, others", [
    ("depends", object, {}),
    ("measure", SIZE, {"known_width": float | None, "known_height": float | None, "width": float, "height": float}),
    ("has_baseline", bool, {}),
    ("baseline", float, {"width": float | None}),
    ("paint", NONE, {"graphics": Graphics}),
    ("volatile", bool, {}),
])
def test_a_method_of_a_kind_says_what_it_is_handed_and_what_it_answers(name, answered, others):
    assert hints(getattr(Kind, name)) == {"placed": Placed, **others, "return": answered}


# -- a placed element ----------------------------------------------------------


@pytest.mark.parametrize("name, answered", [
    ("bounds", RECTANGLE), ("inner", RECTANGLE), ("content", RECTANGLE), ("padding", RECTANGLE),
    ("border", RECTANGLE), ("outline", Path), ("offset", SIZE), ("leaving", bool), ("color", Any), ("key", Any),
])
def test_a_measure_of_a_placed_element_says_its_type(name, answered):
    assert hints(getattr(Placed, name).fget)["return"] == answered


def test_a_field_of_a_placed_element_says_its_type():
    stated = hints(Placed)
    assert {name for name in Placed.__slots__ if not name.startswith("_")} <= stated.keys()
    assert stated["own"] == stated["inherited"] == dict[str, Any]
    assert stated["children"] == list[Placed] and stated["parent"] == Placed | None and stated["place"] is Place
    # A layout's own class and whatever it keeps: what they are is its author's to know.
    assert stated["settings"] is Any and stated["handle"] is Any


def test_what_a_placed_element_says_of_its_description_is_what_an_element_has():
    described = hints(Placed)["element"]
    told = {name for name in vars(described) if not name.startswith("_")}
    has = {name for name in {*Element.__slots__, *vars(Element)} if not name.startswith("_")}
    assert told == has
    stated = typing.get_type_hints(Element)
    assert stated["kind"] is Kind and stated["children"] == tuple[Element | Signal | Computed, ...]


# -- a layout ------------------------------------------------------------------


@pytest.mark.parametrize("layout", [Layout, BoxLayout])
def test_a_method_of_a_layout_says_what_it_is_handed(layout):
    for name in ("mounted", "stated", "ordered", "remeasure", "released"):
        assert hints(getattr(layout, name))["placed"] is Placed
    assert hints(layout.stated)["before"] == Element | None
    assert hints(layout.read)["element"] is Element and hints(layout.refuse)["element"] is Element
    asked = hints(layout.arrange)
    assert asked["root"] is Placed and asked["width"] is asked["height"] is float


def test_an_arrange_answers_placed_elements_or_nothing():
    assert hints(Layout.arrange)["return"] == typing.Iterable[Placed] | None
    assert hints(Layout.read)["return"] is Any


def test_the_settings_of_a_box_are_a_class_an_editor_completes():
    assert typing.get_type_hints(BoxLayout)["Settings"] == typing.ClassVar[type[BoxSettings]]
    named = {field.name for field in dataclasses.fields(BoxSettings)}
    assert named == LAYOUT, (f"write in BoxSettings a field for each of {sorted(LAYOUT - named)}, "
                             f"and none for {sorted(named - LAYOUT)}")
    # One of the fields is called float, which leaves the type of that name what it is in the others.
    assert set(typing.get_type_hints(BoxSettings).values()) == {float | str | tuple | None}
    assert set(BoxLayout.settings().values()) == {"float | str | tuple | None"}


def test_settings_given_as_one_object_are_those_given_by_name():
    tree = Tree(100, 100)
    tree.render([box(key="one", layout=BoxLayout.Settings(width=30, height=20)), box(key="other", width=30, height=20)])
    assert tree.bounds("one")[2:] == tree.bounds("other")[2:] == (30, 20)


# -- a paint step --------------------------------------------------------------


def test_a_step_is_a_public_type_of_the_graphics_and_the_placed_element():
    assert {"Step", "Shape"} <= set(paint.__all__)
    assert typing.get_args(paint.Step) == ([Graphics, Placed], object)
    assert hints(Element.__init__)["paint"] == paint.Step | Sequence[paint.Step] | None | object


@pytest.mark.parametrize("maker", [box, column, row, grid, text, canvas, image])
def test_a_maker_of_an_element_says_that_paint_takes_steps(maker):
    assert hints(maker)["paint"] == hints(Element.__init__)["paint"]
    element = maker(lambda graphics: None, paint=paint.box) if maker is canvas else \
        maker(Graphics(4, 4), paint=paint.box) if maker is image else maker(paint=paint.box)
    assert element.painters == (paint.box,) and "paint" not in element.declared


@pytest.mark.parametrize("step", [paint.box, paint.content, paint.children, paint.strokes, paint.outline,
                                  paint.fill("red")])
def test_a_step_of_the_package_says_what_it_is_handed(step):
    assert hints(step) == {"graphics": Graphics, "placed": Placed, "return": NONE}


@pytest.mark.parametrize("maker", [paint.fill, paint.border, paint.stroke, paint.shadow, paint.bevel])
def test_what_makes_a_step_says_so_and_what_shape_it_takes(maker):
    stated = hints(maker)
    assert stated["return"] == paint.Step and stated["shape"] == paint.Shape | None
    assert typing.get_args(paint.Shape) == (Path, typing.Callable[[float, float], Path])
