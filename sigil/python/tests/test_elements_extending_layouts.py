"""Layouts of a sketch's own: what a tree tells one, what it takes from one, and what it refuses of one."""

import math
import re
from dataclasses import dataclass, field, make_dataclass

import numpy
import pytest

from sigil import Path
from sigil.elements import PAINT, BoxLayout, Element, Kind, Layout, Place, Tree, box, canvas, rule, text

from conftest import boxed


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
    described = [box(key="a", background="#ff0000"), box(key="b", background="#00ff00")]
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
    (Place(math.nan, 0, 5, 5), ValueError), (Place(0, 0, math.inf, 5), ValueError),
    (Place(0, 0, 5, 5, z_index=math.nan), ValueError),
    (Place(0, 0, 5, 5, border=(1, 1)), ValueError), (Place(0, 0, 5, 5, padding=(0, 0, math.nan, 0)), ValueError)])
@pytest.mark.parametrize("answers", [None, lambda root: root.children])
def test_a_place_that_is_not_one_of_finite_numbers_is_refused_naming_the_layout_and_the_element(place, error, answers):
    described = [box(key="a"), box(key="b", background="#00ff00"), box(key="c")]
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
    tree.render([box(key="a", background="#ff0000")])
    tree.paint()
    layout.places["a"] = Place(20, 20, 5, 5)
    tree.render([box(key="a", background="#00ff00")])
    with pytest.raises(RuntimeError):
        tree.bounds("a")
    assert tree.bounds("a") == (20, 20, 5, 5)
    fresh = Tree(60, 60, layout=Placing(layout.places))
    fresh.render([box(key="a", background="#00ff00")])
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
            each.render(box(width=10, height=10, background="#ff0000"))
        assert painted(tree) == painted(fresh)
    # A picture of another tree is drawn like any other.
    tree.render(canvas(lambda graphics: graphics.draw(fresh.paint()), width=10, height=10))
    assert "#ff0000" in painted(tree)


def test_a_layout_told_an_element_was_stated_reads_there_all_it_was_stated_with():
    class Told(Layout):
        """Every element as tall as its type, as wide as it is opaque and as deep as what it shows is long."""

        def stated(self, placed, before):
            placed.handle = Place(0, 0, 100 * placed.own.get("opacity", 1), placed.inherited["font_size"],
                                  z_index=len(placed.shows or ""))

        def arrange(self, root, width, height):
            root.place = Place(0, 0, width, height)
            for child in root.children:
                child.place = child.handle

    tree = Tree(100, 100, layout=Told())
    for size, opacity, words in ((20, 0.5, "a"), ("1.5rem", 0.7, "abc"), (30, 1, "")):
        fresh = Tree(100, 100, layout=Told())
        for each in (tree, fresh):
            each.render(text(words, key="a", font_size=size, opacity=opacity))
            each.lay_out()
        expected = (0, 0, 100 * opacity, 24 if size == "1.5rem" else size)
        assert tree.bounds("a") == fresh.bounds("a") == expected
        assert tree.find("a").place.z_index == fresh.find("a").place.z_index == len(words)
    # So it is of what is on its way, at each time the tree is told, and of what a mounted element is set to.
    tree.render(text("", key="a", font_size=30, opacity=0, transition="1s linear"))
    for time, wide in ((0.0, 100), (0.5, 50), (1.0, 0)):
        tree.update(time)
        assert tree.bounds("a")[2] == wide
    tree.find("a").set(font_size=40)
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
        made = Tree(200, 200, font_family=instrument, font_size=10, line_height=1.0)
        made.render(described(radius))
        return lines(made)

    assert fresh(0) != fresh(20)
    tree = Tree(200, 200, font_family=instrument, font_size=10, line_height=1.0)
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


@dataclass
class Sized:
    """A circle as wide as the last of its sizes; equal to another with equal sizes, and not hashable."""

    sizes: list

    def __call__(self, width, height):
        return Path.circle(width / 2, height / 2, self.sizes[-1])


OUTLINES = {
    "the shape of the corners": ("round", "notch", "square"),
    "a function that is the shape": (4, 20, 8),
    "a function that is the shape outside": (4, 20, 8),
    "a shape given as one object": (4, 20, 8),
}


