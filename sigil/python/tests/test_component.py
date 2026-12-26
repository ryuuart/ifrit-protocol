"""A sketch that is a function: when its body and its drawings run, what is refused where, and how it ends."""

import gc
import random
import threading
import warnings
import weakref
from pathlib import Path

import numpy
import pytest

from sigil import Session, loader, on_cleanup, sketch, use_frame, use_time
from sigil.compositor import shader
from sigil.elements import Element, Kind, box, canvas, grid, image, row, text
from sigil.glyphs import Move
from sigil.signals import ReadOnceWarning, access, computed, each, signal, untrack, when
from sigil.testing import mount


SMALL = {"size": (120, 60), "fps": 10, "target": "cpu"}


def still_page():
    return box(width=10)


# -- when what runs ---------------------------------------------------------------


def test_the_body_runs_once_and_what_it_made_moves_in_every_frame():
    ran = []

    def page():
        ran.append("body")
        time = use_time()

        def swing(pen):
            ran.append(time())
            pen.no_stroke()
            pen.fill("#ffffff")
            pen.circle(20 + 80 * time() / 10, 20, 8)

        return box(canvas(swing, height=40), background="#000000")

    with mount(page, **SMALL) as mounted:
        first = mounted.image()
        assert mounted.advance(99) == 99
        last = mounted.image()
    assert ran.count("body") == 1 and ran[1:] == pytest.approx([frame / 10 for frame in range(100)])
    assert first.pixel(20, 20) == last.pixel(99, 20) == (255, 255, 255, 255)
    assert last.pixel(20, 20) == first.pixel(99, 20) == (0, 0, 0, 255)


def test_a_drawing_runs_again_only_when_something_it_read_is_another():
    ran = []

    def page():
        time = use_time()
        seconds = computed(lambda: int(time()))
        level = signal(1)

        def noting(name, *read):
            def draw(pen):
                ran.append(name)
                for source in read:
                    source()
            return canvas(draw, height=5)

        def change(pen):
            ran.append("every")
            time()

        page.level = level
        return box(noting("still"), noting("seconds", seconds), noting("level", level), canvas(change, height=5))

    with mount(page, **SMALL) as mounted:
        assert sorted(ran) == ["every", "level", "seconds", "still"]
        ran.clear()
        mounted.advance(17)
        # Whole seconds are worked out in every frame, and are another in one of them.
        assert ran.count("every") == 17 and ran.count("seconds") == 1 and "still" not in ran and "level" not in ran
        ran.clear()
        page.level.set(1)
        mounted.advance()
        assert ran == ["every"]
        page.level.set(3)
        mounted.advance()
        assert ran == ["every", "level", "every"]


def test_a_drawing_follows_what_it_read_last_and_no_longer_what_it_read_before():
    ran = []

    def page():
        first, one, other = page.signals = signal(True), signal(1), signal(2)
        return box(canvas(lambda pen: ran.append(one() if first() else other()), height=5))

    with mount(page, **SMALL) as mounted:
        first, one, other = page.signals
        other.set(20)
        mounted.advance()
        assert ran == [1]
        first.set(False)
        mounted.advance()
        one.set(10)
        mounted.advance()
        assert ran == [1, 20]
        other.set(30)
        mounted.advance()
        assert ran == [1, 20, 30]


def test_the_canvas_of_a_class_given_a_method_of_its_own_still_moves():
    class Page:
        ran = 0

        def swing(self, pen):
            Page.ran += 1
            pen.no_stroke()
            pen.fill("#ffffff")
            pen.circle(20 + 80 * self.context.clock.time, 20, 8)

        def draw(self):
            return box(canvas(self.swing, height=40), background="#000000")

    with mount(sketch(Page), **SMALL) as mounted:
        first = mounted.image()
        mounted.advance(10)
        last = mounted.image()
    assert Page.ran == 11
    assert first.pixel(20, 20) == last.pixel(99, 20) == (255, 255, 255, 255)
    assert first.pixel(99, 20) == last.pixel(20, 20) == (0, 0, 0, 255)


