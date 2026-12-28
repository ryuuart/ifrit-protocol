"""A feed that a component opens: who hears its messages, when in a frame, and what becomes of it as the component ends."""

import gc
import json
import random
import re
import threading
import tracemalloc
import warnings
from collections import Counter

import pytest

from sigil import effect, on_cleanup, on_mount, use_frame, use_time
from sigil.elements import box, canvas, column, text
from sigil.feed import Feed, Message
from sigil.signals import computed, each, error_boundary, signal, when
from sigil.testing import mount

from test_feed import LOOPBACK, free_port, nothing_is_left_running, post, send, threads, until  # noqa: F401

SMALL = {"size": (200, 100), "fps": 10, "target": "cpu"}


class Sender:
    """A source of a test's own, which counts how often it is started and stopped, and hands messages over from a thread of its own."""

    def __init__(self):
        self.arrive, self.started, self.stopped = None, 0, 0

    def __call__(self, arrive):
        self.arrive = arrive
        self.started += 1
        return self.stop

    def stop(self):
        self.stopped += 1

    def send(self, *values):
        sending = threading.Thread(target=lambda: [self.arrive(value) for value in values])
        sending.start()
        sending.join()


def showing(body):
    """Mounts a page of one component on black."""
    return mount(lambda: column(body(), background="#000000", color="white"), **SMALL)


def heard_by(page, log, count):
    """Lets frames pass until ``log`` holds so many."""
    until(lambda: page.advance() is not None and len(log) >= count, f"{count} messages being heard")


# -- what a component opens ----------------------------------------------------------------


def test_every_message_is_heard_once_in_order_on_the_thread_of_the_sketch_before_the_functions_of_the_frame():
    log, opened = [], []

    def body():
        opened.append(Feed(LOOPBACK, on_message=lambda message: log.append((message.data, threading.current_thread()))))
        use_frame(lambda frame: log.append("frame"))
        return box()

    with showing(body) as page:
        log.clear()
        send(opened[0], b"0", b"1", b"2")
        until(lambda: len(opened[0]._line.arrived) == 3, "three messages arriving")
        assert log == []
        page.advance()
        here = threading.current_thread()
        assert log == [(0, here), (1, here), (2, here), "frame"]
        page.advance()
        assert log[4:] == ["frame"]


def test_what_a_message_writes_is_in_the_picture_of_the_frame_it_is_heard_in():
    level, opened = signal(0), []

    def body():
        opened.append(Feed(LOOPBACK, on_message=lambda message: level.set(message.data)))
        return text(computed(lambda: f"level {level()}"))

    with showing(body) as page:
        send(opened[0], b"7")
        until(lambda: opened[0]._line.arrived, "the message arriving")
        assert page.advance() == 1 and page.find("level 7")


def test_a_feed_is_closed_with_the_sketch_and_with_the_row_or_the_part_that_opened_it():
    names, is_there, opened, log = signal(["one", "two"]), signal(True), {}, []

    def listening(name):
        opened[name] = Feed(LOOPBACK, on_message=lambda message: log.append((name, message.data)))
        return text(name)

    def failing():
        fails = signal(False)

        @use_frame
        def fail(frame):
            if fails():
                raise ValueError("the part")

        opened["part"] = Feed(LOOPBACK, on_message=lambda message: fails.set(True))
        return box()

    def body():
        listening("body")
        return column(each(names, listening), when(is_there, lambda: listening("condition")),
                      error_boundary(failing, lambda: text("fallback")))

    with showing(body) as page:
        assert all(feed.open() for feed in opened.values()) and len(threads()) == 5
        for feed, end in (("one", lambda: names.set(["two"])), ("condition", lambda: is_there.set(False)),
                          ("part", lambda: send(opened["part"], b"1"))):
            end()
            until(lambda: page.advance() is not None and not opened[feed].open(), f"{feed} being closed")
        assert opened["two"].open() and opened["body"].open() and len(threads()) == 2 and page.find("fallback")
        for name in ("two", "body"):
            send(opened[name], b"5")
        heard_by(page, log, 2)
        assert sorted(log) == [("body", 5), ("two", 5)]
    assert not any(feed.open() for feed in opened.values()) and not threads()


