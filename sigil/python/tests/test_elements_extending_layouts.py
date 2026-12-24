"""Layouts of a sketch's own: what a tree tells one, what it takes from one, and what it refuses of one."""

import math
from dataclasses import dataclass

import numpy
import pytest

from sigil.elements import PAINT, Element, Kind, Layout, Place, Tree, box, canvas


class Placing(Layout):
    """Gives the root the surface and every child of it what ``places`` says for its key, answering ``answers``."""

    def __init__(self, places=None, answers=None):
        self.places, self.answers, self.asked = places or {}, answers, 0

    def arrange(self, root, width, height):
        self.asked += 1
        root.place = Place(0, 0, width, height)
        for child in root.children:
            child.place = self.places.get(child.key, Place(30, 30, 20, 20))
        return None if self.answers is None else self.answers(root)


def painted(tree):
    return tree.paint().transcript()


@pytest.mark.parametrize("answers", [lambda root: [None], lambda root: 3, lambda root: [root, "a"]])
def test_an_arrange_that_answers_what_is_no_placed_element_is_refused_naming_the_layout_and_is_asked_again(answers):
    described = [box(key="a", fill="#ff0000"), box(key="b", fill="#00ff00")]
    layout = Placing(answers=answers)
    tree = Tree(60, 60, layout=layout)
    tree.render(described)
    for question in range(2):
        with pytest.raises(TypeError, match="^Placing.arrange answers the placed elements .* is not a placed element$"):
            tree.bounds("a")
    # Mended, it is asked again, and what it had already placed need not be among what it answers.
    layout.answers = lambda root: []
    assert [tree.bounds("a"), tree.bounds("b")] == [(30, 30, 20, 20)] * 2 and layout.asked == 3
    fresh = Tree(60, 60, layout=Placing())
    fresh.render(described)
    assert painted(tree) == painted(fresh)


@pytest.mark.parametrize("place, error", [
    ((0, 0, 5, 5), TypeError), (None, TypeError), (Place("1", 0, 5, 5), TypeError), (Place(0, 0, 5, 5, padding=2), TypeError),
    (Place(math.nan, 0, 5, 5), ValueError), (Place(0, 0, math.inf, 5), ValueError), (Place(0, 0, 5, 5, z=math.nan), ValueError),
    (Place(0, 0, 5, 5, border=(1, 1)), ValueError), (Place(0, 0, 5, 5, padding=(0, 0, math.nan, 0)), ValueError)])
@pytest.mark.parametrize("answers", [None, lambda root: root.children])
def test_a_place_that_is_not_one_of_finite_numbers_is_refused_naming_the_layout_and_the_element(place, error, answers):
    described = [box(key="a"), box(key="b", fill="#00ff00"), box(key="c")]
    layout = Placing({"a": Place(1, 2, 3, 4), "b": place, "c": Place(5, 6, 7, 8)}, answers)
    tree = Tree(60, 60, layout=layout)
    tree.render(described)
    for question in range(2):
        with pytest.raises(error, match="^Placing gives <box key='b' .*> the place .*: a place is a Place of finite numbers"):
            tree.bounds("c")
    with pytest.raises(error, match="^Placing gives"):
        tree.paint()
    layout.places["b"] = Place(9, 9, 9, 9)
    assert [tree.bounds(key) for key in "abc"] == [(1, 2, 3, 4), (9, 9, 9, 9), (5, 6, 7, 8)]
    fresh = Tree(60, 60, layout=layout)
    fresh.render(described)
    assert painted(tree) == painted(fresh)


def test_what_an_arrange_placed_before_it_raised_stands_there_once_it_has_arranged():
    class Changed(Placing):
        """Answers only what it gave another place, and raises the second time, once it has given them."""

        def arrange(self, root, width, height):
            were = {placed: placed.place for placed in (root, *root.children)}
            super().arrange(root, width, height)
            if self.asked == 2:
                raise RuntimeError("not placed")
            return [placed for placed, place in were.items() if placed.place != place]

    layout = Changed({"a": Place(1, 1, 5, 5)})
    tree = Tree(60, 60, layout=layout)
    tree.render([box(key="a", fill="#ff0000")])
    tree.paint()
    layout.places["a"] = Place(20, 20, 5, 5)
    tree.render([box(key="a", fill="#00ff00")])
    with pytest.raises(RuntimeError):
        tree.bounds("a")
    assert tree.bounds("a") == (20, 20, 5, 5)
    fresh = Tree(60, 60, layout=Placing(layout.places))
    fresh.render([box(key="a", fill="#00ff00")])
    assert painted(tree) == painted(fresh)


def test_a_content_whose_size_depends_on_what_cannot_be_compared_is_measured_anew_whenever_it_is_stated():
    class Plot(Kind):
        name = "plot"
        measured = True
        declares = PAINT | {"data", "apart"}

        def depends(self, placed):
            return (placed.own["data"],) if placed.own.get("apart") else placed.own["data"]

        def measure(self, placed, known_width, known_height, width, height):
            data = placed.depends[0] if placed.own.get("apart") else placed.depends
            return (float(data.max()), 10.0)

    plot = Plot()
    for apart in (False, True):
        tree = Tree(100, 40, align_items="flex-start")
        for data in ([1, 2], [3, 4], [3, 4], [5, 6, 7]):
            described = Element(plot, data=numpy.array(data), apart=apart, key="a")
            fresh = Tree(100, 40, align_items="flex-start")
            for each in (tree, fresh):
                each.render(described)
            assert tree.bounds("a") == fresh.bounds("a") == (0, 0, max(data), 10)


def test_a_tree_that_draws_its_own_picture_is_refused_as_one_that_shows_itself_and_paints_what_is_described_next():
    tree, other = Tree(100, 50), Tree(100, 50)
    other.render(canvas(lambda graphics: graphics.draw(tree.paint()), width=10, height=10))
    for shows in (lambda graphics: graphics.draw(tree.paint()), lambda graphics: graphics.draw(other.paint())):
        tree.render(canvas(shows, width=10, height=10))
        with pytest.raises(ValueError, match="^a tree is shown inside itself, through the makers that show it"):
            tree.paint()
        fresh = Tree(100, 50)
        for each in (tree, fresh):
            each.render(box(width=10, height=10, fill="#ff0000"))
        assert painted(tree) == painted(fresh)
    # A picture of another tree is drawn like any other.
    tree.render(canvas(lambda graphics: graphics.draw(fresh.paint()), width=10, height=10))
    assert "#ff0000" in painted(tree)
