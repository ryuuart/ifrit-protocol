"""Which things hear of a press, a move, the wheel and a key, in what order, and what one that raises or leaves does to the rest."""

import re

import pytest
from conftest import SKETCHES

import sigil
from sigil import effect, on_cleanup, sketch, use_bounds, use_frame, use_time
from sigil.elements import box, canvas, measuring, rule, selector, text
from sigil.events import KeyboardEvent, PointerEvent, WheelEvent
from sigil.signals import computed, each, signal, when
from sigil.testing import mount
from sigil.world import camera, cuboid, group, instances, material, scene

WORDS = ("on_click", "on_pointer_down", "on_pointer_up")
COMES = ("on_pointer_enter", "on_pointer_leave")


class Heard(list):
    """What was heard, in order, as ``"name word"``."""

    def by(self, name, *words, stops=()):
        """The handlers of a thing called ``name``, which note each of ``words``, and end those of ``stops``."""
        def note(word):
            def hear(event):
                self.append(f"{name} {event.type}")
                if word in stops:
                    event.stop_propagation()
            return hear
        return {word: note(word) for word in words}

    def taken(self):
        heard = [*self]
        self.clear()
        return heard


@pytest.fixture
def heard():
    return Heard()


def place(left, top, width, height, *children, **more):
    return box(*children, position="absolute", left=left, top=top, width=width, height=height, **more)


def showing(*things, **settings):
    """A page of these things, made in the body: each is called there."""
    return mount(lambda: box(*[thing() for thing in things], width=400, height=200), size=(400, 200), **settings)


# -- delivery -------------------------------------------------------------------------


def test_a_press_a_release_and_one_frame_are_down_up_and_click_once_each_in_order(heard):
    with showing(lambda: place(0, 0, 50, 50, **heard.by("a", *WORDS))) as page:
        page.pointer(20, 20, True)
        page.pointer(20, 20, False)
        assert heard == []
        page.advance()
        assert heard.taken() == ["a pointer_down", "a pointer_up", "a click"]
        page.advance(3)
        assert heard == []


def test_two_clicks_between_two_frames_are_two(heard):
    with showing(lambda: place(0, 0, 50, 50, **heard.by("a", "on_click"))) as page:
        page.click(20, 20)
        page.click(20, 20)
        page.advance()
        assert heard == ["a click", "a click"]


def test_several_moves_are_one_and_none_is_joined_across_a_press():
    seen = []
    def hear(event):
        seen.append((event.type, event.x, event.movement_x, event.pressed))

    with showing(lambda: place(0, 0, 100, 100, on_pointer_move=hear, on_pointer_down=hear)) as page:
        page.pointer(10, 10)
        page.advance()
        seen.clear()
        for x in (20, 30, 40):
            page.pointer(x, 10)
        page.pointer(40, 10, True)
        page.pointer(50, 10)
        page.pointer(60, 10)
        page.advance()
        assert seen == [("pointer_move", 40, 30, False), ("pointer_down", 40, 0, True), ("pointer_move", 60, 20, True)]


def test_a_button_that_is_said_to_be_held_again_went_down_once(heard):
    with showing(lambda: place(0, 0, 50, 50, **heard.by("a", *WORDS))) as page:
        for x in (10, 11, 12):
            page.pointer(x, 10, True)
        page.advance()
        assert heard == ["a pointer_down"]


def test_a_handler_is_called_with_the_event_or_with_nothing_as_it_asks():
    given = []

    def rows():
        return [place(at * 50, 0, 50, 50, on_click=lambda at=at: given.append(at)) for at in range(2)]

    with mount(lambda: box(*rows(), place(100, 0, 50, 50, on_click=given.append),
                           place(150, 0, 50, 50, on_click=lambda: given.append("nothing")),
                           width=400, height=200), size=(400, 200)) as page:
        for x in (25, 75, 125, 175):
            page.click(x, 25)
        page.advance()
        assert given[:2] == [0, 1] and given[3] == "nothing"
        assert isinstance(given[2], PointerEvent) and (given[2].x, given[2].y) == (125, 25)


def test_a_handler_runs_before_the_functions_of_the_frame_and_its_write_is_in_that_picture():
    order = []

    def counter():
        count = signal(0)

        @use_frame
        def look(frame):
            order.append(count())

        return box(text(count, " clicks"), width=100, height=50, on_click=lambda: count.set(count() + 1))

    with mount(counter, size=(400, 200)) as page:
        page.click(20, 20)
        assert page.advance() == 1
        assert order == [0, 1] and page.find("1 clicks")


def test_of_two_presses_in_a_frame_whose_first_handler_raises_the_second_is_heard(heard):
    def fail():
        raise ValueError("no such piece")

    with showing(lambda: place(0, 0, 50, 50, key="first", on_pointer_down=fail, **heard.by("first", "on_click")),
                 lambda: place(60, 0, 50, 50, **heard.by("second", "on_pointer_down"))) as page:
        page.click(20, 20)
        page.click(80, 20)
        with pytest.raises(ValueError, match="no such piece") as raised:
            page.advance()
        assert heard.taken() == ["first click", "second pointer_down"]
        note, = raised.value.__notes__
        assert "on_pointer_down" in note and repr(page.find(key="first")) in note
        page.advance(2)
        assert heard == []


def test_several_handlers_that_raise_are_all_told():
    def fail(name):
        raise ValueError(name)

    with showing(lambda: place(0, 0, 50, 50, place(0, 0, 50, 50, on_click=lambda: fail("inner")),
                               on_click=lambda: fail("outer"))) as page:
        page.click(20, 20)
        with pytest.raises(ValueError, match="^inner") as raised:
            page.advance()
        own, other = raised.value.__notes__
        assert "raised by the on_click of" in own and other.startswith("and ValueError: outer\nraised here:\n  File ")


def test_a_handler_that_raises_at_every_move_keeps_no_frame_from_going_on():
    called = []

    def failing():
        moves = signal(0)

        @use_frame
        def look(frame):
            called.append(moves())

        def fail():
            moves.set(moves() + 1)
            raise ValueError("no such piece")

        return place(0, 0, 90, 90, text(moves), on_pointer_move=fail)

    with showing(failing) as page:
        called.clear()
        for x in range(1, 11):
            page.pointer(x, 20)
            before = page.image()
            with pytest.raises(ValueError, match="no such piece"):
                page.advance()
            assert page.words() == str(x) and page.image() is not before
        assert called == [*range(1, 11)]
        assert page.advance() == 0


def test_a_frame_in_which_a_handler_and_a_function_of_the_frame_raise_tells_both():
    def failing():
        @use_frame
        def look(frame):
            if frame.pointer.inside:
                raise LookupError("of the frame")

        return place(0, 0, 90, 90, on_pointer_enter=lambda: int("of the handler"))

    with showing(failing) as page:
        page.pointer(20, 20)
        with pytest.raises(ValueError, match="of the handler") as raised:
            page.advance()
        assert raised.value.__notes__[-1].startswith("and LookupError: of the frame\n")


def test_a_thing_made_in_a_handler_is_refused_with_where_it_is_made():
    with showing(lambda: place(0, 0, 50, 50, on_click=lambda: box())) as page:
        page.click(20, 20)
        with pytest.raises(RuntimeError, match=r"when\(condition, component\)"):
            page.advance()


