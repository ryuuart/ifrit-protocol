"""The same two filters in both orders."""

from functools import partial

import numpy as np

from sigil import Graphics, fills, kit
from sigil.elements import box, text
from sigil.filters import blur, bloom, contrast, displacement_map, glow, morphology, outline, saturate

from filters.showing import cutout, piece, read
from filters.street import NEON, Part, tubes

WAYS = [
    lambda: [partial(glow, radius=6, color="#ffffff"), partial(glow, radius=26, color="#2f8cff")],
    lambda: [partial(glow, radius=26, color="#2f8cff"), partial(glow, radius=6, color="#ffffff")],
]


def lettering(**declared):
    return text("LAST CAR 0.41", font_family=kit.SANS, font_size=62, font_weight=600, letter_spacing=1, line_height=1, color="#10131a", **declared)


def lists():
    """One element under a list of two glows, and under the same two the other way round, with how far the two pictures are apart."""
    made = [lambda way=way: box(lettering(filter=way()), width=670, height=210, background="#0b0d12", align_items="center", justify_content="center") for way in WAYS]
    first, second = (read(each, 670, 210) for each in made)
    return [(f"filter={kit.source(way)}", each()) for way, each in zip(WAYS, made)], int(np.abs(first - second).max())


LAMPS = Part(500, 190, 256, 150, room=50)       # the lamps at the far end, and their windows
PUDDLE = Part(530, 420, 256, 150, room=50)
LINKS = Part(184, 420, 256, 150, room=50)
lamps, puddle, links = LAMPS.taken(), PUDDLE.taken(), LINKS.taken()
sign = tubes("HOTEL", 34, 9, color=NEON, width=3.4, room=24, down=False)
ripple = fills.turbulence(type="fractalNoise", base_frequency=(0.012, 0.09), num_octaves=2)

PAIRS = [                                       # two filters, what they are tried on, and one round the other both ways
    ("Blur and contrast", LAMPS, lambda: contrast(blur(lamps, 5), 6), lambda: blur(contrast(lamps, 6), 5),
     "Soft light over the bend is cut to a hard edge, and lamps run together. After it, hard light is made soft."),
    ("Fat and thin", LINKS, lambda: morphology(morphology(links, "dilate", radius=3), "erode", radius=3), lambda: morphology(morphology(links, "erode", radius=3), "dilate", radius=3),
     "First fat, then thin: light closes over the chain, and it does not come back. First thin, then fat: the dark grows, and the chain is whole."),
    ("Bloom and ripple", PUDDLE, lambda: displacement_map(bloom(puddle, radius=40), ripple, scale=18), lambda: bloom(displacement_map(puddle, ripple, scale=18), radius=40),
     "The light of a lamp in the water ripples with it, or lies over the ripple as it does in a lens."),
    ("Outline and glow", sign, lambda: glow(outline(sign, "#ffe3d6", width=2), radius=16), lambda: outline(glow(sign, radius=16), "#ffe3d6", width=2),
     "A glow takes the colour of what it is given: of the outline with the letter, or of the letter alone. An outline goes round a glow too."),
    ("Blur and colour", LAMPS, lambda: saturate(blur(lamps, 5), 0.3), lambda: blur(saturate(lamps, 0.3), 5),
     "A blur is a sum, and so is a matrix. A sum of sums has no first."),
]


def crossing():
    """Each pair both ways, over the two calls, with the largest and the mean difference between the two pictures."""
    columns = []
    for name, subject, *ways, said in PAIRS:
        cut = isinstance(subject, Graphics)
        size = (round(subject.width), round(subject.height)) if cut else (round(subject.width + 2 * subject.room), round(subject.height + 2 * subject.room))
        shown = [(kit.source(way), cutout(way(), size, 256, 150, ground="#0b0d12") if cut else piece(way(), subject, 256)) for way in ways]
        apart = np.abs(np.subtract(*read([way() for way in ways], *size)))
        if not cut:
            room = round(subject.room)
            apart = apart[room:-room, room:-room]
        columns.append((name, shown, int(apart.max()), float(apart.mean()), said))
    return columns
