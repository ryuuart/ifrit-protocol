"""Messages from outside: what another program, a controller or a server sends while a sketch runs.

A :class:`Feed` that is opened in the body of a component has each message
heard by a function, at the start of a frame, and is closed as that component
ends::

    level = signal(0.0)
    Feed("udp://0.0.0.0:9000", on_message=lambda message: level.set(message.data["level"]))

In a sketch that is a class it is opened in ``setup`` and read in
``update``::

    self.feed = Feed("udp://0.0.0.0:9000")

    for message in self.feed.read():          # every message since the last read
        self.level = message.data["level"]
    if self.feed.latest:                      # or only the newest
        self.level = self.feed.latest.data["level"]

It listens on a thread of its own, so a frame never waits for a message,
and it keeps trying: a server that is not up yet, one that went away and
a port another program holds are tried again until they answer.

What a message is made of is read on the sketch's own thread, as it is
heard or when the sketch asks for it: ``data`` is JSON where the bytes are JSON, else
text, else the bytes, or whatever the function given as ``decode``
answers. :func:`osc` and :func:`json_lines` are two such functions.
"""

from __future__ import annotations

import gc
import json
import struct
import warnings
import weakref
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from threading import current_thread, get_ident
from types import MethodType
from typing import TYPE_CHECKING, Any, NamedTuple, TypeAlias, TypeVar

from sigil._called import NEVER_RUNS, check_ran, only_begins, takes
from sigil._reports import Site, blame, noted, raised_at
from sigil.signals import owner as owners
from sigil.signals.values import Computed, Readable, Signal, _brief
from ._lines import _Datagrams, _Line, _line, _Source

__all__ = ["Feed", "Message", "OscMessage", "json_lines", "osc"]


@dataclass(frozen=True, eq=False, slots=True)
class Message:
    """One message: what it says, when it arrived and who sent it.

    It is known by itself, as an object is and not as a tuple: two that say
    the same are two, and one whose ``data`` is a dictionary or a list can be
    an item of ``each`` all the same, or the key of a dictionary.
    """

    #: What the message says, decoded.
    data: Any
    #: When it arrived, in seconds as ``time.time()`` counts them.
    time_stamp: float
    #: Where it came from, as an address: ``udp://192.168.1.20:53412``, or what a source of your own is called.
    origin: str


class OscMessage(NamedTuple):
    """An Open Sound Control message: the address it is for and its arguments."""

    #: What the message is for: ``/mixer/1/level``.
    address: str
    #: The arguments, each of the type it was sent as.
    arguments: tuple[Any, ...]


# -- decoding -------------------------------------------------------------


def _refuse(constant: str) -> None:
    raise ValueError(f"{constant} is not JSON")


_JSON = json.JSONDecoder(parse_constant=_refuse)


