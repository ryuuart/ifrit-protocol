"""As much of WebSocket as two programs of one machine need: a server that also hands out a folder of pages, and a caller.

Text goes both ways, whole or in pieces, and a ping is answered. What is not here is what the open network asks for:
no encryption, no compression, and no check of which page calls.
"""

import mimetypes
import socket
from base64 import b64encode
from collections.abc import Callable, Iterator
from contextlib import suppress
from hashlib import sha1
from os import urandom
from pathlib import Path
from struct import pack, unpack
from threading import Lock, Thread
from typing import BinaryIO
from urllib.parse import urlsplit

MORE, TEXT, SHUT, PING, PONG = 0x0, 0x1, 0x8, 0x9, 0xA
LONGEST = 1 << 20               # bytes of one message: whoever says more is hung up on
ACCEPTED = b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def frame(said: bytes, kind: int = TEXT, masked: bool = False) -> bytes:
    """One message as it goes over the line. What a caller sends is masked, and what a server sends is not."""
    size = len(said)
    short = size if size < 126 else 126 if size < 1 << 16 else 127
    head = bytes((0x80 | kind, masked << 7 | short)) + (b"" if short < 126 else pack(">H" if short == 126 else ">Q", size))
    if not masked:
        return head + said
    mask = urandom(4)
    return head + mask + unmasked(said, mask)


def unmasked(said: bytes, mask: bytes) -> bytes:
    return bytes(byte ^ mask[place % 4] for place, byte in enumerate(said))


def frames(line: BinaryIO) -> Iterator[tuple[int, bytes]]:
    """Each message that comes on a line, until it ends or says what is none."""
    pieces, of = b"", TEXT
    while len(head := line.read(2)) == 2:
        kind, size = head[0] & 0x0F, head[1] & 0x7F
        if size > 125:
            size, = unpack(*((">H", line.read(2)) if size == 126 else (">Q", line.read(8))))
        if size + len(pieces) > LONGEST:
            return
        mask = line.read(4) if head[1] & 0x80 else bytes(4)
        said = unmasked(line.read(size), mask)
        if kind > TEXT + 1:
            yield kind, said            # what steers the line is never in pieces, and may come between those of another
            continue
        pieces, of = pieces + said, kind or of
        if head[0] & 0x80:
            yield of, pieces
            pieces = b""


def accepted(key: str) -> str:
    return b64encode(sha1(key.encode() + ACCEPTED).digest()).decode()


def head_of(line: BinaryIO) -> tuple[str, dict[str, str]]:
    """The first line of a request or an answer, and its headers."""
    first = line.readline(4096).decode("latin-1").strip()
    headers = {}
    while (said := line.readline(4096).decode("latin-1").strip()) and len(headers) < 100:
        name, _, value = said.partition(":")
        headers[name.lower()] = value.strip()
    return first, headers


def serve(listening: socket.socket, path: str, pages: Path, heard: Callable[[bytes, str, Callable], None]) -> Callable:
    """Answers whoever calls: a socket at `path`, and a page of the folder anywhere else. What it answers ends it."""
    calling = set()

    def answer(caller: socket.socket, who: str) -> None:
        with suppress(OSError, ValueError, IndexError), caller, caller.makefile("rb") as line:
            asked, headers = head_of(line)
            where = urlsplit(asked.split(" ")[1]).path
            if where == path and "sec-websocket-key" in headers:
                caller.sendall(("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                                f"Sec-WebSocket-Accept: {accepted(headers['sec-websocket-key'])}\r\n\r\n").encode())
                talk(caller, line, who)
            else:
                hand_out(caller, where)
        calling.discard(caller)

    def talk(caller: socket.socket, line: BinaryIO, who: str) -> None:
        turn = Lock()                   # the sketch answers on its own thread while a ping is answered on this

        def tell(answer: str, kind: int = TEXT) -> None:
            with turn:
                caller.sendall(frame(answer.encode("utf-8", "replace"), kind))

        for kind, said in frames(line):
            if kind == SHUT:
                return
            if kind == PING:
                with turn:
                    caller.sendall(frame(said, PONG))
            elif kind != PONG:
                heard(said, who, tell)

    def hand_out(caller: socket.socket, where: str) -> None:
        page = (pages / (where.lstrip("/") or "index.html")).resolve()
        is_there = page.is_relative_to(pages) and page.is_file()
        body = page.read_bytes() if is_there else b"There is no such page.\n"
        kind = mimetypes.guess_type(page)[0] if is_there else "text/plain"
        caller.sendall(f"HTTP/1.1 {'200 OK' if is_there else '404 Not Found'}\r\nContent-Type: {kind}\r\n"
                       f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n".encode() + body)

    def run() -> None:
        with suppress(OSError):         # the port was shut, which is how this ends
            while True:
                caller, (host, port, *_) = listening.accept()
                calling.add(caller)
                Thread(target=answer, args=(caller, f"ws://{host}:{port}"), daemon=True).start()

    def end() -> None:
        for each in (listening, *calling):
            with suppress(OSError):
                each.shutdown(socket.SHUT_RDWR)
            each.close()

    Thread(target=run, daemon=True).start()
    return end


class Caller:
    """A program that calls a server, says text to it and hears what is answered."""

    def __init__(self, address: str, heard: Callable[[str], None]) -> None:
        where, key = urlsplit(address), b64encode(urandom(16)).decode()
        self.socket = socket.create_connection((where.hostname, where.port), timeout=5)
        self.socket.sendall((f"GET {where.path or '/'} HTTP/1.1\r\nHost: {where.netloc}\r\nUpgrade: websocket\r\n"
                             f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        line = self.socket.makefile("rb")
        _, headers = head_of(line)
        if headers.get("sec-websocket-accept") != accepted(key):
            raise OSError(f"{address} is no WebSocket server")
        self.socket.settimeout(None)

        def listen() -> None:
            with suppress(OSError):
                for kind, said in frames(line):
                    if kind == TEXT:
                        heard(said.decode())

        Thread(target=listen, daemon=True).start()

    def say(self, said: bytes) -> None:
        self.socket.sendall(frame(said, masked=True))
