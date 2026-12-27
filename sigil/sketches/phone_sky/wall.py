"""How the wall is drawn, and what else a phone, or another wall, may make of the same telling.

``wall`` draws a room, from the sky at the back to the phones at its foot. The
others, ``kites``, ``mist``, ``rain`` and ``lamps``, draw a sky as it was told, so any of them
draws it anywhere the telling is heard.
"""

from collections.abc import Callable, Sequence
from contextlib import nullcontext
from functools import cache
from math import cos, hypot, sin, tau
from random import Random

from sigil import Gradient, Graphics, Path, kit
from sigil.color import mix, with_alpha
from sigil.motion import clamp

from phone_sky.kites import CREAM, DYES, HOUSE, SOOT, Mark, kite, line_to, tails
from phone_sky.qr import QUIET, code, modules
from phone_sky.room import BANDS, BASE_WIND, FADES, HEIGHT, WIDTH, WIPE, Hand, Room

PIECE, PERIOD, STRETCH = 330, 640, 260          # a piece of mist, from one to the next, and the wind over the least that doubles it
SCRAPS, SCRAP_LIFE = 7, 3.4
CLIMBS = 1.8                                    # seconds that the ring of one who has just come takes to climb the string
INVITES = "Scan. Fly one."


def fit(pen: Graphics) -> None:
    """A wall over all the width there is, in its own units."""
    pen.scale(pen.width / WIDTH)


def shown(sky: dict) -> list:
    """The three colours of the evening. Another climbs from the horizon, so each stands at its own share of the way."""
    return [mix(was, now, clamp((sky["since"] / WIPE - late) / 0.5)) for was, now, late in zip(sky["was"], sky["sky"], (0.5, 0.25, 0))]


def air(pen: Graphics, colors: list) -> None:
    """Deep above, pale over the hills, and a narrow band of heat at the horizon, as a block is wiped before it is printed."""
    top, middle, low = colors
    pale = mix(mix(middle, low, 0.4), CREAM, 0.34)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, HEIGHT, [(top, 0), (mix(top, middle, 0.42), 0.16), (middle, 0.4), (pale, 0.66), (mix(pale, low, 0.7), 0.78),
                                               (low, 0.88)]))
    pen.rect(0, 0, WIDTH, HEIGHT)


@cache
def ridge(level: float, rise: float, seed: int) -> Path:
    """A line of low hills, closed at the foot of the wall."""
    chance = Random(seed)
    waves = [(rise / (each + 1), chance.uniform(1.4, 2.4) * (each + 1), chance.uniform(0, tau)) for each in range(4)]
    line = [(x, level - sum(high * (0.5 + 0.5 * sin(tau * many * x / WIDTH / 1.7 + turn)) for high, many, turn in waves)) for x in range(-10, WIDTH + 20, 10)]
    return Path.polygon([(-10, HEIGHT + 10), *line, (WIDTH + 10, HEIGHT + 10)])


def mist(pen: Graphics, sky: dict, rows: range = range(len(BANDS)), alpha: float = 0.62) -> None:
    """Bars with round ends, a longer between two shorter, that wind draws out until they meet."""
    _, middle, low = shown(sky)
    length = PIECE * (1 + max(0, sky["wind"] - BASE_WIND) / STRETCH)
    for row in rows:
        height, speed, y = BANDS[row]
        pieces, at = Path(), (sky["drift"] + speed * sky["time"] + 233 * row) % PERIOD - PERIOD
        while at < WIDTH + length:
            for across, down, long, high in ((0, 0, 1, 1), (0.2, -0.86, 0.52, 0.9), (-0.16, 0.86, 0.44, 0.8)):
                bar, deep = long * length, high * height
                pieces.extend(Path.rounded_rect(at + across * length - bar / 2 + 0.0, y + down * height - deep / 2, bar, deep, deep / 2))
            at += PERIOD
        pale = mix(mix(middle, low, clamp(y / HEIGHT)), CREAM, 0.45)
        pen.no_stroke()
        pen.fill(Gradient.linear(0, y - 1.4 * height, 0, y + 1.4 * height, [(with_alpha(pale, alpha), 0), (with_alpha(pale, 0.4 * alpha), 1)]))
        pen.path(pieces)


def faded(pen: Graphics, share: float):
    """Draws what is inside as faint as a share says, as one. Whole, it is drawn as it is."""
    return nullcontext() if share >= 1 else pen.layer(opacity=share)


def kites(pen: Graphics, sky: dict) -> None:
    """Every hand by its own kite, where it was when this was told."""
    glow = shown(sky)[2]
    for number, form, dye, crest, x, y, height, lean, lift, state in sorted(sky["kites"], key=lambda each: each[6]):
        with pen.state(), faded(pen, clamp(lift / FADES) if state == "gone" else 1):
            pen.translate(x, y)
            kite(pen, Mark(number, form, dye, crest), height, lean, glow=glow)


