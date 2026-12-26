"""What a feed listens to: a port of this machine, a server or a file, each on a thread of its own, and a source of an author's.

A :class:`_Line` takes messages as they come and keeps trying where there is
nothing to take them from. It hands on bytes and knows nothing of what they
say. A :class:`_Source` is asked for the same, and takes whatever the author's
own code hands it, from the thread that does.
"""

from __future__ import annotations

import base64
import errno
import hashlib
import os
import selectors
import socket
import struct
import threading
import time
from collections import deque
from collections.abc import Callable, Iterator
from typing import Any
from urllib.parse import SplitResult, urlsplit

__all__ = ["_Datagrams", "_Line", "_Source", "_line"]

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


class _Closed(Exception):
    """Raised on a line's thread when its feed was closed."""


class _Arrivals:
    """What has arrived and was not taken yet, the newest ``capacity`` of it.

    ``arrived`` is all that two threads share: any adds at its end, and the
    one that made this takes from its front.
    """

    def __init__(self, capacity: int):
        #: What each message was sent as, when it arrived and where from.
        self.arrived: deque[tuple[Any, float, str]] = deque(maxlen=capacity)
        #: How many were let go to make room for newer ones, since that was last asked.
        self.let_go_of = 0
        self._adding = threading.Lock()

    def add(self, sent: Any, origin: str) -> None:
        with self._adding:
            if len(self.arrived) == self.arrived.maxlen:
                self.let_go_of += 1
            self.arrived.append((sent, time.time(), origin))

    def keep(self, capacity: int) -> None:
        """Keeps so many from now on, with nothing that is added meanwhile lost."""
        with self._adding:
            self.let_go_of += max(0, len(self.arrived) - capacity)
            self.arrived = deque(self.arrived, capacity)

    def was_let_go(self) -> int:
        """How many were let go since this was last asked."""
        with self._adding:
            count, self.let_go_of = self.let_go_of, 0
        return count


class _Line(_Arrivals):
    """An address being listened to, on a thread of its own.

    It knows nothing of the feed it listens for, so a feed nobody holds
    any more is let go of, and closes the line as it goes.
    """

    def __init__(self, parts: SplitResult, delimiter: bytes | None, capacity: int):
        super().__init__(capacity)
        self.parts = parts
        self.url = parts.geturl()
        self.delimiter = delimiter
        self.open = False
        self.error: str | None = None
        self._rest = bytearray()
        self._closing = False
        self._thread: threading.Thread | None = None

    @property
    def place(self) -> str:
        """What two lines on one address have in common."""
        return self.url

    def start(self) -> None:
        try:
            self.prepare()
        except (OSError, ValueError) as problem:
            self.error = _reason(problem)
        # Closing one end is what wakes a thread that waits on the other.
        self._bell, self._heard = socket.socketpair()
        self._thread = threading.Thread(target=self._run, name=f"sigil feed {self.url}", daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._closing = True
        if self._thread is None:
            return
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
        self.add(raw, origin)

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

    def has_port_of(self, other: _Line) -> bool:
        """Whether this one listens where ``other`` is to: at the same port by the same address of this machine."""
        if not isinstance(other, _Datagrams) or not self.open:
            return False
        host, port = ([each.hostname or "0.0.0.0" for each in (self.parts, other.parts)], [urlsplit(self.url).port, other.parts.port])
        return host[0] == host[1] and port[0] == port[1]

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
        from urllib.request import url2pathname

        path, server = self.parts.path, self.parts.netloc
        if server[1:] == ":":
            # file://C:/path, where a drive stands in the place of a server.
            path = server + path
        elif server not in ("", "localhost"):
            path = f"//{server}{path}"
        # In an address a drive comes after a slash, which is no part of the path Windows opens.
        with open(url2pathname(path), "rb") as file:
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


class _Source(_Arrivals):
    """A function of an author's own, which is given ``arrive`` and answers what stops it, as something to listen to.

    ``url`` is what the function is called.
    """

    def __init__(self, source: Callable[[Callable[[Any], None]], Callable[[], object]], called: str, capacity: int):
        super().__init__(capacity)
        self.url = called
        self.open = False
        self.error: str | None = None
        self._closing = False
        #: The function, called once.
        self.source = source
        self._stop: Callable[[], object] | None = None

    @property
    def place(self) -> object:
        return self

    def start(self) -> None:
        stop = self.source(self.arrive)
        if not callable(stop):
            self._closing = True
            raise TypeError(f"{self.url}() is given to a feed to start what sends messages, and answers what stops that, a function "
                            f"of no arguments, not {stop!r}: write return line.close, or return a function that ends all it began")
        self._stop, self.open = stop, True

    def arrive(self, value: Any, /) -> None:
        """Has a value be heard as a message on the sketch's thread; called from any thread, and in vain once the feed is closed."""
        if not self._closing:
            self.add(value, self.url)

    def close(self) -> None:
        self._closing, self.open = True, False
        stop, self._stop = self._stop, None
        if stop is not None:
            stop()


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
