"""The Library of Babel on a copper plate, and what is printed from it, &c.

Borges' tale of 1941 is of a library of hexagonal rooms with a well in the middle of each, one beside another and one over another
without end. Its counts are kept: six sides, of which two are free, four walls of five shelves with thirty-two books each, two
lamps to a room whose light is too little and never goes out, and between the rooms a hall with a glass, two closets and a
winding stair. The building is the one that the section and the well of the same library are drawn of, asked anew by a program
that sends a ray from each place of the plate.

One point makes the picture. The row is cut through and seen level, so what is cut keeps its measure and all that lies behind
runs to that point. On the same place a roundel is laid, in which the well is seen straight down, and it runs there too. Wherever
one looks it goes on, and it goes on to where nothing can be made out.

It is made as a plate is etched. Copper is waxed and smoked black over a candle, the setting-out is scored on it, and a needle
takes the wax away line by line. So one sees the library first as those in it do, by a few lamps in the dark, and the wrong way
round. There is no grey: a place is as dark in the end as its lines are wide, and how wide each is at every point follows from what
the lamps give there, with whatever stands between. Lines keep to the surface they lie on, a second set crosses them where one is
not enough, and each line has its hour, along which the needle is seen to go. What had no time left was never cut, which is why
the corners are empty. Then come the acid, the ink, the hand that wipes it off, the roller, and the sheet is turned over. The
number in pencil says which print it is and of how many.

EDIT THESE FIRST. ``SHELF`` is the room, wall and shelf whose volumes are begun in the ring. ``LEAF``, ``PAGE`` and ``LUMENS`` are
the paper, in metres, and what one lamp gives; the building follows. ``SCALE`` is how many units of the sheet a metre has where it
is cut, ``AWAY`` how far before the cut the eye is: nearer, and more is seen of floors and ceilings. ``OVER`` is where the other
eye is over the well and ``FOCAL`` how large that is. ``DUST`` is the share of light lost in a metre. ``FOLK`` says who is in the
section and ``UNDER`` who is under the eye in the roundel; ``FALLS`` is what was let go in both. ``STROKES`` is how often a hand goes
over the plate, and ``PRINTS`` how many sheets are pulled before it is smoked again.
"""

from math import pi

from borges_library.bodies import Dress
from borges_library.building import Library
from borges_plate.engraving import WORK
from borges_plate.figures import Someone
from borges_plate.lettering import Letters, pencilled
from borges_plate.plate import COPPER, HEIGHT, MIDDLE, RING, SHEET, WIDTH, Plate
from borges_plate.press import PRESS, strokes

from sigil import sketch, use_time
from sigil.compositor import shader
from sigil.elements import canvas
from sigil.motion import clamp, remap, smoothstep
from sigil.signals import computed

TITLE, YEAR, SHELF = "LA BIBLIOTECA DE BABEL", 1941, (1941, 3, 2)
#: The paper and the lamps, as the section of the library has them, so that this is the same building.
LEAF, PAGE, LUMENS = 0.0002, (0.235, 0.315), 220
SCALE, AWAY = 60.0, 19.0
OVER, FOCAL = (0.17, 1.05, -0.10), 470                       # along the row, over the floor and into the room; units of the sheet to a metre at one metre
DUST = 0.12
STROKES, PRINTS = 15, 3

