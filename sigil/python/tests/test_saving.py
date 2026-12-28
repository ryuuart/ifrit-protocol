"""What a save of a sketch that is a function changes, and what goes on as it was."""

import os
import random
import textwrap
import time

import pytest

from sigil.live import Live

from conftest import SKETCHES


class Saved:
    """A sketch file that is played live, with what the sketch noted in ``LOG`` as it ran."""

    def __init__(self, folder, source, target="cpu", **beside):
        self.path = folder / "page.py"
        self.source = HEAD + textwrap.dedent(source)
        self.reports, self._later = [], 0
        for name, text in beside.items():
            (folder / name).parent.mkdir(exist_ok=True)
            (folder / f"{name}.py").write_text(textwrap.dedent(text), encoding="utf-8")
        self.path.write_text(self.source, encoding="utf-8")
        self.live = Live(self.path, target=target, report=self.reports.append)
        self.live.step(0.0)

    def save(self, *edits, file=None):
        """Replaces texts of the file, each a pair, and has it read again."""
        path = self.path if file is None else self.path.parent / file
        source = self.source if file is None else path.read_text(encoding="utf-8")
        for old, new in edits:
            assert source.count(old) == 1, f"{old!r} is there {source.count(old)} times"
            source = source.replace(old, new)
        if file is None:
            self.source = source
        path.write_text(source, encoding="utf-8")
        self._later += 2
        stamp = path.stat().st_mtime + self._later
        os.utime(path, (stamp, stamp))
        assert self.live.poll()

    def step(self, times=1):
        for _ in range(times):
            self.live.step(0.1)
        return self

    def is_as_opened(self):
        """Whether it shows what a sketch does that is opened on the same files now. What that notes is let go."""
        noted = [*NOTED]
        fresh = Live(self.path, target="cpu")
        fresh.step(0.0)
        NOTED[:] = noted
        return self.live.error is None and self.live.image == fresh.image

    @property
    def log(self):
        """What was noted since it was last asked."""
        noted, NOTED[:] = [*NOTED], []
        return noted


NOTED = []

HEAD = """from dataclasses import dataclass, field
from enum import Enum
import random
from test_saving import NOTED
from sigil import Frame, on_cleanup, sketch, use_frame, use_time
from sigil.elements import box, canvas, rule, text
from sigil.signals import computed, each, signal, when
note = NOTED.append
"""


@pytest.fixture(autouse=True)
def nothing_noted():
    NOTED.clear()


COUNTS = """
    STEP = 1
    INK = "#ff0000"

    class Tally:
        made = 0
        def __init__(self, first):
            self.total = first
        def add(self, by):
            self.total += by

    def doubled(value):
        return 2 * value

    @sketch(size=(20, 20), fps=10)
    def page():
        note("body")
        count, plain, tally = signal(0), [], Tally(100)
        times = 0
        dot = box(width=5, height=5)
        twice = computed(lambda: doubled(count()))

        @use_frame
        def turn(frame):
            nonlocal times
            count.set(count.peek() + STEP)
            times += 1
            plain.append(times)
            tally.add(1)
            dot.translate_x = times
            note((count.peek(), times, len(plain), tally.total, twice.peek()))

        @on_cleanup
        def ended():
            note("ended")

        def draw(pen):
            count()
            pen.no_stroke(); pen.fill(INK); pen.rect(0, 0, 20, 20)

        return box(canvas(draw, height=10), dot)
"""


@pytest.mark.parametrize("edit, noted, ink", [
    (("+ STEP)", "+ 10 * STEP)"), (13, 4, 4, 104, 26), "red"),
    (("STEP = 1", "STEP = 5"), (8, 4, 4, 104, 16), "red"),
    (("self.total += by", "self.total += 10 * by"), (4, 4, 4, 113, 8), "red"),
    (("return 2 * value", "return 3 * value"), (4, 4, 4, 104, 12), "red"),
    (("doubled(count())", "doubled(count()) + 1"), (4, 4, 4, 104, 9), "red"),
    (("pen.fill(INK)", 'pen.fill("#00ff00")'), (4, 4, 4, 104, 8), "lime"),
    (('INK = "#ff0000"', 'INK = "#00ff00"'), (4, 4, 4, 104, 8), "lime"),
    (("def add(self", "def left(self): return 0\n    def add(self"), (4, 4, 4, 104, 8), "red"),
    (("    STEP = 1".strip(), "# a line\n\nSTEP = 1"), (4, 4, 4, 104, 8), "red"),
], ids=["frame", "constant", "method", "function", "computed", "drawing", "drawn constant", "new method", "comment"])
def test_an_edit_of_code_that_runs_later_is_taken_in_place_and_all_goes_on_as_it_was(tmp_path, edit, noted, ink):
    page = Saved(tmp_path, COUNTS).step(2)
    assert page.log == ["body", (1, 1, 1, 101, 2), (2, 2, 2, 102, 4), (3, 3, 3, 103, 6)]
    session, shown = page.live.session, page.live.session.context.tree.root
    page.save(edit)
    page.step()
    # The body was not run again, nothing ended, and what it made is what is shown.
    assert page.log == [noted] and page.live.session is session and session.context.tree.root is shown
    assert page.live.image.pixel(10, 5) == ((255, 0, 0, 255) if ink == "red" else (0, 255, 0, 255))
    assert page.live.generation == 2 and page.reports == []
    # Only what is written now is what a restart begins with.
    page.live.restart()
    page.step()
    assert page.log[:2] == ["ended", "body"]


HOLDING = """
    class Base:
        def rate(self): return 1

    class Ball(Base):
        def __init__(self): self.x = 0
        def rate(self): return super().rate() + 1
        def plain(self): return 1

    @sketch(size=(20, 20), fps=10)
    def page():
        note("body")
        speed, heat, ball = 5, 2, Ball()
        turns = signal(0)
        twice = computed(lambda: turns() * heat)
        dot = box(width=3, height=3)

        @use_frame
        def turn(frame):
            turns.set(turns.peek() + 1)
            def by():
                return speed
            dot.rotate += by()
            note((turns.peek(), twice.peek(), dot.rotate, ball.rate(), ball.plain()))

        return box(dot)
"""


@pytest.mark.parametrize("edits", [
    [("return speed", "return 6"), (4, 8, 21, 2, 1), ("return 6", "return 7"), (5, 10, 28, 2, 1),
     ("return 7", "return speed"), (6, 12, 33, 2, 1)],
    [("dot.rotate += by()", "dot.rotate += 0"), (4, 8, 15, 2, 1), ("+= 0", "+= 1"), (5, 10, 16, 2, 1)],
    [("turns() * heat", "turns() * 10"), (4, 40, 20, 2, 1), ("turns() * 10", "turns() * heat * 3"), (5, 30, 25, 2, 1)],
    [("return super().rate() + 1", "return 7"), (4, 8, 20, 7, 1), ("return 7", "return super().rate() + 7"), (5, 10, 25, 8, 1)],
    [("def plain(self): return 1", "def plain(self): return super().rate() * 9"), (4, 8, 20, 2, 9)],
], ids=["a function within", "all of a function", "a lambda", "super", "super taken up"])
def test_an_edit_of_a_later_function_that_drops_a_variable_is_taken_in_place(tmp_path, edits):
    page = Saved(tmp_path, HOLDING).step(2)
    page.log
    for edit, noted in zip(edits[::2], edits[1::2]):
        page.save(edit)
        page.step()
        assert page.log == [noted] and page.reports == []


def test_a_later_function_that_takes_up_a_variable_has_the_body_run_again(tmp_path):
    page = Saved(tmp_path, HOLDING.replace("return speed", "return 5")).step(2)
    page.log
    page.save(("return 5", "return speed"))
    page.step()
    # What was assigned to the dot is not carried on by a new run, and the variables are.
    assert page.log == ["body", (4, 8, 5, 2, 1)] and page.reports == []


INKS = """
    @sketch(size=(20, 20), fps=10)
    def page():
        note("body")
        dot = box(width=20, height=20, GIVEN)
        LATER
        turns = 0

        @use_frame
        def turn(frame):
            nonlocal turns
            turns += 1
            note(turns)

        return dot
"""


@pytest.mark.parametrize("given, later", [
    ('background=lambda width, height: "#ff0000"', "pass"),
    ('background=["#00000000", lambda width, height: "#ff0000"]', "pass"),
    ("", 'dot.background = lambda width, height: "#ff0000"'),
], ids=["given", "in a list", "assigned"])
def test_an_edit_of_a_function_that_a_declaration_is_given_is_taken_in_place(tmp_path, given, later):
    page = Saved(tmp_path, INKS.replace("GIVEN", given).replace("LATER", later)).step(2)
    assert page.live.image.pixel(10, 10) == (255, 0, 0, 255)
    page.log
    page.save(("#ff0000", "#0000ff"))
    page.step()
    assert page.log == [4] and page.live.image.pixel(10, 10) == (0, 0, 255, 255) and page.reports == []


CACHED = """
    from functools import cache, lru_cache

    STEP, ASKED = 1, []

    def told(function):
        def wrapper(value):
            return function(value)
        return wrapper

    def counted(function):
        seen = {}
        def wrapper(value):
            return seen.setdefault(value, function(value))
        return wrapper

    class Scale:
        @cache
        def by(self, value): return value * 2
    scale = Scale()

    OVER
    def slow(value, more=0):
        ASKED.append(value)
        return value + STEP + more

    @sketch(size=(20, 20), fps=10)
    def page():
        note("body")
        turns = 0

        @use_frame
        def turn(frame):
            nonlocal turns
            turns += 1
            note((turns, slow(1), len(ASKED), scale.by(3)))

        return box()
"""


@pytest.mark.parametrize("edit, answered, by", [
    (("+ STEP", "+ 10 * STEP"), 11, 6), (("STEP, ASKED = 1", "STEP, ASKED = 5"), 6, 6), (("more=0", "more=3"), 5, 6),
    (("value * 2", "value * 5"), 2, 15),
], ids=["what it does", "what it reads", "a default", "a method"])
@pytest.mark.parametrize("over", ["@cache", "@lru_cache(maxsize=4)", "@cache\n    @told", "@told"],
                         ids=["cache", "lru_cache", "two", "a decorator of the sketch"])
def test_an_edit_of_a_decorated_function_that_only_later_code_calls_is_taken_in_place(tmp_path, over, edit, answered, by):
    page = Saved(tmp_path, CACHED.replace("OVER", over)).step(2)
    page.log
    page.save(edit)
    page.step(2)
    assert [(each[0], each[1], each[3]) for each in page.log] == [(4, answered, by), (5, answered, by)]
    assert page.reports == []


def test_a_decorator_that_keeps_what_a_function_answered_begins_with_the_edited_one(tmp_path):
    page = Saved(tmp_path, CACHED.replace("OVER", "@counted")).step(2)
    page.log
    page.save(("+ STEP", "+ 10 * STEP"))
    page.step()
    assert [each[:2] for each in page.log if each != "body"] == [(4, 11)] and page.reports == []


def test_an_edited_cleanup_is_what_runs_at_the_end(tmp_path):
    page = Saved(tmp_path, COUNTS)
    page.save(('note("ended")', 'note("closed")'))
    page.step()
    page.live.session.finish()
    assert page.log[-1] == "closed"


def test_code_taken_in_place_that_fails_is_put_back_and_the_state_goes_on(tmp_path):
    page = Saved(tmp_path, COUNTS).step(2)
    page.save(("times += 1", "times += 1 / 0"), ("STEP = 1", "STEP = 7"))
    page.step(2)
    assert "ZeroDivisionError" in page.live.error and len(page.reports) == 1
    assert page.live.namespace["STEP"] == 1 and "ended" not in page.log
    page.save(("times += 1 / 0", "times += 1"), ("STEP = 7", "STEP = 1"))
    page.step()
    assert page.live.error is None and page.log[-1][1:3] == (5, 5)


