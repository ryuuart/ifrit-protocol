"""A message left in memory that two programs share: written over by one, looked at by the other.

Nothing locks and nobody is told. The head of the region says how many messages were written, how long the one that stands is and what
its bytes sum to, so a reader that looked while it was being written finds that the sum is wrong, and looks again.
"""

from multiprocessing.shared_memory import SharedMemory
from struct import Struct
from zlib import crc32

HEAD = Struct("<QII")                   # how many were written, the length and the sum
ROOM = 4096


class Region:
    """A region by its name. Whoever makes it takes it away again."""

    def __init__(self, name: str, *, make: bool = False) -> None:
        self.made, self.count = make, 0
        self.shared = SharedMemory(name, create=make, size=HEAD.size + ROOM if make else 0, track=False)
        if make:
            HEAD.pack_into(self.shared.buf, 0, 0, 0, 0)

    def write(self, message: bytes) -> None:
        self.count += 1
        self.shared.buf[HEAD.size:HEAD.size + len(message)] = message
        HEAD.pack_into(self.shared.buf, 0, self.count, len(message), crc32(message))

    def look(self) -> tuple[int, bytes]:
        """How many messages were written, and the one that stands, which is empty where none stands whole."""
        count, size, summed = HEAD.unpack_from(self.shared.buf)
        message = bytes(self.shared.buf[HEAD.size:HEAD.size + size])
        return count, message if crc32(message) == summed else b""

    def close(self) -> None:
        self.shared.close()
        if self.made:
            self.shared.unlink()
