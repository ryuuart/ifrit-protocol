"""A message left in memory that two programs share: written over by one, looked at by the other.

Nothing locks and nobody is told. The head of the region says how many
messages were written, how long the one that stands is and what its bytes sum
to, so a reader that looked while it was being written finds that the sum is
wrong, and looks again.
"""

from collections.abc import Callable
from multiprocessing.shared_memory import SharedMemory
from os import getpid
from struct import Struct
from threading import Event, Thread
from zlib import crc32

HEAD = Struct("<QIII")      # how many were written, the length, the sum, and the number of the program that made the region
ROOM = 4096
LOOK = 0.001                # seconds from one look to the next


def create(name: str) -> SharedMemory:
    """The region, made anew. One that a program left behind under that name is taken away first."""
    try:
        left = SharedMemory(name, track=False)
        left.close()
        left.unlink()
    except FileNotFoundError:
        pass
    region = SharedMemory(name, create=True, size=HEAD.size + ROOM, track=False)
    HEAD.pack_into(region.buf, 0, 0, 0, 0, getpid())
    return region


def write(region: SharedMemory, count: int, message: bytes) -> None:
    region.buf[HEAD.size:HEAD.size + len(message)] = message
    HEAD.pack_into(region.buf, 0, count, len(message), crc32(message), getpid())


def remove(region: SharedMemory) -> None:
    """Takes the region away, unless another program has made its own under that name since."""
    region.close()
    try:
        standing = SharedMemory(region.name, track=False)
    except FileNotFoundError:
        return
    *_, maker = HEAD.unpack_from(standing.buf)
    standing.close()
    if maker == getpid():
        standing.unlink()


def look(name: str) -> tuple[int, bytes] | None:
    """How many messages were written, and the one that stands, or nothing where none stands whole."""
    try:
        region = SharedMemory(name, track=False)
    except (FileNotFoundError, ValueError):     # not made yet, or made and still without a size
        return None
    count, size, summed, _ = HEAD.unpack_from(region.buf)
    message = bytes(region.buf[HEAD.size:HEAD.size + size])
    region.close()
    return (count, message) if count and crc32(message) == summed else None


def region(name: str) -> Callable[[Callable[[bytes], None]], Callable[[], None]]:
    """What a feed starts to be handed each message that is found there. Either program may be the first to run."""
    def shared_memory(arrive: Callable[[bytes], None]) -> Callable[[], None]:
        ended = Event()

        def watch() -> None:
            seen = None
            while not ended.wait(LOOK):
                found = look(name)
                if found and found != seen:
                    seen = found
                    arrive(found[1])

        Thread(target=watch, daemon=True).start()
        return ended.set

    return shared_memory
