"""A CDE desktop of 1995, 1152 by 900: eight colours make a palette, and every bevel is worked out of them.

A palette is eight backgrounds. For each of them Motif works out four
colours more, the foreground, the light and the dark edge and the colour of
what is chosen, by how bright the background is, in whole numbers of sixteen
bits. A window names one of the eight sets, and all that is in it, down to
the shadow of a folder, is drawn in the five colours of that set. The screen
is one pixel to the unit: icons are masks, bevels are edges a pixel wide,
letters have hard edges, and what looks like a grey is a dither of two colours.

A pointer goes round the desktop. Every three seconds it presses the next
palette and every window is another in the same frame, for a screen of indexed
colours knows no fade. Between them it takes a folder, and opens and shuts the
drawer over Help. A click of your own does the same. One panel only moves
smoothly: it carries a grey from black to white through the rule, over a strip
of all that the rule answers for the 256 greys, a row to a colour, with four
colours read off a real screen beside it to check it by.

EDIT THESE FIRST
  PALETTES: a name, and the backgrounds of the eight sets.
  FACTORS: by how many hundredths each colour is darkened or lightened, on a dark, a middling and a light ground.
  ERRANDS: what the pointer presses, and when.
  cde_motif/content.json: every word on the screen. cde_motif/icons.json: every icon, a character to the pixel.
"""

import functools
import json
from collections import deque
from math import cos, sin, tau
from pathlib import Path
from typing import NamedTuple

import numpy as np

from sigil import Frame, Graphics, Path as Outline, io, motion, sketch, use_frame, use_time
from sigil.elements import Shadow, box, canvas, image, row, rule, span, text, var
from sigil.signals import computed, signal, when

