"""What a feed that the body of a sketch opened goes on with where the file is saved: the line, and each message once."""

from __future__ import annotations

import random

import pytest

from test_feed import free_port, post, send, threads, until
from test_saving import NOTED, Saved, nothing_noted  # noqa: F401

#: The ``arrive`` of each source a sketch of these tests started, in the order they were.
ARRIVES: list = []


class Playing(Saved):
    def save(self, *edits):
        super().save(*edits)
        return self


@pytest.fixture
def played(tmp_path):
    """What plays a file of the source it is given, and ends it with the test, since one that is let go ends whenever."""
    ARRIVES.clear()
    pages = []

    def play(source):
        pages.append(Playing(tmp_path, source))
        return pages[-1]

    yield play
    for each in pages:
        each.live.session.finish()


HEARS = """
    from test_feed_saving import ARRIVES
    from sigil import use_frame
    from sigil.feed import Feed
    SPEED = 1

    def ticks(arrive):
        ARRIVES.append(arrive)
        note("started")
        return lambda: note("stopped")

    @sketch(size=(20, 20), fps=10)
    def page():
        Feed(ticks, on_message=lambda message: note(message.data))
        return box(width=5)
"""

ADDRESS = """
    from sigil.feed import Feed
    FEEDS = []

    @sketch(size=(20, 20), fps=10)
    def page():
        heard = signal(0)

        def hear(message):
            heard.set(heard.peek() + 1)
            note(message.data)

        feed = Feed("udp://127.0.0.1:PORT", on_message=hear)
        note(feed)
        return box(text(computed(lambda: f"{feed.latest() and feed.latest().data}")), width=5)
"""


def test_messages_sent_before_during_and_after_a_save_are_each_heard_exactly_once_by_an_address(played):
    page = played(ADDRESS.replace("PORT", str(free_port()))).step()
    first, = page.log
    line = first._line
    sent = iter(range(100))

    def post(count):
        """Sends so many, and waits until the line has them."""
        there = len(line.arrived)
        send(first, *(b"%d" % next(sent) for _ in range(count)))
        until(lambda: len(line.arrived) == there + count, "the messages arriving")

    post(2)
    page.save(("width=5)", "width=6)"))
    second = page.log[-1]
    # The new one listens on no line of its own, and says what that of the one before does.
    assert second is not first and second.open() and second.url == first.url and len(threads()) == 1
    post(2)
    page.step()
    post(2)
    page.step(2)
    page.save(("width=6)", "width=7)")).step()
    post(1)
    page.step(2)
    assert [each for each in page.log if isinstance(each, int)] == [*range(7)]
    assert not first.open() and page.reports == [] and len(threads()) == 1


def test_two_feeds_at_one_port_are_handed_on_with_the_line_that_one_of_them_has_and_the_other_waits_for(played):
    port = free_port()
    page = played("""
        from sigil.feed import Feed

        @sketch(size=(20, 20), fps=10)
        def page():
            is_first = signal(True)

            def listening(name):
                Feed("udp://127.0.0.1:PORT", on_message=lambda message: note((name, message.data)))
                return box(height=5)

            @use_frame
            def turn(frame):
                is_first.set(int(frame.time * 10 + 0.5) % 4 < 2)

            return box(when(is_first, lambda: listening("one"), lambda: listening("other")), width=5)
    """.replace("PORT", str(port))).step()
    for number in range(24):
        post(port, number)
        if number % 3 == 2:
            page.save((f"width={5 + number // 3}", f"width={6 + number // 3}"))
        page.step()
    page.step(2)
    log = page.log
    assert [number for _, number in log] == [*range(24)] and {name for name, _ in log} == {"one", "other"}
    assert page.reports == [] and len(threads()) == 1


def test_a_source_goes_on_over_a_save_and_what_it_sends_is_heard_exactly_once(played):
    page = played(HEARS).step()
    arrive, = ARRIVES
    arrive(1)
    page.save(("width=5", "width=6"))
    arrive(2)
    page.step()
    arrive(3)
    page.step(2)
    assert page.log == ["started", 1, 2, 3] and ARRIVES == [arrive]
    # What was edited elsewhere in the file moves the source in it, and leaves it as it is.
    page.save(("SPEED = 1", "SPEED = 1\n\n\nMORE = 2"), ("width=6", "width=MORE")).step()
    arrive(4)
    page.step()
    page.live.session.finish()
    arrive(5)
    assert page.log == [4, "stopped"] and ARRIVES == [arrive]


