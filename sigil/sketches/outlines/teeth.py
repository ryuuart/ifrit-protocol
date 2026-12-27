"""Things that are counted: teeth, cuts, turns and stitches. A length is given, about how far apart is given, and what comes out is whole."""

from collections.abc import Callable
from math import cos, pi, sin, tau

import numpy as np

from outlines.drawn import ASH, CARD, INK, RED, drawing, filled, lined, placed, wrong
from outlines.things import Stamp, Ticket, steps
from sigil import Path, arrange, kit, paths, shapes, use_time
from sigil.elements import Element
from sigil.plot import label, path, rules
from sigil.signals import computed


def torn(stations: np.ndarray, width: float, height: float, pin: float) -> Path:
    """A strip of paper whose upper edge is torn along holes at some places."""
    return paths.subtract(Path.rect(0, 0, width, height), *(Path.circle(x, 0, pin / 2) for x in stations))


def strips(gauge: float) -> Element:
    """Four ways to put teeth on an edge that is not a whole number of them long."""
    apart, width, high = 20 / gauge, 34, 4.6
    first = 24                                  # the edge that was drawn
    stretched = torn(np.arange(steps(first, apart) + 1) * first / steps(first, apart), first, high, 1).transformed((width / first, 0, 0, 1, 0, 0))
    dealt = np.array([place.x for place in arrange.along(Path.line(0, 0, width, 0), spacing=apart)])
    whole = np.linspace(0, width, steps(width, apart) + 1)
    seen = (-1.2, -1.4, width + 2.4, high + 2.8)

    def one(name, code: str, outline: Path, remark: str, *marks) -> Element:
        return kit.figure(drawing(*filled(outline, CARD), *lined(outline, INK, 1.75), *marks, of=seen, height=88), label=name, code=code, caption=remark)
    left = width - dealt[-1]
    broken = Path.line(dealt[-1] + 0.5, 0, width, 0)
    return kit.comparison(
        one(wrong("Stretched"), "border_shape=path", stretched, f"{steps(first, apart)} teeth of {width / steps(first, apart):.2f} mm. The pins are ovals, and the gauge is another."),
        one(wrong("Dealt by a spacing"), f"arrange.along(edge, spacing={apart:.3f})", torn(dealt, width, high, 1),
            f"{len(dealt) - 1} of {apart:.3f} mm, and {left:.2f} mm left over: the last tooth is broken.", *lined(broken, RED, 4)),
        one("A whole number", f"round({width} / {apart:.3f}) == {len(whole) - 1}", torn(whole, width, high, 1),
            f"{len(whole) - 1} of {whole[1]:.3f} mm. A corner stands on a hole, so the next stamp begins where this one ends."), columns=3)


def corners(gauge: float) -> list[Element]:
    """A corner of four stamps, from near, by the two machines that make them."""
    apart = 20 / gauge
    at = np.arange(-4, 5) * apart

    def one(name, across: float, down: float, remark: str, stray: bool) -> Element:
        holes = [(x, 0) for x in at] + [(0, y) for y in at if stray or y != 0]
        if stray:                               # two rows that were punched one after another
            holes = [(x + across, 0) for x in at] + [(0, y + down) for y in at]
        pin = Path.circle(0, 0, 0.5)
        sheet = paths.subtract(Path.rect(-6, -4, 12, 8), *(placed(pin, x, y) for x, y in holes))
        near = [(x, y) for x, y in holes if abs(x) < 0.9 * apart / 2 + 0.3 and abs(y) < 0.9 * apart / 2 + 0.3]
        return kit.figure(drawing(*filled(sheet, CARD), *lined(sheet, ASH, 1), *(path(placed(pin, x, y), stroke=RED if stray else INK, stroke_width=3) for x, y in near),
                                  of=(-3.3, -3.3, 6.6, 6.6), height=210), label=name, caption=remark)
    return [
        one("A comb", 0, 0, "Three sides at a stroke. Its rows share the pin at the corner, which is what this sheet's stamps do.", False),
        one("A line", 0.34 * apart, -0.3 * apart, "A row at a time. Two rows cross as they will, and no two corners are alike.", True)]


