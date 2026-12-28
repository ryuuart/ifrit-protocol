"""Everything the sheet listens at: the other program, started and told the time, and the kinds of door that `sigil.feed` has no address for."""

import asyncio
import json
import sys
from collections.abc import Callable
from contextlib import suppress
from multiprocessing.connection import Client, Listener
from pathlib import Path
from subprocess import PIPE, Popen
from threading import Thread

from sigil import on_cleanup
from feed_doors.region import Region

Arrive = Callable[[bytes], None]


class Program:
    """The program that sends. It is told the time of the sky, and has sent what is due by then once it answers."""

    def __init__(self, roof: str, doors: dict) -> None:
        self.running = Popen([sys.executable, "-m", "feed_doors.sender", "--told", "--roof", roof, "--doors", json.dumps(doors)],
                             cwd=Path(__file__).parent.parent, stdin=PIPE, stdout=PIPE, text=True, encoding="utf-8", bufsize=1)
        on_cleanup(self.running.communicate)
        self.ports: dict[str, int] = json.loads(self.running.stdout.readline())
        self.told = -1.0

    def tell(self, time: float, sent: Callable[[], None]) -> None:
        """Tells it the time and has ``sent`` called once it has sent what is due. Where the time has gone on by much, as it has when
        the sketch is saved, it is told every second between, so that no message is written over before it was looked at.

        The first it is told is the beginning, whatever the time: a feed of a function is not open before a frame has been drawn, and
        a program that waits there for a call would wait for ever."""
        if self.told < 0:
            time = 0.0
        while self.told < time:
            self.told = min(time, self.told + 1)
            self.running.stdin.write(f"{self.told}\n")
            self.running.stdout.readline()
            sent()


class Looked:
    """A region of memory that is looked at when it is asked to be. `arrive` is called with what stands there, where that is new."""

    def __init__(self, name: str) -> None:
        self.name, self.look = name, lambda: None
        self.written = 0                # how many messages were, by the count that the region itself keeps

    def source(self, arrive: Arrive) -> Callable[[], None]:
        region = Region(self.name)

        def look() -> None:
            count, message = region.look()
            if count != self.written and message:
                self.written = count
                arrive(message)

        self.look = look
        return region.close


class Pipe:
    """A line between two programs of one machine, waited on by a thread. A machine names it as it can: by a path, or as a named pipe."""

    def __init__(self) -> None:
        self.listener, self.called = Listener(), False
        self.address = self.listener.address

    def source(self, arrive: Arrive) -> Callable[[], None]:
        def run() -> None:
            with suppress(EOFError, OSError), self.listener.accept() as line:
                self.called = True
                while True:
                    arrive(line.recv_bytes())

        def stop() -> None:
            if not self.called:         # a call that says nothing, so that the thread waits no more
                with suppress(OSError):
                    Client(self.address).close()
            self.listener.close()

        Thread(target=run, daemon=True).start()
        return stop


def server_source(program: Program, encoding: str) -> Callable[[Arrive], Callable[[], None]]:
    """A server that is called by a library on an event loop: each message is read whole by its length, which stands before it.

    It holds the program and not the number of its port, so that a sketch that is saved calls the program it has started then."""
    async def talk(arrive: Arrive) -> None:
        reader, writer = await asyncio.open_connection("127.0.0.1", program.ports[encoding])
        with suppress(asyncio.IncompleteReadError):
            while True:
                size = int.from_bytes(await reader.readexactly(2))
                arrive(await reader.readexactly(size))
        writer.close()

    def source(arrive: Arrive) -> Callable[[], None]:
        loop = asyncio.new_event_loop()
        talking = loop.create_task(talk(arrive))

        def run() -> None:
            with suppress(asyncio.CancelledError):
                loop.run_until_complete(talking)
            loop.close()

        def stop() -> None:
            with suppress(RuntimeError):        # the loop is closed already
                loop.call_soon_threadsafe(talking.cancel)

        Thread(target=run, daemon=True).start()
        return stop

    return source
