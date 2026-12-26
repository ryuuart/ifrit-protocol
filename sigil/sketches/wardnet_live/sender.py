"""Plays a show to the console wardnet_live draws, through either of its doors, until it is interrupted.

    python3 sender.py                    # one datagram a message, to udp://127.0.0.1:27030
    python3 sender.py --door ws          # the same show to ws://127.0.0.1:27031/wardnet
    python3 sender.py --record           # writes one pass of it as show.jsonl instead

Whatever the console answers is printed. The WebSocket door needs `websockets`
(pip install websockets); the other door and the recording need nothing but Python.
"""

import argparse
import json
import socket
import time
from contextlib import contextmanager, suppress
from pathlib import Path


def row(tag, body):
    """A row at the foot of the scrollback: TRACE, INFO, WARN or BREACH."""
    return {"kind": "row", "tag": tag, "body": body}


def alert(text, level):
    """The chip, and the line that runs across the head: clear, warn or breach."""
    return {"kind": "alert", "text": text, "level": level}


def meter(load):
    """The load, from 0 to 1."""
    return {"kind": "meter", "load": load}


def card(title, value, note, level="clear"):
    """A card, known by its title: a title sent again is that card again."""
    return {"kind": "card", "title": title, "value": value, "note": note, "level": level}


# EDIT THIS FIRST: the show, the second each message is sent at and the message. The console reads
# no kind called weather, and says so to whoever sends one.
SHOW = [
    (0.3, card("WARDS ANSWERING", "12 / 12", "heartbeat 1.0 s")),
    (0.5, row("TRACE", "handshake node/07 ← relay/02 · 14 ms")),
    (0.6, alert("PERIMETER QUIET", "clear")),
    (0.8, meter(0.34)),
    (1.0, row("INFO", "ward perimeter sweep complete · 0 breaches")),
    (1.4, card("RELAY JITTER", "18 ms", "all relays nominal")),
    (1.6, row("INFO", "cipher rotation scheduled · key 0x3f9a")),
    (1.8, {"kind": "weather", "cloud": 0.4}),
    (2.0, row("WARN", "relay/05 jitter above threshold · 41 ms")),
    (2.1, card("RELAY JITTER", "41 ms", "relay/05 above threshold", "warn")),
    (2.2, alert("JITTER ON RELAY 05", "warn")),
    (2.3, meter(0.62)),
    (2.6, row("INFO", "operator session resumed · console 3")),
    (3.0, row("BREACH", "unsigned packet on channel 9 · quarantined")),
    (3.05, alert("BREACH · CHANNEL 9", "breach")),
    (3.1, meter(0.91)),
    (3.3, card("QUARANTINE", "1 packet", "channel 9 held", "breach")),
    (3.6, row("INFO", "quarantine held · forensic capture armed")),
    (3.9, row("TRACE", "heartbeat · all wards answering")),
    (4.6, meter(0.72)),
    (5.0, row("INFO", "operator acknowledged · console 3")),
    (5.4, alert("ACKNOWLEDGED · CHANNEL 9", "warn")),
    (5.8, meter(0.48)),
]
PASS = 7.0  # seconds from the start of one pass to the start of the next


@contextmanager
def over_udp(host):
    """Sends datagrams, and hears the answers on the same socket."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as line:
        line.setblocking(False)
        # Nothing to hear is an error of a socket, as is nobody listening there yet.
        yield lambda words: line.sendto(words.encode(), (host, 27030)), lambda: line.recv(65536).decode()


@contextmanager
def over_websocket(uri):
    from websockets.sync.client import connect

    with connect(uri) as line:
        yield line.send, lambda: line.recv(timeout=0)


def heard(answer):
    """The answers that have come, one after another."""
    with suppress(OSError):  # a TimeoutError is one
        while True:
            yield answer()


def play(send, answer):
    begun = time.monotonic()
    while True:
        for at, message in SHOW:
            time.sleep(max(0, begun + at - time.monotonic()))
            for words in heard(answer):
                print("answered", words)
            send(json.dumps(message, ensure_ascii=False))
        begun += PASS


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--door", choices=("udp", "ws"), default="udp")
    parser.add_argument("--host", default="127.0.0.1", help="where the datagrams go")
    parser.add_argument("--uri", default="ws://127.0.0.1:27031/wardnet", help="the WebSocket server to call")
    parser.add_argument("--record", action="store_true", help="write show.jsonl and send nothing")
    chosen = parser.parse_args()
    if chosen.record:
        lines = [json.dumps({"time": at, "message": message}, ensure_ascii=False) + "\n" for at, message in SHOW]
        Path(__file__).with_name("show.jsonl").write_text("".join(lines), encoding="utf-8")
        return
    with suppress(KeyboardInterrupt), over_udp(chosen.host) if chosen.door == "udp" else over_websocket(chosen.uri) as line:
        play(*line)


if __name__ == "__main__":
    main()