def test_a_row_on_its_way_out_hears_nothing_and_hears_what_waited_where_it_is_back():
    names, opened, log = signal(["one"]), [], []

    def listening(name):
        opened.append(Feed(LOOPBACK, on_message=lambda message: log.append(message.data)))
        return box(width=5, height=5, transition="opacity 1s linear", ending_style={"opacity": 0})

    with showing(lambda: column(each(names, listening))) as page:
        names.set([])
        page.advance()
        send(opened[0], b"1")
        until(lambda: opened[0]._line.arrived, "the message arriving")
        page.advance(3)
        assert log == [] and opened[0].open()
        names.set(["one"])
        page.advance(2)
        assert log == [1] and len(opened) == 1
        # One that hears a message by which its row goes hears no other.
        send(opened[0], b"2", b"3")
        until(lambda: len(opened[0]._line.arrived) == 2, "two messages arriving")
        [*opened[0]._heard.listeners][0].function = lambda message: (log.append(message.data), names.set([]))
        page.advance(20)
        assert log == [1, 2] and not opened[0].open()


def test_a_message_whose_function_raises_costs_that_message_alone_and_is_told_once_by_the_authors_line():
    log, opened = [], []

    def hear(message):
        if message.data == 2:
            raise ValueError("two is refused")  # here
        log.append(message.data)

    def body():
        opened.append(Feed(LOOPBACK, on_message=hear))
        use_frame(lambda frame: log.append("frame"))
        return box()

    with showing(body) as page:
        log.clear()
        send(opened[0], b"1", b"2", b"3")
        until(lambda: len(opened[0]._line.arrived) == 3, "three messages arriving")
        with pytest.raises(ValueError, match="two is refused") as raised:
            page.advance()
        assert log == [1, 3, "frame"]
        note, = raised.value.__notes__
        assert note.startswith(f"raised by the on_message of Feed({LOOPBACK!r}), which is given here:\n")
        assert "opened.append(Feed(LOOPBACK, on_message=hear))" in note
        page.advance(2)


def test_what_the_function_of_a_message_raises_is_handed_to_the_error_boundary_round_it():
    opened, log, others = [], [], []

    def part():
        def hear(message):
            log.append(message.data)
            raise ValueError(f"refused {message.data}")

        opened.append(Feed(LOOPBACK, on_message=hear))
        return text("part")

    def body():
        opened.append(Feed(LOOPBACK, on_message=lambda message: others.append(message.data)))
        return column(error_boundary(part, lambda error: text(str(error))))

    with showing(body) as page:
        for feed in opened:
            send(feed, b"1", b"2")
            until(lambda: len(feed._line.arrived) == 2, "two messages arriving")
        page.advance()
        assert page.find("refused 1") and log == [1] and others == [1, 2]
        assert opened[0].open() and not opened[1].open()


def test_the_state_of_a_feed_is_live_and_what_follows_it_is_brought_up_where_it_is_another_and_only_then():
    opened, ran = [], []

    def body():
        feed = Feed(LOOPBACK, decode=json.loads)
        opened.append(feed)

        def newest():
            ran.append(feed.latest())
            return "nothing yet" if feed.latest() is None else f"newest {feed.latest().data}"

        return column(text(computed(newest)), when(feed.open, lambda: text("open")),
                      text(computed(lambda: "well" if feed.error() is None else "not read")))

    with showing(body) as page:
        feed, = opened
        assert page.find("nothing yet") and page.find("open") and page.find("well") and ran == [None]
        assert page.advance(5) == 0
        send(feed, b"1", b"{oops")
        until(lambda: len(feed._line.arrived) == 2, "two messages arriving")
        assert page.advance(5) == 1 and page.find("newest 1") and page.find("not read") and len(ran) == 2
        send(feed, b"2")
        until(lambda: feed._line.arrived, "the message arriving")
        assert page.advance(5) == 1 and page.find("newest 2") and page.find("well")
        assert repr(feed.latest) == f"<Feed({LOOPBACK!r}).latest>" and repr(feed) == f"Feed({feed.url!r}, open=True)"
        with pytest.raises(AttributeError, match="has no attribute 'set'"):
            feed.latest.set(None)
        feed.close()
        page.advance()
        assert not page.find_all("open") and page.find("newest 2")


