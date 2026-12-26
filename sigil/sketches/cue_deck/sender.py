"""Sends cues to one of the doors cue_deck listens at, ten a second, until it is interrupted.

    python3 sender.py                       # as JSON text
    python3 sender.py --wire osc            # as OSC messages, one value each
    python3 sender.py --wire flatbuffer     # as FlatBuffers, by the schema cue.fbs
    python3 sender.py --record              # writes the six seconds of cues.jsonl instead

Nothing but Python is needed.
"""

import argparse
import colorsys
import json
import math
import socket
import struct
import time
from pathlib import Path

SHOW = "NIGHT GARDEN · ACT II"
CHANNELS = ("KEY", "FILL", "RIM", "HAZE", "BASS", "HATS")
MARKERS = {"INTRO": 0.0, "VERSE": 4.0, "DROP": 8.0, "BREAK": 12.0}
TEMPO = 120  # beats a minute
BAR = 16
HUE_TURN = 0.04  # how far round the wheel the colour goes in a second
RATE = 10
HOST = "127.0.0.1"


def cue_at(seconds):
    """The cue at a time, and the same one whenever it is asked for."""
    phases = [seconds * (0.6 + 0.17 * index) + index * 1.3 for index in range(len(CHANNELS))]
    lit = colorsys.hsv_to_rgb((0.08 + seconds * HUE_TURN) % 1, 0.62, 1.0)
    return {
        "show": SHOW,
        "channels": [{"name": name, "level": round(0.5 + 0.42 * math.sin(phase) * math.cos(phase * 0.37), 3)}
                     for name, phase in zip(CHANNELS, phases)],
        "color": {name: round(value, 3) for name, value in zip("rgb", lit)},
        "markers": [{"name": name, "beat": beat} for name, beat in MARKERS.items()],
        "beat": round(seconds * TEMPO / 60 % BAR, 3),
    }


def as_json(cue):
    yield json.dumps(cue).encode()


def as_osc(cue):
    def message(address, *arguments):
        tags = "," + "".join("s" if isinstance(value, str) else "f" for value in arguments)
        return b"".join(struct.pack(">f", value) if isinstance(value, float) else padded(value)
                        for value in (address, tags, *arguments))

    def padded(words):
        written = words.encode() + b"\0"
        return written + b"\0" * (-len(written) % 4)

    yield message("/cue/show", cue["show"])
    for channel in cue["channels"]:
        yield message(f"/cue/level/{channel['name']}", channel["level"])
    for name, value in cue["color"].items():
        yield message(f"/cue/color/{name}", value)
    for marker in cue["markers"]:
        yield message("/cue/marker", marker["name"], marker["beat"])
    yield message("/cue/beat", cue["beat"])


def as_flatbuffer(cue):
    """The cue as one FlatBuffer, written from the front.

    What a table or a list refers to stands after it, and the four bytes
    kept for its distance are filled in once it is written.
    """
    written = bytearray(4)

    def refer(at):
        """Fills in the distance kept at a place, which is to what is written next."""
        written.extend(b"\0" * (-len(written) % 4))
        struct.pack_into("<I", written, at, len(written) - at)

    def table(at, *forms):
        """Writes the head of a table that `at` refers to, and answers where each of its fields stands."""
        sizes = [struct.calcsize(form) for form in forms]
        offsets = [4 + sum(sizes[:index]) for index in range(len(sizes))]
        head = struct.pack(f"<{2 + len(forms)}H", 4 + 2 * len(forms), 4 + sum(sizes), *offsets)
        written.extend(b"\0" * (-(len(written) + len(head)) % 4) + head)
        refer(at)
        start = len(written)
        written.extend(struct.pack("<i", len(head)) + bytes(sum(sizes)))
        return [start + offset for offset in offsets]

    def words(at, said):
        refer(at)
        encoded = said.encode()
        written.extend(struct.pack("<I", len(encoded)) + encoded + b"\0")

    def named(at, entries, value):
        """Writes a list of tables that are each a name and a number."""
        refer(at)
        first = len(written) + 4
        written.extend(struct.pack("<I", len(entries)) + bytes(4 * len(entries)))
        for index, entry in enumerate(entries):
            name, number = table(first + 4 * index, "I", "f")
            struct.pack_into("<f", written, number, entry[value])
            words(name, entry["name"])

    show, channels, color, markers, beat = table(0, "I", "I", "3f", "I", "f")
    struct.pack_into("<3f", written, color, *cue["color"].values())
    struct.pack_into("<f", written, beat, cue["beat"])
    words(show, cue["show"])
    named(channels, cue["channels"], "level")
    named(markers, cue["markers"], "beat")
    yield bytes(written)


WIRES = {"json": (27025, as_json), "osc": (27026, as_osc), "flatbuffer": (27027, as_flatbuffer)}


def send(wire):
    port, datagrams = WIRES[wire]
    print(f"sending {wire} to {HOST}:{port}")
    began = time.monotonic()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
        while True:
            for datagram in datagrams(cue_at(time.monotonic() - began)):
                sender.sendto(datagram, (HOST, port))
            time.sleep(1 / RATE)


def record():
    """Writes each cue of six seconds half a step after a round time, clear of where a frame begins."""
    times = [(index + 0.5) / RATE for index in range(6 * RATE)]
    lines = [json.dumps({"time": at, "cue": cue_at(at)}, ensure_ascii=False) + "\n" for at in times]
    Path(__file__).with_name("cues.jsonl").write_text("".join(lines), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--wire", choices=WIRES, default="json", help="what the cues are written as")
    parser.add_argument("--record", action="store_true", help="write the recording and send nothing")
    chosen = parser.parse_args()
    try:
        record() if chosen.record else send(chosen.wire)
    except KeyboardInterrupt:
        pass