@pytest.mark.parametrize("edit", [
    ('note("started")', 'note("started"); SPEED * 2'), ("Feed(ticks,", "Feed(lambda arrive: ticks(arrive),"),
], ids=["its text", "another"])
def test_a_source_that_was_edited_starts_anew_and_the_one_before_is_stopped_once_the_new_version_drew(played, edit):
    page = played(HEARS).step()
    page.save(edit)
    assert page.log == ["started", "started"]
    page.step()
    before, now = ARRIVES
    before(1)
    now(2)
    page.step()
    assert page.log == ["stopped", 2]


@pytest.mark.parametrize("address, in_the_body", [("ticks", (False, None)), ('"udp://127.0.0.1:PORT"', (True, 1))],
                         ids=["a source", "an address"])
def test_what_a_feed_says_after_a_save_is_as_it_was_in_every_frame_and_for_a_source_not_yet_in_the_body(played, address, in_the_body):
    port = free_port()
    page = played("""
        from test_feed_saving import ARRIVES
        from sigil.feed import Feed

        def ticks(arrive):
            ARRIVES.append(arrive)
            return lambda: None

        def said(feed):
            latest = feed.latest.peek()
            return feed.open.peek(), latest and latest.data

        @sketch(size=(20, 20), fps=10)
        def page():
            feed = Feed(ADDRESS)
            note(said(feed))
            use_frame(lambda frame: note(said(feed)))
            return box(width=5)
    """.replace("ADDRESS", address).replace("PORT", str(port))).step()
    if ARRIVES:
        ARRIVES[0](1)
    else:
        post(port, 1)
    page.step()
    page.log
    page.save(("width=5", "width=6")).step(2)
    assert page.log == [in_the_body, (True, 1), (True, 1)]


def test_what_a_source_reads_is_part_of_it(played):
    page = played(HEARS.replace("ARRIVES.append(arrive)", "ARRIVES.append(arrive); SPEED")).step()
    page.save(("width=5", "width=6"), ("SPEED = 1", "SPEED = 3")).step()
    assert page.log == ["started", "started", "stopped"]


DESK = """
    from test_feed_saving import ARRIVES
    from sigil.feed import Feed
    RATE = 1

    class Desk:
        def __init__(self):
            self.opened = 0

        def rate(self):
            return 1

        def open(self, arrive):
            self.opened += 1
            ARRIVES.append(arrive)
            note(("started", self.opened, self.rate() * RATE))
            return lambda: note("stopped")

    DESK = Desk()

    def through(arrive):
        return DESK.open(arrive)

    @sketch(size=(20, 20), fps=10)
    def page():
        desk = Desk()
        Feed(SOURCE, on_message=lambda message: note(message.data))
        return box(width=5)
"""


@pytest.mark.parametrize("source", ["DESK.open", "through", "desk.open", "lambda arrive: desk.open(arrive)"])
def test_a_source_that_is_a_method_goes_on_as_one_that_calls_it_does_and_starts_anew_where_what_it_runs_was_edited(played, source):
    page = played(DESK.replace("SOURCE", source)).step()
    arrive, = ARRIVES
    for number in range(3):
        arrive(2 * number)
        page.save((f"width={5 + number}", f"width={6 + number}"))
        arrive(2 * number + 1)
        page.step(2)
    assert page.log == [("started", 1, 1), *range(6)] and ARRIVES == [arrive] and page.reports == []
    page.save(("return 1", "return 2")).step()
    assert page.log == [("started", 2, 2), "stopped"]
    page.save(("RATE = 1", "RATE = 5"), ("width=8", "width=9")).step()
    assert page.log == [("started", 3, 10), "stopped"]
    # The one it is a method of is made anew where what makes it was edited.
    page.save(("self.opened = 0", "self.opened = 10")).step()
    assert page.log == [("started", 11, 10), "stopped"]


