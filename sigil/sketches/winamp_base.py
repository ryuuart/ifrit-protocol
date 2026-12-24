"""Winamp 2 in its base skin on a Windows 98 desktop: player, equaliser and playlist docked in one stack, at work.

The skin is pixel art and is drawn as pixel art. Every mark is stamped into
an array of 440 by 649 colours, which is shown at three units to the pixel,
and every word is in letters of whole pixels: the skin's own capitals, and
for the playlist and the desktop Arial and Tahoma, drawn by Pillow with no
smoothing by the instructions the faces carry for few pixels.

All that stands still is drawn once. Over it, frame by frame, come the
running time and title, nineteen bars that fall more slowly than they rise
under caps that fall more slowly still, the thumb that says how far the
track is, the eleven faders and the curve through them. A pointer presses
PRESETS, drags three of the faders, and clicks the bars at eight seconds,
which turns them into a trace of the wave, and at twelve, which turns them
back. There is no sound: the bars follow a kick, a snare and a hat worked
out from the tempo.

Beside this file, `skin.json` holds the colours by name, the 24 of the bars
and the trace, the letters and digits, the marks on the keys and the
drawings of several colours; `playlist.csv` holds the tracks.

EDIT THESE FIRST
  TEMPO — the beats a minute the bars jump to.
  PRESET, DRAGS — how the faders stand once PRESETS is pressed, and who moves which of them when.
  TRACE — from when until when the wave is shown in place of the bars.
  winamp_base/playlist.csv — the tracks, and how many seconds each lasts.
"""

import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from sigil import io, motion, sketch
from sigil.elements import image

WIDTH, HEIGHT, PIXEL = 440, 649, 3

# Each window's place on the desktop and its size.
PLAYER = 147, 18, 275, 116
EQUALIZER = 147, 134, 275, 116
PLAYLIST = 147, 250, 275, 348
TASKBAR = 0, 621, 440, 28

PLAYING, SELECTED = 8, 13  # rows of the playlist, from 0
START = 181.4  # how far into the track the sketch begins, in seconds
TEMPO = 121.3
TITLE_SPEED = 22  # pixels a second, from the first second on
VOLUME = 0.78
TRACE = 8, 12

# A fader stands from -1, 12 decibels down, to 1. The first is the preamplifier, the others the bands.
BANDS = "60", "170", "310", "600", "1K", "3K", "6K", "12K", "14K", "16K"
FADERS = [21, *range(78, 258, 18)]
PRESET = 0, 0.8, 0.6, 0.2, 0, 0, -0.47, -0.6, -0.6, 0, 0
PRESET_AT, PRESET_FOR = 1.2, 0.35
DRAGS = [(9, 4.4, 0.9, 0.45), (10, 5.6, 0.7, 0.55), (0, 9.2, 0.8, -0.25)]  # which, when, for how long, to where

REST = 118, 330  # where the pointer waits, on the desktop
PRESETS_KEY, SPECTRUM = (386, 158), (209, 69)

BARS, ROWS = 19, 16

FOLDER = Path(__file__).with_suffix("")
SKIN = json.loads((FOLDER / "skin.json").read_text())
with open(FOLDER / "playlist.csv", newline="") as file:
    TRACKS = [(row["title"], int(row["seconds"])) for row in csv.DictReader(file)]


def rgb(color):
    return [*bytes.fromhex(color[1:])]


def mask(rows):
    return np.array([[character == "#" for character in row] for row in rows])


COLORS = {name: rgb(color) for name, color in SKIN["colors"].items()}
VISCOLOR = np.array([rgb(color) for color in SKIN["viscolor"]], np.uint8)
BAR_COLORS, TRACE_COLORS, CAP_COLOR = VISCOLOR[2:18], VISCOLOR[18:23], VISCOLOR[23]
FADER_COLORS = [rgb(color) for color in SKIN["faders"]]
LETTERS = {letter: mask(row.ljust(5, ".") for row in rows) for letter, rows in SKIN["letters"].items()}
DIGITS = [mask(rows) for rows in SKIN["digits"]]
MARKS = {name: mask(rows) for name, rows in SKIN["marks"].items()}


