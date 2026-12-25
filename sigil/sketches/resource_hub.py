"""What a hub keeps of its files, before and after they change, and of a picture on the network, under three policies.

A folder is read three ways: as text, as points by a reader of this
sketch's own, and as an image. Its files are then written anew. Asked
again, the hub gives what it holds and opens no file; once poll() has let
go of what changed, it reads the files as they now stand. What was read
stays with whoever holds it. Beside the answers stand what poll() compares
and how much is held at each step.

Under that, one picture is put where a hub keeps what it fetched, and six
hubs, a fresh one each, are asked for it or for one that was never kept.
Each answer stands at the end of the way it came, by the network or not.
The host's name is reserved and cannot resolve, so a hub that does try the
network is refused and falls back on the kept file. Nothing moves.

The hub is this sketch's own, a few lines over pathlib and urllib which
stand at the foot as they are written, and every file it reads is written
here.

EDIT THESE FIRST
  FIRST, SECOND — what the three files hold, before and after.
  MOUNT — how an address in the folder begins.
  SEEDED, MISSING — the two addresses the policies are asked for.
  Hub — what is held and when it is let go of. Its words at the foot change with it.
"""

import tempfile
from inspect import getsource
from pathlib import Path
from textwrap import dedent
from urllib.parse import quote
from urllib.request import urlopen

import sigil
from sigil import Graphics, io, kit, sketch
from sigil.elements import box, canvas, image, rule, text

INK, RED, GREY, FAINT, PAPER = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "ash", "sky", "background"))
FIRST = "the first state on disk", "10 20\n40 64\n86 30\n120 78\n150 44\n", (3, INK)
SECOND = "the second, after the write", "16 70\n52 26\n96 62\n128 22\n158 68\n", (6, RED)

MOUNT = "res://"
SEEDED, MISSING = "https://sigil.invalid/plate.png", "https://sigil.invalid/absent.png"
POLICIES = {"cache first": "Fetched where no file is kept.", "offline": "Never fetched.", "refresh": "Always fetched."}

