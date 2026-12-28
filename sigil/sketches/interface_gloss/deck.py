"""The player: one program, open in six windows at once, each of which it cuts out of the pictures of the skin that window wears.

It draws a window with one verb, a rectangle of a picture laid at a place of
the window, by the two tables of ``skeleton``. It knows no colour and the name
of no skin: a window that is given another skin cuts the same rectangles out of
other pictures, and nothing else about it changes.

The windows share all that the program is: what it plays and how far it is,
its sliders and its switches, and the key that is held. So a key pressed in
one is down in all. Only the view of the sound is a window's own.

There is no sound. What the bars show is worked out from the clock and from
which piece is playing.
"""

from collections.abc import Callable
from math import pi, sin

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from sigil import Frame, Graphics, io, motion, use_frame
from sigil.elements import Element, box, canvas
from sigil.signals import computed, signal

from interface_gloss.controls import Dress, Hand
from interface_gloss.desk import FLOOR, Desk, Window
from interface_gloss.desk import WIDTH as SCREEN
from interface_gloss.lights import PIXEL
from interface_gloss.skeleton import (CELLS, CLOCK, CUTS, DIGIT, DIGITS, FRAME, HANDLE, HEIGHT, KEYS, LETTER, LEVELS, LIST_HEIGHT, PAGE, RATE, RUNNING, RUNS,
                                      STRIP, THUMBS, TITLE, VIEW, WIDTH, Cut)
from interface_gloss.skin import Skin

TRACKS = [("Fog signal, three seconds in every thirty", 282), ("Halyards in a marina at night", 197), ("Bilge pump and wireless", 341),
          ("Slack water, no wind", 264), ("The last ferry goes astern", 158)]
START = 203.0                                   # how far into the first of them the sketch begins, in seconds
STEP = 0.22                                     # how long the title stands before it goes on by a letter
BARS, ROWS = 19, 16
LINE = 12                                       # how high a line of the list is, of which every entry has two


def minutes(seconds: float) -> str:
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