def test_a_drawing_that_shows_a_shader_goes_on_with_nothing_written(needs_device):
    ran = []

    def page():
        shade = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(fract(frame.time)); }")

        def draw(pen):
            ran.append(1)
            pen.image(shade, 0, 0, 10, 10)
        return box(canvas(draw, height=40))

    with mount(page) as mounted:
        assert mounted.advance() == 1 and len(ran) == 2


def test_a_drawing_is_not_run_again_where_its_element_only_moves_fades_or_changes_its_ground():
    ran = []

    def page():
        time, ground, width = page.values = use_time(), signal("#ff0000"), signal(20)
        return box(canvas(lambda pen: ran.append(pen.width), height=10, width=width, rotate=time, background=ground,
                          opacity=computed(lambda: 1 - time() / 10)))

    with mount(page, **SMALL) as mounted:
        _, ground, width = page.values
        ground.set("#00ff00")
        mounted.advance()
        assert ran == [20]
        width.set(30)
        mounted.advance()
        assert ran == [20, 30]


def test_the_function_that_moves_the_pieces_of_a_text_runs_again_when_what_it_read_is_another():
    ran = []

    def page():
        time = use_time()

        def rising(piece):
            ran.append("rising")
            return Move(translate=(0, -time()))

        def resting(piece):
            ran.append("resting")

        return box(text("ab", move=rising), text("cd", move=resting))

    with mount(page, **SMALL) as mounted:
        mounted.advance()
        assert ran == ["rising"] * 2 + ["resting"] * 2 + ["rising"] * 2


def test_a_step_of_an_elements_paint_runs_in_every_picture_that_is_painted():
    ran = []

    def page():
        time = use_time()
        return box(box(paint=[lambda pen, placed: ran.append(time())], height=10))

    with mount(page, **SMALL) as mounted:
        mounted.advance(2)
        assert ran == [0.0, 0.1, 0.2]


def test_a_kept_drawing_is_the_one_a_new_page_would_draw_whatever_changed():
    """Beside a class whose drawings are asked in every paint, over a random history of writes."""
    def page_of(values):
        ink, width, level, shown, size = values

        def draw(pen):
            # In the element's own colour, from its own size and from what it reads.
            pen.rect(0, 0, pen.width * level(), pen.height / 2)
            pen.text("ab", 2, pen.height - 2)

        return box(box(canvas(draw, height=computed(lambda: 20 + width() / 10)), width=width, color=ink,
                       font_size=size),
                   when(shown, lambda: canvas(draw, height=10)), background="#101820")

    def values():
        return signal("#ff0000"), signal(60), signal(0.5), signal(True), signal(10)

    given, others = values(), values()

    class Asked:
        def setup(self):
            self.page = page_of(others)

        def draw(self):
            return self.page

    chance = random.Random(4)
    offered = (["#ff0000", "#00ff00", "#8080ff"], [40, 60, 90], [0.2, 0.5, 0.9], [True, False], [8, 10, 14])
    with mount(lambda: page_of(given), **SMALL) as kept, mount(sketch(Asked), **SMALL) as asked:
        for moment in range(60):
            for _ in range(chance.randrange(3)):
                place = chance.randrange(len(offered))
                value = chance.choice(offered[place])
                given[place].set(value)
                others[place].set(value)
            kept.advance()
            asked.advance()
            assert bytes(kept.image().rgba8()) == bytes(asked.image().rgba8()), moment


def test_a_drawing_that_raises_is_run_again():
    ran, level = [], signal(0)

    def page():
        def draw(pen):
            ran.append(level())
            if len(ran) in (2, 3):
                raise ValueError("not yet")
        return box(canvas(draw, height=10))

    with mount(page, **SMALL) as mounted:
        level.set(1)
        for _ in range(2):
            with pytest.raises(ValueError, match="not yet"):
                mounted.advance()
        assert mounted.advance(2) == 1 and ran == [0, 1, 1, 1]