STYLESHEET = [
    kit.STYLESHEET,
    rule(".answers", display="grid", grid_template_columns="170px repeat(3, minmax(0px, 1fr))", column_gap=20, row_gap=14),
    rule(".way", gap=5),
    rule(".words", width=146, font_size=22, font_weight=500, line_height=1.15, letter_spacing=-0.5),
    rule(".route", flex_direction="row", justify_content="space-between", height=120, padding=10, gap=0),
    rule(".nothing", width=150, height=100, border=(1, "solid", FAINT), align_items="center", justify_content="center",
         font_family=kit.MONO, font_size=14),
    rule(".listing", font_size=11, line_height=1.45),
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
        self.tried = {}  # the addresses the network was asked for, and whether it answered

    def load(self, address, read):
        """What the reader makes of the file at an address, or None where there is no file."""
        if (address, read) not in self.held:
            file = self.file(address)
            seen = stamp(file)
            answer = read(file) if seen else None
            self.held[address, read] = file, seen, answer
        return self.held[address, read][-1]

    def changed(self):
        """What was read from files that have changed since."""
        return [asked for asked, (file, seen, _)
                in self.held.items()
                if stamp(file) != seen]

    def poll(self):
        """Let go of what has changed, and say whether there was any."""
        changed = self.changed()
        for asked in changed:
            del self.held[asked]
        return bool(changed)

    def file(self, address):
        """Where the file of an address is, fetched first if the policy says so and the network answers."""
        if address.startswith(MOUNT):
            return self.folder / address[len(MOUNT):]
        kept = self.folder / quote(address, safe="")
        wanted = {"cache first": not kept.exists(),
                  "offline": False, "refresh": True}
        if wanted[self.policy]:
            self.tried[address] = fetch(address, kept)
        return kept


def stamp(file):
    """When a file was last written and how large it is, or None where there is no file."""
    try:
        state = file.stat()
    except FileNotFoundError:
        return None
    return state.st_mtime_ns, state.st_size


def fetch(address, file):
    """Keep what the network has at an address as a file, and say whether it answered."""
    try:
        fetched = urlopen(address, timeout=2).read()
    except OSError:
        return False
    file.write_bytes(fetched)
    return True


def read_points(file):
    """A point from each line of two numbers."""
    return [tuple(map(float, line.split())) for line in file.read_text().splitlines()]


READERS = {
    "notes.txt": (Path.read_text, "Path.read_text", "As text.", lambda words: f"{len(words)} characters"),
    "cloud.pts": (read_points, "read_points", "As points, by a reader of this sketch's own.", lambda points: f"{len(points)} points"),
    "chart.png": (io.image, "io.image", "As an image.", lambda picture: f"{picture.width} × {picture.height}"),
}


# What the files hold.


def picture(width, height, draw):
    graphics = Graphics(width, height)
    graphics.clear(PAPER)
    graphics.no_stroke()
    draw(graphics)
    return sigil.render_cpu(graphics.finish(), width, height).to_png()


def chart(bars, color):
    """Bars that rise by one step each, so that the two states of the file are told apart at a glance."""
    def draw(graphics):
        graphics.fill(color)
        for index in range(bars):
            graphics.rect(10 + 17 * index, 78 - 9 * index, 13, 11 + 9 * index)
    return picture(150, 100, draw)


def plate():
    """Five discs, high and low by turns."""
    def draw(graphics):
        graphics.fill(INK)
        for index in range(5):
            graphics.circle(24 + 26 * index, 68 if index % 2 else 32, 11)
    return picture(150, 100, draw)


def write(folder, words, points, bars):
    """Write the three files, and say what each is stamped with."""
    (folder / "notes.txt").write_text(words)
    (folder / "cloud.pts").write_text(points)
    (folder / "chart.png").write_bytes(chart(*bars))
    return [stamp(folder / name) for name in READERS]


def read(hub):
    """The three files, each by its own reader."""
    return [hub.load(MOUNT + name, reader) for name, (reader, *_) in READERS.items()]


# What is shown.


def shown(answers, color=INK):
    """What was read from the three files, each in a field."""
    words, points, bars = answers

    def dots(graphics):
        graphics.no_stroke()
        graphics.fill(color)
        graphics.translate(10, 3)
        graphics.scale(0.9)
        for x, y in points:
            graphics.circle(x, y, 5.5)

    return [kit.well(each, height=120) for each in (
        text(words, classes="words", color=color), canvas(dots, width=170, height=100), image(bars))]


def reload(folder):
    """The three files asked for, asked for again once they are written anew, and again after poll()."""
    hub, steps = Hub(folder), []

    def step(name, answers=(), known=()):
        """Note how much is held and how much of that has changed, and count the answers that are not those known already."""
        opened = sum(not any(answer is each for each in known) for answer in answers)
        steps.append((name, len(hub.held), len(hub.changed()), opened))
        return answers

    before = write(folder, *FIRST)
    held = step(kit.tag(1, "all three are asked for"), read(hub))
    after = write(folder, *SECOND)
    step("they are written anew")
    again = step(kit.tag(2, "asked for again"), read(hub), held)
    moved = hub.poll()
    step("poll()")
    asked = step(kit.tag(3, "asked for once more"), read(hub), again)

    held_then, let_go = steps[2][1], steps[2][1] - steps[3][1]
    stamps = [(name, *("new" if new != old else "the same" for old, new in zip(first, second)))
              for name, first, second in zip(READERS, before, after)]
    names = [box(text(name, classes="heading"), text(code, classes="code"), text(said, classes="caption"),
                 text(f"{much(first)} → {much(second)}", classes="caption", margin_top="auto"), classes="way")
             for (name, (_, code, said, much)), first, second in zip(READERS.items(), held, asked)]
    fields = zip(names, shown(held), shown(again), shown(asked, RED))
    return kit.columns(
        kit.section(
            "Three files, asked for three times",
            box(
                box(),
                (kit.tag(index, text(label, classes="label"))
                 for index, label in enumerate(("Asked for", "Asked again", "Asked after poll()"), 1)),
                box(),
                # The three fields are 550 across, and what happens between two of them is marked at the middle of the gap.
                kit.timeline([(180 / 550, "the files are written anew"), (370 / 550, f"poll() = {moved}")], at=370 / 550,
                             grid_column="span 3"),
                fields, classes="answers"),
            note=f"In red, what the second writing holds. {MOUNT} is the folder.", code="hub.load(address, read)"),
        kit.section(
            "What poll() lets go of",
            kit.numeral(let_go, caption=f"of the {held_then} answers held, one for each file that was written anew",
                        aside=kit.table(stamps, heads=("What poll() compares", "written", "size"))),
            kit.table([(name, f"{first:,} B", f"{second:,} B") for name, (_, first), (_, second) in zip(READERS, before, after)],
                      heads=("How large each file is", "as read", "now")),
            kit.table(steps, heads=("Step by step", "held", "changed", "opened"), marked=3),
            code="hub.poll()", gap=13),
        spans=(8, 4))


def route(tried, there):
    """The way to an answer: by the network where it was tried, which strikes it out, then to the kept file."""
    def draw(graphics):
        start, middle, high, low = 5, 48, 20, 66
        graphics.text_style(kit.SANS, 11)

        def said(words, x, y, color=GREY):
            graphics.no_stroke()
            graphics.fill(color)
            graphics.text(words, x, y)

        def line(color, *points):
            graphics.no_fill()
            graphics.stroke(color)
            graphics.stroke_width(2)
            for (x, y), (to_x, to_y) in zip(points, points[1:]):
                graphics.line(x, y, to_x, to_y)

        asked = tried is not None
        if asked:
            line(RED, (start, low), (start, high), (middle, high))
            line(INK, (middle, high), (middle, low))
        else:
            line(INK, (start, low), (middle, low))
        if there:
            line(INK, (middle, low), (graphics.width, low))
        else:
            graphics.stroke_dasharray([4, 4])
            line(FAINT, (middle, low), (graphics.width, low))
            graphics.stroke_dasharray([])
        graphics.stroke(RED if asked else FAINT)
        graphics.fill(RED if tried else kit.PALETTE.cell)
        graphics.circle(middle, high, 8)
        if tried is False:
            line(RED, (middle - 5, high - 5), (middle + 5, high + 5))
            line(RED, (middle - 5, high + 5), (middle + 5, high - 5))
        graphics.stroke(INK if there else FAINT)
        graphics.fill(INK if there else kit.PALETTE.cell)
        graphics.rect(middle - 7, low - 7, 14, 14)
        graphics.no_stroke()
        graphics.fill(INK)
        graphics.circle(start, low, 5)
        said("network", middle + 14, high - 2, RED if asked else GREY)
        said("not asked" if not asked else "answers" if tried else "refuses", middle + 14, high + 11, RED if asked else GREY)
        graphics.text_align("center")
        said("kept file" if there else "no file", middle, low + 24, INK if there else GREY)

    return canvas(draw, flex_grow=1, align_self="stretch")


def answer(folder, policy, address):
    """What a fresh hub gives for a picture on the network, at the end of the way it came."""
    hub = Hub(folder, policy)
    found = hub.load(address, io.image)
    tried = hub.tried.get(address)
    way = {None: "without fetching", False: "after the network refused", True: "from the network"}[tried]
    return kit.figure(
        kit.well(route(tried, found is not None), image(found) if found else box("None", classes="nothing"), classes="route"),
        caption=f"{f'{found.width} × {found.height} served' if found else 'None returned'}, {way}")


def network(folder):
    """One picture that is kept and one that is not, asked for under each policy."""
    kept = Hub(folder, "offline").file(SEEDED)
    kept.write_bytes(plate())
    return kit.section(
        "A picture on the network",
        box(
            box(),
            (kit.figure(label=policy.capitalize(), caption=said) for policy, said in POLICIES.items()),
            box(text("plate.png", classes="heading"), text("Kept beforehand, as a file named for its address:", classes="caption"),
                text(kept.name.replace("%2F%2F", "%2F%2F\n"), classes="code"), classes="way"),
            (answer(folder, policy, SEEDED) for policy in POLICIES),
            box(text("absent.png", classes="heading"),
                text("Never kept, so there is no file to fall back on.", classes="caption"), classes="way"),
            (answer(folder, policy, MISSING) for policy in POLICIES),
            classes="answers"),
        note="Each is asked for once, of a fresh hub, on a host whose name cannot resolve. In red, where the network is tried.",
        code="Hub(folder, policy)")


def written(*methods, marked, caption):
    """Methods of the hub as they stand in this file, each without the line that says what it is for."""
    lines = [dedent(getsource(method)).splitlines() for method in methods]
    return kit.figure([kit.listing(first, *rest, marked=marked) for first, _, *rest in lines],
                      label=" and ".join(method.__name__ for method in methods), caption=caption)


@sketch(size=(1200, 1356), tags=("Runtime/Resources",))
class ResourceHub:
    def setup(self):
        with tempfile.TemporaryDirectory() as folder:
            return self.sheet(Path(folder))

    def sheet(self, folder):
        return kit.stage(
            reload(folder),
            network(folder),
            kit.section("The hub itself", kit.comparison(
                written(Hub.load, marked="not in self.held", caption="A file is opened the first time it is asked for by a reader."),
                written(Hub.poll, Hub.changed, marked=("del", "stamp(file) != seen"),
                        caption="What is let go of is read anew when it is next asked for."),
                written(Hub.file, marked="wanted[self.policy]", caption="What is on the network is fetched first where the policy wants it."),
            ), note="In red, what decides.", code="class Hub"),
            title="What a hub keeps",
            subtitle="Files are read once and held until they change. "
                     "A picture on the network is kept as a file, and fetched as a policy says.",
            footer="An answer is held by its address and its reader. Whoever holds the old one keeps it after poll().",
            stylesheet=STYLESHEET,
        )
