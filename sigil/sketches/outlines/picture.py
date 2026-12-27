"""A picture cut into nine: where it is cut, how many of its pixels make a unit, and how large it is drawn are three numbers."""

from collections.abc import Callable
from math import pi, sin, tau

from outlines import gilt
from outlines.drawn import INK, RED, wrong
from outlines.nine import Framed, draw_nine, shared
from sigil import Graphics, Image, kit, render, sketch, use_time
from sigil.compositor import shader, solid, stack
from sigil.elements import Element, box, canvas, image, paint, row
from sigil.signals import computed

FINE = 8                                        # pixels to a millimetre in the picture that most of these are cut from
CUT = gilt.CORNER * FINE
STOCK = "#ffffff"
OAK, CRIMSON, AZURE = gilt.frame(FINE), gilt.frame(FINE, tint="#8d1626"), gilt.frame(FINE, tint="#1d3f7c")


def sliced(picture: Image, **said) -> Callable:
    """The nine parts as a step of an element's paint, over its box."""
    return lambda graphics, placed: draw_nine(graphics, picture, *placed.place[2:4], CUT, **said)


def direct(picture: Image, **said) -> Callable:
    """The nine parts drawn by the pen, over a canvas."""
    return lambda pen: draw_nine(pen, picture, pen.width, pen.height, CUT, **said)


def source() -> Element:
    """The picture as it is, one pixel to a unit, with its four cuts."""
    def cuts(pen: Graphics):
        far = OAK.width - CUT
        pen.no_stroke()
        pen.fill("#e4002b33")
        for x, y, wide, high in ((CUT, 0, far - CUT, CUT), (CUT, far, far - CUT, CUT), (0, CUT, CUT, far - CUT), (far, CUT, CUT, far - CUT)):
            pen.rect(x, y, wide, high)
        pen.stroke(RED)
        pen.stroke_width(1.5)
        for at in (CUT, far):
            pen.line(at, -14, at, OAK.width + 14)
            pen.line(-14, at, OAK.width + 14, at)
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(2.5)
        for x in (0, far):
            for y in (0, far):
                pen.rect(x, y, CUT, CUT)
    side = OAK.width
    return kit.figure(kit.well(box(image(OAK, width=side, height=side), canvas(cuts, position="absolute", inset=0), width=side, height=side, position="relative"), height=344),
                      label="The picture, one pixel to a unit",
                      caption=f"{side} pixels a side, cut at {CUT} and {side - CUT}. Ink keeps, red gives. An edge gives along itself alone, and is {gilt.RUN // gilt.ROPE} turns of "
                              f"rope and {gilt.RUN / gilt.BEAD:.0f} beads long.")


def edges() -> Element:
    """What an edge does with the room there is for it."""
    def one(name: str, call: str, remark: str, how: dict, good: bool) -> Element:
        return kit.figure(kit.well(box(width=314, height=112, **how), height=138), label=name if good else wrong(name), code=call, caption=remark)

    corner = shared(CUT / 3, 314, 112)          # and an edge is as long as a corner in this picture

    def off(graphics, placed):
        draw_nine(graphics, OAK, *placed.place[2:4], CUT - 1.1 * FINE, 3)
    return kit.comparison(
        one("Round", 'repeat="round"', "It comes again as often as fits best, and the last part ends where the corner begins.", {"background": Framed(OAK, CUT, 3)}, True),
        one("Stretched", 'repeat="stretch"', f"One edge has to fill {(314 - 2 * corner) / corner:.1f} times its length across, and {(112 - 2 * corner) / corner:.1f} down. Beads are lozenges.", {"paint": [sliced(OAK, density=3, repeat="stretch")]}, False),
        one("Spaced", 'repeat="space"', "It keeps its length, and what is over is dealt out between. A rope has no gaps.", {"paint": [sliced(OAK, density=3, repeat="space")]}, False),
        one("Round, and cut elsewhere", f"cut={CUT - 1.1 * FINE:.0f}", "The edge is not a whole number of turns, so at each joint one is broken.", {"paint": [off]}, False), columns=2)


def pixels() -> list[Element]:
    """The third number: how many pixels make a unit."""
    def said(density: int) -> Element:
        across = shared(CUT / density, 206, 132)
        return kit.figure(kit.well(box(width=206, height=132, background=Framed(AZURE, CUT, density)), height=158), label=f"density={density}",
                          caption=f"Corners of {across:.0f} units" + (f", where {CUT / density:.0f} were asked for. Two of those do not fit." if across < CUT / density else "."))

    def fine(density: int) -> Element:
        picture, corner, large = gilt.frame(3 * density), 36, 158
        cut = corner * density
        crop = lambda pen: pen.image(picture, 0, 0, large, large, source_rect=(0, 0, cut, cut), image_rendering="pixelated")
        return kit.figure(kit.well(row(box(width=84, height=108, background=Framed(picture, cut, density)), canvas(crop, width=large, height=large), gap=14, align_items="center"), height=174),
                          label=f"{picture.width} pixels, density={density}", caption=f"A corner is 36 units, of {cut} pixels a side. At the right it is {large / corner:.1f} times as large.")
    return [kit.comparison(*(said(each) for each in (1, 2, 4))), kit.comparison(*(fine(each) for each in (1, 2, 4)))]


