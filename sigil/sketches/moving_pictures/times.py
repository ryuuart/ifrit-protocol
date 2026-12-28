"""A frame is a length of time: how long the shutter is open, in what order frames come, how long each stands, how often one is taken, and where a film joins."""

from functools import cache
from math import floor
from random import Random

import numpy as np

from sigil import Graphics, Image, kit
from sigil.elements import Element, box, row, text
from sigil.io import image as picture, save as save_image
from sigil.plot import dots, label, rules
from sigil.signals import computed
from sigil.video import Video

from . import darter, films
from .films import BEATS, FINE, FRAMES
from .look import ASH, HAIR, INK, NIGHT, RED, light, numbers, pen, screen, shown, still, taken

SECONDS = FINE / 60                             # of the fine film to a beat
MIDDLE = 0.27                                   # the moment of a beat that a shutter is open about: a fore wing at its fastest
OPEN = (0, 960, 320, 160, 80)                   # one over how many seconds a shutter is open; 0 for no time at all
TAKEN = 60                                      # moments that one exposure is the mean of


@cache
def exposed(over: int, in_light: bool = True) -> Image:
    """What a film that is open so long has: the mean of the light that fell in that time, or of the numbers a screen shows it by."""
    path = films.kept(f"open_{over}_{'light' if in_light else 'numbers'}.png", "darter.py", films.shot, films.fine, exposed)
    if not path.exists():
        film = Video(films.fine())
        long = BEATS / over if over else 0
        total = 0
        moments = [MIDDLE + long * ((step + 0.5) / TAKEN - 0.5) for step in range(TAKEN)] if over else [MIDDLE]
        for moment in moments:
            seen = numbers(still(film.frame(moment * SECONDS), 640, 360))[..., :3]
            total = total + (light(seen) if in_light else seen)
        mean = total / len(moments)
        save_image(picture(screen(mean) if in_light else mean), path)
    return picture(path)


def speeds(over: int) -> tuple[float, float]:
    """How fast the mark near the tip goes as a shutter opens and as it shuts, as shares of its fastest."""
    along = np.linspace(0, 1, 961)
    speed = np.abs(np.gradient([height(at) for at in along]))
    return tuple(np.interp([MIDDLE - BEATS / over / 2, MIDDLE + BEATS / over / 2], along, speed) / speed.max())


def lines(rise: float) -> float:
    """A length in the scene, where the body is, in lines of a picture that has 720."""
    return rise * films.HIGH / 2 / np.tan(np.radians(darter.VIEW) / 2) / np.linalg.norm(np.array(darter.EYE) - darter.TARGET)


def shutter() -> Element:
    opens, shuts = speeds(160)
    sinks = lines(darter.carried(MIDDLE - BEATS / 160)[0] - darter.carried(MIDDLE + BEATS / 160)[0])
    said = {0: ("No time at all", "The wing as it is at one moment, which no camera has seen."), 960: ("1/960 s", "A twenty-fourth of a beat: this is a frame of the film, if its shutter never shut."),
            320: ("1/320 s", "An eighth, all of it near full speed. The veins are gone, and the edges are where the shutter opened and shut."),
            160: ("1/160 s", f"A quarter, its fastest at the middle: at {opens:.0%} of that speed as it opens and {shuts:.0%} as it shuts, so no edge is sharp."),
            80: ("1/80 s", f"Half a beat, from rest at the top to rest beneath. The wing is a veil, thickest where it stood. The body sank {sinks:.0f} of 720 lines, and is soft too.")}
    figures = [kit.figure(shown(exposed(over), 196, 147), label=name, caption=caption) for over, (name, caption) in said.items()]
    figures.append(kit.figure(shown(exposed(80, False), 196, 147), label="1/80 s, not in light",
                              caption="The mean of the numbers of a screen in place of the light they stand for. The veil is darker than any film would have it. Layers laid one on another at a share each come out so."))
    return kit.comparison(*figures)


ORDER = [*range(0, FRAMES, 2)]
SHUFFLED = Random(4).sample(ORDER, len(ORDER))