def test_a_source_and_what_puts_into_the_queue_it_takes_from_hold_the_same_one_after_a_save(played):
    page = played("""
        from contextlib import suppress
        from queue import Empty, Queue
        from threading import Event, Thread
        from sigil.feed import Feed

        def counted(asked):
            def source(arrive):
                ended = Event()

                def run():
                    while not ended.is_set():
                        with suppress(Empty):
                            arrive(10 * asked.get(timeout=0.01))
                            asked.task_done()

                note("started")
                Thread(target=run, daemon=True).start()
                return ended.set
            return source

        @sketch(size=(20, 20), fps=10)
        def page():
            asked, times = Queue(), 0
            Feed(counted(asked), on_message=lambda message: note(message.data))

            @use_frame
            def ask(frame):
                nonlocal times
                times += 1
                asked.put(times)
                asked.join()

            return box(width=5)
    """).step()
    page.save(("width=5", "width=6")).step(2)
    assert page.log == ["started", 10, 20, 30]
    page.save(("arrive(10 *", "arrive(100 *")).step(3)
    log = page.log
    # The one before may have taken what was asked for until it was stopped, and is told by nobody then.
    assert log[0] == "started" and log[-1] == 600 and page.reports == []
    page.live.session.finish()


def test_a_version_that_fails_leaves_the_line_with_the_one_that_goes_on_and_no_message_is_lost(played):
    page = played(HEARS).step()
    arrive, = ARRIVES
    arrive(1)
    page.save(("return box(width=5)", "return nothing"))
    arrive(2)
    page.step()
    assert page.log == ["started", 1, 2]
    # One that fails as it draws heard nothing: the line is not its own yet.
    page.save(("return nothing", "return box(width=5, background=computed(lambda: 1 / 0))"))
    arrive(3)
    page.step(2)
    assert page.log == [3] and "ZeroDivisionError" in page.live.error
    page.save(("background=computed(lambda: 1 / 0)", "height=5"))
    arrive(4)
    page.step(2)
    assert page.log == [4] and ARRIVES == [arrive]


def test_two_saves_before_a_picture_hand_the_line_on_to_the_last(played):
    page = played(HEARS).step()
    arrive, = ARRIVES
    arrive(1)
    page.save(("width=5", "width=6"))
    arrive(2)
    page.save(("width=6", "width=7"))
    arrive(3)
    page.step(2)
    assert page.log == ["started", 1, 2, 3] and ARRIVES == [arrive]


def test_a_feed_that_the_new_version_opened_and_that_never_drew_is_handed_on_too(played):
    page = played(HEARS.replace("Feed(ticks", "dict(on_message=None) or Feed(ticks")).step()
    page.save(("dict(on_message=None) or Feed(ticks", "Feed(ticks"))
    ARRIVES[0](1)
    page.save(("width=5", "width=6")).step(2)
    assert page.log == ["started", 1] and len(ARRIVES) == 1


def test_a_feed_the_new_version_does_not_open_is_closed_once_that_has_drawn(played):
    page = played(HEARS).step()
    page.save(("Feed(ticks,", "dict(ticks=ticks,"))
    assert page.log == ["started"]
    page.step()
    assert page.log == ["stopped"]


def test_an_edit_of_what_hears_leaves_the_feed_as_it_is_and_is_heard_by_from_then_on(played):
    page = played(HEARS).step()
    session = page.live.session
    ARRIVES[0](1)
    page.save(("note(message.data)", "note(10 * message.data)")).step()
    assert page.log == ["started", 10] and page.live.session is session


@pytest.mark.parametrize("edit", [
    ("total.set(total() + 1)", "total.set(total() + 1)\n        note('more')"), ("def ticks", "# what ticks\ndef ticks"),
], ids=["a line of what hears", "a comment above"])
def test_an_edit_that_moves_where_a_feed_is_opened_and_then_one_of_the_body_start_its_source_once_and_lose_nothing(played, edit):
    page = played(HEARS.replace("Feed(ticks, on_message=lambda message: note(message.data))", """
        total = signal(0)

        def heard(message):
            total.set(total() + 1)
            note((message.data, total()))

        Feed(ticks, on_message=heard)""")).step()
    arrive, = ARRIVES
    arrive("a")
    page.step()
    for number, width in enumerate((5, 6)):
        page.save(edit if number == 0 else ("SPEED = 1", "SPEED = 1\n# more"))
        arrive("b")
        page.save((f"width={width}", f"width={width + 1}"))
        arrive("c")
        page.step(2)
        arrive("d")
        page.step()
    heard = [each for each in page.log if each != "more"]
    assert heard == ["started", *zip("abcdbcd", range(1, 8))] and ARRIVES == [arrive] and page.reports == []