def face(*names):
    """The first of the faces this machine has, eleven pixels tall."""
    for name in names:
        try:
            return ImageFont.truetype(name, 11, layout_engine=ImageFont.Layout.BASIC)
        except OSError:
            continue
    return ImageFont.load_default(11)


ARIAL = face("Arial.ttf", "LiberationSans-Regular.ttf", "DejaVuSans.ttf")
TAHOMA = face("Tahoma.ttf", "Verdana.ttf", "DejaVuSans.ttf")
TAHOMA_BOLD = face("Tahoma Bold.ttf", "tahomabd.ttf", "Verdana Bold.ttf", "DejaVuSans-Bold.ttf")


def spelled(words):
    """Words in the skin's letters, five pixels each with the one between."""
    return np.hstack([LETTERS.get(letter, LETTERS[" "]) for letter in words.upper()])


def length(words, face):
    return round(face.getlength(words))


def typeset(words, face):
    """Words in a face, each pixel theirs or not, with room for a last letter that reaches past its own length."""
    picture = Image.new("1", (length(words, face) + 2, 15))
    pen = ImageDraw.Draw(picture)
    pen.fontmode = "1"
    pen.text((0, 0), words, fill=1, font=face)
    return np.array(picture)


def shortened(words, face, room):
    """The words, or as many of their letters as fit in so many pixels with three dots after them."""
    if length(words, face) <= room:
        return words
    while length(words + "...", face) > room:
        words = words[:-1]
    return words + "..."


def minutes(seconds):
    return f"{seconds // 60}:{seconds % 60:02}"