@pytest.mark.parametrize("which", OUTLINES)
def test_text_runs_round_an_outline_that_is_another_by_any_of_what_makes_it(instrument, which):
    sizes = [0]

    def described(value):
        sizes.append(value)
        stated = {
            "the shape of the corners": dict(shape_outside="border-box", border_radius=20, corner_shape=value),
            "a function that is the shape": dict(shape_outside="border-box", border_shape=Sized(sizes)),
            "a function that is the shape outside": dict(shape_outside=Sized(sizes)),
            "a shape given as one object": dict(layout=BoxLayout.Settings(shape_outside=Sized(sizes))),
        }[which]
        return box(box(float="left", width=40, height=40, **stated), text("aaa " * 30, key="text"))

    def lines(tree, value):
        tree.render(described(value))
        tree.lay_out()
        return [line.left for line in tree.find("text").text.lines]

    def made():
        return Tree(200, 200, font_family=instrument, font_size=10, line_height=1.0)

    kept, found = made(), []
    for value in OUTLINES[which]:
        found.append(lines(kept, value))
        assert found[-1] == lines(made(), value)
    assert len({tuple(each) for each in found}) == 3


def test_a_change_of_paint_beside_an_outline_in_ems_that_text_runs_round_arranges_nothing(instrument):
    tree = Tree(200, 200, font_family=instrument, font_size=10)
    for fill in ("red", "blue", "green"):
        tree.render(box(box(float="left", width=40, height=40, shape_outside="border-box", border_radius="1em",
                            background=fill),
                        text("aaa " * 30)))
        tree.lay_out()
    assert tree.counts.arranged == 1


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
        return [box(key=key, background="#ff0000", transition="1s linear",
                    ending_style=dict(position="absolute", opacity=0))
                for key in keys]

    tree = Tree(200, 200, layout=Shelf())
    tree.render(described("abc"))
    tree.update(0)
    leaving = tree.find("b")
    tree.render(described("ac"))
    for time in (0, 0.5):
        tree.update(time)
        assert leaving.leaving and boxed(leaving) == (40, 0, 40, 10) and leaving.own.get("opacity", 1) == 1 - time
        assert [tree.bounds(key)[0] for key in "ac"] == [0, 40] and len(tree) == 4
    tree.update(1)
    assert len(tree) == 3 and leaving.parent is None
    fresh = Tree(200, 200, layout=Shelf())
    fresh.render(described("ac"))
    assert painted(tree) == painted(fresh)


def test_a_settings_object_states_the_fields_that_are_not_what_they_are_when_unstated_as_keywords_would():
    class Ring(Placing):
        @dataclass(frozen=True)
        class Settings:
            span: float = 40.0
            turn: float = 0.0
            steps: list = field(default_factory=list)
            data: object = None

    class Turned(Kind):
        name = "turned"
        layout = {"turn": 3.0}

    turned = Turned()
    tree = Tree(100, 100, layout=Ring(), stylesheet=[rule(".x", turn=1.0, steps=[1, 2])])
    for stated in (dict(span=10), dict(turn=2.0), dict(steps=[4]), dict(data=numpy.array([1, 2])), dict()):
        for make in (box, lambda **given: Element(turned, **given)):
            for classes in (None, "x"):
                tree.render([make(key="keywords", classes=classes, **stated),
                             make(key="object", classes=classes, layout=Ring.Settings(**stated))])
                keywords, given = (vars(tree.find(key).settings) for key in ("keywords", "object"))
                assert keywords.pop("data") is given.pop("data")
                assert tuple(keywords.pop("steps")) == tuple(given.pop("steps"))
                assert keywords == given
    # A value that is the one unstated is stated over a rule by its keyword, beside the object or without one.
    tree.render([box(key="a", classes="x", turn=0.0), box(key="b", classes="x", turn=0.0, layout=Ring.Settings(span=10)),
                 box(key="c", classes="x", layout=Ring.Settings(turn=0.0))])
    assert [tree.find(key).settings.turn for key in "abc"] == [0.0, 0.0, 1.0]

    # A field with no value of its own is always stated.
    class Marked(Placing):
        @dataclass(frozen=True)
        class Settings:
            mark: str

    tree = Tree(100, 100, layout=Marked(), mark="surface", stylesheet=[rule(".x", mark="rule")])
    tree.render(box(key="a", classes="x", layout=Marked.Settings("object")))
    assert tree.find("a").settings.mark == "object"