def _plain(raw: bytes) -> Any:
    """JSON where the bytes are JSON, else text, else the bytes."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw
    try:
        return _JSON.decode(text)
    except (ValueError, RecursionError):
        return text


def json_lines(raw: bytes) -> Iterator[Any]:
    """Decodes bytes holding a JSON value on each line, each value a message of its own."""
    for line in raw.splitlines():
        if line.strip():
            yield _JSON.decode(line.decode("utf-8"))


# Seconds from the start of 1900, which Open Sound Control counts from, to the start of 1970.
_EPOCH = 2_208_988_800
# How many bundles, or arrays, may stand one inside another.
_DEEPEST = 16
_BUNDLE = b"#bundle\0"
# How each type of argument that has a fixed size is laid out.
_FIXED = {"i": ">i", "f": ">f", "h": ">q", "d": ">d", "c": ">I", "t": ">Q", "r": ">4B", "m": ">4B"}
# The types that are the whole of what they say.
_WORDS = {"T": True, "F": False, "N": None, "I": True}


def osc(raw: bytes) -> Iterator[OscMessage]:
    """Decodes an Open Sound Control packet; each message of a bundle is a message of its own.

    Numbers, text, blobs (``bytes``), true, false, nil and arrays
    (``tuple``) are the Python values they stand for and an impulse is
    ``True``. A colour and a MIDI message are their four bytes, a tuple of
    whole numbers; a time is in seconds as ``time.time()`` counts them.
    The messages of a bundle are answered as it arrives, whatever time
    it says they are for.
    """
    return _packet(raw, 0)


def _packet(raw: bytes, depth: int) -> Iterator[OscMessage]:
    if not raw.startswith(_BUNDLE):
        yield _osc_message(raw)
        return
    if depth == _DEEPEST:
        raise ValueError("an OSC packet nests its bundles too deep")
    at = len(_BUNDLE) + 8  # past the time the bundle is for
    while at < len(raw):
        (length,), at = _unpacked(">I", raw, at)
        if not length or at + length > len(raw):
            raise ValueError("an OSC bundle says it is longer than it is")
        yield from _packet(raw[at:at + length], depth + 1)
        at += length


def _osc_message(raw: bytes) -> OscMessage:
    address, at = _osc_text(raw, 0)
    if not address.startswith("/"):
        raise ValueError("an OSC message is for an address that begins with '/'")
    if at >= len(raw):
        return OscMessage(address, ())
    types, at = _osc_text(raw, at)
    if not types.startswith(","):
        raise ValueError("an OSC message says the types of its arguments after its address")
    # The arrays being read, each inside the one before; the first is the message's own arguments.
    arrays: list[list] = [[]]
    for kind in types[1:]:
        if kind == "[":
            if len(arrays) > _DEEPEST:
                raise ValueError("an OSC message nests its arrays too deep")
            arrays.append([])
            continue
        if kind == "]":
            if len(arrays) == 1:
                raise ValueError("an OSC message closes an array it did not open")
            value = tuple(arrays.pop())
        elif kind in _WORDS:
            value = _WORDS[kind]
        elif kind in "sS":
            value, at = _osc_text(raw, at)
        elif kind == "b":
            (length,), at = _unpacked(">I", raw, at)
            value = raw[at:at + length]
            if len(value) < length:
                raise ValueError("an OSC blob says it is longer than it is")
            at += length + -length % 4
        elif kind in _FIXED:
            fields, at = _unpacked(_FIXED[kind], raw, at)
            value = fields if len(fields) > 1 else fields[0]
            if kind == "c":
                value = chr(value & 0xFF)
            elif kind == "t":
                value = value / (1 << 32) - _EPOCH
        else:
            raise ValueError(f"{kind!r} is not a type of OSC argument")
        arrays[-1].append(value)
    if len(arrays) > 1:
        raise ValueError("an OSC message leaves an array open")
    return OscMessage(address, tuple(arrays[0]))


def _unpacked(layout: str, raw: bytes, at: int) -> tuple[tuple, int]:
    size = struct.calcsize(layout)
    if at + size > len(raw):
        raise ValueError("an OSC packet ends before what it says it holds")
    return struct.unpack_from(layout, raw, at), at + size


def _osc_text(raw: bytes, at: int) -> tuple[str, int]:
    """The text at ``at``, which a null ends, and where what follows its padding to four bytes begins."""
    end = raw.find(b"\0", at)
    if end < 0:
        raise ValueError("an OSC packet holds text that does not end")
    return raw[at:end].decode("utf-8"), end + 4 - (end - at) % 4


# -- a line handed over ---------------------------------------------------


class _Awaited:
    """The line of another ``feed``, as one has it that is to take it over once that has ended, or as one that gave it away.

    It says of itself what the line does, or where the other is of the same
    run of a sketch, and so ``beside`` it, that this is not open: two may be
    there at once then, of which one hears. The messages of the line are none
    of this, and it is not this that closes it.
    """

    def __init__(self, feed: Feed, line: _Line | _Source, beside: bool = False) -> None:
        self.feed, self.line, self.beside = feed, line, beside
        self.arrived: deque[tuple[Any, float, str]] = deque()
        self.let_go_of = 0
        self._closing = False

    @property
    def url(self) -> str:
        return self.line.url

    @property
    def place(self) -> object:
        return self.line.place

    @property
    def open(self) -> bool:
        return self.line.open and not self.beside

    @property
    def error(self) -> str | None:
        return "another feed of this sketch is listening there" if self.beside else self.line.error

    def start(self) -> None:
        pass

    def close(self) -> None:
        self._closing = True


# -- its state ------------------------------------------------------------

Answer = TypeVar("Answer", covariant=True)

if TYPE_CHECKING:

    class State(Readable[Answer]):
        """What a feed says of itself: in a component a live value, read by calling it, and anywhere else the value there is now.

        An editor cannot tell which of the two a line is about, so it knows what a call answers and lets the rest by.
        """

        def __bool__(self) -> bool: ...  # pyright: ignore[reportIncompatibleMethodOverride]
        def __getattr__(self, name: str) -> Any: ...
        def __lt__(self, other: Any) -> bool: ...
        def __le__(self, other: Any) -> bool: ...
        def __gt__(self, other: Any) -> bool: ...
        def __ge__(self, other: Any) -> bool: ...
        def __add__(self, other: Any) -> Any: ...
        def __sub__(self, other: Any) -> Any: ...


# -- who hears ------------------------------------------------------------

#: A function that hears a message: it takes that, or nothing.
Hears: TypeAlias = Callable[[Message], object] | Callable[[], object]

#: What is given ``arrive``, a function to be called with each message, and answers a function of no arguments that stops it.
Source: TypeAlias = Callable[[Callable[[Any], None]], Callable[[], object]]

#: A source as it is started.
_STARTING = owners.Place("inside a source, which a feed starts once and which goes on by itself from there",
                         "call it in the body of the component", later=True)
#: A function that hears while it is called, and what reads the bytes of a message.
_HEARING = owners.Place("inside a function that hears a message, which is called for each that arrives",
                        "call it in the body of the component, and have the function here write a signal: what is there for "
                        "every message is given by each(messages, component), of a signal that holds a list of them",
                        later=True)


#: Where a feed is opened in a sketch that is a function: by a body, whose it is, or by an effect, which answers what closes it.
_OPENING = (None, owners.BODY, owners.EFFECT)


class _LetGo(UserWarning):
    """Has a line be warned of messages that were let go, where it is warned already of one that could not be read."""


class _Listener:
    """A function that hears every message of a feed, for as long as the component that gave it goes on.

    ``said`` is what an error of it says it is, and ``among`` are those that
    hear with it.
    """

    __slots__ = ("function", "owner", "said", "is_done", "_among", "_site", "_takes")

    def __init__(self, function: Any, owner: owners.Owner, said: str, among: dict[_Listener, None]) -> None:
        if not callable(function) or isinstance(function, Readable):
            raise TypeError(f"{said} takes a function that hears a message, not {_brief.repr(function)}: give it without calling "
                            "it, as in lambda message: level.set(message.data)")
        if only_begins(function):
            raise TypeError(f"{said} is given {function!r}, {NEVER_RUNS}")
        taken = takes(function, 1)
        if taken is None:
            named = getattr(function, "__name__", "it").replace("<lambda>", "it")
            raise TypeError(f"{said} calls its function with the message, or with nothing where that takes nothing, and "
                            f"{function!r} asks for more: give what is missing, as in lambda message: {named}(message, row)")
        self.function, self.owner, self.said, self._takes = function, owner, said, taken
        #: Whether it is to hear nothing more.
        self.is_done = False
        self._site: Site = owners.nearest()
        self._among = among
        among[self] = None

    def hear(self, message: Message, problems: list[Exception]) -> None:
        """Calls the function with a message, and adds what that raised to ``problems``, but for what an error boundary takes."""
        if self.is_done or self.owner.rests():
            return
        try:
            with owners.At(_HEARING, self.owner):
                answered = self.function(*(message,)[:self._takes])
            check_ran(answered, self.said)
        except Exception as problem:
            noted(problem, f"raised by {self.said}, which is given here", self._site)
            if self.owner.handed(problem):
                # The part it is of is over, though that ends only as rows are next brought up.
                self.is_done = True
            else:
                problems.append(problem)

    def stop(self) -> None:
        """Has the function hear nothing more."""
        self.is_done = True
        self._among.pop(self, None)


class _Heard:
    """The messages of a ``feed`` handed on in the frames of the sketch whose component, ``owner``, opened it.

    ``address`` is what the feed was given, which with the calls that led to
    it says which feed of another version of the sketch it is.

    ``open``, ``error``, ``latest`` and the three counts are what the feed
    says of itself, as live values. They are written once in a frame, however
    much arrived.
    """

    __slots__ = ("feed", "address", "owner", "site", "calls", "listeners", "open", "error", "latest", "received", "dropped",
                 "undecodable", "_open", "_error", "_latest", "_received", "_dropped", "_undecodable", "_is_warned",
                 "_is_warned_of_loss")

    def __init__(self, feed: Feed, address: str | Source, owner: owners.Owner) -> None:
        self.feed, self.address, self.owner, self.site = feed, address, owner, owners.nearest()
        #: All the calls within the body that led to it.
        self.calls: Site = owners.here()
        #: Those that hear, in the order they were given.
        self.listeners: dict[_Listener, None] = {}
        self._is_warned = self._is_warned_of_loss = False
        self._open: Signal[bool] = Signal(False)
        self._error: Signal[str | None] = Signal(None)
        self._latest: Signal[Message | None] = Signal(None)
        self._received: Signal[int] = Signal(0)
        self._dropped: Signal[int] = Signal(0)
        self._undecodable: Signal[int] = Signal(0)
        # What is handed out is not to be written.
        self.open, self.error, self.latest = (self._told(name) for name in ("open", "error", "latest"))
        self.received, self.dropped, self.undecodable = (self._told(name) for name in ("received", "dropped", "undecodable"))

    def _told(self, name: str) -> Computed[Any]:
        value: Computed[Any] = Computed(getattr(self, f"_{name}"))
        value._called = f"{self.feed._named}.{name}"
        return value

    def have_source_of(self, holder: object) -> None:
        """Has the source, a method that has not been started, be that of another object."""
        assert isinstance(self.address, MethodType) and isinstance(self.feed._line, _Source)
        self.address = self.feed._line.source = MethodType(self.address.__func__, holder)

    def begin_source(self, before: Feed | None) -> None:
        """Starts the source that the feed was given, or has it await the line of one of the version before."""
        try:
            self.feed._begin(before)
        except Exception as error:
            raise blame(error, "raised by the source that is given to a feed here", self.site)
        self._tell()

    def begin(self) -> None:
        self.owner.cleanups.append(self.feed._end)
        self.owner.work.feeds[self] = None
        self._tell()

    def _tell(self) -> None:
        """Writes what the feed says of itself now, where that is another."""
        feed = self.feed
        self._open.set(feed._is_open)
        self._error.set(feed._wrong)
        self._latest.set(feed._latest)
        self._received.set(feed._received)
        self._dropped.set(feed._dropped)
        self._undecodable.set(feed._undecodable)

    def hear(self) -> list[Exception]:
        """Has what arrived since the last frame heard, message by message, and answers what was raised that no boundary took.

        While the row it is of is on its way out what arrives waits.
        """
        problems: list[Exception] = []
        if self.owner.rests():
            return problems
        if self.feed._waits_beside():
            self._warn_of_another(problems)
        if let_go_of := self.feed._count_let_go_of():
            self._warn_of_what_was_let_go(let_go_of, problems)
        with owners.At(_HEARING, self.owner):
            arrived = self.feed._take(lambda said, problem: self._warn(said, problem, problems))
            self._tell()
        for message in arrived:
            for each in [*self.listeners]:
                if self in self.owner.work.feeds:
                    each.hear(message, problems)
        return problems

    def _warn(self, said: str, problem: Exception, problems: list[Exception]) -> None:
        """Warns of a message that could not be read, by the line of the author's that was to read it."""
        raised = raised_at(problem)
        with self._warning(problems):
            owners.warn_once(self.owner.work, lambda: said, raised or self.site, "raised here" if raised else "opened here")

    def _warn_of_another(self, problems: list[Exception]) -> None:
        """Warns, once, that another feed of the sketch hears what is sent where this one listens."""
        if not self._is_warned:
            self._is_warned = True
            with self._warning(problems):
                self.warn_of_another()

    def warn_of_another(self) -> None:
        self._is_warned = True
        owners.warn_once(self.owner.work, lambda: (
            f"{self.feed.url} is where another feed of this sketch listens, which hears what is sent there alone for as long "
            "as its component goes on: open one feed in the body round both, give it to them, and have each hear by "
            "feed.listen(function)"), self.site, "opened here")

    def _warn_of_what_was_let_go(self, count: int, problems: list[Exception]) -> None:
        """Warns, once, that ``count`` messages came which no function will hear, where one was to, since more did than are kept."""
        capacity = self.feed._capacity
        if self.listeners and not self._is_warned_of_loss:
            self._is_warned_of_loss = True
            with self._warning(problems):
                owners.warn_once(self.owner.work, lambda: (
                    f"{count} message{'s' if count > 1 else ''} to {self.feed._named} will be heard by nobody: {capacity + count} came "
                    f"since any was last heard, and the newest {capacity} are kept. Have it keep as many as may come between two "
                    f"frames, as in Feed(..., capacity={2 * (capacity + count)})"), self.site, "opened here", _LetGo)

    @contextmanager
    def _warning(self, problems: list[Exception]) -> Iterator[None]:
        """Adds a warning to ``problems`` where whoever runs the sketch has it be an error, but for what a boundary takes."""
        try:
            yield
        except Warning as error:
            if not self.owner.handed(error):
                problems.append(error)

    def refuse_thread(self, called: str, instead: str) -> None:
        """Refuses what is asked of the feed on another thread than the sketch's, which may be in the middle of hearing it."""
        if get_ident() != self.owner.work.thread:
            raise RuntimeError(f"{called}() of {self.feed._named} is called on the thread '{current_thread().name}', and a feed that "
                               f"a component opened is of the thread that runs the sketch alone: {instead}")

    def end(self) -> None:
        self.owner.work.feeds.pop(self, None)
        if self._open._value:
            self._open._hold(False)