def test_the_counts_of_a_feed_are_live_and_none_that_a_function_heard_is_dropped():
    heard, followed, opened = Sender(), Sender(), []

    def body():
        def decode(sent):
            return sent + 0

        opened.append(Feed(heard, on_message=lambda message: None, decode=decode, capacity=5))
        opened.append(Feed(followed, capacity=5))
        return column(text(computed(lambda: "{} came, {} lost, {} not read".format(
            *(count() for count in (opened[0].received, opened[0].dropped, opened[0].undecodable))))),
            text("followed ", opened[1].received, " less ", opened[1].dropped))

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with showing(body) as page:
            assert page.find("0 came, 0 lost, 0 not read") and page.advance(3) == 0
            for _ in range(4):
                heard.send(1, 2, 3)
                followed.send(1, 2, 3)
                page.advance()
            # Those a function heard were let go of unread and are no loss, and those nobody heard or read are one.
            assert page.find("12 came, 0 lost, 0 not read") and page.find("followed 12 less 7")
            heard.send("word", *range(7))
            page.advance()
            assert page.find("20 came, 3 lost, 0 not read")
            heard.send("word", 1)
            page.advance()
            assert page.find("22 came, 3 lost, 1 not read")


def test_a_thousand_messages_in_a_frame_bring_what_follows_the_latest_up_once_and_are_each_heard():
    opened, ran, log = [], [], []

    def body():
        feed = Feed(LOOPBACK, on_message=lambda message: log.append(message.data))
        opened.append(feed)
        return text(computed(lambda: ran.append(feed.latest()) or f"{len(ran)}"))

    with showing(body) as page:
        ran.clear()
        for number in range(1000):
            opened[0]._line.deliver(b"%d" % number, "udp://here")
        page.advance()
        assert log == [*range(1000)] and len(ran) == 1 and ran[0].data == 999


def test_of_three_that_listen_the_one_whose_row_left_hears_nothing_more_and_the_others_every_message():
    names, opened, log = signal(["one", "two", "three"]), [], []

    def listening(feed, name):
        feed.listen(lambda message: log.append((name, message.data)))
        return text(name)

    def body():
        feed = Feed(LOOPBACK, on_message=lambda message: log.append(("feed", message.data)))
        opened.append(feed)
        return column(each(names, lambda name: listening(feed, name)))

    def sent(page, *numbers):
        log.clear()
        for number in numbers:
            opened[0]._line.deliver(b"%d" % number, "udp://here")
        page.advance()
        return log

    with showing(body) as page:
        # Every one hears a message before the next is heard.
        assert sent(page, 1, 2) == [(name, number) for number in (1, 2) for name in ("feed", "one", "two", "three")]
        names.set(["one", "three"])
        page.advance()
        assert sent(page, 3) == [("feed", 3), ("one", 3), ("three", 3)] and len(opened[0]._heard.listeners) == 3
        names.set(["two", "one", "three"])
        page.advance()
        assert sent(page, 4) == [("feed", 4), ("one", 4), ("three", 4), ("two", 4)]


def test_a_row_on_its_way_out_does_not_listen_and_what_came_meanwhile_is_not_made_up_for():
    names, opened, log = signal(["one"]), [], []

    def listening(name):
        opened[0].listen(lambda message: log.append(message.data))
        return box(width=5, height=5, transition="opacity 1s linear", ending_style={"opacity": 0})

    def body():
        opened.append(Feed(LOOPBACK))
        return column(each(names, listening))

    with showing(body) as page:
        names.set([])
        page.advance()
        opened[0]._line.deliver(b"1", "udp://here")
        page.advance(2)
        names.set(["one"])
        page.advance()
        opened[0]._line.deliver(b"2", "udp://here")
        page.advance()
        assert log == [2]


