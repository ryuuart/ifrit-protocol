"""Moves that never land: a wave, a tremble, a line that runs round a ring, and a run that slides on a curve."""

from math import cos, sin, tau

from sigil import Graphics, Path, kit, motion
from sigil.elements import canvas
from sigil.glyphs import Move, jitter, wave
from sigil.signals import Readable

from moving_type.drawing import ASH, FAINT, INK, PAPER, RATE, RED, RULE, filled, lettering, letters, looped, said, stroked, through

WAVED, TREMBLED = "the wave keeps rolling", "nothing holds still"
WAVES = "40ms", "80ms", "160ms"
WIDE, DOWN = 670, 72

TITLE = "Come, take a trip in my air-ship · Words by Ren Shields · Music by George Evans · 1904 · "
HULL = Path.from_svg("M 60 150 C 120 72, 300 46, 470 48 C 650 50, 790 86, 836 142 C 790 200, 650 236, 470 238 C 300 240, 120 226, 60 150 Z")
ROUND = 300                                     # frames in which the title goes once round

FLIGHT = Path.from_svg("M 18 292 C 150 40, 246 372, 420 92")
RUN = "’mong the stars"


def waves(frame: Readable[int]):
    """One wave, with the letters nearer to one another in it or farther. The line is the way of their feet."""
    pieces, line = letters(WAVED, 42), lettering(WAVED, 42)

    def draw(pen: Graphics):
        time = frame() / RATE
        for row, each in enumerate(WAVES):
            y = 10 + DOWN * row
            said(pen, f'each="{each}"', 0, y + line.baseline, 11, ASH, face=kit.MONO)
            moves = [wave(piece.index, time, Move((0, 10)), each=each) for piece in pieces]
            stroked(pen, FAINT, 1)
            through(pen, [(110 + piece.bounds.center.x, y + line.baseline + 7 + move.translate[1]) for piece, move in zip(pieces, moves)])
            filled(pen, INK)
            for piece, move in zip(pieces, moves):
                piece.draw(pen, 110, y, move)
            letters_ = 1 / float(each.removesuffix("ms")) * 1000
            said(pen, f"{letters_:g} letters", WIDE, y + line.baseline, 11, INK, align="right")
    return canvas(draw, width=WIDE, height=DOWN * len(WAVES) + 4)


def trembles(film: Readable[int]):
    """One tremble, drawn anew on every frame and on every other, and where one letter has been for the last second."""
    pieces, line = letters(TREMBLED, 32), lettering(TREMBLED, 32)
    reach = Move((2.4, 3.2), rotate=0.09)
    kinds = (("Smooth", "jitter(index, time)", lambda time: time), ("On twos", "hold(time, frequency=12)", lambda time: motion.hold(time + 1e-6, frequency=12)),
             ("Boiling", "hold(time, frequency=6)", lambda time: motion.hold(time + 1e-6, frequency=6)))

    def draw(pen: Graphics):
        for row, (name, code, held) in enumerate(kinds):
            y = 16 + DOWN * row
            said(pen, name, 0, y + line.baseline - 12, 12.5, INK, 500)
            said(pen, code, 0, y + line.baseline + 2, 10, ASH, face=kit.MONO)
            filled(pen, INK)
            for piece in pieces:
                piece.draw(pen, 172, y, jitter(piece.index, held(film() / RATE), reach, frequency=6))
            left, middle = 482, y + 20
            stroked(pen, RULE, 1)
            pen.line(left, middle, WIDE, middle)
            places = [(left + 7.8 * each, middle + 5 * jitter(0, held((film() - RATE + each) / RATE), reach, frequency=6).translate[1])
                      for each in range(RATE + 1) if film() - RATE + each >= 0]
            stroked(pen, INK, 1)
            through(pen, places)
            for place in places:
                filled(pen, RED if place == places[-1] else INK)
                pen.circle(*place, 3 if place == places[-1] else 1.4)
    return canvas(draw, width=WIDE, height=DOWN * len(kinds) + 4)