def test_rows_and_conditions_make_their_things_as_they_are_needed():
    def page():
        names, shown = page.signals = signal(["a", "b"]), signal(False)

        def turning():
            return box(width=5, height=5, rotate=use_time())

        return box(each(names, lambda name: text(name)), when(shown, turning))

    with mount(page, **SMALL) as mounted:
        names, shown = page.signals
        names.set(["a", "b", "c"])
        shown.set(True)
        mounted.advance()
        assert mounted.outline().split("\n") == [
            "  box", "    text key='a' 'a'", "    text key='b' 'b'", "    text key='c' 'c'", "    box"]
        assert mounted.leaving() == []


# -- what is refused, and where it goes ------------------------------------------------


@pytest.mark.parametrize("make", [
    lambda: box(), lambda: row(), lambda: grid(), lambda: text("a"), lambda: canvas(print), lambda: image("a.png"),
    lambda: Element(Kind()),
], ids=["box", "row", "grid", "text", "canvas", "image", "Element"])
def test_a_thing_made_in_a_computed_or_a_drawing_is_refused_with_where_it_goes(make):
    def by_computed():
        return box(text(computed(lambda: make() and "")))

    def by_drawing():
        return box(canvas(lambda pen: make(), height=10))

    def by_step():
        return box(paint=[lambda pen, placed: make()], height=10)

    with (pytest.raises(RuntimeError, match=r"\(\.\.\.\) is called inside the function of a computed.*belong to no "
                                            r"component: call it in the body.*when\(condition, component\).*each\("),
          mount(by_computed)):
        pass
    for body in (by_drawing, by_step):
        with (pytest.raises(RuntimeError, match=r"\(\.\.\.\) is called inside a drawing.*call it in the body of the "
                                                "component, and draw here with the pen"), mount(body)):
            pass


def test_a_thing_made_at_the_top_of_a_file_is_refused_where_the_sketch_is_a_function(tmp_path):
    source = ("from sigil import sketch\nfrom sigil.elements import box\n\nBAR = box(\n    height=4)\n\n"
              "@sketch\n{} page{}:\n    {}\n")
    file = tmp_path / "page.py"
    file.write_text(source.format("def", "()", "return box(BAR)"), encoding="utf-8")
    with pytest.raises(RuntimeError, match=r"box\(\.\.\.\) is called at the top of the file.*call it in the body of the "
                                           r"component\n") as refused:
        loader.load(file)
    [note] = refused.value.__notes__
    assert note.startswith(f'it is called here:\n  File "{file}", line 4, in <module>\n    BAR = box(\n')
    file.write_text(source.format("class", "", "def draw(self): return box(BAR)"), encoding="utf-8")
    Session(loader.load(file)).frame(0.0)


def test_a_thing_is_made_anywhere_in_a_sketch_that_is_a_class():
    class Page:
        def draw(self):
            made = computed(lambda: box(height=4))
            return box(made, canvas(lambda pen: box(), height=4))

    Session(sketch(size=(10, 10))(Page)).frame(0.0)


@pytest.mark.parametrize("make", [
    lambda draw: canvas(draw, height=10), lambda draw: text("a", move=draw),
    lambda draw: box(paint=lambda pen, placed: draw(pen), height=10),
    lambda draw: box(background=lambda width, height: draw(width) or "red", height=10),
], ids=["canvas", "move", "paint", "background"])
def test_a_drawing_only_reads(make):
    counts = []

    def page():
        counts.append(signal(0))
        return box(make(lambda given: counts[-1].set(1)), text(counts[-1]))

    with pytest.raises(RuntimeError, match="written inside a drawing, which only reads: write the signal where"), mount(page):
        pass
    assert counts[-1].peek() == 0


def test_a_step_of_paint_in_a_sketch_that_is_a_class_writes_a_signal():
    count = signal(0)

    class Page:
        def draw(self):
            return box(paint=lambda pen, placed: count.set(1), height=10)

    Session(sketch(size=(10, 10))(Page)).frame(0.0)
    assert count() == 1


