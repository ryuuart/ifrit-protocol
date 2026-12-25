"""The rows of a list and of a condition in a body: when a component runs, and when what it made rests and ends."""

import contextlib
import functools
import gc
import itertools
import random
import weakref

import pytest

from sigil import effect, on_cleanup, on_mount, sketch, use_frame, use_time
from sigil.elements import box, canvas, column, row, text
from sigil.live import Live
from sigil.session import Session
from sigil.signals import Readable, computed, each, signal, when
from sigil.testing import mount

RED, BLACK = (255, 0, 0, 255), (0, 0, 0, 255)
LEAVING = dict(transition="opacity 1s linear", ending_style={"opacity": 0})


SMALL = {"size": (120, 60), "fps": 10, "target": "cpu"}


def listed(names, component):
    """Mounts a page that shows a list alone, on black."""
    return mount(lambda: column(each(names, component), background="#000000"), **SMALL)


def noting(told, **declared):
    """A component of a square that notes when its body runs, when its frame function does and when it ends."""
    def component(name):
        told.append(("made", name))
        use_frame(lambda frame: told.append((name, round(frame.time, 6), round(frame.delta, 6))))
        on_cleanup(lambda: told.append(("ended", name)))
        return box(key=name, width=10, height=10, **declared)
    return component


# -- once for each item ---------------------------------------------------------------------


def test_a_component_runs_once_for_each_item_and_not_for_another_order_or_what_it_read():
    names, level, ran = signal(["a", "b"]), signal(1), []

    def named(name):
        ran.append(name)
        return text(computed(lambda: f"{name} {level()}"), key=name)

    with listed(names, named) as mounted:
        names.set(["b", "c", "a"])
        level.set(2)
        mounted.advance()
        assert ran == ["a", "b", "c"]
        assert mounted.children(mounted.children()[0]) == [mounted.find(words) for words in ("b 2", "c 2", "a 2")]


def test_a_thing_that_a_row_made_is_the_same_after_the_list_is_put_in_another_order_and_keeps_its_motion():
    names, things = signal(["a", "b"]), {}

    def square(name):
        things[name] = box(key=name, width=10, height=10, background="#ff0000")

        @use_frame
        def move(frame):
            things[name].translate_x += 10
        return things[name]

    with listed(names, square) as mounted:
        mounted.advance(2)
        before = dict(things)
        names.set(["b", "a"])
        mounted.advance()
        shown = mounted.image()
        assert things == before and [thing.translate_x for thing in things.values()] == [40, 40]
        assert shown.pixel(45, 5) == RED == shown.pixel(45, 15) and shown.pixel(5, 5) == BLACK
        assert things["b"].bounds[1] == 0 and things["a"].bounds[1] == 10


def test_a_signal_may_be_set_in_a_rows_body_and_the_list_itself_may():
    names, count = signal(["a"]), signal(0)

    def named(name):
        count.set(count.peek() + 1)
        if name == "a":
            names.set([*names(), "of a"])
        return text(name, key=name)

    def page():
        return column(text(count, key="count"), each(names, named))

    with mount(page, **SMALL) as mounted:
        assert mounted.find("2", key="count") and mounted.find(key="of a")
        names.set(["a", "of a", "b"])
        mounted.advance()
        assert mounted.find("3", key="count")


def test_a_row_may_hold_a_list_and_a_condition_or_nothing():
    is_open = signal(True)
    parts = {"group": ["a", "b"]}

    def group(name):
        return box(each(parts[name], lambda part: text(part, key=part)), when(is_open, lambda: text("open", key="open")))

    with mount(lambda: column(each(parts, group), each(["none"], lambda name: None)), **SMALL) as mounted:
        assert mounted.find(key="a") and mounted.find(key="b") and mounted.find(key="open")
        is_open.set(False)
        mounted.advance()
        assert mounted.find(key="b") and not mounted.find_all(key="open")


# -- the first picture -----------------------------------------------------------------------


@pytest.mark.parametrize("moving", [{}, {"transition": "translate 1s, opacity 1s"}])
def test_the_first_picture_of_a_row_made_in_any_frame_shows_it_in_its_place(moving):
    names, told = signal(["a"]), []

    def square(name):
        held = box(width=10, height=10, background="#ff0000", **moving)

        @use_frame
        def place(frame):
            told.append((name, frame.delta, held.bounds is not None))
            held.translate_x = 50
        return held

    with listed(names, square) as mounted:
        first = mounted.image()
        assert first.pixel(55, 5) == RED and first.pixel(5, 5) == BLACK
        names.set(["a", "b"])
        mounted.advance()
        second = mounted.image()
        assert second.pixel(55, 15) == RED and second.pixel(5, 15) == BLACK
        assert told == [("a", 0.0, True), ("a", 0.1, True), ("b", 0.0, True)]


def test_a_row_that_a_frame_function_brings_about_is_in_that_very_picture():
    def page():
        names = signal([])

        @use_frame
        def bring(frame):
            if frame.time > 0.05 and not names():
                names.set(["late"])
        return column(each(names, lambda name: box(width=10, height=10, background="#ff0000")), background="#000000")

    with mount(page, **SMALL) as mounted:
        assert mounted.image().pixel(5, 5) == BLACK
        mounted.advance()
        assert mounted.image().pixel(5, 5) == RED


def test_a_row_that_a_rows_frame_function_brings_about_has_its_own_called_in_that_frame_and_no_other_again():
    names, told = signal(["a"]), []

    def square(name):
        @use_frame
        def tell(frame):
            told.append(name)
            if name == "b" and "c" not in names():
                names.set([*names(), "c"])
        return box()

    with listed(names, square) as mounted:
        names.set(["a", "b"])
        told.clear()
        mounted.advance()
        assert told == ["a", "b", "c"]


def test_the_steps_of_a_rows_function_are_counted_from_when_the_row_was_made():
    names, told = signal([]), []

    def stepping(name):
        use_frame(time_step=0.05)(lambda frame: told.append(round(frame.time, 6)))
        return box()

    with listed(names, stepping) as mounted:
        mounted.advance(2)
        names.set(["a"])
        mounted.advance()
        assert told == []
        mounted.advance()
        assert told == [0.35, 0.4]


def test_the_time_a_row_asks_for_is_that_of_the_sketch():
    names = signal([])

    def timed(name):
        time = use_time()
        return text(computed(lambda: f"{time():.1f}"), key=name)

    with listed(names, timed) as mounted:
        names.set(["a"])
        for number in (1, 2):
            mounted.advance()
            assert mounted.find(f"{number / 10}", key="a")


# -- rest, waking and the end -----------------------------------------------------------------


def test_a_row_with_nothing_that_leaves_ends_in_the_frame_its_item_is_gone_in():
    names, told = signal(["a", "b"]), []
    with listed(names, noting(told)) as mounted:
        told.clear()
        names.set(["b"])
        mounted.advance()
        assert told == [("b", 0.1, 0.1), ("ended", "a")]
        names.set(["b", "a"])
        mounted.advance()
        assert told[2:] == [("b", 0.2, 0.1), ("made", "a"), ("a", 0.2, 0.0)]


def test_the_functions_of_a_row_on_its_way_out_rest_and_it_ends_once_it_has_gone():
    names, told = signal(["a"]), []
    with listed(names, noting(told, **LEAVING)) as mounted:
        told.clear()
        names.set([])
        mounted.advance(10)
        assert told == [] and not mounted.find_all(key="a") and [thing.key for thing in mounted.leaving()] == ["a"]
        mounted.advance()
        assert told == [("ended", "a")] and mounted.leaving() == []


def test_an_item_that_comes_back_while_it_leaves_has_the_row_it_had_and_its_functions_go_on():
    names, told, things = signal(["a"]), [], []

    def component(name):
        things.append(noting(told, **LEAVING)(name))
        return things[-1]

    with listed(names, component) as mounted:
        names.set([])
        mounted.advance(5)
        told.clear()
        names.set(["a"])
        mounted.advance()
        assert things == [mounted.find(key="a")]
        assert told == [("a", 0.6, 0.1)]
        mounted.advance(23)
        assert ("ended", "a") not in told and things[0].bounds is not None


def test_the_steps_that_pass_while_a_row_leaves_are_not_made_up_for():
    names, told = signal(["a"]), []

    def stepping(name):
        use_frame(time_step=0.05)(lambda frame: told.append(round(frame.time, 6)))
        return box(**LEAVING)

    with listed(names, stepping) as mounted:
        mounted.advance()
        names.set([])
        mounted.advance(3)
        names.set(["a"])
        mounted.advance(2)
        assert told == [0.05, 0.1, 0.55, 0.6]


def test_what_a_row_reads_is_never_worked_out_once_its_item_is_gone():
    flights, drawn = signal({"a": 1, "b": 2}), []

    def flight(number):
        thing = box(text(computed(lambda: str(flights()[number]))), width=computed(lambda: 10 * flights()[number]),
                    height=10, **LEAVING)

        @use_frame
        def tell(frame):
            thing.translate_x = flights()[number]

        def bars(pen):
            drawn.append(number)
            pen.rect(0, 0, flights()[number], 5)
        return box(thing, canvas(bars, width=20, height=5), **LEAVING)

    with listed(flights, flight) as mounted:
        drawn.clear()
        flights.set({"b": 3})
        mounted.advance(4)
        assert drawn == ["b"]
        flights.set({"b": 3, "a": 7})
        mounted.advance()
        assert drawn == ["b", "b", "a"]
        mounted.advance(24)


