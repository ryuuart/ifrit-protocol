"""The console of a perimeter watch: a log that writes itself on a colour terminal of 80 columns and 25 lines.

Everything on the glass is written as such a terminal writes it. A letter is
eleven rows of seven dots out of the character generator, in a cell of ten
dots by twelve scan lines, and each dot is held for one more as the beam
passes, which joins the strokes. Bars and the strip chart are characters too.
A cell has one ink and one paper out of a map of four bits a gun, and three
guns, which do not quite meet toward the corners, draw the result line by line.

Two processes share the line. One reports from the perimeter, a row at a
time, and a row arrives as its severity has it: a trace comes up on every
other scan line and then on the rest, a report and a seal are typed at the rate
of the line, a warning climbs out of the foot of its cells, and a breach lands
in letters of double width, in reverse, and settles. A cipher churns before it
reads. The other process types a command now and then, and is answered in a
burst. Only the lines between the margins scroll, one scan line after another.

The screen is first painted at the rate of the line, from the top. What
it is set out by stays on it: the names over the log stand at the tab stops,
the ruler under it numbers the columns, and the last line tells where the cursor
is and which lines scroll.

EDIT THESE FIRST
  SEVERITIES: how often each kind of row comes, its inks and how it arrives.
  INKS: the colours, each four bits of red, of green and of blue.
  COMMANDS: what is typed at the prompt.
  BAUD, SCROLL: how fast the line is, and how many rows a second the log can climb.
  TABS: the columns at which a row's stamp, channel, payload and cipher begin.
  daemon_console/letters.txt: the character generator, drawn dot by dot.
"""

from collections import Counter, deque
from collections.abc import Callable
from functools import lru_cache
from itertools import cycle
from math import floor, sin
from pathlib import Path
from random import Random
from typing import NamedTuple

import numpy as np

from sigil import Frame, io, motion, sketch, use_frame
from sigil.compositor import shader
from sigil.elements import box

WIDTH, HEIGHT = 900, 680
COLUMNS, LINES = 80, 25
ACROSS, DOWN = 10, 12  # the dots and the scan lines of a cell

TOP, FOOT, WELL = 2, 21, 61  # the log scrolls between these lines, in so many columns
TABS = {"STAMP": 1, "CHAN": 9, "PAYLOAD": 14, "CIPHER": 51}
RAIL = 63

BAUD = 2400
RATE = BAUD / 10  # characters a second: eight bits, a start and a stop
SCROLL = 9
WAITING = 12  # rows that may be under the lower margin at once
RING = 256
BEGUN = 412.0  # what the mission clock says as the sketch begins

INKS = {
    "glass": "#000", "blue": "#018", "slate": "#456", "steel": "#79b", "white": "#dee", "paper": "#acb",
    "cyan": "#4df", "sea": "#245", "green": "#3f8", "mint": "#8eb", "amber": "#fb2", "red": "#f32",
    "rose": "#f76", "wash": "#300", "dusk": "#57a", "moss": "#152",
}
INK = {name: number for number, name in enumerate(INKS)}
LIGHT = np.array([[int(level, 16) * 17 for level in code[1:]] + [255] for code in INKS.values()], np.uint8)

COMMANDS = "trace --lattice --deep", "reseal sector 07", "route gate 4 --drain", "damp flux 0.60", "audit auth ring"


# The character generator.


def generator():
    """Every character by its name, as the dots of its cell: the letters that are drawn, and those that are ruled."""
    cells = {}
    letters = Path(__file__).with_suffix("").joinpath("letters.txt").read_text(encoding="utf-8")
    for band in letters.rstrip().split("\n\n"):
        names, *rows = band.splitlines()
        for index, name in enumerate(names.split()):  # each letter is eight places after the one before
            cell = np.zeros((DOWN, ACROSS), bool)
            cell[1:, 1:8] = [[dot == "#" for dot in row[8 * index:8 * index + 7]] for row in rows]
            cell[:, 1:] |= cell[:, :-1]  # each dot is held for one more
            cells[name] = cell

    line, column = np.indices((DOWN, ACROSS))
    middle, upright = line == 6, (column == 4) | (column == 5)
    cells |= {" ": line < 0, "─": middle, "│": upright, "┬": middle | upright & (line > 6),
              "┴": middle | upright & (line < 6), "├": middle & (column > 4) | upright, "▎": column < 3,
              "█": line >= 0}
    cells |= {f"bar {dots}": (column < dots) & (line > 3) & (line < 9) for dots in range(ACROSS + 1)}
    cells |= {f"scan {height}": line == DOWN - 1 - height for height in range(DOWN)}
    return cells


