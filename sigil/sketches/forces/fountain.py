"""A fountain is ages: a body that points are born into and leave again, at a rate, a way, a speed and for a time."""

from dataclasses import replace

import numpy as np

from sigil import Frame, Graphics, kit, physics, use_frame
from sigil.elements import Element, box
from sigil.physics import Emitter, Points
from sigil.signals import computed, signal

from .air import GRAVITY, METRE
from .pen import ASH, BALL, FAINT, INK, RED, SKY, filled, stroked, well, words

WIDE, HIGH, BASIN = 556, 640, 610.0
MOUTH = Emitter(position=((WIDE / 2 - 6, WIDE / 2 + 6), BASIN), rate=500, angle=(-1.75, -1.39), speed=(540, 930), lifetime=(1, 2))
FALLS = physics.gravity(620), physics.drag(0.3)
AGES = (RED, INK, SKY)                          # the first third of a life, the second and the last


def basin(places: np.ndarray) -> np.ndarray:
    """Where a drop may be: not under the water of the basin. It lies there until its time is over."""
    return np.minimum(places, (np.inf, BASIN))


def by_age(pen: Graphics, drops: Points, width: float = 2.4) -> None:
    """Every drop as a line as long as it moves in a fiftieth of a second, in the colour of its age."""
    ends = np.concatenate([drops.positions, drops.positions - drops.velocities / 50], axis=1)
    ends[:, 3] = np.minimum(ends[:, 3], drops.positions[:, 1].max(initial=-np.inf))        # none begins under the mouth
    third = (drops.progress * 3).astype(int)
    for place in (2, 1, 0):
        stroked(pen, AGES[place], width - 0.35 * place, cap="round")
        pen.lines(ends[third == place])


def fountain() -> Element:
    drops, drawn = Points(), signal(0)
    drops.step(2.0, *FALLS, emitters=[MOUTH], constraints=[basin])

    @use_frame
    def step(frame: Frame) -> None:
        drops.step(frame.delta, *FALLS, emitters=[MOUTH], constraints=[basin])
        drawn.set(drawn.peek() + 1)

    def paint(pen: Graphics) -> None:
        drawn()
        by_age(pen, drops)
        filled(pen, INK)
        pen.rect(0, BASIN, WIDE, 2)
        pen.rect(WIDE / 2 - 10, BASIN - 5, 20, 5)

    def ages(pen: Graphics) -> None:
        drawn()
        bins = np.bincount((drops.ages / 2 * 40).astype(int).clip(0, 39), minlength=40)
        # So many are born in a bin's time, and that is as high as a bin can be.
        full, step_across = MOUTH.rate * 2 / 40, pen.width / 40
        stroked(pen, FAINT, 1)
        pen.line(0, 8, pen.width, 8)
        filled(pen, INK)
        for place, count in enumerate(bins):
            high = 48 * count / full
            pen.rect(place * step_across, 56 - high, step_across - 1.5, high)
        for age, align in ((0, "left"), (1, "center"), (2, "right")):
            words(pen, f"{age} s old" if not age else f"{age} s", age / 2 * pen.width, 71, 10.5, ASH, align=align)

    alive = computed(lambda: f"{drawn() and len(drops) or len(drops)}")
    return kit.figure(
        well(paint, "auto", HIGH), well(ages, "auto", 76, background="transparent"),
        kit.columns(kit.numeral(alive, caption="are alive", minor=True),
                    kit.numeral(f"{MOUTH.rate * 1.5:.0f}", caption="is 500 a second for a second and a half each", minor=True), spans=(4, 8)),
        code="Emitter(rate=500, angle=(-1.75, -1.39), speed=(540, 930), lifetime=(1, 2))",
        caption="Red is the first third of a life, ink the second. The bars are how many there are of every age: all are there until they are a second old, and from then on fewer and fewer.")


# One word changed.