def test_what_a_list_and_a_condition_inside_a_row_read_is_not_worked_out_once_the_items_row_is_gone():
    crews, asked = signal({"a": ["one"], "b": ["two"]}), []

    def look(name):
        asked.append(name)
        return crews()[name]

    def crew(name):
        def member(person):
            use_frame(lambda frame: None)
            return text(person, key=person)
        return box(each(computed(lambda: look(name)), member), when(computed(lambda: len(look(name)) > 1), box), **LEAVING)

    with listed(crews, crew) as mounted:
        asked.clear()
        crews.set({"b": ["two", "three"]})
        mounted.advance(4)
        assert set(asked) == {"b"} and mounted.find(key="three")
        crews.set({"b": ["two"], "a": ["one", "four"]})
        mounted.advance()
        assert mounted.find(key="four")


def test_a_row_that_comes_back_without_an_item_of_the_list_in_it_asks_nothing_for_that_item():
    crews, asked = signal({"Vega": {"Ann": 1, "Bo": 2}}), []

    def ship(name):
        def member(who):
            def look():
                asked.append(who)
                return crews()[name][who]
            use_frame(lambda frame: look())
            return box(text(computed(lambda: str(look()))), canvas(lambda pen: pen.circle(look(), 2, 1), height=5), key=who)
        return box(each(computed(lambda: [*crews()[name]]), member), **LEAVING)

    with listed(crews, ship) as mounted:
        crews.set({})
        mounted.advance()
        asked.clear()
        crews.set({"Vega": {"Ann": 5}})
        mounted.advance()
        assert set(asked) == {"Ann"} and mounted.find(key="Ann") and not mounted.find_all(key="Bo")


def test_a_drawing_that_was_never_shown_is_not_run_for_a_row_on_its_way_out():
    names, drawn = signal(["a"]), []

    def component(name):
        return box(canvas(lambda pen: drawn.append(name), height=5), opacity=0, transition="opacity 1s linear",
                   ending_style={"opacity": 1})

    with listed(names, component) as mounted:
        assert drawn == []
        names.set([])
        mounted.advance(3)
        assert mounted.leaving() and drawn == []
        names.set(["a"])
        mounted.advance()
        assert drawn == ["a"]


@pytest.mark.parametrize("seed", range(12))
def test_what_the_rows_of_nested_lists_read_is_there_after_any_history(seed):
    # Every reading asserts that what it is of is listed.
    chance, data, shown = random.Random(seed), signal({"a": [1]}), {}

    def outer(name):
        def inner(number):
            def look():
                assert number in data()[name]
                return len(data()[name])
            use_frame(lambda frame: look())
            shown[name, number] = box(canvas(lambda pen: pen.circle(look(), 2, 1), width=5, height=3),
                                      text(computed(lambda: str(look())), font_size=4), **LEAVING)
            on_cleanup(lambda: shown.pop((name, number), None))
            return shown[name, number]
        return box(each(computed(lambda: data()[name]), inner), text(computed(lambda: str(data()[name]))), **LEAVING)

    with mount(lambda: column(each(data, outer)), **{**SMALL, "fps": 5}) as mounted:
        for _ in range(60):
            if chance.random() < 0.6:
                present = {name: [*numbers] for name, numbers in data.peek().items()}
                for name in chance.sample("abc", 2):
                    if chance.random() < 0.4:
                        present.pop(name, None)
                    else:
                        present[name] = chance.sample(range(4), chance.randint(0, 3))
                data.set(dict(chance.sample([*present.items()], len(present))))
            mounted.advance()
            assert {(name, number) for name, numbers in data.peek().items() for number in numbers} <= shown.keys()
        data.set({})
        mounted.advance(seconds=3)
        assert not shown


def test_a_drawing_of_a_row_on_its_way_out_stands_as_it_was():
    names, level = signal(["a"]), signal(100)

    def bars(name):
        def draw(pen):
            pen.no_stroke()
            pen.fill("#ff0000")
            pen.rect(0, 0, level(), 10)
        return canvas(draw, height=10, transition="opacity 1s step-end", ending_style={"opacity": 0})

    with listed(names, bars) as mounted:
        names.set([])
        level.set(20)
        mounted.advance()
        assert mounted.image().pixel(90, 5) == RED
        names.set(["a"])
        mounted.advance()
        back = mounted.image()
        assert back.pixel(90, 5) == BLACK and back.pixel(10, 5) == RED


def test_a_row_inside_another_rests_with_it_and_ends_before_it():
    groups, told = signal(["g"]), []

    def group(name):
        on_cleanup(lambda: told.append(("ended", name)))
        return box(each(["a", "b"], noting(told)), **LEAVING)

    with listed(groups, group) as mounted:
        told.clear()
        groups.set([])
        mounted.advance(10)
        assert told == []
        mounted.advance()
        assert sorted(told[:2]) == [("ended", "a"), ("ended", "b")] and told[2:] == [("ended", "g")]


def test_a_list_inside_a_row_on_its_way_out_makes_no_row_until_that_is_back():
    groups, names, told = signal(["g"]), signal(["a"]), []
    with listed(groups, lambda name: box(each(names, noting(told)), **LEAVING)) as mounted:
        groups.set([])
        mounted.advance()
        told.clear()
        names.set(["a", "b"])
        mounted.advance()
        assert told == []
        groups.set(["g"])
        mounted.advance()
        # The list is as it should be before anything of the row goes on.
        assert told == [("made", "b"), ("a", 0.3, 0.1), ("b", 0.3, 0.0)]


def test_the_row_of_another_list_is_another_though_it_has_the_same_key():
    second, squares = signal(False), {}

    def of(side):
        def square(name):
            squares[side] = box(key="a", width=10, height=10, background="#ff0000", **LEAVING)
            return squares[side]
        return square

    def page():
        lists = [each(["a"], of(side)) for side in range(2)]
        return column(computed(lambda: lists[second()]), background="#000000")

    with mount(page, **SMALL) as mounted:
        mounted.advance(2)
        second.set(True)
        mounted.advance()
        # The square of the one leaves beside that of the other.
        assert mounted.find(key="a") is squares[1] and squares[0].contains_point(5, 5) and squares[1].bounds is not None
        second.set(False)
        mounted.advance()
        assert mounted.find(key="a") is squares[0]


def test_the_rows_end_with_the_sketch_before_its_own_body():
    told = []

    def panel():
        on_cleanup(lambda: told.append("panel"))
        return box()

    def page():
        on_cleanup(lambda: told.append("page"))
        return box(each(["a"], noting(told)), when(signal(True), panel))

    with mount(page, **SMALL):
        told.clear()
    assert sorted(told[:2], key=str) == [("ended", "a"), "panel"] and told[2:] == ["page"]


def test_a_cleanup_of_a_row_that_raises_stops_no_other_row_from_ending():
    names, told = signal(["a", "b"]), []

    def component(name):
        def end():
            told.append(name)
            raise ValueError(f"no end of {name}")
        on_cleanup(end)
        return box()

    with listed(names, component) as mounted:
        names.set([])
        with pytest.raises(ExceptionGroup) as raised:
            mounted.advance()
        assert len(raised.value.exceptions) == 2 and sorted(told) == ["a", "b"]
        mounted.advance()
        assert len(told) == 2


def test_what_a_row_made_is_let_go_once_the_row_has_ended():
    names, made = signal(["a", "b"]), {}

    class Held:
        pass

    def component(name):
        held = Held()
        made[name] = weakref.ref(held)
        use_frame(lambda frame: held)
        return text(computed(lambda: held and name), key=name)

    with listed(names, component) as mounted:
        names.set(["b"])
        mounted.advance(2)
        gc.collect()
        assert made["a"]() is None and made["b"]() is not None


# -- the place of a row ----------------------------------------------------------------------


def test_a_component_that_takes_two_is_handed_its_place_and_a_new_order_tells_only_the_rows_that_moved():
    names, ran, told = signal([*"abcd"]), [], []

    def placed(name, place):
        ran.append((name, place.peek()))

        def where():
            told.append((name, place()))
            return f"{name}{place()}"
        return text(computed(where))

    with listed(names, placed) as mounted:
        page, = mounted.children()
        assert ran == [("a", 0), ("b", 1), ("c", 2), ("d", 3)] and mounted.words(page) == "a0 b1 c2 d3"
        told.clear()
        names.set([*"acbd"])
        mounted.advance()
        assert sorted(told) == [("b", 2), ("c", 1)] and mounted.words(page) == "a0 c1 b2 d3" and len(ran) == 4
        told.clear()
        names.set([*"acbdx"])
        mounted.advance()
        assert told == [("x", 4)] == ran[4:]
        names.set([*"cbdx"])
        mounted.advance()
        assert mounted.words(page) == "c0 b1 d2 x3" and len(ran) == 5


def test_the_place_of_equal_items_is_that_of_each():
    letters = signal([*"hello"])
    with listed(letters, lambda name, place: text(name, computed(lambda: str(place())))) as mounted:
        letters.set([*"helo"])
        mounted.advance()
        assert mounted.words(mounted.children()[0]) == "h0 e1 l2 o3"