GENERATOR = generator()


def written(characters, ink, paper="glass"):
    """A run of characters as dots, each the number of its colour."""
    return np.where(np.hstack([GENERATOR[name] for name in characters]), INK[ink], INK[paper]).astype(np.uint8)


def wide(dots, tall=1):
    """The same dots twice as wide, and so many times as tall."""
    return dots.repeat(2, axis=1).repeat(tall, axis=0)


def put(sheet, line, column, dots):
    """Writes dots on a sheet of them from a cell on, up to its edge."""
    room = sheet[line * DOWN:, column * ACROSS:]
    part = dots[:room.shape[0], :room.shape[1]]
    room[:part.shape[0], :part.shape[1]] = part


# How a row arrives: its dots, and how long it has been coming.


def surfaces(dots, age):
    """Every other scan line, then the ones between."""
    shown = np.where(np.arange(DOWN) % 2, age > 0, age > 0.16)
    return dots * shown[:, None]


def types(dots, age):
    """A character at a time, at the rate of the line."""
    return dots * (np.arange(dots.shape[1]) < floor(age * RATE) * ACROSS)


def rises(dots, age):
    """Each character out of the foot of its cell, the one before a little ahead of it."""
    begun = np.arange(dots.shape[1]) // ACROSS * 0.006
    sunk = np.round(DOWN * (1 - motion.smoothstep(0, 0.2, age - begun))).astype(int)
    from_line = np.arange(DOWN)[:, None] - sunk
    return np.take_along_axis(dots, np.maximum(from_line, 0), 0) * (from_line >= 0)


def slams(dots, age):
    """The whole row at once in letters of double width, in reverse, first on white and then on red."""
    if age > 0.5:
        return dots
    letters = wide(dots)[:, :dots.shape[1]]
    lit = (letters != INK["glass"]) & (letters != INK["wash"])
    return np.where(lit, INK["glass"], INK["white" if age < 0.07 else "red"])


class Severity(NamedTuple):
    share: int  # of a hundred rows
    channel: str
    stripe: str  # the ink of the stripe, of the channel and of the payload
    tag: str
    body: str
    arrives: Callable[[np.ndarray, float], np.ndarray]


SEVERITIES = {
    "breach": Severity(8, "WARD", "red", "red", "rose", slams),
    "flux": Severity(14, "FLUX", "amber", "amber", "amber", rises),
    "seal": Severity(10, "SEAL", "green", "green", "mint", types),
    "trace": Severity(30, "LATT", "sea", "slate", "dusk", surfaces),
    "info": Severity(38, "AUTH", "steel", "steel", "paper", types),
}


class Row(NamedTuple):
    severity: str
    begins: float  # when it starts to arrive, by the sketch's clock
    stamp: float
    channel: str
    payload: str
    cipher: str = ""


@lru_cache(maxsize=64)
def lettered(row, cipher):
    """A row as it stands once it is there, with a breach in reverse where its channel is named."""
    severity, breach = SEVERITIES[row.severity], row.severity == "breach"
    paper = "wash" if breach else "glass"
    dots = np.full((DOWN, WELL * ACROSS), INK[paper], np.uint8)
    put(dots, 0, 0, written("▎", severity.stripe, paper))
    put(dots, 0, TABS["STAMP"], written(f"{row.stamp:07.2f}", "slate", paper))
    put(dots, 0, TABS["CHAN"], written(row.channel, *(("glass", "red") if breach else (severity.tag, paper))))
    put(dots, 0, TABS["PAYLOAD"], written(row.payload, severity.body, paper))
    if cipher:
        put(dots, 0, TABS["CIPHER"], written(cipher, "cyan", paper))
    return dots


def arriving(row, time):
    """A row as it is at a time. Its cipher is let through from the left, each letter after a third of a second."""
    age = time - row.begins
    cipher = ""
    for index, letter in enumerate(row.cipher):
        since = age - 0.15 - 0.03 * index
        churning = 0 <= since < 0.34 and letter != "·"
        cipher += Random(f"{row.cipher}{index}{floor(since * 30)}").choice("0123456789abcdef") if churning else \
            letter if since >= 0 else " "
    return SEVERITIES[row.severity].arrives(lettered(row, cipher), age)


# What the terminal is connected to: two processes, each of which tells how long it sleeps.