class Screen:
    """Rows of pixels, and the marks the skin is made of. A colour is a name in the skin or its three numbers."""

    def __init__(self, pixels):
        self.pixels = pixels

    def part(self, x, y, width, height):
        """A part of the screen, drawn on from its own corner and cut at its edges."""
        return Screen(self.pixels[y:y + height, x:x + width])

    def rect(self, x, y, width, height, color):
        self.pixels[y:y + height, x:x + width] = COLORS[color] if isinstance(color, str) else color

    def stamp(self, mask, x, y, color):
        """A colour, or an array of one for each pixel, laid where a mask is true."""
        part = self.part(x, y, mask.shape[1], mask.shape[0]).pixels
        color = COLORS[color] if isinstance(color, str) else color
        part[:] = np.where(mask[:part.shape[0], :part.shape[1], None], color, part)

    def mark(self, name, x, y, color="glyph"):
        self.stamp(MARKS[name], x, y, color)

    def draw(self, name, x, y):
        """A drawing of several colours."""
        rows = np.array([list(row) for row in SKIN["drawings"][name]["rows"]])
        for character, color in SKIN["drawings"][name]["key"].items():
            self.stamp(rows == character, x, y, color)

    def write(self, words, x, y, color):
        self.stamp(spelled(words), x, y, color)

    def edge(self, x, y, width, height, light, dark):
        """One pixel of light along the top and left, one of dark along the bottom and right."""
        self.rect(x, y, width, 1, light)
        self.rect(x, y, 1, height, light)
        self.rect(x, y + height - 1, width, 1, dark)
        self.rect(x + width - 1, y, 1, height, dark)

    def well(self, x, y, width, height, ground="screen"):
        self.rect(x, y, width, height, ground)
        self.edge(x, y, width, height, "edge-dark", "edge-light")

    def key(self, x, y, width, height, words="", lamp=None):
        """A key of steel, two pixels of shadow under it: its words stand beside its lamp, or in the middle."""
        self.rect(x, y, width, height, "key")
        self.edge(x, y, width, height, "key-light", "key-deep")
        self.rect(x + 1, y + height - 2, width - 2, 1, "key-shadow")
        self.rect(x + width - 2, y + 1, 1, height - 2, "key-shadow")
        if lamp:
            self.rect(x + 3, y + height // 2 - 2, 3, 3, lamp)
            self.write(words, x + 8, y + height // 2 - 3, "glyph")
        elif words:
            self.write(words, x + (width + 1 - 5 * len(words)) // 2, y + (height - 5) // 2, "glyph")

    def button(self, x, y, width, height, pressed=False):
        """A button of the desktop's, whose edge is two pixels wide."""
        outer, inner = ("button-light", "button-dark"), ("button-soft", "button-shadow")
        if pressed:
            outer, inner = outer[::-1], inner[::-1]
        self.rect(x, y, width, height, "button")
        self.edge(x, y, width, height, *outer)
        self.edge(x + 1, y + 1, width - 2, height - 2, *inner)

    def trace(self, rows, colors):
        """A line through one row in every column, joined up and down, in the colour of the row it is on."""
        before = np.concatenate((rows[:1], rows[:-1]))
        row = np.arange(len(colors))[:, None]
        line = (row >= np.minimum(rows, before)) & (row <= np.maximum(rows, before))
        self.stamp(line, 0, 0, colors[:, None])


def draw_window(window, name, bar=14, focused=False):
    """A window's speckled slate and its title bar, brighter where the window has the focus."""
    height, width = window.pixels.shape[:2]
    chance = motion.random((np.arange(width), np.arange(height)[:, None]), seed=name)
    window.rect(0, 0, width, height, "body")
    window.stamp(chance < 0.16, 0, 0, "body-light")
    window.stamp(chance > 0.86, 0, 0, "body-dark")
    window.edge(0, 0, width, height, "edge-light", "edge-dark")

    window.rect(1, 1, width - 2, bar - 2, "title")
    window.rect(1, 1, width - 2, 1, "title-light")
    window.rect(1, bar - 1, width - 2, 1, "edge-dark")
    lit, grip = ("wordmark", "grip") if focused else ("wordmark-dim", "grip-dim")
    middle, words = bar // 2, 5 * len(name) - 1
    left = (width - words) // 2
    window.write(name, left, middle - 3, lit)
    for y in (middle - 3, middle - 1, middle + 1):
        window.rect(18, y, left - 23, 1, grip)
        window.rect(left + words + 5, y, width - (36 if focused else 26) - left - words - 5, 1, grip)
    marks = {6: "options", width - 21: "shade", width - 11: "close"} | ({width - 31: "minimise"} if focused else {})
    for x, mark in marks.items():
        window.rect(x, middle - 4, 9, 9, "title-light")
        window.edge(x, middle - 4, 9, 9, "edge-light", "edge-dark")
        window.mark(mark, x + 2, middle - 2, lit)


def draw_player(window):
    draw_window(window, "WINAMP", focused=True)
    window.well(10, 22, 8, 43, "screen-edge")
    for index, letter in enumerate("OAIDV"):
        window.write(letter, 12, 25 + 8 * index, "caption-dim")

    window.well(21, 21, 84, 40)
    window.mark("playing", 26, 28, "lamp-on")
    for x in (48, 60, 78, 90):
        window.stamp(DIGITS[8], x, 26, "ghost")
    window.rect(72, 29, 2, 2, "lit")
    window.rect(72, 35, 2, 2, "lit")
    window.part(24, 43, 76, ROWS).pixels[1::2, 1::2] = VISCOLOR[1]

    window.well(109, 23, 158, 11)
    window.well(109, 41, 19, 9)
    window.well(152, 41, 14, 9)
    for words, x, color in [("192", 111, "lit"), ("KBPS", 130, "caption"), ("44", 154, "lit"),
                            ("KHZ", 168, "caption"), ("MONO", 212, "caption-dim"), ("STEREO", 239, "lit")]:
        window.write(words, x, 43, color)

    # The bars of volume and balance are each of one colour, the louder the hotter.
    window.well(107, 57, 68, 13, "screen-edge")
    window.rect(109, 62, 64, 3, VISCOLOR[17 - round(15 * VOLUME)])
    window.key(107 + round(54 * VOLUME), 58, 14, 11)
    window.well(177, 57, 38, 13, "screen-edge")
    window.rect(179, 62, 34, 3, VISCOLOR[17])
    window.key(189, 58, 14, 11)
    window.key(219, 58, 23, 12, "EQ", lamp="lamp-on")
    window.key(242, 58, 23, 12, "PL", lamp="lamp-on")
    window.well(16, 72, 248, 10, "screen-edge")

    for x, width, mark, left, top in [(16, 23, "previous", 21, 93), (39, 23, "play", 47, 92), (62, 23, "pause", 69, 93),
                                      (85, 23, "stop", 93, 93), (108, 22, "next", 112, 93)]:
        window.key(x, 88, width, 18)
        window.mark(mark, left, top)
    window.key(136, 89, 22, 16)
    window.mark("eject", 144, 93)
    window.key(164, 89, 47, 15, "SHUFFLE", lamp="lamp-off")
    window.key(210, 89, 28, 15, "REP", lamp="lamp-on")
    window.draw("bolt", 253, 91)


def draw_equalizer(window):
    draw_window(window, "WINAMP EQUALIZER")
    window.key(14, 18, 26, 12, "ON", lamp="lamp-on")
    window.key(40, 18, 32, 12, "AUTO", lamp="lamp-off")
    window.key(217, 18, 44, 12, "PRESETS")
    window.well(86, 17, 113, 19, "graph")
    window.part(87, 18, 111, 17).pixels[::8, ::2] = COLORS["graph-rule"]
    for y, words in [(39, "+12DB"), (67, "+0DB"), (95, "-12DB")]:
        window.write(words, 74 - 5 * len(words), y, "caption")
    for left, name in zip(FADERS, ("PREAMP", *BANDS)):
        window.well(left, 38, 14, 63)
        window.write(name, left + 7 - (5 * len(name) - 1) // 2, 104, "caption")


def draw_playlist(window):
    draw_window(window, "WINAMP PLAYLIST", bar=20)
    window.well(11, 20, 245, 291, "list-ground")
    rows = window.part(12, 20, 243, 289)
    for index, (title, seconds) in enumerate(TRACKS):
        y = 13 * index
        if index == SELECTED:
            rows.rect(0, y, 243, 13, "list-selected")
        color = "list-current" if index == PLAYING else "list"
        left = 240 - length(minutes(seconds), ARIAL)
        rows.stamp(typeset(minutes(seconds), ARIAL), left, y, color)
        rows.stamp(typeset(shortened(f"{index + 1}. {title}", ARIAL, left - 11), ARIAL), 2, y, color)
    window.well(259, 21, 10, 288, "screen-edge")
    window.key(260, 22, 8, 18)

    for index, words in enumerate(("ADD", "REM", "SEL", "MISC")):
        window.key(14 + 29 * index, 318, 22, 18, words)
    window.key(231, 318, 22, 18)
    window.write("LIST", 232, 321, "glyph")
    window.write("OPTS", 232, 328, "glyph")
    total = sum(seconds for _, seconds in TRACKS)
    window.write(f"{minutes(TRACKS[SELECTED][1])}/{total // 3600}:{minutes(total % 3600).zfill(5)}", 131, 320, "list")
    window.mark("transport", 132, 330, "caption")
    window.well(184, 328, 30, 10)
    window.mark("resize", 264, 338, "edge-light")


def draw_desktop(screen):
    screen.rect(0, 0, WIDTH, HEIGHT, "wallpaper")
    for index, (drawing, name) in enumerate([("computer", "My Computer"), ("bin", "Recycle Bin"),
                                             ("documents", "My Documents"), ("winamp", "Winamp")]):
        screen.draw(drawing, 22, 12 + 64 * index)
        screen.stamp(typeset(name, TAHOMA), 38 - length(name, TAHOMA) // 2, 47 + 64 * index, "label")

    bar = screen.part(*TASKBAR)
    bar.rect(0, 0, WIDTH, 28, "button")
    bar.rect(0, 0, WIDTH, 1, "button-soft")
    bar.rect(0, 1, WIDTH, 1, "button-light")
    bar.button(2, 4, 54, 22)
    bar.draw("flag", 7, 9)
    bar.stamp(typeset("Start", TAHOMA_BOLD), 23, 9, "button-dark")
    bar.rect(60, 5, 1, 20, "button-shadow")
    bar.rect(61, 5, 1, 20, "button-light")

    # The button of the window that has the focus is held down, every other pixel of it white.
    bar.button(65, 4, 170, 22, pressed=True)
    held = bar.part(67, 6, 166, 18).pixels
    held[::2, ::2] = held[1::2, 1::2] = COLORS["button-light"]
    bar.draw("bolt", 70, 8)
    task = shortened(f"{PLAYING + 1}. {TRACKS[PLAYING][0]} - Winamp", TAHOMA_BOLD, 142)
    bar.stamp(typeset(task, TAHOMA_BOLD), 86, 10, "button-dark")

    bar.rect(368, 4, 70, 22, "button")
    bar.edge(368, 4, 70, 22, "button-shadow", "button-light")
    bar.mark("speaker", 374, 9, "button-dark")
    bar.stamp(typeset("9:41 PM", TAHOMA), 432 - length("9:41 PM", TAHOMA), 9, "button-dark")


def gain(fader, time):
    """Where a fader stands: flat, then as the preset has it, then wherever each drag leaves it."""
    value = PRESET[fader] * motion.smoothstep(PRESET_AT, PRESET_AT + PRESET_FOR, time)
    for dragged, at, lasting, end in DRAGS:
        if dragged == fader:
            value = motion.lerp(value, end, motion.smoothstep(at, at + lasting, time))
    return value


def thumb(gain):
    """How far under the top of its trough a fader's thumb begins."""
    return round((1 - gain) / 2 * 51)


def pointer_legs():
    """The pointer's way as legs, each from when until when and from where to where."""
    errands = [(PRESET_AT, 0, PRESETS_KEY, PRESETS_KEY)] + [(at, 0, SPECTRUM, SPECTRUM) for at in TRACE]
    for fader, at, lasting, end in DRAGS:
        begin, finish = ((EQUALIZER[0] + FADERS[fader] + 7, EQUALIZER[1] + 44 + thumb(value))
                         for value in (gain(fader, at), end))
        errands.append((at, lasting, begin, finish))

    legs, free, place = [], 0, REST
    for at, lasting, begin, finish in sorted(errands):
        # It sets off with six tenths of a second to go, and is there a moment before it acts.
        legs += [(max(free, at - 0.65), at - 0.05, place, begin), (at, at + lasting, begin, finish)]
        free, place = at + lasting, finish
    return legs + [(free + 0.6, free + 1.2, place, REST)]


LEGS = pointer_legs()


def pointer(time):
    """Where the pointer is, on a whole pixel."""
    place = REST
    for start, stop, begin, finish in LEGS:
        if time >= start:
            place = motion.lerp(begin, finish, motion.smoothstep(start, stop, time) if stop > start else 1)
    return round(place[0]), round(place[1])


def drums(time):
    """How loud the kick, the snare and the hat still are: one on every beat, every other, and between them."""
    beat = 60 / TEMPO
    kick = motion.decay(time % beat, 1 / 9)
    snare = motion.decay(time % beat, 1 / 11) if time // beat % 2 else 0
    return kick, snare, motion.decay((time + beat / 2) % beat, 1 / 16)


def spectrum(time):
    """How high each bar is driven, in rows: the kick moves the left ones, the snare the middle, the hat the right."""
    kick, snare, hat = drums(time)
    column = np.arange(BARS)
    along = column / (BARS - 1)
    eighth = motion.step_index(time, frequency=TEMPO / 30)
    low = 0.56 + 0.44 * kick * (1 - 1.2 * along) + 0.2 * motion.random((column // 3, eighth), seed="low")
    middle = 0.44 + 0.34 * snare + 0.3 * motion.random((column, eighth), seed="middle") * (1 - 0.4 * along)
    high = 0.26 + 0.52 * hat * (0.6 + 0.4 * along) + 0.24 * snare
    level = np.where(column < 5, low, np.where(column < 13, middle, high))
    grain = motion.random((column, motion.step_index(time, frequency=30)), 0.86, 1.14, seed="grain")
    return ROWS * np.clip(level * grain, 0, 1)


def wave(time):
    """The row the sound is on in each of 76 columns: a bass that swells with the kick, a lead, and the hat's hiss."""
    kick, _, hat = drums(time)
    column = np.arange(76)
    along = column / 75
    hiss = motion.random((column, motion.step_index(time, frequency=30)), -1, 1, seed="hiss")
    sound = (0.62 * (0.35 + 0.65 * kick) * np.sin(2 * np.pi * (1.7 * along + 0.37 * time))
             + 0.24 * np.sin(2 * np.pi * (6.3 * along + 1.9 * time)) + 0.14 * hat * hiss)
    return np.rint(np.clip(8 - 7.5 * sound, 0, 15))


def curve(bands):
    """The row of the graph a Catmull-Rom curve through the bands is on in each of its 111 columns."""
    along = np.linspace(0, len(bands) - 1, 111)
    index = np.minimum(along.astype(int), len(bands) - 2)
    through = along - index
    before, start, end, after = np.pad(bands, 1, mode="edge")[index + np.arange(4)[:, None]]
    value = start + through * (end - before + through * (2 * before - 5 * start + 4 * end - after
                                                   + through * (3 * start - before - 3 * end + after))) / 2
    return np.clip(np.rint(8 - 7.5 * value), 0, 16)


TITLE = spelled(f"{PLAYING + 1}. {TRACKS[PLAYING][0]} ({minutes(TRACKS[PLAYING][1])})  ***  ")


@sketch(size=(WIDTH * PIXEL, HEIGHT * PIXEL), capture_at=7.4, tags=("Interfaces/Desktop",))
class WinampBase:
    def setup(self):
        self.still = np.zeros((HEIGHT, WIDTH, 3), np.uint8)
        screen = Screen(self.still)
        draw_desktop(screen)
        draw_player(screen.part(*PLAYER))
        draw_equalizer(screen.part(*EQUALIZER))
        draw_playlist(screen.part(*PLAYLIST))
        self.bars, self.caps, self.falling = np.zeros((3, BARS))  # in rows, and rows a second

    def update(self):
        delta = self.context.clock.delta
        self.bars = np.maximum(spectrum(self.context.clock.time), self.bars - 40 * delta)
        self.falling = np.where(self.bars >= self.caps, 0, self.falling + 30 * delta)
        self.caps = np.maximum(self.bars, self.caps - self.falling * delta)

    def draw(self):
        time = self.context.clock.time
        screen = Screen(self.still.copy())
        played = (START + time) % TRACKS[PLAYING][1]
        gains = [gain(fader, time) for fader in range(len(FADERS))]
        self.draw_playing(screen.part(*PLAYER), time, played)
        self.draw_faders(screen.part(*EQUALIZER), gains)
        screen.part(*PLAYLIST).write(f"{minutes(int(played)):>5}", 187, 330, "list")
        screen.draw("cursor", *pointer(time))
        return image(io.image(screen.pixels), image_rendering="pixelated")

    def draw_playing(self, window, time, played):
        clock = f"{int(played) // 60:2}{int(played) % 60:02}"
        for x, digit in zip((48, 60, 78, 90), clock):
            if digit != " ":
                window.stamp(DIGITS[int(digit)], x, 26, "lit")

        shift = int(TITLE_SPEED * max(0, time - 1))
        window.stamp(np.roll(TITLE, -shift, axis=1)[:, :154], 111, 27, "lit")

        x = 16 + round(219 * played / TRACKS[PLAYING][1])
        window.rect(x, 72, 29, 10, "key")
        window.edge(x, 72, 29, 10, "key-light", "key-deep")
        window.rect(x + 1, 80, 27, 1, "key-shadow")
        window.rect(x + 13, 74, 1, 6, "key-shadow")
        window.rect(x + 15, 74, 1, 6, "key-light")

        view = window.part(24, 43, 76, ROWS)
        if TRACE[0] <= time < TRACE[1]:
            view.trace(wave(time), TRACE_COLORS[np.minimum(4, abs(np.arange(ROWS) - 8) // 2)])
            return
        for index, (bar, cap) in enumerate(zip(np.rint(self.bars).astype(int), np.rint(self.caps).astype(int))):
            view.rect(4 * index, ROWS - bar, 3, bar, BAR_COLORS[ROWS - bar:, None])
            if cap:
                view.rect(4 * index, max(0, ROWS - 1 - cap), 3, 1, CAP_COLOR)

    def draw_faders(self, window, gains):
        graph = window.part(87, 18, 111, 17)
        graph.rect(0, 8 - round(7 * gains[0]), 111, 1, "preamp")
        graph.trace(curve(gains[1:]), BAR_COLORS[np.arange(17) * 15 // 16])
        for left, gain in zip(FADERS, gains):
            window.rect(left + 6, 40, 3, 59, FADER_COLORS[round((1 - gain) / 2 * 5)])
            top = 39 + thumb(gain)
            window.rect(left + 1, top, 12, 11, "key")
            window.edge(left + 1, top, 12, 11, "key-light", "key-deep")
            window.rect(left + 3, top + 5, 8, 1, "key-shadow")