def test_the_time_and_a_cleanup_are_asked_for_in_a_body_alone():
    with pytest.raises(RuntimeError, match=r"use_time\(\) is called outside the body.*under @sketch.*"
                                           r"class reads self.context.clock.time"):
        use_time()
    with pytest.raises(RuntimeError, match=r"on_cleanup\(\) is called outside the body.*finish\(self\)"):
        on_cleanup(print)

    class Page:
        def draw(self):
            use_time()

    with pytest.raises(RuntimeError, match="outside the body"):
        Session(sketch(size=(10, 10))(Page)).frame(0.0)
    for called in (use_time, lambda: on_cleanup(print)):
        with (pytest.raises(RuntimeError, match="is called inside a drawing, which"),
              mount(lambda: box(canvas(lambda pen: called(), height=4)))):
            pass
    with (pytest.raises(TypeError, match=r"takes a function of no arguments, not None.*without calling it"),
          mount(lambda: on_cleanup(None))):
        pass


def test_a_function_that_is_no_sketch_is_refused_with_what_to_write():
    with pytest.raises(TypeError, match=r"page\(\) takes no argument.*time = use_time\(\)"):
        @sketch
        def page(time):
            return box()
    with pytest.raises(TypeError, match=r"time_step is how often update\(\) runs.*leave it out"):
        sketch(time_step=0.1)(still_page)
    with (pytest.raises(TypeError, match=r"returns the one element that fills the frame.*not None: is a return missing"),
          mount(lambda: None)):
        pass
    with pytest.raises(TypeError, match=r"not \[.*\]: put it in one, box\(...\)"), mount(lambda: [box()]):
        pass


def test_an_array_altered_in_place_and_set_again_draws_a_new_picture_where_no_value_is_equal():
    def shown(**compared):
        samples = signal(numpy.zeros(4), **compared)

        def page():
            def bars(pen):
                pen.no_stroke()
                pen.fill("#ffffff")
                pen.rect(0, 0, 100 * samples()[0], 40)

            return box(canvas(bars, height=40), background="#000000")

        with mount(page, **SMALL) as mounted:
            assert mounted.image().pixel(20, 10)[0] == 0
            samples()[0] = 1
            samples.set(samples())
            return mounted.advance(), mounted.image().pixel(20, 10)[0]

    assert shown(equals=False) == (1, 255)
    # The very same one is no change otherwise.
    assert shown() == (0, 0)


# -- a signal read in a body ---------------------------------------------------------------


def test_a_signal_read_in_a_body_is_warned_of_with_its_line_and_the_mend():
    def page():
        count = signal(3)
        return box(text(f"{count()} pressed"), text(f"{count()} again"), text(count))

    with pytest.warns(UserWarning), mount(page) as mounted:
        # Both readings are on one line, which is told once.
        [one] = mounted.warnings
    assert one.filename == __file__ and one.lineno == page.__code__.co_firstlineno + 2
    assert "in the body of page, which runs once" in str(one.message)
    assert 'text(count, " pressed")' in str(one.message) and "count.peek()" in str(one.message)


def test_a_signal_read_in_a_function_the_body_calls_and_a_computed_are_warned_of_there():
    def meter(level):
        return box(width=level() * 10)

    with pytest.warns(UserWarning), mount(lambda: box(meter(computed(lambda: 3)))) as mounted:
        assert [one.lineno for one in mounted.warnings] == [meter.__code__.co_firstlineno + 1]


def test_the_warning_names_the_function_that_read_and_the_way_to_it_from_the_body():
    def dial(level):
        return box(width=level())

    def panel(level):
        return box(dial(level))

    def page():
        level = signal(3)
        return box(dial(level), dial(level), panel(signal(4)), text(level()))

    with pytest.warns(ReadOnceWarning), mount(page) as mounted:
        inner, own = mounted.warnings
    assert "Signal(3) is read here in dial, called in the body of page, which runs once" in str(inner.message)
    assert "Signal(3) is read here in the body of page, which runs once" in str(own.message)
    with pytest.warns(ReadOnceWarning, match="in dial, called by panel, called in the body of page, which"), \
         mount(named(lambda: box(panel(signal(4))), "page")):
        pass


def named(function, name):
    function.__name__ = name
    return function