SHARED = """
    import array
    from collections import Counter, OrderedDict, deque
    from random import Random
    from types import SimpleNamespace
    import numpy

    LEVEL, SCORES = signal(0), [1]
    TICKS = 0

    class Ball:
        made = 0
        def __init__(self): self.x, self.trail = 0, [0]

    class Slotted:
        __slots__ = ("x", "y")
        def __init__(self): self.x = 0

    @sketch(size=(20, 20), fps=10)
    def page():
        note("body")
        score, trail, times = signal(0), [1, 2, 3], 5
        ball, small, plain = Ball(), Slotted(), SimpleNamespace(x=0)
        names, seen, last = {"a": [0], "b": 1}, {1, 2}, deque([1, 2], maxlen=2)
        many, ordered, chance = Counter(a=2), OrderedDict(b=1, a=2), Random(3)
        numbers, whole, raw = numpy.zeros(3), array.array("i", [1, 2]), bytearray(b"ab")
        lines = signal([signal(1)])
        doubled = computed(lambda: score() * 2 + len(trail))
        dot = box(width=5, height=5)
        shown = box(dot, each(lines, lambda line: box(width=line)))

        def turn(frame):
            pass
        turn.steps = 0

        @use_frame
        def look(frame):
            nonlocal times
            global TICKS
            quiet = 1
            note(repr((score.peek(), trail, times, ball.x, ball.trail, vars(plain), Ball.made, small.x, hasattr(small, "y"),
                  names, seen, [*last], many, [*ordered], chance.getstate() == Random(3).getstate(), numbers.tolist(),
                  whole.tolist(), raw, [line.peek() for line in lines.peek()], doubled.peek(), LEVEL.peek(), SCORES, TICKS,
                  turn.steps, dot.width, dot.background, dot.opacity)))

        @use_frame(time_step=0.05)
        def step(frame):
            note("step")

        return shown
"""
DAMAGE = """score.set(700); trail.clear(); times += 100; ball.x = 9; ball.trail.append(1); plain.y = 3
        Ball.made += 1; Ball.extra = 1; small.x = 4; small.y = 5; names["a"].append(1); names["c"] = 2; del names["b"]
        seen.add(3); last.append(9); many["a"] += 4; ordered.move_to_end("b"); chance.random(); numbers[1] = 8
        whole.append(4); raw.extend(b"c"); lines.peek()[0].set(8); lines.set([*lines.peek(), signal(2)]); doubled.peek()
        LEVEL.set(5); SCORES.append(2); TICKS += 1; turn.steps = 7
        dot.width = 33; dot.background = "red"; dot.opacity = 0.5
        FAILS"""


@pytest.mark.parametrize("further", [(), (('note("body")', 'note("body"); pad = 2'),)], ids=["put in place", "the body run again"])
@pytest.mark.parametrize("fails", ["nope", "dot.width = -3"], ids=["in the function", "in what it shows"])
def test_a_version_that_fails_in_its_first_frame_leaves_nothing_of_what_it_did(tmp_path, further, fails):
    page = Saved(tmp_path, SHARED).step(2)
    before = page.log[-3:]
    assert before[:2] == ["step", "step"]
    page.save(("quiet = 1", DAMAGE.replace("FAILS", fails)), *further)
    page.step(1)
    assert page.live.error is not None and ("began anew" in "".join(page.reports)) is bool(further)
    page.log
    page.step(2)
    assert page.log[-3:] == before


def test_a_scene_is_as_it_was_after_a_version_that_failed_in_its_first_frame(tmp_path, needs_device):
    page = Saved(tmp_path, """
        from sigil.world import group, material, point_light, scene, sphere

        @sketch(size=(20, 20), fps=10)
        def page():
            ball = sphere(1, position=(1, 2, 3), material=material("red"))
            held = group(ball)
            lamp = point_light((0, 0, 4))
            shown = scene(held, lamp, exposure=2)

            @use_frame
            def look(frame):
                quiet = 1
                note((*ball.position, ball.material.color, held.rotation.y, lamp.intensity, shown.exposure))

            return shown
    """, "device").step(1)
    before = page.log[-1]
    page.save(("quiet = 1", """ball.position.x = 9; ball.material.color = "blue"; held.rotation.y = 1
                lamp.intensity = 5; shown.exposure = 4; nope"""))
    page.step(1)
    assert "nope" in page.live.error
    page.step(1)
    assert page.log[-1] == before


def test_a_body_that_fails_leaves_nothing_of_what_it_did_to_what_goes_on(tmp_path):
    page = Saved(tmp_path, """
        discs = [[0], [1]]

        def show(disc):
            @use_frame
            def turn(frame): note(disc)
            WORK
            return box()

        @sketch(size=(20, 20), fps=10)
        def page():
            return box(each(range(2), lambda index: show(discs[index])))
    """.replace("WORK", "pass")).step(1)
    page.log
    page.save(("    pass\n", "    disc.append(5); 1 / 0\n"))
    page.step(2)
    log = page.log
    assert "ZeroDivisionError" in page.live.error and log[-2:] == [[0], [1]]


def test_two_versions_saved_before_a_picture_are_put_back_together(tmp_path):
    page = Saved(tmp_path, COUNTS).step(2)
    page.log
    page.save(("times += 1", "times += 10"))
    page.save(("times += 10", "times += 1000; plain.clear(); tally.total = 0; nope"))
    page.step(2)
    assert page.log[-1] == (4, 4, 4, 104, 8) and "nope" in page.live.error


def test_an_edit_of_the_body_runs_it_again_and_every_untouched_variable_takes_up_its_value(tmp_path):
    page = Saved(tmp_path, COUNTS).step(2)
    page.log
    page.save(("width=5, height=5", 'width=8, height=8, background="#0000ff"'))
    assert page.log == ["body"]
    page.step()
    # The version before ends once, after the new one drew.
    assert page.log == [(4, 4, 4, 104, 8), "ended"]
    assert page.live.image.pixel(10, 15) == (0, 0, 255, 255)
    page.step()
    assert page.log == [(5, 5, 5, 105, 10)] and page.reports == []


@pytest.mark.parametrize("edit, noted", [
    (("signal(0), []", "signal(50), []"), (51, 4, 1, 101, 102)),
    (("times = 0", "times = 20"), (4, 21, 4, 104, 8)),
    (("times = 0", "times = 0\n    plain.append(7)"), (4, 4, 2, 104, 8)),
    (("self.total = first", "self.total = first + 500"), (1, 4, 1, 601, 2)),
], ids=["signal", "number", "what fills it", "how one is made"])
def test_a_variable_whose_beginning_was_edited_begins_from_what_is_written_now(tmp_path, edit, noted):
    page = Saved(tmp_path, COUNTS).step(2)
    page.log
    page.save(edit)
    page.step()
    assert page.log == ["body", noted, "ended"]


def test_a_variable_begins_anew_where_what_its_beginning_reads_was_edited(tmp_path):
    page = Saved(tmp_path, """
        START = [1, 2]
        def first(): return 10 * len(START)
        @sketch(size=(20, 20), fps=10)
        def page():
            items, other = signal(START), 5
            tens = first()
            @use_frame
            def turn(frame):
                nonlocal other, tens
                other += 1; tens += 1
                items.set([*items.peek(), 0])
                note((len(items.peek()), other, tens))
            return box()
    """).step()
    assert page.log == [(3, 6, 21), (4, 7, 22)]
    page.save(("START = [1, 2]", "START = [1, 2, 3]"))
    page.step()
    # One statement begins the first two, so both are begun anew.
    assert page.log == [(4, 6, 31)]


TRACKS = """
    START = ["Drums", "Bass"]
    STYLE = [rule(".track", height=10, color="transparent", background="#ff0000")]

    @sketch(size=(40, 60), fps=10, name="tracks")
    def tracks():
        names = signal(START)
        made = 0

        @use_frame
        def record(frame):
            nonlocal made
            if made < 2 and frame.time > 0:
                made += 1
                names.set([*names.peek(), f"Track {made}"])

        def track(name):
            note(f"made {name}")
            level, seen = signal(0), 0
            muted = signal(False)

            @use_frame
            def follow(frame):
                nonlocal seen
                seen += 1
                level.set(level.peek() + 1)
                note((name, level.peek(), seen))

            on_cleanup(lambda: note(f"ended {name}"))
            return text(name, computed(lambda: f"{level()}"), classes="track")

        return box(each(names, track), stylesheet=STYLE)
"""


def test_rows_that_were_added_are_there_after_a_save_and_one_more_has_no_name_twice(tmp_path):
    page = Saved(tmp_path, TRACKS).step(3)
    page.log
    page.save(('background="#ff0000"', 'background="#00ff00"'))
    names = ["Drums", "Bass", "Track 1", "Track 2"]
    assert page.log == [f"made {name}" for name in names]
    page.step()
    # Each row goes on with what it had.
    assert page.log == [("Drums", 5, 5), ("Bass", 5, 5), ("Track 1", 4, 4), ("Track 2", 3, 3),
                        "ended Track 2", "ended Track 1", "ended Bass", "ended Drums"]
    assert [page.live.image.pixel(39, 10 * row + 1) for row in range(5)] == [(0, 255, 0, 255)] * 4 + [(0, 0, 0, 0)]
    page.save(("made < 2", "made < 3"))
    page.step(2)
    assert [each for each in page.log if isinstance(each, str)] == ["made Track 3"] and page.reports == []


FAILING = """
    LISTED = ["a", "bad", "c"]

    @sketch(size=(20, 20), fps=10)
    def page():
        names = signal(["a"])

        def row(name):
            size = {"a": 1, "c": 3}[name]
            turns = 0

            @use_frame
            def turn(frame):
                nonlocal turns
                turns += 1
                note((name, turns))
            return box(width=size, height=2)

        @use_frame
        def grow(frame):
            if frame.time > 0.15: names.set(LISTED)
        return box(each(names, row))
"""


def test_a_save_that_mends_the_component_of_a_row_that_failed_brings_it_and_the_others_go_on(tmp_path):
    page = Saved(tmp_path, FAILING).step(3)
    assert page.log == [("a", 1), ("a", 2), ("a", 3), ("c", 1), ("a", 4), ("c", 2)]
    assert "KeyError: 'bad'" in page.live.error and "size = {" in page.live.error and len(page.reports) == 1
    page.save(('"c": 3}', '"c": 3, "bad": 2}'))
    page.step()
    assert page.log == [("a", 5), ("bad", 1), ("c", 3)] and page.live.error is None and len(page.reports) == 1


def test_a_save_that_mends_a_component_that_has_only_ever_failed_brings_its_row(tmp_path):
    page = Saved(tmp_path, """
        @sketch(size=(20, 20), fps=10)
        def page():
            names = signal([])

            def row(name):
                height = {"a": 1}[name]
                return box(width=5, height=height)

            @use_frame
            def grow(frame):
                if frame.time > 0.15: names.set(["bad"])
            return box(each(names, row))
    """).step(3)
    assert "KeyError: 'bad'" in page.live.error
    page.save(('{"a": 1}[name]', '3'))
    page.step()
    assert page.live.error is None and len(page.live.session.context.tree.root.children[0].children) == 1


def test_the_car_with_no_entry_of_the_small_tower_comes_as_it_is_given_one(tmp_path):
    source = (SKETCHES / "lists" / "inner_entries.py").read_text(encoding="utf-8")
    path = tmp_path / "entries.py"
    path.write_text(source, encoding="utf-8")
    reports = []
    live = Live(path, target="cpu", pixel_ratio=1, report=reports.append)
    while live.playback.time < 2.5:
        live.step(0.05)
    assert "ENTRIES[number]" in live.error and "KeyError: '88'" in live.error and len(reports) == 1
    assert live.session.context.tree.find("88") is None and live.session.context.tree.find("46")
    path.write_text(source.replace('"46": "Keane",', '"46": "Keane", "88": "Costa",'), encoding="utf-8")
    os.utime(path, (time.time() + 9, time.time() + 9))
    assert live.poll() and live.step(0.05)
    assert live.error is None and live.session.context.tree.find("88") and len(reports) == 1


@pytest.mark.parametrize("wrong, said", [("", "KeyError: 'bad'"), ('if name == "bad": return (name for _ in "bad")', "<generator object")])
def test_a_save_that_leaves_the_mistake_in_a_row_that_failed_is_taken_without_that_row(tmp_path, wrong, said):
    page = Saved(tmp_path, FAILING.replace("size = {", f"{wrong}\n            size = {{")).step(3)
    page.log
    page.save(("height=2", "height=4"))
    page.step(2)
    assert said in page.live.error and page.log == [("a", 5), ("c", 3), ("a", 6), ("c", 4)]
    # It was told of already, and goes on being named.
    assert len(page.reports) == 1