def test_a_field_the_settings_work_out_for_themselves_is_no_setting_and_follows_those_it_is_worked_out_from():
    class Ring(Placing):
        @dataclass(frozen=True)
        class Settings:
            turn: float = 0.0
            twice: float = field(init=False)

            def __post_init__(self):
                object.__setattr__(self, "twice", 2 * self.turn)

    tree = Tree(100, 100, layout=Ring(), stylesheet=[rule(".x", turn=4.0)])
    tree.render([box(key="a", turn=3.0), box(key="b", layout=Ring.Settings(turn=3.0)),
                 box(key="c", layout=Ring.Settings(turn=3.0), turn=5.0), box(key="d", layout=Ring.Settings(), classes="x")])
    assert [tree.find(key).settings.twice for key in "abcd"] == [6, 6, 10, 8]
    assert Ring.settings().keys() == {"turn"}
    with pytest.raises(TypeError, match="'twice' is not something a box declares under Ring. Ring takes turn;"):
        tree.render(box(twice=3.0))


def test_a_layout_with_a_setting_every_element_takes_for_itself_is_refused_by_the_tree_naming_both():
    for name in ("rotate", "background", "opacity", "font_size", "color", "key", "paint", "content", "classes",
                 "stylesheet", "layout",
                 "options", "border", "border_left", "border_color", "outline", "transition", "starting_style"):
        class Fan(Placing):
            Settings = make_dataclass("Settings", [(name, object, None), ("span", float, 1.0)], frozen=True)

        with pytest.raises(TypeError, match=f"^Fan names a setting {name}, which every element already declares"):
            Tree(100, 100, layout=Fan())


def test_a_layout_of_a_sketchs_own_may_have_any_setting_that_not_every_element_takes_for_itself():
    class Fan(Placing):
        @dataclass(frozen=True)
        class Settings:
            border_width: object = 0.0
            overflow: str | None = None
            indent: float = 0.0
            fit: str = ""

    tree = Tree(100, 100, layout=Fan())
    tree.render(box(key="a", border_width=2, overflow="hidden", indent=4, fit="tight"))
    assert tree.find("a").settings == Fan.Settings(2, "hidden", 4, "tight")

    # One a kind has for its own is the kind's by keyword, and the layout's in its settings object.
    class Fitted(Kind):
        declares = PAINT | {"fit"}

    tree.render(Element(Fitted(), key="a", fit="cover", layout=Fan.Settings(fit="tight")))
    assert tree.find("a").own["fit"] == "cover" and tree.find("a").settings.fit == "tight"


def test_a_rule_and_a_starting_style_take_the_names_a_kind_declares_that_a_text_is_told_by():
    names = {"text_wrap", "max_lines", "text_overflow", "writing_mode", "paragraph_spacing", "move", "by"}

    class Legend(Kind):
        name = "legend"
        declares = PAINT | names

    legend = Legend()
    for selector in ("legend", ".x", "*", "legend.x, box"):
        tree = Tree(100, 40, stylesheet=[rule(selector, **dict.fromkeys(names, 3))], layout=Taking())
        tree.render(Element(legend, key="a", classes="x", by="rows"))
        assert tree.find("a").own == {**dict.fromkeys(names, 3), "by": "rows"}
    tree = Tree(100, 40)
    away = dict(paragraph_spacing=0, by=None)
    tree.render(Element(legend, key="a", paragraph_spacing=4, by="rows", transition="1s linear", starting_style=away,
                        ending_style=away))
    for time, room in ((0, 0), (0.5, 2), (1, 4)):
        tree.update(time)
        assert tree.find("a").own["paragraph_spacing"] == room


class Taking(Placing):
    """A layout whose elements may state how they are wrapped, so the surface may be told too."""

    Settings = make_dataclass("Settings", [(name, object, None) for name in (
        "text_wrap", "max_lines", "text_overflow", "writing_mode", "paragraph_spacing", "move", "by")],
                              frozen=True)


