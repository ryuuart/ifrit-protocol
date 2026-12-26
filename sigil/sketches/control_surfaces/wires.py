"""What the bytes of three wires mean, both ways, and a port that hears and answers.

Every message is read as a `Said`: an address, its arguments and who said it,
so that whoever hears one need not know which wire it came by:

    /1/fader3        (0.42,)              a fader of the desk's first page, and /1/fader3/z whether a finger is on it
    /note/38         (120, 1)             a pad struck, and by which channel; 0 as it comes up
    /control/16      (127, 1)             a knob, or one step of an encoder
    /artnet/0        (7, 115, 255, ...)   a packet's number, and then every dimmer of its universe

An answer is a packet, and leaves by the port at which the device called.
"""

import socket
from collections.abc import Callable, Iterator
from struct import pack, unpack_from
from threading import Condition, Event, Thread
from typing import Any, NamedTuple
from urllib.parse import urlsplit

from sigil.feed import OscMessage

NOTE_OFF, NOTE_ON, CONTROL = 0x80, 0x90, 0xB0
LENGTHS = {0x80: 2, 0x90: 2, 0xA0: 2, 0xB0: 2, 0xC0: 1, 0xD0: 1, 0xE0: 2}       # the data bytes after each kind of status
SYSTEM = {0xF1: 1, 0xF2: 2, 0xF3: 1}
PLUGGED = bytes((0xF0, 0x7E, 0x00, 0x06, 0x02, 0x7D, 0xF7))                     # MIDI's own answer to who is there
BAUD = 31250                        # bits a second of a MIDI cable, ten of them to a byte
STEADY, BLINKING, PULSING = 1, 2, 3                                             # the channel a pad's light is told by
ART_NET, DIMMERS, VERSION = b"Art-Net\0", 0x5000, 14


class Said(NamedTuple):
    address: str
    arguments: tuple = ()
    by: str = ""


def midi(raw: bytes) -> Iterator[OscMessage]:
    """MIDI as it runs down a cable. A status is said once for as many messages as follow, and a clock may stand between any two bytes."""
    status, said, exclusive = 0, [], False
    for byte in raw:
        if byte >= 0xF8:
            yield OscMessage(f"/clock/{byte:02x}", ())
        elif byte == 0xF7:
            yield OscMessage("/exclusive", tuple(said))
            status, said, exclusive = 0, [], False
        elif byte >= 0x80:
            status, said, exclusive = byte, [], byte == 0xF0
        elif status:
            said.append(byte)
            if not exclusive and len(said) == LENGTHS.get(status & 0xF0, SYSTEM.get(status, 0)):
                yield meant(status, said)
                said = []
        else:
            raise ValueError("a MIDI message begins with a status")


def meant(status: int, said: list[int]) -> OscMessage:
    """Struck with no force is how many controllers say that a pad came up."""
    channel = (status & 0x0F) + 1
    match status & 0xF0, said:
        case 0x90, [note, force]:
            return OscMessage(f"/note/{note}", (force, channel))
        case 0x80, [note, _]:
            return OscMessage(f"/note/{note}", (0, channel))
        case 0xB0, [number, value]:
            return OscMessage(f"/control/{number}", (value, channel))
        case 0xE0, [fine, coarse]:
            return OscMessage("/bend", (coarse * 128 + fine, channel))
        case _:
            return OscMessage(f"/status/{status:02x}", tuple(said))


def artnet(raw: bytes) -> Iterator[OscMessage]:
    """The dimmers of one Art-Net packet, all of its universe at once, after the number it has in its sequence."""
    if not raw.startswith(ART_NET):
        raise ValueError("this is no Art-Net packet")
    code, = unpack_from("<H", raw, 8)
    if code == DIMMERS:
        sequence, universe, count = raw[12], unpack_from("<H", raw, 14)[0], unpack_from(">H", raw, 16)[0]
        if len(raw) < 18 + count:
            raise ValueError("an Art-Net packet ends before the last of its dimmers")
        yield OscMessage(f"/artnet/{universe}", (sequence, *raw[18:18 + count]))


def osc_packet(address: str, *said: float | str) -> bytes:
    def padded(words: str) -> bytes:
        return words.encode() + b"\0" * (4 - len(words) % 4)

    kinds = "".join("s" if isinstance(each, str) else "f" for each in said)
    return padded(address) + padded("," + kinds) + b"".join(padded(each) if isinstance(each, str) else pack(">f", each) for each in said)