def test_what_listen_answers_stops_it_and_a_feed_no_component_opened_is_not_listened_to():
    opened, stops, log = [], [], []

    def body():
        feed = Feed(LOOPBACK)
        opened.append(feed)
        for name in "ab":
            stops.append(feed.listen(lambda message, name=name: log.append((name, message.data))))
        return box()

    def hear_nothing_of_the_message():
        log.append("heard")

    with showing(body) as page:
        opened[0]._line.deliver(b"1", "udp://here")
        page.advance()
        assert log == [("a", 1), ("b", 1)]
        stops[0]()
        stops[0]()
        opened[0]._line.deliver(b"2", "udp://here")
        page.advance()
        assert log[2:] == [("b", 2)]
        with pytest.raises(RuntimeError, match=r"listen\(\) of a feed is called outside the body of a component"):
            opened[0].listen(hear_nothing_of_the_message)
    with Feed(LOOPBACK) as outside, pytest.raises(RuntimeError, match="was opened outside the body of a component"):
        with showing(lambda: (outside.listen(hear_nothing_of_the_message), box())[1]):
            pass


def test_a_feed_is_closed_read_and_listened_to_on_the_thread_of_the_sketch_and_refuses_another_by_name_as_it_was():
    sender, opened, log, refused = Sender(), [], [], {}

    def body():
        feed = Feed(sender, on_message=lambda message: feed.close() if message.data is None else log.append(message.data))
        opened.append(feed)
        return text(computed(lambda: f"open {feed.open()}"))

    def elsewhere():
        for called, given in (("close", ()), ("read", ()), ("listen", (print,))):
            try:
                getattr(opened[0], called)(*given)
            except RuntimeError as error:
                refused[called] = str(error)

    with showing(body) as page:
        ending = threading.Thread(target=elsewhere, name="desk")
        ending.start()
        ending.join()
        assert [*refused] == ["close", "read", "listen"]
        assert "is called on the thread 'desk'" in refused["close"] and "send a message that says it is over" in refused["close"]
        sender.send(1)
        page.advance()
        assert log == [1] and page.find("open True") and sender.stopped == 0
        sender.send(None, 2)
        page.advance(2)
        assert log == [1] and page.find("open False") and sender.stopped == 1
    assert sender.stopped == 1


def test_a_feed_that_another_thread_opens_while_a_body_or_a_frame_runs_is_that_threads_own_and_takes_no_on_message():
    sender, opened, refused = Sender(), [], []

    def elsewhere():
        def opens():
            opened.append(Feed(sender))
            try:
                Feed(sender, on_message=print)
            except RuntimeError as error:
                refused.append(str(error))

        opening = threading.Thread(target=opens, name="desk")
        opening.start()
        opening.join()

    def body():
        elsewhere()
        use_frame(lambda frame: elsewhere())
        return text("still")

    with showing(body) as page:
        page.advance()
        assert len(opened) == sender.started == len(refused) >= 2
        assert "on the thread 'desk', and a component is of the thread that runs the sketch alone" in refused[0]
        sender.send(1)
        # Plain values, as those of a feed that belongs to no component are.
        assert opened[-1].open is True and [each.data for each in opened[-1].read()] == [1]
    assert all(feed.open for feed in opened)
    for feed in opened:
        feed.close()


# -- a source of one's own ------------------------------------------------------------------


def test_what_a_source_hands_over_from_another_thread_is_heard_in_order_in_one_frame_and_not_once_its_owner_ended():
    sender, log = Sender(), []

    def body():
        Feed(sender, on_message=lambda message: log.append((message.data, threading.current_thread())))
        return box()

    with showing(body) as page:
        sender.send(0, 1, 2)
        assert log == []
        page.advance()
        assert log == [(number, threading.current_thread()) for number in (0, 1, 2)]
        sender.send(3)
    sender.send(4)
    assert len(log) == 3 and (sender.started, sender.stopped) == (1, 1)


def test_the_source_of_a_row_is_told_to_stop_exactly_once_as_the_row_has_left():
    names, senders = signal(["one", "two"]), {"one": Sender(), "two": Sender()}
    log, feeds = [], {}

    def listening(name):
        feeds[name] = Feed(senders[name], on_message=lambda message: log.append((name, message.data)))
        on_cleanup(feeds[name].close)
        return box(width=5, height=5, transition="opacity 1s linear", ending_style={"opacity": 0})

    with showing(lambda: column(each(names, listening))) as page:
        names.set(["two"])
        page.advance(5)
        assert senders["one"].stopped == 0
        page.advance(10)
        assert senders["one"].stopped == 1 and not feeds["one"].open() and feeds["two"].open()
        for sender in senders.values():
            sender.send(1)
        page.advance()
        assert log == [("two", 1)]
    assert [(sender.started, sender.stopped) for sender in senders.values()] == [(1, 1), (1, 1)]