def rain(pen: Graphics, sky: dict) -> None:
    """Every hand a streak that falls from where its kite is, blown aslant by the wind."""
    pen.stroke_linecap("round")
    slant = 0.5 * sky["wind"] / 100
    for number, _, dye, _, x, y, height, *_ in sky["kites"]:
        pen.stroke(with_alpha(DYES[dye], 0.9))
        for drop in range(9):
            fall = (sky["time"] * 420 + 71 * drop + 37 * number) % 640
            pen.stroke_width(height / 16)
            pen.line(x + slant * (fall - y) + 11 * (drop - 4), fall, x + slant * (fall + 34 - y) + 11 * (drop - 4), fall + 34)


def lamps(pen: Graphics, sky: dict) -> None:
    """Every hand a lamp in one row, as bright as its kite is high."""
    count = len(sky["kites"]) or 1
    for place, (_, _, dye, _, _, y, *_) in enumerate(sorted(sky["kites"], key=lambda each: each[0])):
        x, lit = WIDTH * (place + 0.5) / count, clamp(1.15 - y / 470)
        pen.no_stroke()
        pen.fill(Gradient.radial(x, HEIGHT / 2, 150, [(with_alpha(mix(DYES[dye], CREAM, 0.35), 0.9 * lit), 0), (with_alpha(DYES[dye], 0), 1)]))
        pen.circle(x, HEIGHT / 2, 150)
        pen.fill(mix(SOOT, mix(DYES[dye], CREAM, 0.45), 0.2 + 0.8 * lit))
        pen.circle(x, HEIGHT / 2, 17)


def told(pen: Graphics, sky: dict, drawn: Callable[[Graphics, dict], None] = kites, ground: Callable | None = air) -> None:
    """A telling, drawn by one of the functions above over the air of its evening, or over the dark."""
    with pen.state():
        fit(pen)
        with pen.layer(clip=Path.rect(0, 0, WIDTH, HEIGHT)):
            if drawn in (rain, lamps):
                pen.no_stroke()
                pen.fill(mix(shown(sky)[0], "black", 0.55))
                pen.rect(0, 0, WIDTH, HEIGHT)
            else:
                air(pen, shown(sky))
            drawn(pen, sky)


# The wall.

def handset(pen: Graphics, mark: Mark, x: float, y: float, lit: float, turn: float, glow: object) -> None:
    """A phone held up at the foot of the wall: a small lit screen with the kite that is its own."""
    with pen.state():
        pen.translate(x, y)
        pen.no_stroke()
        if lit > 0:
            pen.fill(Gradient.radial(0, 0, 40, [(with_alpha(mix(glow, CREAM, 0.4), 0.34 * lit), 0), (with_alpha(glow, 0), 1)]))
            pen.circle(0, 0, 40)
        pen.rotate(turn)
        pen.fill("#0b0a0e")
        pen.rect(-10.5, -18, 21, 36, 4)
        pen.fill(mix("#1b1a22", mix(glow, CREAM, 0.72), lit))
        pen.rect(-9, -16.5, 18, 33, 2.8)
        if lit > 0:
            kite(pen, mark, 15, 0, glow=glow)


def scraps(pen: Graphics, room: Room) -> None:
    """Each gust is a handful of paper let go up the string of whoever sent it."""
    owners = {hand.mark.number: hand for hand in room.hands.values()}
    inks = [CREAM, DYES["madder"], DYES["gamboge"], CREAM, DYES["indigo"]]
    pen.no_stroke()
    for at, number in room.gusts[-60:]:
        age, hand = room.time - at, owners[number]
        if not 0 <= age < SCRAP_LIFE:
            continue
        chance = Random(f"{at} {number}")
        for scrap in range(SCRAPS):
            up, stray, size = (age - 0.05 * scrap) * chance.uniform(0.75, 1.15), chance.uniform(-1, 1), chance.uniform(5, 9)
            if up <= 0:
                continue
            risen = min(up, 1.0)
            x = hand.foot[0] + risen * (hand.x - hand.foot[0]) + 26 * stray * up + 0.9 * room.wind * max(0, up - 0.7) ** 1.5
            y = hand.foot[1] + risen * (hand.y - hand.foot[1]) - 34 * max(0, up - 1) + 12 * sin(7 * up + scrap)
            with pen.state():
                pen.translate(x, y)
                pen.rotate(stray * 9 * age + scrap)
                pen.scale(1, 0.35 + 0.65 * abs(cos(6 * age + scrap)))
                pen.fill(with_alpha(inks[scrap % len(inks)], clamp((SCRAP_LIFE - age) / 0.8)))
                pen.polygon([(-size / 2, -size / 2), (size / 2, -size / 3), (size / 3, size / 2)] + [(-size / 2, size / 3)] * (scrap % 2))