def test_a_version_whose_row_fails_in_its_first_frame_is_put_back(tmp_path):
    page = Saved(tmp_path, FAILING.replace('"bad"', '"c"')).step(3)
    page.log
    page.save(('LISTED = ["a", "c", "c"]', 'LISTED = ["a", "c", "c", "worse"]'))
    page.step(2)
    assert "KeyError: 'worse'" in page.live.error and page.log[-3:] == [("a", 5), ("c", 3), ("c", 3)]


def test_rows_of_equal_items_each_go_on_with_what_the_one_in_their_place_had(tmp_path):
    page = Saved(tmp_path, """
        INK = "#ff0000"

        @sketch(size=(20, 20), fps=10)
        def page():
            names, made = signal(["a", "b", "a", "a"]), [0]

            def row(name):
                made[0] += 1
                number = made[0]

                @use_frame
                def turn(frame):
                    note((name, number))
                return box(width=5, height=2, background=INK)

            @use_frame
            def lose(frame):
                if frame.time > 0.15: names.set(["b", "a", "a"])
            return box(each(names, row), background=INK)
    """).step()
    assert page.log == [("a", 1), ("b", 2), ("a", 3), ("a", 4)] * 2
    page.step()
    assert page.log == [("b", 2), ("a", 3), ("a", 4)]
    page.save(('INK = "#ff0000"', 'INK = "#00ff00"'))
    page.step()
    assert page.log == [("b", 2), ("a", 3), ("a", 4)] and page.reports == []


def test_the_place_of_a_row_after_a_save_is_that_in_the_list_there_is_then(tmp_path):
    page = Saved(tmp_path, """
        @sketch(size=(20, 20), fps=10)
        def page():
            names = signal(["a", "b"])

            def row(name, place):
                turns = 0
                @use_frame
                def turn(frame):
                    nonlocal turns
                    turns += 1
                    note((name, place(), turns))
                return box(width=5, height=2)
            return box(each(names, row))
    """).step()
    assert page.log == [("a", 0, 1), ("b", 1, 1), ("a", 0, 2), ("b", 1, 2)]
    page.save(('signal(["a", "b"])', 'signal(["x", "b", "a"])'))
    page.step()
    assert page.log == [("x", 0, 1), ("b", 1, 3), ("a", 2, 3)] and page.reports == []


def test_what_begins_anew_in_one_component_leaves_the_others_as_they_were(tmp_path):
    page = Saved(tmp_path, TRACKS).step(3)
    page.log
    page.save(("level, seen = signal(0), 0", "level = signal(100)\n        seen = 0"))
    page.step()
    assert [each for each in page.log if isinstance(each, tuple)] == [
        ("Drums", 101, 1), ("Bass", 101, 1), ("Track 1", 101, 1), ("Track 2", 101, 1)]
    page.save(('names = signal(START)', 'names = signal([*START, "Keys"])'))
    page.step()
    noted = [each for each in page.log if isinstance(each, tuple)]
    # The names begin anew, and the rows that both have go on; the count of those that were made does too.
    assert noted == [("Drums", 102, 2), ("Bass", 102, 2), ("Keys", 101, 1)]


DIALS = """
    def dial(name, speed):
        angle = 0
        hand = box(width=5, height=5)
        @use_frame
        def turn(frame):
            nonlocal angle
            angle += speed
            note((name, angle))
        return hand

    @sketch(size=(20, 20), fps=10)
    def page():
        pad = 1
        def star(name):
            turns = 0
            @use_frame
            def look(frame):
                nonlocal turns
                turns += 1
                note((name, turns))
            return box()
        return box(
            dial("a", 1), dial("b", 100), each(["c", "d"], star), padding=pad)
"""


@pytest.mark.parametrize("edits, noted", [
    ([('dial("a", 1),', 'dial("z", 0), dial("a", 1),')], [("z", 0), ("a", 4), ("b", 400), ("c", 4), ("d", 4)]),
    ([('dial("a", 1), ', '')], [("b", 400), ("c", 4), ("d", 4)]),
    ([('dial("a", 1), dial("b", 100)', 'dial("b", 100), dial("a", 1)')], [("b", 400), ("a", 4), ("c", 4), ("d", 4)]),
    ([('dial("a", 1), dial("b", 100)', '*[dial("a", 1)], dial("b", 100)')], [("a", 4), ("b", 400), ("c", 4), ("d", 4)]),
    ([('dial("b", 100)', 'dial("b", 200)')], [("a", 4), ("b", 500), ("c", 4), ("d", 4)]),
    ([('each(["c", "d"], star)', 'each(["q"], star), each(["c", "d"], star)')],
     [("a", 4), ("b", 400), ("q", 1), ("c", 4), ("d", 4)]),
], ids=["one put first", "the first taken out", "two put about", "one moved into a list", "one edited", "a list put first"])
@pytest.mark.parametrize("before", [[], [("angle += speed", "angle  +=  speed"), ("angle = 0", "angle = 0\n        # A line.")]],
                         ids=["at once", "after one taken in place"])
def test_what_one_call_of_a_component_built_up_goes_on_with_that_call(tmp_path, edits, noted, before):
    page = Saved(tmp_path, DIALS).step(2)
    if before:
        page.save(*before)
    page.log
    page.save(*edits)
    page.step()
    assert page.log == noted and page.reports == []


@pytest.mark.parametrize("edit, noted", [
    (("speed=3", "speed=30"), [("a", 30, 4), ("b", 8, 4), ("c", 3, 4), ("d", 2, 4), ("e", 2, 4)]),
    (("RATE = 2", "RATE = 20"), [("a", 3, 4), ("b", 8, 4), ("c", 3, 4), ("d", 20, 4), ("e", 20, 4)]),
    (("speed = 3", "speed = 30"), [("a", 3, 4), ("b", 8, 4), ("c", 30, 4), ("d", 2, 4), ("e", 2, 4)]),
    (('dial("a")', 'dial("a", 7)'), [("a", 7, 4), ("b", 8, 4), ("c", 3, 4), ("d", 2, 4), ("e", 2, 4)]),
    (('dial("b", 8)', 'dial("b")'), [("a", 3, 4), ("b", 3, 4), ("c", 3, 4), ("d", 2, 4), ("e", 2, 4)]),
], ids=["default", "what a default reads", "default in the body", "given", "left out"])
def test_a_parameter_begins_with_its_call_and_with_its_default_where_that_leaves_it_out(tmp_path, edit, noted):
    page = Saved(tmp_path, """
        RATE = 2

        def look(name, speed):
            turns = 0
            @use_frame
            def turn(frame):
                nonlocal turns
                turns += 1
                note((name, speed, turns))
            return box()

        def dial(name, speed=3):
            turns = 0
            @use_frame
            def turn(frame):
                nonlocal turns
                turns += 1
                note((name, speed, turns))
            return box()

        @sketch(size=(20, 20), fps=10)
        def page():
            def inner(name, *, speed = 3):
                return look(name, speed)
            def star(name, speed=RATE):
                turns = 0
                @use_frame
                def turn(frame):
                    nonlocal turns
                    turns += 1
                    note((name, speed, turns))
                return box()
            return box(dial("a"), dial("b", 8), inner("c"), each(["d", "e"], star))
    """).step(2)
    page.log
    page.save(edit)
    page.step()
    assert page.log == noted and page.reports == []


def test_a_parameter_that_a_function_changes_goes_on_where_nothing_gives_it_another(tmp_path):
    page = Saved(tmp_path, """
        def dial(name, turns=0, by=1):
            @use_frame
            def turn(frame):
                nonlocal turns
                turns += by
                note((name, turns))
            return box()
        @sketch(size=(20, 20), fps=10)
        def page():
            return box(dial("a"), each(["b"], dial))
    """).step(2)
    page.log
    page.save(("by=1", "by=5"))
    page.step()
    assert page.log == [("a", 8), ("b", 8)]


HELD = {
    "closure": "use_frame(lambda frame: turn(count, dice, frame))",
    "partial": "use_frame(partial(turn, count, dice))",
    "keyword of a partial": "use_frame(partial(lambda frame, count, dice: turn(count, dice, frame), dice=dice, count=count))",
    "partial with a name": "step = partial(turn, count, dice)\n    use_frame(step)",
    "default argument": "use_frame(lambda frame, count=count, *, dice=dice: turn(count, dice, frame))",
}


@pytest.mark.parametrize("held", HELD.values(), ids=HELD)
def test_a_variable_goes_on_or_begins_anew_however_a_later_function_holds_it(tmp_path, held):
    source = """
        from functools import partial
        def turn(count, dice, frame):
            count.set(count.peek() + 1)
            note((count.peek(), dice.random()))
        @sketch(size=(20, 20), fps=10)
        def page():
            pad = 1
            count = signal(0)
            dice = random.Random(3)
            HELD
            return box(text(count), padding=pad)
    """.replace("HELD", held.replace("\n", "\n        "))
    page = Saved(tmp_path, source).step(2)
    page.save(("pad = 1", "pad = 2"))
    page.step()
    dice = random.Random(3)
    drawn = [dice.random() for _ in range(4)]
    # What is of no class of the sketch's goes on too, as the very same one.
    assert page.log == [(index + 1, value) for index, value in enumerate(drawn)]
    page.save(("signal(0)", "signal(100)"))
    page.step()
    assert page.log == [(101, dice.random())]
    page.save(("Random(3)", "Random(4)"))
    page.step()
    assert page.log == [(102, random.Random(4).random())] and page.reports == []


def test_an_argument_bound_with_partial_is_what_is_written_now(tmp_path):
    page = Saved(tmp_path, """
        from functools import partial
        def turn(count, by, frame):
            count.append(by)
            note([*count])
        @sketch(size=(20, 20), fps=10)
        def page():
            first, other = [1], [2]
            use_frame(partial(turn, first, 5))
            return box()
    """).step()
    page.log
    page.save(("first, 5", "first, 6"))
    page.step()
    assert page.log == [[1, 5, 5, 6]]
    page.save(("first, 6", "other, 6"))
    page.step()
    assert page.log == [[2, 6]]


DISCS = """
    from functools import partial

    @dataclass(eq=False)
    class Disc:
        x: float
        def turn(self, frame): note(("shown", self.x))

    def follow(disc, frame): note(("shown", disc.x))

    def face(disc, wide=30):
        circle = box(width=wide)
        HOW
        return circle

    @sketch(size=(20, 20), fps=10)
    def page():
        pad = 1
        discs = [Disc(0), Disc(100)]
        chosen, by_name = {discs[0]}, {"one": discs[0], discs[1]: "two"}
        lead = discs[1]

        @use_frame
        def move(frame):
            for disc in discs: disc.x += 1
            if len(discs) == 2:
                discs.append(Disc(200))
            note(("one", discs[0] in chosen, by_name["one"] is discs[0], by_name[discs[1]], lead is discs[1]))

        return box(LISTED, padding=pad)
"""


@pytest.mark.parametrize("shown", ["*[face(disc) for disc in discs]", "each(discs, face)", "each(tuple(discs), face)"],
                         ids=["called for each", "a list", "a tuple"])
@pytest.mark.parametrize("how", ["use_frame(lambda frame: follow(disc, frame))", "use_frame(partial(follow, disc))",
                                 "use_frame(lambda frame, disc=disc: follow(disc, frame))", "use_frame(disc.turn)"],
                         ids=["closure", "partial", "default argument", "method"])
def test_what_was_one_object_before_a_save_is_one_after_it(tmp_path, how, shown):
    page = Saved(tmp_path, DISCS.replace("HOW", how).replace("LISTED", shown)).step(2)
    page.log
    for index, edit in enumerate([("pad = 1", "pad = 2"), ("(width=wide)", "(width=wide, height=3)"), ("wide=30", "wide=40")]):
        page.save(edit)
        page.step()
        moved = 4 + index
        added = [("shown", 199 + moved)] if shown == "each(discs, face)" else []
        assert page.log == [("one", True, True, "two", True), ("shown", moved), ("shown", 100 + moved), *added]
    assert page.reports == []


def test_objects_whose_beginning_was_edited_are_the_new_ones_everywhere(tmp_path):
    page = Saved(tmp_path, DISCS.replace("HOW", "use_frame(disc.turn)").replace("LISTED", "each(discs, face)")).step(2)
    page.log
    page.save(("[Disc(0), Disc(100)]", "[Disc(50), Disc(500)]"))
    page.step()
    assert page.log == [("one", True, True, "two", True), ("shown", 51), ("shown", 501)]