def airship(film: Readable[int]):
    """The hull is the line that the title runs on, with its keel hung under it."""
    title = lettering(TITLE, 27)

    def ship(pen: Graphics):
        stroked(pen, FAINT, 0.8)
        for lift in (0.35, 0.7):                # the seams of the cloth
            for way in (-1, 1):
                pen.bezier(60, 150, 200, 150 + way * 104 * lift, 640, 143 + way * 104 * lift, 836, 142)
        stroked(pen, INK, 1)
        keel = [(210, 322), (250, 344), (610, 344), (660, 322)]
        pen.polygon(keel)
        for bay in range(9):                    # its braces, and the ropes it hangs by
            x = 250 + 40 * bay
            pen.line(x, 322, x, 344)
            pen.line(x, 344 if bay % 2 else 322, x + 40, 322 if bay % 2 else 344)
        stroked(pen, ASH, 0.8)
        for x in range(170, 760, 45):
            top = HULL.nearest(x, 300)
            pen.line(top[0], top[1] + 1, 210 + (x - 170) * 450 / 585, 322)
        stroked(pen, INK, 1.2)
        for tall in (-1, 0, 1):                 # the planes of the tail
            pen.polygon([(62, 150), (6, 150 + 44 * tall), (0, 150 + 26 * tall), (30, 150)])
        filled(pen, INK)
        for x, tall in ((470, 0), (494, 3)):    # two on a trip
            pen.circle(x, 296 - tall, 5)
            pen.rect(x - 5.5, 302 - tall, 11, 20 + tall, 4)
        pen.rect(464, 288, 12, 2.4)
        pen.rect(467, 284, 6, 5)

    def draw(pen: Graphics):
        ship(pen)
        # The letters hang before the ropes, each with the paper round it.
        run = dict(start_offset=HULL.length() * (film() % ROUND) / ROUND, text_length="100%", baseline_shift=8)
        stroked(pen, PAPER, 10)
        for placed in title.on_path(HULL, **run):
            pen.path(title.outline(placed).transformed(placed.transform))
        stroked(pen, INK, 1.2)
        pen.path(HULL)
        filled(pen, INK)
        pen.text_on_path(title, HULL, **run)
        # The screw at the tail.
        turned = abs(cos(tau * film() / 7))
        pen.ellipse(196, 332, 3, 26 * turned + 2)
    return canvas(draw, width=900, height=356)


def flight(frame: Readable[int]):
    """A run slides along the way of a flight, each letter turned as the way is under its middle."""
    run = lettering(RUN, 36)

    def draw(pen: Graphics):
        stroked(pen, FAINT, 1)
        pen.path(FLIGHT)
        start = (FLIGHT.length() - run.width) * motion.sine(frame() / RATE, 0.02, 0.98, period=150 / RATE)
        filled(pen, INK)
        pen.text_on_path(run, FLIGHT, start)
        for glyph in run.glyphs:
            if not RUN[glyph.character].isspace():
                x, y, heading = FLIGHT.point_at_length(start + glyph.x + glyph.advance / 2)
                stroked(pen, ASH, 1)
                pen.line(x - 4 * sin(heading), y + 4 * cos(heading), x - 13 * sin(heading), y + 13 * cos(heading))
                said(pen, f"{-heading * 360 / tau:.0f}".replace("-", "−"), x - 23 * sin(heading), y + 23 * cos(heading) + 3, 9.5, ASH, align="center")
        x, y, heading = FLIGHT.point_at_length(start + run.width)
        filled(pen, RED)
        pen.circle(x, y, 3.4)
        said(pen, f"{-heading * 360 / tau:.0f}°".replace("-", "−"), x + 10, y + 16, 11, RED, 700)
    return canvas(draw, width=440, height=356)


def section(film: Readable[int]):
    rolling, slid = looped(film, 24, 5), looped(film, 150, 58)
    return kit.section(
        "Moves that never land",
        kit.columns(kit.section("A wave", waves(rolling), minor=True, note="In one swing are so many letters.", code="wave(index, time, each=…)"),
                    kit.section("A tremble", trembles(film), minor=True, note="The same wander, seen more seldom. At the right, one letter for a second.", code="jitter")),
        kit.columns(kit.section("Round a ring", airship(film), minor=True, note="Brought to the length of the hull, a line meets itself with no seam.", code='text_on_path(…, text_length="100%")'),
                    kit.section("Along a flight", flight(slid), minor=True, note="Under each letter, its turn in degrees.", code="text_on_path"), spans=(8, 4)),
        index=9, note="No meter stands under these: a letter that has no rest is through nothing. A place on a path takes no move, so what runs on one can neither rise nor fade.")