SMALL = Emitter(position=((88, 92), 158), rate=260, angle=("-100deg", "-80deg"), speed=(260, 400), lifetime=(0.9, 1.3))
CHANGES = [
    ("rate", (90, 700), "how many there are", ("90", "700")),
    ("angle", (("-92deg", "-88deg"), ("-140deg", "-40deg")), "which ways they set off", ("-92deg to -88deg", "-140deg to -40deg")),
    ("speed", ((210, 230), (120, 430)), "how high, and how much alike", ("210 to 230", "120 to 430")),
    ("lifetime", (0.4, (0.4, 1.7)), "how far along the way they get", ("0.4", "0.4 to 1.7")),
]


def changed() -> Element:
    columns = []
    for word, values, said, called in CHANGES:
        made = []
        for value, name in zip(values, called):
            drops = Points()
            drops.step(2.2, *FALLS, emitters=[replace(SMALL, **{word: value})], constraints=[lambda places: np.minimum(places, (np.inf, 158))])

            def paint(pen: Graphics, drops=drops) -> None:
                by_age(pen, drops, 1.7)
                filled(pen, INK)
                pen.rect(0, 158, pen.width, 1.5)
                words(pen, f"{len(drops)}", pen.width - 6, 16, 12, INK, 700, "right")

            made.append(kit.figure(well(paint, "auto", 172), code=f"{word} {name}"))
        columns.append(kit.figure(*made, label=word.capitalize(), caption=said + "."))
    return kit.comparison(*columns)


# Sorted by size.

def sorted_by_wind() -> Element:
    """Drops of four sizes thrown alike into one steady air, and where each comes down."""
    sizes, floor, left, wide = (0.6, 1.2, 2.4, 4.8), 178.0, 36.0, 600
    drops = Points([(left, floor)] * 0)
    drops.add((), size=())
    mouth = Emitter(position=(left, floor - 1), rate=520, angle=(-1.72, -1.42), speed=(400, 520), lifetime=9, values={"size": (0, 4)})
    air = np.array([7.0 * METRE, 0])
    landed = [[] for _ in sizes]

    def taken(places: np.ndarray, speeds: np.ndarray) -> np.ndarray:
        size = np.array(sizes)[drops.values["size"].astype(int).clip(0, 3)]
        return (2.2 / size)[:, None] * (air - speeds)

    while drops.time < 3.0:
        drops.step(drops.time_step, physics.gravity(GRAVITY), taken, emitters=[mouth])
        down = drops.positions[:, 1] > floor
        for x, size in zip(drops.positions[down, 0], drops.values["size"][down]):
            landed[min(int(size), 3)].append(x)
        drops.keep(~down)

    def paint(pen: Graphics) -> None:
        pen.scale(pen.width / wide, pen.width / wide)
        which = drops.values["size"].astype(int)
        for place, size in enumerate(sizes):
            filled(pen, INK)
            pen.instances(BALL, drops.positions[which == place], scale=0.55 + 0.5 * size)
        pen.rect(0, floor, wide, 1.6)
        for place, size in enumerate(sizes):
            at = np.array(landed[place])
            low, high = np.percentile(at, (5, 95))
            y = floor + 13 + 13 * place
            stroked(pen, INK, 1.4)
            pen.line(low, y, high, y)
            filled(pen, INK)
            pen.circle(at.mean(), y, 0.9 + 0.75 * size)
            words(pen, f"size {size:g}, to {at.mean() / METRE - left / METRE:.1f} m", high + 10, y + 3, 8.4, ASH)

    return kit.figure(well(paint, "auto", 318), label="Sorted by the wind", code='values={"size": (0, 4)}',
                      caption="Four sizes thrown alike into air that goes seven metres a second. The smaller a drop, the sooner it has the speed of the air: the finest go the farthest inland. "
                              "The lines on the ground are where nine in ten of each came down.")


def fountains() -> list[Element]:
    return [kit.columns(fountain(), box(changed(), sorted_by_wind(), gap=20), spans=(5, 7))]