ITEMS = {
    "a list": ("[Disc('a'), Disc('b')]", "discs", "discs"),
    "a signal": ("signal([Disc('a'), Disc('b')])", "discs", "discs.peek()"),
    "a tuple of each and a word": ("[(Disc('a'), 'one'), (Disc('b'), 'two')]", "discs", "[disc for disc, _ in discs]"),
    "values": ("{'a': Disc('a'), 'b': Disc('b')}", "discs.values()", "discs.values()"),
    "a computed": ("[Disc('a'), Disc('b')]", "computed(lambda: [*discs])", "discs"),
    "a list written there": ("None", "[Disc('a'), Disc('b')]", "()"),
}


@pytest.mark.parametrize("held", [False, True], ids=["held by the list alone", "held by a frame function too"])
@pytest.mark.parametrize("start", ["signal(0)", "0"], ids=["with a signal", "plain"])
@pytest.mark.parametrize("made, listed, gone_through", ITEMS.values(), ids=ITEMS)
def test_a_row_whose_item_is_an_object_goes_on_with_what_it_had(tmp_path, made, listed, gone_through, start, held):
    source = """
        class Disc:
            def __init__(self, name): self.name, self.x = name, START
            def move(self):
                if isinstance(self.x, int): self.x += 1
                else: self.x.set(self.x.peek() + 1)
            def at(self): return self.x if isinstance(self.x, int) else self.x.peek()

        @sketch(size=(20, 20), fps=10)
        def page():
            pad = 1
            discs = MADE

            @use_frame
            def look(frame):
                if HELD: note([disc.at() for disc in GONE_THROUGH])

            def show(disc):
                disc = disc[0] if isinstance(disc, tuple) else disc
                turns = 0
                @use_frame
                def turn(frame):
                    nonlocal turns
                    turns += 1
                    disc.move()
                    note((disc.name, turns, disc.at()))
                return box(translate_x=disc.x)

            return box(each(LISTED, show), padding=pad)
    """
    if not held:
        source = source.replace("if HELD: note([disc.at() for disc in GONE_THROUGH])", "pass")
    for name, text in {"START": start, "MADE": made, "LISTED": listed, "GONE_THROUGH": gone_through, "HELD": "True"}.items():
        source = source.replace(name, text)
    page = Saved(tmp_path, source).step(5)
    page.log
    for turns, edit in ((7, ("pad = 1", "pad = 2")), (8, ("pad = 2", "pad = 3"))):
        page.save(edit)
        page.step()
        rows = [each for each in page.log if isinstance(each, tuple)]
        assert rows == [("a", turns, turns), ("b", turns, turns)]
    assert page.reports == []


@pytest.mark.parametrize("bits, first", [
    ('signal([{"name": "a", "lit": False}, {"name": "b", "lit": False}])', "bits.peek()[0]"),
    ('signal([Bit("a"), Bit("b")])', "bits.peek()[0]"),
    ('signal({"a": Bit("a")})', 'bits.peek()["a"]'),
    ('signal(Bit("a"))', "bits.peek()"),
], ids=["dictionaries", "dataclasses", "in a dictionary", "itself"])
def test_a_variable_and_a_signal_that_held_one_object_hold_one_after_a_save(tmp_path, bits, first):
    page = Saved(tmp_path, """
        @dataclass
        class Bit:
            name: str
            lit: bool = False

        @sketch(size=(20, 20), fps=10)
        def page():
            bits, chosen, ticks = BITS, None, 0
            @use_frame
            def look(frame):
                nonlocal chosen, ticks
                ticks += 1
                chosen = chosen or FIRST
                note((ticks, chosen is FIRST))
            return box()
    """.replace("BITS", bits).replace("FIRST", first)).step(2)
    page.log
    page.save(("return box()", "return box(gap=1)"))
    page.step()
    assert page.log == [(4, True)] and page.reports == []


def test_a_list_in_a_signal_that_was_added_to_is_as_long_as_the_signal_knows_after_a_save(tmp_path):
    page = Saved(tmp_path, """
        @sketch(size=(20, 20), fps=10)
        def page():
            levels = signal([signal(0)])
            many = computed(lambda: len(levels()))
            note(many.peek())
            @use_frame
            def look(frame):
                levels.set([*levels.peek(), signal(1)])
                note(many.peek())
            return box()
    """).step(2)
    assert page.log == [1, 2, 3, 4]
    page.save(("return box()", "return box(gap=1)"))
    page.step()
    assert page.log == [1, 5] and page.reports == []


FILLED = """
    from random import shuffle
    import bisect

    def scatter(points, most):
        for index in range(most): points.append(index)

    def spread(points, most):
        scatter(points, most)

    @dataclass
    class Dot:
        x: float = 0
        v: float = 1
        def place(self, x):
            self.x = x + 0

    @sketch(size=(20, 20), fps=10)
    def page():
        pad = 1
        points = []
        def add(point):
            points.append(point)
        STATEMENT
        dots = [Dot(), Dot()]
        for dot in dots: dot.v = 5
        for index, dot in enumerate(dots):
            other = dot
            other.v += 1
        first = dots[0]
        first.x = 7
        dots[1].place(3)
        turns = 0
        @use_frame
        def turn(frame):
            nonlocal turns
            turns += 1
            points.append("later"); dots[0].x += 1
            note((turns, points[:3], len(points), [dot.v for dot in dots], [dot.x for dot in dots]))
        return box(padding=pad)
"""


@pytest.mark.parametrize("statement, edit, noted", [
    ("scatter(points, 3)", ("scatter(points, 3)", "scatter(points, 9)"), (4, [0, 1, 2], 10, [6, 6], [11, 3])),
    ("scatter(points, 3)", ("append(index)", "append(index * 2)"), (4, [0, 2, 4], 4, [6, 6], [11, 3])),
    ("spread(points, 3)", ("range(most)", "range(most + 1)"), (4, [0, 1, 2], 5, [6, 6], [11, 3])),
    ("add(5)", ("add(5)", "add(6)"), (4, [6, "later"], 2, [6, 6], [11, 3])),
    ("bisect.insort(points, 5)", ("(points, 5)", "(points, 6)"), (4, [6, "later"], 2, [6, 6], [11, 3])),
    ("scatter(points, 1)", ("dot.v = 5", "dot.v = 50"), (4, [0, "later", "later"], 5, [51, 51], [8, 3])),
    ("scatter(points, 1)", ("other.v += 1", "other.v += 2"), (4, [0, "later", "later"], 5, [7, 7], [8, 3])),
    ("scatter(points, 1)", ("first.x = 7", "first.x = 70"), (4, [0, "later", "later"], 5, [6, 6], [71, 3])),
    ("scatter(points, 1)", ("x + 0", "x + 5"), (4, [0, "later", "later"], 5, [6, 6], [8, 8])),
], ids=["a call", "what it calls", "what that calls", "a function in the body", "one of another package", "a loop",
        "a name for an item in a loop", "a name for an item", "a method"])
def test_what_a_statement_puts_in_a_variable_shows_once_that_is_edited(tmp_path, statement, edit, noted):
    page = Saved(tmp_path, FILLED.replace("STATEMENT", statement)).step(2)
    page.log
    page.save(edit)
    page.step()
    assert page.log == [noted] and page.reports == []


@pytest.mark.parametrize("edit", [("pad = 1", "pad = 2"), ("print(end=str(points)[:0])", "print(end=str(points)[:-99])"),
                                  ("count(points, 1)", "count(points, 2)"), ("seen = 1", "seen = 2")],
                         ids=["another line", "one that only prints", "a call that only reads", "what that call does"])
def test_a_line_that_only_reads_a_variable_begins_nothing(tmp_path, edit):
    page = Saved(tmp_path, FILLED.replace("STATEMENT", "count(points, 1)\n        print(end=str(points)[:0])").replace(
        "    def spread", "    def count(points, most):\n        seen = 1\n        return len(points)\n\n    def spread")).step(2)
    page.log
    page.save(edit)
    page.step()
    assert page.log == [(4, ["later"] * 3, 4, [6, 6], [11, 3])] and page.reports == []


REGISTERED = """
    import weakref
    from functools import partial

    KINDS = {}

    def kind(function):
        KINDS[function.__name__] = function
        return function

    def named(name):
        def put(function):
            KINDS[name] = function
            return function
        return put

    def into(table):
        def put(function):
            table["card"] = function
            return function
        return put

    class Kinds:
        def add(self, function):
            KINDS["card"] = function
            return function

    kinds = Kinds()

    OVER
    def card():
        return box(width=1)

    AFTER

    @sketch(size=(20, 20), fps=10)
    def page():
        note("body")
        turns = 0
        @use_frame
        def turn(frame):
            nonlocal turns
            turns += 1
            note((turns, shown.width))
        shown = BODY
        return shown
"""


@pytest.mark.parametrize("over, after, body", [
    ("@kind", "", 'KINDS["card"]()'),
    ('@named("card")', "", 'KINDS["card"]()'),
    ("@into(KINDS)", "", 'KINDS["card"]()'),
    ("@kinds.add", "", 'KINDS["card"]()'),
    ("", "kind(card)", 'KINDS["card"]()'),
    ("", 'KINDS["card"] = card', 'KINDS["card"]()'),
    ("", 'weakref.WeakKeyDictionary().update({}); setattr(kinds, "card", card)', "kinds.card()"),
], ids=["a decorator", "one that is called", "one given the table", "a method", "a call", "an assignment", "setattr"])
def test_an_edit_of_what_the_top_of_the_file_registers_shows(tmp_path, over, after, body):
    source = REGISTERED.replace("OVER", over).replace("AFTER", after).replace("BODY", body)
    page = Saved(tmp_path, source).step(2)
    page.log
    for turns, edit in ((4, ("width=1", "width=2")), (5, ("width=2", "width=3"))):
        page.save(edit)
        page.step()
        assert page.reports == [] and page.log == ["body", (turns, turns - 2)]
    assert page.reports == []


def test_what_a_loop_calls_goes_on_in_the_order_of_the_loop(tmp_path):
    page = Saved(tmp_path, DIALS.replace('dial("a", 1), dial("b", 100)', '*[dial(name, 1) for name in ("a", "b")]')).step(2)
    page.log
    page.save(('for name in ("a", "b")', 'for name in ("a", "b", "z")'))
    page.step()
    assert page.log == [("a", 4), ("b", 4), ("z", 1), ("c", 4), ("d", 4)]


def test_a_value_that_holds_a_thing_or_something_open_is_not_handed_on(tmp_path):
    page = Saved(tmp_path, """
        @sketch(size=(20, 20), fps=10)
        def page():
            log = open(__file__, encoding="utf-8")
            on_cleanup(log.close)
            chosen, dots, count = signal(None), [], signal(0)
            a, b = box(width=5, height=5), box(width=5, height=5)
            @use_frame
            def turn(frame):
                count.set(count.peek() + 1)
                chosen.set(b)
                dots.append(a)
                note((count.peek(), len(dots), chosen.peek() is b, dots[0] is a, log.closed))
            return box(a, b)
    """).step(2)
    page.log
    page.save(("box(a, b)", "box(b, a)"))
    page.step(2)
    assert page.log == [(4, 1, True, True, False), (5, 2, True, True, False)]


def test_a_scene_stands_anew_after_a_save_and_what_moved_it_goes_on(tmp_path, needs_device):
    page = Saved(tmp_path, """
        from sigil.world import cuboid, scene

        @sketch(size=(20, 20), fps=10)
        def page():
            turned, bodies = signal(0.0), []
            block = cuboid(1, 1, 1)
            block.rotation.y = turned
            @use_frame
            def turn(frame):
                turned.set(turned.peek() + 1)
                bodies.append(block)
                note((turned.peek(), len(bodies), all(each is block for each in bodies), block.rotation.y is turned))
            return scene(block)
    """, "device").step(2)
    page.log
    page.save(("cuboid(1, 1, 1)", "cuboid(1, 2, 1)"))
    page.step(2)
    assert page.live.error is None and page.log == [(4, 4, True, True), (5, 5, True, True)]