# -- the feed -------------------------------------------------------------

def _source_called(source: Any) -> str:
    """What a source is called, refused where it is written if it cannot be one."""
    if not callable(source) or isinstance(source, Readable):
        raise TypeError(f"a feed listens to an address, such as 'udp://0.0.0.0:9000', or to a function that is given arrive and "
                        f"answers what stops it, not to {_brief.repr(source)}")
    called = getattr(source, "__name__", None) or _brief.repr(source)
    if only_begins(source):
        raise TypeError(f"{called}() is given to a feed to start what sends messages, and is an async def or has a yield in it, so "
                        "calling it starts nothing: write a plain def that starts a thread, which may run it by asyncio.run, and "
                        "answers what stops that")
    if takes(source, 1) != 1:
        raise TypeError(f"{called}() is given to a feed to start what sends messages, and is called with arrive, a function that "
                        f"takes each of them, and nothing else: write def {called.strip('<>')}(arrive)")
    return called


def _as_it_is(value: Any) -> Iterator[Any]:
    """What a source of an author's own handed over is one message, whatever it is."""
    return iter((value,))


_feeds: "weakref.WeakSet[Feed]" = weakref.WeakSet()


class Feed:
    """The messages that arrive at an address, listened for off the frame's thread.

    One that is opened in the body of a component belongs to that, and is
    closed as the component ends. There ``on_message`` is a function that
    hears every message once, in the order they came, and up to ``capacity``
    of them in a frame: it is called on the sketch's thread, at the start of a
    frame and before the functions under :func:`~sigil.use_frame`, with the
    :class:`Message`, or with nothing where it takes nothing. What it writes is in the picture of that frame::

        level = signal(0.0)
        Feed("udp://0.0.0.0:9000", on_message=lambda message: level.set(message.data["level"]))

    :attr:`open`, :attr:`error` and :attr:`latest` are live values there, and
    so are the counts :attr:`received`, :attr:`dropped` and
    :attr:`undecodable`. Each is read by calling it, as ``feed.latest()`` in a
    computed, or handed to what is to follow it, ``text(feed.error)``.

    Anywhere else, as in a sketch that is a class, a feed is read with
    :meth:`read`, and these are the values there are at that moment.

    In the place of an address it takes a function, a source of your own. It
    is called once, as the feed is opened, with ``arrive``, starts whatever
    sends, and answers a function of no arguments that stops that. ``arrive``
    may be called from any thread, and what it is given is the data of a
    message, heard on the sketch's thread as any other is::

        def dials(arrive):
            port = controller.open(callback=arrive)
            return port.close

        Feed(dials, on_message=turned)

    It is stopped once, as the feed is closed, and what it hands to ``arrive``
    after that is heard by nobody. Where a save has the body run again it goes
    on once that has run, and until then the feed is not open and its latest
    is ``None``. ``decode`` is given what ``arrive`` was, where
    there is one, and ``delimiter`` is of no use to it.

    An address says where the messages come from:

    ``udp://0.0.0.0:9000``
        what is sent to a port of this machine, each datagram a message.
        The host is which of its addresses to listen at, all of them when
        it is left out; port 0 is one the system picks, and :attr:`url`
        says which.
    ``tcp://host:port``
        what a server sends once it is called, each line a message.
    ``ws://host/path``, ``wss://host/path``
        what a WebSocket server sends.
    ``file:path``
        the lines a file holds and then each line added to it, its last
        one too where nothing ends it, once the file has stood still for
        half a second. A file written anew is read again from its start,
        and a path that is not absolute is from the folder the program
        runs in.

    ``decode`` is a function of a message's bytes that answers its data;
    one that yields answers a message for each value it yields. Left out,
    data is JSON where the bytes are JSON, else text, else the bytes.
    ``delimiter`` is what ends a message of ``tcp:`` and ``file:``;
    ``None`` takes the bytes as they come, for a ``decode`` that finds the
    messages in them itself. ``capacity`` is how many messages are kept
    for a sketch that has not heard or read them: past it the oldest are let
    go, and where a function was to hear them the first time is warned of.

    A feed is closed by :meth:`close`, as the component whose body opened it
    ends, and by nothing holding it any more. What is called again and again,
    a function under :func:`~sigil.use_frame`, a handler, a drawing or the
    function of a computed, opens none and refuses it.
    """

    def __init__(self, address: str | Source, /, *, on_message: Hears | None = None, decode: Callable[[Any], Any] | None = None,
                 delimiter: bytes | None = b"\n", capacity: int = 1024):
        if delimiter == b"":
            raise ValueError("a delimiter is at least one byte: None takes the bytes as they come")
        if capacity < 1:
            raise ValueError("a feed keeps at least one message")
        if on_message is not None:
            owners.running("Feed(..., on_message=...)",
                           "A sketch that is a class reads the messages in update(self), as in self.feed.read()")
        at_work = owners.at_work()
        place = None if at_work is None else owners._place
        if place not in _OPENING:
            raise RuntimeError(f"Feed(...) is called {place.where}, where it would belong to no component and nothing would close it: "
                               "call it in the body of the component, or in a function given to effect that answers what closes "
                               "it, as in return feed.close. One whose address changes is that of a row, each(addresses, line), "
                               "opened in the body of line")
        owner = at_work if place is owners.BODY else None
        self._delimiter, self._capacity = delimiter, capacity
        self._is_of_an_address = isinstance(address, str)
        self._line: _Line | _Source | _Awaited
        if isinstance(address, str):
            self._line, self._named = _line(address, delimiter, capacity), f"Feed({address!r})"
        else:
            called = _source_called(address)
            self._line, self._named = _Source(address, called, capacity), f"Feed({called})"
        self._latest: Message | None = None
        self._unreadable: str | None = None
        self._received = self._dropped = self._undecodable = 0
        self._warned = False
        self._heard = None if owner is None else _Heard(self, address, owner)
        if self._heard is not None and on_message is not None:
            _Listener(on_message, owner, f"the on_message of {self._named}", self._heard.listeners)
        self._decode = decode or (_plain if isinstance(address, str) else _as_it_is)
        self._unread: deque[Message] = deque(maxlen=capacity)
        # A sketch started again may have left the feed it had in a cycle,
        # which holds the address until the cycle is collected.
        if any(feed._line.place == self._line.place for feed in list(_feeds) if feed._heard is None and not feed._line._closing):
            gc.collect()
        self._letting_go = weakref.finalize(self, self._line.close)
        handing = None if owner is None else owner.work.handing
        # What a source holds is handed on once the body has run, and only then is it known whether it is as it was.
        if handing is None or isinstance(address, str) or not handing.hands_values:
            self._begin(None if handing is None else handing.feed_before(self._heard))
        _feeds.add(self)
        if self._heard is not None:
            self._heard.begin()
            owner.give(*(each for each in (on_message, decode) if each is not None))
        if self._heard is not None and self._waits_beside():
            self._heard.warn_of_another()
        elif isinstance(self._line, _Datagrams) and not self._line.open:
            said = f"{address} did not open, and is tried again until it does: {self._line.error}"
            if self._heard is None:
                warnings.warn(said, stacklevel=2)
            else:
                owners.warn_once(owner.work, lambda: said, self._heard.site, "opened here")

    @property
    def url(self) -> str:
        """The address, with the port the system picked where it was asked to, or what a source of your own is called."""
        return self._line.url

    @property
    def open(self) -> State[bool]:
        """Whether messages can arrive: the port is held, the server answered, the file is there.

        Of a source of an author's own it says that it was started and is not closed, and no more.
        """
        return self._is_open if self._heard is None else self._heard.open

    @property
    def _is_open(self) -> bool:
        return self._line.open and not self._line._closing

    @property
    def error(self) -> State[str | None]:
        """Why the feed is not open, or why the last message could not be read; ``None`` while all is well.

        What goes wrong in a source of an author's own that says by a message, handing the error to ``arrive``.
        """
        return self._wrong if self._heard is None else self._heard.error

    @property
    def _wrong(self) -> str | None:
        return self._line.error or self._unreadable

    @property
    def latest(self) -> State[Message | None]:
        """The newest message, read or not; ``None`` until one arrives.

        In a component that is the last of those that a frame has heard: a
        thousand that came since the frame before are one change of it.
        """
        self._take_unheard()
        return self._latest if self._heard is None else self._heard.latest

    @property
    def received(self) -> State[int]:
        """How many messages have come, whatever became of them: those heard or read, or waiting to be, and the two below.

        One that ``decode`` makes several of is as many. In a component it is
        how many had come by the start of the frame.
        """
        self._take_unheard()
        return self._received if self._heard is None else self._heard.received

    @property
    def dropped(self) -> State[int]:
        """How many of the messages received were let go since more came than ``capacity`` before any was heard or read.

        A sketch that asks for nothing but the :attr:`latest` reads none, so
        of its feed each past those that are kept is one.
        """
        self._take_unheard()
        return self._dropped if self._heard is None else self._heard.dropped

    @property
    def undecodable(self) -> State[int]:
        """How many of the messages received ``decode`` raised on, each passed over; :attr:`error` says why the last was."""
        self._take_unheard()
        return self._undecodable if self._heard is None else self._heard.undecodable

    def read(self) -> list[Message]:
        """Every message since the last read, oldest first.

        Of a feed that a body opened they are those that came by the start of
        this frame, heard by a function or not.
        """
        if self._heard is not None:
            self._heard.refuse_thread("read", "read it in a function under @use_frame, or have on_message hear each message")
        self._take_unheard()
        unread = list(self._unread)
        self._unread.clear()
        return unread

    def listen(self, function: Hears, /) -> Callable[[], None]:
        """Has a function hear every message from the next one on, and answers what stops that.

        It is called in the body of a component, of any that the feed is
        given to, and the function hears for as long as that component goes
        on::

            def dial(desk: Feed, name: str):
                value = signal(0.0)

                def turned(message: Message):
                    if message.data["name"] == name:
                        value.set(message.data["value"])

                desk.listen(turned)
                return text(value)

        Several that listen hear each message in the order they were given,
        after ``on_message``, and all of them before the next message. While
        the row that one is of is on its way out it hears nothing, and what
        came meanwhile is not made up for. The answer is a function of no
        arguments that has it hear nothing more before its component ends.

        The feed is one that a body opened.
        """
        if self._heard is not None:
            self._heard.refuse_thread("listen", "call it in the body of the component that is to hear")
        owner = owners.running("listen() of a feed", "A sketch that is a class goes through the messages in update(self), as in "
                               "self.feed.read()")
        if self._heard is None:
            raise RuntimeError(f"{self._named} was opened outside the body of a component, so no frame has its messages heard: open "
                               "it in the body that makes those who listen, and give it to them")
        listener = _Listener(function, owner, f"the function that listens to {self._named}", self._heard.listeners)
        owner.cleanups.append(listener.stop)
        owner.give(function)
        return listener.stop

    def close(self) -> None:
        """Stops listening and lets the address go; what has arrived can still be read, and is heard no more.

        One that a body opened is closed on the thread that runs the sketch.
        Where another knows that it is over, a message says so: a source hands
        ``arrive`` one that has the function given as ``on_message`` close the feed.
        """
        if self._heard is not None:
            self._heard.refuse_thread("close", "send a message that says it is over, as arrive(None) in a source, and close the "
                                      "feed where that is heard, in the function given as on_message; it closes by itself as "
                                      "its component ends")
        self._end()

    def _end(self) -> None:
        if self._heard is not None:
            self._heard.end()
            waiting = [each for each in self._heard.owner.work.feeds if each.feed._awaits(self)]
            if waiting:
                # One that hears before one on its way out.
                min(waiting, key=lambda each: each.owner.rests()).feed._take_over(self, True)
        self._letting_go()

    def _begin(self, before: Feed | None) -> None:
        """Starts listening, or awaits the line of a feed of the version ``before``, and says until then what that says.

        Where another feed of the sketch listens there already it is the line
        of that which is awaited, since a port is held once.
        """
        if before is None:
            holds_a_port = self._heard is not None and isinstance(self._line, _Datagrams)
            for each in self._heard.owner.work.feeds if holds_a_port else ():
                line = each.feed._line.line if isinstance(each.feed._line, _Awaited) else each.feed._line
                if isinstance(line, _Datagrams) and line.has_port_of(self._line):
                    self._listen_by(_Awaited(each.feed, line, True))
                    return
            owners.run(_STARTING, self._line.start)
            return
        # One that has not drawn itself awaits the line of the version before that.
        awaited = before
        while isinstance(awaited._line, _Awaited):
            awaited = awaited._line.feed
        self._listen_by(_Awaited(awaited, awaited._line))
        self._say_what(before)

    def _say_what(self, before: Feed) -> None:
        """Says of itself what the feed says whose messages it goes on with."""
        self._latest, self._unreadable, self._warned = before._latest, before._unreadable, before._warned
        self._received, self._dropped, self._undecodable = before._received, before._dropped, before._undecodable

    def _listen_by(self, line: _Line | _Source | _Awaited) -> None:
        """Has another line in the place of the one there was, which this feed is not to close."""
        self._letting_go.detach()
        self._line, self._letting_go = line, weakref.finalize(self, line.close)

    def _take_line(self, body: owners.Owner) -> None:
        """Takes the line that it awaits over from the feed of the version of a sketch before, if that is of the run of ``body``.

        What nobody has heard or read there is heard and read here.
        """
        awaited = self._line
        if not isinstance(awaited, _Awaited) or awaited.feed._heard is None or awaited.feed._heard.owner.body is not body:
            return
        before = awaited.feed
        if isinstance(before._line, _Awaited):
            # Two of the version before listened at one port, and the other of this one that did has the line now.
            self._listen_by(_Awaited(before._line.feed, awaited.line, True))
            return
        self._say_what(before)
        self._keep([*before._unread])
        before._unread.clear()
        self._take_over(before, False)

    def _take_over(self, before: Feed, beside: bool) -> None:
        """Takes the line of another feed, with what nobody has heard yet, which then awaits it in turn."""
        line = before._line
        if isinstance(line, _Awaited):
            # It is still with the version before, and this one is to have it from that.
            before._listen_by(_Awaited(self, line.line, beside))
            self._listen_by(line)
            return
        before._listen_by(_Awaited(self, line, beside))
        if line.arrived.maxlen != self._capacity:
            line.keep(self._capacity)
        if isinstance(line, _Line):
            line.delimiter = self._delimiter
        self._listen_by(line)

    def _holder(self) -> Feed:
        """The feed of the same run of the sketch that has the line this one awaits, or is to have it, or this one itself."""
        feed = self
        while isinstance(feed._line, _Awaited) and feed._line.beside:
            feed = feed._line.feed
        return feed

    def _awaits(self, other: Feed) -> bool:
        """Whether it awaits what another feed of the sketch has."""
        return self is not other and self._holder() is other

    def _waits_beside(self) -> bool:
        """Whether another feed of the sketch listens where this one is to, and has the line of one that rests taken over.

        So a component that takes the place of another goes on where that
        left off, and that does in turn where it is back before it ended.
        """
        holder = self._holder()
        if holder is self or isinstance(holder._line, _Awaited):
            # Where it is awaited too the version before has it, until this one has drawn.
            return False
        if not holder._heard.owner.rests():
            return True
        self._take_over(holder, True)
        return False

    def _take_unheard(self) -> None:
        """Takes what has arrived as it is asked for, where no frame does."""
        if self._heard is None:
            # Of the calls there are, the fifth out is the author's.
            self._take(lambda said, problem: warnings.warn(said, stacklevel=5))

    def _take(self, warn: Callable[[str, Exception], object]) -> list[Message]:
        """Decodes what has arrived, and answers the messages; one that cannot be read is passed over.

        The first that cannot is told to ``warn``, with what it raised.
        """
        self._count_let_go_of()
        arrived, taken = self._line.arrived, []
        # As many as there are now, so that a flood does not hold the frame.
        for _ in range(len(arrived)):
            raw, stamp, origin = arrived.popleft()
            try:
                data = self._decode(raw)
                values = list(data) if isinstance(data, Iterator) else [data]
            except Exception as problem:
                self._received += 1
                self._undecodable += 1
                self._unreadable = f"a message from {origin} could not be read: {type(problem).__name__}: {problem}"
                if not self._warned:
                    self._warned = True
                    warn(self._unreadable, problem)
                continue
            self._unreadable = None
            taken += [Message(value, stamp, origin) for value in values]
        if taken:
            self._latest = taken[-1]
            self._received += len(taken)
            self._keep(taken)
        return taken

    def _keep(self, messages: list[Message]) -> None:
        """Keeps messages to be read, the newest there is room for: one let go of that no function heard is dropped."""
        if self._heard is None or not self._heard.listeners:
            self._dropped += max(0, len(self._unread) + len(messages) - self._capacity)
        self._unread += messages

    def _count_let_go_of(self) -> int:
        """Counts what the line let go of since it was last asked, before any of it was taken, and answers how many."""
        count = self._line.was_let_go() if self._line.let_go_of else 0
        self._received += count
        self._dropped += count
        return count

    def __enter__(self) -> "Feed":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def __repr__(self) -> str:
        return f"Feed({repr(self.url) if self._is_of_an_address else self.url}, open={self._is_open})"