def test_the_feed_of_each_row_goes_on_with_the_line_of_the_row_of_its_key(played):
    page = played("""
        from test_feed_saving import ARRIVES
        from sigil.feed import Feed

        def dial(name):
            def turned(arrive):
                ARRIVES.append((name, arrive))
                return lambda: note(f"stopped {name}")

            Feed(turned, on_message=lambda message: note((name, message.data)))
            return box(height=5)

        @sketch(size=(20, 20), fps=10)
        def page():
            names = signal(["a", "b", "c"])
            return box(each(names, dial), width=5)
    """).step()
    for name, arrive in ARRIVES:
        arrive(1)
    page.save(("width=5", "width=6"), ('["a", "b", "c"]', '["c", "a", "d"]')).step(2)
    assert sorted(each for each in page.log if isinstance(each, tuple)) == [("a", 1), ("c", 1)]
    assert [name for name, _ in ARRIVES] == ["a", "b", "c", "d"]
    for name, arrive in ARRIVES:
        arrive(2)
    page.step()
    assert page.log == [("c", 2), ("a", 2), ("d", 2)]


def test_the_rules_a_line_is_heard_by_are_those_of_the_new_version(played):
    page = played(HEARS).step()
    for number in range(5):
        ARRIVES[0](number)
    page.save(("message.data))", "message.data), capacity=2, decode=str)")).step(2)
    assert page.log == ["started", "3", "4"]
    for number in range(5):
        ARRIVES[0](number)
    page.step()
    assert page.log == ["3", "4"]


def test_what_is_read_and_the_latest_go_on_too(played):
    page = played("""
        from test_feed_saving import ARRIVES
        from sigil.feed import Feed

        def ticks(arrive):
            ARRIVES.append(arrive)
            return print

        @sketch(size=(20, 20), fps=10)
        def page():
            feed = Feed(ticks)
            latest = computed(lambda: note(feed.latest() and feed.latest().data) or 5)
            on_cleanup(lambda: note("ended"))

            @use_frame
            def turn(frame):
                if frame.time > 0.15:
                    note([message.data for message in feed.read()])
            return box(width=5, height=latest)
    """)
    ARRIVES[0](1)
    page.step()
    assert page.log == [None, 1]
    page.save(("width=5", "width=6"))
    # The picture of the new version shows what came last from its first frame on, and nobody has read that yet.
    assert page.log[-1] == 1
    page.step()
    ARRIVES[0](2)
    page.step()
    assert page.log == [[], "ended", [1, 2], 2]


def test_the_counts_of_a_feed_go_on_over_a_save(played):
    page = played("""
        from test_feed_saving import ARRIVES
        from sigil.feed import Feed

        def ticks(arrive):
            ARRIVES.append(arrive)
            return print

        @sketch(size=(20, 20), fps=10)
        def page():
            feed = Feed(ticks, capacity=2)

            @use_frame
            def turn(frame):
                note((feed.received(), feed.dropped()))
            return box(width=5)
    """).step()
    for number in range(5):
        ARRIVES[0](number)
    page.step()
    assert page.log[-1] == (5, 3)
    page.save(("width=5", "width=6"))
    page.step()
    ARRIVES[0](5)
    page.step()
    assert page.log[-1] == (6, 4)


def test_a_version_that_began_anew_goes_on_with_the_line_too(played):
    page = played("""
        from test_feed_saving import ARRIVES
        from sigil.feed import Feed
        WIDEST = 100

        def ticks(arrive):
            ARRIVES.append(arrive)
            note("started")
            return lambda: note("stopped")

        @sketch(size=(20, 20), fps=10)
        def page():
            heard = signal(0)

            def hear(message):
                heard.set(message.data)

            Feed(ticks, on_message=hear)
            return box(width=computed(lambda: {0: 1, 7: 2}[heard()]), height=5)
    """).step()
    arrive, = ARRIVES
    arrive(7)
    page.step()
    # It cannot go on from what was heard, and begins without.
    page.save(("7: 2}", "8: 2}"), ("height=5", "height=6"))
    arrive(8)
    page.step(2)
    assert page.log == ["started"] and ARRIVES == [arrive] and page.live.error is None
    assert "began anew" in page.reports[-1]