def test_a_row_on_its_way_out_keeps_the_place_it_had_and_is_told_another_as_it_comes_back():
    names = signal([*"abc"])

    def placed(name, place):
        return box(key=name, height=4, translate_x=computed(lambda: 10 * place()), **LEAVING)

    with listed(names, placed) as mounted:
        gone = mounted.find(key="b")
        names.set([*"xyc"])
        mounted.advance(2)
        assert gone in mounted.leaving() and gone.bounds[0] == 10
        names.set([*"xycb"])
        mounted.advance()
        assert mounted.leaving() and gone not in mounted.leaving() and gone.bounds[0] == 30


def test_a_place_is_read_as_any_live_value_is_and_is_not_written():
    names, read = signal([*"ab"]), []

    def placed(name, place):
        assert isinstance(place, Readable) and not hasattr(place, "set")

        @use_frame
        def look(frame):
            read.append((name, place()))
        return text(name, " at ", place)

    with listed(names, placed) as mounted:
        page, = mounted.children()
        assert mounted.words(page) == "a at 0 b at 1"
        read.clear()
        names.set([*"ba"])
        mounted.advance()
        # A frame function runs before the lists are brought up, and so has the place of before.
        assert read == [("a", 0), ("b", 1)] and mounted.words(page) == "b at 0 a at 1"
        read.clear()
        mounted.advance()
        assert read == [("a", 1), ("b", 0)]


def test_a_component_with_a_default_second_argument_or_only_one_is_handed_the_item_alone():
    class Track:
        def __init__(self, name):
            self.name = name

        def shown(self, note):
            return text(f"{note}{self.name}")

    handed = []

    def note(*given):
        handed.append(given)
        return box()

    def page():
        return column(each(["a"], lambda name, height=20: note(name, height)), each(["b"], note), each(["c"], Track("!").shown),
                      each(["d"], lambda name, *, height=1: note(name, height)), each(["e"], lambda name, *rest: note(name, rest)),
                      each([1], text), each([], lambda name, place: box(), fallback=lambda: note("none")))

    with mount(page, **SMALL):
        assert handed == [("a", 20), ("b",), ("d", 1), ("e", ()), ("none",)]


def test_a_decorator_round_a_component_hands_its_place_on_where_it_says_what_that_takes():
    def framed(component):
        @functools.wraps(component)
        def shown(*given):
            return box(component(*given))
        return shown

    def unsaid(component):
        return lambda *given: box(component(*given))

    def star(name, place):
        return text(name, computed(lambda: str(place())))

    names = signal(["a", "b"])
    with listed(names, framed(star)) as mounted:
        names.set(["b", "a"])
        mounted.advance()
        assert mounted.words() == "b0 a1"
    with pytest.raises(TypeError, match="missing 1 required positional argument: 'place'"), listed(names, unsaid(star)):
        pass


# -- equal items ---------------------------------------------------------------------------


def numbered(ran):
    """A component whose rows are told apart: each is a thing of its own number, which it notes with its item and as it ends."""
    def component(name):
        number = len(ran)
        ran.append((name, "is there"))
        on_cleanup(lambda: ran.__setitem__(number, (name, "ended")))
        return text(name, key=str(number))
    return component


def numbers(mounted):
    page, = mounted.children()
    return [int(row.key) for row in mounted.children(page)]


def test_each_of_several_equal_items_is_a_row_of_its_own_and_one_that_goes_ends_one_row():
    letters, ran = signal([*"hello"]), []
    with listed(letters, numbered(ran)) as mounted:
        assert numbers(mounted) == [0, 1, 2, 3, 4] and [name for name, _ in ran] == [*"hello"]
        letters.set([*"helo"])
        mounted.advance()
        assert numbers(mounted) == [0, 1, 2, 4] and [name for name, how in ran if how == "ended"] == ["l"]
        letters.set([*"olleh"])
        mounted.advance()
        assert numbers(mounted) == [4, 2, 5, 1, 0] and len(ran) == 6


@pytest.mark.parametrize("before, after, kept", [
    # What the list begins and ends with stays by its place.
    ("aba", "abba", [0, 1, None, 2]), ("aa", "aaa", [0, 1, None]), ("ab", "bab", [None, 0, 1]),
    # A list that has only lost some keeps the rest in their order, so the first of two equal ones that goes is the one that ends.
    ("aba", "ba", [1, 2]), ("aba", "ab", [0, 1]), ("abcabc", "bcab", [1, 2, 3, 4]), ("abab", "bb", [1, 3]),
    # Any other pairs equal ones in the order they occur.
    ("aab", "baa", [2, 0, 1]), ("abba", "baab", [1, 0, 3, 2]), ("aabc", "caa", [3, 0, 1]), ("aab", "ccc", [None] * 3),
])
def test_which_of_several_equal_rows_an_item_keeps_is_as_solid_has_it(before, after, kept):
    letters, ran = signal([*before]), []
    with listed(letters, numbered(ran)) as mounted:
        letters.set([*after])
        mounted.advance()
        assert [number if number < len(before) else None for number in numbers(mounted)] == kept
        assert [number for number, (_, how) in enumerate(ran) if how == "ended"] == [
            number for number in range(len(before)) if number not in kept]


class OfItsKind:
    """An item that is compared with none but its kind."""

    def __init__(self, name):
        self.name = name

    def __eq__(self, other):
        return self.name == other.name

    def __hash__(self):
        return hash(self.name)


class ByItself:
    """An item that is known by itself, whose == answers no truth value."""

    def __init__(self, name):
        self.name = name

    def __eq__(self, other):
        class Several:
            def __bool__(self):
                raise ValueError("the truth value of several is ambiguous")
        return Several()

    __hash__ = object.__hash__


@pytest.mark.parametrize("items", [(OfItsKind("a"), None), (ByItself("a"), ByItself("b")), (OfItsKind("a"), "b", 3)])
def test_items_are_asked_whether_they_are_equal_only_where_their_hashes_are_as_the_keys_of_a_dict_are(items):
    names, ran = signal([*items]), []

    def component(item):
        ran.append(item)
        return box(key=getattr(item, "name", item))

    with listed(names, component) as mounted:
        page, = mounted.children()
        for order in (items[::-1], items, items[1:], items[::-1]):
            names.set([*order])
            mounted.advance()
            assert [row.key for row in mounted.children(page)] == [getattr(item, "name", item) for item in order]
        assert len(ran) == len(items) + 1


def test_an_equal_item_that_is_new_takes_the_first_row_of_it_that_is_on_its_way_out_and_never_one_that_stays():
    names, told = signal([*"aab"]), []

    def square(name):
        told.append(name)
        return box(key=f"{name}{len(told)}", width=10, height=10, **LEAVING)

    with listed(names, square) as mounted:
        first, second = mounted.find(key="a1"), mounted.find(key="a2")
        names.set(["b"])
        mounted.advance(2)
        assert mounted.leaving() == [first, second]
        names.set([*"ba"])
        mounted.advance(2)
        assert mounted.leaving() == [second] and first in mounted.children(mounted.children()[0])
        # The one that stays is not taken from its place by another that comes.
        names.set([*"baa"])
        mounted.advance()
        names.set([*"baaa"])
        mounted.advance(12)
        assert [thing.key for thing in mounted.children(mounted.children()[0])] == ["b3", "a1", "a2", "a4"]


def test_a_live_value_of_one_of_two_equal_rows_rests_from_the_change_that_leaves_that_one_out():
    letters, asked = signal([*"aba"]), []

    def letter(name):
        number = len(asked)
        asked.append(0)

        def look():
            letters()
            asked[number] += 1
            return name
        return text(computed(look), key=str(number), **LEAVING)

    with listed(letters, letter) as mounted:
        asked[:] = [0, 0, 0]
        letters.set([*"ba"])
        mounted.advance()
        assert asked == [0, 1, 1] and [thing.key for thing in mounted.leaving()] == ["0"]


# -- the list that is empty -------------------------------------------------------------------


def nobody(told, **declared):
    """A fallback that notes when its body runs, when its frame function does and when it ends."""
    def fallback():
        return noting(told, **declared)("nobody")
    return fallback


@pytest.mark.parametrize("empty", [[], None, {}, ()])
def test_the_fallback_of_a_list_is_there_while_that_is_empty_and_its_body_runs_each_time_it_comes_to_be(empty):
    names, told = signal(empty), []
    with mount(lambda: box(each(names, noting(told), fallback=nobody(told))), **SMALL) as mounted:
        assert told == [("made", "nobody"), ("nobody", 0, 0)] and mounted.find(key="nobody")
        told.clear()
        names.set(["a"])
        mounted.advance()
        assert told == [("made", "a"), ("a", 0.1, 0), ("ended", "nobody")] and not mounted.find_all(key="nobody")
        told.clear()
        names.set(["a", "b"])
        mounted.advance()
        assert not [what for what in told if what[1] == "nobody"]
        names.set(empty)
        told.clear()
        mounted.advance()
        assert told == [("made", "nobody"), ("nobody", 0.3, 0), ("ended", "a"), ("ended", "b")]


