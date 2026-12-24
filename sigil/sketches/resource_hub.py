"""One hub asked for what files hold, before and after they change, and for a picture under each network policy.

A folder is read three ways: as text, as points by a reader of this
sketch's own, and as an image. Its files are then written anew. What was
read stays with whoever holds it, and once poll() has let go of what
changed, asking again reads the files as they now stand.

Under that, one picture is put where a hub keeps what it fetched, and four
hubs, a fresh one each, are asked for it or for one that was never kept.
The host's name is reserved and cannot resolve, so the one hub that does
try the network is refused and falls back on the kept file. Nothing moves.

The hub is this sketch's own, a few lines over pathlib and urllib, and
every file it reads is written here.

EDIT THESE FIRST
  FIRST, SECOND — what the three files hold, before and after.
  MOUNT — how an address in the folder begins.
  SEEDED, MISSING — the two addresses the policies are asked for.
"""

import tempfile
from contextlib import suppress
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

import sigil
from sigil import Graphics, io, kit, sketch
from sigil.elements import box, canvas, image, rule, text

FIGURE, SKY = kit.PALETTE.figure, (0.46, 0.74, 0.94)
FIRST = "the first state on disk", "10 20\n40 64\n86 30\n120 78\n150 44\n", (3, FIGURE)
SECOND = "the second, after the write", "16 70\n52 26\n96 62\n128 22\n158 68\n", (6, SKY)

MOUNT = "res://"
SEEDED, MISSING = "https://sigil.invalid/plate.png", "https://sigil.invalid/absent.png"

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="SF Pro Text, system-ui"),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4),
    rule(".content", gap=30),
    rule(".comparison", gap=15),
    rule(".well", align_items="center", justify_content="center"),
    rule(".states", gap=14),
    rule(".way", gap=8, padding=(14, 0)),
    rule(".words", width=290, font_size=18),
    rule(".readout", font_size=11, letter_spacing=0.5, color=FIGURE),
    rule(".nothing", width=150, height=100, padding=10, background=(0.18, 0.10, 0.12)),
]


class Hub:
    """What files hold, each read once by the reader it was asked for with, and kept until the file changes.

    An address is in the mounted folder or on the network. What is fetched
    is kept as a file, and the policy says when to fetch: "cache first"
    where there is no such file, "refresh" always, "offline" never.
    """

    def __init__(self, folder, policy="cache first"):
        self.folder, self.policy = folder, policy
        self.held = {}

    def load(self, address, read):
        """What the reader makes of the file at an address, or None where there is no file."""
        if (address, read) not in self.held:
            file = self.file(address)
            seen = stamp(file)
            self.held[address, read] = file, seen, read(file) if seen else None
        return self.held[address, read][-1]

    def poll(self):
        """Let go of what was read from files that have changed since, and say whether there were any."""
        changed = [asked for asked, (file, seen, _) in self.held.items() if stamp(file) != seen]
        for asked in changed:
            del self.held[asked]
        return bool(changed)

    def file(self, address):
        """Where the file of an address is, fetched first if the policy says so and the network answers."""
        if address.startswith(MOUNT):
            return self.folder / address.removeprefix(MOUNT)
        kept = self.folder / quote(address, safe="")
        if self.policy == "refresh" or (self.policy == "cache first" and not kept.exists()):
            with suppress(OSError):
                kept.write_bytes(urlopen(address, timeout=2).read())
        return kept


def stamp(file):
    """When a file was last written and how large it is, or None where there is no file."""
    with suppress(FileNotFoundError):
        state = file.stat()
        return state.st_mtime_ns, state.st_size


def read_points(file):
    """A point from each line of two numbers."""
    return [tuple(map(float, line.split())) for line in file.read_text().splitlines()]


# What the files hold.


def picture(width, height, background, color, draw):
    graphics = Graphics(width, height)
    graphics.clear(background)
    graphics.no_stroke()
    graphics.fill(color)
    draw(graphics)
    return sigil.render_cpu(graphics.finish(), width, height).to_png()