def test_what_text_is_told_by_its_maker_is_refused_of_a_rule_and_a_starting_style_that_state_it_for_a_text():
    given = r"'max_lines' is given to text\(\.\.\.\) itself, not a declaration"
    # Where the text is named, as it is written.
    for selector in ("text", "text.x", ".y, text"):
        for declared in (dict(max_lines=3), dict(max_lines=None), dict(starting_style=dict(max_lines=3))):
            with pytest.raises(TypeError, match=f"^in the rule '{selector}': {given}"):
                rule(selector, **declared)
    for moment in ("starting_style", "ending_style"):
        with pytest.raises(TypeError, match=f"^'{moment}': {given}"):
            text("a", **{moment: dict(max_lines=3)})
    # Where only the element a rule matches says that it is one, as it is rendered, and by a box as any unknown name.
    for selector in (".x", "*", ".x, legend"):
        tree = Tree(100, 40)
        named = f"^in the rule '{re.escape(selector)}': "
        with pytest.raises(TypeError, match=named + given):
            tree.render(text("a", classes="x", stylesheet=[rule(selector, max_lines=3)]))
        with pytest.raises(TypeError, match=f"{named}'max_lines' is not something a box declares"):
            tree.render(box(classes="x", stylesheet=[rule(selector, max_lines=3)]))
        tree.render(text("a", key="a", classes="x"))
        assert tree.bounds("a") is not None
        with pytest.raises(TypeError, match=named + given):
            tree.find("a").set(stylesheet=[rule(selector, max_lines=3)])
        assert tree.find("a").rules == ()
        # So is what the rule has the text start from and end as, saying which.
        for moment in ("starting_style", "ending_style"):
            described = rule(selector, transition="1s", **{moment: dict(max_lines=3)})
            with pytest.raises(TypeError, match=f"{named}'{moment}': {given}"):
                tree.render(text("a", classes="x", stylesheet=[described]))
            with pytest.raises(TypeError, match=f"{named}'{moment}': 'max_lines' is not something a box declares"):
                tree.render(box(classes="x", stylesheet=[described]))
            # A stronger rule that states the name itself is the one refused, and what it takes back is not.
            with pytest.raises(ValueError, match=f"^in the rule 'box.x': '{moment}': on a box .*'width' .*-2"):
                tree.render(box(classes="x", stylesheet=[rule(".x", **{moment: dict(width=-1)}),
                                                    rule("box.x", **{moment: dict(width=-2)})]))
            tree.render(box(key="a", classes="x", stylesheet=[described, rule("box.x", **{moment: None})]))
            assert tree.bounds("a") is not None


def test_a_kind_of_a_sketchs_own_called_text_starts_from_the_settings_its_layout_takes():
    class Mine(Kind):
        name = "text"

    tree = Tree(100, 40, layout=Taking())
    for moment in (dict(paragraph_spacing=0), dict(max_lines=1)):
        tree.render(Element(Mine(), key="a", paragraph_spacing=4, max_lines=3, transition="1s linear", starting_style=moment))
        (name, starts), = moment.items()
        tree.update(0)
        assert getattr(tree.find("a").settings, name) == starts
        tree.render(None)


def test_a_layout_reads_an_elements_settings_again_only_where_one_of_them_is_another():
    asked = []

    class Reading(Layout):
        Settings = make_dataclass("Settings", [("across", object, 0)], frozen=True)

        def read(self, element, em=16.0, rem=16.0):
            asked.append(element.key)
            return super().read(element, em, rem)

        def arrange(self, root, width, height):
            root.place = Place(0, 0, width, height)
            for child in root.children:
                across = child.settings.across
                child.place = Place(across() if callable(across) else across, 0, 10, 10)

    class Following:
        """A function that cannot be hashed, and answers what it holds."""

        __hash__ = None

        def __init__(self, at):
            self.at = at

        def __eq__(self, other):
            return isinstance(other, Following)

        def __call__(self):
            return self.at

    tree = Tree(100, 100, layout=Reading())
    tree.render(box(key="box", across=5))
    placed = tree.find("box")
    asked.clear()
    placed.set(background="#ff0000")
    placed.set(across=5, opacity=0.5)
    assert (asked, boxed(placed)) == ([], (5, 0, 10, 10))
    placed.set(across=20)
    assert (asked, boxed(placed)) == (["box"], (20, 0, 10, 10))
    placed.set(across=Following(30))
    assert boxed(placed) == (30, 0, 10, 10)
    placed.set(across=Following(40))
    assert boxed(placed) == (40, 0, 10, 10)