def test_a_fallback_leaves_with_its_ending_style_beside_the_first_row_and_its_cleanup_runs_as_it_has_gone():
    names, told = signal([]), []
    with mount(lambda: box(each(names, noting(told), fallback=nobody(told, **LEAVING))), **SMALL) as mounted:
        gone = mounted.find(key="nobody")
        names.set(["a"])
        mounted.advance(5)
        assert mounted.find(key="a") and mounted.leaving() == [gone] and ("ended", "nobody") not in told
        assert [what for what in told if what[0] == "nobody"] == [("nobody", 0, 0)]
        mounted.advance(6)
        assert told.count(("ended", "nobody")) == 1 and mounted.leaving() == []


def test_a_list_emptied_while_its_fallback_still_leaves_has_the_same_one_back():
    names, told = signal([]), []
    with mount(lambda: box(each(names, noting(told), fallback=nobody(told, **LEAVING))), **SMALL) as mounted:
        had = mounted.find(key="nobody")
        names.set(["a"])
        mounted.advance(3)
        names.set([])
        mounted.advance(12)
        assert mounted.find(key="nobody") is had
        assert told.count(("made", "nobody")) == 1 and ("ended", "nobody") not in told


def test_a_list_that_is_refused_is_not_an_empty_one_and_brings_no_fallback():
    names, told = signal(["a"]), []
    with mount(lambda: box(each(names, noting(told), fallback=nobody(told))), **SMALL) as mounted:
        for wrong in ([["a"]], 7):
            names.set(wrong)
            with pytest.raises(TypeError):
                mounted.advance()
        mounted.advance()
        assert ("made", "nobody") not in told


# -- a condition ------------------------------------------------------------------------------


def test_a_condition_runs_its_component_and_its_fallback_each_time_it_turns():
    level, ran = signal(0), []

    def shown(name):
        def component():
            ran.append(name)
            on_cleanup(lambda: ran.append(f"{name} ended"))
            return text(name, key=name)
        return component

    with mount(lambda: box(when(level, shown("open"), fallback=shown("closed"))), **SMALL) as mounted:
        assert ran == ["closed"] and mounted.find("closed") and not mounted.find_all("open")
        for now, ran_by_then in ((0.0, []), (3, ["open", "closed ended"]), (4, []), (0, ["closed", "open ended"])):
            level.set(now)
            ran.clear()
            mounted.advance()
            assert ran == ran_by_then
            assert len(mounted.find_all("open")) == bool(now) and len(mounted.find_all("closed")) == (not now)


def test_a_condition_that_turns_back_while_its_panel_leaves_shows_the_panel_it_had():
    is_open, ran = signal(True), []

    def panel():
        ran.append("panel")
        return box(key="panel", **LEAVING)

    with mount(lambda: box(when(is_open, panel, fallback=lambda: box(key="closed", **LEAVING))), **SMALL) as mounted:
        shown = mounted.find(key="panel")
        is_open.set(False)
        mounted.advance()
        # The one leaves while the other is there.
        assert shown.shape and not mounted.find_all(key="panel") and mounted.find(key="closed")
        is_open.set(True)
        mounted.advance()
        assert mounted.find(key="panel") is shown and ran == ["panel"]


# -- a thing that is held again ------------------------------------------------------------------


def fold(is_open, *children, **declared):
    """A wrapper that shows what it is given while a signal is true."""
    return box(when(is_open, lambda: box(*children, key="open", **declared)), key="fold")


@pytest.mark.parametrize("declared", [{}, LEAVING])
def test_a_wrapper_opened_closed_and_opened_again_shows_the_same_things_with_what_was_assigned_meanwhile(declared):
    is_open, made, ran = signal(True), {}, []

    def page():
        for name in "ab":
            made[name] = box(key=name, width=10, height=10, background="#ff0000")
        use_frame(lambda frame: ran.append(1))
        return column(fold(is_open, *made.values(), **declared), background="#000000")

    with mount(page, pixel_ratio=1, **SMALL) as mounted:
        for turn in range(1, 4):
            is_open.set(False)
            mounted.advance(12)
            assert not mounted.find_all(key="a") and mounted.children(mounted.find(key="fold")) == []
            made["b"].width = 10 * turn + 10
            is_open.set(True)
            mounted.advance(12)
            assert mounted.children(mounted.find(key="open")) == [made["a"], made["b"]]
            assert made["b"].bounds == (0, 10, 10 * turn + 10, 10) and mounted.image().pixel(10 * turn + 5, 15) == RED


def test_what_is_in_a_wrapper_goes_on_and_a_list_among_it_is_up_to_date_as_it_opens():
    is_open, names, told = signal(True), signal(["a"]), []
    with mount(lambda: fold(is_open, each(names, noting(told)), text("words")), **SMALL) as mounted:
        first = mounted.find(key="a")
        is_open.set(False)
        mounted.advance()
        names.set(["b", "a"])
        mounted.advance()
        is_open.set(True)
        mounted.advance()
        inside, = mounted.children(mounted.find(key="fold"))
        assert mounted.children(inside) == [mounted.find(key="b"), first, mounted.find("words")]
        assert [what for what in told if what[0] in ("made", "ended")] == [("made", "a"), ("made", "b")]


def test_a_list_given_to_a_shut_wrapper_has_rows_that_run_and_one_made_inside_the_condition_has_none_until_it_opens():
    is_open, names, given, inside = signal(False), signal(["a"]), [], []

    def page():
        return row(fold(is_open, each(names, noting(given))), when(is_open, lambda: box(each(names, noting(inside)))))

    with mount(page, **SMALL) as mounted:
        names.set(["b"])
        mounted.advance(2)
        assert given == [("made", "a"), ("a", 0.0, 0.0), ("made", "b"), ("b", 0.1, 0.0), ("ended", "a"),
                         ("b", 0.2, 0.1)] and not inside
        for _ in range(2):
            inside.clear()
            is_open.set(True)
            mounted.advance()
            assert inside[0] == ("made", "b") and len(mounted.find_all(key="b")) == 2
            is_open.set(False)
            mounted.advance()
            assert inside[-1] == ("ended", "b") and not mounted.find_all(key="b")
        assert [what for what in given if "made" in what] == [("made", "a"), ("made", "b")]


def test_the_two_sides_of_a_condition_may_hold_the_same_things_in_turn():
    is_wide = signal(True)

    def page():
        made.extend(box(key=name, width=10, height=10) for name in "ab")
        return box(when(is_wide, lambda: row(*made, key="wide"), fallback=lambda: column(*made, key="tall")))

    made = []
    with mount(page, **SMALL) as mounted:
        for wide in (False, True, False, True):
            is_wide.set(wide)
            mounted.advance()
            holder = mounted.find(key="wide" if wide else "tall")
            assert mounted.children(holder) == made and made[1].bounds == ((10, 0, 10, 10) if wide else (0, 10, 10, 10))


def test_a_side_on_its_way_out_is_seen_as_it_was_while_the_other_holds_its_things_and_has_them_again_as_it_turns_back():
    is_wide, made = signal(True), []

    def page():
        made.append(box(key="a", width=10, height=10, background="#ff0000"))
        return column(when(is_wide, lambda: row(*made, key="wide", **LEAVING),
                           fallback=lambda: column(*made, key="tall", padding_left=30)), background="#000000")

    with mount(page, pixel_ratio=1, **SMALL) as mounted:
        wide = mounted.find(key="wide")
        is_wide.set(False)
        mounted.advance(2)
        assert mounted.leaving() == [wide] and mounted.children(mounted.find(key="tall")) == made
        assert 0 < mounted.image().pixel(5, 5)[0] < 255 and mounted.image().pixel(35, 15) == RED
        is_wide.set(True)
        mounted.advance(12)
        assert mounted.find(key="wide") is wide and mounted.children(wide) == made and mounted.image().pixel(5, 5) == RED


def test_two_wrappers_open_at_one_time_are_refused_the_same_thing_and_one_after_the_other_are_not():
    which = signal("one")

    def page():
        shared = box(key="shared", width=10, height=10)
        return box(*(box(when(computed(lambda name=name: which() in (name, "both")), lambda: box(shared)), key=name)
                     for name in ("one", "other")))

    with mount(page, **SMALL) as mounted:
        for name in ("other", "one", "other"):
            which.set(name)
            mounted.advance()
            inside, = mounted.children(mounted.find(key=name))
            assert mounted.children(inside) == [mounted.find(key="shared")]
        which.set("both")
        with pytest.raises(ValueError, match="<box key='shared'.* is given to <box .*, and stands in another already.*call its component again"):
            mounted.advance()
        mounted.advance()
        assert mounted.find(key="shared")


@pytest.mark.parametrize("order", [["b", "a"], ["a", "b"]])
def test_a_row_that_turns_back_has_its_things_still_and_a_new_one_of_the_same_change_is_refused_them(order):
    names, made = signal(["a"]), []

    def page():
        made.append(box(key="shared", width=10, height=10))
        return column(each(names, lambda name: box(*made, key=name, **LEAVING)), key="page")

    with mount(page, **SMALL) as mounted:
        first = mounted.find(key="a")
        names.set([])
        mounted.advance(2)
        names.set(order)
        with pytest.raises(ValueError, match="stands in another already"):
            mounted.advance()
        for _ in range(12):
            mounted.advance()
            assert mounted.children(mounted.find(key="page")) == [first] and mounted.children(first) == made
            assert "row 'b' of each(" in mounted._live.error and "stands in another already" in mounted._live.error