class Host:
    """The rows, the counts and the command line, and the processes that write them."""

    def __init__(self):
        self.chance = Random(2077)
        self.rows = deque(maxlen=RING)
        self.counts = Counter()
        self.packet = 41210
        self.burst = 0
        self.command = ""
        self.typing = False
        self.time = 0.0
        self.sleeping = [[0.3, self.perimeter()], [2.6, self.operator()]]

    def run(self, time):
        """Wakes whichever process is due, in the order of their times."""
        while (process := min(self.sleeping, key=lambda each: each[0]))[0] <= time:
            self.time = process[0]
            process[0] += next(process[1])

    def write(self, severity, payload, cipher="", channel=None, stamp=None):
        self.counts[severity] += 1
        self.rows.append(Row(severity, self.time, BEGUN + self.time if stamp is None else stamp,
                             channel or SEVERITIES[severity].channel, payload, cipher))

    def report(self, stamp=None):
        pick = self.chance.randrange
        self.packet += pick(97)
        severity = self.chance.choices(list(SEVERITIES), [each.share for each in SEVERITIES.values()])[0]
        cipher = f"{pick(65536):04x}·{pick(65536):04x}"
        payload = {
            "breach": f"BREACH sector {pick(13):02} · rerouting gate {pick(7)}",
            "flux": f"sigil flux {0.4 + pick(90) / 100:.2f} mS over damping floor",
            "seal": f"ward seal reforged · sector {pick(13):02} holding",
            "trace": f"lattice sweep {self.packet:06x} · {64 + pick(900)} pts ok",
            "info": f"daemon[{pick(9)}] bound :6{pick(1000):03} · handshake",
        }[severity]
        self.write(severity, payload, cipher if severity == "info" or severity == "breach" and pick(2) else "",
                   stamp=stamp)

    def perimeter(self):
        """Tells what came before the console was switched on, and then what comes."""
        for past in range(9):
            self.report(stamp=BEGUN - 4.5 + past / 2)
            yield 0.12
        while True:
            self.report()
            self.burst = max(self.burst - 1, 0)
            yield 0.11 if self.burst else self.chance.uniform(0.16, 0.36)

    def operator(self):
        """Types a command, waits a little and runs it."""
        for command in cycle(COMMANDS):
            self.typing = True
            for count in range(len(command)):
                self.command = command[:count + 1]
                yield 0.055
            yield 0.5
            self.write("info", f"$ {command}", channel="EXEC")
            self.command, self.typing = "", False
            self.burst = self.chance.randint(3, 5)
            yield self.chance.uniform(3.2, 5.2)


# The screen.


def meters(time):
    return {"LATT": 0.62 + 0.26 * sin(0.83 * time + 0.4), "GATE": 0.48 + 0.30 * sin(1.31 * time + 2.1),
            "FLUX": 0.55 + 0.34 * sin(0.57 * time + 4.4) * sin(1.9 * time),
            "AUTH": 0.70 + 0.22 * sin(1.07 * time + 1.2)}


def latency(time):
    return 11 + 3 * sin(0.7 * time)


def bar(level, cells):
    """A level as characters, each of them so many of its ten dots."""
    dots = round(level * cells * ACROSS)
    return [f"bar {min(max(dots - ACROSS * cell, 0), ACROSS)}" for cell in range(cells)]