def test_a_source_that_raises_in_a_saved_version_is_told_by_the_line_that_gives_it(played):
    page = played(HEARS).step()
    page.save(('note("started")', "1 / 0"))
    ARRIVES[0](1)
    page.step()
    assert page.log == ["started", 1]
    assert "raised by the source that is given to a feed here:" in page.live.error and "Feed(ticks, on_message" in page.live.error


OPENED = """
    import json
    from test_feed_saving import ARRIVES, NAMED
    from sigil.feed import Feed
    from sigil.signals import error_boundary

    def dial(name):
        def turned(arrive):
            if name.startswith("refused"):
                raise OSError(name)
            ARRIVES.append((name, arrive))
            return lambda: note(name)

        total = signal(0)
        feed = Feed(turned, decode=json.loads, on_message=lambda message: total.set(total.peek() + message.data))
        return box(width=total, height=3, opacity=computed(lambda: 0.5 if feed.error() else 1),
                   background=computed(lambda: "#ff0000" if feed.latest() is None else f"hsl({feed.latest().data * 40} 80% 50%)"))

    @sketch(size=(40, 60), fps=10)
    def page():
        names = signal([])
        use_frame(lambda frame: names.set([*NAMED]))
        return box(each(names, lambda name: error_boundary(lambda: dial(name), lambda: box(height=3, background="#00ff00"))), width=40)
"""
#: The rows a page of these tests is to have now.
NAMED: list[str] = []


@pytest.mark.filterwarnings("ignore::UserWarning")
@pytest.mark.parametrize("seed", range(6))
def test_a_page_whose_feeds_opened_failed_were_saved_over_and_ended_is_the_picture_of_a_fresh_one(played, tmp_path_factory, seed):
    chance = random.Random(seed)
    NAMED.clear()
    page = played(OPENED)
    sent: dict[str, list[bytes]] = {}
    width, made = 40, 0
    for _ in range(60):
        what = chance.choice(["open", "open refused", "end", "send", "send", "send", "save", "save what fails", "turn"])
        if what.startswith("open") and len(NAMED) < 12:
            made += 1
            NAMED.insert(chance.randrange(len(NAMED) + 1), f"{'refused' if 'refused' in what else 'dial'} {made}")
        elif what == "end" and NAMED:
            NAMED.remove(chance.choice(NAMED))
        elif what == "send":
            # Whatever is sent to one that has ended is heard by nobody.
            for name, arrive in ARRIVES:
                for _ in range(chance.randrange(3)):
                    message = chance.choice([b"1", b"2", b"3", b"{oops"])
                    arrive(message)
                    if name in NAMED:
                        sent.setdefault(name, []).append(message)
        elif what == "save":
            page.save((f"width={width})", f"width={width + 1})"))
            width += 1
        elif what == "save what fails":
            page.save(("names = signal([])", "names = signal([]); nothing"))
            page.step(chance.randrange(2))
            page.save(("names = signal([]); nothing", "names = signal([])"))
        if chance.random() < 0.7:
            page.step()
    page.step(2)
    kept, started = page.live.image.rgba8(), [name for name, _ in ARRIVES]
    # No line was let go of and called again.
    assert len(started) == len({*started}) and sorted(page.log) == sorted({*started} - {*NAMED})
    ARRIVES.clear()
    fresh = Playing(tmp_path_factory.mktemp("fresh"), page.source).step()
    for name, arrive in ARRIVES:
        for message in sent.get(name, ()):
            arrive(message)
    fresh.step(2)
    assert fresh.live.image.rgba8() == kept
    fresh.live.session.finish()


BOARD = """
    from feed_doors import drawing, missing
    from sigil import use_time

    @sketch(size=(640, 260), fps=30)
    def page():
        return box(missing.departures(use_time())[0], padding=30, stylesheet=drawing.STYLESHEET)
"""


@pytest.mark.filterwarnings("ignore:a message from source could not be read")
def test_the_board_of_departures_is_as_it_would_have_been_where_it_is_edited_as_it_runs(played, tmp_path_factory, beside_a_sketch):
    beside_a_sketch("feed_doors.missing")
    page = played(BOARD).step(24)
    page.save(("padding=30", "padding=40")).step(8)
    unedited = Playing(tmp_path_factory.mktemp("unedited"), BOARD.replace("padding=30", "padding=40")).step(32)
    assert page.reports == [] and page.live.image.rgba8() == unedited.live.image.rgba8()
    unedited.live.session.finish()