def light_packet(note: int, color: int, how: int = STEADY) -> bytes:
    """A pad's light: its colour is said as the force of a note, and whether it is steady, blinks or pulses by the channel."""
    return bytes((NOTE_ON + how - 1, note, color))


def control_packet(number: int, value: int) -> bytes:
    return bytes((CONTROL, number, value))


def artnet_packet(universe: int, sequence: int, levels: list[int]) -> bytes:
    """Dimmers go out in pairs, so an odd number of them has one more behind it."""
    levels = [*levels, *[0] * (len(levels) % 2)]
    return (ART_NET + pack("<H", DIMMERS) + pack(">H", VERSION) + pack("<BBH", sequence, 0, universe)
            + pack(">H", len(levels)) + bytes(levels))


def host_and_port(address: str) -> tuple[str, int]:
    """Where to send for an address, which is on this machine where it names no other."""
    where = urlsplit(address)
    return where.hostname or "127.0.0.1", where.port or 0


def bound(address: str) -> socket.socket:
    """A socket at a port of this machine. Lighting programs hear Art-Net side by side at one port, where the system lets them."""
    line = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    if hasattr(socket, "SO_REUSEPORT") and urlsplit(address).port:
        line.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
    line.bind((urlsplit(address).hostname or "", urlsplit(address).port or 0))
    return line


class Port:
    """One end of a wire for both ways: `open` is the source of a feed, and `send` answers by the line that was called.

    A feed only hears, and an answer that leaves by another socket comes from a
    port the device never called. So the socket is held here.
    """

    def __init__(self, address: str):
        self.line, self.handed = bound(address), 0
        host, port = self.line.getsockname()
        self.url = f"udp://{'127.0.0.1' if host == '0.0.0.0' else host}:{port}"
        self.came = Condition()

    def open(self, arrive: Callable[[Any], None]) -> Callable[[], None]:
        ended = Event()
        self.line.settimeout(0.1)

        def run():
            while not ended.is_set():
                try:
                    raw, (host, port) = self.line.recvfrom(65536)
                except TimeoutError:
                    continue
                except OSError:             # Windows says so here where a device that was answered has gone
                    continue
                arrive((raw, f"udp://{host}:{port}"))
                with self.came:
                    self.handed += 1
                    self.came.notify_all()
            self.line.close()

        Thread(target=run, daemon=True).start()
        return ended.set

    def send(self, raw: bytes, to: str) -> None:
        self.line.sendto(raw, host_and_port(to))

    def wait(self, count: int) -> None:
        """Until so many packets have come in all, or a second has gone."""
        with self.came:
            self.came.wait_for(lambda: self.handed >= count, 1)


class Controller:
    """A MIDI controller that is plugged in, by a part of its name, with the words of a `Port`. The name is who says what it says."""

    def __init__(self, address: str):
        try:
            import mido
        except ImportError:
            raise ImportError("a MIDI controller is opened by a library that is not here: pip install mido python-rtmidi") from None
        self.mido, self.url = mido, address
        self.answers = mido.open_output(self.named(mido.get_output_names()))

    def named(self, names: list[str]) -> str:
        wanted = self.url.removeprefix("midi:")
        found = [name for name in names if wanted.lower() in name.lower()]
        if not found:
            raise OSError(f"no MIDI controller is called {wanted!r}: there is {', '.join(names) or 'none'}")
        return found[0]

    def open(self, arrive: Callable[[Any], None]) -> Callable[[], None]:
        name = self.named(self.mido.get_input_names())
        return self.mido.open_input(name, callback=lambda said: arrive((bytes(said.bytes()), self.url))).close

    def send(self, raw: bytes, to: str) -> None:
        self.answers.send(self.mido.Message.from_bytes(raw))

    def wait(self, count: int) -> None:
        pass


def port(address: str) -> Port | Controller:
    """`midi:Launchpad` is the controller with that in its name, `midi:` the first there is, and any other a port of this machine."""
    return (Controller if address.startswith("midi:") else Port)(address)


def said_by(read: Callable[[bytes], Iterator[OscMessage]], seen: Callable[[bytes], None] = lambda raw: None) -> Callable:
    """Reads what a `Port` hands over, each message with who said it."""
    def heard(handed: tuple[bytes, str]) -> Iterator[Said]:
        raw, by = handed
        seen(raw)
        for message in read(raw):
            yield Said(message.address, tuple(message.arguments), by)

    return heard

