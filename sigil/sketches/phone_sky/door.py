"""A door for browsers: one address that hands out the pages of a folder, hears what each hand says, answers it, and tells.

A browser that opens the address is given ``index.html``, and any other file of
the folder by its name. The page then speaks to the address it came from, with
a token of its own in it, which is how one hand is known from another:

    new EventSource("?hand=" + token)                       what is told, to all or to this one
    fetch("?hand=" + token, {method: "POST", body})         something said, answered with what the wall made of it

A line on which something is said waits until the wall has read it, which is at
its next frame, and is answered 200 with what the wall says to that, 400 where
it could not be read, and 503 where the wall did not come to it.

The door knows nothing of what is said: what it is given to tell is text, and
what it hears is bytes. Whoever can reach the port can do both, so what is heard
is to be read as what a stranger said.
"""

import json
import socket
from collections import Counter, defaultdict, deque
from collections.abc import Callable
from concurrent.futures import Future, TimeoutError
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Condition, Event, Thread
from time import monotonic
from typing import NamedTuple
from urllib.parse import parse_qs, urlsplit

LONGEST = 4096              # bytes of what is said at once: more is refused
AGAIN = 0.5                 # seconds until a port that another program holds is tried again
LOOK = 0.1                  # seconds from one look to the next at whether the door is to be shut
PATIENCE = 0.3              # seconds that a line waits for the wall to read what was said on it
WAITING = 2000              # messages of one hand that wait for the wall. Past it that hand's own oldest are let go, and nobody else's


class Said(NamedTuple):
    """What came through the door: whose it is, the bytes, when, from which machine, and who waits to be answered."""

    token: str
    raw: bytes
    at: float
    address: str
    waits: Future

    def answer(self, made_of_it: dict | None) -> None:
        """What the wall made of it, or None where it could not be read."""
        self.waits.set_result(made_of_it)


class Door:
    """``open()`` it, ``answer`` each that was ``heard()``, and ``tell`` everybody, or one by its token.

    What is told is only the newest: a page that is slow never has the older. What
    must not be missed is what a page is to ``know``.
    """

    def __init__(self, port: int, path: str, pages: Path, bind: str) -> None:
        self.port, self.path, self.pages, self.bind = port, path.rstrip("/"), pages, bind
        self.news, self.common, self.count = Condition(), "", 0
        self.own: dict[str, tuple[int, str]] = {}
        self.waiting: dict[str, deque[Said]] = defaultdict(partial(deque, maxlen=WAITING))
        #: What one is told first at each new line, once for all of it.
        self.known: dict[str, str] = {}
        #: Where a phone finds it while it is open, why it is not open, and whose pages are listening, with how many each has open.
        self.address: str | None = None
        self.error: str | None = None
        self.listening: Counter[str] = Counter()

    def url(self) -> str:
        """Where a phone finds it, or will."""
        return f"http://{self.bind or own_address()}:{self.port}{self.path}/"

    def tell(self, text: str, to: str | None = None) -> None:
        """Tells every page, or one. A page that is slow is told the newest next, and what it missed not at all."""
        with self.news:
            self.count += 1
            if to is None:
                self.common = text
            else:
                self.own[to] = self.count, text
            self.news.notify_all()

    def know(self, text: str, to: str) -> None:
        """Tells one a thing that stays so: once on each line it opens, before anything else, and now on those that are open."""
        with self.news:
            self.known[to] = text
            self.count += 1
            self.news.notify_all()

    def heard(self) -> list[Said]:
        """What came since it was last asked, in the order it came. A hand that says too much loses of its own and of nobody else's."""
        with self.news:
            came = sorted((said for line in self.waiting.values() for said in line), key=lambda said: said.at)
            self.waiting.clear()
        return came

    def open(self) -> Callable[[], None]:
        """Listens from now on, on a thread of its own, and answers what shuts it."""
        ended = Event()

        def run() -> None:
            while not ended.is_set():
                try:
                    server = ThreadingHTTPServer((self.bind, self.port), partial(_Answer, self, ended))
                except OSError as error:
                    self.error = f"port {self.port}: {error.strerror}"
                    ended.wait(AGAIN)
                    continue
                with server:
                    server.timeout, self.error, self.address = LOOK, None, self.url()
                    while not ended.is_set():
                        server.handle_request()
                    self.address = None

        Thread(target=run, daemon=True).start()
        return ended.set


def own_address() -> str:
    """The address other machines of the network have for this one. Nothing is sent to find it."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as asked:
        try:
            asked.connect(("192.0.2.1", 9))
            return asked.getsockname()[0]
        except OSError:
            return "127.0.0.1"


class _Answer(SimpleHTTPRequestHandler):
    """One line that a browser keeps, on a thread of its own."""

    protocol_version = "HTTP/1.1"           # so that a line is kept, and no hand waits for a new one at each word
    disable_nagle_algorithm = True
    timeout = 10                            # seconds a phone that takes nothing is waited for

    def __init__(self, door: Door, ended: Event, *request) -> None:
        self.door, self.ended = door, ended
        super().__init__(*request, directory=str(door.pages))

    def token(self) -> str:
        return parse_qs(urlsplit(self.path).query).get("hand", [""])[0][:40]

    def do_GET(self) -> None:
        if not self.path.startswith(f"{self.door.path}/"):
            self.send_response(302)
            self.send_header("Location", f"{self.door.path}/")
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif "text/event-stream" in self.headers.get("Accept", ""):
            self.tell(self.token())
        else:
            self.path = self.path.removeprefix(self.door.path)
            super().do_GET()

    def do_POST(self) -> None:
        length, token = self.headers.get("Content-Length", ""), self.token()
        if not token or not (length.isascii() and length.isdigit() and int(length) <= LONGEST):
            self.close_connection = True
            self.send_error(413 if token else 400)
            return
        raw = self.rfile.read(int(length))
        said = Said(token, raw, monotonic(), self.client_address[0], Future())
        with self.door.news:
            self.door.waiting[token].append(said)
        try:
            made_of_it = said.waits.result(PATIENCE)
            status, answer = (200, made_of_it) if made_of_it else (400, {"unread": True})
        except TimeoutError:
            status, answer = 503, {"waits": True}
        answer = json.dumps(answer).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(answer)))
        self.end_headers()
        self.wfile.write(answer)

    def tell(self, token: str) -> None:
        """Sends each thing told as an event, until the page is closed or the door is."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        self.close_connection = True
        door, seen, own, knows = self.door, 0, 0, False
        with door.news:
            door.listening[token] += 1
        try:
            while not self.ended.is_set():
                with door.news:
                    door.news.wait_for(lambda: door.count != seen, timeout=1)
                    is_new, seen, common = door.count != seen, door.count, door.common
                    since, mine = door.own.get(token, (0, ""))
                    first, knows = "" if knows else door.known.get(token, ""), knows or token in door.known
                for text in (first, common if is_new else "", mine if since > own else ""):
                    if text:
                        self.wfile.write(f"data: {text}\n\n".encode())
                own = max(own, since)
        except OSError:
            pass
        finally:
            with door.news:
                door.listening[token] -= 1
                door.listening += Counter()         # one that has none open any more is not in it

    def end_headers(self) -> None:
        if self.command == "GET":
            self.send_header("Cache-Control", "no-store")   # a page that was saved is what the next reload has
        super().end_headers()

    def log_message(self, *said: object) -> None:
        pass