def test_a_reading_that_decides_is_told_of_when_with_the_authors_own_condition():
    count = signal(3)

    def tested():
        if count() > 2:
            return text("Many")

    def chosen():
        return box(text("Any") if count() else None)

    def joined():
        return box(not count() and text("None"))

    def matched():
        match count():
            case 3:
                return text("Three")

    def many():
        return count() > 2

    def asked():
        return box(text("Many") if many() else text("Few"))

    for page, mend in ((tested, "when(computed(lambda: count() > 2), component)"), (chosen, "when(count, component)"),
                       (joined, "when(computed(lambda: not count()), component)"), (matched, "when(count, component)"),
                       (asked, "when(computed(lambda: many()), component)")):
        with pytest.warns(ReadOnceWarning), mount(lambda: box(page())) as mounted:
            [one] = mounted.warnings
        assert mend in str(one.message) and "each(" not in str(one.message), page.__name__


def test_a_reading_that_is_looped_over_is_told_of_each():
    names, count = signal(["a", "b"]), signal(2)

    def looped():
        made = []
        for name in names():
            made.append(text(name))
        return box(made)

    def listed():
        return box([text(name) for name in names()])

    def generated():
        return box(text(name) for name in names())

    def counted():
        return box([text(str(number)) for number in range(count())])

    for page, mend in ((looped, "each(names, component)"), (listed, "each(names, component)"),
                       (generated, "each(names, component)"), (counted, "each(computed(lambda: range(count())), component)")):
        with pytest.warns(ReadOnceWarning), mount(page) as mounted:
            [one] = mounted.warnings
        assert mend in str(one.message) and "when(" not in str(one.message), page.__name__


def test_the_warning_made_an_error_is_raised_at_the_line_and_a_plain_value_over_a_followed_one_only_warns():
    def page():
        return text(signal(3)())

    def written():
        shown = text(signal("a"))
        shown.content = "b"
        return shown

    with warnings.catch_warnings():
        warnings.simplefilter("error", ReadOnceWarning)
        with pytest.raises(ReadOnceWarning) as raised, mount(page):
            pass
        assert f'File "{__file__}", line {page.__code__.co_firstlineno + 1}, in page' in raised.value.__notes__[0]
        with pytest.warns(UserWarning, match="ends that"), mount(written):
            pass


def test_a_sketch_runs_on_another_thread_than_the_one_that_imported_the_package():
    raised, shown = [], []

    def body():
        count = signal(0)
        use_frame(lambda frame: count.set(count.peek() + 1))
        return box(text(computed(lambda: f"{count()} frames")), each(computed(lambda: [count()]), lambda number: text(str(number))))

    def run():
        try:
            with mount(body, target="cpu") as page:
                page.advance(3)
                shown.append(page.find("4 frames") is not None)
        except Exception as error:
            raised.append(str(error))

    # What the extension made is let go of on the thread that it was made on: that of the tests before here, and this one's there.
    gc.collect()
    running = threading.Thread(target=lambda: (run(), gc.collect()))
    running.start()
    running.join()
    assert raised == [] and shown == [True]


@pytest.mark.parametrize("path", sorted((Path(__file__).parents[2] / "sketches").glob("*_function.py")), ids=lambda path: path.stem)
def test_no_shipped_sketch_reads_a_signal_once(path):
    with warnings.catch_warnings():
        warnings.simplefilter("error", ReadOnceWarning)
        Session(loader.load(path)).run_to(0.5)


def test_a_signal_read_after_the_body_wrote_it_is_warned_of():
    def page():
        names = signal(["a"])
        names.set([*names(), "b"])
        names.set([
            *names(),
            "c",
        ])
        return text(f"{len(names())} names")

    with pytest.warns(UserWarning), mount(page) as mounted:
        [one] = mounted.warnings
    assert one.lineno == page.__code__.co_firstlineno + 7


def test_one_reading_that_is_meant_or_that_something_follows_is_not_warned_of():
    def page():
        count, names = signal(3), signal(["a"])

        def add(name):
            names.set([*names(), name])

        add("b")
        return box(text(computed(lambda: f"{count()}")), text(str(count.peek())),
                   canvas(lambda pen: count(), height=4), each(names, lambda name: text(f"{name} {count.peek()}")))

    with mount(page) as mounted:
        assert mounted.warnings == []