def test_what_a_source_hands_over_is_the_message_whatever_it_is_unless_decode_makes_another_of_it():
    sender, decoded, numbers = Sender(), Sender(), iter([1, 2])
    log, feeds = [], []

    def body():
        feeds.append(Feed(sender, on_message=log.append))
        Feed(decoded, decode=lambda value: (each for each in range(value)), on_message=log.append)
        return box()

    with showing(body) as page:
        sender.send(b"[1]", None, numbers)
        decoded.send(2)
        page.advance()
        assert [message.data for message in log] == [b"[1]", None, numbers, 0, 1]
        assert log[0].origin == feeds[0].url == repr(sender)
        assert repr(feeds[0].latest) == f"<Feed({sender!r}).latest>"


def test_a_source_whose_thread_ended_is_still_open_and_what_went_wrong_there_is_shown_where_a_message_says_it():
    def failing(arrive):
        def run():
            try:
                raise OSError("the desk is gone")
            except OSError as error:
                arrive(error)

        running = threading.Thread(target=run)
        running.start()
        return running.join

    def body():
        problem = signal("")
        feed = Feed(failing, on_message=lambda message: problem.set(str(message.data)))
        return text(computed(lambda: f"{feed.open()} {feed.error()} {problem()}"))

    with showing(body) as page:
        until(lambda: page.advance() is not None and page.find_all("True None the desk is gone"), "the error being shown")


def test_a_source_serves_a_class_that_reads_and_is_stopped_as_the_feed_is_closed_or_held_by_nothing():
    sender = Sender()
    feed = Feed(sender)
    sender.send(1, 2)
    assert feed.open and feed.error is None and [message.data for message in feed.read()] == [1, 2] and feed.latest.data == 2
    feed.close()
    feed.close()
    sender.send(3)
    assert feed.read() == [] and not feed.open and sender.stopped == 1
    feed = Feed(sender)
    del feed
    assert (sender.started, sender.stopped) == (2, 2)


def test_what_is_no_source_is_refused_at_its_line_and_so_is_one_that_answers_nothing_to_stop_it_by():
    async def waiting(arrive):
        pass

    def answers_nothing(arrive):
        pass

    def asks_for_nothing():
        pass

    for given, said in ((3, "or to a function that is given arrive"), (waiting, "asyncio.run"), (signal(1), "not to Signal"),
                        (answers_nothing, "answers what stops that, a function of no arguments, not None"),
                        (asks_for_nothing, r"write def asks_for_nothing\(arrive\)")):
        with pytest.raises(TypeError, match=said):
            Feed(given)

    def uses_the_frame(arrive):
        use_frame(lambda frame: arrive(1))
        return print

    with pytest.raises(RuntimeError, match="use_frame is called inside a source, which a feed starts once"):
        with showing(lambda: (Feed(uses_the_frame), box())[1]):
            pass


def test_a_message_that_cannot_be_read_costs_only_itself_and_is_warned_of_once_at_the_line_that_reads_it():
    log, opened = [], []

    def body():
        opened.append(Feed(LOOPBACK, on_message=lambda message: log.append(message.data), decode=lambda raw: json.loads(raw)))
        return box()

    with showing(body) as page:
        send(opened[0], b"1", b"{oops", b"2", b"oh", b"3")
        until(lambda: len(opened[0]._line.arrived) == 5, "five messages arriving")
        page.advance(3)
        assert log == [1, 2, 3]
        warned, = page.warnings
        assert "could not be read: JSONDecodeError" in str(warned.message) and warned.filename == __file__