@pytest.mark.parametrize("declared", [{}, LEAVING])
@pytest.mark.parametrize("sides", [("left", "right"), ("right", "left")])
def test_a_row_refused_a_thing_another_holds_is_made_in_the_frame_that_lets_go_of_it(declared, sides):
    lists, ran = {"left": signal(["card", "a"]), "right": signal(["b"])}, []

    def page():
        cards = {name: text(name) for name in ("card", "a", "b")}

        def shown(name):
            ran.append(name)
            return box(cards[name], key=name, **declared)
        return row(*(box(each(lists[side], shown), key=side) for side in sides))

    with mount(page, **SMALL) as mounted:
        for giving, taking in (("left", "right"), ("right", "left"), ("left", "right")):
            lists[taking].set([*lists[taking](), "card"])
            with pytest.raises(ValueError, match="stands in another already"):
                mounted.advance()
            mounted.advance(3)
            assert "stands in another already" in mounted._live.error and mounted.find("card").bounds
            ran.clear()
            lists[giving].set([name for name in lists[giving]() if name != "card"])
            mounted.advance()
            held, = [holder for holder in mounted.children(mounted.find(key=taking)) if holder.key == "card"]
            assert mounted.children(held) == [mounted.find("card")] and ran == ["card"]
            # What let go of it has gone by then.
            mounted.advance(12)
            assert mounted._live.error is None


def test_a_row_waits_for_a_thing_that_is_held_in_a_row_inside_another():
    outer, inner, second = signal(["o"]), signal(["i"]), signal(False)

    def page():
        shared = box(key="shared", width=10, height=10)
        return box(box(when(second, lambda: box(shared)), key="other"),
                   each(outer, lambda _: box(each(inner, lambda _: box(shared)))))

    for lets_go, comes_back in ((outer, ["o"]), (inner, ["i"])):
        with mount(page, **SMALL) as mounted:
            second.set(True)
            with pytest.raises(ValueError, match="stands in another already"):
                mounted.advance()
            lets_go.set([])
            mounted.advance()
            inside, = mounted.children(mounted.find(key="other"))
            assert mounted.children(inside) == [mounted.find(key="shared")]
            second.set(False)
            lets_go.set(comes_back)
            mounted.advance()
            assert mounted.find(key="shared") and not mounted.children(mounted.find(key="other"))


def test_a_panel_that_turns_back_while_another_has_its_thing_is_named_until_it_has_that_again():
    first, second = signal(True), signal(False)

    def page():
        shared = box(key="shared", width=10, height=10)
        return row(*(box(when(is_open, lambda: box(shared, **LEAVING)), key=name)
                     for is_open, name in ((first, "one"), (second, "other"))))

    with mount(page, **SMALL) as mounted:
        first.set(False)
        second.set(True)
        mounted.advance(2)
        first.set(True)
        with pytest.raises(ValueError, match="is shown in two places"):
            mounted.advance()
        for _ in range(10):
            mounted.advance()
            assert mounted.children(mounted.find(key="one")) == [] and mounted.children(mounted.find(key="other"))
            assert "is shown in two places" in mounted._live.error and "raised for the row of when(" in mounted._live.error
        second.set(False)
        mounted.advance()
        inside, = mounted.children(mounted.find(key="one"))
        assert mounted.children(inside) == [mounted.find(key="shared")] and mounted._live.error is None


def test_a_thing_whose_holder_failed_may_be_held_by_the_next():
    wrong, names = [True], signal([])

    def page():
        shared = box(key="shared")

        def holds(name):
            held = box(shared)
            if wrong.pop() if wrong else False:
                raise ValueError("not this time")
            return held
        return box(each(names, holds))

    with mount(page, **SMALL) as mounted:
        names.set(["a"])
        with pytest.raises(ValueError, match="not this time"):
            mounted.advance()
        names.set(["b"])
        mounted.advance()
        assert mounted.find(key="shared")


# -- refused ------------------------------------------------------------------------------------


@pytest.mark.parametrize("wrong, says, kept", [
    ([["b"], "a", "b", "a"], r"\['b'\] cannot be hashed", "ab"), (["b", ["b"], "b"], r"\['b'\] cannot be hashed", "b"),
    (["a", ["b"]], r"\['b'\] cannot be hashed", "a"), ("ab", "it is one text", "ab"),
])
def test_a_list_that_is_refused_keeps_the_rows_it_still_lists_and_is_read_again_once_it_has_changed(wrong, says, kept):
    names, told = signal(["a", "b"]), []
    with listed(names, noting(told)) as mounted:
        told.clear()
        names.set(wrong)
        with pytest.raises((TypeError, ValueError), match=says):
            mounted.advance()
        # None is made, and the rows before it go on where it has their items.
        assert told == [*((name, 0.1, 0.1) for name in kept), *(("ended", name) for name in "ab" if name not in kept)]
        told.clear()
        mounted.advance()
        assert told == [(name, 0.2, 0.1) for name in kept]
        told.clear()
        names.set(["b", "c"])
        mounted.advance()
        assert [what for what in told if what[0] in ("made", "ended")] == [
            *(("made", name) for name in "bc" if name not in kept), *(("ended", name) for name in "a" if name in kept)]


@pytest.mark.parametrize("after, says", [({"b": 2}, "the mistake in b"), ({"b": 2, "c": 2}, "the mistake in b"),
                                         ({}, "cannot be hashed")])
def test_a_row_whose_item_is_gone_rests_though_the_list_is_refused_or_another_component_raises(after, says):
    data, more, asked = signal({"a": 1}), signal([]), []

    def look(name):
        asked.append(name)
        return data()[name]

    def component(name):
        if name == "b":
            raise ValueError("the mistake in b")
        square = box(text(computed(lambda: str(look(name)))), key=name, width=10, height=10, **LEAVING)
        use_frame(lambda frame: look(name))
        return square

    with listed(computed(lambda: [*data(), *more()]), component) as mounted:
        asked.clear()
        data.set(after)
        more.set([] if after else ["c", ["c"]])
        with pytest.raises((ValueError, TypeError), match=says):
            mounted.advance()
        # Nothing more is raised, and the row that was there leaves as any does.
        mounted.advance()
        assert not mounted.find_all(key="a") and [thing.key for thing in mounted.leaving()] == ["a"]
        assert "a" not in asked
        data.set({"a": 5})
        more.set([])
        mounted.advance()
        assert mounted.find(key="a") and "a" in asked


# -- a row whose component raises ----------------------------------------------------------------


def failing(ran, wrong=("bad",)):
    """A component that notes what it is given and raises for some of it."""
    def star(name, place):
        ran.append(name)
        if name in wrong:
            raise ValueError(f"no star is called {name}")
        return box(key=name, width=10, height=10, translate_x=computed(lambda: 10 * place()), background="#ff0000")
    return star


def test_a_row_whose_component_raises_keeps_no_other_out_and_is_named_with_its_line_for_as_long_as_it_is_listed():
    names, ran, reports = signal(["a"]), [], []
    star = failing(ran)
    live = Live(sketch=sketch(size=(60, 30), fps=10)(lambda: column(each(names, star), background="#000000")),
                target="cpu", pixel_ratio=1, report=reports.append)
    assert live.step(0.1) and live.error is None
    names.set(["a", "bad", "c"])
    picture = live.step(0.1)
    assert picture is not None and [picture.image().pixel(x, y) for x, y in ((5, 5), (25, 15), (15, 15))] == [RED, RED, BLACK]
    for _ in range(10):
        live.step(0.1)
    where = f'line {star.__code__.co_firstlineno + 3}, in star'
    for said in (live.error, live.status()["error"], *reports):
        assert "row 'bad' of each(" in said and "no star is called bad" in said and where in said and "/signals/" not in said
    # It ran once, and is told once: the list has not changed.
    assert len(reports) == 1 and ran == ["a", "bad", "c"]
    names.set(["a", "c"])
    live.step(0.1)
    live.step(0.1)
    assert live.error is None and len(reports) == 1


@pytest.mark.parametrize("answer, says", [
    (lambda: {"name": "bad"}, "a dict or a set holds nothing in an order"), (lambda: [text("bad"), text], "call it"),
    (lambda: object(), "a child is an element, text or a list of them"),
    (lambda: (text(letter) for letter in "bad"), "return a list of the things, and do not yield them"),
])
def test_a_row_that_answers_what_is_no_child_keeps_no_other_out_and_is_named_for_as_long_as_it_is_listed(answer, says):
    names, told, reports = signal(["a"]), [], []

    def star(name):
        shown = noting(told)(name)
        return answer() if name == "bad" else shown

    live = Live(sketch=sketch(size=(60, 30), fps=10)(lambda: column(each(names, star), key="page")), target="cpu",
                report=reports.append)
    live.step(0.1)
    names.set(["a", "bad", "c"])
    for _ in range(10):
        live.step(0.1)
        assert [row.key for row in live.session.context.tree.find("page").children] == ["a", "c"]
        assert says in live.error and "answered by the component of row 'bad' of each(" in live.error
        assert f"it is written here:\n  File \"{__file__}\", line {star.__code__.co_firstlineno}, in star\n" in live.error
    assert len(reports) == 1 and says in reports[0] and ("ended", "bad") in told and "bad" not in {what[0] for what in told}
    names.set(["a", "c"])
    live.step(0.1)
    live.step(0.1)
    assert live.error is None and len(reports) == 1


def words(live):
    """What the rows of the element known as "page" show, but for the time that is the last there."""
    return [row.shows for row in live.session.context.tree.find("page").children[:-1]]