def slip(pen: Graphics, words: str, x: float, y: float, side: float, invites: str = "") -> None:
    """The code to scan, on a slip of paper, and under it what whoever passes is asked to do."""
    count = len(modules(words)) + 2 * QUIET
    unit = side / count
    pen.no_stroke()
    pen.fill(kit.PALETTE.background)
    pen.rect(x, y, side, side + (0.13 * side if invites else 0))
    with pen.state():
        pen.translate(x + QUIET * unit, y + QUIET * unit)
        pen.fill(kit.PALETTE.foreground)
        pen.path(code(words, unit))
    if invites:
        pen.fill(kit.PALETTE.foreground)
        pen.text_style(kit.SANS, 0.128 * side, font_weight=700)
        pen.text_align("center")
        pen.text(invites, x + side / 2, y + 1.045 * side)


def string_of(pen: Graphics, room: Room, hand: Hand) -> Path:
    """From a kite down to its phone. One that was let go trails downwind from the kite, and there is less of it as the kite sinks."""
    wind, foot, slack = room.wind, (hand.foot[0], hand.foot[1] - 14), hand.slack
    if hand.state == "gone":
        left = 40 + 90 * seen(hand)
        foot, slack = (hand.x + 0.8 * left + 6 * sin(5 * room.time), hand.y + 0.5 * hand.height + 0.35 * left), 0.5
    return line_to(pen, hand.mark, hand.x, hand.y, hand.height, hand.tilt.value, foot, slack, wind)


def house(pen: Graphics, room: Room, address: str, glow: object, dye: object) -> None:
    """The slip with the code, in its corner. While nobody is here it hangs in the middle of the wall, larger, from a pale kite that is nobody's."""
    up = clamp(room.house.value)
    side = 104 + 146 * up
    x, y = WIDTH - 122 + up * (WIDTH / 2 - 0.5 * side - WIDTH + 122), 18 + up * 282 + 4 * up * sin(0.9 * room.time)
    if up > 0.02:
        mark, (dx, dy), high, lean = Mark(0, HOUSE, "shell", ""), room.house_place(), 60 + 110 * up, 0.16 * sin(room.time)
        at = x + side / 2 + up * dx, y + up * dy
        with faded(pen, clamp(up / 0.3)):
            line_to(pen, mark, *at, high, lean, (x + side / 2, y + 2), 0.05, 0.3 * room.wind)
            tails(pen, mark, *at, high, lean, (0, 0), room.wind, room.time)
            with pen.state():
                pen.translate(*at)
                kite(pen, mark, high, lean, glow=glow, dye=dye)
    slip(pen, address, x, y, side, INVITES)


def seen(hand: Hand) -> float:
    """How plainly a kite is drawn: whole, but for one that was given up, which fades as it sinks."""
    return clamp(hand.lift.value / FADES) if hand.state == "gone" else 1


def wall(pen: Graphics, room: Room, address: str = "", numbers: bool = True) -> None:
    """The whole room: air, hills, mist behind, strings, far kites, mist before them, near kites, phones, paper, and the code."""
    sky = room.sky()
    colors, glow = shown(sky), shown(sky)[2]
    flown = sorted((hand for hand in room.hands.values() if room.flies(hand)), key=lambda hand: hand.height)
    with pen.state():
        fit(pen)
        with pen.layer(clip=Path.rect(0, 0, WIDTH, HEIGHT)):
            air(pen, colors)
            pen.fill(mix(mix(colors[1], colors[0], 0.5), glow, 0.25))
            pen.path(ridge(566, 62, 5))
            mist(pen, sky, range(0, len(BANDS), 2))
            pen.no_stroke()
            pen.fill(mix(colors[0], SOOT, 0.55))
            pen.path(ridge(590, 34, 11))
            strings = {}
            for hand in flown:
                with faded(pen, seen(hand)):
                    strings[hand.token] = string_of(pen, room, hand)
            for place, hand in enumerate(flown):
                if place == len(flown) // 2:
                    mist(pen, sky, range(1, len(BANDS), 2), 0.55)
                with faded(pen, seen(hand)):
                    tails(pen, hand.mark, hand.x, hand.y, hand.height, hand.tilt.value, hand.wake, sky["wind"], room.time)
                    with pen.state():
                        pen.translate(hand.x, hand.y)
                        kite(pen, hand.mark, hand.height, hand.tilt.value, glow=glow)
            if not flown:
                mist(pen, sky, range(1, len(BANDS), 2), 0.55)
            scraps(pen, room)
            for hand in room.hands.values():
                if hand.state == "gone":            # and its phone with it
                    continue
                handset(pen, hand.mark, *hand.foot, 0 if hand.state != "here" else 1, 0.16 * sin(1.7 * hand.mark.number), glow)
                if numbers:
                    pen.fill(with_alpha(CREAM, 0.72 if hand.state == "here" else 0.3))
                    pen.text_style(kit.SANS, 9.5, font_weight=700)
                    pen.text_align("center")
                    pen.text(str(hand.mark.number), hand.foot[0], hand.foot[1] + 29)
                # A ring climbs the string of one who has just come, and one closes round a kite that is asked for.
                pen.no_fill()
                if (age := room.time - hand.arrived) < CLIMBS:
                    x, y, _ = strings[hand.token].point_at_length(strings[hand.token].length() * (1 - age / CLIMBS))
                    pen.stroke([(CREAM, 2.5), (with_alpha(SOOT, 0.35), 5)])
                    pen.circle(x, y, 13)
                if (age := room.time - hand.found) < 4:
                    pen.stroke([(kit.DARK.warm, 3.5), (with_alpha(CREAM, 0.7), 6)])
                    pen.circle(hand.x, hand.y, 0.78 * hand.height + 90 * (1 - clamp(age / 0.4)) ** 2)
            if address:
                house(pen, room, address, glow, mix(CREAM, colors[1], 0.35))


