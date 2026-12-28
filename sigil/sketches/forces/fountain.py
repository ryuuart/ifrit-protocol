"""A fountain is ages: a body that points are born into and leave again, at a rate, a way, a speed and for a time."""

from dataclasses import replace

import numpy as np

from sigil import Frame, Graphics, kit, physics, use_frame
from sigil.elements import Element, box
from sigil.physics import Emitter, Points
from sigil.signals import computed, signal

from .air import GRAVITY, METRE
from .pen import ASH, BALL, FAINT, INK, RED, filled, stroked, well, words

WIDE, HIGH, BASIN = 556, 640, 610.0
MOUTH = Emitter(position=((WIDE / 2 - 6, WIDE / 2 + 6), BASIN), rate=900, angle=(-1.73, -1.41), speed=(560, 930), lifetime=2.7)
FALLS = physics.gravity(620), physics.drag(0.3)
AGES = (RED, INK, "#7d776a")                    # the first third of a life, the second and the last


def aloft() -> float:
    """For how many seconds a drop is in the air, the mean of four hundred that set off at once."""
    drops, times = Points(), []
    drops.emit(MOUTH, 400)
    while len(drops):
        drops.step(drops.time_step, *FALLS)
        is_down = drops.positions[:, 1] > BASIN
        times += drops.ages[is_down].tolist()
        drops.keep(~is_down)
    return float(np.mean(times))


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

    def on(delta: float) -> None:
        """What comes down in the basin is gone: a body is told what to keep, by any rule."""
        drops.step(delta, *FALLS, emitters=[MOUTH])
        drops.keep(drops.positions[:, 1] <= BASIN)

    for _ in range(180):
        on(1 / 60)

    @use_frame
    def step(frame: Frame) -> None:
        on(frame.delta)
        drawn.set(drawn.peek() + 1)

    def paint(pen: Graphics) -> None:
        drawn()
        by_age(pen, drops)
        filled(pen, INK)
        pen.rect(0, BASIN, WIDE, 2)
        pen.rect(WIDE / 2 - 10, BASIN - 5, 20, 5)

    def ages(pen: Graphics) -> None:
        drawn()
        bins = np.bincount((drops.ages / MOUTH.lifetime * 40).astype(int).clip(0, 39), minlength=40)
        # So many are born in a bin's time, and that is as high as a bin can be.
        full, step_across = MOUTH.rate * MOUTH.lifetime / 40, pen.width / 40
        stroked(pen, FAINT, 1)
        pen.line(0, 8, pen.width, 8)
        for place, count in enumerate(bins):
            filled(pen, AGES[3 * place // 40])
            high = 48 * count / full
            pen.rect(place * step_across, 56 - high, step_across - 1.5, high)
        for age, align in ((0, "left"), (0.9, "center"), (1.8, "center"), (2.7, "right")):
            words(pen, f"{age} s old" if not age else f"{age} s", age / 2.7 * pen.width, 71, 10.5, ASH, align=align)

    alive = computed(lambda: f"{drawn() and len(drops) or len(drops)}")
    long = aloft()
    return kit.figure(
        well(paint, "auto", HIGH), well(ages, "auto", 76, background="transparent"),
        kit.columns(kit.numeral(alive, caption="are alive", minor=True),
                    kit.numeral(f"{MOUTH.rate * long:.0f}", caption=f"is 900 a second for the {long:.2f} s that each is in the air", minor=True), spans=(4, 8)),
        code="Emitter(rate=900, angle=(-1.73, -1.41), speed=(560, 930), lifetime=2.7)",
        caption="Red goes up, ink goes over the top and starts down, and grey is the rest of the fall: the three thirds of a life that is longer than any flight. The bars are how many there are of every age. All are there until the lowest thrown are down, and from then on fewer and fewer.")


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
    """Drops of many sizes thrown alike into one steady air, and where they come down."""
    sizes, floor, left, wide = (0.6, 1.2, 2.4, 3.6, 4.8), 178.0, 36.0, 600
    drops = Points()
    drops.add((), size=())
    mouth = Emitter(position=(left, floor - 1), rate=520, angle=(-1.72, -1.42), speed=(400, 520), lifetime=9, values={"size": (0.6, 4.8)})
    air = np.array([7.0 * METRE, 0])
    landed: list[tuple[float, float]] = []

    def taken(places: np.ndarray, speeds: np.ndarray) -> np.ndarray:
        return (2.2 / drops.values["size"])[:, None] * (air - speeds)

    while drops.time < 3.0:
        drops.step(drops.time_step, physics.gravity(GRAVITY), taken, emitters=[mouth])
        down = drops.positions[:, 1] > floor
        landed += zip(drops.values["size"][down], drops.positions[down, 0])
        drops.keep(~down)

    def paint(pen: Graphics) -> None:
        pen.scale(pen.width / wide, pen.width / wide)
        filled(pen, INK)
        pen.instances(BALL, drops.positions, scale=0.4 + 0.55 * drops.values["size"])
        pen.rect(0, floor, wide, 1.6)
        size_of, came = np.array(landed).T
        for place, (least, most) in enumerate(zip(sizes, sizes[1:])):
            at = came[(size_of >= least) & (size_of < most)]
            low, high = np.percentile(at, (5, 95))
            y = floor + 13 + 13 * place
            stroked(pen, INK, 1.4)
            pen.line(low, y, high, y)
            filled(pen, INK)
            pen.circle(at.mean(), y, 0.4 + 0.55 * (least + most) / 2)
            words(pen, f"{least:g} to {most:g}: at {at.mean() / METRE - left / METRE:.1f} m", high + 10, y + 3, 8.4, ASH)

    return kit.figure(well(paint, "auto", 318), label="Sorted by the wind", code='values={"size": (0.6, 4.8)}, and hold = 2.2 / size',
                      caption="Drops of every size from 0.6 to 4.8, thrown alike into air that goes seven metres a second. The smaller a drop, the sooner it has the speed of the air: the finest go the farthest inland. "
                              "The lines on the ground are where nine in ten of a quarter of the sizes came down.")


def fountains() -> list[Element]:
    return [kit.columns(fountain(), box(changed(), sorted_by_wind(), gap=20), spans=(5, 7))]
