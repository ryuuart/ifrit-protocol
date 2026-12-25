"""Messages from outside: what another program, a controller or a server sends while a sketch runs.

A :class:`Feed` is opened on an address in ``setup`` and read in
``update``::

    self.feed = Feed("udp://0.0.0.0:9000")

    for message in self.feed.read():          # every message since the last read
        self.level = message.data["level"]
    if self.feed.latest:                      # or only the newest
        self.level = self.feed.latest.data["level"]

It listens on a thread of its own, so a frame never waits for a message,
and it keeps trying: a server that is not up yet, one that went away and
a port another program holds are tried again until they answer.

What a message is made of is read when the sketch asks for it, on the
sketch's own thread: ``data`` is JSON where the bytes are JSON, else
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
from typing import Any, NamedTuple

from ._lines import _Datagrams, _line

__all__ = ["Feed", "Message", "OscMessage", "json_lines", "osc"]


class Message(NamedTuple):
    """One message: what it says, when it arrived and who sent it."""

    #: What the message says, decoded.
    data: Any
    #: When it arrived, in seconds as ``time.time()`` counts them.
    time_stamp: float
    #: Where it came from, as an address: ``udp://192.168.1.20:53412``.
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


# -- the feed -------------------------------------------------------------

_feeds: "weakref.WeakSet[Feed]" = weakref.WeakSet()


class Feed:
    """The messages that arrive at an address, listened for off the frame's thread.

    ``url`` says where they come from:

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
    for a sketch that has not read them: past it the oldest are let go.

    A feed is closed by :meth:`close`, and by nothing holding it any more.
    """

    def __init__(self, url: str, *, decode: Callable[[bytes], Any] | None = None,
                 delimiter: bytes | None = b"\n", capacity: int = 1024):
        if delimiter == b"":
            raise ValueError("a delimiter is at least one byte: None takes the bytes as they come")
        if capacity < 1:
            raise ValueError("a feed keeps at least one message")
        self._decode = decode or _plain
        self._line = _line(url, delimiter, capacity)
        self._latest: Message | None = None
        self._unread: deque[Message] = deque(maxlen=capacity)
        self._unreadable: str | None = None
        self._warned = False
        # A sketch started again may have left the feed it had in a cycle,
        # which holds the address until the cycle is collected.
        if any(feed._line.place == self._line.place for feed in list(_feeds) if not feed._line._closing):
            gc.collect()
        self._line.start()
        _feeds.add(self)
        self._letting_go = weakref.finalize(self, self._line.close)
        if isinstance(self._line, _Datagrams) and not self._line.open:
            warnings.warn(f"{url} did not open, and is tried again until it does: {self._line.error}", stacklevel=2)

    @property
    def url(self) -> str:
        """The address, with the port the system picked where it was asked to."""
        return self._line.url

    @property
    def open(self) -> bool:
        """Whether messages can arrive: the port is held, the server answered, the file is there."""
        return self._line.open and not self._line._closing

    @property
    def error(self) -> str | None:
        """Why the feed is not open, or why the last message could not be read; ``None`` while all is well."""
        return self._line.error or self._unreadable

    @property
    def latest(self) -> Message | None:
        """The newest message, read or not; ``None`` until one arrives."""
        self._take()
        return self._latest

    def read(self) -> list[Message]:
        """Every message since the last read, oldest first."""
        self._take()
        unread = list(self._unread)
        self._unread.clear()
        return unread

    def close(self) -> None:
        """Stops listening and lets the address go; what has arrived can still be read."""
        self._letting_go()

    def _take(self) -> None:
        """Decodes what has arrived; a message that cannot be read is passed over."""
        arrived = self._line.arrived
        # As many as there are now, so that a flood does not hold the frame.
        for _ in range(len(arrived)):
            raw, stamp, origin = arrived.popleft()
            try:
                data = self._decode(raw)
                values = list(data) if isinstance(data, Iterator) else [data]
            except Exception as problem:
                self._unreadable = f"a message from {origin} could not be read: {type(problem).__name__}: {problem}"
                if not self._warned:
                    self._warned = True
                    warnings.warn(self._unreadable, stacklevel=3)
                continue
            self._unreadable = None
            for value in values:
                self._latest = Message(value, stamp, origin)
                self._unread.append(self._latest)

    def __enter__(self) -> "Feed":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def __repr__(self) -> str:
        return f"Feed({self.url!r}, open={self.open})"