def test_objects_of_the_sketchs_own_that_hold_signals_take_over_what_theirs_held(tmp_path):
    page = Saved(tmp_path, """
        class Phase(Enum):
            NIGHT, DAY = 0, 1

        @dataclass
        class Fader:
            level: object = field(default_factory=lambda: signal(0))
            moves: int = 0
            phase: Phase = Phase.NIGHT

        @sketch(size=(40, 20), fps=10)
        def page():
            faders = {"a": Fader(), "b": Fader()}
            levels = [signal(0), signal(0)]
            seed = random.Random(3)
            def shown(level):
                return canvas(lambda pen: (pen.no_stroke(), pen.fill("#ff0000"), pen.rect(0, 0, level(), 5)), height=5)
            @use_frame
            def turn(frame):
                for fader in [*faders.values()]:
                    fader.moves += 1
                    fader.phase = Phase.DAY
                    fader.level.set(fader.level.peek() + 4)
                levels[1].set(levels[1].peek() + 5)
                if len(faders) == 2:
                    faders["c"] = Fader()
                note(([each.level.peek() for each in faders.values()], faders["a"].moves, faders["a"].phase is Phase.DAY,
                      levels[1].peek(), seed.random()))
            return box(shown(faders["a"].level), shown(levels[1]))
    """).step(2)
    expected = [([4, 4, 0], 1, True, 5), ([8, 8, 4], 2, True, 10), ([12, 12, 8], 3, True, 15), ([16, 16, 12], 4, True, 20)]
    before = page.log
    page.save(("return box(shown", "return box(gap=0, *[]) if False else box(shown"))
    page.step()
    noted = before + page.log
    assert [each[:-1] for each in noted] == expected and len({each[-1] for each in noted}) == 4
    # What is shown follows what the frame function writes.
    assert [page.live.image.pixel(x, 2)[0] for x in (14, 18)] == [255, 0]
    assert [page.live.image.pixel(x, 7)[0] for x in (18, 22)] == [255, 0]


def test_what_simulates_and_what_counts_is_taken_as_it_is(tmp_path):
    pytest.importorskip("numpy")
    page = Saved(tmp_path, """
        from collections import deque
        from functools import partial
        from types import SimpleNamespace
        import numpy
        from sigil import Graphics
        from sigil.elements import image
        from sigil.physics import Points, gravity

        @sketch(size=(20, 20), fps=10)
        def page():
            points, last = Points([(5, 0)], time_step=0.05), deque(maxlen=2)
            cells, dice, state = numpy.zeros(3), numpy.random.default_rng(4), SimpleNamespace(turns=0)
            layer = Graphics(5, 5)

            def add(total, frame):
                state.turns += 1
                total[0] += 1

            use_frame(partial(add, cells))

            @use_frame(time_step=0.05)
            def step(frame):
                points.step(frame.delta, gravity(10))

            @use_frame
            def turn(frame):
                last.append(state.turns)
                layer.clear("#ff0000")
                note((round(points.time, 2), list(last), float(cells[0]), dice.random()))

            return box(image(layer))
    """).step(2)
    before = page.log
    page.save(("box(image", "box(gap=1, *[image"), ("(layer))", "(layer)])"))
    page.step(2)
    noted = before + page.log
    assert page.reports == []
    assert [each[:3] for each in noted] == [(0.0, [1], 1.0), (0.1, [1, 2], 2.0), (0.2, [2, 3], 3.0), (0.3, [3, 4], 4.0),
                                            (0.4, [4, 5], 5.0)]
    assert len({each[-1] for each in noted}) == 5 and page.live.image.pixel(2, 2) == (255, 0, 0, 255)


def test_the_component_of_a_condition_and_its_fallback_go_on_as_rows_do(tmp_path):
    page = Saved(tmp_path, """
        @sketch(size=(20, 20), fps=10)
        def page():
            on = signal(False)
            def part(name):
                turns = 0
                @use_frame
                def turn(frame):
                    nonlocal turns
                    turns += 1
                    note((name, turns))
                return box()
            @use_frame
            def switch(frame):
                on.set(frame.time > 0.15)
            return box(when(on, lambda: part("on"), fallback=lambda: part("off")))
    """).step(1)
    page.save(("return box(when", "return box(gap=2, *[when"), ('part("off")))', 'part("off"))])'))
    page.step(2)
    assert page.log == [("off", 1), ("off", 2), ("on", 1), ("on", 2)]


def test_a_method_given_to_be_called_goes_on_with_the_object_it_is_of(tmp_path):
    page = Saved(tmp_path, """
        class Ball:
            def __init__(self, x):
                self.x = x
            def move(self, frame):
                self.x += 1
                note(self.x)
            def draw(self, pen):
                pen.no_stroke(); pen.fill("#ff0000"); pen.rect(self.x, 0, 1, 5)

        @sketch(size=(20, 20), fps=10)
        def page():
            ball = Ball(3)
            use_frame(ball.move)
            return box(canvas(ball.draw, height=5))
    """).step()
    page.save(("height=5))", "height=6))"))
    page.step()
    assert page.log == [4, 5, 6] and page.live.image.pixel(6, 2) == (255, 0, 0, 255)
    page.save(("self.x += 1", "self.x += 2"))
    page.step()
    assert page.log == [8]
    page.save(("Ball(3)", "Ball(9)"))
    page.step()
    assert page.log == [11]


def test_a_version_that_cannot_go_on_from_the_values_it_is_given_begins_anew(tmp_path):
    source = """
        @sketch(size=(20, 20), fps=10)
        def page():
            where, kind = signal(0), "a"
            on_cleanup(lambda: note("ended"))
            @use_frame
            def turn(frame):
                where.set(where.peek() + 1)
                note(where.peek())
            return box(each(computed(lambda: [where() // 3]), lambda index: text(["one", "two"][index])), when(where, box))
    """
    page = Saved(tmp_path, source).step(3)
    assert page.log == [1, 2, 3, 4]
    # A row of the second name is there, which the new version has none for.
    page.save(('["one", "two"]', '["one"]'))
    page.step()
    assert page.log == ["ended", 1, "ended"] and page.live.error is None
    assert len(page.reports) == 1 and "page began anew" in page.reports[0] and "IndexError" in page.reports[0]
    page.step()
    assert page.log == [2]


def test_a_version_that_fails_in_its_first_frame_begins_anew_and_only_then_has_failed(tmp_path):
    page = Saved(tmp_path, """
        HISTORY = []
        class Kept:
            size = 1
        @sketch(size=(20, 20), fps=10)
        def page():
            count, other = signal(0), 1
            @use_frame
            def turn(frame):
                HISTORY.append(count.peek())
                count.set(count.peek() + other)
                note(count.peek())
            return box()
    """).step(3)
    running = page.live.session
    page.log
    page.save(("other = signal(0), 1", "other = signal(0), 1; most = 3"), ("note(count.peek())", "note([5, 6, 7][count.peek()])"))
    page.step()
    assert page.log == [6] and page.live.error is None and "IndexError" in page.reports[0]
    # What stood at the top of the file begun anew as well.
    assert page.live.namespace["HISTORY"] == [0]
    # One that fails with nothing given to it too is a failure, and what ran goes on.
    running = page.live.session
    page.save(("most = 3", "most = 4"), ("size = 1", "size = 2"), ("note([5, 6, 7][count.peek()])", "note([][0])"))
    page.step(2)
    assert "IndexError" in page.live.error and page.live.session is running
    assert page.log == [7] and page.live.namespace["Kept"].size == 1


def test_a_restart_begins_everything_from_the_file(tmp_path):
    page = Saved(tmp_path, """
        SEEN = []
        @sketch(size=(20, 20), fps=10)
        def page():
            count = signal(0)
            @use_frame
            def turn(frame):
                SEEN.append(1)
                count.set(count.peek() + 1)
                note((count.peek(), len(SEEN), frame.time))
            return box()
    """).step(2)
    page.live.restart()
    page.live.step(0.0)
    assert page.log[-2:] == [(3, 3, pytest.approx(0.2)), (1, 1, 0.0)]


def test_a_step_of_its_own_goes_on_being_counted_from_where_it_was(tmp_path):
    source = """
        @sketch(size=(20, 20), fps=10)
        def page():
            @use_frame(time_step=0.25)
            def step(frame):
                note(round(frame.time, 3))
            return box(width=3)
    """
    page = Saved(tmp_path, source).step(4)
    page.save(("width=3", "width=4"))
    page.step(4)
    assert page.log == [0.25, 0.5, 0.75]


def test_a_file_beside_the_sketch_that_is_saved_has_the_body_run_again_and_go_on(tmp_path):
    parts = """
        from test_saving import NOTED
        from sigil import use_frame
        from sigil.elements import text
        from sigil.signals import signal
        MOST = 5
        class Dial:
            def __init__(self): self.turned = 0
            def turn(self): self.turned += 1
        def knob(dial):
            level = signal(0)
            @use_frame
            def turn(frame):
                dial.turn()
                level.set(level.peek() + 1)
                NOTED.append((level.peek(), dial.turned, MOST))
            return text(level)
    """
    page = Saved(tmp_path, """
        from parts import Dial, knob
        @sketch(size=(20, 20), fps=10)
        def page():
            dial = Dial()
            return box(knob(dial))
    """, parts=parts).step()
    assert page.log == [(1, 1, 5), (2, 2, 5)]
    page.save(("return box(knob", "return box(gap=3, *[knob"), ("(dial))", "(dial)])"))
    page.step()
    assert page.log == [(3, 3, 5)]
    page.save(("self.turned += 1", "self.turned += 10"), ("MOST = 5", "MOST = 6"), file="parts.py")
    page.step()
    assert page.log == [(4, 13, 6)] and page.reports == []


def test_another_sketch_function_in_the_file_begins_from_the_start(tmp_path):
    page = Saved(tmp_path, COUNTS).step(2)
    page.log
    page.save(("def page()", "def other()"))
    page.step()
    assert page.log == ["body", (1, 1, 1, 101, 2), "ended"]


def test_only_the_settings_of_the_sketch_may_be_edited(tmp_path):
    page = Saved(tmp_path, COUNTS).step(2)
    page.log
    page.save(("size=(20, 20)", "size=(30, 20)"))
    page.step()
    assert page.log == [(4, 4, 4, 104, 8)] and page.live.image.width == 30


# -- handlers -----------------------------------------------------------------------------


CLICKED = """
    BY = 1

    @sketch(size=(40, 40), fps=10)
    def page():
        note("body")
        count = signal(0)

        def add():
            count.set(count() + 1)
            note(count())

        return box(box(width=20, height=20, background="#ff0000", on_click=add))
    """


def test_a_save_that_edits_a_handler_alone_has_the_next_click_call_the_new_one_on_the_same_values(tmp_path):
    page = Saved(tmp_path, CLICKED)
    click(page)
    page.step()
    assert page.log == ["body", 1]
    page.save(("count() + 1", "count() + 10"))
    click(page)
    page.step()
    assert page.log == [11]
    page.save(('"#ff0000"', '"#0000ff"'))
    click(page)
    page.step()
    assert page.log == ["body", 21]


@pytest.mark.parametrize("edit", [("count() + 1", "count() + 10"), ('"#ff0000"', '"#0000ff"')], ids=["the handler", "the body"])
def test_a_press_queued_before_a_save_reaches_nothing_of_the_new_version(tmp_path, edit):
    page = Saved(tmp_path, CLICKED)
    page.live.session.pointer(5, 5, True)
    page.step()
    assert page.log == ["body"]
    page.live.session.pointer(5, 5, False)
    page.save(edit)
    page.step(2)
    assert [each for each in page.log if each != "body"] == []
    click(page)
    page.step()
    assert len(page.log) == 1


HOVERED = """
    @sketch(size=(40, 40), fps=10)
    def page():
        hovered = signal(False)

        @use_frame
        def look(frame):
            note(hovered())

        return box(box(width=20, height=20, margin_left=0, background="#ff0000",
                       on_pointer_enter=lambda: hovered.set(True), on_pointer_leave=lambda: hovered.set(False)))
    """


def test_what_was_under_the_pointer_and_is_moved_from_there_by_a_save_is_left(tmp_path):
    page = Saved(tmp_path, HOVERED)
    page.live.session.pointer(5, 5)
    page.step()
    assert page.log == [False, True]
    page.save(("margin_left=0", "margin_left=18"))
    assert page.step(3).log == [False] * 3
    page.live.session.pointer(30, 5)
    assert page.step().log == [True]
    # What is there still is come over again.
    page.save(('"#ff0000"', '"#0000ff"'))
    assert page.step(3).log[-1] is True and page.reports == []