def pitch(gauge: float, loop: float) -> Element:
    """How far apart the teeth are, over how wide the stamp is. It jumps where a tooth more fits better."""
    apart, time = 20 / gauge, use_time()
    wide = computed(lambda: 30 - 9 * sin(tau * time() / loop + 0.6))
    widths = np.linspace(20, 40, 1601)
    pitches = np.array([width / steps(width, apart) for width in widths])
    tears = np.flatnonzero(np.abs(np.diff(pitches)) > 0.01)
    runs = np.split(np.stack([widths, pitches], -1), tears + 1)
    low, high = pitches.min(), pitches.max()
    stamp = Stamp(gauge)
    now = computed(lambda: wide() / steps(wide(), apart))
    chart = kit.figure(kit.chart(
        np.concatenate([piece for run in runs for piece in (run, [[run[-1][0], np.nan]])]),
        rules(y=apart, stroke=RED, stroke_dasharray=(4, 3)), at=wide,
        x=(20, 40), y=(1.36, 1.5), height=214),
        label="From one tooth to the next, mm, over the width of the stamp, mm",
        caption=f"A tooth is added where the edge is half a tooth too long. Between 20 and 40 mm the pitch is never less than {low:.3f} nor more than {high:.3f}, "
                f"and the gauge says {apart:.3f}, which is the dashed line.")

    def live() -> list:
        outline = placed(stamp(wide(), 17), -wide() / 2, -8.5)
        return [path(outline, fill=CARD, stroke=INK, stroke_width=1.5), label(f"{stamp.teeth(wide(), 17)[0]}", 0, 0, font_size=64, font_weight=700, color=RED)]
    shown = kit.figure(drawing(computed(live), of=(-22, -10, 44, 20), height=214),
                       label=computed(lambda: f"{wide():.1f} mm, {now():.3f} from one to the next"), caption="The same stamp as it is made wider and narrower.")
    return kit.columns(chart, shown, *corners(gauge), spans=(5, 3, 2, 2))


def others() -> Element:
    """The same rule on a tear line, a rope, a stitched edge and a cog."""
    ticket = Ticket()

    def tear() -> Element:
        cards = [(15, 0), (22, 25), (32, 50)]
        lines = []
        for height, x in cards:
            outline = placed(shapes.inset(20, height, corner_radius=1.5), x, 33 - height)
            cut = Path.lines([(x + 10, 33 - height + y0, x + 10, 33 - height + y1) for _, y0, _, y1 in ticket.cuts(20, height)])
            lines += [*filled(outline, CARD), *lined(outline, ASH, 1), *lined(cut, INK, 2.5),
                      label(f"{len(ticket.cuts(20, height))}", x + 15, 33 - height / 2, font_size=18, font_weight=700, color=RED)]
        return drawing(*lines, of=(-3, -2, 76, 37), height=150)

    def rope() -> Element:
        strand = Path.ellipse(0, 0, 3.3, 1.45)

        def twist(end: float, y: float) -> list:
            count = steps(end, 3.4)
            within = Path.rect(0, y - 2.3, end, 4.6)
            turned = [paths.intersect(placed(strand, at * end / count, y, -0.85), within) for at in range(count + 1)]
            return [*(path(each, fill=CARD, stroke=INK, stroke_width=1.25) for each in turned if each.segments()),
                    label(f"{count}", end + 4.4, y, font_size=18, font_weight=700, color=RED)]
        return drawing(*twist(30, 4), *twist(43, 15), *twist(61, 26), of=(-3, -2.5, 76, 35), height=150)

    def stitched() -> Element:
        patch = shapes.xywh(0, 0, 62, 29, corner_radius=9, corner_shape="squircle")
        seam = shapes.xywh(2.4, 2.4, 57.2, 24.2, corner_radius=6.6, corner_shape="squircle")
        count = steps(seam.length(), 3)
        each = seam.length() / count
        ends = [(seam.point_at_length(at * each)[:2], seam.point_at_length((at + 0.62) * each)[:2]) for at in range(count)]
        return drawing(*filled(patch, CARD), *lined(patch, ASH, 1), *lined(Path.lines([(*start, *end) for start, end in ends]), INK, 2.75),
                       label(f"{count}", 31, 14.5, font_size=34, font_weight=700, color=RED), of=(-7, -3, 76, 35), height=150)

    def cogs() -> Element:
        def cog(count: int, x: float, turn: float) -> list:
            radius = count * 3.1 / tau          # so that a tooth is as long on both
            places = [((at + part) * tau / count + turn, radius + out) for at in range(count) for part, out in ((-0.23, -1.05), (-0.10, 0.8), (0.10, 0.8), (0.23, -1.05))]
            outline = Path.polygon([(x + far * cos(angle), far * sin(angle)) for angle, far in places])
            return [*filled(outline, CARD), *lined(outline, INK, 1.5), label(f"{count}", x, 0, font_size=24 if count > 20 else 18, font_weight=700, color=RED)]
        small, large = 13, 31
        apart = (small + large) * 3.1 / tau
        return drawing(*cog(large, -7, 0), *cog(small, -7 + apart, pi + pi / small), of=(-28, -17, 56, 34), height=150)

    def one(name: str, remark: str, shown: Callable[[], Element]) -> Element:
        return kit.figure(shown(), label=name, caption=remark)
    return kit.comparison(
        one("Cuts of a tear line", "A cut and its gap are about 2 mm, from bite to bite, with half a gap of card at both ends.", tear),
        one("Turns of a rope", "About 3.4 mm each. A rope that ends in the middle of a turn comes undone.", rope),
        one("Stitches round a patch", "One dash and its gap are a whole share of the seam, so the last meets the first. The dash is 62% of that.", stitched),
        one("Teeth of a cog", "Here the count is given, and the radius has to follow. Two that mesh have one length of tooth.", cogs))
