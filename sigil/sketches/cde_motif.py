"""A CDE desktop of 1995, 1152 by 900: eight colours make a palette, and every bevel is worked out of them.

A palette is eight backgrounds. For each of them Motif works out four
colours more, the foreground, the light and the dark edge and the colour of
what is chosen, by how bright the background is, in whole numbers of sixteen
bits. A window names one of the eight sets, and all that is in it, down to
the shadow of a folder, is drawn in the five colours of that set. The screen
is one pixel to the unit: letters and icons are masks, bevels are edges a
pixel wide, and what looks like a grey is a dither of two colours.

A pointer goes round the desktop. Every four seconds it presses the next
palette and every window is another in the same frame, for a screen of indexed
colours knows no fade. Between them it takes a folder, which gives that window
the focus and the first set, and opens and shuts the drawer over Help. A
click of your own does the same. One panel only moves smoothly: it carries a
grey from black to white through the rule, over the whole of what that
answers, with four colours read off a real screen beside it to check it by.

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
from PIL import Image, ImageDraw, ImageFont

from sigil import Frame, Graphics, Path as Outline, io, motion, sketch, use_frame, use_time
from sigil.elements import Shadow, box, canvas, image, row, rule, var
from sigil.signals import access, computed, signal, when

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

ROUND = 16
ERRANDS = [(0, "Default"), (1.2, "drawer"), (2.6, "etc"), (4, "Crimson"), (8, "Black"), (10, "mail"), (12, "Summer"),
           (14, "drawer")]
DRAWER = 168, 146                              # how wide and how tall what slides out over Help is

DATA = Path(__file__).with_suffix("")
WORDS = json.loads((DATA / "content.json").read_text())
ICONS = {name: np.array([[*line] for line in rows])
         for name, rows in json.loads((DATA / "icons.json").read_text()).items()}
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
    *(rule(f".{name}", box_shadow=var(name)) for name in ("raised", "sunken", "ridge", "groove", "etched")),
    rule(".window", position="absolute", padding=5),
    rule(".middle", align_items="center", justify_content="center"),
    rule(".line", height=2, flex_shrink=0),
    rule(".item", flex_direction="row", align_items="center", height=20, padding=(0, 6)),
    rule(".chosen", background=var("select")),
    rule(".picked", background=var("foreground"), color=var("background")),
    rule(".focused", outline=(2, "solid", var("foreground"))),
]


# Marks of whole pixels.

def pixels(mask, **declared):
    """The pixels of a mask, or of a live one, in the colour in force where it stands."""
    def draw(pen: Graphics):
        shown = np.pad(access(mask), ((0, 0), (1, 1))).astype(int)
        (across, start), (_, stop) = (np.nonzero(np.diff(shown) == step) for step in (1, -1))
        corners = [(start, across), (stop, across), (stop, across + 1), (start, across + 1)]
        pen.no_stroke()
        pen.path(Outline.polygons(np.moveaxis(np.array(corners, float), 2, 0)))

    height, width = (computed(lambda side=side: access(mask).shape[side]) for side in (0, 1))
    return canvas(draw, **{"width": width, "height": height, "flex_shrink": 0, **declared})


@functools.cache
def face(size: int):
    """The first of these faces the machine has, so many pixels tall."""
    for name in ("Arial.ttf", "LiberationSans-Regular.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size, layout_engine=ImageFont.Layout.BASIC)
        except OSError:
            continue
    return ImageFont.load_default(size)


@functools.lru_cache(maxsize=1024)
def typeset(string: str, size: int, mnemonic: bool = False, stippled: bool = False):
    """Words as a mask, drawn by the instructions the face carries for so few pixels."""
    letters = face(size)
    picture = Image.new("1", (round(letters.getlength(string)) + 2, size + 2))
    pen = ImageDraw.Draw(picture)
    pen.fontmode = "1"
    pen.text((1, size - 2), string, fill=1, font=letters, anchor="ls")   # a V begins left of where it stands
    mask = np.array(picture)
    if mnemonic:                               # the letter that the keyboard knows the menu by
        mask[size, 1:1 + round(letters.getlength(string[0]))] = True
    if stippled:                               # what cannot be had is drawn through a checkerboard
        mask[np.indices(mask.shape).sum(0) % 2 == 1] = False
    return mask


def words(string, size=14, mnemonic=False, stippled=False, **declared):
    return pixels(computed(lambda: typeset(access(string), size, mnemonic, stippled)), **declared)


def icon(name, **declared):
    cells = ICONS[name]
    marks = (pixels(cells == ink, color=INKS[ink], position="absolute") for ink in np.unique(cells) if ink != " ")
    return box(*marks, width=cells.shape[1], height=cells.shape[0], flex_shrink=0, **declared)


@functools.lru_cache(maxsize=720)
def hands(minute: int):
    """The two hands of the clock at a minute of the day."""
    picture = Image.new("1", (48, 48))
    pen = ImageDraw.Draw(picture)
    for turn, length, width in ((minute / 720, 9, 3), (minute / 60, 15, 2)):
        pen.line((23, 23, 23 + length * sin(tau * turn), 23 - length * cos(tau * turn)), fill=1, width=width)
    return np.array(picture)


@functools.cache
def pin_stripe(light: str, dark: str):
    """The root window's tile of 28 by 52: a checkerboard, and every thirteenth row light but for two pixels."""
    across, down = np.meshgrid(np.arange(28), np.arange(52))
    is_dark = np.where(down % 13, (across + down) % 2 == 1, across % 14 == np.where(down % 26, 6, 13))
    colors = np.array([[*bytes.fromhex(color[1:]), 255] for color in (light, dark)], np.uint8)
    return io.image(colors[is_dark.astype(int)]).pattern("repeat", image_rendering="pixelated")