def test_messages_past_the_capacity_are_warned_of_once_with_how_many_where_a_function_was_to_hear_them():
    sender, watched, log = Sender(), Sender(), []

    def body():
        Feed(sender, on_message=lambda message: log.append(message.data), capacity=5)
        # What only follows the newest misses none that it was to have.
        return text(computed(lambda newest=Feed(watched, capacity=5).latest: newest() and newest().data))

    with showing(body) as page:
        sender.send(*range(5))
        page.advance()
        assert log == [*range(5)] and page.warnings == []
        for _ in range(2):
            sender.send(*range(20))
            watched.send(*range(20))
            page.advance(2)
        assert log[5:] == [*range(15, 20)] * 2
        warned, = page.warnings
        assert str(warned.message).startswith("15 messages to Feed(") and "capacity=40" in str(warned.message)
        assert warned.filename == __file__


def test_a_port_that_is_held_is_warned_of_at_the_line_that_opens_the_feed():
    with Feed(LOOPBACK) as holder:
        def body():
            Feed(holder.url)
            return box()

        with showing(body) as page:
            warned, = page.warnings
            assert "did not open, and is tried again" in str(warned.message) and warned.filename == __file__


def test_a_component_that_takes_the_place_of_another_at_its_port_hears_each_message_from_there_on():
    port, is_first, items, log = free_port(), signal(True), signal(["left"]), []

    def listening(name):
        Feed(f"udp://127.0.0.1:{port}", on_message=lambda message: log.append((name, message.data)))
        return text(name)

    with showing(lambda: column(when(is_first, lambda: listening("first"), fallback=lambda: listening("second")))) as page:
        thread, = threads()
        page.advance()
        post(port, 0, 1)
        page.advance()
        is_first.set(False)
        # Heard by nobody yet as the one goes, so it is the other that hears it.
        post(port, 2)
        page.advance()
        post(port, 3)
        page.advance()
        is_first.set(True)
        page.advance()
        post(port, 4)
        page.advance()
        assert log == [("first", 0), ("first", 1), ("second", 2), ("second", 3), ("first", 4)]
        assert page.warnings == [] and threads() == [thread]
    log.clear()
    with showing(lambda: column(each(items, listening))) as page:
        items.set(["right"])
        page.advance()
        post(port, 5)
        page.advance()
        assert log == [("right", 5)] and page.warnings == [] and len(threads()) == 1
    assert not threads()


@pytest.mark.parametrize("seed", range(6))
def test_of_two_that_come_and_go_at_one_port_in_any_order_one_hears_each_message_and_no_other_does(seed):
    port, chance, names, log, sent = free_port(), random.Random(seed), signal(["a"]), [], []

    def listening(name):
        Feed(f"udp://127.0.0.1:{port}", on_message=lambda message: log.append(message.data))
        return box(width=5, height=5, transition="opacity 0.5s linear" if name in "ab" else None, ending_style={"opacity": 0})

    with showing(lambda: column(each(names, listening))) as page:
        page.advance()
        for _ in range(60):
            names.set([chance.choice("abc")])
            for _ in range(chance.randrange(3)):
                sent.append(len(sent))
                post(port, sent[-1])
            page.advance(chance.randrange(1, 4))
        # One that came in the last of these frames hears in the next.
        page.advance()
        assert log == sent and page.warnings == [] and len(threads()) == 1
    assert not threads()


def test_two_that_listen_at_one_port_at_once_are_warned_of_with_listen_and_the_other_hears_once_the_first_is_closed():
    port, opened, log = free_port(), [], []

    def body():
        for name in "ab":
            opened.append(Feed(f"udp://127.0.0.1:{port}", on_message=lambda message, name=name: log.append((name, message.data))))
        return text(computed(lambda: f"{opened[1].open()} {opened[1].error()}"))

    with showing(body) as page:
        page.advance(3)
        warned, = page.warnings
        assert "have each hear by feed.listen(function)" in str(warned.message) and warned.filename == __file__
        assert page.find("False another feed of this sketch is listening there")
        post(port, 1)
        page.advance()
        post(port, 2)
        opened[0].close()
        assert not opened[0].open.peek()
        page.advance()
        assert log == [("a", 1), ("b", 2)] and page.find("True None") and len(threads()) == 1