def light() -> Element:
    """A corner and its edge turned four times, and all of a frame cut from one picture."""
    turned = gilt.frame(FINE, turned=True)

    width, height, room = 430, 134, 34

    def one(picture: Image, name: str, good: bool, remark: str) -> Element:
        def suns(pen: Graphics):
            """An arrow outside each corner, as its light falls."""
            for quarter, (x, y) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
                with pen.state():
                    pen.translate(room + x * width + (2 * x - 1) * 19, room + y * height + (2 * y - 1) * 4)
                    pen.rotate(pi / 4 + (0 if good else quarter * pi / 2))
                    color = INK if good or not quarter else RED
                    pen.stroke(color)
                    pen.stroke_width(2)
                    pen.line(-12, 0, 6, 0)
                    pen.no_stroke()
                    pen.fill(color)
                    pen.polygon([(13, 0), (3, -5), (3, 5)])
        return kit.figure(kit.well(box(canvas(suns, position="absolute", inset=-room), width=width, height=height, position="relative", background=Framed(picture, CUT, 2)), height=184),
                          label=name if good else wrong(name), caption=remark)
    return kit.comparison(one(OAK, "Four corners of one picture", True, "An arrow for the light of each. It falls from the upper left on all four."),
                          one(turned, "One corner and its edge, turned four times", False, "The light has gone round with them. The lower edge is lit from below, and the frame looks hollow there."))


LENS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = vec2<f32>(textureDimensions(input0));
    let pixel = floor(params.at * size + (uv - 0.5) * size / params.near);
    return textureLoad(input0, vec2<i32>(pixel), 0);
}
"""


def still(element: Element, width: int, height: int) -> Image:
    """An element as it is drawn alone, a pixel to a unit."""
    return render(sketch(size=(width, height))(lambda: element), 0)


def ways() -> Element:
    """Three ways to draw one frame, and a joint of each from near: the pixels that it was drawn in, twelve times as large."""
    width, height = 173, 113                    # both odd, so that what meets in the middle meets between two pixels
    joint = (0.5, 22 / height)                  # two parts lie between the corners of the top edge, and meet here

    def drawn(pen: Graphics):
        pen.clear(STOCK)
        direct(CRIMSON, density=2)(pen)

    def one(name: str, call: str, remark: str, how: Element, seen) -> Element:
        lens = box(width=width, height=height, background=shader(LENS, seen, at=joint, near=12))
        return kit.figure(kit.well(row(how, lens, gap=14, align_items="center"), height=138), label=name, code=call, caption=remark)
    size = {"width": width, "height": height}

    def painted() -> Element:
        return box(**size, paint=[paint.fill(STOCK), sliced(CRIMSON, density=2)])
    return kit.comparison(
        one("A step of an element's paint", "paint=[sliced(crimson)]", "A rectangle of the picture at a time. Where two meet between two pixels both are soft, and the white under them shows.",
            painted(), still(painted(), width, height)),
        one("The pen", "canvas(direct(crimson))", "The same rectangles by the same function, into a canvas. The threads are the same.", canvas(drawn, **size), still(canvas(drawn, **size), width, height)),
        one("One fill", "background=Framed(crimson, cut=96)", "Each place asks where in the picture it comes from, and stays half a pixel inside its own part. Nothing meets, and nothing shows.",
            box(**size, background=[Framed(CRIMSON, CUT, 2), STOCK]), stack(solid(STOCK), Framed(CRIMSON, CUT, 2)(width, height))))


def lowered(loop: float) -> Element:
    """A frame that goes on being made lower when its two corners have met."""
    time = use_time()
    height = computed(lambda: 76 + 52 * sin(tau * (time() / loop + 0.31)))
    width = computed(lambda: 450 + 170 * sin(tau * (time() / loop + 0.72)))
    corner = computed(lambda: shared(CUT / 2, width(), height()))

    def one(name: str, good: bool, remark, **how) -> Element:
        return kit.figure(kit.well(box(width=width, height=height, **how), height=158),
                          label=name if good else wrong(name), caption=remark)
    return kit.comparison(
        one("All corners by one share", True, computed(lambda: f"{width():.0f} × {height():.0f}, corners {corner():.0f} × {corner():.0f}. Two of 48 need 96, and below that all four shrink alike."), background=Framed(CRIMSON, CUT, 2)),
        one("Each side by itself", False, computed(lambda: f"{width():.0f} × {height():.0f}, corners 48 × {min(48, height() / 2):.0f}. There was room across, so they kept that, and are squashed."),
            paint=[sliced(CRIMSON, density=2, each_side_by_itself=True)]))
