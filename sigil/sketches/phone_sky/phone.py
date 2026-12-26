"""A phone that is not there: it opens the address phone_sky listens at and presses the buttons of its page by turns.

    python3 phone.py                                    # until it is interrupted, printing the sky it is told
    python3 phone.py --record recording.jsonl           # writes what it would say in six seconds instead

What it says is what the buttons of the page say, read from the page, so a button
that is added there is pressed here. Those that say a Palette are pressed from the
second on, for a sketch opens in the first; all others in between.

Nothing but Python is needed.
"""

import argparse
import json
import re
import time
from collections.abc import Iterator
from itertools import cycle, islice
from pathlib import Path
from threading import Thread
from urllib.request import Request, urlopen

HERE = Path(__file__).parent
PALETTE_FIRST, EVENT_FIRST = 0.6, 2.0       # seconds


def buttons(page: Path) -> list[tuple[str, str]]:
    """The name of each button of a page, and what it says when it is pressed."""
    return [(name.strip(), says) for says, name in
            re.findall(r"<button[^>]*?data-says='([^']*)'[^>]*>([^<]*)", page.read_text(encoding="utf-8"))]


def presses(page: Path, palette_every: float, event_every: float) -> Iterator[tuple[float, dict]]:
    """Every press there will be, and its time."""
    said = [json.loads(says) for _, says in buttons(page)]
    palettes = [each for each in said if each["kind"] == "Palette"]
    events = [each for each in said if each["kind"] != "Palette"]
    due = [(PALETTE_FIRST, palette_every, cycle(palettes[1:] + palettes[:1])), (EVENT_FIRST, event_every, cycle(events))]
    due = [each for each, some in zip(due, (palettes, events)) if some]
    while due:
        due.sort(key=lambda each: each[0])
        at, every, turns = due[0]
        yield round(at, 3), next(turns)
        due[0] = at + every, every, turns


def listen(address: str) -> None:
    """Prints the sky as it is told, once a second."""
    printed = 0.0
    with urlopen(Request(address, headers={"Accept": "text/event-stream"})) as told:
        for line in told:
            if line.startswith(b"data: ") and time.monotonic() - printed > 1:
                printed, sky = time.monotonic(), json.loads(line[6:])
                print(f"told: wind {sky['wind']}, {len(sky['bands'])} bands, first colour {sky['colors'][0]}")


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--page", type=Path, default=HERE / "pages" / "index.html", help="the page whose buttons are pressed")
    parser.add_argument("--record", type=Path, metavar="FILE", help="write what is said to a file, and open no address")
    parser.add_argument("--seconds", type=float, default=6, help="how long a recording is")
    parser.add_argument("--palette-every", type=float, default=2, help="seconds from one palette to the next")
    parser.add_argument("--gust-every", type=float, default=2, help="seconds from one gust to the next")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8848)
    parser.add_argument("--path", default="/sky")
    given = parser.parse_args()
    pressed = presses(given.page, given.palette_every, given.gust_every)

    if given.record:
        lines = [json.dumps({"time": at, "message": said}) for at, said in islice(pressed, 1000) if at < given.seconds]
        given.record.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"{given.record}: {len(lines)} messages")
        return

    address = f"http://{given.host}:{given.port}{given.path.rstrip('/')}/"
    Thread(target=listen, args=(address,), daemon=True).start()
    began = time.monotonic()
    for at, said in pressed:
        time.sleep(max(0.0, began + at - time.monotonic()))
        with urlopen(address, data=json.dumps(said).encode()):
            print(f"{at:6.2f} s  said {said['kind']}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except OSError as error:
        raise SystemExit(f"nobody answers there: {error}")
