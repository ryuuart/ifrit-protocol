"""The one way to test a sketch: what is mounted runs as under a host, is found as the thing it is, and ends with its block."""

import gc
import re
import textwrap
import warnings
import weakref
from functools import partial
from itertools import combinations, permutations
from math import cos

import pytest
from conftest import SKETCHES

import sigil
from sigil import guest, live, on_cleanup, paths, sketch, testing, use_frame, use_time
from sigil.elements import Placed, box, canvas, column, ruby, span, text
from sigil.session import Session
from sigil.signals import computed, each, signal, when
from sigil.sketch import as_sketch, declared
from sigil.testing import mount
from sigil.world import camera, cuboid, directional_light, group, instances, scene, sphere

LEAVING = dict(transition="opacity 1s linear", ending_style={"opacity": 0})


def counter():
    """Counts two beats a second, or faster while the pointer is held down."""
    beats = signal(0)

    @use_frame(time_step=0.5)
    def beat(frame):
        beats.set(beats.peek() + (10 if frame.pointer.pressed else 1))

    return box(text(beats, " beats", classes="reading"), width=200)


# -- as under a host --------------------------------------------------------------------------


class Wall:
    """The time of day as the loop of a host reads it, which passes only as the loop sleeps."""

    def __init__(self):
        self.now = 0.0

    def perf_counter(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class Host:
    """A window for so many turns of the loop, whose pointer goes down before one of them."""

    def __init__(self, turns, pressed_before):
        self.turns, self.pressed_before = turns, pressed_before
        self.turn = self.pictures = 0

    @property
    def closed(self):
        return self.turn > self.turns

    def events(self):
        self.turn += 1
        return [{"type": "pointer", "x": 30, "y": 20, "pressed": True}] if self.turn - 1 == self.pressed_before else []

    def show(self, drawn, status):
        self.pictures += drawn is not None


def test_what_is_mounted_runs_as_under_a_host(monkeypatch):
    def noted(told):
        def page():
            told.append("body")
            time = use_time()

            def tell(name):
                return lambda frame: told.append((name, round(frame.time, 6), round(frame.delta, 6), frame.pointer))
            use_frame(time_step=0.04)(tell("stepped"))
            use_frame(tell("frame"))
            return box(box(width=computed(lambda: 10 * int(5 * time())), height=5), canvas(lambda pen: told.append("drawn")))
        return page

    hosted, tested = [], []
    monkeypatch.setattr(live, "time", Wall())
    host = Host(20, pressed_before=8)
    live.run(live.Live(sketch=as_sketch(sketch(size=(120, 60), fps=10)(noted(hosted)))), host)
    with mount(noted(tested), size=(120, 60), fps=10) as page:
        pictures = 1 + page.advance(7)
        page.pointer(30, 20, True)
        pictures += page.advance(13)
    assert tested == hosted and tested.count("body") == 1 and len(tested) > 60
    assert pictures == host.pictures < 21


def test_as_the_block_begins_every_frame_function_has_run_but_those_that_are_stepped():
    ran = []

    def page():
        use_frame(time_step=0.1)(lambda frame: ran.append("stepped"))
        use_frame(lambda frame: ran.append(frame.delta))
        return box()

    with mount(page, fps=10) as shown:
        assert ran == [0] and shown.time == 0
        shown.advance()
        assert ran == [0, "stepped", 0.1]


def test_a_press_arrives_through_the_entry_of_the_host_and_is_seen_in_the_next_frame(monkeypatch):
    delivered, told = [], []
    monkeypatch.setattr("sigil.testing._deliver", lambda *given: (delivered.append(given[1]), live._deliver(*given)))

    def page():
        use_frame(lambda frame: told.append((*frame.pointer, sorted(frame.keys.held))))
        return box()

    with mount(page) as shown:
        shown.pointer(30, 20, True)
        shown.key("a")
        assert len(told) == 1
        shown.advance()
        shown.pointer(31, 20)
        shown.key("a", False)
        shown.advance()
        shown.pointer(-5, 20, False, inside=False)
        shown.advance()
    assert [event["type"] for event in delivered] == ["pointer", "key", "pointer", "key", "pointer"]
    assert told[1:] == [(30, 20, True, True, ["a"]), (31, 20, True, True, []), (-5, 20, False, False, [])]


def test_an_advance_by_seconds_is_the_frames_that_make_them():
    told = {}

    def noting(name):
        told[name] = []

        def page():
            use_frame(lambda frame: told[name].append((frame.time, frame.delta)))
            return box(rotate=use_time())
        return page

    with mount(noting("frames"), fps=24) as frames, mount(noting("seconds"), fps=24) as seconds:
        assert frames.advance(60) == seconds.advance(seconds=0.5) + seconds.advance(seconds=2) == 60
        assert frames.time == seconds.time == 2.5
        assert told["frames"] == told["seconds"]
        # What is over is a shorter frame, and the next is a whole one from there.
        assert seconds.advance(seconds=0.1) == 3 and seconds.time == pytest.approx(2.6)
        seconds.advance()
        assert [round(delta * 24, 6) for _, delta in told["seconds"][-4:]] == [1, 1, 0.4, 1]
        frames.advance(24 * 60)
        assert frames.time == 62.5


def test_a_class_is_mounted_the_same_way():
    ended = []

    @sketch(size=(80, 40), fps=10, time_step=0.05)
    class Presses:
        def setup(self):
            self.presses = self.steps = 0

        def update(self):
            self.steps += 1
            self.presses += self.context.pointer.just_pressed

        def draw(self):
            return box(text(f"{self.presses} presses", classes="reading"), text(f"{self.steps} steps"))

        def finish(self):
            ended.append(self.steps)

    with mount(Presses) as page:
        # A press let go before the next frame is still one.
        page.pointer(10, 10, True)
        page.pointer(10, 10, False)
        assert page.advance(seconds=1) == 10
        reading = page.find("1 presses", selector="text.reading")
        assert isinstance(reading, Placed) and reading.origin[1] == 0
        assert page.find("20 steps") and page.image().width == 80
    assert ended == [20]


def test_a_sketch_read_from_its_file_and_a_function_that_is_none_are_mounted():
    with mount(sigil.load(SKETCHES / "turning_function.py"), size=(300, 200), pixel_ratio=0.5) as page:
        assert (page.image().width, page.image().height) == (150, 100)
    with mount(counter, size=(300, 200), fps=4) as page:
        page.advance(4)
        assert page.time == 1 and page.image().width == 300
    # It is the author's own function still, and not a sketch from here on.
    assert not declared(counter)


def test_the_example_of_the_module_holds():
    example = re.search(r"::\n\n(    from .*?)\n\n\S", testing.__doc__, re.S)[1]
    exec(textwrap.dedent(example), {"counter": counter})


def test_a_sketch_loaded_in_each_mount_begins_anew_and_one_loaded_once_goes_on_with_the_top_of_its_file(tmp_path):
    file = tmp_path / "counts.py"
    file.write_text(textwrap.dedent("""
        from sigil import sketch, use_frame
        from sigil.elements import box, text
        from sigil.signals import signal

        count = signal(0)

        @sketch(size=(100, 50), fps=10)
        def page():
            use_frame(lambda frame: count.set(count.peek() + 1))
            return box(text(count, " frames"))
    """), encoding="utf-8")
    shared, shown = sigil.load(file), []
    for load in (lambda: sigil.load(file), lambda: shared):
        for _ in range(2):
            with mount(load()) as page:
                page.advance(2)
                shown.append(page.words())
    assert shown == ["3 frames", "3 frames", "3 frames", "6 frames"]


# -- the end ----------------------------------------------------------------------------------


def test_the_block_ends_what_it_mounted_with_its_cleanups_run_once_also_where_it_raises():
    ended = []

    def page():
        on_cleanup(lambda: ended.append("page"))
        return box(each(["a"], lambda name: (on_cleanup(lambda: ended.append(name)), text(name))[1]))

    with mount(page) as shown:
        assert ended == []
    assert ended == ["a", "page"]
    with pytest.raises(ZeroDivisionError), mount(page):
        1 / 0
    assert ended == ["a", "page"] * 2
    for ask in (shown.advance, shown.outline, shown.image, lambda: shown.find("a"), lambda: shown.counts, lambda: shown.time,
                lambda: shown.pointer(1, 1), lambda: shown.key("a"), shown.children):
        with pytest.raises(RuntimeError, match="is over, and what it mounted has ended"):
            ask()


def test_an_error_in_a_cleanup_is_raised_and_hides_none_that_the_block_raised():
    def page():
        on_cleanup(lambda: 1 / 0)
        return box()

    with pytest.raises(ZeroDivisionError), mount(page):
        pass
    with pytest.raises(KeyError, match="mine") as raised, mount(page):
        raise KeyError("mine")
    assert raised.value.__notes__ == ["ending what was mounted, ZeroDivisionError: division by zero"]


def test_nothing_is_left_open_or_kept_or_followed_after_a_hundred_mounts(needs_device):
    level, kept, ran = signal(1), [], []

    class Held:
        pass

    def page():
        """Of which only some have a scene, whose renderer is dear to begin."""
        held, square = Held(), box(width=level, height=10)
        kept.extend((weakref.ref(held), weakref.ref(square)))
        use_frame(lambda frame: held)
        return box(square, canvas(lambda pen: ran.append(level()), height=5), scene(cuboid(level, 1, 1), camera(), height=20) if number % 20 == 0 else None,
                   each([1, 2], lambda number: text(computed(lambda: level() * number))))

    def standing():
        gc.collect()
        return (sum(type(each) in (Session, live.Live) or isinstance(each, live.Live) for each in gc.get_objects()),
                gc.get_threshold(), guest._open, list(warnings.filters), warnings.showwarning)

    before = standing()
    for number in range(100):
        with mount(page) as shown:
            level.set(level.peek() + 1)
            shown.advance()
    assert standing() == before and all(each() is None for each in kept) and len(kept) == 200
    # What it followed is written, and nothing hears of it.
    ran.clear()
    level.set(5)
    assert ran == [] and not level._readers


# -- what is found ----------------------------------------------------------------------------


def test_what_is_found_is_the_thing_itself_to_be_assigned_to_and_measured(needs_device):
    made = {}

    def page():
        made["words"], made["square"] = text("hello", key="words"), box(width=20, height=20, classes="square")
        made["ball"] = sphere(1, key="ball")
        return column(made["words"], made["square"], scene(group(made["ball"]), camera(), height=20), background="#000000")

    with mount(page, size=(60, 80)) as shown:
        assert shown.find("hello") is shown.find(key="words") is made["words"]
        assert shown.find(key="ball") is made["ball"]
        square = shown.find(selector=".square")
        assert square is made["square"]
        square.translate_x, square.background = 30, "#ff0000"
        # Asked at once it is where it was put, and the next picture shows it there.
        x, y = square.shape.bounds()[:2]
        assert x == 30 and shown.children()[0].elements_from_point(x + 5, y + 5) == [square, shown.children()[0]]
        assert not square.intersects(made["words"])
        assert shown.advance() == 1 and shown.advance() == 0
        assert shown.image().pixel(int(x) + 5, int(y) + 5) == (255, 0, 0, 255)


def test_words_are_all_a_text_shows_and_a_pattern_is_found_in_them():
    def page():
        return column(text("one", span(" two", color="red"), "\n  three "), text(ruby("base", "over")), text(7),
                      box("bare"), text("hidden", display="none"), box(text("in hidden"), display="none"))

    with mount(page) as shown:
        assert shown.find("one two three") is shown.find(re.compile("two t")) is shown.children(shown.children()[0])[0]
        assert shown.find("base") and shown.find("7")
        # A bare string is no thing, and is answered as the one it is in.
        assert shown.find("bare") is shown.children(shown.children()[0])[3]
        assert shown.find_all("one") == shown.find_all("hidden") == shown.find_all("in hidden") == []


def test_the_words_of_a_thing_are_all_it_shows_whatever_they_are(needs_device):
    long, count = "it's " * 30, signal(4)

    def page():
        return column(text(count, " beats", classes="reading"), text(long, key="long"), box("bare ", key="bare"), box(key="none"),
                      box(text("gone"), display="none", key="hidden"), scene(cuboid(1, 1, 1), height=20))

    with mount(page) as shown:
        reading = shown.find(selector=".reading")
        assert shown.words(reading) == "4 beats"
        count.set(5)
        assert shown.words(reading) == "5 beats" and shown.find(shown.words(reading)) is reading
        assert shown.words(shown.find(key="long")) == long.strip() and shown.words(shown.find(key="bare")) == "bare"
        for each in (shown.find(key="none"), shown.find(key="hidden"), shown.find(selector="cuboid")):
            assert shown.words(each) == ""
        # Of what holds several, and of the frame, they are those of each in turn.
        assert shown.words() == shown.words(shown.children()[0]) == f"5 beats {long}bare"


def test_what_a_signal_brings_is_found_before_the_next_frame_and_a_new_row_with_it():
    count, names = signal(1), signal(["a"])
    with mount(lambda: column(text(count, " left"), each(names, text))) as shown:
        count.set(2)
        names.set(["a", "b"])
        assert shown.find("2 left") and not shown.find_all("1 left") and not shown.find_all("b")
        shown.advance()
        assert shown.find("b")


def test_what_is_on_its_way_out_is_said_to_leave_and_not_found_until_it_is_back():
    names = signal(["a"])
    with mount(lambda: box(each(names, lambda name: box(text(name), key=name, **LEAVING)))) as shown:
        thing = shown.find(key="a")
        assert shown.leaving() == []
        names.set([])
        shown.advance()
        assert shown.leaving() == [thing] and thing.shape and not shown.find_all("a") and not shown.find_all(key="a") and "'a'" not in shown.outline()
        names.set(["a"])
        shown.advance()
        assert shown.find(key="a") is thing and shown.leaving() == []
        names.set([])
        shown.advance(seconds=1.1)
        assert shown.leaving() == shown.find_all(key="a") == []


def test_the_things_of_a_scene_are_found_by_the_function_that_makes_them_and_by_their_place(needs_device):
    names = signal(["a", "b"])

    def page():
        return scene(cuboid(1, 1, 1), group(each(names, lambda name: sphere(1, key=name)), cuboid(2, 1, 1)), camera(),
                     directional_light())

    with mount(page) as shown:
        cube, held, *others = shown.children(shown.find(selector="scene"))
        assert shown.find_all(selector="cuboid") == [cube, shown.children(held)[-1]]
        assert shown.children(held)[:2] == [shown.find(key="a"), shown.find(key="b")] == shown.find_all(selector="sphere")
        assert others == [shown.find(selector="camera"), shown.find(selector="directional_light")]
        names.set(["b"])
        shown.advance()
        assert [each.key for each in shown.children(held)] == ["b", None] and shown.children(cube) == []


@pytest.mark.parametrize("key", [1, 0, "1", (2, "a"), 1.5])
def test_a_key_finds_whatever_was_given_it_a_body_as_well_as_an_element(key, needs_device):
    def page():
        return column(text("a", key=key), text("b", key="other"),
                      scene(cuboid(1, 1, 1, key=key), sphere(1, key="other"), group(key=key), instances(sphere(1), [(0, 0, 0)], key=key)))

    with mount(page) as shown:
        assert [thing.key for thing in shown.find_all(key=key)] == [key] * 4
        assert [shown.find(selector=kind, key=key).key for kind in ("text", "cuboid", "group", "instances")] == [key] * 4
        assert shown.outline().count(f"key={key!r}") == 4 and not shown.find_all(key="another")
        assert shown.find(selector="cuboid").describe().startswith(f"object {key}: ")
    with pytest.raises(TypeError, match=r"'key' takes a value a dict can hold as a key, .* not \[1\]"), \
            mount(lambda: scene(cuboid(1, 1, 1, key=[1]))):
        pass


def test_none_and_several_are_refused_with_what_stands(needs_device):
    with mount(lambda: column(text("a", classes="row", key=1), text("a", classes="row"), box(text("b"), display="none"),
                              scene(cuboid(1, 1, 1, key="ball")))) as shown:
        assert shown.outline() == "\n".join((
            "  box", "    text.row key=1 'a'", "    text.row 'a'", "    box (not displayed)", "      text",
            "    scene", "      cuboid key='ball'"))
        with pytest.raises(LookupError) as none:
            shown.find("c")
        assert str(none.value) == f"nothing is found by the words 'c'. This is what stands:\n{shown.outline()}"
        with pytest.raises(LookupError, match=r"^2 things are found by the words 'a' and the selector '\.row', and find\(\) "
                                              r"answers one: .*find_all\(\)") as several:
            shown.find("a", selector=".row")
        assert str(several.value).count("\n>   text.row") == 2
        assert shown.find("a", key=1) is shown.find_all("a")[0]


def test_a_long_page_is_cut_in_a_refusal_but_for_what_was_found():
    with mount(lambda: column(each(range(200), text), text("same"), text("same"))) as shown:
        with pytest.raises(LookupError) as raised:
            shown.find("same")
        *lines, last = str(raised.value).splitlines()
        assert len(lines) == 43 and lines[-2:] == [">   text 'same'"] * 2 and "161 more" in last


@pytest.mark.parametrize("wrong, says", [
    (lambda shown: shown.find(), r"write find\('0 beats'\), find\(selector='.reading'\)"),
    (lambda shown: shown.find(3), "a text or a pattern, not by 3"),
    (lambda shown: shown.find(selector="a > b"), "has a combinator"),
    (lambda shown: shown.advance(0.5), r"advance\(seconds=0.5\)"),
    (lambda shown: shown.advance(1, seconds=1), "give it one of the two"),
    (lambda shown: shown.advance(0), "at least one frame"),
    (lambda shown: shown.advance(seconds=-1), "runs forward"),
    (lambda shown: shown.pointer("a", 1), "x"),
    (lambda shown: shown.children(box()), "ask a thing that find"),
    (lambda shown: shown.words("4 beats"), "ask a thing that find"),
    (lambda shown: mount(lambda level: box()).__enter__(), r"mount\(lambda: <lambda>\(\.\.\.\)\)"),
    (lambda shown: mount(box()).__enter__(), r"write mount\(counter\)"),
    (lambda shown: mount("page.py").__enter__(), "takes a component, a function"),
    (lambda shown: mount(partial(box, width=3)).__enter__(), r"not functools.partial.*mount\(lambda: \.\.\.\)"),
    (lambda shown: mount([].copy).__enter__(), r"not <built-in method .*mount\(lambda: \.\.\.\)"),
    (lambda shown: mount(dict).__enter__(), "put @sketch over the class"),
    (lambda shown: mount(counter, size=100).__enter__(), r"a width and a height, size=\(640, 360\), not 100"),
    (lambda shown: shown.pointer(1, 2, "no"), "'pressed' is True for held down and False for let go, .* not 'no'"),
    (lambda shown: shown.pointer(1, 2, inside=0), "'inside' is True for over the frame"),
    (lambda shown: shown.key(3), "such as 'a', 'Enter', 'ArrowLeft' or ' ', not 3"),
    (lambda shown: shown.key(""), "such as 'a', 'Enter', 'ArrowLeft' or ' ', not ''"),
    (lambda shown: shown.key("a", 1), "'pressed' is True for going down"),
    (lambda shown: mount(lambda: cuboid(1, 1, 1)).__enter__(), "stand in a scene"),
])
def test_what_cannot_be_is_refused_with_what_to_write(wrong, says):
    with mount(counter) as shown, pytest.raises((TypeError, ValueError), match=says):
        wrong(shown)


def test_what_is_asked_before_a_block_begins_is_refused_with_the_statement_to_write():
    mounted = mount(counter)
    with pytest.raises(AttributeError, match=r"'with mount\(\.\.\.\) as page:', and page\.find is asked in that"):
        mounted.find("0 beats")
    with mounted as shown:
        assert shown.find("0 beats")


def test_a_selector_or_a_key_given_as_words_is_refused_with_its_name():
    with mount(lambda: box(text("one", classes="reading", key="first"), classes="page")) as shown:
        for given, name in ((".reading", "selector"), (".missing", "selector"), ("text.reading", "selector"), ("first", "key")):
            with pytest.raises(LookupError, match=rf"by the words '{given}': as a {name} it is written find\({name}='{given}'\)\. This"):
                shown.find(given)
        for given in ("two", "a, b", "#x", re.compile(".reading")):
            with pytest.raises(LookupError, match=r"'\. This is what stands"):
                shown.find(given)


# -- errors, warnings and work ------------------------------------------------------------------


def test_an_error_of_the_components_is_raised_as_it_is_and_the_next_frame_goes_on():
    problem, ended = ValueError("once"), []

    def page():
        on_cleanup(lambda: ended.append("ended"))
        square = box(width=10, height=10)

        @use_frame
        def fails(frame):
            square.translate_x = 100 * frame.time
            if frame.time == page.at:
                raise problem
        return box(square)

    page.at = 0.1
    with mount(page, fps=10) as shown:
        with pytest.raises(ValueError) as raised:
            shown.advance(3)
        assert raised.value is problem and shown.time == 0.1
        shown.advance()
        assert shown.time == 0.2 and ended == []
    page.at = 0
    with pytest.raises(ValueError), mount(page):
        pytest.fail("the first frame raises, so the block does not begin")
    assert ended == ["ended"] * 2


def test_every_warning_is_listed_and_shown_and_one_that_is_to_be_an_error_is():
    def page():
        count = signal(3)
        return box(text(f"{count()} pressed"))

    with pytest.warns(UserWarning, match="which runs once"), mount(page) as shown:
        one, = shown.warnings
        assert "in the body of page" in str(one.message) and one.lineno == page.__code__.co_firstlineno + 2
        shown.children()[0].width = signal(4)
        shown.children()[0].width = 4
        assert "ends that" in str(shown.warnings[1].message)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        with pytest.raises(UserWarning, match="which runs once"), mount(page):
            pass


def test_the_warnings_listed_are_all_that_are_raised_while_the_block_runs_whoever_raised_them():
    def page():
        return box(width=signal(4))

    with pytest.warns(UserWarning), mount(page) as first, mount(page) as second:
        first.children()[0].width = 5
        warnings.warn("the test's own", stacklevel=1)
        said = [str(each.message) for each in second.warnings]
        assert len(said) == 2 and "ends that" in said[0] and said[1] == "the test's own"
        assert [str(each.message) for each in first.warnings] == said


def test_the_work_is_counted_and_a_frame_in_which_nothing_changed_has_no_picture():
    width = signal(10)
    with mount(lambda: box(box(width=width, height=5), text("a"))) as shown:
        before, picture = shown.counts, shown.image()
        assert shown.advance(5) == 0 and shown.counts == before and shown.image() == picture
        width.set(20)
        assert shown.advance(5) == 1
        done = shown.counts - before
        assert done.arranged == 1 and done.stated == 1


# -- what a component comes to, with nothing but its thing in hand ---------------------------------


def test_several_writes_before_a_frame_are_one_reading():
    level, ran = signal(0), []
    with mount(lambda: box(width=computed(lambda: ran.append(level()) or 50 + level()), height=5)) as shown:
        ran.clear()
        for value in (1, 2, 3):
            level.set(value)
        assert ran == [] and shown.advance() == 1 and ran == [3]


@pytest.mark.parametrize("before", [[], ["head"]])
@pytest.mark.parametrize("after", [[], ["foot"]])
def test_a_list_goes_from_every_order_to_every_other_among_what_stands_beside_it(before, after):
    orders = [list(order) for length in range(4) for order in permutations("abc", length)]
    names = signal([])
    with mount(lambda: column(map(text, before), each(names, text), map(text, after))) as shown:
        page, = shown.children()

        for first in orders:
            for second in orders:
                for order in (first, second):
                    names.set(order)
                    shown.advance()
                assert [*map(shown.words, shown.children(page))] == [*before, *second, *after]
                # They stand on the page in that order too.
                tops = [thing.place.y for thing in shown.children(page)]
                assert tops == sorted(tops) and len({*tops}) == len(tops)


@pytest.mark.parametrize("names", [[], ["a"], ["a", "b", "c"]])
def test_a_row_is_as_many_elements_as_its_component_puts_in_it(names):
    def pair(name):
        return box(text(name), text(name.upper())) if name != "b" else None

    with mount(lambda: column(each(names, pair), text("foot"))) as shown:
        rows = [[*map(shown.find_all, (name, name.upper()))] for name in names]
        assert [len(first) + len(second) for first, second in rows] == [0 if name == "b" else 2 for name in names]
        assert shown.children(shown.children()[0])[-1] is shown.find("foot")


def test_a_frame_function_that_advances_another_sketch_goes_on_with_the_rest_of_its_own():
    told, inner = [], []

    def telling(name, then=lambda: None):
        def page():
            use_frame(lambda frame: (told.append(f"{name}1"), then()))
            use_frame(lambda frame: told.append(f"{name}2"))
            return box()
        return page

    with mount(telling("b")) as other, mount(telling("a", lambda: [each.advance() for each in inner])) as shown:
        inner.append(other)
        told.clear()
        shown.advance()
        assert told == ["a1", "b1", "b2", "a2"]


def test_a_thing_the_body_made_is_the_same_each_time_its_condition_holds_again():
    is_open = signal(True)

    def panel():
        inside = text("inside")
        return box(when(is_open, lambda: inside))

    with mount(panel) as shown:
        inside = shown.find("inside")
        for now in (False, True, False, True):
            is_open.set(now)
            shown.advance()
            assert shown.find_all("inside") == ([inside] if now else [])


def test_a_material_a_row_made_is_let_go_with_the_row_and_one_that_is_shared_stays(needs_device):
    names, own, shared = signal(["a", "b"]), {}, []

    def page():
        common = sigil.world.material(roughness=0.3)
        shared.append(weakref.ref(common))

        def ball(name):
            wears = sigil.world.material(roughness=0.9)
            own[name] = weakref.ref(wears)
            return group(sphere(1, material=wears), cuboid(1, 1, 1, material=common))
        return scene(each(names, ball), camera(), directional_light())

    with mount(page) as shown:
        names.set(["b"])
        shown.advance(2)
        gc.collect()
        assert own["a"]() is None and own["b"]() is not None and shared[0]() is not None
        assert shown.find(selector="cuboid").material.roughness == 0.3


def test_one_body_moved_is_a_picture_and_a_scene_that_stands_still_is_none(needs_device):
    def page():
        return scene(each(range(3), lambda number: cuboid(1, 1, 1, position=(2 * number, 0, 0))), camera(position=(2, 1, 9)),
                     directional_light())

    def fresh(place):
        with mount(page, size=(60, 40)) as shown:
            shown.find_all(selector="cuboid")[1].position.y = place
            shown.advance()
            return bytes(shown.image().rgba8())

    with mount(page, size=(60, 40)) as shown:
        assert shown.advance(5) == 0
        for place in (0.5, 1, 0.25):
            shown.find_all(selector="cuboid")[1].position.y = place
            assert shown.advance(3) == 1
            assert bytes(shown.image().rgba8()) == fresh(place)


# -- two sketches ---------------------------------------------------------------------------------


def test_the_cubes_of_turning_turn_by_their_speeds_and_the_second_goes_with_the_size(needs_device):
    with mount(sigil.load(SKETCHES / "turning_function.py")) as shown:
        assert shown.find("2 calls") and shown.find("frame 1")
        first, second = shown.children(shown.find_all(selector="scene")[0])[:2]
        # The first four cuboids are the two cubes and the hand under each; those after them stand in the row of samples.
        samples = shown.find_all(selector="cuboid")[4:]
        still = [(tuple(cube.rotation), tuple(cube.scale)) for cube in samples]
        assert len(still) == 9
        for seconds in range(4):
            if seconds:
                shown.advance(seconds=1)
            assert (first.rotation.y, second.rotation.y) == pytest.approx((0.9 * seconds, 0.6 * seconds))
            assert (first.rotation.x, second.rotation.x) == pytest.approx((0.45 * seconds, 0.3 * seconds))
            size = 1.25 - 0.35 * cos(1.2 * seconds)
            assert tuple(second.scale) == pytest.approx((size, size, size)) and tuple(first.scale) == (1, 1, 1)
            assert shown.words(shown.find(selector=".huge")) == f"{size:.2f}"
            assert shown.find(f"frame {60 * seconds + 1}") and shown.find(f"{seconds}.00 s", selector=".figure")
        assert [(tuple(cube.rotation), tuple(cube.scale)) for cube in samples] == still


def test_the_pieces_of_collisions_are_marked_as_they_touch_and_as_the_pointer_comes_over_them():
    names = ["Ring", "Bar", "Square", "Pill", "Wedge", "Disc", "Leaf"]
    with mount(sigil.load(SKETCHES / "collisions_function.py"), pixel_ratio=1) as shown:
        pieces, room = shown.find_all(selector=".piece"), shown.find(selector=".room")
        # The first entry of the table is its heading, and the others are the pieces in their order.
        entries = shown.find_all(selector=".entry")[1:]
        assert len(pieces) == len(entries) == len(names) and shown.find("The point")
        met = 0
        for _ in range(40):
            shown.advance(seconds=0.25)
            pairs = [pair for pair in combinations(pieces, 2) if pair[0].intersects(pair[1])]
            touching = [piece for piece in pieces if any(piece in pair for pair in pairs)]
            assert shown.find_all(selector=".piece.touching") == touching
            assert shown.words(shown.find(selector=".numeral")) == str(len(pairs))
            met += len(touching)
        assert met

        def ringed(piece):
            """Whether the line that is drawn round a piece in front is in the picture, all the way round."""
            picture, line = shown.image(), paths.offset(piece.shape, 6)
            places = [line.point_at_length(line.length() * step / 80) for step in range(80)]
            return sum(max(picture.pixel(int(x), int(y))[:3]) < 70 for x, y, _ in places) > 0.8 * len(places)

        def marked_at(x, y):
            """The pieces at a point, front first, once the page is seen to mark the one in front and no other."""
            shown.pointer(x, y)
            shown.advance()
            # Where the pieces stand in that very frame.
            under = [pieces.index(thing) for thing in room.elements_from_point(x, y) if thing in pieces]
            assert shown.find("The pointer") and shown.find("over " + (", ".join(names[index] for index in under) or "nothing"))
            assert [entries.index(entry) for entry in shown.find_all(selector=".entry.pointed")] == under[:1]
            assert [index for index, piece in enumerate(pieces) if ringed(piece)] == under[:1]
            return under

        assert marked_at(*room.to_global(1, 1)) == []
        pointed = set()
        for piece in pieces:
            x, y, width, height = piece.shape.bounds()
            for across, down in ((0.5, 0.5), (0.5, 0.1), (0.3, 0.7)):
                pointed.update(marked_at(x + across * width, y + down * height)[:1])
        assert len(pointed) == len(pieces)