def farthest(hand: Hand | None) -> float:
    """The farthest a kite went from one frame to the next, of the last two seconds."""
    way = [] if hand is None else list(hand.path)
    return max((hypot(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(way, way[1:])), default=0)


def followed(pen: Graphics, kept: Room, other: Room, token: str) -> None:
    """How far across one kite has been in the last two seconds, a dot for each frame, in two rooms: in cream in the one, in red in the other."""
    hand, twin = kept.hands.get(token), other.hands.get(token)
    if hand is None or twin is None:
        return
    ways = [[x for x, _ in each.path] for each in (hand, twin)]
    least, most = min(map(min, ways)), max(map(max, ways))
    wide, high = pen.width - 62, pen.height - 44
    ways = [[(14 + wide * place / (hand.path.maxlen - 1), pen.height / 2 + high * ((most + least) / 2 - x) / max(1, most - least)) for place, x in enumerate(way)]
            for way in ways]
    with pen.state():
        colors = shown(kept.sky())
        pen.no_stroke()
        pen.fill(Gradient.linear(0, 0, 0, pen.height, [(mix(colors[0], "black", 0.35), 0), (mix(colors[1], colors[0], 0.6), 1)]))
        pen.rect(0, 0, pen.width, pen.height)
        pen.stroke_linejoin("round")
        for way, color in zip(ways, (CREAM, kit.DARK.warm)):
            pen.no_fill()
            pen.stroke(with_alpha(color, 0.5))
            pen.stroke_width(1)
            pen.polygon(way, closed=False)
            pen.no_stroke()
            pen.fill(color)
            for x, y in way:
                pen.circle(x, y, 1.7)
        pen.translate(ways[0][-1][0] + 20, ways[0][-1][1])
        kite(pen, hand.mark, 34, hand.tilt.value, glow=colors[2])


def blew(pen: Graphics, sky: dict, winds: Sequence[tuple[float, float, float]], span: float) -> None:
    """The wind of two rooms, over the last seconds: in cream of the one, in red of the other."""
    colors = shown(sky)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, pen.height, [(color, at) for color, at in zip(colors, (0, 0.55, 1))]))
    pen.rect(0, 0, pen.width, pen.height)
    if len(winds) < 2:
        return
    start, most = max(0, winds[-1][0] - span), max(max(one, other) for _, one, other in winds)
    least = min(0, *(min(one, other) for _, one, other in winds))

    def high(wind: float) -> float:
        return pen.height - 14 - (pen.height - 34) * (wind - least) / (most - least or 1)

    pen.text_style(kit.SANS, 10)
    pen.fill(CREAM)
    pen.text("0", 6, high(0) - 4)
    pen.stroke(with_alpha(CREAM, 0.6))
    pen.stroke_width(1)
    pen.line(0, high(0), pen.width, high(0))
    pen.no_stroke()
    pen.text_style(kit.SANS, 11, font_weight=700)
    for which, color in ((1, CREAM), (2, kit.DARK.warm)):          # a dot at the highest of each, and what it was in the corner
        peak = max((each for each in winds if each[0] >= start), key=lambda each: each[which])
        pen.fill(color)
        pen.circle(pen.width * (peak[0] - start) / span, high(peak[which]), 3.2)
        pen.text(f"at most {peak[which]:.0f}", 7, 3 + 15 * which)
    pen.no_fill()
    pen.stroke_linejoin("round")
    for which, color in ((1, CREAM), (2, kit.DARK.warm)):
        pen.stroke(color)
        pen.stroke_width(1.8)
        pen.polygon([(pen.width * (each[0] - start) / span, high(each[which])) for each in winds if each[0] >= start], closed=False)
