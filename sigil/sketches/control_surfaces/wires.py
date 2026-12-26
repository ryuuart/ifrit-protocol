"""What the bytes of three wires mean, both ways: messages read from them, and answers written for them.

Open Sound Control is read by `sigil.feed.osc`. A MIDI message and an Art-Net
packet are read here as that reads its own, as an address and its arguments,
so that whoever hears them need not know which wire they came by:

    /note/38       (120,)           a pad struck; (0,) as it comes up
    /control/74    (63,)            a knob that stands somewhere new
    /universe/0    (115, 255, ...)  every dimmer of a universe

An answer is a packet, and `send` puts it on a wire: to the `udp://` address a
message came from or any other, or to the MIDI controller whose name it holds.
"""

import socket
from collections.abc import Callable, Iterator
from functools import cache
from struct import pack, unpack_from
from urllib.parse import urlsplit

from sigil.feed import OscMessage

#: The greatest number each kind of address carries, where the wire settles that.
FULL = {"note": 127, "control": 127, "universe": 255}

NOTE_OFF, NOTE_ON, CONTROL = 0x80, 0x90, 0xB0
ART_NET, DIMMERS, VERSION = b"Art-Net\0", 0x5000, 14


def midi(raw: bytes) -> Iterator[OscMessage]:
    """One MIDI message, whichever channel it is on. Struck with no force is how many controllers say that a pad came up."""
    status, *data = raw
    match status & 0xF0, data:
        case 0x90, [note, force]:
            yield OscMessage(f"/note/{note}", (force,))
        case 0x80, [note, _]:
            yield OscMessage(f"/note/{note}", (0,))
        case 0xB0, [number, value]:
            yield OscMessage(f"/control/{number}", (value,))
        case _:
            yield OscMessage(f"/status/{status:02x}", tuple(data))


def artnet(raw: bytes) -> Iterator[OscMessage]:
    """The dimmers of one Art-Net packet, all of its universe at once."""
    if not raw.startswith(ART_NET):
        raise ValueError("this is no Art-Net packet")
    code, = unpack_from("<H", raw, 8)
    if code == DIMMERS:
        universe, count = unpack_from("<H", raw, 14)[0], unpack_from(">H", raw, 16)[0]
        if len(raw) < 18 + count:
            raise ValueError("an Art-Net packet ends before the last of its dimmers")
        yield OscMessage(f"/universe/{universe}", tuple(raw[18:18 + count]))


def osc_packet(address: str, *numbers: float) -> bytes:
    def padded(words: str) -> bytes:
        return words.encode() + b"\0" * (4 - len(words) % 4)

    return padded(address) + padded("," + "f" * len(numbers)) + pack(f">{len(numbers)}f", *numbers)


def note_packet(note: int, force: int) -> bytes:
    return bytes((NOTE_ON if force else NOTE_OFF, note, force))


def artnet_packet(universe: int, sequence: int, levels: list[int]) -> bytes:
    """Dimmers go out in pairs, so an odd number of them has one more behind it."""
    levels = [*levels, *[0] * (len(levels) % 2)]
    return (ART_NET + pack("<H", DIMMERS) + pack(">H", VERSION) + pack("<BBH", sequence, 0, universe)
            + pack(">H", len(levels)) + bytes(levels))


def port(address: str) -> str | Callable:
    """What a `Feed` is given for an address: for `midi:Launchpad`, what opens the controller with that in its name.

    `midi:` alone is the first that is plugged in.
    """
    if not address.startswith("midi:"):
        return address

    def listen(arrive: Callable[[bytes], None]) -> Callable[[], None]:
        ports = mido()
        opened = ports.open_input(named(ports.get_input_names(), address), callback=lambda said: arrive(bytes(said.bytes())))
        return opened.close

    listen.__name__ = listen.__qualname__ = address     # what its messages say they came from
    return listen


def send(raw: bytes, to: str) -> None:
    if to.startswith("midi:"):
        controller(to).send(mido().Message.from_bytes(raw))
    else:
        line().sendto(raw, host_and_port(to))


def host_and_port(address: str) -> tuple[str, int]:
    """Where to send for an address, which is on this machine where it names no other."""
    where = urlsplit(address)
    return where.hostname or "127.0.0.1", where.port


@cache
def line() -> socket.socket:
    return socket.socket(socket.AF_INET, socket.SOCK_DGRAM)


@cache
def controller(address: str):
    ports = mido()
    return ports.open_output(named(ports.get_output_names(), address))


def named(names: list[str], address: str) -> str:
    wanted = address.removeprefix("midi:")
    found = [name for name in names if wanted.lower() in name.lower()]
    if not found:
        raise OSError(f"no MIDI controller is called {wanted!r}: there is {', '.join(names) or 'none'}")
    return found[0]


def mido():
    try:
        import mido
    except ImportError:
        raise ImportError("a MIDI controller is opened by a library that is not here: pip install mido python-rtmidi") from None
    return mido