def test_a_message_makes_no_things_and_a_function_that_cannot_hear_one_is_refused_where_it_is_given():
    opened = []

    def body():
        opened.append(Feed(LOOPBACK, on_message=lambda message: box()))
        return box()

    with showing(body) as page:
        send(opened[0], b"1")
        with pytest.raises(RuntimeError, match=r"box\(...\) is called inside a function that hears a message.*each\(messages"):
            until(lambda: page.advance(), "the message being heard")

    async def later(message):
        pass

    for given, said in ((3, "takes a function that hears a message, not 3"), (later, "would never run"),
                        (lambda message, row: None, "asks for more"), (signal(0), "takes a function that hears")):
        with pytest.raises(TypeError, match=said):
            with showing(lambda: (Feed(LOOPBACK, on_message=given), box())[1]):
                pass


@pytest.mark.parametrize("place", ["nowhere", "frame", "effect"])
def test_a_function_that_hears_is_given_in_a_body_and_a_class_is_told_to_read(place):
    def body():
        if place == "frame":
            use_frame(lambda frame: Feed(LOOPBACK, on_message=print))
        else:
            on_mount(lambda: Feed(LOOPBACK, on_message=print) and None)
        return box()

    with pytest.raises(RuntimeError, match=r"on_message=...\) is called .*self.feed.read\(\)"):
        if place == "nowhere":
            Feed(LOOPBACK, on_message=print)
        else:
            with showing(body) as page:
                page.advance()


@pytest.mark.parametrize("place", ["frame", "handler", "computed", "drawing", "message", "cleanup"])
def test_a_feed_is_refused_where_it_would_belong_to_nothing_and_opens_no_line_there(place):
    sender, outer = Sender(), Sender()

    def opens(*given):
        Feed(sender)

    def body():
        if place == "frame":
            use_frame(opens)
        elif place == "message":
            Feed(outer, on_message=opens)
        elif place == "cleanup":
            on_cleanup(opens)
        return column(box("press", on_click=opens), text(computed(opens)) if place == "computed" else None,
                      canvas(opens, height=5) if place == "drawing" else None)

    said = {"frame": "a function under @use_frame", "handler": "a handler", "computed": "the function of a computed",
            "drawing": "a drawing", "message": "a function that hears a message", "cleanup": "a cleanup"}[place]
    with pytest.raises(RuntimeError, match=rf"Feed\(\.\.\.\) is called inside {said}.*in the body of the component.*return feed.close"):
        with showing(body) as page:
            if place == "message":
                outer.send(1)
            if place == "handler":
                page.click(page.find("press"))
            page.advance()
    assert sender.started == 0


def test_a_feed_that_an_effect_opens_is_as_it_is_in_a_class_and_is_closed_by_what_the_effect_answers():
    address, opened = signal(LOOPBACK), []

    def body():
        @effect(address)
        def listen(now):
            opened.append(Feed(now))
            return opened[-1].close

        return box()

    with showing(body) as page:
        send(opened[0], b"1")
        until(lambda: opened[0].latest and opened[0].latest.data == 1, "the message arriving")
        address.set("udp://localhost:0")
        page.advance()
        assert not opened[0].open and opened[1].open
    assert not opened[1].open


def test_a_message_is_known_by_itself_so_two_that_are_equal_are_two_rows():
    one, other = (Message({"to": "Oslo"}, 1.0, "udp://a:1") for _ in range(2))
    assert one != other and one == one and len({one, other}) == 2
    messages, made, ended = signal([one, other]), [], []

    def line(message):
        made.append(message)
        on_cleanup(lambda: ended.append(message))
        return text(message.data["to"])

    with showing(lambda: column(each(messages, line))) as page:
        assert made == [one, other]
        messages.set([other])
        page.advance()
        assert made == [one, other] and ended == [one] and page.find("Oslo")


def test_messages_that_no_function_hears_are_read_in_a_function_of_the_frame():
    log, opened = [], []

    def body():
        feed = Feed(LOOPBACK)
        opened.append(feed)
        use_frame(lambda frame: log.extend(message.data for message in feed.read()))
        return box()

    with showing(body) as page:
        send(opened[0], b"1", b"2")
        heard_by(page, log, 2)
        page.advance()
        assert log == [1, 2]