def test_a_handler_assigned_after_a_press_is_the_one_that_is_called(heard):
    with showing(lambda: place(0, 0, 50, 50, key="a", **heard.by("a", "on_click"))) as page:
        thing = page.find(key="a")
        page.click(thing)
        thing.on_click = lambda: heard.append("another")
        page.advance()
        assert heard.taken() == ["another"]
        thing.on_click = None
        page.click(thing)
        page.advance()
        assert heard == []


def test_another_function_assigned_among_a_hundred_things_states_and_paints_nothing(heard):
    def many():
        return [place(at % 20 * 20, at // 20 * 20, 20, 20, key=at, **heard.by(at, "on_click")) for at in range(100)]

    with mount(lambda: box(*many(), width=400, height=200), size=(400, 200)) as page:
        page.advance()
        before = page.counts
        page.find(key=42).on_click = lambda: heard.append("another")
        assert page.advance() == 0
        assert page.counts == before
        page.click(page.find(key=42))
        page.advance()
        assert heard == ["another"]


def test_a_frame_with_no_event_asks_nothing_of_the_measuring(heard, monkeypatch):
    asked = []
    from_point = measuring.from_point
    monkeypatch.setattr(measuring, "from_point", lambda *given: asked.append(given) or from_point(*given))

    def page_of_two():
        turning = place(0, 0, 50, 50, **heard.by("a", "on_click", *COMES))

        @use_frame
        def turn(frame):
            turning.rotate = frame.time

        return box(turning, width=400, height=200)

    with mount(page_of_two, size=(400, 200)) as page:
        assert page.advance(5) == 5
        assert asked == []
        page.pointer(20, 20)
        page.advance()
        assert asked and heard.taken() == ["a pointer_enter"]

    asked.clear()
    with showing(lambda: place(0, 0, 50, 50, **heard.by("a", "on_click", *COMES))) as page:
        page.pointer(20, 20)
        page.advance(2)
        asked.clear()
        assert page.advance(5) == 0 and asked == []


def test_a_sketch_that_hears_of_no_coming_asks_for_none_whatever_another_did(heard, monkeypatch):
    asked = []
    from_point = measuring.from_point
    with showing(lambda: place(0, 0, 50, 50, **heard.by("a", *COMES))) as page:
        page.advance()
    # A rule for a state that any stylesheet named is asked for, wherever that was.
    monkeypatch.setattr(selector, "_named", set())
    monkeypatch.setattr(measuring, "from_point", lambda *given: asked.append(given) or from_point(*given))

    def turning():
        thing = place(0, 0, 50, 50, **heard.by("b", "on_click"))

        @use_frame
        def turn(frame):
            thing.rotate = frame.time

        return thing

    with showing(turning) as page:
        page.pointer(20, 20)
        assert page.advance(5) == 5 and asked == []
        page.click(20, 20)
        page.advance()
        assert heard == ["b click"]


# -- the way of an event --------------------------------------------------------------


def nested(heard, *words, stops=(), **more):
    return place(0, 0, 90, 90, place(10, 10, 70, 70, place(10, 10, 50, 50, key="inner", **heard.by("inner", *words)),
                                     **heard.by("middle", *words, stops=stops), **more), **heard.by("outer", *words))


def test_three_nested_boxes_hear_from_the_inner_to_the_outer_with_one_target():
    seen = []
    def hear(event):
        seen.append((event.current_target.key, event.target.key))

    with showing(lambda: place(0, 0, 90, 90, place(10, 10, 70, 70, place(10, 10, 50, 50, key="inner", on_click=hear),
                                                   key="middle", on_click=hear), key="outer", on_click=hear)) as page:
        page.click(30, 30)
        page.advance()
        assert seen == [("inner", "inner"), ("middle", "inner"), ("outer", "inner")]


def test_an_event_stopped_in_the_middle_is_not_heard_by_the_outer_one(heard):
    with showing(lambda: nested(heard, "on_click", stops=("on_click",))) as page:
        page.click(30, 30)
        page.advance()
        assert heard == ["inner click", "middle click"]


def test_what_lies_behind_hears_after_what_is_in_front_and_not_where_that_ends_the_event(heard):
    for stops, after in (((), ["front click", "behind click"]), (("on_click",), ["front click"])):
        with showing(lambda: place(0, 0, 50, 50, **heard.by("behind", "on_click")),
                     lambda: place(0, 0, 50, 50, **heard.by("front", "on_click", stops=stops))) as page:
            page.click(20, 20)
            page.advance()
            assert heard.taken() == after


def test_a_holder_hears_once_for_each_thing_under_the_pointer_that_it_holds(heard):
    with showing(lambda: place(0, 0, 90, 90, place(0, 0, 50, 50, **heard.by("one", "on_click")), place(0, 0, 50, 50),
                               **heard.by("holder", "on_click"))) as page:
        page.click(20, 20)
        page.advance()
        assert heard.taken() == ["holder click", "one click", "holder click"]
        page.click(70, 70)
        page.advance()
        assert heard == ["holder click"]


def test_a_press_on_one_and_a_release_on_another_is_a_click_of_what_holds_both_alone(heard):
    with showing(lambda: place(0, 0, 200, 50, place(0, 0, 50, 50, **heard.by("one", "on_click")),
                               place(60, 0, 50, 50, **heard.by("other", "on_click")), **heard.by("group", "on_click"))) as page:
        page.pointer(20, 20, True)
        page.advance()
        page.pointer(80, 20, False)
        page.advance()
        assert heard == ["group click"]


def test_the_second_button_is_heard_as_a_press_and_clicks_nothing(heard):
    buttons = []
    with showing(lambda: place(0, 0, 50, 50, on_pointer_down=lambda event: buttons.append(event.button),
                               **heard.by("a", "on_click"))) as page:
        page.click(20, 20, button=2)
        page.advance()
        assert buttons == [2] and heard == []


def test_a_double_click_is_two_soon_after_each_other_at_one_place(heard):
    with showing(lambda: place(0, 0, 90, 90, **heard.by("a", "on_click", "on_double_click"))) as page:
        page.click(20, 20)
        page.advance()
        page.click(21, 20)
        page.advance()
        assert heard.taken() == ["a click", "a click", "a double_click"]
        page.click(20, 20)
        page.advance(seconds=1)
        page.click(20, 20)
        page.advance()
        assert heard.taken() == ["a click", "a click"]
        page.advance(seconds=1)
        page.click(20, 20)
        page.click(60, 20)
        page.advance()
        assert heard == ["a click", "a click"]


def test_the_wheel_is_heard_where_the_pointer_is():
    seen = []
    with showing(lambda: place(0, 0, 50, 50, on_wheel=seen.append), lambda: place(60, 0, 50, 50, on_wheel=seen.append)) as page:
        page.pointer(20, 20)
        page.wheel(delta_y=12)
        page.wheel(3, -4)
        page.advance()
        assert [type(event) for event in seen] == [WheelEvent] * 2
        assert [(event.delta_x, event.delta_y, event.x) for event in seen] == [(0, 12, 20), (3, -4, 20)]


def test_every_thing_that_listens_hears_every_key_that_goes_down_once():
    seen = []
    hears = {"on_key_down": seen.append, "on_key_up": seen.append}
    with showing(lambda: place(0, 0, 50, 50, key="a", **hears), lambda: place(60, 0, 50, 50, key="b", **hears)) as page:
        page.key("Shift")
        page.key("x")
        page.key("x")
        page.key("x", False)
        page.advance()
        assert all(isinstance(event, KeyboardEvent) for event in seen)
        assert [(event.type, event.key, event.current_target.key, event.shift_key) for event in seen] == [
            (word, key, thing, True) for word, key in (("key_down", "Shift"), ("key_down", "x"), ("key_up", "x"))
            for thing in "ab"]


# -- coming and leaving ----------------------------------------------------------------


def test_what_is_come_over_hears_once_while_the_pointer_stays_and_once_when_it_leaves(heard):
    with showing(lambda: nested(heard, *COMES)) as page:
        for x in (30, 31, 32):
            page.pointer(x, 30)
            page.advance()
        assert heard.taken() == ["inner pointer_enter", "middle pointer_enter", "outer pointer_enter"]
        page.pointer(75, 75)
        page.advance()
        assert heard.taken() == ["inner pointer_leave"]
        page.pointer(75, 75, inside=False)
        page.advance()
        assert heard == ["middle pointer_leave", "outer pointer_leave"]


def test_leaving_is_told_before_coming_and_before_the_move_so_a_chosen_row_is_never_left_empty(heard):
    chosen = signal(None)

    def row(name, left):
        return place(left, 0, 50, 50, on_pointer_enter=lambda: chosen.set(name), on_pointer_leave=lambda: chosen.set(None),
                     on_pointer_move=lambda: heard.append(f"{name} {chosen()}"))

    with showing(lambda: row("a", 0), lambda: row("b", 50)) as page:
        for x, name in ((20, "a"), (70, "b"), (20, "a"), (200, None)):
            page.pointer(x, 20)
            page.advance()
            assert chosen() == name
        assert heard == ["a a", "b b", "a a"]


def test_one_that_ends_its_coming_is_the_last_that_is_come_over_and_its_leaving_ends_nothing(heard):
    with showing(lambda: nested(heard, *COMES, "on_pointer_move", stops=COMES)) as page:
        for x in (30, 31):
            page.pointer(x, 30)
            page.advance()
        assert heard.taken() == ["inner pointer_enter", "middle pointer_enter", "inner pointer_move", "middle pointer_move",
                                 "inner pointer_move", "middle pointer_move"]
        # Beside both, the outer one is all there is.
        page.pointer(85, 85)
        page.advance()
        assert heard == ["inner pointer_leave", "middle pointer_leave", "outer pointer_enter", "outer pointer_move"]


def test_of_two_cubes_in_a_line_of_sight_the_near_one_alone_is_pink_where_it_ends_its_coming(heard):
    def cube(name, x, z, stops=()):
        pink = signal(False)

        def come(event):
            if stops:
                event.stop_propagation()
            pink.set(True)

        return cuboid(1, 1, 1, position=(x, 0, z), key=name, material=material(computed(lambda: "pink" if pink() else "orange")),
                      on_pointer_enter=come, on_pointer_leave=lambda: pink.set(False))

    def pinks(page):
        return [each.key for each in page.find_all(selector="cuboid") if each.material.color() == "pink"]

    for stops, both in (((), ["far", "near"]), (("on_pointer_enter",), ["near"])):
        with showing(lambda: space(cube("far", 0, -3), cube("near", 0, 0, stops))) as page:
            page.pointer(100, 100)
            page.advance()
            assert pinks(page) == both
            page.find(key="near").position.x = 3
            page.advance(2)
            assert pinks(page) == ["far"]
            # It comes before the other again, which is left then.
            page.find(key="near").position.x = 0
            page.advance(2)
            assert pinks(page) == both


def test_what_is_hidden_is_left_before_the_handler_that_hides_it_goes_on():
    chosen = signal(None)

    def row(name, left):
        def come(event):
            event.stop_propagation()
            chosen.set(name)

        return place(left, 0, 60, 50, key=name, on_pointer_enter=come, on_pointer_leave=lambda: chosen.set(None))

    with showing(lambda: row("behind", 0), lambda: row("front", 40)) as page:
        for x, name in ((20, "behind"), (50, "front"), (20, "behind"), (50, "front"), (200, None)):
            page.pointer(x, 20)
            page.advance()
            assert chosen() == name


def test_a_button_behind_a_dialog_that_ends_what_it_hears_looks_as_if_nothing_were_over_it(heard):
    words = (*COMES, *WORDS)
    with mount(lambda: box(place(0, 0, 50, 50, key="button", classes="cap", **heard.by("button", *words)),
                           place(0, 0, 90, 90, place(10, 10, 20, 20, key="inner", classes="cap"), key="dialog", classes="cap",
                                 **heard.by("dialog", *words, stops=words)),
                           width=400, height=200, stylesheet=SHEET), size=(400, 200)) as page:
        page.pointer(20, 20)
        page.advance()
        assert looks(page, "button", "dialog", "inner") == ["#101010", "#e4002b", "#e4002b"]
        page.pointer(20, 20, True)
        page.advance()
        assert looks(page, "button", "dialog", "inner") == ["#101010", "#ffffff", "#ffffff"]
        assert heard == ["dialog pointer_enter", "dialog pointer_down"]


def test_active_holds_for_exactly_the_things_a_press_came_to(heard):
    with mount(lambda: box(place(0, 0, 90, 90, place(0, 0, 50, 50, key="button", classes="cap",
                                                     on_pointer_down=lambda event: event.stop_propagation()),
                                 key="card", classes="cap", **heard.by("card", *WORDS)),
                           width=400, height=200, stylesheet=SHEET), size=(400, 200)) as page:
        page.pointer(20, 20, True)
        page.advance()
        assert heard == [] and looks(page, "button", "card") == ["#ffffff", "#e4002b"]
        page.pointer(20, 20, False)
        page.advance()
        assert heard == ["card pointer_up", "card click"] and looks(page, "button", "card") == ["#e4002b"] * 2


def test_a_thing_moved_under_a_resting_pointer_hears_one_coming(heard):
    def moving():
        thing = place(100, 0, 50, 50, **heard.by("a", *COMES))

        @use_frame
        def move(frame):
            thing.translate_x = -100 if 0.1 < frame.time < 0.5 else 0

        return thing

    with showing(moving) as page:
        page.pointer(20, 20)
        page.advance()
        assert heard == []
        page.advance(seconds=0.3)
        assert heard == ["a pointer_enter"]
        page.advance(seconds=0.5)
        assert heard == ["a pointer_enter", "a pointer_leave"]


def test_a_press_that_comes_with_no_move_finds_the_pointer_over_the_thing_first(heard):
    with showing(lambda: place(0, 0, 50, 50, **heard.by("a", "on_pointer_enter", *WORDS))) as page:
        page.pointer(20, 20, True)
        page.advance()
        assert heard == ["a pointer_enter", "a pointer_down"]


# -- what goes ------------------------------------------------------------------------


def test_a_handler_that_removes_its_own_thing_leaves_nothing_pressed_or_kept(heard):
    shows = signal(True)

    def take(event):
        event.set_pointer_capture()
        shows.set(False)

    with showing(lambda: place(0, 0, 90, 90, when(shows, lambda: place(0, 0, 50, 50, on_pointer_down=take,
                                                                       **heard.by("gone", "on_pointer_up", "on_pointer_leave",
                                                                                  "on_click"))),
                               **heard.by("holder", *WORDS))) as page:
        page.pointer(20, 20, True)
        page.advance()
        assert heard.taken() == ["holder pointer_down"]
        page.pointer(20, 20, False)
        page.advance()
        assert heard == ["holder pointer_up", "holder click"]


def test_what_is_there_once_a_row_is_gone_hears_the_next_move_and_the_gone_one_nothing(heard):
    items = signal(["a", "b"])

    def row(name):
        return box(width=50, height=50, **heard.by(name, "on_pointer_move", *COMES))

    with showing(lambda: box(each(items, row))) as page:
        page.pointer(20, 20)
        page.advance()
        assert heard.taken() == ["a pointer_enter", "a pointer_move"]
        items.set(["b"])
        page.advance()
        page.pointer(21, 20)
        page.advance()
        assert heard == ["b pointer_enter", "b pointer_move"]


def test_a_row_that_goes_from_under_the_pointer_is_told_nothing_and_clears_what_it_chose_as_it_ends():
    items, chosen, left = signal(["a", "b"]), signal(None), []

    def row(name):
        on_cleanup(lambda: chosen.peek() == name and chosen.set(None))
        return box(width=50, height=50, on_pointer_enter=lambda: chosen.set(name), on_pointer_leave=lambda: left.append(name))

    with showing(lambda: box(each(items, row))) as page:
        page.pointer(20, 20)
        page.advance()
        assert chosen() == "a"
        items.set([])
        page.advance(2)
        assert chosen() is None and left == []


def test_a_second_press_in_a_frame_meets_what_the_first_one_left(heard):
    shows = signal(True)
    with showing(lambda: place(0, 0, 50, 50, **heard.by("below", "on_click")),
                 lambda: when(shows, lambda: place(0, 0, 50, 50, on_click=lambda event: (event.stop_propagation(),
                                                                                         shows.set(False))))) as page:
        page.click(20, 20)
        page.click(20, 20)
        page.advance()
        assert heard == ["below click"]


# -- a scene ------------------------------------------------------------------------------


def space(*things, **more):
    """A scene of 200 by 200 units at the corner of the page, seen from 10 units off, whose bodies are of one unit."""
    return scene(*things, camera((0, 0, 10)), position="absolute", left=0, top=0, width=200,
                 height=200, **more)


def test_two_cubes_in_a_line_of_sight_both_hear_a_click_the_nearest_first_until_it_ends_it(heard):
    for stops, after in (((), ["near click", "far click"]), (("on_click",), ["near click"])):
        with showing(lambda: space(cuboid(1, 1, 1, position=(0, 0, -3), **heard.by("far", "on_click")),
                                   cuboid(1, 1, 1, **heard.by("near", "on_click", stops=stops)))) as page:
            page.click(100, 100)
            page.advance()
            assert heard.taken() == after


def test_a_body_is_heard_by_its_groups_the_scene_and_what_holds_that(heard):
    with showing(lambda: box(space(group(group(cuboid(1, 1, 1, **heard.by("body", "on_click")), **heard.by("inner", "on_click")),
                                         **heard.by("outer", "on_click")), **heard.by("scene", "on_click")),
                             width=300, height=200, **heard.by("page", "on_click"))) as page:
        page.click(100, 100)
        page.advance()
        assert heard.taken() == ["body click", "inner click", "outer click", "scene click", "page click"]
        page.click(5, 5)
        page.advance()
        assert heard == ["scene click", "page click"]


def test_a_group_hears_once_for_each_of_its_bodies_under_the_pointer(heard):
    with showing(lambda: space(group(cuboid(1, 1, 1), cuboid(1, 1, 1, position=(0, 0, -3)), **heard.by("group", "on_click")),
                               **heard.by("scene", "on_click"))) as page:
        page.click(100, 100)
        page.advance()
        assert heard == ["group click", "scene click"] * 2


def test_a_press_on_one_body_and_a_release_on_another_is_a_click_of_their_group_alone(heard):
    with showing(lambda: space(group(cuboid(1, 1, 1, position=(-2, 0, 0), key="left", **heard.by("left", "on_click")),
                                     cuboid(1, 1, 1, position=(2, 0, 0), key="right", **heard.by("right", "on_click")),
                                     **heard.by("group", "on_click")))) as page:
        stage = page.find(selector="scene")
        for key, pressed in (("left", True), ("right", False)):
            x, y, _ = stage.project(page.find(key=key).position)
            page.pointer(x, y, pressed)
        page.advance()
        assert heard == ["group click"]


def test_a_box_over_a_scene_and_one_behind_it_hear_in_the_order_they_are_seen(heard):
    with showing(lambda: place(0, 0, 200, 200, **heard.by("behind", "on_click")),
                 lambda: space(cuboid(1, 1, 1, **heard.by("body", "on_click"))),
                 lambda: place(0, 0, 200, 200, **heard.by("over", "on_click"))) as page:
        page.click(100, 100)
        page.advance()
        assert heard == ["over click", "body click", "behind click"]


def test_the_event_of_a_body_says_where_it_is_met_as_the_question_of_the_scene_does():
    seen = []
    with showing(lambda: space(group(cuboid(1, 1, 1, on_pointer_down=seen.append), on_pointer_down=seen.append)),
                 lambda: place(300, 0, 50, 50, on_pointer_down=seen.append)) as page:
        met, = page.find(selector="scene").raycast(95, 90)
        page.click(95, 90)
        page.click(320, 20)
        page.advance()
        for event in seen[:2]:
            assert (event.x, event.y, event.target) == (95, 90, met.body)
            assert (event.point, event.normal, event.distance, event.instance) == met[1:2] + met[2:3] + met[:1] + met[4:5]
        assert [event.current_target is met.body for event in seen] == [True, False, False]
        assert (seen[2].point, seen[2].normal, seen[2].distance, seen[2].instance) == (None,) * 4


def test_each_place_of_many_of_one_body_is_come_over_and_left_by_itself():
    seen = []
    def hear(event):
        seen.append((event.type, event.instance))

    with showing(lambda: space(instances(cuboid(1, 1, 1), [(-2, 0, 0), (2, 0, 0)], on_pointer_enter=hear, on_pointer_leave=hear,
                                         on_click=hear))) as page:
        stage = page.find(selector="scene")
        for place_of in ((-2, 0, 0), (2, 0, 0)):
            x, y, _ = stage.project(place_of)
            page.pointer(x, y)
            page.advance()
        page.click(x, y)
        page.advance()
        assert seen == [("pointer_enter", 0), ("pointer_leave", 0), ("pointer_enter", 1), ("click", 1)]


@pytest.mark.parametrize("keeps", [False, True])
def test_a_press_on_one_place_of_many_and_a_release_on_another_is_a_click_of_neither(heard, keeps):
    clicked = []

    def press(event):
        if keeps:
            event.set_pointer_capture()

    with showing(lambda: space(group(instances(cuboid(1, 1, 1), [(-2, 0, 0), (2, 0, 0), (2, 0, -3)], on_pointer_down=press,
                                               on_click=lambda event: clicked.append(event.instance)),
                                     **heard.by("group", "on_click")))) as page:
        stage = page.find(selector="scene")
        left, right = (stage.project((x, 0, 0)) for x in (-2, 2))
        page.pointer(left.x, left.y, True)
        page.advance()
        page.pointer(right.x, right.y, False)
        page.advance()
        assert clicked == [] and heard.taken() == ["group click"]
        page.click(right.x, right.y)
        page.advance()
        assert clicked[0] == 1 and heard


def test_a_body_moved_under_a_resting_pointer_hears_one_coming(heard):
    def moving():
        body = cuboid(1, 1, 1, position=(4, 0, 0), **heard.by("body", *COMES))

        @use_frame
        def move(frame):
            body.position.x = 0 if 0.1 < frame.time < 0.5 else 4

        return space(body)

    with showing(moving) as page:
        page.pointer(100, 100)
        page.advance()
        assert heard == []
        page.advance(seconds=0.3)
        assert heard == ["body pointer_enter"]
        page.advance(seconds=0.5)
        assert heard == ["body pointer_enter", "body pointer_leave"]


def test_every_body_that_listens_hears_every_key(heard):
    with showing(lambda: space(group(cuboid(1, 1, 1, **heard.by("body", "on_key_down")), **heard.by("group", "on_key_down")),
                               **heard.by("scene", "on_key_down"))) as page:
        page.key("a")
        page.advance()
        assert heard == ["scene key_down", "group key_down", "body key_down"]


def test_a_body_that_a_handler_takes_away_hears_no_more(heard):
    shows = signal(True)
    with showing(lambda: space(when(shows, lambda: cuboid(1, 1, 1, on_pointer_down=lambda: shows.set(False),
                                                          **heard.by("body", "on_pointer_up", "on_pointer_leave", "on_click"))),
                               **heard.by("scene", "on_click"))) as page:
        page.click(100, 100)
        page.advance()
        assert heard == ["scene click"]


def test_a_click_on_a_body_goes_to_its_middle_and_one_that_is_not_seen_there_is_refused(heard):
    with showing(lambda: space(cuboid(1, 1, 1, position=(2, 1, 0), key="seen", **heard.by("seen", "on_click")),
                               cuboid(1, 1, 1, position=(40, 0, 0), key="beside"))) as page:
        page.click(page.find(key="seen"))
        page.advance()
        assert heard == ["seen click"]
        with pytest.raises(LookupError, match="is not where the pointer meets it"):
            page.click(page.find(key="beside"))


# -- a sketch that is a class ------------------------------------------------------------


def test_a_sketch_that_is_a_class_goes_on_asking_its_tree_and_its_pointer():
    found = []

    @sketch(size=(100, 100))
    class Asks:
        def update(self):
            if self.context.pointer.just_pressed:
                found.append(self.context.tree.hit_test(self.context.pointer.x, self.context.pointer.y).key)

        def draw(self):
            return box(box(key="cap", width=50, height=50))

    with mount(Asks) as page:
        page.wheel(0, 3)
        page.click(20, 20)
        page.click(20, 20, button=2)
        page.advance()
        assert found == ["cap"]


# -- what a test clicks -------------------------------------------------------------------


def test_a_click_on_a_thing_that_is_not_met_in_its_middle_is_refused(heard):
    with showing(lambda: place(0, 0, 50, 50, place(100, 0, 50, 50, key="cut"), overflow="hidden"),
                 lambda: place(200, 0, 50, 50, key="there", **heard.by("there", "on_click"))) as page:
        with pytest.raises(LookupError, match="is not where the pointer meets it: .* is met there"):
            page.click(page.find(key="cut"))
        page.click(page.find(key="there"))
        page.advance()
        assert heard == ["there click"]
        with pytest.raises(TypeError, match="takes a thing that find"):
            page.click("there")
        with pytest.raises(TypeError, match="'button' is 0"):
            page.click(1, 1, button="left")


def test_a_row_a_handler_brings_is_pressed_in_the_same_frame_and_begins_before_the_picture(heard):
    shows = signal(False)

    def dialog():
        @use_frame
        def begin(frame):
            heard.append(f"frame {frame.delta}")

        return place(0, 0, 50, 50, **heard.by("dialog", "on_click"))

    with showing(lambda: place(0, 0, 90, 90, on_click=lambda: shows.set(True)), lambda: when(shows, dialog)) as page:
        page.click(20, 20)
        page.click(20, 20)
        page.advance()
        assert heard == ["dialog click", "frame 0.0"]


def test_a_thing_on_its_way_out_hears_no_more_and_keeps_nothing(heard):
    shows = signal(True)

    def fades():
        return place(0, 0, 50, 50, transition="opacity 1s", ending_style={"opacity": 0}, key="fades",
                     **heard.by("fades", "on_pointer_move", "on_pointer_leave", "on_click"))

    with showing(lambda: when(shows, fades)) as page:
        page.pointer(20, 20, True)
        page.advance()
        assert heard.taken() == ["fades pointer_move"]
        shows.set(False)
        page.advance(2)
        assert page.leaving()
        page.pointer(22, 20, False)
        page.advance()
        assert heard == []


# -- what looks otherwise, and what is passed over --------------------------------------------


SHEET = [rule(".cap", background="#101010"), rule(".cap:hover", background="#e4002b"), rule(".cap:active", background="#ffffff")]


def looks(page, *keys):
    return [page.find(key=key)._placed.own.get("background") for key in keys]


def test_hover_and_active_hold_in_the_picture_of_the_frame_that_hears_of_it():
    with mount(lambda: box(place(0, 0, 50, 50, key="a", classes="cap"), width=400, height=200, stylesheet=SHEET),
               size=(400, 200), pixel_ratio=1) as page:
        assert looks(page, "a") == ["#101010"]
        for x, held, found in ((20, None, "#e4002b"), (21, True, "#ffffff"), (200, None, "#ffffff"), (200, False, "#101010"),
                               (20, None, "#e4002b")):
            page.pointer(x, 20, held)
            assert page.advance() == (0 if (x, held) == (200, None) else 1)
            assert looks(page, "a") == [found]
        assert page.find(selector=".cap:hover") is page.find(key="a")
        page.pointer(20, 20, inside=False)
        page.advance()
        assert looks(page, "a") == ["#101010"] and page.find_all(selector=".cap:hover") == []


def test_hover_holds_for_exactly_the_things_that_hear_a_coming(heard):
    over = set()

    def listening(name, *held, **where):
        thing = place(*where.pop("at"), *held, key=name, classes="cap", on_pointer_enter=lambda: over.add(name),
                      on_pointer_leave=lambda: over.discard(name), **where)
        return thing

    with mount(lambda: box(listening("behind", at=(0, 0, 120, 120)),
                           listening("holder", listening("held", at=(40, 40, 200, 50)), at=(30, 30, 100, 100), rotate=0.2),
                           listening("passed", listening("met", at=(0, 0, 30, 30), pointer_events="auto"), at=(60, 0, 90, 90),
                                     pointer_events="none"),
                           listening("cut", listening("out", at=(100, 0, 90, 90)), at=(200, 100, 100, 90), overflow="hidden"),
                           width=400, height=200, stylesheet=SHEET), size=(400, 200)) as page:
        seen = set()
        for x in range(5, 400, 15):
            for y in range(5, 200, 15):
                page.pointer(x, y)
                page.advance()
                assert {thing.key for thing in page.find_all(selector=".cap:hover")} == over
                seen.add(frozenset(over))
        assert len(seen) > 6 and any({"behind", "holder"} <= names for names in seen)
        assert any("met" in names for names in seen) and all(("passed" in names) is ("met" in names) for names in seen)


def test_a_thing_that_is_passed_over_hears_nothing_and_what_is_behind_it_does(heard):
    with showing(lambda: place(0, 0, 90, 90, **heard.by("behind", "on_click")),
                 lambda: place(0, 0, 90, 90, place(0, 0, 40, 40, pointer_events="auto", **heard.by("inner", "on_click")),
                               pointer_events="none", key="over", **heard.by("over", "on_click"))) as page:
        page.click(70, 70)
        page.advance()
        assert heard.taken() == ["behind click"]
        page.click(20, 20)
        page.advance()
        assert heard.taken() == ["inner click", "over click", "behind click"]
        page.find(key="over").pointer_events = None
        page.click(70, 70)
        page.advance()
        assert heard == ["over click", "behind click"]


def test_a_body_that_is_passed_over_as_its_group_or_its_scene_says_hears_nothing(heard):
    passes = signal("none")
    with showing(lambda: space(group(cuboid(1, 1, 1, **heard.by("near", "on_click")), pointer_events=passes, key="group"),
                               cuboid(1, 1, 1, position=(0, 0, -3), **heard.by("far", "on_click"))),
                 lambda: space(cuboid(1, 1, 1, **heard.by("of a scene passed over", "on_click")),
                               group(cuboid(1, 1, 1, position=(0, 0, -3), key="own", pointer_events="auto",
                                            **heard.by("own", "on_click"))), pointer_events="none")) as page:
        page.click(100, 100)
        page.advance()
        assert heard.taken() == ["own click", "far click"]
        passes.set("auto")
        page.find(key="own").pointer_events = None
        page.click(100, 100)
        page.advance()
        assert heard == ["near click", "far click"]


def test_what_is_hidden_under_a_pointer_at_rest_is_left_and_only_what_is_behind_it_hears_a_click(heard):
    seen = signal(True)
    near = heard.by("near", "on_click", "on_pointer_enter", "on_pointer_leave")
    with showing(lambda: space(group(cuboid(1, 1, 1, **near), visible=seen),
                               cuboid(1, 1, 1, position=(0, 0, -3), **heard.by("far", "on_click", "on_pointer_enter")))) as page:
        page.pointer(100, 100)
        page.advance()
        assert heard.taken() == ["near pointer_enter", "far pointer_enter"]
        seen.set(False)
        page.advance()
        page.advance()
        assert heard.taken() == ["near pointer_leave"]
        page.click(100, 100)
        page.advance()
        assert heard.taken() == ["far click"]
        seen.set(True)
        page.click(100, 100)
        page.advance()
        assert heard == ["near pointer_enter", "near click", "far click"]


def test_a_signal_that_has_a_body_say_a_third_word_is_told_once_with_the_body(heard):
    passes = signal("none")
    with showing(lambda: space(cuboid(1, 1, 1, pointer_events=passes, key="grain", **heard.by("grain", "on_click")))) as page:
        passes.set("some")
        page.click(100, 100)
        with pytest.raises(ValueError, match=r"^in cuboid\(key='grain'\), 'pointer_events' takes 'auto', or 'none' .*not 'some'$"):
            page.advance()
        passes.set("auto")
        page.click(100, 100)
        page.advance()
        assert heard == ["grain click"]


def test_pointer_events_takes_the_two_words_there_are():
    def tried():
        for make in (lambda word: box(pointer_events=word), lambda word: cuboid(1, 1, 1, pointer_events=word)):
            with pytest.raises(ValueError, match="'pointer_events' takes 'auto', or 'none' for the pointer to pass over it"):
                make("all")
        return box()

    with mount(tried):
        pass
    with pytest.raises(TypeError, match="'pointer_events' is given to cuboid"):
        cuboid(1, 1, 1, pointer_events="none")


def test_a_rule_for_a_state_weighs_as_one_with_a_class_more():
    with mount(lambda: box(place(0, 0, 50, 50, key="a", classes="cap", stylesheet=[rule(":root:hover", opacity=0.5)]),
                           width=400, height=200, stylesheet=[rule(".cap:hover", color="#ff0000"), rule(".cap", color="#00ff00")]),
               size=(400, 200)) as page:
        page.pointer(20, 20)
        page.advance()
        placed = page.find(key="a")._placed
        assert placed.inherited["color"] == "#ff0000" and placed.own["opacity"] == 0.5


def test_a_thing_that_comes_back_is_not_as_it_was_when_the_pointer_was_over_it():
    shows = signal(True)
    with mount(lambda: box(when(shows, lambda: place(0, 0, 50, 50, key="a", classes="cap")), width=400, height=200,
                           stylesheet=SHEET), size=(400, 200)) as page:
        page.pointer(20, 20)
        page.advance()
        assert looks(page, "a") == ["#e4002b"]
        shows.set(False)
        page.advance()
        page.pointer(300, 20)
        page.advance()
        shows.set(True)
        page.advance()
        assert looks(page, "a") == ["#101010"]


# -- keeping the pointer ------------------------------------------------------------------------


def keeping(heard, name="kept", **more):
    """A handler of ``on_pointer_down`` that keeps the pointer, with those that note the rest."""
    def take(event):
        heard.append(f"{name} {event.type}")
        event.set_pointer_capture()
        assert event.has_pointer_capture()
    return {**heard.by(name, "on_pointer_move", "on_pointer_up", "on_click", *COMES), "on_pointer_down": take, **more}


def test_a_kept_pointer_is_heard_far_off_its_thing_until_the_button_is_let_go(heard):
    with showing(lambda: place(0, 0, 50, 50, **keeping(heard)),
                 lambda: place(100, 0, 90, 90, **heard.by("other", "on_pointer_move", "on_pointer_up", *COMES))) as page:
        page.pointer(20, 20, True)
        page.advance()
        assert heard.taken() == ["kept pointer_enter", "kept pointer_move", "kept pointer_down"]
        page.pointer(120, 20)
        page.advance()
        page.pointer(-300, 900, inside=False)
        page.advance()
        assert heard.taken() == ["kept pointer_move"] * 2
        page.pointer(120, 20, False)
        page.advance()
        assert heard.taken() == ["kept pointer_move", "kept pointer_up", "kept pointer_leave", "other pointer_enter"]
        page.pointer(121, 20)
        page.advance()
        assert heard == ["other pointer_move"]


def test_a_kept_pointer_is_kept_until_the_last_button_is_let_go(heard):
    with showing(lambda: place(0, 0, 90, 90, **keeping(heard)), lambda: place(100, 0, 90, 90, **heard.by("other", "on_pointer_move"))) as page:
        page.pointer(20, 20, True)
        page.pointer(20, 20, True, button=2)
        page.pointer(20, 20, False)
        page.advance()
        heard.clear()
        page.pointer(120, 20)
        page.advance()
        assert heard.taken() == ["kept pointer_move"]
        # The main button pressed and let go again beside the thing, and then over it.
        for x, after in ((120, []), (20, ["kept click"])):
            page.pointer(x, 20, True)
            page.pointer(x, 20, False)
            page.advance()
            assert [each for each in heard.taken() if each == "kept click"] == after
        page.pointer(20, 20, False, button=2)
        page.pointer(120, 20)
        page.advance()
        assert heard == ["kept pointer_up", "kept pointer_leave", "other pointer_move"]


def test_what_a_kept_pointer_does_is_heard_by_what_keeps_it_then_by_what_holds_that_and_by_nothing_else(heard):
    every = ("on_pointer_down", "on_pointer_move", "on_pointer_up", "on_wheel")
    with showing(lambda: place(0, 0, 390, 190, place(0, 0, 90, 90, place(0, 0, 50, 50, **keeping(heard)), **heard.by("holder", *every)),
                               place(100, 0, 90, 90, **heard.by("beside", *every)), **heard.by("page", *every)),
                 lambda: place(100, 100, 90, 90, **heard.by("over", *every))) as page:

        def told(word):
            page.advance()
            return heard.taken() == [f"{name} {word}" for name in ("kept", "holder", "page")]

        page.pointer(20, 20)
        page.advance()
        heard.clear()
        page.pointer(20, 20, True)
        assert told("pointer_down")
        # Over a thing beside it, over one that lies on the page, and off the page.
        for x, y in ((120, 20), (120, 120), (-50, 900)):
            page.pointer(x, y, inside=y < 200)
            assert told("pointer_move")
        page.pointer(120, 20)
        assert told("pointer_move")
        page.pointer(120, 20, True, button=2)
        assert told("pointer_down")
        page.wheel(0, 3)
        page.advance()
        assert heard.taken() == ["holder wheel", "page wheel"]
        for button in (2, 0):
            page.pointer(120, 20, False, button=button)
            page.advance()
            assert heard.taken()[:3] == ["kept pointer_up", "holder pointer_up", "page pointer_up"]
        page.pointer(121, 20)
        page.advance()
        assert heard == ["beside pointer_move", "page pointer_move"]


def test_a_handler_ends_what_a_kept_pointer_does_for_what_holds_its_thing(heard):
    def drag(event):
        heard.append((event.current_target.key, event.target.key))
        if event.current_target.key == "middle":
            event.stop_propagation()

    with showing(lambda: place(0, 0, 300, 100, place(0, 0, 90, 90, place(
            0, 0, 50, 50, key="kept", on_pointer_move=drag, on_pointer_down=lambda event: event.set_pointer_capture()),
            key="middle", on_pointer_move=drag), key="page", on_pointer_move=drag)) as page:
        page.pointer(20, 20, True)
        page.advance()
        heard.clear()
        page.pointer(200, 20)
        page.advance()
        assert heard == [("kept", "kept"), ("middle", "kept")]


def test_a_kept_press_that_is_let_go_over_its_thing_is_a_click_of_it_and_of_what_holds_it(heard):
    with showing(lambda: place(0, 0, 90, 90, place(0, 0, 50, 50, **keeping(heard)), **heard.by("holder", "on_click"))) as page:
        page.click(20, 20)
        page.advance()
        assert heard.taken()[-3:] == ["kept pointer_up", "kept click", "holder click"]
        # Let go over the holder alone, a drag has clicked nothing.
        page.pointer(20, 20, True)
        page.pointer(70, 70, False)
        page.advance()
        assert not any("click" in each for each in heard)


def test_the_pointer_is_kept_by_the_thing_whose_handler_asks_and_let_go_where_that_does(heard):
    def drag(event):
        heard.append((event.current_target.key, event.target.key))
        event.release_pointer_capture()

    with showing(lambda: place(0, 0, 50, 50, place(0, 0, 20, 20), key="group", on_pointer_down=lambda event: event.set_pointer_capture(),
                               on_pointer_move=drag),
                 lambda: place(100, 0, 90, 90, **heard.by("other", "on_pointer_move"))) as page:
        page.pointer(10, 10, True)
        page.advance()
        heard.clear()
        page.pointer(120, 20)
        page.advance()
        page.pointer(121, 20)
        page.advance()
        assert heard == [("group", "group"), "other pointer_move"]


def test_a_kept_pointer_is_let_go_when_what_holds_its_thing_leaves(heard):
    shows = signal(True)
    with showing(lambda: when(shows, lambda: place(0, 0, 90, 90, place(0, 0, 50, 50, **keeping(heard)))),
                 lambda: place(100, 0, 90, 90, **heard.by("other", "on_pointer_move", "on_pointer_enter"))) as page:
        page.pointer(20, 20, True)
        page.advance()
        shows.set(False)
        page.advance()
        heard.clear()
        page.pointer(120, 20)
        page.advance()
        assert heard == ["other pointer_enter", "other pointer_move"]


def test_a_thing_whose_handler_is_another_goes_on_keeping_the_pointer(heard):
    with showing(lambda: place(0, 0, 50, 50, key="a", **keeping(heard))) as page:
        page.pointer(20, 20, True)
        page.advance()
        heard.clear()
        page.find(key="a").on_pointer_move = lambda: heard.append("another")
        page.pointer(300, 20)
        page.advance()
        assert heard == ["another"]


def test_the_pointer_is_not_kept_while_no_button_is_held():
    with showing(lambda: place(0, 0, 50, 50, on_pointer_move=lambda event: event.set_pointer_capture())) as page:
        page.pointer(20, 20)
        with pytest.raises(RuntimeError, match="is to keep the pointer while no button is held"):
            page.advance()


def test_a_body_that_keeps_the_pointer_hears_where_it_is_met_while_it_is(heard):
    seen = []
    with showing(lambda: space(cuboid(1, 1, 1, on_pointer_down=lambda event: event.set_pointer_capture(),
                                      on_pointer_move=lambda event: seen.append(event.point)))) as page:
        page.pointer(100, 100, True)
        page.advance()
        seen.clear()
        for x in (102, 300):
            page.pointer(x, 100)
            page.advance()
        assert seen[0] is not None and seen[1] is None


def test_an_event_made_by_hand_can_be_given_to_a_handler():
    event = PointerEvent(x=3, y=4, current_target="thing")
    event.set_pointer_capture()
    event.stop_propagation()
    assert event.has_pointer_capture() and (event.x, event.y) == (3, 4)
    event.release_pointer_capture()
    assert not event.has_pointer_capture()


# -- the sketches that hear ------------------------------------------------------------------------


def test_the_cube_under_the_pointer_is_pink_and_a_click_grows_it_and_another_shrinks_it_back(needs_device):
    with mount(sigil.load(SKETCHES / "press_function.py"), pixel_ratio=0.25) as page:
        left, right = page.find_all(selector="cuboid")

        def colors():
            return left.material.color(), right.material.color()

        def listed():
            """What the page lists as having heard the last move, and the last click, in order."""
            names = [re.search(r"cube\(-?1\.3\)|group|scene|page|$", page.words(entry)).group()
                     for entry in page.find_all(selector=".entry")]
            return names[:4], names[4:]

        whole = ["cube(-1.3)", "group", "scene", "page"]

        page.advance(seconds=2)
        assert colors() == ("orange", "hotpink") and listed()[0] == ["cube(1.3)", *whole[1:]]
        place = page.find(selector="scene").project(left.to_global())
        page.pointer(place.x, place.y)
        page.advance(2)
        assert colors() == ("hotpink", "orange")
        for size in (1.5, 1):
            page.click(place.x, place.y)
            page.advance()
            assert (left.scale.x, right.scale.x) == (size, 1)
            assert listed() == (whole, whole)
        # The floor lets the pointer through, so beside the cubes the scene is the nearest.
        page.pointer(60, 600)
        page.advance()
        assert colors() == ("orange", "orange") and listed()[0] == ["scene", "page", "", ""]
        page.pointer(0, 0, inside=False)
        page.advance(seconds=6)
        assert "hotpink" in colors()


def test_the_track_under_the_pointer_is_lit_and_no_other():
    with mount(sigil.load(SKETCHES / "tracks_function.py")) as page:
        page.advance(seconds=1.5)
        rows = page.find_all(selector=".track")
        for lit in rows[:2]:
            page.pointer(*lit.to_global(100, 20))
            page.advance(2)
            assert page.find_all(selector=".track:hover") == [lit]


def test_a_piece_that_is_pressed_goes_with_the_pointer_until_the_button_is_let_go():
    with mount(sigil.load(SKETCHES / "collisions_function.py")) as page:
        page.advance(seconds=1)
        bar, others = page.find_all(selector=".piece")[1], page.find_all(selector=".piece")
        others.remove(bar)
        x, y = bar.to_global(135, 13)
        page.pointer(x, y, True)
        page.advance()
        start = bar.shape.bounds()
        elsewhere = [piece.shape.bounds() for piece in others]
        for step in range(1, 11):
            page.pointer(x + 20 * step, y + 6 * step, True)
            page.advance()
        assert bar.shape.bounds()[:2] == pytest.approx((start[0] + 200, start[1] + 60), abs=0.01)
        assert all(piece.shape.bounds() != before for piece, before in zip(others, elsewhere))
        page.pointer(x + 200, y + 60, False)
        page.advance()
        let_go = bar.shape.bounds()
        page.pointer(x, y)
        page.advance(3)
        across = bar.shape.bounds()[0] - let_go[0]
        assert 0 < across < 5


# -- with the rest of a frame -----------------------------------------------------------


def test_a_frame_hands_on_what_happened_before_it_tells_the_time_steps_calls_lays_out_acts_and_draws():
    ran = []

    def moving():
        shown, along, time = signal(True), signal(0.0), use_time()
        card = box(width=50, height=50, translate_x=along, display=computed(lambda: "flex" if shown() else "none"),
                   on_click=lambda: (ran.append(("handler", time.peek(), card.bounds.x)), shown.set(False)))
        at = use_bounds(card)

        @use_frame(time_step=0.1)
        def step(frame):
            ran.append(("step", time.peek(), card.bounds.x))

        @use_frame
        def move(frame):
            along.set(10 * frame.time)
            ran.append(("frame", time.peek(), card.bounds.x))

        effect(shown, lambda now: ran.append(("effect", time.peek(), at().width)), defer=True)

        def drawn(pen):
            ran.append(("drawing", time.peek(), at().width))

        return box(card, canvas(drawn, width=10, height=10))

    with mount(moving, size=(100, 100), fps=10) as page:
        page.advance()
        ran.clear()
        page.click(20, 20)
        page.advance()
        # The card is where the last picture had it as it is clicked, and is hidden in the picture of that frame.
        assert ran == [("handler", 0.1, 1.0), ("step", 0.2, 0.0), ("frame", 0.2, 0.0), ("effect", 0.2, 0.0), ("drawing", 0.2, 0.0)]


def test_a_function_of_the_frame_finds_the_row_of_a_scene_that_a_handler_brought_and_not_yet_one_that_a_function_did():
    met, listed = [], []

    def held():
        rows = signal([])
        listed.append(rows)
        space = scene(cuboid(1, 1, 1, on_click=lambda: rows.set([2])), each(rows, lambda x: cuboid(1, 1, 1, position=(x, 0, 0))),
                      camera((0, 0, 5)))

        @use_frame
        def ask(frame):
            if frame.time > 0.25 and len(rows()) == 1:
                rows.set([2, -2])
            met.append([len(space.raycast((x, 0, 5), (0, 0, -1))) for x in (2, -2)])

        return box(space)

    with mount(held, size=(200, 200), fps=10) as page:
        page.advance()
        met.clear()
        page.click(100, 100)
        page.advance(3)
        assert met == [[1, 0], [1, 0], [1, 1]]


def test_a_row_that_failed_or_is_on_its_way_out_hears_nothing_and_the_others_do(heard):
    names = []

    def rows():
        listed = signal(["a", "bad", "c"])
        names.append(listed)

        def card(name):
            made = box(width=100, height=30, transition="opacity 1s", ending_style={"opacity": 0}, **heard.by(name, "on_click"))
            if name == "bad" and len(names) > 1:
                raise ValueError("no such card")
            return made

        return box(each(listed, card), flex_direction="column", width=100, height=100)

    with mount(rows, size=(100, 100)) as page:
        names[0].set(["a", "c"])
        page.advance(2)
        page.click(20, 45)
        page.click(20, 5)
        page.advance()
        assert heard.taken() == ["a click"] and len(page.leaving()) == 1
        page.advance(seconds=2)
        names.append(None)
        names[0].set(["a", "bad", "c"])
        with pytest.raises(ValueError, match="no such card"):
            page.advance()
        page.click(20, 5)
        page.click(20, 45)
        page.advance()
        assert heard == ["a click", "c click"]


def test_a_thing_held_again_is_lit_and_hears_where_it_stands_then(heard):
    where = []

    def moved():
        first = signal(True)
        where.append(first)
        card = box(width=40, height=40, classes="card", key="card", **heard.by("card", "on_click", *COMES))

        def left():
            return box(card, position="absolute", left=0, top=0)

        def right():
            return box(card, position="absolute", left=200, top=0)

        return box(when(first, left), when(computed(lambda: not first()), right), width=400, height=200,
                   stylesheet=[rule(".card:hover", opacity=0.5)])

    with mount(moved, size=(400, 200)) as page:
        card = page.find(key="card")
        page.pointer(20, 20)
        page.advance()
        assert card.computed_style.opacity == 0.5 and heard.taken() == ["card pointer_enter"]
        where[0].set(False)
        page.advance(3)
        assert page.find(key="card") is card and card.bounds.x == 200 and card.computed_style.opacity == 1
        heard.clear()
        page.click(220, 20)
        page.advance()
        assert card.computed_style.opacity == 0.5 and heard == ["card pointer_enter", "card click"]


def test_what_the_handler_of_a_body_raises_says_where_the_body_was_made_or_the_handler_assigned():
    def fail():
        raise ValueError("no such piece")

    def held():
        return scene(cuboid(1, 1, 1, key="given", position=(-1, 0, 0), on_click=fail), cuboid(1, 1, 1, key="assigned", position=(1, 0, 0)),
                     camera((0, 0, 5)))

    with mount(held, size=(400, 200)) as page:
        page.find(key="assigned").on_click = fail
        for key, said in (("given", "which is made here:"), ("assigned", "which was assigned here:")):
            page.click(page.find(key=key))
            with pytest.raises(ValueError, match="no such piece") as raised:
                page.advance()
            note, = raised.value.__notes__
            assert f"raised by the on_click of {page.find(key=key)!r}, {said}\n  File \"{__file__}\"" in note