def enclosure(host, time):
    """All that does not scroll: the two bars, the rules, the rail, the ruler and the prompt."""
    sheet = np.zeros((LINES * DOWN, COLUMNS * ACROSS), np.uint8)

    def say(line, column, characters, ink, paper="glass"):
        put(sheet, line, column, written(characters, ink, paper))

    say(0, 0, " " * COLUMNS, "white", "blue")
    say(0, 1, "◆", "cyan", "blue")
    put(sheet, 0, 3, wide(written("WARDNET", "white", "blue")))
    say(0, 19, "PERIMETER WATCH", "steel", "blue")
    say(0, 39, "NODE 07 · flooded-causeway", "steel", "blue")
    say(0, 67, "●", "green" if motion.square(time, 0, 1, period=1.06) else "moss", "blue")
    say(0, 69, f"T+{BEGUN + time:07.2f}", "cyan", "blue")

    say(1, 0, "─" * COLUMNS, "slate")
    for name, column in TABS.items():
        say(1, column, name, "steel")
    for line in range(TOP, FOOT):
        say(line, WELL, "│", "slate")
    for line, corner, words in ((1, "┬", "CHANNELS"), (10, "├", "SEVERITY·SESSION"), (14, "├", "UPLINK"),
                                (17, "├", "WARD INTEGRITY")):
        say(line, WELL, corner + "─" * (COLUMNS - WELL - 1), "slate")
        say(line, RAIL, words, "steel")

    for index, (name, level) in enumerate(meters(time).items()):
        say(TOP + 2 * index, RAIL, f"{name}{level:13.0%}", "paper")
        bed, lit = written(bar(1, COLUMNS - RAIL), "sea"), written(bar(level, COLUMNS - RAIL), "cyan")
        put(sheet, TOP + 2 * index + 1, RAIL, np.where(lit, lit, bed))

    for line, (severity, words) in enumerate({"seal": "SEALS", "flux": "FLUX WARNS", "breach": "BREACHES"}.items(), 11):
        say(line, RAIL, "▎", SEVERITIES[severity].stripe)
        say(line, RAIL + 1, f"{words:<12}{host.counts[severity]:4}", "white")

    # The latency is asked twice a second, and the newest answer stands at the right.
    last = floor(2 * time)
    heard = [latency(asked / 2) for asked in range(max(last - COLUMNS + RAIL + 1, 0), last + 1)]
    say(15, RAIL, f"latency{heard[-1]:7.0f} ms", "paper")
    say(16, COLUMNS - len(heard), [f"scan {round((each - 8) / 6 * (DOWN - 1))}" for each in heard], "green")

    integrity = max(92.0, 99.8 - 0.22 * host.counts["breach"] + 0.04 * host.counts["seal"])
    ink = "white" if integrity >= 96 else "amber"
    put(sheet, 18, RAIL, wide(written(f"{integrity:.1f}%", ink), tall=2))
    breaches = host.counts["breach"]
    say(20, RAIL, f"after {breaches} breach{'' if breaches == 1 else 'es'}", "slate")

    say(FOOT, 0, "─" * WELL + "┴" + "─" * (COLUMNS - WELL - 1), "slate")
    for column in (*TABS.values(), RAIL):
        say(FOOT, column, "T", "cyan")
    for ten in range(0, COLUMNS, 10):
        say(FOOT + 1, ten, "1234567890", *(("glass", "sea") if ten // 10 % 2 else ("sea", "glass")))

    say(23, 0, "wardnet", "slate")
    say(23, 8, "$", "cyan")
    say(23, 10, host.command or " ", "white")
    cursor = 10 + len(host.command)
    if host.typing or motion.square(time, 0, 1, period=1.06, duty=0.585):
        say(23, cursor, "█", "cyan")
    say(24, 0, f" LINE 24 COLUMN {cursor + 1:<3}  LINES {TOP + 1}-{FOOT} SCROLL  {BAUD} BAUD  "
               f"RING {len(host.rows)}/{RING}".ljust(COLUMNS), "steel", "blue")
    events = f"{host.counts.total()} EVENTS "
    say(24, COLUMNS - len(events), events, "cyan", "blue")
    return sheet


def painted(sheet, time):
    """As much of a sheet as the line has brought by a time, a cell with nothing in it taking none."""
    cells = sheet.reshape(LINES, DOWN, COLUMNS, ACROSS)
    brought = cells.any(axis=(1, 3)).cumsum().reshape(LINES, COLUMNS) <= time * RATE
    return (cells * brought[:, None, :, None]).reshape(sheet.shape)


def log(host, climbed, time):
    """The lines between the margins, when so many rows have come up over the lower one."""
    sheet = np.zeros(((FOOT - TOP + WAITING) * DOWN, WELL * ACROSS), np.uint8)
    foot = (FOOT - TOP) * DOWN + floor((host.counts.total() - climbed) * DOWN)
    for row in reversed(host.rows):
        if foot < DOWN:
            break
        sheet[foot - DOWN:foot] = arriving(row, time)
        foot -= DOWN
    return sheet[:(FOOT - TOP) * DOWN]


# The tube.

PLACE = """
const CENTER = vec2<f32>(450.0, 340.0);
const RASTER = vec2<f32>(400.0, 300.0);   // half of what the beam draws
"""

# Three guns draw the lines. A line that is bright is thicker, and a dot takes a moment to come and to go.
BEAM = PLACE + """
fn video(x: f32, line: f32) -> vec3<f32> {
    let size = vec2<i32>(textureDimensions(input0));
    let row = i32(line);
    let dot = i32(floor(x - 0.5));
    if (row < 0 || row >= size.y || dot < -1 || dot >= size.x) { return vec3<f32>(0.0); }
    var here = vec3<f32>(0.0);
    var next = vec3<f32>(0.0);
    if (dot >= 0) { here = textureLoad(input0, vec2<i32>(dot, row), 0).rgb; }
    if (dot + 1 < size.x) { next = textureLoad(input0, vec2<i32>(dot + 1, row), 0).rgb; }
    return mix(here, next, smoothstep(0.1, 0.9, fract(x - 0.5)));
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unbowed = (uv * params.size - CENTER) / RASTER;
    let place = unbowed * (1.0 + vec2<f32>(0.010, 0.016) * unbowed.yx * unbowed.yx);
    let at = (place * 0.5 + 0.5) * vec2<f32>(textureDimensions(input0));
    let astray = 0.42 * place.x * abs(place.x);
    var guns = vec3<f32>(0.0);
    for (var beside = -1.0; beside < 1.5; beside += 1.0) {
        let line = floor(at.y) + beside;
        let level = vec3<f32>(video(at.x + astray, line).r, video(at.x, line).g, video(at.x - astray, line).b);
        let away = (at.y - line - 0.5) / (0.33 + 0.12 * level);
        guns += level * level * exp(-away * away);
    }
    let light = guns.r * vec3<f32>(1.0, 0.045, 0.03) + guns.g * vec3<f32>(0.10, 0.92, 0.16)
              + guns.b * vec3<f32>(0.08, 0.16, 1.0);
    return vec4<f32>(sqrt(clamp(light, vec3<f32>(0.0), vec3<f32>(1.0))), 1.0);
}
"""

# The glass and the hood round it. The room lights both from above, and the hood sends back what the screen sheds on it.
TUBE = PLACE + """
fn outside(at: vec2<f32>) -> f32 {
    let bowed = at - CENTER;
    let past = abs(bowed) - vec2<f32>(418.0, 316.0) + 40.0 + 7.0 * pow(bowed.yx / RASTER.yx, vec2<f32>(2.0));
    return length(max(past, vec2<f32>(0.0))) + min(max(past.x, past.y), 0.0) - 40.0;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.size;
    let out = outside(at);
    let slope = normalize(vec2<f32>(outside(at + vec2<f32>(1.0, 0.0)) - outside(at - vec2<f32>(1.0, 0.0)),
                                    outside(at + vec2<f32>(0.0, 1.0)) - outside(at - vec2<f32>(0.0, 1.0))) + 0.00001);
    let pit = noise(at * 1.7) - 0.5;

    let room = (0.085 + 0.06 * smoothstep(0.75, 0.0, uv.y)) * mix(0.35, 1.0, smoothstep(0.0, -26.0, out));
    var glass = vec3<f32>(0.86, 1.0, 0.95) * room;
    let roll = abs(fract((at.y - frame.time * 90.0) / 820.0) * 820.0 - 64.0);
    let beam = sample(input0, uv).rgb * (0.97 + 0.07 * smoothstep(64.0, 0.0, roll));
    glass += beam + sample(input1, uv).rgb * 0.22 + sample(input2, uv).rgb * 0.30;

    let mirrored = (at - (2.0 * out + 30.0) * slope) / params.size;
    let facing = 0.5 + 0.5 * dot(slope, vec2<f32>(0.0, 1.0));
    var hood = vec3<f32>(0.165, 0.148, 0.128) * mix(0.35, 1.35, facing) * (1.0 + 0.35 * pit);
    hood += sample(input2, mirrored).rgb * vec3<f32>(0.9, 0.85, 0.8) * mix(0.45, 1.2, facing) * exp(-out / 20.0);
    hood *= smoothstep(-1.0, 7.0, out);
    return vec4<f32>(mix(glass, hood, smoothstep(-0.6, 0.6, out)), 1.0);
}
"""


@sketch(size=(WIDTH, HEIGHT), capture_at=10.42, tags=("Interfaces/Game",))
def daemon_console():
    host = Host()
    climbed = 0.0  # how many rows have come up over the bottom margin
    tube = box(width=WIDTH, height=HEIGHT)

    @use_frame
    def show(frame: Frame):
        nonlocal climbed
        host.run(frame.time)
        came = host.counts.total()
        climbed = max(min(climbed + SCROLL * frame.delta, came), came - WAITING)

        screen = painted(enclosure(host, frame.time), frame.time)
        put(screen, TOP, 0, log(host, climbed, frame.time))
        light = LIGHT[screen]
        leaving = light[TOP * DOWN:(TOP + 3) * DOWN, :WELL * ACROSS, :3]  # the oldest rows, which go out by steps
        leaving[:] = leaving * np.repeat((0.35, 0.6, 0.85), DOWN)[:, None, None]

        beam = shader(BEAM, io.image(light), size=(WIDTH, HEIGHT))
        tube.background = shader(TUBE, beam, beam.blurred(2.5), beam.blurred(15), size=(WIDTH, HEIGHT))

    return tube