@pytest.mark.parametrize("edit", [("hovered.set(False)", "hovered.set(0)"), ('"#ff0000"', '"#0000ff"')], ids=["the handler", "the body"])
@pytest.mark.parametrize("gone", [{"x": 30, "y": 30}, {"x": 5, "y": 5, "inside": False}], ids=["moved", "left the window"])
def test_a_pointer_that_went_away_as_the_sketch_was_saved_is_over_nothing_after(tmp_path, edit, gone):
    page = Saved(tmp_path, HOVERED)
    page.live.session.pointer(5, 5)
    page.step()
    page.live.session.pointer(**gone)
    page.save(edit)
    assert not page.step(3).log[-1]


def test_a_version_put_back_has_the_pointer_over_what_it_was_over(tmp_path):
    page = Saved(tmp_path, HOVERED)
    page.live.session.pointer(5, 5)
    page.step()
    page.save(("width=20,", "width=nothing,"))
    assert "NameError" in page.reports[-1]
    page.log
    assert page.step(2).log == [True, True]
    page.live.session.pointer(30, 30)
    assert page.step().log == [False]


def test_a_handler_that_raises_is_reported_once_while_the_sketch_is_shown_going_on(tmp_path):
    page = Saved(tmp_path, """
        @sketch(size=(40, 40), fps=10)
        def page():
            def fail():
                raise ValueError("no such piece")

            @use_frame
            def look(frame):
                note(frame.pointer.x)

            return box(on_pointer_move=fail, background="#ff0000", rotate=use_time())
        """)
    page.log
    for x in (3, 4, 5):
        page.live.session.pointer(x, 5)
        assert page.live.step(0.1) is not None and "no such piece" in page.live.error
    report, = page.reports
    assert report.startswith("calling a handler failed") and "on_pointer_move" in report
    assert page.log == [3, 4, 5]
    page.step()
    assert page.live.error is None


def test_a_drag_goes_on_where_the_body_ran_again_while_the_button_was_held(tmp_path):
    page = Saved(tmp_path, """
        @sketch(size=(40, 40), fps=10)
        def page():
            def move(event):
                if event.pressed and not event.has_pointer_capture():
                    event.set_pointer_capture()
                note(event.x)

            return box(box(width=20, height=20, background="#ff0000", on_pointer_move=move))
        """)
    page.live.session.pointer(5, 5, True)
    page.step()
    page.save(('"#ff0000"', '"#0000ff"'))
    page.step()
    page.log
    for x, held in ((6, None), (30, None), (31, False), (32, None)):
        page.live.session.pointer(x, 5, held)
        page.step()
        if x == 6:
            page.save(("note(event.x)", "note(0 + event.x)"))
    assert page.log == [6, 30, 31] and page.reports == []


def click(page):
    for pressed in (True, False):
        page.live.session.pointer(5, 5, pressed)


@pytest.mark.parametrize("edit", [
    ("INK = Ink(255)", "INK = Ink(0)"),
    ("return canvas(", "return box() if False else canvas("),
], ids=["the object itself", "the body"])
def test_a_save_is_taken_where_the_top_of_the_file_makes_an_object_that_is_frozen(tmp_path, edit):
    page = Saved(tmp_path, """
        @dataclass(frozen=True)
        class Ink:
            red: int

        INK = Ink(255)
        PAPER = Ink(255)

        @sketch(size=(20, 10), fps=10)
        def page():
            return canvas(lambda pen: (pen.no_stroke(), pen.fill(f"#{INK.red:02x}0000"), pen.rect(0, 0, 20, 10)), height=10)
    """).step(1)
    assert page.live.image.pixel(5, 5)[0] == 255
    page.save(edit)
    page.step()
    assert page.live.error is None
    assert page.live.image.pixel(5, 5)[0] == (0 if "Ink(0)" in edit[1] else 255)


# -- the files beside a sketch --------------------------------------------------------

WALL = """
    from ink import RED
    from tiles import side
    @sketch(size=(20, 20), fps=10)
    def page():
        note("body")
        return box(width=side(3), height=10, background=RED)
"""
INK = """
    from test_saving import NOTED
    NOTED.append("ink")
    RED = "#ff0000"
"""
TILES = """
    from functools import cache
    from test_saving import NOTED
    NOTED.append("tiles")
    TIMES = 2
    @cache
    def side(count):
        NOTED.append("side")
        return count * TIMES
"""


def test_a_file_that_nobody_edited_is_not_run_again_and_has_the_answers_it_had(tmp_path):
    page = Saved(tmp_path, WALL, ink=INK, tiles=TILES)
    assert page.log == ["ink", "tiles", "body", "side"]
    page.save(("#ff0000", "#0000ff"), file="ink.py")
    page.step()
    assert page.log == ["ink", "body"] and page.is_as_opened()
    page.save(("height=10", "height=12"))
    page.step()
    assert page.log == ["body"] and page.is_as_opened()
    page.save(("TIMES = 2", "TIMES = 4"), file="tiles.py")
    page.step()
    assert page.log == ["tiles", "body", "side"] and page.is_as_opened() and page.reports == []


@pytest.mark.parametrize("imports, wall, package", [
    ("from parts import wall", "from .ink import RED", ""),
    ("from parts import wall", "from . import ink\nRED = ink.RED", ""),
    ("from parts import wall", "from parts import ink\nRED = ink.RED", ""),
    ("import parts.wall as wall", "import parts.ink\nRED = parts.ink.RED", ""),
    ("from parts import wall", "from . import RED", "from .ink import RED"),
    ("from parts import wall", "from parts import RED", "from .ink import *"),
    ("from parts import wall", "def late():\n    from .ink import RED\n    return RED\nRED = late()", ""),
], ids=["a name", "a part", "a part by its full name", "the package itself", "what the package has", "with a star", "inside a function"])
def test_a_file_is_run_again_with_those_that_reach_an_edited_one_through_a_package(tmp_path, imports, wall, package):
    noting = "from test_saving import NOTED\nNOTED.append(__name__)\n"
    page = Saved(tmp_path, f"""
        {imports}
        from parts.plain import SIDE
        @sketch(size=(20, 20), fps=10)
        def page():
            return box(width=SIDE, height=10, background=wall.RED)
    """, **{"parts/__init__": package, "parts/ink": noting + 'RED = "#ff0000"', "parts/wall": noting + wall, "parts/plain": noting + "SIDE = 5"})
    assert sorted(page.log) == ["parts.ink", "parts.plain", "parts.wall"]
    page.save(("#ff0000", "#0000ff"), file="parts/ink.py")
    page.step()
    assert sorted(page.log) == ["parts.ink", "parts.wall"] and page.is_as_opened()
    assert page.live.image.pixel(2, 2) == (0, 0, 255, 255)


def test_a_package_that_goes_on_has_the_part_that_was_run_again(tmp_path):
    page = Saved(tmp_path, """
        import parts.ink, parts.plain
        @sketch(size=(20, 20), fps=10)
        def page():
            return box(width=parts.plain.SIDE, height=10, background=parts.ink.RED)
    """, **{"parts/__init__": 'from test_saving import NOTED\nNOTED.append("parts")', "parts/ink": 'RED = "#ff0000"', "parts/plain": "SIDE = 5"})
    page.save(('"#ff0000"', "nonsense("), file="parts/ink.py")
    page.save(("height=10", "height=12"))
    assert "parts/ink.py" in page.live.error
    page.save(("nonsense(", '"#0000ff"'), file="parts/ink.py")
    page.step()
    assert page.log == ["parts"] and page.is_as_opened() and page.live.image.pixel(2, 11) == (0, 0, 255, 255)


@pytest.mark.parametrize("held, fill", [
    ("KEPT = []", "KEPT.append(3)"),
    ("KEPT = {}", "KEPT[len(KEPT)] = 3"),
    ("KEPT = []\nclass Table:\n    rows = KEPT", "Table.rows.append(3)"),
    ("KEPT = []\nALL = [KEPT]", "import wall; wall.KEPT = wall.KEPT + [3]"),
    ("from array import array\nKEPT = array('d')", "KEPT.append(3)"),
    ("def keep(rows=[]):\n    return rows\nKEPT = keep()", "keep().append(3)"),
    ("from functools import cache\n@cache\ndef keep():\n    return []\nclass Kept:\n    def __len__(self): return len(keep())\nKEPT = Kept()",
     "keep().append(3)"),
], ids=["a list", "a dictionary", "a class", "a name", "an array", "a default", "an answer"])
def test_what_a_body_puts_in_a_file_beside_the_sketch_is_there_once_after_each_save(tmp_path, held, fill):
    page = Saved(tmp_path, f"""
        from wall import *
        from ink import RED
        @sketch(size=(20, 20), fps=10)
        def page():
            {fill}
            import wall
            note(len(wall.KEPT))
            return box(width=5 * len(wall.KEPT), height=10, background=RED)
    """, wall=held, ink='RED = "#ff0000"')
    for color, height in (("#0000ff", 11), ("#00ff00", 12)):
        page.save(("#ff0000" if height == 11 else "#0000ff", color), file="ink.py")
        page.step()
        assert page.log[-1] == 1 and page.is_as_opened()
        page.save((f"height={height - 1}", f"height={height}"))
        page.step()
        assert page.log[-1] == 1 and page.is_as_opened()


def test_what_a_file_answered_about_a_class_of_an_edited_one_is_asked_anew(tmp_path):
    page = Saved(tmp_path, """
        from tiles import wide
        from forms import Square
        @sketch(size=(20, 20), fps=10)
        def page():
            return box(width=wide(Square) + wide(Square()), height=10, background="#ff0000")
    """, forms="""
        from dataclasses import dataclass
        @dataclass(frozen=True)
        class Square:
            def side(self=None): return 3
    """, tiles="""
        from functools import cache
        @cache
        def wide(form): return form.side()
    """)
    page.save(("return 3", "return 7"), file="forms.py")
    page.step()
    assert page.is_as_opened() and page.live.image.pixel(13, 5) == (255, 0, 0, 255)


@pytest.mark.parametrize("wrong, turned", [("RED = ", 5), ('RED = "#0000ff"\nraise RuntimeError("no")', 5), ('RED = "nonsense"', 4)],
                         ids=["not compiled", "raising at its top", "failing in its first frame"])
@pytest.mark.parametrize("state", ["""
    from functools import cache
    @cache
    def state(): return {}
""", """
    KEPT = {}
    def state(): return KEPT
"""], ids=["an answer", "a table"])
def test_a_save_that_fails_leaves_the_files_beside_the_sketch_as_they_were(tmp_path, state, wrong, turned):
    page = Saved(tmp_path, """
        from ink import RED
        from counts import state
        @sketch(size=(20, 20), fps=10)
        def page():
            state()["turns"] = 0
            @use_frame
            def turn(frame):
                import counts, ink
                counts.state()["turns"] += 1
                note((state()["turns"], ink.RED))
            return canvas(lambda pen: (pen.no_stroke(), pen.fill(RED), pen.rect(0, 0, 20, 10)), height=10)
    """, ink='RED = "#ff0000"', counts=state).step(2)
    assert page.log[-1] == (3, "#ff0000")
    page.save(('RED = "#ff0000"', wrong), file="ink.py")
    # A version that fails in its first frame takes that frame from the one before it.
    assert page.step(2).log[-1] == (turned, "#ff0000")
    assert page.live.error is not None and page.live.image.pixel(2, 2) == (255, 0, 0, 255)
    page.save((wrong, 'RED = "#00ff00"'), file="ink.py")
    page.step()
    # What stands at the top of a file goes on over a save, and what a function answered begins anew.
    assert page.log[-1] == (turned + 1 if "KEPT" in state else 1, "#00ff00") and page.is_as_opened()
    assert page.live.image.pixel(2, 2) == (0, 255, 0, 255)


