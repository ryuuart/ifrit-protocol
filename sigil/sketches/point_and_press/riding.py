"""A mark that rides on a turning thing: the same corner as the block has it, as the yard has it and as the page has it."""

from math import cos, degrees, dist, radians, sin, tau

from sigil import Frame, Graphics, kit, use_frame
from sigil.elements import Element, box, canvas
from sigil.signals import computed, signal
from sigil.testing import mount
from sigil.world import camera, cuboid, lathe, material, scene

from .lines import runs_seen, toward
from .stage import label
from .yard import BLOCK, CORNER, EASED, FAR, PALE, ROD, TABLE_HIGH, bands, shade, turntable

INK, RED, ASH, HAIR = (getattr(kit.PALETTE, name) for name in ("foreground", "warm", "ash", "rule"))
SPOT = -0.44, TABLE_HIGH, 0.24                   # where in the yard both rods are planted, as the round begins
AGAIN, BEGINS = 30.0, radians(-24)              # the seconds of a round, one turn of the table, and how far it is turned as it begins
EDGES = [(a, b) for a in range(8) for b in range(a + 1, 8) if (a ^ b) in (1, 2, 4)]


def number(value: float) -> str:
    return f"{round(value, 2) + 0.0:.2f}".replace("-", "\N{MINUS SIGN}")


def small_rod():
    return lathe([(radius * 0.8, high * 0.5) for radius, high in ROD], segments=20, material=material(color_texture=bands(), roughness=0.35), key="rod")


def widths() -> list[tuple[float, float]]:
    """How wide the upright box round the block is, asked of a block at every third degree of a turn."""
    found: list[tuple[float, float]] = []

    def page() -> Element:
        blocks = [cuboid(*BLOCK, radius=EASED, rotation=(0, radians(3 * index), 0)) for index in range(121)]

        @use_frame
        def ask(_: Frame) -> None:
            if not found:
                found.extend((3.0 * index, block.bounds.size[0] / BLOCK[0]) for index, block in enumerate(blocks))

        return box(scene(*blocks, camera((0, 0, 5)), width=20, height=20))

    with mount(page, size=(20, 20), pixel_ratio=1):
        pass
    return found


def riding() -> Element:
    rides, stays = small_rod(), small_rod()
    table, block = turntable(rides)
    space = kit.studio(table, stays, shade(1.1, 1.1, 0.25, 0.45, position=(0, 0.003, 0)), camera((0, 2.15, 4.3), (0, 0.33, 0), fov="21deg"), reach=1.2, target=(0, 0.3, 0), floor=0, ground=PALE,
                       background=FAR, width="100%", height=470, key="riding")
    marks = signal(None)
    corner, turned = signal(((0.0,) * 3, (0.0,) * 3, (0.0, 0.0), "")), signal(0.0)
    size = signal((1.0, 1.0, 1.0))
    planted = [False]

    def draw(pen: Graphics) -> None:
        if marks() is None:
            return
        track, boxed, (x, y), says, rods = marks()
        for runs, color, width in ((boxed, "#fbfaf6", 1.2), (track, RED, 1.4)):
            for is_open, run in runs:
                pen.no_fill()
                pen.stroke(color)
                pen.stroke_width(width if is_open else 0.8)
                pen.stroke_dasharray(() if is_open else (3, 4))
                pen.polygon(run, closed=False)
        pen.stroke_dasharray(())
        pen.no_stroke()
        pen.fill(RED if says == "seen" else ASH)
        pen.circle(x, y, 4)
        label(pen, "corner" if says == "seen" else "corner, behind the block", x + 14, y - 10, color="white" if says == "seen" else INK, on=RED if says == "seen" else "#d4cfc3")
        for (x, y), words in zip(rods, ("table.to_local(point)", "point")):
            label(pen, words, x + 10, y + 2)

    over = canvas(draw, position="absolute", inset=0, pointer_events="none")

    def seen_at(point) -> tuple[float, float]:
        x, y, _ = space.project(point)
        return over.to_local(x, y)

    @use_frame
    def go(frame: Frame) -> None:
        table.rotation.y = BEGINS + tau * (frame.time % AGAIN) / AGAIN
        if not planted[0] or frame.time % AGAIN < frame.delta:
            # One word is different: the same place of the yard, as the table has it and as it is.
            rides.position = table.to_local(SPOT)
            stays.position = SPOT
            planted[0] = True
        yard = block.to_global(CORNER)
        eye = space.ray(*space.to_global(10, 10)).origin
        hidden = any(met.distance < dist(eye, yard) - 0.02 for met in space.raycast(eye, toward(eye, yard)) if met.body.key == "block")
        low, high = block.bounds.min, block.bounds.max
        corners = [tuple((low, high)[place >> axis & 1][axis] for axis in range(3)) for place in range(8)]
        edges = [run for a, b in EDGES for run in runs_seen(space, [tuple(p + step / 3 * (q - p) for p, q in zip(corners[a], corners[b])) for step in range(4)], seen_at)]
        radius = (yard[0] ** 2 + yard[2] ** 2) ** 0.5
        track = runs_seen(space, [(radius * sin(tau * step / 48), yard[1], radius * cos(tau * step / 48)) for step in range(49)], seen_at)
        at = seen_at(yard)
        says = "behind the block" if hidden else "seen"
        marks.set((track, edges, at, says, [seen_at((*rod.to_global((0, 0.6, 0)),)) for rod in (rides, stays)]))
        corner.set((CORNER, yard, at, says))
        turned.set(degrees(table.rotation.y) % 360)
        size.set(block.bounds.size)

    along = lambda values: "  ".join(number(value) for value in values)
    rows = [
        ("in the block", "CORNER", computed(lambda: along(corner()[0]))),
        ("in the yard", "block.to_global(CORNER)", computed(lambda: along(corner()[1]))),
        ("on the page", "scene.project(that)", computed(lambda: "  ".join(f"{value:.0f}" for value in corner()[2]))),
        ("is it seen", "a ray from the eye to it", computed(lambda: corner()[3])),
        ("the box round the block", "block.bounds.size", computed(lambda: along(size()))),
    ]
    wide = widths()
    most = max(value for _, value in wide)
    curve = kit.chart(wide, marked=True, at=turned, x=(0, 360), x_ticks={0: "0°", 90: "90°", 180: "180°", 270: "270°", 360: "360°"}, y=(0.9, 1.5), y_ticks=(1, 1.2, most), y_tick_format=lambda value: f"{value:.2f}",
                      height=205)
    return kit.columns(
        kit.figure(box(space, over, position="relative"),
                   caption="Two rods are set at one place of the yard as the round begins. The one that is put at table.to_local(point) rides. The other was given the point as it is, and the table goes on under it. "
                           "The red round is the way of the corner, broken where the block stands before it; the pale one is the upright box round the block."),
        box(kit.table(rows, left=[1], heads=("the corner with the flag", "", ""), grid_template_columns="auto 1fr auto"),
            kit.figure(curve, label="How wide the upright box is, by how far the block is turned", caption=f"The block never changes. The box stands upright in the yard, so at 45° its square plan is {most:.2f} times as wide in it, and would be 1.41 if its edges were sharp: "
                       "bounds are for what a thing takes up, and not for how large it is."), gap=16),
        spans=(7, 5))

