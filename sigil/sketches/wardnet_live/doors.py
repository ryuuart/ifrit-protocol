"""The doors messages come through. A door knows nothing of what is said: it brings it, with who said it and how to answer.

Each is a function of what is to be called with whatever arrives, and opens one feed:

    datagrams(heard, "udp://127.0.0.1:27030")
    lines(heard, "tcp://127.0.0.1:27032")
    browser(heard, 27031)
    lines(heard, "file:/var/log/wardnet.log")

What arrives is read here into the fields of a message, or into an `Unread` that says why it is none. That is no
`decode` that raises, since then nobody would hear of it, and whoever sent it could not be told.
"""

import json
import socket
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlsplit

from sigil import on_cleanup
from sigil.feed import Feed, Message
from wardnet_live.wall import Unread, words
from wardnet_live.websocket import serve

PATH = "/wardnet"                                   # where a page's socket connects
PAGES = Path(__file__).parent / "pages"             # what the same port hands to a browser
ROOM = 8192                                         # messages that may wait for a frame, so that no burst drives one out


class Arrived(NamedTuple):
    """What came through a door: the fields of a message or why it is none, who said it, and how to answer."""

    data: dict | Unread
    origin: str
    stamp: float
    tell: Callable[[str], object] | None


class Door(NamedTuple):
    feed: Feed
    address: str
    can_answer: bool


def read(raw: bytes) -> dict | Unread:
    """The fields of a message, or what is wrong with it."""
    def refuse(name: str):
        raise ValueError(f"{name} is no number of JSON")

    try:
        said = raw.decode()
        fields = json.loads(said, parse_constant=refuse)
    except UnicodeDecodeError:
        return Unread("bytes that are no text", raw[:60].hex(" "))
    except json.JSONDecodeError as problem:
        why = "ends in the middle" if problem.pos >= len(said.rstrip()) or "Unterminated" in problem.msg else "is no JSON"
        return Unread(why, words(said))
    except (ValueError, RecursionError) as problem:
        return Unread(words(problem), words(said))
    return fields if isinstance(fields, dict) else Unread("a value, and no message", words(said))


def datagrams(heard: Callable[[Arrived], None], url: str) -> Door:
    """Answered by a datagram. A feed only listens, so the answer leaves by a port of its own."""
    line = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    line.setblocking(False)
    on_cleanup(line.close)

    def hear(message: Message):
        sender = urlsplit(message.origin)
        back = sender.hostname, sender.port
        heard(Arrived(message.data, message.origin, message.time_stamp,
                      lambda answer: line.sendto(answer.encode("utf-8", "replace"), back)))

    feed = Feed(url, on_message=hear, decode=read, capacity=ROOM)
    return Door(feed, feed.url, True)


def lines(heard: Callable[[Arrived], None], url: str) -> Door:
    """A line a message, from a server that is called or a file that grows. Neither can be answered."""
    feed = Feed(url, on_message=lambda message: heard(Arrived(message.data, url, message.time_stamp, None)),
                decode=read, capacity=ROOM)
    return Door(feed, url, False)


def browser(heard: Callable[[Arrived], None], port: int = 0) -> Door:
    """A WebSocket, and on the same port of this machine the page that calls it. A feed calls servers and is none."""
    listening = socket.create_server(("127.0.0.1", port))

    def listen(arrive):
        return serve(listening, PATH, PAGES, lambda *said: arrive(said))

    def hear(message: Message):
        raw, sender, tell = message.data
        heard(Arrived(read(raw), sender, message.time_stamp, tell))

    feed = Feed(listen, on_message=hear, capacity=ROOM)
    return Door(feed, f"http://localhost:{listening.getsockname()[1]}/", True)
