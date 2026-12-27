"""The gloss of the web of 2006, which is no material: a flat picture with a white shape on it and its reflection under it.

There was no window here to dress, only a page in somebody else's. So what
was a lens in gel is a sign for one: half of the badge is lightened, under
one hard curve that belongs to no lamp. The floor is wet, which is to say a
weak mirror. It is not smooth, so what stands in it dies away with depth.
"""

from sigil import Gradient, Path, shapes
from sigil.elements import Shadow, box, linear_gradient, paint, row, text
from sigil.signals import computed, signal

from interface_gloss import glass
from interface_gloss.controls import Dress, hears, lit, part
from interface_gloss.lights import PIXEL

LETTERS = dict(font_family="Arial Rounded MT Bold, SF Pro Rounded", line_height=1.05)
PINK, LIME, BRIGHT = ("#ff6fa8", "#e01466"), ("#c2ee4a", "#66b51c"), ("#dcff74", "#7fd02c")


def curved(width, height):
    """The upper half of a shape under one shallow curve, which sags in the middle."""
    return Path.from_svg(f"M {-width} {-height} H {2 * width} V {0.42 * height} Q {width / 2} {0.66 * height} {-width} {0.42 * height} Z")


def glossed(colors, rim="#ffffff"):
    """A ramp, a white shape over the upper half, and a line. ``curved`` is asked past the outline, so the coat has a clean rim."""
    return [
        paint.shadow(Shadow(0, 2, 4, color="#00000055")),
        paint.layer(paint.fill(linear_gradient(*colors)), paint.fill(linear_gradient(("#ffffffd0", 0), ("#ffffff38", 0.55)), curved), clip=True),
        paint.stroke(rim, 2, align="inside"),
    ]


def wet(depth: float, faded: float = 0.42):
    """What stands on a wet floor: it is painted again, upside down, and that is let die away over ``depth``."""
    def step(pen, placed):
        paint.children(pen, placed)
        width, height = placed.place[2:4]
        with pen.layer(opacity=faded):
            with pen.state():
                pen.translate(0, 2 * height + 1)
                pen.scale(1, -1)
                paint.children(pen, placed)
            with pen.layer(blend_mode="destination-in"):
                pen.no_stroke()
                pen.fill(Gradient.linear(0, height, 0, height + depth, [("#000000ff", 0), ("#00000000", 1)]))
                pen.rect(-30, height, width + 60, height + 20)

    step.paints_children = True
    return step


def badge(size: float):
    star = shapes.star(18, inner_radius=0.86)
    return box(text("free", font_size=17, **LETTERS), text("tides!", font_size=21, **LETTERS), width=size, height=size, border_shape=star, color="white",
               align_items="center", justify_content="center", rotate="-12deg", paint=[*glossed(PINK), paint.content])


def page(dress: Dress) -> list:
    """What is in the browser: a name, a badge and one button, all three on the floor."""
    glossy = Gradient.linear(0, 8, 0, 62, [("#59b7f2", 0), ("#1c7fd0", 0.52), ("#0a5fae", 0.53), ("#2f97e2", 1)])
    name = box(text("tidr", font_size=60, color=glossy, **LETTERS),
               text("beta", font_size=13, color="#ff7a1a", position="absolute", left=112, top=2, **LETTERS), position="relative")
    over, down, hand = lit()
    joined = signal(False)
    hand.release = lambda: (down.set(0), over.peek() and joined.set(not joined.peek()))
    word = text(computed(lambda: "You are in" if joined() else "Join in"), font_size=20, color="white", text_shadow=Shadow(0, -1, color="#3f7a10"), **LETTERS)
    # A page has a picture for each of a button's states: another ramp under the pointer, and pressed the picture moves a pixel.
    join = hears(part(dress, "join", word, width=134, height=42, border_radius=21, over=over, down=down, translate_y=computed(lambda: PIXEL * down())), hand, dress)
    stands = row(name, join, align_items="flex-end", gap=22, paint=[wet(30)], height=66)
    return [
        box(position="absolute", inset=0, background=linear_gradient(("#dfeefb", 0), ("#ffffff", 0.62), ("#eef3f7", 0.63), ("#ffffff", 1))),
        box(stands, position="absolute", left=22, top=46),
        box(badge(86), position="absolute", right=30, top=8),
    ]



def turned_to(states: dict):
    """The steps of whichever picture the state of the button asks for."""
    pictures = {state: paint.layer(*steps) for state, steps in states.items()}

    def step(pen, placed):
        own = placed.own
        pictures["down" if own.get("down") else "over" if own.get("over") else "rest"](pen, placed)

    return step


def dress() -> Dress:
    return Dress(type=glass.TYPE, finishes={"join": [turned_to({"rest": glossed(LIME, "#4d9410"), "over": glossed(BRIGHT, "#4d9410"), "down": glossed(LIME[::-1], "#3c7a0a")})]})
