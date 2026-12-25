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

import base64
import errno
import gc
import hashlib
import json
import os
import selectors
import socket
import struct
import threading
import time
import warnings
import weakref
from collections import deque
from collections.abc import Callable, Iterator
from typing import Any, NamedTuple
from urllib.parse import SplitResult, unquote, urlsplit

__all__ = ["Feed", "Message", "OscMessage", "json_lines", "osc"]

# Seconds before an address that did not open, or was lost, is tried again.
_RETRY = 1.0
# Seconds between two looks at a file for what was added to it.
_LOOK = 0.05
# Seconds a file has stood still before its last line, which nothing ends, is taken as whole.
_STILL = 0.5
# How many of the bytes read last tell a file that was added to from one written anew.
_KNOWN = 4096
# Seconds a server has to take a call and answer it.
_ANSWER = 5.0
# Seconds close() waits for the thread to let go of its socket.
_LET_GO = 0.5
# The longest message taken, in bytes: a length past it is a sender's mistake.
_LONGEST = 64 << 20
# Bytes asked of a socket or a file at once; no datagram is longer.
_CHUNK = 1 << 16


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


# -- listening ------------------------------------------------------------


class _Closed(Exception):
    """Raised on a line's thread when its feed was closed."""


class _Line:
    """An address being listened to, on a thread of its own.

    It knows nothing of the feed it listens for, so a feed nobody holds
    any more is let go of, and closes the line as it goes. ``arrived``
    is all the two threads share: one adds at its end, the other takes
    from its front.
    """

    def __init__(self, parts: SplitResult, delimiter: bytes | None, capacity: int):
        self.parts = parts
        self.url = parts.geturl()
        self.delimiter = delimiter
        #: Each message's bytes, when it arrived and where from.
        self.arrived: deque[tuple[bytes, float, str]] = deque(maxlen=capacity)
        self.open = False
        self.error: str | None = None
        self._rest = bytearray()
        self._closing = False
        # Closing one end is what wakes a thread that waits on the other.
        self._bell, self._heard = socket.socketpair()
        self._thread = threading.Thread(target=self._run, name=f"sigil feed {self.url}", daemon=True)

    @property
    def place(self) -> str:
        """What two lines on one address have in common."""
        return self.url

    def start(self) -> None:
        try:
            self.prepare()
        except (OSError, ValueError) as problem:
            self.error = _reason(problem)
        self._thread.start()

    def close(self) -> None:
        self._closing = True
        self._bell.close()
        if self._thread.is_alive() and self._thread is not threading.current_thread():
            self._thread.join(_LET_GO)

    # What a kind of address does its own way.

    def prepare(self) -> None:
        """What is done before the feed is handed to the sketch; none of it waits."""

    def listen(self) -> None:
        """Takes messages until the far end is gone; raises whatever keeps it from listening."""
        raise NotImplementedError

    def let_go(self) -> None:
        """Closes what is still held when the thread ends."""

    # What every kind of address is made of.

    def _run(self) -> None:
        try:
            while True:
                try:
                    self.listen()
                    self.error = "the far end closed"
                except _Closed:
                    raise
                except Exception as problem:
                    self.error = _reason(problem)
                self.open = False
                self.wait(seconds=_RETRY)
        except _Closed:
            pass
        finally:
            self.open = False
            self.let_go()
            self._heard.close()

    def opened(self) -> None:
        self.error = None
        self.open = True

    def wait(self, waited: socket.socket | None = None, seconds: float | None = None) -> bool:
        """Waits for a socket to have something to read; says whether it does, or the time ran out."""
        with selectors.DefaultSelector() as selector:
            selector.register(self._heard, selectors.EVENT_READ)
            if waited is not None:
                selector.register(waited, selectors.EVENT_READ)
            ready = selector.select(seconds)
        if self._closing:
            raise _Closed
        return bool(ready)

    def deliver(self, raw: bytes, origin: str) -> None:
        if self._closing:
            raise _Closed
        self.arrived.append((raw, time.time(), origin))

    def split(self, chunk: bytes, origin: str) -> None:
        """Delivers what a stream carries between one delimiter and the next, keeping what is not ended yet."""
        delimiter, rest = self.delimiter, self._rest
        if delimiter is None:
            self.deliver(chunk, origin)
            return
        since = max(0, len(rest) - len(delimiter) + 1)
        rest += chunk
        if rest.find(delimiter, since) < 0:
            if len(rest) > _LONGEST:
                rest.clear()
                raise ValueError("a message is longer than any that is taken")
            return
        *whole, last = bytes(rest).split(delimiter)
        self._rest = bytearray(last)
        for piece in whole:
            if delimiter == b"\n":
                piece = piece.removesuffix(b"\r")
            if piece:
                self.deliver(piece, origin)


