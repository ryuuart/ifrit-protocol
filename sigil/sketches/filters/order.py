"""The same two filters in both orders."""

from functools import partial

import numpy as np

from sigil import Graphics, filters, fills, kit
from sigil.elements import box, text
from sigil.filters import blur, bloom, contrast, displacement_map, glow, morphology, outline, saturate

from filters.showing import cutout, piece, read
from filters.street import NEON, Part, tubes

WHITE_THEN_BLUE = [partial(filters.glow, radius=6, color="#ffffff"), partial(filters.glow, radius=26, color="#2f8cff")]


def in_turn(steps, drawing):
    for step in steps:
        drawing = step(drawing)
    return drawing


def lettering(**declared):
    return text("LAST CAR 0.41", font_family=kit.SANS, font_size=62, font_weight=600, letter_spacing=1, line_height=1, color="#10131a", **declared)


def lists():
    """One element under a list of two glows, and under the same two the other way round, with how far the two pictures are apart."""
    made = [lambda steps=steps: box(lettering(filter=steps), width=670, height=210, background="#0b0d12", align_items="center", justify_content="center")
            for steps in (WHITE_THEN_BLUE, WHITE_THEN_BLUE[::-1])]
    first, second = (read(each, 670, 210) for each in made)
    return [each() for each in made], int(np.abs(first - second).max())


LAMPS = Part(500, 190, 256, 150, room=50)       # the lamps at the far end, and their windows
PUDDLE = Part(530, 420, 256, 150, room=50)
LINKS = Part(184, 420, 256, 150, room=50)

ripple = fills.turbulence(type="fractalNoise", base_frequency=(0.012, 0.09), num_octaves=2)
rippled = partial(displacement_map, by=ripple, scale=18)


def pairs():
    """Each pair of filters with what it is tried on: a name for each filter, the drawing, and the part of it that is shown."""
    sign = tubes("HOTEL", 34, 9, color=NEON, width=3.4, room=24, down=False)
    return [
        ("blur(5)", partial(blur, std_deviation=5), "contrast(6)", partial(contrast, amount=6), LAMPS,
         "Soft light over the bend is cut to a hard edge, and lamps run together. After it, hard light is made soft."),
        ("dilate 3", partial(morphology, operator="dilate", radius=3), "erode 3", partial(morphology, operator="erode", radius=3), LINKS,
         "First fat, then thin: light closes over the chain, and it does not come back. First thin, then fat: the dark grows, and the chain is whole."),
        ("bloom", partial(bloom, radius=40, threshold=0.7), "ripple", rippled, PUDDLE,
         "The light of a lamp in the water ripples with it, or lies over the ripple as it does in a lens."),
        ("outline", partial(outline, color="#ffe3d6", width=2), "glow", partial(glow, radius=16), sign,
         "A glow takes the colour of what it is given: of the outline with the letter, or of the letter alone. An outline goes round a glow too."),
        ("blur(5)", partial(blur, std_deviation=5), "saturate(0.3)", partial(saturate, amount=0.3), LAMPS,
         "A blur is a sum, and so is a matrix. A sum of sums has no first."),
    ]


def crossing():
    """Each pair both ways, and the largest and the mean difference between the two."""
    columns = []
    for first, one, second, other, subject, _ in pairs():
        both = []
        cut = isinstance(subject, Graphics)
        drawing = subject if cut else subject.taken()
        size = (round(subject.width), round(subject.height)) if cut else (round(subject.width + 2 * subject.room), round(subject.height + 2 * subject.room))
        for steps in ((one, other), (other, one)):
            node = in_turn(steps, drawing)
            both.append((node, cutout(node, size, 256, 150, ground="#0b0d12") if cut else piece(node, subject, 256)))
        apart = np.abs(np.subtract(*read([node for node, _ in both], *size)))
        if not cut:
            room = round(subject.room)
            apart = apart[room:-room, room:-room]
        columns.append(((first, second), [shown for _, shown in both], int(apart.max()), float(apart.mean())))
    return columns
