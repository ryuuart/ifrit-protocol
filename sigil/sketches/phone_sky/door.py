"""A door for browsers: one address that hands out the pages of a folder, tells them all the same, and hears what each says.

A browser that opens the address is given ``index.html``, and any other file of
the folder by its name. The page then speaks to the address it came from, by
three words every browser has:

    new EventSource(".").onmessage = ({data}) => ...    what is told, as it is told
    fetch(".", {method: "POST", body: "..."})           something said

The door knows nothing of what is said: what it is given to tell is text, and
what it hears is bytes. Whoever can reach the port can do both, so what is heard
is to be read as what a stranger said.
"""

import socket
from collections.abc import Callable
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Condition, Event, Thread
from typing import NamedTuple

LONGEST = 65536             # bytes of what is said at once: more is refused
AGAIN = 0.5                 # seconds until a port that another program holds is tried again
LOOK = 0.1                  # seconds from one look to the next at whether the door is to be shut


class Said(NamedTuple):
    """What came through the door: from which machine, and the bytes."""

    who: str
    raw: bytes


class Door:
    """``Feed(door.open)`` opens it, and ``door.tell(text)`` tells every page that is open."""

    def __init__(self, port: int, path: str, pages: Path, bind: str = "") -> None:
        self.port, self.path, self.pages, self.bind = port, path.rstrip("/"), pages, bind
        self.news, self.told, self.count = Condition(), "", 0
        #: Where a phone finds it while it is open, why it is not open, and how many pages are listening.
        self.address: str | None = None
        self.error: str | None = None
        self.phones = 0

    def tell(self, text: str) -> None:
        """Tells every page. One that is slow is told the newest next, and what it missed not at all."""
        with self.news:
            self.told, self.count = text, self.count + 1
            self.news.notify_all()

    def open(self, arrive: Callable[[Said], None]) -> Callable[[], None]:
        ended = Event()

        def run() -> None:
            while not ended.is_set():
                try:
                    server = ThreadingHTTPServer((self.bind, self.port), partial(_Answer, self, arrive, ended))
                except OSError as error:
                    self.error = f"port {self.port}: {error.strerror}"
                    ended.wait(AGAIN)
                    continue
                with server:
                    server.timeout, self.error = LOOK, None
                    self.address = f"http://{self.bind or own_address()}:{server.server_port}{self.path}/"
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
    """One request, on a thread of its own."""

    timeout = 10            # seconds a phone that takes nothing is waited for

    def __init__(self, door: Door, arrive: Callable[[Said], None], ended: Event, *request) -> None:
        self.door, self.arrive, self.ended = door, arrive, ended
        super().__init__(*request, directory=str(door.pages))

    def do_GET(self) -> None:
        if not self.path.startswith(f"{self.door.path}/"):
            self.send_response(302)
            self.send_header("Location", f"{self.door.path}/")
            self.end_headers()
        elif "text/event-stream" in self.headers.get("Accept", ""):
            self.tell()
        else:
            self.path = self.path.removeprefix(self.door.path)
            super().do_GET()

    def do_POST(self) -> None:
        length = self.headers.get("Content-Length", "")
        if not (length.isascii() and length.isdigit() and int(length) <= LONGEST):
            self.send_error(413)
            return
        self.arrive(Said(self.client_address[0], self.rfile.read(int(length))))
        self.send_response(204)
        self.end_headers()

    def tell(self) -> None:
        """Sends each thing told as an event, until the page is closed or the door is."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        door, seen = self.door, 0
        with door.news:
            door.phones += 1
        try:
            while not self.ended.is_set():
                with door.news:
                    door.news.wait_for(lambda: door.count != seen, timeout=1)
                    is_new, seen, told = door.count != seen, door.count, door.told
                if is_new:
                    lines = "\n".join(f"data: {line}" for line in told.splitlines())
                    self.wfile.write(f"{lines}\n\n".encode())
        except OSError:
            self.close_connection = True
        finally:
            with door.news:
                door.phones -= 1

    def end_headers(self) -> None:
        if self.command == "GET":
            self.send_header("Cache-Control", "no-store")   # a page that was saved is what the next reload has
        super().end_headers()

    def log_message(self, *said: object) -> None:
        pass