def test_what_a_body_reads_inside_untrack_is_read_once_and_not_warned_of():
    count = signal(3)

    def page():
        def pressed():
            return f"{count()} pressed"

        return box(text(untrack(pressed)), untrack(lambda: box(width=count())))

    with mount(page) as mounted:
        assert mounted.warnings == [] and mounted.words() == "3 pressed"
        count.set(4)
        assert mounted.advance() == 0 and mounted.words() == "3 pressed"


def test_an_argument_read_with_access_may_be_plain_or_live_and_only_the_live_one_follows():
    live = signal("live")

    def loud(words):
        return text(computed(lambda: access(words).upper()))

    def page():
        return box(loud("plain"), loud(live))

    with mount(page) as mounted:
        assert mounted.warnings == [] and mounted.words() == "PLAIN LIVE"
        live.set("written")
        mounted.advance()
        assert mounted.words() == "PLAIN WRITTEN"


def test_access_calls_what_is_live_and_nothing_else():
    assert access(computed(lambda: 3)) == 3 and access(None) is None and access(still_page) is still_page


def test_access_in_a_body_reads_a_live_value_once_and_is_warned_of_at_the_line_that_called_it():
    def loud(words):
        return text(access(words).upper())

    def page():
        return box(loud("plain"), loud(signal("live")))

    with mount(page) as mounted:
        [warning] = mounted.warnings
        assert warning.lineno == loud.__code__.co_firstlineno + 1 and warning.filename == __file__


# -- how it ends ------------------------------------------------------------------------------


def test_what_was_given_to_on_cleanup_is_called_once_the_last_first():
    ended = []

    def inner():
        on_cleanup(lambda: ended.append("inner"))
        return box()

    def page():
        on_cleanup(lambda: ended.append("first"))

        @on_cleanup
        def second():
            ended.append("second")

        return box(inner())

    session = Session(sketch(page))
    session.frame(0.0)
    assert ended == []
    session.finish()
    session.finish()
    assert ended == ["inner", "second", "first"]
    session.frame(0.0)
    session.restart()
    assert ended == ["inner", "second", "first"] * 2


def test_cleanups_are_called_where_the_body_raised_after_giving_them():
    ended = []

    def page():
        on_cleanup(lambda: ended.append("closed"))
        raise ValueError("half way")

    with pytest.raises(ValueError, match="half way"), mount(page):
        pass
    assert ended == ["closed"]


def test_a_cleanup_that_raises_stops_no_other():
    ended = []

    def raising(message):
        def cleanup():
            raise ValueError(message)
        return cleanup

    def page():
        on_cleanup(lambda: ended.append("last"))
        on_cleanup(raising("one"))
        if page.both:
            on_cleanup(raising("two"))
        return box()

    page.both = False
    with pytest.raises(ValueError, match="one"), mount(page):
        pass
    page.both = True
    with pytest.raises(ExceptionGroup, match="several cleanups of page") as raised, mount(page):
        pass
    assert [str(error) for error in raised.value.exceptions] == ["two", "one"]
    assert ended == ["last", "last"]


def test_a_sketch_that_ended_follows_nothing_and_is_let_go():
    level, ran = signal(4), []

    def page():
        def draw(pen):
            ran.append(level())
        page.drawing = weakref.ref(draw)
        return box(canvas(draw, height=10), width=level)

    with mount(page):
        assert ran == [4]
    gc.collect()
    assert page.drawing() is None
    level.set(5)
    assert ran == [4]


def test_a_sketch_run_beside_another_is_told_its_own_time():
    def moving(rate):
        def page():
            time = use_time()
            return box(width=computed(lambda: 10 * rate * time()), height=10, background="#ffffff")
        return page

    with mount(moving(1)) as slow, mount(moving(2)) as fast:
        fast.advance(seconds=1)
        for _ in range(3):
            slow.advance(seconds=1)
            fast.advance(seconds=1)
        assert [page.children()[0].place.width for page in (slow, fast)] == [30, 80]