def test_a_new_row_whose_live_value_raises_is_left_out_alone_and_is_named_until_that_can_be_worked_out():
    names, cities, reports = signal(["a"]), signal({"a": "Rome", "c": "Oslo"}), []
    live = Live(sketch=sketch(size=(200, 90), fps=10)(
        lambda: column(each(names, lambda name: text(computed(lambda: cities()[name]))), text(use_time()), key="page")),
        target="cpu", report=reports.append)
    live.step(0.1)
    names.set(["a", "bad", "c"])
    for _ in range(10):
        live.step(0.1)
        assert words(live) == ["Rome", "Oslo"]
        assert "row 'bad' of each(" in live.error and "KeyError: 'bad'" in live.error and live.status()["error"] == live.error
    assert len(reports) == 1 and reports[0].startswith("making a row failed:")
    cities.set({**cities(), "bad": "Bergen"})
    live.step(0.1)
    assert words(live) == ["Rome", "Bergen", "Oslo"]
    live.step(0.1)
    assert live.error is None and len(reports) == 1


def test_a_new_row_with_a_value_that_the_layout_refuses_is_left_out_alone_and_is_named_for_as_long_as_it_is_listed():
    names, reports = signal(["a", "b"]), []
    live = Live(sketch=sketch(size=(200, 90), fps=10)(
        lambda: column(each(names, lambda name: text(name, width="wide" if name == "bad" else 20)), text(use_time()), key="page")),
        target="cpu", report=reports.append)
    live.step(0.1)
    names.set(["a", "bad", "c"])
    for _ in range(10):
        live.step(0.1)
        assert words(live) == ["a", "c"]
        assert "row 'bad' of each(" in live.error and "'wide' is not a value of 'width'" in live.error
    assert len(reports) == 1
    names.set(["a", "c"])
    live.step(0.1)
    live.step(0.1)
    assert words(live) == ["a", "c"] and live.error is None and len(reports) == 1


def test_every_new_row_that_is_refused_is_left_out_however_deep_and_each_is_named():
    outer, inner, wrong = signal([]), signal([1]), signal({"b", 2})

    def value(name):
        def worked_out():
            if name in wrong():
                raise LookupError(f"nothing for {name}")
            return str(name)
        return computed(worked_out)

    def group(name):
        return row(text(value(name)), each(inner, lambda number: text(value(number))), key=name)

    with mount(lambda: column(each(outer, group), key="page"), **SMALL) as page:
        outer.set(["a", "b", "c"])
        with pytest.raises(RuntimeError, match="nothing for b"):
            page.advance()
        assert [thing.key for thing in page.children(page.find(key="page"))] == ["a", "c"]
        inner.set([1, 2, 3])
        with pytest.raises(RuntimeError, match="nothing for 2"):
            page.advance()
        assert [len(page.children(page.find(key=name))) for name in "ac"] == [3, 3]
        wrong.set({2})
        # What is in b is told of now that it is shown.
        with pytest.raises(RuntimeError, match="nothing for 2"):
            page.advance()
        assert [len(page.children(page.find(key=name))) for name in "abc"] == [3, 3, 3]
        wrong.set(set())
        page.advance()
        assert [len(page.children(page.find(key=name))) for name in "abc"] == [4, 4, 4] and page._live.error is None


def test_what_goes_as_a_refused_row_comes_goes_all_the_same_and_the_others_keep_their_motion():
    names = signal(["a", "b"])

    def star(name):
        shown = box(key=name, width=10, height=10, translate_x=computed(lambda: {"bad": None}.get(name, 5) + 1),
                    transition="opacity 1s linear", ending_style={"opacity": 0}, starting_style={"opacity": 0})
        return shown

    with listed(names, star) as page:
        page.advance(3)
        first = page.find(key="a")
        shown = first.computed_style.opacity
        names.set(["bad", "a"])
        with pytest.raises(RuntimeError, match="NoneType"):
            page.advance()
        assert page.find(key="a") is first and page.leaving()
        assert first.computed_style.opacity == pytest.approx(shown + 0.1, abs=0.02)
        page.advance(seconds=1.1)
        assert page.leaving() == [] and first.computed_style.opacity == 1


def test_a_row_that_is_left_out_rests_with_all_it_gave_until_it_is_shown():
    names, cities, told = signal(["a"]), signal({"a": 1}), []

    def star(name):
        shown = box(width=computed(lambda: 10 * cities()[name]), height=5)
        use_frame(lambda frame: told.append(("frame", name, shown.bounds.width)))
        on_mount(lambda: told.append(("mounted", name, shown.bounds.width)))
        effect(cities, lambda: told.append(("effect", name)), defer=True)
        on_cleanup(lambda: told.append(("ended", name)))
        return shown

    with listed(names, star) as page:
        names.set(["a", "b"])
        with pytest.raises(RuntimeError, match="KeyError: 'b'"):
            page.advance()
        page.advance(3)
        assert {name for _, name, *_ in told} == {"a"}
        told.clear()
        cities.set({"a": 1, "b": 3})
        page.advance()
        assert [what for what in told if what[1] == "b"] == [("frame", "b", 30), ("mounted", "b", 30)]
        page.advance()
        assert told[-1] == ("frame", "b", 30)
        names.set(["a"])
        page.advance()
        assert told[-1] == ("ended", "b")


def test_a_row_in_one_that_turns_back_is_left_out_by_itself_where_it_cannot_be_shown_any_more():
    is_open, cities = signal(True), signal({"a": "Rome", "b": "Oslo"})

    def panel():
        return column(each(["a", "b"], lambda name: text(computed(lambda: cities()[name]))), key="panel",
                      transition="opacity 1s linear", ending_style={"opacity": 0})

    with mount(lambda: box(when(is_open, panel)), **SMALL) as page:
        is_open.set(False)
        page.advance(2)
        cities.set({"b": "Oslo"})
        is_open.set(True)
        with pytest.raises(RuntimeError, match="KeyError: 'a'"):
            page.advance()
        assert page.leaving() == [] and len(page.children(page.find(key="panel"))) == 1 and page.find("Oslo")
        cities.set({"a": "Bergen", "b": "Oslo"})
        page.advance()
        assert page.children(page.find(key="panel")) == [page.find("Bergen"), page.find("Oslo")]


def test_a_sketch_does_not_start_with_a_row_that_cannot_be_shown():
    with pytest.raises(RuntimeError, match="KeyError: 'b'") as raised:
        with listed(signal(["a", "b"]), lambda name: text(computed(lambda: {"a": "Rome"}[name]))):
            pass
    assert any("row 'b' of each(" in note for note in raised.value.__notes__)


def test_pages_whose_rows_are_refused_at_random_are_as_ones_made_afresh():
    dice = random.Random(3)
    items = [*"abcdef"]

    def page_of(names, wrong):
        def star(name):
            return box(width=computed(lambda: "wide" if name in wrong() else 3 * (1 + items.index(name))), height=6,
                       background="#ff0000" if name in "ace" else "#00ff00", margin=1)
        return lambda: column(each(names, star), background="#000000")

    for _ in range(12):
        names, wrong = signal(["a"]), signal(frozenset())
        with mount(page_of(names, wrong), **SMALL) as page:
            for _ in range(12):
                # A row that stands goes on as it was where its value is refused, so only one that is not there is made wrong.
                now = names()
                wrong.set(frozenset(name for name in items if name not in now and dice.random() < 0.4)
                          | {name for name in wrong() if name in now and dice.random() < 0.7})
                names.set(dice.sample(items, dice.randrange(6)))
                with contextlib.suppress(ValueError):
                    page.advance()
                with mount(page_of(signal([name for name in names() if name not in wrong()]), signal(frozenset())), **SMALL) as fresh:
                    assert page.image() == fresh.image(), (names(), wrong())


def test_a_row_kept_out_since_its_thing_stands_elsewhere_is_told_of_until_it_has_that():
    left, right = signal(["card"]), signal([])

    def page():
        cards = {"card": text("card")}
        return row(box(each(left, cards.get), key="left"), box(each(right, cards.get), key="right"))

    with mount(page, **SMALL) as mounted:
        right.set(["card"])
        with pytest.raises(ValueError, match="is shown in two places"):
            mounted.advance()
        for _ in range(10):
            mounted.advance()
            assert "is shown in two places" in mounted._live.error
            assert "raised for row 'card' of each(Signal(['card']), get), which is left out" in mounted._live.error
        left.set([])
        mounted.advance()
        assert mounted.children(mounted.find(key="right")) == [mounted.find("card")] and mounted._live.error is None


def test_a_row_that_failed_is_tried_again_as_the_list_changes_and_told_of_again_only_where_it_says_another_thing():
    names, ran, wrong, reports = signal([]), [], ["bad", "worse"], []
    live = Live(sketch=sketch(size=(60, 30), fps=10)(lambda: column(each(names, failing(ran, wrong)))),
                target="cpu", report=reports.append)
    live.step(0.1)
    for listed_now, told in ((["bad"], 1), (["a", "bad"], 1), (["bad", "worse"], 2), (["worse"], 2), (["worse", "b"], 2)):
        names.set(listed_now)
        live.step(0.1)
        assert len(reports) == told and [f"called {name}" in live.error for name in ("bad", "worse")] == [
            name in listed_now for name in ("bad", "worse")], listed_now
    assert "no star is called worse" in reports[1]
    wrong.clear()
    names.set(["worse", "c"])
    live.step(0.1)
    assert live.error is None and ran[-2:] == ["worse", "c"] and live.session.context.tree.find("worse")


