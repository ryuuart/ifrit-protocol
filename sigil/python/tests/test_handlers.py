"""The words a thing is given a handler by: which are taken, what of them is refused, and what assigning one does."""

import typing
from functools import partial

import pytest

from sigil import Graphics, sketch
from sigil.elements import PAINT, Element, Kind, box, canvas, column, grid, image, row, rule, text
from sigil.elements import handlers, keywords
from sigil.elements.handlers import NAMES
from sigil.signals import computed, signal
from sigil.testing import mount
from sigil.world import camera, cuboid, directional_light, group, instances, scene, sphere, torus


def nothing():
    pass


def body(make, **settings):
    """What ``make`` answers in the body of a component, which is then mounted and closed."""
    made = []

    @sketch(size=(100, 100))
    def tried():
        made.append(make())
        return box()

    with mount(tried, **settings):
        pass
    return made[0]


class Meter(Kind):
    name = "meter"
    declares = PAINT | {"level"}


METER = Meter()

PAGE = {
    "box": box, "row": row, "grid": grid, "column": column, "text": lambda **given: text("One", **given),
    "canvas": lambda **given: canvas(lambda pen: None, **given),
    "image": lambda **given: image(Graphics(4, 4), **given),
    "a kind of an author's": lambda **given: Element(METER, level=1, **given), "scene": lambda **given: scene(**given),
}
SPACE = {
    "body": lambda **given: cuboid(1, 1, 1, **given), "a body that follows": lambda **given: sphere(signal(1.0), **given),
    "group": lambda **given: group(**given), "instances": lambda **given: instances(cuboid(1, 1, 1), [(0, 0, 0)], **given),
}


@pytest.mark.parametrize("name", sorted(NAMES))
@pytest.mark.parametrize("make", [*PAGE.values(), *SPACE.values()], ids=[*PAGE, *SPACE])
def test_every_thing_takes_every_word_with_its_call_and_later_and_gives_it_back(make, name):
    def tried():
        thing = make(**{name: nothing})
        given = getattr(thing, name)
        setattr(thing, name, print)
        assigned = getattr(thing, name)
        setattr(thing, name, None)
        return given, assigned, getattr(thing, name), [getattr(thing, other) for other in NAMES - {name}]

    assert body(tried) == (nothing, print, None, [None] * (len(NAMES) - 1))


def test_what_makes_an_element_says_the_handlers_among_its_keywords():
    for gathers in (keywords.BoxKeywords, keywords.TextKeywords, keywords.ImageKeywords):
        assert NAMES <= typing.get_type_hints(gathers).keys()
    for make in (cuboid, sphere, group, instances):
        assert make.__annotations__["said"] == "Unpack[ThingKeywords]"


@pytest.mark.parametrize("make", [box, SPACE["body"]], ids=["box", "body"])
@pytest.mark.parametrize("wrong", ["onClick", "on_clicked", "onclick"])
def test_a_word_written_as_others_write_it_is_named(make, wrong):
    def tried():
        with pytest.raises(TypeError, match=f"(takes no '{wrong}'|'{wrong}' is not something a box declares): did you mean 'on_click'"):
            make(**{wrong: nothing})
        with pytest.raises(AttributeError, match=f"no '{wrong}': did you mean 'on_click'"):
            setattr(make(), wrong, nothing)

    body(tried)


@pytest.mark.parametrize("wrong, word", [
    ("onPointerDown", "on_pointer_down"), ("on_pointer_over", "on_pointer_enter"), ("on_mouse_leave", "on_pointer_leave"),
    ("onDblClick", "on_double_click"), ("on_keydown", "on_key_down"), ("on_wheeled", "on_wheel"),
])
def test_the_words_of_the_web_are_named_for_what_they_are_here(wrong, word):
    assert handlers.meant(wrong) == word


@pytest.mark.parametrize("wrong, says", [
    ("on_context_menu", r"on_pointer_down, whose handler asks for event\.button == 2"), ("onContextMenu", "on_pointer_down"),
    ("on_pointer_missed", r"on_click of what holds the thing, .* event\.target"), ("on_drag", r"event\.set_pointer_capture\(\)"),
    ("on_lost_pointer_capture", "on_pointer_up is told then"), ("on_focus", "on_key_down hears every key"),
])
def test_a_word_that_has_no_other_here_is_refused_with_the_way_to_hear_of_that(wrong, says):
    def tried():
        for make in (box, SPACE["body"]):
            with pytest.raises(TypeError, match=rf"(takes no '{wrong}'|'{wrong}' is not something a box declares): .*{says}"):
                make(**{wrong: nothing})
            with pytest.raises(AttributeError, match=rf"no '{wrong}': .*{says}"):
                setattr(make(), wrong, nothing)

    body(tried)


def test_a_word_that_is_like_no_handler_is_left_to_what_reads_it():
    assert handlers.meant("only") is None and handlers.meant("opacity") is None and handlers.meant("on_click") is None