def order(time) -> Element:
    moments = {place: taken(films.one_beat(), place / FRAMES) for place in ORDER}

    def one(name, places, caption):
        cells = [shown(moments[place], 91, 60, fit="contain") for place in places]
        return row(shown(computed(lambda: moments[places[floor(time() * 12) % 12]]), 128, 88, fit="contain"),
                   box(text(name, classes="label"), row(*cells, gap=4), text(caption, classes="caption"), gap=5), gap=12)

    return box(one("In order", ORDER, "Down with the leading edge first, then over, and up."),
               one("The other way", ORDER[::-1], "Still a beat, but the wing turns over before it gets to the end, and pushes the insect down. A film run backward is of something that never flew."),
               one("Shuffled", SHUFFLED, "The same twelve good pictures, and no beat at all."), gap=12)


def height(beat: float) -> float:
    """How high the mark on the near fore wing is on the picture, in units of a picture 1280 wide."""
    return films.HIGH - darter.seen(darter.tips(beat)[:1], films.WIDE, films.HIGH)[0][1]


def held(time) -> Element:
    """The film on ones, on twos and on threes, and on a screen that is drawn sixty times a second."""
    film = Video(films.beat()[1], loop=True)
    rules_ = {
        "On ones": (lambda t: floor(t * 24 + 1e-6), "Twenty-four pictures a second, each for 42 ms."),
        "On twos": (lambda t: floor(t * 12 + 1e-6) * 2, "Twelve, each for two frames, as most drawn films are."),
        "On threes": (lambda t: floor(t * 8 + 1e-6) * 3, "Eight. The top of the stroke is only seen where a picture happens to fall on it."),
        "24 on a screen of 60": (lambda t: floor(floor(t * 60 + 1e-6) * 24 / 60 + 1e-6), "Two and a half refreshes each: so three, two, three, two, which is 50 ms and then 33. It is the unevenness that is seen."),
    }

    def one(name, which, caption):
        fine = np.linspace(0, 1, 481)
        true, late = np.array([height(t) for t in fine]), np.array([height(which(t) / 24) for t in fine])
        widest = np.abs(true - late).max()
        low, high = true.min() - 20, true.max() + 20

        def draw(graphics: Graphics):
            across, up = lambda t: t * graphics.width, lambda value: graphics.height - 14 - (graphics.height - 16) * (value - low) / (high - low)
            graphics.no_fill()
            graphics.stroke(ASH)
            graphics.stroke_width(1)
            graphics.polygon([(across(t), up(value)) for t, value in zip(fine, true)], closed=False)
            graphics.stroke(RED)
            graphics.stroke_width(1.6)
            graphics.polygon([(across(t), up(value)) for t, value in zip(fine, late)], closed=False)
            graphics.no_stroke()
            begun = 0
            for step in range(1, 481):
                if step == 480 or which(step / 480) != which(begun / 480):
                    graphics.fill(INK)
                    graphics.rect(round(across(begun / 480)), graphics.height - 9, round(across(step / 480)) - round(across(begun / 480)) - 1, 9)
                    begun = step
            graphics.fill(RED)
            graphics.rect(round(across(time() % 1)), 0, 1.5, graphics.height)

        return kit.figure(shown(computed(lambda: film.frame(which(time()) / 24)), 305, 146, fit="contain"), pen(draw, 305, 104), label=name,
                          caption=f"{caption} At its worst the tip is {widest:.0f} of 720 lines from where it should be.")

    return kit.comparison(*(one(name, *said) for name, said in rules_.items()))


CAMERAS = 24, 40, 41, 960


def seen_beats(rate: float) -> float:
    """How many beats a second there seem to be to a camera of this rate: the least that would give the same frames."""
    return BEATS - round(BEATS / rate) * rate


