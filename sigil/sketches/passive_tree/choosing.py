"""The choice an attribute asks: a ring whose nearest place is the skill itself, and the three it may be at the other places."""

from math import cos, hypot, pi, sin

from sigil.color import with_alpha

from sigil import Graphics, Path

from .metal import FRAMES, bar, lit, relief, struck
from .pictures import ATTRIBUTES, seen_of
from .tree import ATTRIBUTE, SKILLS

CHOICE, DISC, LARGER = 190, 296, 1.5  # how far its places are from the middle, the dark ground they lie on, and how large the three are


def choice_middle(one):
    """Where the ring lies: on from the skill, away from the medallion."""
    x, y = SKILLS[one].at
    away = hypot(x, y)
    return x + x / away * CHOICE, y + y / away * CHOICE


def choice_at(one, which):
    """Where one of the three is on the ring, from the middle of that."""
    x, y = SKILLS[one].at
    turn = (which + 1) * pi / 2
    across, down = -x / hypot(x, y) * CHOICE, -y / hypot(x, y) * CHOICE
    return across * cos(turn) - down * sin(turn), across * sin(turn) + down * cos(turn)


def choosing(one, share, chosen, color, colors, scale):
    """The ring of three, as a picture lit on its own: it lies over whatever of the tree is under it. When a little over half of
    the time is gone the one that is ``chosen`` lights up and the others go out."""
    size = 2 * DISC * scale
    pens = [Graphics(size, size) for _ in range(4)]
    cold, stands, dress, glow = pens
    for pen in pens:
        pen.translate(size / 2, size / 2)
        pen.scale(scale)
        pen.no_stroke()
    cold.fill("#0c0c0f")
    cold.circle(0, 0, DISC)
    stands.fill("#000000")
    stands.circle(0, 0, DISC)
    cold.no_fill()
    cold.stroke(colors.reach)
    for reach, width in ((CHOICE, 13), (DISC - 12, 16)):
        cold.stroke_width(width)
        cold.circle(0, 0, reach)
        bar(stands, Path.circle(0, 0, reach), width, 0.1, 0.6)
    stem = tuple(part - middle for part, middle in zip(SKILLS[one].at, choice_middle(one)))
    places = [(choice_at(one, which), LARGER) for which in range(3)] + [(stem, 1.0)]
    # The inner ring stops at each well: nothing of it stands under a picture.
    for pen, paint in (cold, "#0c0c0f"), (stands, "#000000"):
        pen.no_stroke()
        pen.fill(paint)
        for (x, y), larger in places:
            pen.circle(x, y, (FRAMES[ATTRIBUTE][0] + 20) * larger)
    for attribute, (at, larger) in zip(ATTRIBUTES, places):
        picked = share > 0.55 and attribute == chosen
        cold.instances(struck(ATTRIBUTE, "flat"), [at], tint=[colors.reach], scale=larger)
        stands.instances(struck(ATTRIBUTE, "raised"), [at], scale=larger)
        dress.instances(seen_of(SKILLS[one], picked or share <= 0.55, attribute), [at], scale=larger)
        if picked:
            dress.instances(struck(ATTRIBUTE, "bare"), [at], tint=[colors.taken], scale=larger)
            glow.instances(struck(ATTRIBUTE, "bare"), [at], tint=[with_alpha(colors.taken, 0.8)], scale=larger)
    stands.instances(struck(ATTRIBUTE, "raised"), [stem])
    dress.instances(struck(ATTRIBUTE, "flat"), [stem], tint=[color])
    dress.instances(seen_of(SKILLS[one], True), [stem])
    return lit(cold, relief(stands), stands, dress, glow, (size, size))