def test_a_file_that_was_given_its_old_text_again_after_a_failure_goes_on(tmp_path):
    page = Saved(tmp_path, WALL, ink=INK, tiles=TILES)
    page.log
    page.save(('RED = "#ff0000"', "RED ="), file="ink.py")
    assert page.live.error is not None
    page.save(("RED =", 'RED = "#ff0000"'), file="ink.py")
    page.step()
    assert page.log == [] and page.is_as_opened()
    # One that ran with the other text has it no more.
    for old, new in (("#ff0000", "#0000ff"), ("#0000ff", "#ff0000")):
        page.save((old, new), file="ink.py")
        page.step()
        assert page.log == ["ink", "body"] and page.is_as_opened()


def test_a_file_that_comes_or_goes_beside_the_sketch_is_seen_by_the_next_save(tmp_path):
    page = Saved(tmp_path, """
        from tiles import SIDE
        @sketch(size=(20, 20), fps=10)
        def page():
            return box(width=SIDE, height=10, background="#ff0000")
    """, tiles="""
        try:
            from sizes import SIDE
        except ImportError:
            SIDE = 5
    """)
    (tmp_path / "sizes.py").write_text("SIDE = 9", encoding="utf-8")
    page.save(("height=10", "height=11"))
    page.step()
    assert page.is_as_opened() and page.live.image.pixel(8, 5) == (255, 0, 0, 255)
    (tmp_path / "sizes.py").unlink()
    page.save(("height=11", "height=12"))
    page.step()
    assert page.is_as_opened() and page.live.image.pixel(8, 5)[:3] != (255, 0, 0)
    (tmp_path / "tiles.py").rename(tmp_path / "stones.py")
    page.save(("height=12", "height=13"))
    assert "tiles" in page.live.error
    page.save(("from tiles", "from stones"))
    page.step()
    assert page.is_as_opened()


def test_two_sketches_that_have_a_file_in_common_both_take_a_save_of_it(tmp_path):
    first = Saved(tmp_path, WALL, ink=INK, tiles=TILES)
    (tmp_path / "other.py").write_text(first.path.read_text(encoding="utf-8").replace("height=10", "height=15"), encoding="utf-8")
    other = Live(tmp_path / "other.py", target="cpu")
    other.step(0.0)
    for old, new in (("#ff0000", "#0000ff"), ("#0000ff", "#00ff00")):
        first.save((old, new), file="ink.py")
        first.step()
        assert other.poll()
        other.step(1.0)
        assert first.is_as_opened() and first.live.image.pixel(2, 2) == other.image.pixel(2, 12)


def test_what_a_body_only_reads_goes_on(tmp_path):
    page = Saved(tmp_path, """
        from ink import RED
        from wall import *
        @sketch(size=(20, 20), fps=10)
        def page():
            return box(box(classes="part", background=RED), *(box(width=way.wide, height=2) for way in WAYS), stylesheet=SHEET)
    """, ink='RED = "#ff0000"', wall="""
        from collections import namedtuple
        from typing import Callable, NamedTuple
        from sigil.elements import linear_gradient, rule, Stylesheet
        from sigil.shapes import circle
        from test_saving import NOTED
        NOTED.append("wall")
        class Way(NamedTuple):
            wide: int
            of: Callable = lambda: 3
        Pair = namedtuple("Pair", "one other")
        WAYS = [Way(3), Way(4)]
        PAIR, DOT = Pair([1], {2: 3}), circle()
        SHEET = Stylesheet(rule(".part", width=5, height=10), rule(".part:hover", background=linear_gradient("#ff0000", "#0000ff")))
    """)
    page.save(('"#ff0000"', '"#0000ff"'), file="ink.py")
    page.step()
    assert page.log == ["wall"] and page.is_as_opened()


def test_two_sketches_with_files_of_one_name_each_go_on_with_their_own(tmp_path):
    pages = []
    for name, times in (("one", 2), ("other", 3)):
        (tmp_path / name).mkdir()
        pages.append(Saved(tmp_path / name, WALL, ink=INK, tiles=TILES.replace("TIMES = 2", f"TIMES = {times}")))
    for color in ("#0000ff", "#00ff00"):
        for page in pages:
            page.log
            page.save(("#ff0000" if color == "#0000ff" else "#0000ff", color), file="ink.py")
            page.step()
            assert page.log == ["ink", "body"] and page.is_as_opened()


@pytest.mark.parametrize("tiles", [
    "import json, pathlib\nSIDE = json.loads((pathlib.Path(__file__).parent / 'side.json').read_text(encoding='utf-8'))",
    "import json\nfrom sigil.elements import box\nSIDE = json.load(open(FOLDER + '/side.json', encoding='utf-8'))",
    "import random\nrandom.random()\nSIDE = 10 * random.random()",
], ids=["read by its path", "opened", "by chance"])
def test_a_file_whose_top_asks_something_of_elsewhere_is_run_again_at_each_save(tmp_path, tiles):
    (tmp_path / "side.json").write_text("5", encoding="utf-8")
    page = Saved(tmp_path, """
        random.seed(4)
        from tiles import SIDE
        @sketch(size=(20, 20), fps=10)
        def page():
            return box(width=SIDE, height=10 + 5 * random.random(), background="#ff0000")
    """, tiles=tiles.replace("FOLDER", repr(str(tmp_path))))
    (tmp_path / "side.json").write_text("9", encoding="utf-8")
    page.save(("height=10", "height=12"))
    page.step()
    assert page.is_as_opened()


def test_objects_of_the_classes_of_every_file_go_on_over_saves_of_each(tmp_path):
    page = Saved(tmp_path, """
        from dials import Dial, Way
        from ink import RED
        @sketch(size=(20, 20), fps=10)
        def page():
            dial, way = Dial(), Way.UP
            @use_frame
            def turn(frame):
                dial.turn()
                note((dial.turned, type(dial) is Dial, way is Way.UP))
            return box(width=5, height=10, background=RED)
    """, ink='RED = "#ff0000"', dials="""
        from enum import Enum
        class Way(Enum):
            UP = 1
        class Dial:
            def __init__(self): self.turned = 0
            def turn(self): self.turned += 1
    """)
    page.save(("#ff0000", "#0000ff"), file="ink.py")
    page.step()
    page.save(("+= 1", "+= 10"), file="dials.py")
    page.step()
    page.save(("#0000ff", "#00ff00"), file="ink.py")
    page.step()
    page.save(("height=10", "height=12"))
    page.step()
    assert page.log == [(1, True, True), (2, True, True), (12, True, True), (22, True, True), (32, True, True)]


def test_a_file_that_was_edited_goes_on_too_once_it_is_another_that_is(tmp_path):
    page = Saved(tmp_path, WALL, ink=INK + "    SHADES = [RED, [1, 2]]\n    class Shade:\n        def of(self): return 1\n    ONE = Shade()\n",
                 tiles=TILES)
    page.save(("#ff0000", "#0000ff"), ("return 1", "return 2"), file="ink.py")
    page.step()
    page.log
    page.save(("TIMES = 2", "TIMES = 3"), file="tiles.py")
    page.step()
    assert page.log == ["tiles", "body", "side"] and page.is_as_opened()


def test_a_restart_runs_every_file_from_its_top(tmp_path):
    page = Saved(tmp_path, WALL, ink=INK, tiles=TILES)
    page.log
    page.live.restart()
    page.step()
    assert page.log == ["ink", "tiles", "body", "side"]


def test_a_sketch_that_is_a_class_has_only_the_edited_file_beside_it_run_again(tmp_path):
    page = Saved(tmp_path, """
        from ink import RED
        from tiles import side
        @sketch(size=(20, 20), fps=10)
        class Page:
            def draw(self):
                pen = self.context.canvas
                pen.no_stroke(); pen.fill(RED); pen.rect(0, 0, side(3), 10)
    """, ink=INK, tiles=TILES)
    page.log
    page.save(("#ff0000", "#0000ff"), file="ink.py")
    page.step()
    assert page.log == ["ink"] and page.is_as_opened()


@pytest.mark.parametrize("wrong", ['raise RuntimeError("no")', 'use_frame(lambda frame: 1 / 0)'],
                         ids=["in its body", "in its first frame"])
@pytest.mark.parametrize("does", ["wall.KEPT.append(3)", "wall.COUNT = 7", "wall.Table.rows = 7", "wall.keep().append(3)", "wall.Table.of['a'] = 7"])
def test_what_a_version_that_fails_did_to_a_file_that_goes_on_is_put_back(tmp_path, does, wrong):
    page = Saved(tmp_path, """
        import wall
        @sketch(size=(20, 20), fps=10)
        def page():
            wall.keep()
            @use_frame
            def turn(frame):
                note((len(wall.KEPT), wall.COUNT, wall.Table.rows, len(wall.keep()), len(wall.Table.of)))
            return box(width=5, height=10, background="#ff0000")
    """, wall="""
        from functools import cache
        KEPT = []
        COUNT = 0
        class Table:
            rows = 0
            of = {}
        @cache
        def keep(): return []
    """).step()
    page.save(("    wall.keep()\n", f"    wall.keep()\n    {does}\n    {wrong}\n"))
    page.step(2)
    assert page.live.error is not None and set(page.log) == {(0, 0, 0, 0, 0)}
    assert page.live.image.pixel(2, 2) == (255, 0, 0, 255)


def shown_with(imports, body, ink="ink"):
    """A sketch that imports some things beside a color, and whose body is some lines."""
    return (f"\n{textwrap.dedent(imports)}\nfrom {ink} import RED\n@sketch(size=(20, 20), fps=10)\ndef page():\n"
            + textwrap.indent(textwrap.dedent(body), "    "))


RED = 'RED = "#ff0000"'


@pytest.mark.parametrize("wall", [
    "class Palette(dict):\n    items = ['a', 'b']\nHELD = Palette(a=1)",
    "class Quiet(dict):\n    def __len__(self): raise RuntimeError('walked')\nHELD = Quiet(a=1)",
    "class Rows(list):\n    def __iter__(self): raise RuntimeError('walked')\nHELD = Rows([1])",
    "class Turned(list):\n    turns = 0\n    def __iter__(self):\n        self.turns += 1\n        return iter([1])\nHELD = Turned([1])",
    "from types import SimpleNamespace\nHELD = SimpleNamespace(a=1)\nHELD.__dict__[3] = 4\nglobals()[3] = 4",
], ids=["items is a list", "no length", "nothing to go through", "counting", "a number for a name"])
def test_a_sketch_opens_and_is_saved_whatever_a_file_beside_it_holds(tmp_path, wall):
    page = Saved(tmp_path, shown_with("import wall", "return box(width=5 + getattr(wall.HELD, 'turns', 0), height=9, background=RED)"),
                 ink=RED, wall=wall)
    assert page.live.image.pixel(4, 4) == (255, 0, 0, 255) and page.live.image.pixel(5, 4) != (255, 0, 0, 255)
    page.save(("#ff0000", "#0000ff"), file="ink.py")
    page.step()
    assert page.live.error is None and page.is_as_opened()


@pytest.mark.parametrize("wrong", ["use_frame(lambda frame: 1 / 0)", 'raise RuntimeError("no")'], ids=["in its first frame", "in its body"])
def test_a_file_that_a_version_which_failed_did_not_import_is_read_again_and_watched_once_it_is_imported(tmp_path, wrong):
    page = Saved(tmp_path, shown_with("from slabs import SIDE", "return box(width=SIDE, height=9, background=RED)"), ink=RED, slabs="SIDE = 5")
    page.save(("from slabs import SIDE", "SIDE = 6"), ("    return box", f"    {wrong}\n    return box"))
    page.step(2)
    assert page.live.error is not None
    slabs = tmp_path / "slabs.py"
    slabs.write_text("SIDE = 15", encoding="utf-8")
    page.save(("SIDE = 6", "from slabs import SIDE"), (f"    {wrong}\n", ""))
    page.step(2)
    assert page.is_as_opened() and page.live.image.pixel(12, 3) == (255, 0, 0, 255)
    page.save(("SIDE = 15", "SIDE = 9"), file="slabs.py")
    page.step()
    assert page.is_as_opened()


A_FUNCTION = """
    import wall
    from ink import RED
    @sketch(size=(20, 20), fps=10)
    def page():
        use_frame(lambda frame: note((len(wall.KEPT), wall.COUNT)))
        return box(width=5, height=9, background=RED)
"""
A_CLASS = """
    import wall
    from ink import RED
    @sketch(size=(20, 20), fps=10)
    class Page:
        def draw(self):
            note((len(wall.KEPT), wall.COUNT))
            self.context.canvas.fill(RED)
"""