def test_ten_thousand_frames_that_each_hear_a_message_grow_nothing():
    sender, opened = Sender(), []

    def body():
        width = signal(1)
        opened.append(Feed(sender, on_message=lambda message: width.set(1 + message.data % 7), capacity=8))
        opened[0].listen(lambda: None)
        return box(width=width, height=computed(lambda: 1 if opened[0].latest() is None else 1 + opened[0].latest().data % 5))

    def counted():
        gc.collect()
        kinds = Counter(type(each).__name__ for each in gc.get_objects())
        return threading.active_count(), {name: kinds[name] for name in ("Owner", "Feed", "Message", "Signal", "Computed", "Watcher")}

    with showing(body) as page:
        def run(frames):
            for number in range(frames):
                sender.arrive(number)
                page.advance()

        run(100)
        before = counted()
        tracemalloc.start()
        run(500)
        gc.collect()
        there, _ = tracemalloc.get_traced_memory()
        run(9_500)
        gc.collect()
        grown = tracemalloc.get_traced_memory()[0] - there
        tracemalloc.stop()
        assert counted() == before and grown < 50_000
        assert len(opened[0]._line.arrived) == 0 and len(opened[0].read()) == 8 and len(opened[0]._heard.listeners) == 2


# -- the sketches ----------------------------------------------------------------------------


@pytest.mark.filterwarnings("ignore:a message from source could not be read")
def test_the_board_of_departures_is_the_same_at_every_run_and_misses_the_one_that_is_cut_short(beside_a_sketch):
    missing, stylesheet = beside_a_sketch("feed_doors.missing"), beside_a_sketch("feed_doors.drawing").STYLESHEET

    def page():
        return column(*missing.departures(use_time()), width=600, stylesheet=stylesheet)

    pictures = []
    for _ in range(2):
        with mount(page, size=(640, 380), fps=30, target="cpu") as mounted:
            mounted.advance(70)
            assert mounted.find("One could not be read") and mounted.find("0")
            mounted.advance(15)
            assert mounted.find("6 heard, 1 missed") and len(mounted.find_all(re.compile("^Gate"))) == 5
            pictures.append(mounted.image().rgba8())
            mounted.advance(10)
            # The two oldest made room for the newest, and none stands for the one that was cut short.
            assert mounted.find("7 heard, 1 missed")
            assert [each.text.text for each in mounted.find_all(selector=".call")] == ["7", "6", "4", "3", "2"]
    assert pictures[0] == pictures[1]


def test_the_listener_that_left_counts_from_none_as_it_is_back_and_the_others_heard_every_message(beside_a_sketch):
    listeners, stylesheet = beside_a_sketch("feed_doors.listeners"), beside_a_sketch("feed_doors.drawing").STYLESHEET
    hands = []

    def ears(arrive):
        hands.append(arrive)
        return hands.clear

    def page():
        feed = Feed(ears)

        @use_frame
        def call(frame):
            for arrive in hands:
                arrive((0, "", listeners.Position(0x4B17F2, 1000 + 10 * round(frame.time * 10), 0, 0, 0)))

        return column(*listeners.section(feed), width=1000, stylesheet=stylesheet)

    def heard(mounted):
        return {row.children[0].children[0].text.text: row.children[2].text.text for row in mounted.find_all(selector=".listener")}

    with mount(page, size=(1040, 380), fps=10, target="cpu") as mounted:
        mounted.advance(160)
        # What a frame sends is heard in the next, and the first is drawn as the page is mounted.
        assert mounted.find("Listening: 2 of 3") and "Highest" not in heard(mounted)
        assert heard(mounted)["Last heard"] == heard(mounted)["Lowest"] == "160 heard"
        mounted.advance(20)
        assert mounted.find("Listening: 3 of 3")
        # One whose row was still fading as it was called back is the same one and goes on counting, without the ten that were
        # sent while it was away. One whose row was gone begins again.
        assert heard(mounted) == {"Last heard": "180 heard", "Highest": "5 heard", "Lowest": "180 heard",
                                  "Leaves slowly": "170 heard", "Leaves at once": "15 heard"}