PALETTES = {
    "Default": "ed00a8007000 9900991b99fe 89559808aa00 68006f008200 "
               "c600b2d2a87e 49009200a700 b70087008d00 938eab73bf00",
    "Crimson": "b2004d007a00 ae00b200c300 71008b00a500 ff00f700e900 "
               "68cea600a0e6 8d40ad03c700 d30097009800 978893a3b500",
    "Black": " ".join(8 * ["000000000000"]),
    "Summer": "ff0056006415 ff00d6009000 82009f2aff00 ff00ff00ff00 "
               "8600eac4e700 b800c891ff00 6400c100ff00 bcf0c575db00",
}
FULL = 65535
DARK, BLACK_ON, LIGHT = (share * (FULL // 100) for share in (20, 70, 93))     # the brightnesses it turns at
# Of what is chosen, of the bottom edge and of the top one. Between the two brightnesses they go from "low" to "high".
FACTORS = dict(dark=(15, 30, 50), low=(15, 60, 50), high=(15, 40, 60), light=(15, 40, 20))

ROUND = 12
ERRANDS = [(0, "Default"), (1, "drawer"), (3, "Crimson"), (4.4, "etc"), (6, "Black"), (7.5, "mail"), (9, "Summer"),
           (10.5, "drawer")]
DRAWER = 168, 134                              # how wide and how tall what slides out over Help is

DATA = Path(__file__).with_suffix("")
WORDS = json.loads((DATA / "content.json").read_text(encoding="utf-8"))
ICONS = {name: np.array([[*line] for line in rows])
         for name, rows in json.loads((DATA / "icons.json").read_text(encoding="utf-8")).items()}
FILES, STYLE = WORDS["files"], WORDS["style"]

NAMES = "background", "topShadow", "bottomShadow", "select", "foreground"
#: What a character of an icon stands for: a colour of the set it is seen in, one of eight greys, one of eight colours.
INKS = {letter: var(name) for letter, name in zip("BTSLF", NAMES)} | dict(zip(
    "12345678kwrguycm",
    ("#dedede #bdbdbd #9c9c9c #7b7b7b #5a5a5a #424242 #393939 #212121 "
     "#000000 #ffffff #ff0000 #00ff00 #0000ff #ffff00 #00ffff #ff00ff").split()))


class Derived(NamedTuple):
    """The five colours of a set, and how they were come by."""

    colors: tuple[str, ...]
    brightness: int
    branch: str
    factors: tuple[int, ...]


@functools.lru_cache(maxsize=512)
def derive(ground: str) -> Derived:
    """Motif's own arithmetic on twelve hexadecimal digits. Every division is cut toward zero, as in C."""
    channels = [int(ground[at:at + 4], 16) for at in (0, 4, 8)]
    luminosity = int(0.30 * channels[0] + 0.59 * channels[1] + 0.11 * channels[2])
    brightness = (75 * (sum(channels) // 3) + 25 * luminosity) // 100

    def darken(factor):
        return [value - value * factor // 100 for value in channels]

    def lighten(factor):
        return [value + factor * (FULL - value) // 100 for value in channels]

    if brightness < DARK:                      # all three lighter than the ground, the bottom one too
        branch, factors, turns = "DARK", FACTORS["dark"], (lighten, lighten, lighten)
    elif brightness > LIGHT:                   # all three darker, the top one too
        branch, factors, turns = "LITE", FACTORS["light"], (darken, darken, darken)
    else:
        branch, turns = "MEDIUM", (darken, darken, lighten)
        factors = tuple(low + int(brightness * (high - low) / FULL)
                        for low, high in zip(FACTORS["low"], FACTORS["high"]))
    select, bottom, top = (turn(factor) for turn, factor in zip(turns, factors))
    foreground = [0 if brightness > BLACK_ON else FULL] * 3
    # A screen of eight bits shows the upper byte of each.
    colors = tuple("#" + bytes(value >> 8 for value in color).hex().upper()
                   for color in (channels, top, bottom, select, foreground))
    return Derived(colors, brightness, branch, factors)


def grey(level: int) -> Derived:
    return derive(f"{level:02x}00" * 3)


def bevel(lit, shaded, *depths):
    """Two edges for each depth, along the top and left and along the bottom and right, stepped where they meet."""
    return [edge for depth in depths for edge in (Shadow(-depth, -depth, color=shaded, inset=True),
                                                  Shadow(depth, depth, color=lit, inset=True))]


@functools.cache
def worn(palette: str):
    """A palette as eight rules, each with the five colours of its set and the bevels that are made of two of them."""
    rules = []
    for number, ground in enumerate(PALETTES[palette].split(), 1):
        colors = dict(zip(NAMES, derive(ground).colors))
        top, bottom = colors["topShadow"], colors["bottomShadow"]
        bevels = dict(raised=bevel(top, bottom, 1, 2), sunken=bevel(bottom, top, 1, 2),
                      ridge=bevel(top, bottom, 1), groove=bevel(bottom, top, 1),
                      etched=bevel(bottom, top, 1) + bevel(top, bottom, 2))
        rules.append(rule(f".set{number}", background=var("background"), color=var("foreground"),
                          variables=colors | bevels))
    return rules


STYLESHEET = [
    # A screen of this age has no letters but these, a little apart, as a face of whole pixels stands.
    rule(".screen", font_family="Helvetica, Arial, sans-serif", font_size=13, letter_spacing=0.95, line_height="16px",
         font_smooth="never", white_space="pre"),
    rule(".fine", font_size=10, letter_spacing=0.75, line_height="12px"),
    *(rule(f".{name}", box_shadow=var(name)) for name in ("raised", "sunken", "ridge", "groove", "etched")),
    rule(".window", position="absolute", padding=5),
    rule(".middle", align_items="center", justify_content="center"),
    rule(".line", height=2, flex_shrink=0),
    rule(".item", flex_direction="row", align_items="center", height=20, padding=(0, 6)),
    rule(".chosen", background=var("select")),
    rule(".picked", background=var("foreground"), color=var("background")),
]


# Marks of whole pixels.

def draw_pixels(pen: Graphics, mask):
    """The pixels of a mask, a bar to each run of them in a row."""
    shown = np.pad(mask, ((0, 0), (1, 1))).astype(int)
    (across, start), (_, stop) = (np.nonzero(np.diff(shown) == step) for step in (1, -1))
    corners = [(start, across), (stop, across), (stop, across + 1), (start, across + 1)]
    pen.no_stroke()
    pen.path(Outline.polygons(np.moveaxis(np.array(corners, float), 2, 0)))


def pixels(mask, **declared):
    """A mask in the colour in force where it stands."""
    height, width = mask.shape
    return canvas(lambda pen: draw_pixels(pen, mask), width=width, height=height, flex_shrink=0, **declared)


def icon(name, **declared):
    cells = ICONS[name]
    marks = (pixels(cells == ink, color=INKS[ink], position="absolute") for ink in np.unique(cells) if ink != " ")
    return box(*marks, width=cells.shape[1], height=cells.shape[0], flex_shrink=0, **declared)


def hands(minute: int):
    """The two hands of the clock at a minute of the day."""
    down, right = np.indices((48, 48)) - 23
    shown = np.zeros((48, 48), bool)
    for turn, length, width in ((minute / 720, 9, 3), (minute / 60, 15, 2)):
        x, y = sin(tau * turn), -cos(tau * turn)
        out, aside = right * x + down * y, right * y - down * x
        shown |= (-1 <= out) & (out <= length) & (abs(aside + 0.25) <= width / 2)
    return shown


@functools.cache
def pin_stripe(light: str, dark: str):
    """The root window's tile of 28 by 52: a checkerboard, and every thirteenth row light but for two pixels."""
    across, down = np.meshgrid(np.arange(28), np.arange(52))
    is_dark = np.where(down % 13, (across + down) % 2 == 1, across % 14 == np.where(down % 26, 6, 13))
    colors = np.array([[*bytes.fromhex(color[1:]), 255] for color in (light, dark)], np.uint8)
    return io.image(colors[is_dark.astype(int)]).pattern("repeat", image_rendering="pixelated")


# Widgets. None is told a colour: each is drawn in the set of the window it is in.

def mnemonic(words: str):
    """Words with a line under the letter that the keyboard knows them by."""
    known_by = span(words[0], text_decoration="underline", text_decoration_thickness=1, text_decoration_skip_ink="none")
    return text(known_by, words[1:])


def unavailable(*content, **declared):
    """What cannot be had: a checkerboard of the ground lies over all of it, the bevel too."""
    checkerboard = np.indices((28, 208)).sum(0) % 2 == 1
    return box(*content, pixels(checkerboard, color=var("background"), position="absolute", left=0, top=0),
               position="relative", overflow="hidden", **declared)


def window(title, *content, **declared):
    """A window and its frame, which is in the first set."""
    def button(width, height):
        return box(box(classes="ridge", width=width, height=height), classes="ridge middle", width=21, height=21)

    bar = row(button(12, 4), box(text(title), classes="ridge middle", height=21, flex_grow=1),
              button(5, 5), button(11, 11))
    return box(box(bar, *content, classes="groove", padding=1, flex_grow=1),
               classes="window raised set1", **declared)


def scrollbar(thumb, *, arrows=False):
    return box(arrows and icon("up", margin=(1, 0, 2, 1)),
               box(box(classes="raised", height=thumb), flex_grow=1),
               arrows and icon("down", margin=(2, 0, 1, 1)),
               classes="set3 sunken", width=18, padding=2)


def push_button(words, *, is_default=False, is_available=True):
    face = box(text(words), classes="raised middle", height=25, padding=(0, 8))
    return box(face if is_available else unavailable(face), classes={"groove": is_default}, padding=3)


class Desk:
    """What has been pressed on the desktop, by its pointer or by yours, and what is there to press."""

    def __init__(self):
        self.palette, self.picked, self.is_out = signal("Default"), signal(None), signal(False)
        self.things = {}                       # where the pointer goes to, by the name it is pressed by

    def press(self, name):
        if name in PALETTES:
            self.palette.set(name)
        elif name in FILES["folders"]:
            self.picked.set(name)
        else:
            self.is_out.set(not self.is_out())

    def pressable(self, name, thing, at=None):
        thing.on_click = lambda: self.press(name)
        self.things[name] = at or thing
        return thing


def file_manager(desk: Desk, time):
    def folder(name):
        is_picked = computed(lambda: desk.picked() == name)
        drawn = icon("folder")
        return desk.pressable(name, box(drawn, box(text(name), padding=(0, 3), classes={"picked": is_picked}),
                                        width=70, gap=1, align_items="center"), at=drawn)

    caret = box(width=1, height=13, background=var("foreground"), opacity=computed(lambda: float(time() % 1 < 0.5)))
    *menus, last = (box(mnemonic(name), padding=(4, 8)) for name in FILES["menu"])
    return window(
        FILES["title"],
        row(*menus, box(flex_grow=1), last, classes="set5 ridge", height=31, padding=(0, 10), align_items="center"),
        box(row(text(FILES["path"]),
                row(text(FILES["location"]), caret, classes="set4 sunken", width=420, height=24, padding=(0, 5),
                    align_items="center", outline=(2, "solid", var("foreground"))),
                padding=(8, 8), gap=10, align_items="center"),
            row(row(map(folder, FILES["folders"]), flex_wrap="wrap", align_content="flex-start", gap=(6, 4),
                    padding=(9, 8), flex_grow=1, width=0),
                scrollbar(150, arrows=True),
                classes="sunken", margin=(0, 6), padding=2, flex_grow=1),
            box(classes="etched line", margin=(4, 2, 0)),
            box(text(FILES["status"]), height=24, padding=(0, 8), justify_content="center", align_items="flex-start"),
            classes="set5", flex_grow=1),
        left=40, top=48, width=600, height=452)


def style_manager(desk: Desk):
    """The palettes by name, the eight sets of the one in force, and the five colours of each set."""
    def listed(name):
        line = box(text(name), classes=["item", {"chosen": computed(lambda: desk.palette() == name)}])
        return desk.pressable(name, line) if name in PALETTES else line

    numbers = range(1, 9)
    cells = row((box((box(height=12, background=var(name)) for name in NAMES), classes=f"set{number}", flex_grow=1)
                 for number in numbers), classes="sunken", padding=2, margin=(6, 0, 0))
    ok, add, delete, assist = STYLE["buttons"]
    return window(
        STYLE["title"],
        box(row(box(text(STYLE["palettes"]),
                    row(box(map(listed, [*PALETTES, *STYLE["shipped"]]), classes="set6 sunken", padding=2, flex_grow=1),
                        scrollbar("34%")),
                    width=172, gap=2),
                box(text(STYLE["sets"]),
                    box((box(classes=f"set{number} raised", height=42) for number in numbers),
                        display="grid", grid_template_columns="repeat(4, 50px)", gap=6),
                    text(STYLE["count"], margin=(8, 0, 0)), text(STYLE["depth"], margin=(0, 0, 0, 10)),
                    cells, gap=2, width=218),
                gap=12, flex_grow=1),
            box(classes="etched line"),
            row(push_button(ok, is_default=True), push_button(add), push_button(delete, is_available=False),
                push_button(assist), justify_content="space-between"),
            classes="set2", padding=(7, 10), gap=6, flex_grow=1),
        left=664, top=96, width=452, height=356)


def torn_off_menu():
    """A menu left standing on the desktop, with the bar it was torn off by."""
    def entry(line):
        if line.get("separator"):
            return box(classes="etched line", margin=3)
        shown = row(text(line["words"]), box(flex_grow=1),
                    line.get("cascade") and box(classes="raised", width=9, height=9),
                    height=24, padding=(0, 14), align_items="center")
        return unavailable(shown) if line.get("insensitive") else shown

    return box(box(classes="etched", height=9, margin=3), map(entry, WORDS["menu"]),
               classes="set6 raised", position="absolute", left=700, top=506, width=214, padding=2)


def checks():
    """Colours read off a screen that ran this, and the branch that is easily got the wrong way round, each with whether
    the rule here answers it."""
    for what, ground, top, bottom in [("Front Panel", "ae00b200c300", "#DCDEE5", "#5D6069"),
                                      ("switch btn", "630063009c00", "#B7B7D1", "#2F2F4A")]:
        found = derive(ground).colors
        yield f"{what} ts", top, found[1] == top
        yield f"{what} bs", bottom, found[2] == bottom
    light = derive("ff00f700e900")
    yield "#FFF7E9 takes LITE", "true", light.branch == "LITE"
    yield "LITE ts darker than bg", "true", light.colors[1] < light.colors[0]


def derivation(time):
    """The rule itself, as a grey goes through it."""
    level = computed(lambda: round(255 * motion.clamp((time() % 10 - 1) / 8)))
    now = computed(lambda: grey(level()))

    def answer(index, name):
        color = computed(lambda: now().colors[index])
        return box(box(classes="raised", width=70, height=34, background=color), text(name), text(color),
                   gap=1, width=78, align_items="center")

    answers = np.array([[[*bytes.fromhex(color[1:]), 255] for color in grey(each).colors] for each in range(256)], np.uint8)
    strip = image(io.image(answers.swapaxes(0, 1)), width=256, height=20, image_rendering="pixelated")
    marker = box(position="absolute", top=-2, left=1, width=3, height=28, background="white", border="1px solid black",
                 translate_x=level)
    said = [computed(lambda: f"B = {now().brightness}"), computed(lambda: f"branch {now().branch}"),
            computed(lambda: "f = ({}, {}, {})".format(*now().factors))]
    verdicts = ((text(what), text(byte), text("PASS" if is_so else "FAIL")) for what, byte, is_so in checks())
    return box(
        mnemonic(WORDS["derivation"]),
        row(row(answer(*each) for each in enumerate(("bg", "topShadow", "botShadow", "select", "foreground"))),
            box(verdicts, classes="fine", display="grid", grid_template_columns="1fr auto auto", gap=(0, 7), flex_grow=1),
            gap=10, align_items="center"),
        row(row((text(words, width=width) for words, width in zip(said, (88, 122, 130))), align_items="center"),
            box(box(strip, classes="sunken", padding=2), marker, position="relative"),
            justify_content="space-between"),
        classes="set2 raised", position="absolute", left=40, top=536, width=634, height=144, padding=(8, 10),
        justify_content="space-between")


def control(name, *, over=None, arrow=None):
    """One control of the front panel, under the arrow of its drawer where it has one."""
    return box(box(arrow, classes="middle", height=12), box(icon(name), over, position="relative"),
               width=56, align_items="center", gap=2)


def front_panel(desk: Desk, time):
    minute = computed(lambda: 625 + int(time()))    # twenty-five past ten, and a minute more each second
    clock = control("clock", over=canvas(lambda pen: draw_pixels(pen, hands(minute())), position="absolute", inset=0,
                                         color="black"))
    month, day = WORDS["date"]
    date = control("calendar", over=box(
        box(text(month, font_size=11, color="white"), classes="middle", height=12),
        box(text(day, font_size=19, line_height="22px", color="black"), classes="middle", height=24),
        position="absolute", left=3, top=4, width=38))

    is_busy = computed(lambda: time() % 0.5 < 0.25)
    switch = row(
        box(icon("lock"), box(classes="groove", width=10, height=10,
                              background=computed(lambda: "#00C000" if is_busy() else "#004000")),
            width=26, gap=5, align_items="center"),
        box((box(text(name), classes=f"set{number} raised", width=129, height=23, padding=(0, 7),
                 justify_content="center", align_items="flex-start")
             for name, number in zip(WORDS["workspaces"], (3, 8, 6, 7))),
            display="grid", grid_template_columns="auto auto", gap=3),
        box(icon("exit"), width=26, align_items="center"),
        gap=3, align_items="center")

    shuts = when(desk.is_out, lambda: icon("posted"), fallback=lambda: icon("posts"))
    opened_by = desk.pressable("drawer", control("help", arrow=shuts))

    def grip():
        return pixels(np.indices((60, 16))[0] % 2 == 1, color=var("topShadow"), background=var("bottomShadow"))

    pieces = [grip(), clock, date, control("home"), control("editor", arrow=icon("posts")), control("mail"), switch,
              control("printer", arrow=icon("posts")), control("style"), control("applications", arrow=icon("posts")),
              opened_by, control("trash"), grip()]
    return box(
        row((part for piece in pieces for part in (box(classes="etched", width=2, align_self="stretch"), piece)),
            classes="raised", padding=(4, 6), align_items="center", justify_content="space-between", flex_grow=1),
        classes="set2 raised", position="absolute", left=96, top=806, width=960, height=86, padding=4)


def drawer():
    """What slides up out of the front panel, over Help."""
    wide, tall = DRAWER
    said = WORDS["subpanel"]
    return box(
        box(text(said["title"]), classes="ridge middle", height=22),
        (row(icon(name), text(label), gap=10, align_items="center", padding=(0, 6), height=50)
         for name, label in said["items"]),
        classes="set2 raised", padding=4, width=wide, height=tall, translate_y=tall)


def iconified(name, title):
    return box(box(icon(name), classes="set2 raised middle", width=64, height=64),
               box(text(title), classes="set2 ridge", padding=(0, 4)), gap=2, align_items="center")


@sketch(size=(1152, 900), pixel_ratio=2, capture_at=13.5, duration=60, tags=("Interfaces/Desktop",))
def cde_motif():
    time = use_time()
    desk = Desk()
    slide = drawer()
    wide, tall = DRAWER
    pointer = icon("pointer", position="absolute", pointer_events="none")
    errands = deque(ERRANDS)                    # the next first, and the one just done last, due again a round later

    @use_frame
    def run_errands(frame: Frame):
        while errands[0][0] <= frame.time:
            at, name = errands.popleft()
            desk.press(name)
            errands.append((at + ROUND, name))
        (at, following), (_, last) = errands[0], errands[-1]
        way = motion.smoothstep(at - 0.75, at - 0.1, frame.time)
        x, y, *_ = motion.lerp(desk.things[last].bounds.center, desk.things[following].bounds.center, way)
        pointer.translate_x, pointer.translate_y = round(x), round(y)
        # The drawer goes a whole pixel at a time, and is out or in within half a second.
        shut = slide.translate_y + (-tall if desk.is_out() else tall) * frame.delta / 0.4
        slide.translate_y = round(motion.clamp(shut, 0, tall))

    return box(
        file_manager(desk, time), style_manager(desk), torn_off_menu(), derivation(time),
        row((iconified(*each) for each in WORDS["iconified"]), position="absolute", left=48, top=690, gap=34),
        front_panel(desk, time),
        box(slide, position="absolute", left=856, top=806 - tall, width=wide, height=tall, overflow="hidden"),
        pointer,
        classes="screen",
        background=computed(lambda: pin_stripe(*derive(PALETTES[desk.palette()].split()[2]).colors[1:3])),
        stylesheet=[STYLESHEET, computed(lambda: worn(desk.palette()))])