FOLK = [
    Someone(-2, 2, 0.66, 1.0, 1.9, "stands", Dress("cropped", coat="brown")),
    Someone(2, 3, -1.15, 0.25, 1.1, "reaches", Dress("parted", coat="dust")),
    Someone(2, -2, -1.22, 0.0, 0.35, "carries", Dress("cropped", True, "umber")),
    Someone(1, 1, 1.22, 0.02, 2.7, "lets go", Dress("cropped", coat="dust", belt=False)),
    Someone(-2, 0, 1.14, -0.10, 2.9, "reads", Dress("grey", coat="pale", long=1.25)),
    Someone(-1, -1, -1.2, 0.15, 0.3, "leans", Dress("parted", coat="slate"), nod=0.45),
    Someone(1, -1, 2.03, 0.95, -1.7, "sleeps", Dress("thin", coat="brown", long=1.2)),
    Someone(1, -2, 0.2, 1.28, -1.5, "crouches", Dress("grey", coat="slate")),
    Someone(-2, -2, 3.6, 0.05, 0.05, "walks", Dress("cropped", coat="umber", long=1.15)),
    Someone(-1, -3, 1.06, 0.35, -2.4, "sits", Dress("grey", coat="dust")),
    Someone(0, -3, -1.05, -0.05, 0.4, "writes", Dress("parted", True, "brown")),
]
UNDER = [
    Someone(0, -1, 0.56, 1.05, -2.0944, "kneels", Dress("parted", coat="umber")),
    Someone(0, -2, -0.95, 0.55, -pi / 6, "stoops", Dress("cropped", coat="dust")),
]
FALLS = [((6.74, 2.02, 0.05), 0.5, 0.4)], [((-0.42, -5.9, -0.58), 0.7, 0.5)]  # in the section and in the roundel: where a volume is, and how far it has turned and tumbled

# The hours of the work, in seconds. Those of a print are counted from when the ink comes on.
SCORING, LETTERED = 1.6, (10.5, 15.0)
BITTEN, CLEANED = (WORK + 0.4, WORK + 2.0), (WORK + 2.0, WORK + 3.0)
READY = WORK + 3.2
INKED, WIPED, ROLLED, TURNED, HUNG = (0.0, 2.6), 2.8, (7.0, 8.2), (8.6, 10.6), 20.0
PRINT = 20.8
CYCLE = READY + PRINTS * PRINT


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=READY + 14.0, tags=("Studies/Literature", "Studies/Printmaking"))
def borges_plate():
    now = use_time()
    plate = Plate(Library(LEAF, PAGE, LUMENS), SCALE, AWAY, OVER, FOCAL, DUST, (FOLK, UNDER), FALLS)
    cuts, hours = plate.etched()
    letters = Letters(plate, (cuts, hours), SHELF, TITLE, YEAR).pen
    said = dict(sheet=SHEET, middle=(*MIDDLE, RING), copper=COPPER, work=WORK, lettered=LETTERED, scored=SCORING, held=0.97, gives=0.34, wipes=(0.19, 0.42, 230.0))

    number = computed(lambda: 1 + int(now() / CYCLE) * PRINTS + max(int((now() % CYCLE - READY) / PRINT), 0))
    pencil = computed(lambda: pencilled(number()))
    hand = computed(lambda: strokes(SHEET, STROKES, number()))

    def pressed(pen):
        at = now() % CYCLE
        waxed = 1 - smoothstep(*CLEANED, at)
        acid = smoothstep(BITTEN[0], BITTEN[0] + 0.4, at) * waxed
        since = (at - READY) % PRINT if at > READY else -1.0
        rolled = remap(clamp(since, *ROLLED), *ROLLED, -0.12, 1.12) if since > ROLLED[0] - 0.3 else -1.0
        over = smoothstep(*TURNED, since)
        away = smoothstep(HUNG, PRINT, since)
        turning = (pi * over if since > ROLLED[0] - 0.3 else -1.0, 4 * over * (1 - over), -1600.0 * away, rolled)
        state = (waxed, acid, clamp(since / INKED[1]), max(since - WIPED, 0.0) if since < ROLLED[1] or since > HUNG else 1.0e4)
        pen.image(shader(PRESS, cuts, hours, letters, pencil(), now=at if at < CLEANED[1] else 1.0e4, state=state, turning=turning, strokes=hand(), worn=0.012 * (number() - 1), **said), 0, 0, WIDTH, HEIGHT)

    return canvas(pressed, position="absolute", inset=0)