class Program:
    """What the player is doing, which every window of it shows."""

    def __init__(self, skins: list[Skin], time):
        self.time, self.skins = time, {skin.name: skin for skin in skins}
        self.worn = signal(tuple(self.skins))                       # what each window wears, the large one first
        self.state, self.at, self.track = signal("playing"), signal(START), signal(0)
        self.shares = {"position": computed(lambda: self.at() / self.length()), "volume": signal(0.72), "balance": signal(0.5)}
        self.on = {name: signal(name in ("repeat", "equaliser", "list")) for name in ("shuffle", "repeat", "equaliser", "list")}
        self.doubled, self.held, self.sought = signal(True), signal(None), signal(None)
        self.levels, self.caps, falling = signal(np.zeros(BARS)), signal(np.zeros(BARS)), np.zeros(BARS)

        @use_frame(time_step=1 / 60)
        def runs(frame: Frame):
            if self.state.peek() == "paused":
                return
            driven = self.sound(self.at.peek()) if self.state.peek() == "playing" else np.zeros(BARS)
            if self.state.peek() == "playing" and self.held.peek() != "position":
                self.at.set(self.at.peek() + frame.delta)
                if self.at.peek() >= self.length():
                    if self.track.peek() == len(TRACKS) - 1 and not self.on["repeat"].peek():
                        self.state.set("stopped")
                    self.goes(1)
            # A bar rises at once and falls slowly; the cap that it threw up falls slower still, and faster as it goes.
            levels = np.maximum(driven, self.levels.peek() - 38 * frame.delta)
            falling[:] = np.where(levels >= self.caps.peek(), 0, falling + 26 * frame.delta)
            self.caps.set(np.maximum(levels, self.caps.peek() - falling * frame.delta))
            self.levels.set(np.maximum(levels, 0))

        self.pictures = {False: computed(self.bars), True: computed(self.trace)}

    def length(self) -> int:
        return TRACKS[self.track()][1]

    def wears(self, place: int) -> Skin:
        return self.skins[self.worn()[place]]

    def dressed(self, name: str):
        """Puts a dress on the large window. The window that wore it takes the one that comes off, so all are always there."""
        worn = list(self.worn.peek())
        other = worn.index(name)
        worn[0], worn[other] = worn[other], worn[0]
        self.worn.set(tuple(worn))

    def goes(self, by: int):
        """On to another piece, or, with shuffle on, to one that is not the next."""
        count = len(TRACKS)
        self.track.set((self.track.peek() + by * (2 if self.on["shuffle"].peek() else 1)) % count)
        self.at.set(0.0)

    def let_go(self, name: str):
        """What a key does once it is let go over itself."""
        if name in ("previous", "next"):
            self.goes(1 if name == "next" else -1)
        elif name == "eject":
            self.track.set(0)
            self.at.set(0.0)
        elif name == "stop":
            self.state.set("stopped")
            self.at.set(0.0)
        elif name == "play" or (name == "pause" and self.state.peek() == "paused"):
            self.state.set("playing")
        elif name == "pause" and self.state.peek() == "playing":
            self.state.set("paused")
        elif name in self.on:
            self.on[name].set(not self.on[name].peek())
        elif name == "D":
            self.doubled.set(not self.doubled.peek())

    def slid(self, name: str, across: float):
        """A slider is told where along its run the middle of its thumb is to be."""
        cut = THUMBS[name]
        share = min(max((across - cut.lands[0] - cut.width / 2) / RUNS[name], 0.0), 1.0)
        if name != "position":
            self.shares[name].set(0.5 if name == "balance" and abs(share - 0.5) < 0.06 else share)
        elif self.state.peek() != "stopped":
            self.sought.set(share)
            self.at.set(min(share * self.length(), self.length() - 1.0))

    def words(self) -> str:
        """The title, or what a slider says while it is held."""
        held = self.held()
        if held == "volume":
            return f"volume: {100 * self.shares['volume']():.0f}%"
        if held == "balance":
            aside = round(200 * (self.shares["balance"]() - 0.5))
            return f"balance: {abs(aside)}% {'left' if aside < 0 else 'right'}" if aside else "balance: center"
        if held == "position" and self.state() != "stopped":
            return f"seek to: {minutes(self.at())}/{minutes(self.length())} ({100 * self.at() / self.length():.0f}%)"
        words = f"{self.track() + 1}. {TRACKS[self.track()][0]} ({minutes(self.length())})".lower()
        if len(words) <= TITLE[2]:
            return words
        words += "  ***  "
        shift = int(self.time() / STEP - 27) % len(words)           # so that the name stands whole by the time the drawn pointer is on a key
        return (words[shift:] + words[:shift])[:TITLE[2]]

    def sound(self, now: float) -> np.ndarray:
        """How high each bar is driven, in rows: a swell of the sea in all of them, a horn low down, and what rattles high up."""
        track = self.track.peek()
        column = np.arange(BARS)
        along = column / (BARS - 1)
        horn = motion.smoothstep(0.0, 0.25, now % 3.6) * (1 - motion.smoothstep(1.7, 2.2, now % 3.6))
        beat = motion.decay(now * (1.6 + 0.13 * track) % 1.0, 1 / 5)
        swell = 0.5 + 0.5 * sin(2 * pi * now / 7.3)
        low = (0.42 + 0.5 * horn) * np.exp(-((along - 0.16 - 0.05 * track) / 0.20) ** 2)
        high = 0.26 * beat * np.exp(-((along - 0.72) / 0.22) ** 2)
        hiss = (0.20 + 0.16 * swell) * (1 - 0.45 * along)
        grain = motion.random((column, motion.step_index(now, frequency=16)), 0.55, 1.35, seed=f"hiss {track}")
        return ROWS * np.clip((low + high + hiss) * grain, 0, 1)

    def bars(self) -> np.ndarray:
        """The view as the numbers of its colours: 0 is its ground, 1 the dots on it, then one for each row of a bar, and 23 for the caps."""
        view = np.zeros((ROWS, VIEW[2]), np.uint8)
        view[1::2, 1::2] = 1
        for bar, (level, cap) in enumerate(zip(np.rint(self.levels()).astype(int), np.rint(self.caps()).astype(int))):
            left = 4 * bar
            view[ROWS - level:, left:left + 3] = np.arange(ROWS - level, ROWS)[:, None] + 2
            if cap:
                view[max(0, ROWS - 1 - cap), left:left + 3] = 23
        return view

    def trace(self) -> np.ndarray:
        """The same place with the sound as a line, 18 to 22 by how far it is from the middle."""
        view = np.zeros((ROWS, VIEW[2]), np.uint8)
        view[1::2, 1::2] = 1
        now, loud = self.at(), float(np.max(self.levels())) / ROWS
        column = np.arange(VIEW[2]) / VIEW[2]
        wave = 0.62 * np.sin(2 * pi * (2.2 * column + 1.3 * now)) + 0.26 * np.sin(2 * pi * (6.1 * column - 2.1 * now)) + 0.12 * np.sin(2 * pi * (17 * column + 5 * now))
        rows = np.rint(7.5 - 7.5 * loud * wave).astype(int)
        before = np.concatenate((rows[:1], rows[:-1]))
        row = np.arange(ROWS)[:, None]
        line = (row >= np.minimum(rows, before)) & (row <= np.maximum(rows, before))
        return np.where(line, 18 + np.minimum(np.abs(row - 7) * 5 // ROWS * 2, 4), view).astype(np.uint8)


def lay(pen: Graphics, skin: Skin, cut: Cut, form: int = 0, along: int = 0):
    """The one verb. A picture that ends above a piece has it not."""
    x, y = cut.forms[form]
    if y + cut.height <= skin.sheets[cut.file].shape[0]:
        pen.image(skin.pictures[cut.file], cut.lands[0] + along, cut.lands[1], cut.width, cut.height, source_rect=(x, y, cut.width, cut.height), image_rendering="pixelated")


def spell(pen: Graphics, skin: Skin, words: str, x: int, y: int):
    wide, high = LETTER
    for place, letter in enumerate(words):
        pen.image(skin.pictures["text"], x + wide * place, y, wide, high, source_rect=(*CELLS.get(letter, CELLS[" "]), wide, high), image_rendering="pixelated")


def standing(pen: Graphics, program: Program, skin: Skin, lit: bool, doubled: bool):
    """All of a window that waits to be pressed. Its D is lit for as long as it is doubled."""
    held = program.held()
    pen.image(skin.pictures["main"], 0, 0, WIDTH, HEIGHT, image_rendering="pixelated")
    lay(pen, skin, CUTS["bar"], 0 if lit else 1)
    for name in "options", "minimise", "shade", "close", *KEYS, "eject":
        lay(pen, skin, CUTS[name], int(name == held))
    letters = list(STRIP)                                           # there is a picture for each of them lit, and none for two at once
    shown = held if held in letters else "D" if doubled else None
    lay(pen, skin, CUTS["strip"], 1 + letters.index(shown) if shown else 0)
    for name, switch in program.on.items():
        lay(pen, skin, CUTS[name], 2 * switch() + (name == held))
    for name in "volume", "balance":
        share = program.shares[name]()
        level = share if name == "volume" else abs(2 * share - 1)   # of balance the ground says how far it is from the middle, and not to which side
        lay(pen, skin, CUTS[name], round(level * (LEVELS - 1)))
        lay(pen, skin, THUMBS[name], int(name == held), round(share * RUNS[name]))
    lay(pen, skin, CUTS["state"], ("playing", "paused", "stopped").index(program.state()))
    lay(pen, skin, CUTS["mono"], 1)
    lay(pen, skin, CUTS["stereo"], int(program.state() == "stopped"))


def running(pen: Graphics, program: Program, skin: Skin, traced: bool):
    """All that goes by the clock."""
    spell(pen, skin, program.words(), *TITLE[:2])
    view = program.pictures[traced]()
    pen.image(io.image(skin.view[view]), *VIEW, image_rendering="pixelated")
    if program.state() == "stopped":                                # no digits and no slider: the window's own picture is seen there
        return
    spell(pen, skin, "128", *RATE)
    spell(pen, skin, "44", *CLOCK)
    if program.state() == "playing" or program.time() % 2 < 1:
        now = int(program.at())
        for (x, y), digit in zip(DIGITS, f"{now // 60:02d}{now % 60:02d}"):
            pen.image(skin.pictures["numbers"], x, y, *DIGIT, source_rect=(DIGIT[0] * int(digit), 0, *DIGIT), image_rendering="pixelated")
    lay(pen, skin, CUTS["position"])
    lay(pen, skin, THUMBS["position"], int(program.held() == "position"), round(program.shares["position"]() * RUNS["position"]))


def found(x: float, y: float) -> str | None:
    """Which piece a pixel of the window is on. The program asks the same rectangles for this."""
    for name in "options", "minimise", "shade", "close", "equaliser", "list", *KEYS, "eject", "shuffle", "repeat", "position", "volume", "balance":
        cut = CUTS[name]
        if 0 <= x - cut.lands[0] < cut.width and 0 <= y - cut.lands[1] < cut.height:
            return name
    left, top = CUTS["strip"].lands
    if left <= x < left + CUTS["strip"].width:
        return next((letter for letter, (down, high) in STRIP.items() if down <= y - top < down + high), None)
    if VIEW[0] <= x < VIEW[0] + VIEW[2] and VIEW[1] <= y < VIEW[1] + VIEW[3]:
        return "view"
    return "bar" if y < CUTS["bar"].height else None


class Docked(Window):
    """A window that stands on whole pixels of the time, and keeps to the edge of another that it is brought to."""

    def __init__(self, desk: Desk, name: str, x: float, y: float, width: float, height: float, others: list):
        super().__init__(desk, name, x, y, width, height)
        self.others, self.free = others, (x, y)
        others.append(self)
        self.x, self.y = computed(lambda: self.at()[0]), computed(lambda: self.at()[1])
        self.zoom, self.shown = signal(1), signal(True)

    def size(self) -> tuple[float, float]:
        return self.width * self.zoom.peek(), self.height * self.zoom.peek()

    def carried(self, x, y, dx, dy):
        self.free = self.free[0] + dx, self.free[1] + dy
        wide, high = self.size()
        # Half a unit is a pixel of the screen where it has two to the unit, and the pixels of the time are whole ones of those.
        self.at.set(self.kept(*(round(2 * place) / 2 for place in self.free), wide, high))
        self.raised()

    def kept(self, x, y, wide, high) -> tuple[float, float]:
        """The place itself, or where the window meets another within ten units of it, on the desktop."""
        near = 10
        for other in self.others:
            (left, top), (width, height) = other.at.peek(), other.size()
            if other is self or not other.shown.peek() or x > left + width + near or left > x + wide + near or y > top + height + near or top > y + high + near:
                continue
            for goal in left + width, left - wide, left, left + width - wide:
                if abs(x - goal) < near:
                    x = goal
                    break
            for goal in top + height, top - high, top, top + height - high:
                if abs(y - goal) < near:
                    y = goal
                    break
        return min(max(x, 24), SCREEN - 24 - wide), min(max(y, 24), FLOOR - high)

    def moved(self, x: float, y: float):
        self.free = x, y
        self.at.set((x, y))


def canvases(window: Docked, *drawn: Callable) -> list[Element]:
    """Canvases over all of a window, whose unit is a pixel of the time.

    An element stands on whole units, and a window of the time may begin at
    half of one, so what is left of its place is given to the pen.
    """
    def one(draw):
        def on(pen: Graphics):
            x, y = window.at()
            pen.translate(x % 1, y % 1)
            pen.scale(PIXEL * window.zoom())
            draw(pen)
        return canvas(on, position="absolute", inset=0)
    return [one(draw) for draw in drawn]


def hears(element: Element, window: Docked, hand: Hand, there: Callable = lambda x, y: True) -> Element:
    """A pointer works the window where it is there. Where it was cut away the press goes on to what lies behind."""
    window.desk.dresses[window.name].hands[element] = hand

    def inside(event):
        return event.has_pointer_capture() or there(*element.to_local(event.x, event.y))

    def press(event):
        if inside(event):
            event.stop_propagation()
            event.set_pointer_capture()
            window.raised()
            hand.press(event.x, event.y)

    def move(event):
        if inside(event):
            event.stop_propagation()
            if event.has_pointer_capture():
                hand.move(event.x, event.y, event.movement_x, event.movement_y)

    def release(event):
        if event.has_pointer_capture():
            event.stop_propagation()
            hand.release()

    element.on_pointer_down, element.on_pointer_move, element.on_pointer_up = press, move, release
    return element


class Typed(Dress):
    """The five keys in the lowest row of a keyboard are the five of the player, while a window of it is in use."""

    def __init__(self, program: Program):
        super().__init__(finishes={})
        self.program = program

    def key(self, name: str, pressed: bool):
        meant = dict(zip("zxcvb", KEYS)).get(name.lower())
        if meant and pressed:
            self.program.held.set(meant)
        elif meant and self.program.held.peek() == meant:
            self.program.held.set(None)
            self.program.let_go(meant)


def player(desk: Desk, program: Program, place: int, x: float, y: float, others: list, zoom: int = 1, traced: bool = False) -> Docked:
    """One window of the program. ``place`` says which of the dresses it wears."""
    window = Docked(desk, f"player {place}", x, y, WIDTH * PIXEL, HEIGHT * PIXEL, others)
    window.zoom.set(zoom)
    desk.dresses[window.name] = Typed(program)
    scope, hold = signal(traced), {"name": None}
    element = box(*canvases(window, lambda pen: standing(pen, program, program.wears(place), bool(window.awake()), window.zoom() == 2),
                            lambda pen: running(pen, program, program.wears(place), scope())),
                  position="absolute", left=computed(lambda: int(window.x())), top=computed(lambda: int(window.y())),
                  width=computed(lambda: int(window.width * window.zoom()) + 2), height=computed(lambda: int(window.height * window.zoom()) + 2), z_index=window.z)

    def pixel(x, y):
        left, top = window.at.peek()
        size = PIXEL * window.zoom.peek()
        return (x - left) / size, (y - top) / size

    def press(x, y):
        name = found(*pixel(x, y))
        hold.update(name=name, last=(x, y))
        if name == "view":
            scope.set(not scope.peek())
        elif name not in (None, "bar"):
            program.held.set(name)
            if name in RUNS:
                program.slid(name, pixel(x, y)[0])

    def move(x, y, dx, dy):
        name = hold["name"]
        if name == "bar":
            window.carried(x, y, dx, dy)
            for other in window.follows if place == 0 else ():
                other.moved(other.at.peek()[0] + window.at.peek()[0] - hold["at"][0], other.at.peek()[1] + window.at.peek()[1] - hold["at"][1])
            hold["at"] = window.at.peek()
        elif name in RUNS:
            program.slid(name, pixel(x, y)[0])
        elif name not in (None, "view"):
            # A key comes up as the pointer leaves it, and goes down again as it comes back.
            program.held.set(name if found(*pixel(x, y)) == name else None)

    def release():
        name, hold["name"] = hold["name"], None
        if name not in (None, "bar", "view") and program.held.peek() == name:
            program.let_go(name)
        program.held.set(None)

    def pressed(x, y):
        hold["at"] = window.at.peek()
        window.free = window.at.peek()
        press(x, y)

    window.follows = ()
    window.element = hears(element, window, Hand(press=pressed, move=move, release=release),
                           lambda x, y: program.wears(place).there(*(int(each // (PIXEL * window.zoom.peek())) for each in (x - window.at.peek()[0] % 1, y - window.at.peek()[1] % 1))))
    return window


# The list. What it holds is in a face of the system, drawn with no smoothing, in the four colours that the skin says.


def face(names: tuple, longest: str) -> ImageFont.FreeTypeFont:
    """The first of these faces that there is, eleven pixels high, or ten where the longest line would not go in."""
    for name in names:
        try:
            sizes = [ImageFont.truetype(name, size, layout_engine=ImageFont.Layout.BASIC) for size in (11, 10)]
        except OSError:
            continue
        return sizes[0] if sizes[0].getlength(longest) <= PAGE[2] - 15 else sizes[1]
    return ImageFont.load_default(11)


ANSWERS = "The keys, sliders and bars answer;", "EQ only lights. There is no sound."


def written(skin: Skin, program: Program, over: str | None):
    """The page of the list as a picture: the name of each skin and what it is made of, the one that is worn on the chosen ground.

    It is a picture because its letters are whole pixels of the window's time, of which each is several of the screen: ``font_smooth``
    has a letter's edge on the pixels of the screen, and would draw these finer than all that is round them.
    """
    plain, current, ground, chosen = skin.listed
    picture = Image.new("RGB", PAGE[2:], ground)
    pen, letters = ImageDraw.Draw(picture), face(skin.face, max((each.made_of for each in program.skins.values()), key=len))
    pen.fontmode = "1"
    for place, (name, made_of) in enumerate([*((each.name, each.made_of) for each in program.skins.values()), ANSWERS]):
        top = 1 + 2 * LINE * place + (3 if name == ANSWERS[0] else 0)
        if name in (skin.name, over):
            pen.rectangle((0, top - 1, PAGE[2], top + 2 * LINE - 2), fill=chosen)
        numbered = name != ANSWERS[0]
        pen.text((3, top - 1), f"{place + 1}. {name}" if numbered else name, fill=current if name == skin.name else plain, font=letters)
        pen.text((15 if numbered else 3, top + LINE - 2), made_of, fill=plain, font=letters)
    return io.image(np.asarray(picture))


def listing(desk: Desk, program: Program, main: Docked, x: float, y: float, others: list) -> Docked:
    """The list, which has one size: only a window that cannot be drawn out was ever doubled."""
    window = Docked(desk, "list", x, y, WIDTH * PIXEL, LIST_HEIGHT * PIXEL, others)
    window.shown = program.on["list"]
    desk.dresses[window.name] = Typed(program)
    over, names = signal(None), tuple(program.skins)
    page = computed(lambda: written(program.wears(0), program, over()))
    main.follows = (window,)

    def drawn(pen: Graphics):
        skin, form = program.wears(0), int(not window.awake())
        for name, places in {"over": (25, 50, 62, 187, 212, 225), "before": range(20, 194, 29), "after": range(20, 194, 29)}.items():
            for at in places:
                cut = FRAME[name]
                moved = cut._replace(lands=(at, 0) if name == "over" else (cut.lands[0], at))
                lay(pen, skin, moved, min(form, len(cut.forms) - 1))
        for name in "left", "title", "right", "foot", "end":
            lay(pen, skin, FRAME[name], min(form, len(FRAME[name].forms) - 1))
        lay(pen, skin, HANDLE)
        pen.image(page(), *PAGE, image_rendering="pixelated")

    def timed(pen: Graphics):
        spell(pen, program.wears(0), f"{minutes(program.at()):>5}" if program.state() != "stopped" else "", *RUNNING)

    element = box(*canvases(window, drawn, timed), position="absolute", left=computed(lambda: int(window.x())), top=computed(lambda: int(window.y())),
                  width=int(window.width) + 2, height=int(window.height) + 2, z_index=window.z,
                  display=computed(lambda: "flex" if program.on["list"]() else "none"))
    state = {"bar": False}

    def under(x, y) -> str | None:
        """The name that a place is on."""
        across, down = (x - window.at.peek()[0]) / PIXEL - PAGE[0], (y - window.at.peek()[1]) / PIXEL - PAGE[1]
        line = int(down // (2 * LINE))
        return names[line] if 0 <= across < PAGE[2] and 0 <= line < len(names) and down >= 0 else None

    def press(x, y):
        window.free = window.at.peek()
        state["bar"] = y - window.at.peek()[1] < 20 * PIXEL
        if under(x, y):
            over.set(under(x, y))

    def release():
        if over.peek():
            program.dressed(over.peek())
        over.set(None)
        state["bar"] = False

    def move(x, y, dx, dy):
        if state["bar"]:
            main.follows = ()                                       # taken by its own bar it leaves the player, until it is docked again
            window.carried(x, y, dx, dy)
            (left, top), (wide, _) = main.at.peek(), main.size()
            if window.at.peek()[0] in (left + wide, left - window.width) or window.at.peek()[1] in (top + main.size()[1], top - window.height):
                main.follows = (window,)
        elif over.peek():
            over.set(under(x, y))

    window.element = hears(element, window, Hand(press=press, move=move, release=release))
    return window


def docked(desk: Desk, time, skins: list[Skin], x: float, y: float, loose: list) -> tuple[Program, list[Docked]]:
    """The block: the player doubled with its list beside it, and three more under the two; and as many ``loose`` ones as there are places for.

    It closes because twice one is two: a doubled player is as high as the
    list, which is twice as high as a player, and with the list as wide as three.
    """
    program, others = Program(skins, time), []
    wide, high = WIDTH * PIXEL, HEIGHT * PIXEL
    main = player(desk, program, 0, x, y, others, zoom=2)
    windows = [main, listing(desk, program, main, x + 2 * wide, y, others)]
    windows += [player(desk, program, 1 + place, x + place * wide, y + 2 * high, others) for place in range(3)]
    windows += [player(desk, program, 4 + place, *at, others, traced=place == 1) for place, at in enumerate(loose)]

    @use_frame
    def sized(frame: Frame):
        """The D of the strip doubles the player, and brings back what was docked to its right side."""
        zoom = 2 if program.doubled.peek() else 1
        before = main.zoom.peek()
        if zoom != before:
            left, top = main.at.peek()
            for other in main.follows:
                if other.at.peek()[0] == left + before * wide:
                    other.moved(left + zoom * wide, other.at.peek()[1])
            main.zoom.set(zoom)

    return program, windows
