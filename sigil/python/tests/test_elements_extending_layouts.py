"""Layouts of a sketch's own: what a tree tells one, what it takes from one, and what it refuses of one."""

import math
from dataclasses import dataclass

import numpy
import pytest

from sigil.elements import PAINT, Element, Kind, Layout, Place, Tree, box, canvas, rule, text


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


def test_a_layout_told_an_element_was_stated_reads_there_all_it_was_stated_with():
    class Told(Layout):
        """Every element as tall as its type, as wide as it is opaque and as deep as what it shows is long."""

        def stated(self, placed, before):
            placed.handle = Place(0, 0, 100 * placed.own.get("opacity", 1), placed.inherited["size"],
                                  z=len(placed.shows or ""))

        def arrange(self, root, width, height):
            root.place = Place(0, 0, width, height)
            for child in root.children:
                child.place = child.handle

    tree = Tree(100, 100, layout=Told())
    for size, opacity, words in ((20, 0.5, "a"), ("1.5rem", 0.7, "abc"), (30, 1, "")):
        fresh = Tree(100, 100, layout=Told())
        for each in (tree, fresh):
            each.render(text(words, key="a", size=size, opacity=opacity))
            each.lay_out()
        expected = (0, 0, 100 * opacity, 24 if size == "1.5rem" else size)
        assert tree.bounds("a") == fresh.bounds("a") == expected
        assert tree.find("a").place.z == fresh.find("a").place.z == len(words)
    # So it is of what is on its way, at each time the tree is told, and of what a mounted element is set to.
    tree.render(text("", key="a", size=30, opacity=0, transition="1s linear"))
    for time, wide in ((0.0, 100), (0.5, 50), (1.0, 0)):
        tree.update(time)
        assert tree.bounds("a")[2] == wide
    tree.find("a").set(size=40)
    tree.update(2.0)
    tree.update(3.0)
    assert tree.bounds("a")[3] == 40


def test_text_runs_round_the_outline_an_element_has_now_however_it_came_to_it(instrument):
    def described(radius, **declared):
        return box(box(key="float", float="left", width=40, height=40, shape_outside="border-box", border_radius=radius,
                       **declared), text("aaa " * 30, key="text"))

    def lines(tree):
        tree.lay_out()
        return [line.left for line in tree.find("text").text.lines]

    def fresh(radius):
        made = Tree(200, 200, family=instrument, size=10, line_height=1.0)
        made.render(described(radius))
        return lines(made)

    assert fresh(0) != fresh(20)
    tree = Tree(200, 200, family=instrument, size=10, line_height=1.0)
    for radius in (0, 20, "1em", 0):
        tree.render(described(radius))
        assert lines(tree) == fresh(radius)
    tree.find("float").set(border_radius=20)
    assert lines(tree) == fresh(20)
    # And at the last moment of a change as at those before it.
    tree.render(described(0, transition="1s linear"))
    for time in (0.0, 0.5, 1.0):
        tree.update(time)
        assert lines(tree) == fresh(20 * (1 - time))


@pytest.mark.parametrize("states_where", [False, True])
def test_an_element_leaves_out_of_the_flow_under_a_layout_that_has_a_position_and_not_the_box_layouts_other_words(states_where):
    @dataclass(frozen=True)
    class Bare:
        span: float = 40.0
        position: str | None = None

    @dataclass(frozen=True)
    class Stating(Bare):
        left: float | None = None
        width: float | None = None

    class Shelf(Layout):
        """Each element beside the one before it; one out of the flow where it says, or where it was, passed over by the rest."""

        Settings = Stating if states_where else Bare

        def arrange(self, root, width, height):
            root.place, across = Place(0, 0, width, height), 0
            for child in root.children:
                stated = child.settings
                if stated.position == "absolute":
                    assert child.leaving
                    if states_where:
                        child.place = Place(stated.left, 0, stated.width, 10)
                    continue
                child.place = Place(across, 0, stated.span, 10)
                across += stated.span

    def described(keys):
        return [box(key=key, fill="#ff0000", transition="1s linear", ending_style=dict(position="absolute", opacity=0))
                for key in keys]

    tree = Tree(200, 200, layout=Shelf())
    tree.render(described("abc"))
    tree.update(0)
    leaving = tree.find("b")
    tree.render(described("ac"))
    for time in (0, 0.5):
        tree.update(time)
        assert leaving.leaving and leaving.bounds == (40, 0, 40, 10) and leaving.own.get("opacity", 1) == 1 - time
        assert [tree.bounds(key)[0] for key in "ac"] == [0, 40] and len(tree) == 4
    tree.update(1)
    assert len(tree) == 3 and leaving.parent is None
    fresh = Tree(200, 200, layout=Shelf())
    fresh.render(described("ac"))
    assert painted(tree) == painted(fresh)