def _yields(name):
    yield text(name)


def _late(name, passed=itertools.count()):
    raise ValueError(f"no star yet, the {next(passed)}th time")


@pytest.mark.parametrize("bad", [_yields, lambda name: lambda: text(name), _late, lambda name: {}[name]])
@pytest.mark.parametrize("fallback", [False, True])
def test_a_row_that_failed_is_run_and_told_once_though_an_equal_list_is_written_in_every_frame(bad, fallback):
    names, ran, reports = signal(["a"]), [], []

    def star(name="bad"):
        ran.append(name)
        return bad(name) if name == "bad" else text(name)

    def page():
        @use_frame
        def told(frame):
            if frame.time > 0.15:
                names.set([] if fallback else ["a", "bad", "c"])
        return column(each(names, star, fallback=star))

    live = Live(sketch=sketch(size=(60, 30), fps=10)(page), target="cpu", report=reports.append)
    for _ in range(10):
        live.step(0.1)
    assert ran == (["a", "bad"] if fallback else ["a", "bad", "c"]) and len(reports) == 1 and live.error == reports[0]


def test_a_row_that_failed_says_the_same_as_its_list_changes_though_its_error_shows_where_a_value_lies():
    names, reports = signal([]), []
    live = Live(sketch=sketch(size=(60, 30), fps=10)(lambda: column(each(names, lambda name: _yields(name) if name == "bad" else text(name)))),
                target="cpu", report=reports.append)
    kept = []
    for turn in range(6):
        live.step(0.1)
        kept.append(object())
        names.set(["bad", turn])
    assert len(reports) == 1 and "generator object _yields at 0x" in live.error


def test_a_component_that_raised_is_run_again_as_what_it_may_have_looked_at_in_the_list_or_the_condition_is_another():
    class Disc:
        size = 0

    disc, cities, discs = Disc(), signal({}), signal([], equals=False)
    ran = []

    def city(name):
        ran.append(name)
        return text(cities.peek()[name].upper())

    def page():
        return row(each(cities, city), when(cities, lambda: city("b")), each(discs, lambda disc: text(f"{12 // disc.size}")))

    with mount(page, **SMALL) as mounted:
        for name in ("a", "a", "b"):
            cities.set({name: None})
            with pytest.raises(AttributeError) if len(ran) < 2 or name == "b" else contextlib.nullcontext():
                mounted.advance()
        discs.set([disc])
        with pytest.raises(ZeroDivisionError):
            mounted.advance()
        assert ran == ["a", "b", "b", "b"]
        # The keys of the dictionary, whether that holds and what is in the list are as they were.
        cities.set({"b": "Oslo"})
        disc.size = 4
        discs.set(discs())
        mounted.advance()
        assert len(mounted.find_all("OSLO")) == 2 and mounted.find("3") and mounted._live.error is None


def test_a_row_waits_for_the_thing_another_holds_though_its_list_is_written_in_every_frame():
    left, right, ran = signal(["card"]), signal([]), []

    def page():
        card = text("card")

        def side(name):
            ran.append(name)
            return box(card)

        @use_frame
        def told(frame):
            if frame.time > 0.15:
                right.set(["card"])
        return row(box(each(left, side), key="left"), box(each(right, side), key="right"))

    with mount(page, **SMALL) as mounted:
        with pytest.raises(ValueError, match="stands in another already"):
            mounted.advance(3)
        mounted.advance(4)
        assert len(ran) == 2
        left.set([])
        mounted.advance()
        assert mounted.children(mounted.find(key="right")) and len(ran) == 3 and mounted._live.error is None


@pytest.mark.parametrize("wrong", [
    lambda shared: 1 / 0, lambda shared: {}, lambda shared: box(shared), lambda shared: text(computed(lambda: {}["bad"])),
])
def test_a_list_that_goes_on_changing_beside_a_row_that_cannot_be_there_keeps_nothing_of_those_that_have_gone(wrong):
    names, made = signal([]), []

    class Kept:
        pass

    def page():
        shared = text("shared")

        def component(name):
            kept = Kept()
            made.append(weakref.ref(kept))
            on_cleanup(lambda: kept)
            return wrong(shared) if name == "bad" else text(name)
        return column(box(shared), each(names, component))

    with mount(page, **SMALL) as mounted:
        for turn in range(12):
            names.set(["bad", str(turn)])
            try:
                mounted.advance()
            except Exception:
                pass
        assert mounted._live.error is not None
        gc.collect()
        assert len(made) > 12 and sum(kept() is not None for kept in made) <= 4


def test_a_test_is_told_once_of_a_row_that_failed_and_goes_on_with_the_others():
    names, ran = signal(["a"]), []
    with listed(names, failing(ran, ("bad", "worse"))) as mounted:
        names.set(["bad", "c", "worse"])
        with pytest.raises(ValueError, match="no star is called bad") as raised:
            mounted.advance()
        assert raised.value.__notes__[0].startswith("raised by the component of row 'bad' of each(")
        assert raised.value.__notes__[1].startswith("and ValueError: no star is called worse\nraised here:\n")
        mounted.advance(10)
        page, = mounted.children()
        # Its place is kept for it.
        assert [(row.key, row.bounds[0]) for row in mounted.children(page)] == [("c", 10)]


def test_a_still_has_the_other_rows_and_warns_once_of_the_one_that_failed_at_its_line():
    ran = []
    star = failing(ran)

    def page():
        names = signal(["a"])
        use_frame(lambda frame: names.set(["a", "bad", "c"]) if frame.time else None)
        return column(each(names, star), background="#000000")

    with pytest.warns(UserWarning) as warned:
        image = Session(sketch(size=(60, 30), fps=10)(page)).render(1.0, target="cpu", pixel_ratio=1)
    one, = warned
    assert "no star is called bad" in str(one.message) and "row 'bad' of each(" in str(one.message)
    assert (one.filename, one.lineno) == (__file__, star.__code__.co_firstlineno + 3)
    assert image.pixel(25, 15) == RED


def test_a_row_that_cannot_be_shown_is_warned_of_once_at_the_line_that_raised():
    names = signal(["a"])
    session = Session(sketch(size=(60, 30), fps=10)(
        lambda: box(each(names, lambda name: text(computed(lambda: {"a": "Rome"}[name]))))))
    session.frame()
    names.set(["bad"])
    with pytest.warns(UserWarning, match="KeyError: 'bad'") as warned:
        session.frame()
        session.frame()
        session.frame()
    one, = warned
    assert one.filename == __file__


def test_a_list_that_is_refused_is_warned_of_at_the_line_it_is_made_at():
    names = signal([])
    session = Session(sketch(size=(60, 30), fps=10)(lambda: box(each(names, text))))
    session.frame()
    names.set([["a"]])
    with pytest.warns(UserWarning, match=r"cannot be hashed[^\0]*the list of each\(Signal\(\[\['a'\]\]\), text\), which is given here") as warned:
        session.frame()
        session.frame()
    one, = warned
    assert (one.filename, one.lineno) == (__file__, session.sketch.make.__code__.co_firstlineno)


def test_a_row_that_failed_in_a_row_that_leaves_is_no_longer_named_and_what_it_had_made_has_ended():
    names, inner, told, reports = signal(["a"]), signal([]), [], []

    def nested(name):
        shown = noting(told)(name)
        if name == "bad":
            raise ValueError("no such row")
        return shown

    live = Live(sketch=sketch(size=(60, 30), fps=10)(
        lambda: box(each(names, lambda name: box(each(inner, nested), key=name, **LEAVING)))), target="cpu", report=reports.append)
    live.step(0.1)
    inner.set(["bad", "b"])
    live.step(0.1)
    assert told[:2] == [("made", "bad"), ("ended", "bad")] and ("made", "b") in told and "row 'bad'" in live.error
    names.set([])
    live.step(0.1)
    live.step(0.1)
    assert live.error is None
    names.set(["a"])
    live.step(0.1)
    assert "row 'bad'" in live.error and len([what for what in told if what == ("made", "bad")]) == 1


@pytest.mark.parametrize("shown", [
    lambda names, wrong: each(names, box, fallback=wrong), lambda names, wrong: when(computed(lambda: not names()), wrong),
    lambda names, wrong: when(names, lambda: box(), fallback=wrong)])
def test_a_fallback_and_the_component_of_a_condition_that_raise_leave_the_rest_as_it_is(shown):
    names = signal(["a"])

    def wrong():
        raise ValueError("nothing to say")

    with mount(lambda: box(shown(names, wrong), each(names, lambda name: text(name), fallback=lambda: text("none"))),
               **SMALL) as mounted:
        names.set([])
        with pytest.raises(ValueError, match="nothing to say") as raised:
            mounted.advance()
        assert raised.value.__notes__[0].startswith(("raised by the component of the fallback of", "raised by the component of the row of"))
        assert mounted.find("none")
        names.set(["a"])
        mounted.advance()