@pytest.mark.parametrize("source", [A_FUNCTION, A_CLASS], ids=["a function", "a class"])
@pytest.mark.parametrize("does", ["wall.KEPT.append(3)", "wall.COUNT = 7", "keep = wall.KEPT; keep += [3]"])
@pytest.mark.parametrize("file", ["ink.py", None], ids=["a file beside it", "its own"])
def test_what_a_top_that_raises_did_to_a_file_that_goes_on_is_put_back(tmp_path, source, does, file):
    page = Saved(tmp_path, source, ink=RED, wall="KEPT = []\nCOUNT = 0")
    line = RED if file else "from ink import RED"
    page.save((line, f'import wall; {does}; raise RuntimeError("no")\n{line}'), file=file)
    assert page.live.error is not None
    page.live.touch()
    assert page.step().log[-1] == (0, 0)


@pytest.mark.parametrize("does", ["wall.KEPT.append(3)", "wall.COUNT = 7"])
def test_what_a_frame_that_fails_of_a_class_did_to_a_file_that_goes_on_is_put_back(tmp_path, does):
    page = Saved(tmp_path, A_CLASS, ink=RED, wall="KEPT = []\nCOUNT = 0")
    page.save(("        note(", f"        {does}; 1 / 0\n        note("))
    page.step(2)
    assert page.live.error is not None and page.log[-1] == (0, 0)


@pytest.mark.parametrize("does", ["wall.DOT.line_to(9, 9)", "DOT.close()", "wall.Way.UP.used = 4"])
def test_what_a_body_that_fails_did_to_a_path_or_a_member_of_an_enumeration_is_not_there(tmp_path, does):
    page = Saved(tmp_path, shown_with("import wall\nfrom wall import DOT", """
        use_frame(lambda frame: note((len(DOT.segments()), wall.Way.UP.used)))
        return box(width=5, height=9, background=RED)
    """), ink=RED, wall="""
        from enum import Enum
        from sigil import Path
        DOT = Path.rect(0, 0, 3, 3)
        class Way(Enum):
            UP = 1
            def __init__(self, number): self.used = 0
    """).step()
    was = page.log[-1]
    page.save(("    use_frame", f"    {does}\n    raise RuntimeError('no')\n    use_frame"))
    assert page.live.error is not None and page.step().log[-1] == was


WIDE = "from sigil.text import layout\ndef measured(): return layout('MIW', font_family='{family}', font_size=5).width\n"


@pytest.mark.parametrize("wall", ["WIDE = measured()\ndef wide(): return WIDE", "from functools import cache\nwide = cache(measured)"],
                         ids=["at its top", "by a function"])
@pytest.mark.parametrize("where", ["the top", "the body"])
def test_a_text_that_was_measured_is_measured_anew_in_a_font_that_a_save_registers(tmp_path, wall, where):
    family = f"Saved {tmp_path.name}"
    page = Saved(tmp_path, shown_with("from sigil.text import register_font\nimport wall", """
        pass
        return box(width=wall.wide(), height=9, background=RED)
    """), ink=RED, wall=WIDE.format(family=family) + wall)
    register = f"register_font({str(SKETCHES / 'twoadvanced_v4' / 'stage-wide.ttf')!r}, family={family!r})"
    page.save(("import wall", f"{register}\nimport wall") if where == "the top" else ("pass", register))
    page.step()
    # One that is opened now finds the font there from the start, which the top of a file is run too early for where a body registers it.
    if where == "the body":
        page.save(("#ff0000", "#0000ff"), file="ink.py")
        page.step()
    assert page.is_as_opened()


def test_a_text_is_measured_anew_where_the_font_that_is_registered_comes_from_an_edited_file(tmp_path):
    family = f"Saved {tmp_path.name}"
    page = Saved(tmp_path, shown_with(f"from sigil.text import register_font\nfrom faces import FACE\nregister_font(FACE, family={family!r})\nimport wall",
                                      "return box(width=wall.WIDE, height=9, background=RED)"),
                 ink=RED, faces=f"FACE = {str(SKETCHES / "twoadvanced_v4/stage-wide.ttf")!r}", wall=WIDE.format(family=family) + "WIDE = measured()")
    before = page.live.image
    page.save(("twoadvanced_v4/stage-wide", "rota_draconis/UnifrakturMaguntia-Book"), file="faces.py")
    page.step()
    assert page.is_as_opened() and page.live.image != before


def test_what_goes_by_a_setting_of_another_package_is_worked_out_anew_where_that_is_edited(tmp_path):
    import decimal
    page = Saved(tmp_path, shown_with("import decimal\ndecimal.getcontext().prec = 1\nimport tiles", """
        return box(width=tiles.WIDE, height=9, background=RED)
    """), ink=RED, tiles="from decimal import Decimal\nWIDE = float(Decimal(25) / 2)")
    try:
        page.save(("prec = 1", "prec = 3"))
        page.step()
        assert page.is_as_opened()
    finally:
        decimal.setcontext(decimal.Context())


@pytest.mark.parametrize("shapes, squares, edit", [
    ("class Shape: pass\ndef widths(): return [kind.side for kind in Shape.__subclasses__()]", "side = 3", ("side = 3", "side = 4")),
    ("from abc import ABC\nclass Shape(ABC): pass\ndef widths(): return [3 if issubclass(Other, Shape) else 6]\nclass Other: pass",
     "side = 3\nimport shapes\nShape.register(shapes.Other)", ("Shape.register(shapes.Other)", "")),
], ids=["the classes made of it", "a class said to be of it"])
def test_what_a_class_of_a_file_that_was_not_edited_has_to_do_with_is_there_once(tmp_path, shapes, squares, edit):
    page = Saved(tmp_path, shown_with("import shapes, squares", """
        note(len(shapes.widths()))
        return box(*(box(width=side, height=3, background=RED) for side in shapes.widths()))
    """), ink=RED, shapes=shapes, squares=f"from shapes import Shape\nclass Square(Shape):\n    {squares}")
    page.save(edit, file="squares.py")
    page.step()
    assert set(page.log) == {1} and page.is_as_opened()
    page.save(("#ff0000", "#0000ff"), file="ink.py")
    page.step()
    assert set(page.log) == {1} and page.is_as_opened()


@pytest.mark.parametrize("held, does", [
    ("from operator import itemgetter\nPICK = itemgetter(0)\ndef side(): return PICK((4, 9))", "import operator; wall.PICK = operator.itemgetter(1)"),
    ("from decimal import Context, Decimal\nHOW = Context(prec=1)\ndef side(): return float(HOW.divide(Decimal(25), Decimal(2)))", "wall.HOW.prec = 3"),
    ("from xml.etree import ElementTree\nTREE = ElementTree.fromstring('<g/>')\ndef side(): return 3 + 3 * len(TREE)",
     "wall.ElementTree.SubElement(wall.TREE, 'a')"),
    ("class Tag(str): pass\nTAG = Tag('a')\nTAG.hits = 0\ndef side(): return 3 + 3 * TAG.hits", "wall.TAG.hits += 1"),
    ("from types import new_class\nTable = new_class('Table')\nTable.rows = 0\ndef side(): return 3 + 3 * Table.rows", "wall.Table.rows += 1"),
    ("from functools import partial\nCALLED = partial(print)\ndef side(): return 3 + 3 * vars(CALLED).get('times', 0)", "wall.CALLED.times = 1"),
    ("SIZE = (1, 0)\ndef side(): return 9 if SIZE[0] is True else 3", "wall.SIZE = (True, 0)"),
    ("__all__ = ['side']\ndef side(): return 3 + 3 * len(__all__)", "wall.__all__.append('page')"),
    ("from collections import deque\nLAST = deque([1])\ndef side(): return 3 + (LAST.maxlen or 0)", "wall.LAST = wall.deque([1], maxlen=2)"),
    ("from collections import defaultdict\nFOUND = defaultdict(int)\ndef side(): return 3 + FOUND.default_factory()",
     "wall.FOUND.default_factory = lambda: 4"),
], ids=["what picks an item", "a context", "a tree of XML", "a text of its own class", "a class made by a call", "a partial", "a truth for a number",
        "the names it gives", "how many it holds", "what it holds first"])
def test_what_a_body_did_to_what_shows_little_of_itself_is_gone_with_the_line_that_did_it(tmp_path, held, does):
    page = Saved(tmp_path, shown_with("import wall", f"def alter(wall): {does}\n"
                                      "alter(wall)\nreturn box(width=wall.side(), height=9, background=RED)"), ink=RED, wall=held)
    page.save(("#ff0000", "#0000ff"), file="ink.py")
    page.step()
    assert page.is_as_opened()
    page.save(("alter(wall)\n", "pass\n"))
    page.step()
    assert page.is_as_opened()


def test_a_picture_that_a_file_read_by_a_name_it_put_together_is_read_anew_once_it_is_another(tmp_path):
    from sigil import Image, io

    def paint(red):
        io.save(Image.from_rgba8(2, 2, bytes([red, 0, 0, 255] * 4)), tmp_path / "wall.png")
        os.utime(tmp_path / "wall.png", (red, red))

    paint(255)
    page = Saved(tmp_path, shown_with("import wall", "return canvas(lambda pen: pen.image(wall.photo('wall'), 0, 0, 20, 10), height=10)"),
                 ink=RED, wall="""
        from functools import cache
        from sigil import io
        from test_saving import NOTED
        NOTED.append("wall")
        @cache
        def photo(name): return io.image(f"{name}.png")
    """)
    page.save(("#ff0000", "#0000ff"), file="ink.py")
    page.step()
    assert page.log == ["wall"]
    paint(90)
    page.save(("#0000ff", "#00ff00"), file="ink.py")
    page.step()
    assert page.log == ["wall"] and page.is_as_opened() and page.live.image.pixel(5, 5) == (90, 0, 0, 255)


@pytest.mark.parametrize("scaled", ["with wall.scaled(3): wide = wall.side(2)", "wall.STATE['by'] = 3; wide = wall.side(2); wall.STATE['by'] = 1",
                                    "STATE.update(by=3); wide = wall.side(2); STATE.update(by=1)"],
                         ids=["by a function of the file", "by the body", "by a name the body imported"])
def test_what_a_function_answered_while_something_was_otherwise_for_a_time_is_worked_out_anew(tmp_path, scaled):
    page = Saved(tmp_path, shown_with("import wall\nfrom wall import STATE", f"{scaled}\nreturn box(width=wide, height=9, background=RED)"),
                 ink=RED, state='STATE = {"by": 1}', wall="""
        from contextlib import contextmanager
        from functools import cache
        from state import STATE
        @contextmanager
        def scaled(by):
            before, STATE["by"] = STATE["by"], by
            try: yield
            finally: STATE["by"] = before
        @cache
        def side(count): return count * STATE["by"]
    """)
    page.save((scaled, scaled.replace("3", "6", 1)))
    page.step()
    assert page.is_as_opened() and page.live.image.pixel(11, 3) == (255, 0, 0, 255)


def test_a_file_that_has_another_without_importing_it_is_run_again_with_that(tmp_path):
    page = Saved(tmp_path, shown_with("import ink, tiles", "return box(width=5, height=9, background=tiles.red())"), ink=RED,
                 tiles="import sys\nINK = sys.modules['ink']\ndef red(): return INK.RED")
    page.save(("#ff0000", "#0000ff"), file="ink.py")
    page.step()
    assert page.is_as_opened() and page.live.image.pixel(2, 2) == (0, 0, 255, 255)


def test_a_folder_that_is_no_package_by_a_file_has_the_parts_of_the_sketch_that_is_read(tmp_path):
    pages = []
    for name, color in (("one", "#ff0000"), ("other", "#00ff00")):
        (tmp_path / name).mkdir()
        pages.append(Saved(tmp_path / name, shown_with("", "return box(width=9, height=9, background=RED)", ink="pieces.ink")
                           .replace("from pieces.ink import RED", "from pieces import ink\nRED = ink.RED"), **{"pieces/ink": f"RED = '{color}'"}))
    assert [page.live.image.pixel(2, 2) for page in pages] == [(255, 0, 0, 255), (0, 255, 0, 255)]
    (tmp_path / "one" / "pieces" / "ink.py").write_text("RED = '#0000ff'", encoding="utf-8")
    pages[0].live.restart()
    assert pages[0].step().live.image.pixel(2, 2) == (0, 0, 255, 255)