# Widgets. None is told a colour: each is drawn in the set of the window it is in.

def window(title, focus, *content, **declared):
    """A window and its frame, in the first set while it has the focus and in the second while it has not."""
    def button(width, height):
        return box(box(classes="ridge", width=width, height=height), classes="ridge middle", width=21, height=21)

    bar = row(button(12, 4), box(words(title), classes="ridge middle", height=21, flex_grow=1),
              button(5, 5), button(11, 11))
    return box(box(bar, *content, classes="groove", padding=1, flex_grow=1),
               classes=["window", "raised", computed(lambda: "set1" if focus() == title else "set2")], **declared)


def scrollbar(thumb, *, arrows=False):
    return box(arrows and icon("up", margin=(1, 0, 2, 1)),
               box(box(classes="raised", height=thumb), flex_grow=1),
               arrows and icon("down", margin=(2, 0, 1, 1)),
               classes="set3 sunken", width=18, padding=2)


def push_button(string, *, is_default=False, is_dead=False):
    return box(box(words(string, stippled=is_dead), classes="raised middle", height=26, padding=(0, 9)),
               classes={"groove": is_default}, padding=3)


@sketch(size=(1152, 900), pixel_ratio=2, capture_at=3.2, duration=ROUND, tags=("Interfaces/Desktop",))
def cde_motif():
    time = use_time()
    palette, picked, is_out = signal("Default"), signal(None), signal(False)
    focus = signal(STYLE["title"])
    things = {}                                # what the pointer goes to, by the name it is pressed by

    def press(name):
        if name in PALETTES:
            palette.set(name)
            focus.set(STYLE["title"])
        elif name in FILES["folders"]:
            picked.set(name)
            focus.set(FILES["title"])
        else:
            is_out.set(not is_out())

    def pressed(name, thing, at=None):
        thing.on_click = lambda: press(name)
        things[name] = at or thing
        return thing

    # The file manager.

    def folder(name):
        is_picked = computed(lambda: picked() == name)
        drawn = icon("folder")
        return pressed(name, box(drawn, box(words(name), padding=(0, 3), classes={"picked": is_picked}),
                                 width=76, gap=2, align_items="center"), at=drawn)

    has_focus = computed(lambda: focus() == FILES["title"])
    caret = computed(lambda: has_focus() and time() % 1 < 0.5)
    *menus, last = (box(words(name, mnemonic=True), padding=(4, 8)) for name in FILES["menu"])
    files = window(
        FILES["title"], focus,
        row(*menus, box(flex_grow=1), last, classes="set5 ridge", height=31, padding=(0, 10), align_items="center"),
        box(row(words(FILES["path"]),
                row(words(FILES["location"]), box(width=1, height=14, background=var("foreground"),
                                                  opacity=computed(lambda: float(caret()))),
                    classes=["set4", "sunken", {"focused": has_focus}], width=420, height=24, padding=(0, 5),
                    align_items="center"),
                padding=(8, 8), gap=10, align_items="center"),
            row(row(map(folder, FILES["folders"]), flex_wrap="wrap", align_content="flex-start", gap=(9, 1),
                    padding=(9, 6), flex_grow=1, width=0),
                scrollbar(150, arrows=True),
                classes="sunken", margin=(0, 6), padding=2, flex_grow=1),
            box(classes="etched line", margin=(5, 2, 0)),
            box(words(FILES["status"]), height=24, padding=(0, 8), justify_content="center", align_items="flex-start"),
            classes="set5", flex_grow=1),
        left=40, top=34, width=600, height=452)

    # The style manager: the palette's name, its eight sets, and the five colours of each.

    def swatch(number):
        return box(classes=f"set{number} raised", height=46)

    def listed(name):
        line = box(words(name), classes=["item", {"chosen": computed(lambda: palette() == name)}])
        return pressed(name, line) if name in PALETTES else line

    cells = row((box((box(height=17, background=var(name)) for name in NAMES), classes=f"set{number}", flex_grow=1)
                 for number in range(1, 9)), classes="sunken", padding=2)
    ok, add, delete, assist = STYLE["buttons"]
    style = window(
        STYLE["title"], focus,
        box(row(box(words(STYLE["palettes"]),
                    row(box(map(listed, [*PALETTES, *STYLE["shipped"]]), classes="set6 sunken", padding=2, flex_grow=1),
                        scrollbar("34%")),
                    width=172, gap=4),
                box(words(STYLE["sets"]),
                    box(map(swatch, range(1, 9)), display="grid", grid_template_columns="repeat(4, 1fr)", gap=6),
                    words(STYLE["count"], margin=(8, 0, 0)), words(STYLE["depth"], margin=(0, 0, 0, 10)),
                    cells, gap=4, flex_grow=1),
                gap=14, flex_grow=1),
            box(classes="etched line"),
            row(push_button(ok, is_default=True), push_button(add), push_button(delete, is_dead=True),
                push_button(assist), justify_content="space-between"),
            classes="set2", padding=10, gap=10, flex_grow=1),
        left=664, top=78, width=452, height=372)

    # A menu torn off along its perforation.

    def entry(name):
        if name == "-":
            return box(classes="etched line", margin=(3, 1))
        return row(words(name, mnemonic=name != "Print", stippled=name == "Print"), box(flex_grow=1),
                   name == "Open" and icon("cascade"), height=24, padding=(0, 12), align_items="center")

    dashes = np.arange(208)[None] % 8 < 4
    menu = box(box(pixels(dashes, color=var("bottomShadow")), pixels(dashes, color=var("topShadow")), padding=(4, 1)),
               map(entry, WORDS["menu"]),
               classes="set6 raised", position="absolute", left=700, top=506, width=214, padding=2)

    # The rule itself, as a grey goes through it.

    level = computed(lambda: round(255 * motion.clamp((time() % 10 - 1) / 8)))
    now = computed(lambda: grey(level()))

    def answer(index, name):
        color = computed(lambda: now().colors[index])
        return box(box(classes="raised", width=70, height=34, background=color), words(name), words(color),
                   gap=2, width=78, align_items="center")

    def claims():
        """Colours read off a screen that ran this, and the branch that is easily got the wrong way round."""
        for what, ground, top, bottom in [("Front Panel", "ae00b200c300", "#DCDEE5", "#5D6069"),
                                          ("switch btn", "630063009c00", "#B7B7D1", "#2F2F4A")]:
            found = derive(ground).colors
            yield f"{what} ts", top, found[1] == top
            yield f"{what} bs", bottom, found[2] == bottom
        light = derive("ff00f700e900")
        yield "#FFF7E9 takes LITE", "", light.branch == "LITE"
        yield "LITE ts darker than bg", "", light.colors[1] < light.colors[0]

    checks = [[words(what, 11), words(byte or "true", 11), words("PASS" if is_so else "FAIL", 11)]
              for what, byte, is_so in claims()]
    ramp = np.array([[[*bytes.fromhex(grey(each).colors[index][1:]), 255] for each in range(256)]
                     for index in range(len(NAMES))], np.uint8)
    spans = [("DARK", 0, 52), ("MEDIUM", 52, 238), ("LITE", 238, 256)]
    # A button in the five colours there are now.
    specimen = box(words("OK"), classes="middle", width=66, height=69,
                   background=computed(lambda: now().colors[0]), color=computed(lambda: now().colors[4]),
                   box_shadow=computed(lambda: bevel(*now().colors[1:3], 1, 2)))
    derivation = box(
        row(words(WORDS["derivation"], mnemonic=True),
            words(computed(lambda: "B = {}    branch {}    f = ({}, {}, {})".format(
                now().brightness, now().branch, *now().factors)), width=290), justify_content="space-between"),
        row(row(answer(*each) for each in enumerate(("bg", "topShadow", "botShadow", "select", "foreground"))),
            box(checks, display="grid", grid_template_columns="1fr auto auto", gap=(0, 8), flex_grow=1),
            gap=14, align_items="center"),
        row(box((words(name, 11) for name in ("bg", "ts", "bs", "sel", "fg")), width=24, padding=(2, 0)),
            box(box(image(io.image(ramp), width=512, height=65, image_rendering="pixelated"),
                    classes="sunken", padding=2),
                box((words(name, 11, position="absolute", left=2 + start + stop, translate_x="-50%")
                     for name, start, stop in spans), height=14, position="relative"),
                box(position="absolute", top=-2, left=1, width=4, height=73, background="white",
                    border="1px solid black", translate_x=computed(lambda: 2 * level())),
                position="relative"),
            specimen, justify_content="space-between"),
        classes="set2 raised", position="absolute", left=40, top=500, width=634, padding=(8, 10), gap=6)

    # The front panel, and the drawer that slides out of it.

    def control(name, *, has_drawer=False, over=None):
        lid = box(classes="middle", height=12)
        if has_drawer:
            arrow = icon("posts")
            if name == "help":
                arrow = when(is_out, lambda: icon("posted"), fallback=lambda: icon("posts"))
            lid = box(arrow, classes="ridge middle", width=48, height=12)
        return box(lid, box(icon(name), over, position="relative"), width=56, align_items="center", gap=2)

    minute = computed(lambda: 625 + int(time()))    # twenty-five past ten, and a minute more each second
    clock = control("clock", over=pixels(computed(lambda: hands(minute())), position="absolute", inset=0,
                                          color="black"))
    month, day = WORDS["date"]
    date = control("calendar", over=box(
        box(words(month, 11, color="white"), classes="middle", height=12),
        box(words(day, 22, color="black"), classes="middle", height=24),
        position="absolute", left=3, top=4, width=38))

    def workspace(name, number):
        return box(words(name), classes=f"set{number} {'sunken' if name == 'One' else 'raised'}", width=129, height=25,
                   padding=(0, 8), justify_content="center", align_items="flex-start")

    is_busy = computed(lambda: time() % 0.5 < 0.25)
    switch = row(
        box(icon("lock"), box(classes="groove", width=10, height=10,
                              background=computed(lambda: "#00C000" if is_busy() else "#004000")),
            width=26, gap=5, align_items="center"),
        box(map(workspace, WORDS["workspaces"], (3, 8, 6, 7)), display="grid",
            grid_template_columns="auto auto", gap=3),
        box(icon("exit"), width=26, align_items="center"),
        gap=3, align_items="center")

    drawer = WORDS["subpanel"]
    wide, tall = DRAWER
    slide = box(
        box(words(drawer["title"]), classes="ridge middle", height=22),
        (row(icon(name), words(label), gap=10, align_items="center", padding=(0, 6), height=56)
         for name, label in drawer["items"]),
        classes="set2 raised", padding=4, width=wide, height=tall, translate_y=tall)
    opened_by = pressed("drawer", control("help", has_drawer=True))

    def grip():
        return pixels(np.indices((60, 16))[0] % 2 == 1, color=var("topShadow"), background=var("bottomShadow"))

    pieces = [grip(), clock, date, control("home"), control("editor", has_drawer=True), control("mail"), switch,
              control("printer", has_drawer=True), control("style"), control("applications", has_drawer=True),
              opened_by, control("trash"), grip()]
    panel = box(
        row((part for piece in pieces for part in (box(classes="etched", width=2, align_self="stretch"), piece)),
            classes="raised", padding=(4, 6), align_items="center", justify_content="space-between", flex_grow=1),
        classes="set2 raised", position="absolute", left=96, top=806, width=960, height=86, padding=4)

    # The whole screen.

    def iconified(name, title):
        return box(box(icon(name), classes="set2 raised middle", width=64, height=64),
                   box(words(title), classes="set2 ridge", padding=(1, 5)), gap=2, align_items="center")

    pointer = icon("pointer", position="absolute", pointer_events="none")
    errands = deque(ERRANDS)                    # the next first, and the one just done last, due again a round later

    @use_frame
    def run_errands(frame: Frame):
        while errands[0][0] <= frame.time:
            at, name = errands.popleft()
            press(name)
            errands.append((at + ROUND, name))
        (at, following), (_, last) = errands[0], errands[-1]
        way = motion.smoothstep(at - 0.75, at - 0.1, frame.time)
        x, y, *_ = motion.lerp(things[last].bounds.center, things[following].bounds.center, way)
        pointer.translate_x, pointer.translate_y = round(x), round(y)
        # The drawer goes a whole pixel at a time, and is out or in within half a second.
        shut = slide.translate_y + (-tall if is_out() else tall) * frame.delta / 0.4
        slide.translate_y = round(motion.clamp(shut, 0, tall))

    return box(
        files, style, menu, derivation,
        row((iconified(*each) for each in WORDS["iconified"]), position="absolute", left=48, top=712, gap=34),
        panel,
        box(slide, position="absolute", left=856, top=806 - tall, width=wide, height=tall, overflow="hidden"),
        pointer,
        background=computed(lambda: pin_stripe(*derive(PALETTES[palette()].split()[2]).colors[1:3])),
        stylesheet=[STYLESHEET, computed(lambda: worn(palette()))])