class _Datagrams(_Line):
    """``udp://host:port``: every datagram sent to a port of this machine is a message."""

    _socket: socket.socket | None = None

    @property
    def place(self) -> str:
        return f"udp:{self.parts.port}"

    def prepare(self) -> None:
        host, port = self.parts.hostname or "0.0.0.0", self.parts.port
        family, kind, protocol, _, where = socket.getaddrinfo(host, port, type=socket.SOCK_DGRAM)[0]
        bound = socket.socket(family, kind, protocol)
        try:
            bound.bind(where)
        except OSError:
            bound.close()
            raise
        bound.setblocking(False)
        self._socket = bound
        self.url = _address("udp", self.parts.hostname or "", bound.getsockname()[1])
        self.opened()

    def listen(self) -> None:
        if self._socket is None:
            self.prepare()
        while True:
            try:
                raw, (host, port, *_) = self._socket.recvfrom(_CHUNK)
            except BlockingIOError:
                self.wait(self._socket)
                continue
            self.deliver(raw, _address("udp", host, port))

    def let_go(self) -> None:
        if self._socket is not None:
            self._socket.close()


class _Stream(_Line):
    """``tcp://host:port``: a server is called, and each line it sends is a message."""

    # What a socket raises that has nothing to read yet.
    _waits: tuple[type[OSError], ...] = (BlockingIOError,)

    def call(self, port: int | None = None) -> socket.socket:
        """The server, called at the port the address names or else at ``port``."""
        called = socket.create_connection((self.parts.hostname, self.parts.port or port), timeout=_ANSWER)
        called.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        return called

    def chunks(self, called: socket.socket) -> Iterator[bytes]:
        """What the server sends, as it comes, until it closes."""
        called.setblocking(False)
        while not self._closing:
            try:
                chunk = called.recv(_CHUNK)
            except self._waits:
                if not self.wait(called, None if self.open else _ANSWER):
                    raise TimeoutError("the server did not answer") from None
                continue
            if not chunk:
                return
            yield chunk
        raise _Closed

    def listen(self) -> None:
        self._rest = bytearray()
        with self.call() as called:
            self.opened()
            for chunk in self.chunks(called):
                self.split(chunk, self.url)


_TEXT, _BINARY, _CLOSE, _PING, _PONG = 1, 2, 8, 9, 10


class _WebSocket(_Stream):
    """``ws://host/path`` and ``wss://``: a server is called, and each message it sends is one."""

    def call(self, port: int | None = None) -> socket.socket:
        if self.parts.scheme == "ws":
            return super().call(80)
        import ssl

        self._waits = (BlockingIOError, ssl.SSLWantReadError)
        return ssl.create_default_context().wrap_socket(super().call(443), server_hostname=self.parts.hostname)

    def listen(self) -> None:
        host = self.parts.netloc.rpartition("@")[2]
        origin = f"{self.parts.scheme}://{host}"
        key = base64.b64encode(os.urandom(16)).decode()
        path = (self.parts.path or "/") + (f"?{self.parts.query}" if self.parts.query else "")
        with self.call() as called:
            called.sendall(f"GET {path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\n"
                           f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
                           .encode())
            received, message = bytearray(), bytearray()
            try:
                for chunk in self.chunks(called):
                    received += chunk
                    if not self.open:
                        if not _answered(received, key):
                            continue
                        self.opened()
                    while (frame := _frame(received)) is not None:
                        last, kind, payload = frame
                        if kind == _PING:
                            _send(called, _PONG, payload)
                        elif kind == _CLOSE:
                            _send(called, _CLOSE, payload[:2])
                            return
                        elif kind <= _BINARY:
                            message += payload
                            if len(message) > _LONGEST:
                                raise ValueError("a message is longer than any that is taken")
                            if last:
                                self.deliver(bytes(message), origin)
                                message.clear()
            except _Closed:
                _send(called, _CLOSE, struct.pack(">H", 1000))
                raise


def _answered(received: bytearray, key: str) -> bool:
    """Takes the server's answer to the call off ``received`` once it is all there; raises when it is a refusal."""
    end = received.find(b"\r\n\r\n")
    if end < 0:
        if len(received) > _CHUNK:
            raise ValueError("the server did not answer as a WebSocket server does")
        return False
    status, *lines = received[:end].decode("latin-1").split("\r\n")
    del received[:end + 4]
    if status.split(" ")[1:2] != ["101"]:
        raise ValueError(f"the server refused the call: {status}")
    headers = {name.strip().lower(): value.strip() for name, _, value in (line.partition(":") for line in lines)}
    digest = hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()
    if headers.get("sec-websocket-accept") != base64.b64encode(digest).decode():
        raise ValueError("the server did not answer as a WebSocket server does")
    return True