@pytest.mark.parametrize("follows", [lambda: signal(0), lambda: computed(lambda: 0)], ids=["signal", "computed"])
@pytest.mark.parametrize("make", [box, SPACE["body"]], ids=["box", "body"])
def test_a_signal_given_as_a_handler_is_refused_with_what_to_write(make, follows):
    def tried():
        with pytest.raises(TypeError, match=r"'on_click' of .* is a value: give what is to be done with it, as in on_click=lambda"):
            make(on_click=follows())
        with pytest.raises(TypeError, match="'on_wheel' of .* is a value"):
            make().on_wheel = follows()

    body(tried)


def test_what_is_called_already_and_what_asks_for_more_are_refused_where_they_are_written():
    def tried():
        with pytest.raises(TypeError, match="give it without calling it, as in on_click=grow"):
            box(on_click=3)
        with pytest.raises(TypeError, match="asks for more: give what is missing"):
            box(on_click=lambda event, row: None)

    body(tried)


async def later(event=None):
    pass


def by_and_by():
    yield


async def both():
    yield


class Waits:
    async def __call__(self, event):
        pass


@pytest.mark.parametrize("function", [later, by_and_by, both, partial(later, None), Waits()], ids=["async", "yield", "both", "partial", "object"])
def test_a_function_that_nothing_would_wait_for_is_refused_where_it_is_given(function):
    def tried():
        with pytest.raises(TypeError, match="'on_click' of .* never run: write a plain def"):
            box(on_click=function)
        with pytest.raises(TypeError, match="'on_click' of .* never run"):
            cuboid(1, 1, 1).on_click = function

    body(tried)


@pytest.mark.parametrize("function", [later, by_and_by, both])
def test_a_handler_that_calls_one_and_answers_it_is_told_so_as_it_is_called(function):
    with mount(lambda: box(on_click=lambda: function()), size=(100, 100)) as page:
        page.click(50, 50)
        with pytest.raises(TypeError, match=rf"what {function.__name__}\(\) made, .* never run"):
            page.advance()
        assert page.warnings == []


def test_a_kind_that_declares_such_a_word_itself_is_refused():
    with pytest.raises(TypeError, match="Dial declares 'on_click', which every thing is given a handler by"):
        class Dial(Kind):
            declares = PAINT | {"on_click"}


def test_a_handler_is_refused_of_what_is_a_value_and_of_a_rule():
    for make in (box, cuboid):
        given = (1, 1, 1) if make is cuboid else ()
        with pytest.raises(TypeError, match=r"write the sketch as a function under @sketch"):
            make(*given, on_click=nothing)
        assert make(*given, on_click=None) is not None
    with pytest.raises(TypeError, match="'on_click' is given to an element itself"):
        rule(".card", on_click=nothing)
    with pytest.raises(TypeError, match="'on_click' is given to an element where it is described"):
        box().replace(on_click=nothing)


def test_a_light_and_a_camera_which_no_pointer_meets_take_none():
    def tried():
        for thing in (directional_light(), camera()):
            with pytest.raises(AttributeError, match="takes no 'on_click'"):
                thing.on_click = nothing

    body(tried)


def test_a_body_that_instances_draws_takes_its_handlers_there():
    def tried():
        with pytest.raises(ValueError, match=r"give it to instances\(...\)"):
            instances(cuboid(1, 1, 1, on_click=nothing), [(0, 0, 0)])

    body(tried)


@pytest.mark.parametrize("make, wrong, meant", [
    (lambda **said: cuboid(1, 1, 1, **said), "positon", "position"),
    (lambda **said: sphere(1, **said), "scal", "scale"),
    (lambda **said: torus(1, 0.2, **said), "visble", "visible"),
    (sphere, "raduis", "radius"),
    (group, "rotatoin", "rotation"),
    (group, "pointer_event", "pointer_events"),
    (lambda **said: instances(sphere(1), [(0, 0, 0)], **said), "colr", "color"),
], ids=lambda given: given if isinstance(given, str) else "")
def test_a_word_misspelt_in_the_call_of_a_body_is_refused_with_the_one_that_was_meant(make, wrong, meant):
    def refused():
        with pytest.raises(TypeError, match=rf"\(\) got an unexpected keyword argument '{wrong}'\. Did you mean '{meant}'\?$"):
            make(**{wrong: 1})

    refused()
    body(refused)


def test_a_shape_goes_on_refusing_a_word_that_is_none_of_its_own():
    with pytest.raises(TypeError, match=r"sphere\(\) got an unexpected keyword argument 'said'$"):
        sphere(1, said=3)
    with pytest.raises(TypeError, match=r"cuboid\(\) got an unexpected keyword argument 'wide'"):
        cuboid(1, 1, 1, wide=3)
    with pytest.raises(TypeError, match=r"group\(\) got an unexpected keyword argument 'wide'"):
        group(wide=3)