def test_what_a_component_raised_is_told_before_what_a_frame_function_then_raises():
    names = signal([])

    def component(name):
        if name == "bad":
            raise ValueError("no such row")

        @use_frame
        def fails(frame):
            raise KeyError(name)
        return box()

    def page():
        return box(each(names, component), each(names, lambda name: component("good")))

    with mount(page, **SMALL) as mounted:
        names.set(["bad"])
        with pytest.raises(ValueError, match="no such row") as raised:
            mounted.advance()
        assert raised.value.__notes__[-1].startswith("and KeyError: 'good'\nraised here:\n")


def test_a_component_that_raises_as_the_sketch_starts_has_it_not_start_and_ends_what_was_made():
    ended = []

    def component(name):
        on_cleanup(lambda: ended.append(name))
        return box(width=1 / (name == "a"))

    def page():
        on_cleanup(lambda: ended.append("page"))
        return box(each(["a", "bad"], component))

    with pytest.raises(ZeroDivisionError), mount(page, **SMALL):
        pass
    assert ended == ["bad", "a", "page"]


@pytest.mark.parametrize("late", [False, True])
def test_rows_that_go_on_making_rows_are_an_error_with_a_name(late):
    names = signal([] if late else [0])

    def endless(number):
        names.set([*names(), number + 1])
        return box()

    says = r"rows go on making rows: after 100 rounds of one frame endless\(\)"
    if not late:
        with pytest.raises(RuntimeError, match=says), listed(names, endless):
            pass
        return
    with listed(names, endless) as mounted:
        names.set([0])
        with pytest.raises(RuntimeError, match=says):
            mounted.advance()
        mounted.advance()


def test_a_component_that_shows_itself_without_end_is_an_error_with_a_name():
    def nested(name):
        return box(each([name], nested))

    with pytest.raises(RuntimeError, match=r"rows go on making rows.*nested\(\)"), listed(["a"], nested):
        pass


@pytest.mark.parametrize("make, says", [
    (lambda items: text(computed(lambda: each(items, text) and "")), "each.* is called inside the function of a computed"),
    (lambda items: canvas(lambda pen: when(items, box), height=4), "when.* is called inside a drawing"),
    (lambda items: use_frame(lambda frame: each(items, text)) and box(), r"each.* is called inside a function under @use_frame"),
])
def test_a_list_or_a_condition_made_where_no_body_runs_is_refused(make, says):
    with pytest.raises(RuntimeError, match=says), mount(lambda: box(make(signal(["a"]))), **SMALL):
        pass


def test_a_live_value_is_no_component_in_a_body():
    with (pytest.raises(TypeError, match=r"whose body runs once.*lambda: text\(name\)"),
          mount(lambda: box(when(signal(True), signal("a"))))):
        pass


def test_a_signal_read_in_the_body_of_a_row_is_warned_of_once_for_all_the_rows():
    names, count = signal(["a", "b"]), signal(0)

    def named(name):
        return text(f"{name} {count()}")

    with pytest.warns(UserWarning), listed(names, named) as mounted:
        names.set(["a", "b", "c"])
        mounted.advance()
    one, = mounted.warnings
    assert "in the body of named" in str(one.message) and one.lineno == named.__code__.co_firstlineno + 1


# -- kept equals fresh ----------------------------------------------------------------------------


def test_a_list_after_any_history_shows_what_a_new_page_of_that_list_does_and_has_only_its_rows():
    def shown(names, alive):
        def square(name):
            assert name not in alive
            alive[name] = turned = box(key=name, width=10, height=4, background="#ff0000", transition="opacity 0.4s linear",
                                       starting_style={"opacity": 0}, ending_style={"opacity": 0})
            on_cleanup(lambda: alive.pop(name))

            @use_frame
            def turn(frame):
                turned.rotate = 90 * frame.time
            return turned
        return listed(names, square)

    returned = 0
    for seed in range(20):
        pick, names, alive = random.Random(seed), signal([]), {}
        with shown(names, alive) as kept:
            for _ in range(25):
                listing = list(names())
                for _ in range(pick.randrange(3)):
                    chance = pick.random()
                    if chance < 0.5:
                        name = pick.choice("abcdefgh")
                        if name not in listing:
                            listing.insert(pick.randrange(len(listing) + 1), name)
                            returned += name in alive
                    elif listing and chance < 0.8:
                        del listing[pick.randrange(len(listing))]
                    else:
                        pick.shuffle(listing)
                names.set(listing)
                kept.advance()
                page, = kept.children()
                assert [square.key for square in kept.children(page)] == listing
                assert sorted(square.key for square in [*kept.children(page), *kept.leaving()]) == sorted(alive)
            with shown(signal(names()), {}) as fresh:
                fresh.advance(25 + 7)
                kept.advance(7)
                assert bytes(kept.image().rgba8()) == bytes(fresh.image().rgba8()) and sorted(alive) == sorted(names())
    assert returned > 20


def test_a_list_of_equal_names_written_in_every_frame_runs_no_row_and_asks_for_no_picture():
    names, made = signal(["a", "b"]), []

    def page():
        @use_frame
        def told(frame):
            names.set(["a", "b"])

        return column(each(names, lambda name: made.append(name) or text(name)),
                      text(computed(lambda: ", ".join(names()))), background="#000000")

    with mount(page, **SMALL) as mounted:
        assert mounted.advance(5) == 0 and made == ["a", "b"]


def test_a_list_of_many_equal_items_after_any_history_shows_what_a_new_page_of_it_does():
    """Items come, go, change places and are all gone; some leave with a transition and are met by an equal one that is new."""
    def shown(names, alive):
        def bar(name):
            me = object()
            alive[me] = name
            on_cleanup(lambda: alive.pop(me))
            return box(width=8 * "abc".index(name) + 8, height=3, background="#ff0000", transition="opacity 0.3s linear",
                       starting_style={"opacity": 0}, ending_style={"opacity": 0} if name != "c" else None)
        return mount(lambda: column(each(names, bar, fallback=lambda: box(width=100, height=2, background="#00ff00", **LEAVING)),
                                    background="#000000"), **SMALL)

    equal = 0
    for seed in range(20):
        pick, names, alive = random.Random(seed), signal([]), {}
        with shown(names, alive) as kept:
            for _ in range(20):
                listing = list(names() or [])
                for _ in range(pick.randrange(4)):
                    chance = pick.random()
                    if chance < 0.5:
                        listing.insert(pick.randrange(len(listing) + 1), pick.choice("abc"))
                    elif listing and chance < 0.8:
                        del listing[pick.randrange(len(listing))]
                    elif chance < 0.95:
                        pick.shuffle(listing)
                    else:
                        listing = []
                equal += len(listing) - len({*listing})
                names.set(listing or pick.choice([[], None]))
                kept.advance()
                page, = kept.children()
                assert [bar.width for bar in kept.children(page)] == ([8 * "abc".index(name) + 8 for name in listing] or [100])
            with shown(signal(names()), {}) as fresh:
                fresh.advance(12)
                kept.advance(12)
                assert bytes(kept.image().rgba8()) == bytes(fresh.image().rgba8())
                assert sorted(alive.values()) == sorted(names() or [])
    assert equal > 300


def test_lists_in_wrappers_that_open_and_close_show_after_any_history_what_a_new_page_does():
    """Equal items, other orders, empty lists and their fallbacks, in folds of things that are assigned to open or shut."""
    fills = {"a": "#ff0000", "b": "#00ff00", "c": "#0000ff"}

    def shown(names, is_open, widths, made):
        def bar(name, place):
            moves = LEAVING if name == "b" else {}
            return box(height=3, background=fills[name], width=computed(lambda: 10 + 5 * place()), **moves)

        def page():
            made.extend(box(width=width, height=2, background="#ffffff") for width in widths)
            lists = [each(each_names, bar, fallback=lambda: box(width=60, height=2, background="#ffff00", **LEAVING))
                     for each_names in names]
            return column(fold(is_open[0], made[0], lists[0]), fold(is_open[1], fold(is_open[2], *made[1:], lists[1]), **LEAVING),
                          background="#000000")
        return mount(page, **SMALL)

    for seed in range(15):
        pick = random.Random(seed)
        names, is_open, made = [signal([]), signal(None)], [signal(pick.random() < 0.5) for _ in range(3)], []
        with shown(names, is_open, [20, 30, 40], made) as kept:
            for _ in range(20):
                chance = pick.random()
                if chance < 0.4:
                    changed = pick.choice(is_open)
                    changed.set(not changed.peek())
                elif chance < 0.6:
                    pick.choice(made).width = pick.randrange(5, 60)
                else:
                    listing = [name for name in pick.choice(names).peek() or [] if pick.random() < 0.7]
                    listing += pick.choices("abc", k=pick.randrange(4))
                    pick.shuffle(listing)
                    pick.choice(names).set(listing or None)
                kept.advance(pick.choice([1, 1, 4]))
            with shown([signal(each_names.peek()) for each_names in names], [signal(each_open.peek()) for each_open in is_open],
                       [thing.width for thing in made], []) as fresh:
                fresh.advance(12)
                kept.advance(12)
                assert bytes(kept.image().rgba8()) == bytes(fresh.image().rgba8()), seed


def test_a_list_that_stands_asks_for_no_picture_and_one_that_changed_does():
    names = signal(["a"])
    with listed(names, text) as mounted:
        assert mounted.advance() == 0
        names.set(["a", "b"])
        assert mounted.advance() == 1 and mounted.advance() == 0