def sampled(time) -> Element:
    film = Video(films.fine(), loop=True)

    def one(rate, caption):
        # The body comes round in two beats, and so does the film.
        at = lambda frame: (frame * BEATS / rate) % 2 * SECONDS
        cells = [shown(taken(films.fine(), at(frame)), 47, 63) for frame in range(4)]
        return box(shown(computed(lambda: film.frame(at(floor(time() * 24)))), 200, 150), row(*cells, gap=4), text(f"{rate} a second", classes="label"), text(caption, classes="caption"), width=200, gap=5, flex_shrink=0)

    jumps = lines(darter.carried(0)[0] - darter.carried(1)[0])
    players = [one(24, "The wing is caught at 0, ⅔ and ⅓ of a beat, and goes backward. So does the body, in six frames."),
               one(40, f"Once a beat, so the wings stand. The body comes round in two, and jumps {jumps:.0f} of 720 lines down and up again, frame by frame."),
               one(41, "A little too soon each time: the wings crawl backward, one beat in 41 frames, and the body jumps as at 40."), one(960, "Twenty-four to a beat. This is the film of this sheet, played forty times slower.")]
    rates = np.concatenate([np.linspace(20.01, 26.6, 60), [np.nan], np.linspace(26.7, 79.9, 200), [np.nan], np.linspace(80.1, 160, 80)])
    points = [(rate, None if np.isnan(rate) else seen_beats(rate)) for rate in rates]
    curve = kit.chart(points, rules(y=0, stroke=INK), dots([(rate, seen_beats(rate)) for rate in CAMERAS[:3]], radius=4, fill=RED),
                      label("24: −8", 24, -8, offset=(-14, 22)), label("40: none. 41: −1", 41, 0, offset=(52, -10)),
                      x=(12, 160), x_ticks={24: "24", 40: "40", 80: "80", 120: "120", 160: "160 a second"}, y_ticks=(-40, -20, 0, 20, 40), height=150)
    return row(*players, box(row(kit.numeral("−8", color=kit.PALETTE.foreground, font_size=112, caption="beats a second", width=150, flex_shrink=0),
                                 text("are seen by a camera of 24 frames a second where there are 40. Beneath, the beats seen against how often a picture is taken. Under eighty a second there is not one picture for each half beat, and what is seen is not what is there. Nothing is wrong with the camera or the screen.",
                                      classes="caption", flex_grow=1, flex_basis=0), gap=16, align_items="center"),
                             curve, gap=8, flex_grow=1), gap=16)


def join(time) -> Element:
    """The frame before a film comes round laid on the frame after, and how high the body is on either side of that."""
    film = Video(films.beat()[1])
    whole = Video(films.beat()[0])
    cuts = {
        "Cut at 24": ([*range(24)], "The wings go on as they should. The body rises and sinks once in two beats, so it leaps up where the film joins."),
        "Cut at 48": ([*range(48)], "Everything has come round, and the last frame is one step before the first."),
        "Cut at 48, with the first again": ([*range(48), 0], "It looks right at rest: the last picture is the first. But one picture stands twice as long, once every round."),
    }

    def rise(frame):
        return darter.carried(frame / FRAMES)[0]

    def one(name, frames, caption):
        def both(graphics: Graphics):
            wide = 1000
            for at, share in ((frames[-1], 0.55), (frames[0], 0.8)):
                with graphics.layer(blend_mode="plus-lighter", opacity=share):
                    graphics.image(whole.frame(at / FRAMES), -345, -190, wide, wide * 9 / 16)

        def heights(graphics: Graphics):
            count = 9
            around = [frames[(place - count) % len(frames)] for place in range(2 * count)]
            across, up = lambda place: (place + 0.5) / (2 * count) * graphics.width, lambda frame: graphics.height / 2 - rise(frame) * 105
            graphics.no_stroke()
            graphics.fill(HAIR)
            graphics.rect(round(graphics.width / 2), 0, 1, graphics.height)
            for place, frame in enumerate(around):
                graphics.fill(RED if place in (count - 1, count) else INK)
                graphics.circle(across(place), up(frame), 3)

        off = lines(abs(rise(frames[-1]) - rise(frames[0])))
        return kit.figure(row(pen(both, 268, 142, background=NIGHT), box(shown(computed(lambda: film.frame(frames[floor(time() * FRAMES) % len(frames)] / FRAMES)), 134, 75), pen(heights, 134, 59), gap=8), gap=8),
                          label=name, caption=f"{caption} Across the join the body goes {off:.0f} of 720 lines." if off >= 0.5 else f"{caption} Across the join the body does not move.")

    return kit.comparison(*(one(name, *said) for name, said in cuts.items()))