def chart(bars, color):
    """Bars that rise by one step each, so that the two states of the file are told apart at a glance."""
    def draw(graphics):
        for index in range(bars):
            graphics.rect(8 + 14 * index, 63 - 7 * index, 10, 9 + 7 * index)
    return picture(120, 80, (0.10, 0.11, 0.13), color, draw)


def plate():
    """Five discs, high and low by turns."""
    def draw(graphics):
        for index in range(5):
            graphics.circle(24 + 26 * index, 68 if index % 2 else 32, 11)
    return picture(150, 100, (0.11, 0.13, 0.17), FIGURE, draw)


def write(folder, words, points, bars):
    (folder / "notes.txt").write_text(words)
    (folder / "cloud.pts").write_text(points)
    (folder / "chart.png").write_bytes(chart(*bars))


def read(hub):
    """The three files, each by its own reader."""
    return (hub.load(MOUNT + "notes.txt", Path.read_text), hub.load(MOUNT + "cloud.pts", read_points),
            hub.load(MOUNT + "chart.png", io.image))


# What is shown.


def way(height, label, name, call):
    return box(text(label, classes="label"), text(name, classes="readout"), text(call, classes="caption"),
               classes="way", height=height)


def state(words, points, bars):
    """What was read from the three files, one under another."""
    def dots(graphics):
        graphics.no_stroke()
        graphics.fill(FIGURE)
        for x, y in points:
            graphics.circle(x, y, 4)

    return box(
        kit.well(text(words, classes="words"), height=80),
        kit.well(canvas(dots, width=180, height=100), height=110),
        kit.well(image(bars, width=150, height=100), height=110),
        classes="states",
    )


def answer(folder, policy, address, note):
    """What a fresh hub gives for a picture on the network."""
    found = Hub(folder, policy).load(address, io.image)
    shown = image(found) if found else box(text("NO IMAGE", classes="label"), classes="nothing")
    served = f"{found.width} × {found.height} served" if found else "None returned"
    return kit.figure(kit.well(shown, height=130), label=policy.capitalize(),
                      code="seeded" if address == SEEDED else "missing", caption=f"{note} · {served}")


@sketch(size=(1100, 930), tags=("Runtime/Resources",))
class ResourceHub:
    def setup(self):
        with tempfile.TemporaryDirectory() as folder:
            return self.sheet(Path(folder))

    def sheet(self, folder):
        hub = Hub(folder)
        write(folder, *FIRST)
        held = read(hub)
        write(folder, *SECOND)
        moved = hub.poll()
        asked = read(hub)

        Hub(folder, "offline").file(SEEDED).write_bytes(plate())
        return kit.stage(
            kit.section("RELOAD AFTER POLL", kit.comparison(
                kit.figure(box(
                    way(80, "TEXT", "notes.txt", "hub.load(address, Path.read_text)"),
                    way(110, "A READER OF THE SKETCH'S OWN", "cloud.pts",
                        "def read_points(file)\nhub.load(address, read_points)"),
                    way(110, "IMAGE", "chart.png", "hub.load(address, io.image)"),
                    classes="states",
                ), label="RESOURCE", code="three ways to read a file"),
                kit.figure(state(*held), label="HELD BEFORE THE WRITE", code="first load"),
                kit.figure(state(*asked), label="REQUESTED AFTER POLL", code=f"poll() = {moved}"),
            ), note=f"{MOUNT} → a mounted folder; the files are rewritten and poll() lets go of what was read"),
            kit.section("NETWORK POLICY", kit.comparison(
                answer(folder, "cache first", SEEDED, "the cached file, without fetching"),
                answer(folder, "offline", SEEDED, "only the cache; the file is there"),
                answer(folder, "offline", MISSING, "only the cache; no fallback"),
                answer(folder, "refresh", SEEDED, "the network fails, then the cache"),
            ), note="one seeded entry and one missing, each asked once of a fresh hub on a host that cannot resolve"),
            title="One hub, asked for resources",
            subtitle="Files that change under a mounted folder, then an image under each network policy",
            footer="The hub keeps what it read by address and reader. Asking again after poll() gives the new value; "
                   "whoever holds the old one keeps it.",
            ruled=True, stylesheet=STYLESHEET,
        )