def _frame(received: bytearray) -> tuple[bool, int, bytes] | None:
    """Takes a frame off ``received``: whether it ends its message, its kind and what it carries."""
    if len(received) < 2:
        return None
    first, length = received[0], received[1]
    if first & 0x70 or length & 0x80:
        raise ValueError("the server sent a frame that was not agreed on")
    begins = 2
    if length >= 126:
        begins, layout = (4, ">H") if length == 126 else (10, ">Q")
        if len(received) < begins:
            return None
        (length,) = struct.unpack_from(layout, received, 2)
        if length > _LONGEST:
            raise ValueError("a message is longer than any that is taken")
    if len(received) < begins + length:
        return None
    payload = bytes(received[begins:begins + length])
    del received[:begins + length]
    return bool(first & 0x80), first & 0x0F, payload


def _send(called: socket.socket, kind: int, payload: bytes) -> None:
    """Sends a frame of at most 125 bytes, masked as a client's are; a server that is gone is not told."""
    mask = os.urandom(4)
    masked = bytes(byte ^ mask[index % 4] for index, byte in enumerate(payload))
    try:
        called.settimeout(_LET_GO)
        called.sendall(bytes((0x80 | kind, 0x80 | len(payload))) + mask + masked)
        called.setblocking(False)
    except OSError:
        pass


class _File(_Line):
    """``file:path``: each line a file holds is a message, and each line added to it."""

    _at = 0
    _which: tuple[int, int] | None = None
    #: When the file was last written, as it says itself, and what stood in it just before the place read up to.
    _written = 0
    _known = b""
    #: When it was last seen to change, by the clock of this program.
    _changed = 0.0

    def prepare(self) -> None:
        """Reads what was added since the last look, or all of a file that was replaced or written anew."""
        with open(unquote(self.parts.path), "rb") as file:
            status = os.fstat(file.fileno())
            which = status.st_dev, status.st_ino
            if which != self._which or (status.st_mtime_ns, status.st_size) != (self._written, self._at):
                self._changed, self._written = time.monotonic(), status.st_mtime_ns
                file.seek(max(0, self._at - len(self._known)))
                if which != self._which or file.read(len(self._known)) != self._known:
                    self._which, self._at, self._known, self._rest = which, 0, b"", bytearray()
                    file.seek(0)
                while chunk := file.read(_CHUNK):
                    self._at += len(chunk)
                    self._known = (self._known + chunk)[-_KNOWN:]
                    self.split(chunk, self.url)
        if self._rest and (time.monotonic() - self._changed >= _STILL or time.time() - status.st_mtime >= _STILL):
            last, self._rest = bytes(self._rest), bytearray()
            self.deliver(last.removesuffix(b"\r") if self.delimiter == b"\n" else last, self.url)
        self.opened()

    def listen(self) -> None:
        while True:
            self.prepare()
            self.wait(seconds=_LOOK)


_LINES: dict[str, type[_Line]] = {
    "udp": _Datagrams, "tcp": _Stream, "ws": _WebSocket, "wss": _WebSocket, "file": _File,
}


def _line(url: str, delimiter: bytes | None, capacity: int) -> _Line:
    parts = urlsplit(url)
    kind = _LINES.get(parts.scheme)
    if kind is None:
        raise ValueError(f"'{url}' is not an address a feed listens to: use one that begins with "
                         "udp:, tcp:, ws:, wss: or file:")
    if parts.scheme in ("udp", "tcp") and parts.port is None:
        raise ValueError(f"'{url}' names no port: write {parts.scheme}://host:port")
    if parts.scheme in ("tcp", "ws", "wss") and not parts.hostname:
        raise ValueError(f"'{url}' names no server: write {parts.scheme}://host:port")
    if parts.scheme == "file" and not parts.path:
        raise ValueError(f"'{url}' names no file: write file:path")
    return kind(parts, delimiter, capacity)


def _address(scheme: str, host: str, port: int) -> str:
    return f"{scheme}://[{host}]:{port}" if ":" in host else f"{scheme}://{host}:{port}"


def _reason(problem: Exception) -> str:
    if isinstance(problem, OSError) and problem.errno == errno.EADDRINUSE:
        return "another feed or program is listening there"
    return getattr(problem, "strerror", None) or str(problem) or type(problem).__name__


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
