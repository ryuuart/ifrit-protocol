"""One number read four ways: how far a place is from the edge. And a shadow, which says how high a thing stands."""

from math import cos, exp, pi, sin, tan

from sigil import Graphics, Path, fills, kit, shapes
from sigil.color import with_alpha
from sigil.compositor import stack
from sigil.elements import Shadow, box, canvas, paint, text
from sigil.motion import smoothstep
from sigil.plot import dimension, path, plot

from finish_on_outline.edges import fitted, lettered
from finish_on_outline.finishes import ENAMEL, INK, NIGHT, PAPER, RED, STOCK, STONE
from finish_on_outline.coats import glazed, mirrored
from finish_on_outline.room import TOWARD_WINDOW, WINDOW

GLOW, WIDE_GLOW, CAST, LINE = 14, 22.4, (0, 9, 12), 9


def dying(reach: float, room: float):
    """A glow by how far away it is: gone at the end of the room it is given."""
    return lambda away: exp(-away / reach) * (1 - away / room)


def room(*, border=2, glow=0, shadow=(0, 0, 0)):
    """How far a star's layers reach past its outline, and a unit over."""
    x, y, blur = shadow
    return border / 2 + max(glow * 3.2, max(abs(x), abs(y)) + blur * 1.5) + 1


def star(points, pointiness, *, border=2, glow=0, shadow=(0, 0, 0), size=(130, 130), reserved=None):
    """A star with its shadow, glow, fill and border, as large as its box less the room these need or are given."""
    needs = room(border=border, glow=glow, shadow=shadow)
    reserved = needs if reserved is None else reserved
    width, height = size
    outline = shapes.star(points, inner_radius=cos(pi / points) - sin(pi / points) / tan(pi / pointiness),
                          radius=min(size) / 2 - reserved, x=width / 2, y=height / 2)
    edge = border / 2
    layers = [(PAPER, -edge), (INK, -edge), (INK, edge)]
    if glow:
        reach = needs - 1
        places = [edge + (reach - edge) * step / 24 for step in range(25)]
        layers += [(with_alpha(RED, max(dying(glow, reach)(away), 0)), away) for away in places]
    else:
        layers.append(("transparent", edge))
    x, y, blur = shadow
    if not blur:
        return fills.distance(outline, *layers)
    shade = [(with_alpha("black", 0.8 * (1 - smoothstep(-1, 1, step / 8))), blur * step / 8) for step in range(-8, 9)]
    return stack(fills.distance(outline, *shade, x=x, y=y), fills.distance(outline, *layers))


def dressed_star(call, ground):
    return kit.well(box(width=130, height=130, background=call()), background=ground, height=146, padding=0)


STARS = [
    ("Blunt", lambda: star(6, 2), STOCK, "Pointiness 2, a plain polygon."),
    ("Deeper", lambda: star(6, 3.4), STOCK, "The same six points."),
    ("Deepest", lambda: star(6, 5), STOCK, "Nearly 6, where it is all points."),
    ("Twelve", lambda: star(12, 3), STOCK, "Twice as many, at 3."),
    ("Glow", lambda: star(6, 2.6, glow=GLOW), NIGHT, f"It takes {room(glow=GLOW):.0f} units all round."),
    ("Wider", lambda: star(6, 2.6, glow=WIDE_GLOW), NIGHT, f"This takes {room(glow=WIDE_GLOW):.0f}, and leaves less star."),
    ("Shadow", lambda: star(6, 2.6, shadow=CAST), STOCK, f"The distance again, moved. It takes {room(shadow=CAST):.0f}."),
    ("Border", lambda: star(6, 2.6, border=LINE), STOCK, "Half of it lies outside the edge."),
]


def contours():
    """The distance itself: a line every four units, inside the edge and out."""
    size = 452, 446
    letter = fitted(lettered("&", size=300, font_family="Didot", font_weight=700), 330, 320)
    _, _, wide, high = letter.bounds()
    left, top = (size[0] - wide) / 2, (size[1] - high) / 2
    placed = letter.transformed((1, 0, 0, 1, left, top))
    lines = fills.distance(placed, (STOCK, 0), (STOCK, 3.1), ("#a19c90", 3.1), ("#a19c90", 4), repeat=True)
    within = fills.distance(placed, ("#d8b9b4", 0), ("#d8b9b4", 3.1), (RED, 3.1), (RED, 4), repeat=True)

    def draw(pen: Graphics):
        pen.image(lines, 0, 0, *size)
        with pen.layer(clip=placed):
            pen.image(within, 0, 0, *size)
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(2)
        pen.path(placed)
    return kit.well(canvas(draw, width=size[0], height=size[1]), padding=0, height=size[1])


def readings():
    """What each layer makes of the distance, on one axis: less than 0 is inside."""
    away = [step / 2 for step in range(-40, 121)]
    end = room(glow=WIDE_GLOW) - 1
    return kit.chart(
        {"border": [(-LINE / 2, 0), (-LINE / 2, 1), (LINE / 2, 1), (LINE / 2, 0), (14, 0)],
         "glow": [(at, dying(WIDE_GLOW, end)(at) if at >= 0 else 0) for at in away if at >= 0],
         "shadow": [(at, 0.8 * (1 - smoothstep(-1, 1, (at - CAST[1]) / CAST[2]))) for at in away],
         "slope": [(at, min(max(-at, 0), 12) / 12) for at in away if at <= 0]},
        marked="glow", names_at={"border": 10, "glow": 27, "shadow": 14, "slope": -15},
        x_ticks={-20: "20 within", 0: "the edge", 20: "20", 40: "40", 60: "60 away"}, y_ticks=(0, 0.5, 1), height=384)


def reserved():
    """The room a wide glow needs, and the same glow with none."""
    needs = room(glow=WIDE_GLOW)
    side = 190
    inner = side - 2 * needs
    frame = plot(
        path(Path.rect(needs, needs, inner, inner), stroke=kit.DARK.ash, stroke_width=1, stroke_dasharray=(3, 3)),
        path(Path.rect(0, 0, side, side), stroke=kit.DARK.cool, stroke_width=1),
        dimension(f"{needs:.0f}", (0, side / 2), (needs, side / 2), offset=0, color="white"),
        origin=(0, 0), unit=1, position="absolute", inset=0, font_size=11)
    alone = {"glow": WIDE_GLOW, "size": (side, side)}
    return kit.comparison(
        kit.figure(kit.well(box(frame, width=side, height=side, background=star(6, 2.6, **alone), position="relative"), dark=True, height=206, padding=0),
                   caption="Its box is larger than it by that much on every side."),
        kit.figure(kit.well(box(width=side, height=side, background=star(6, 2.6, **alone, reserved=0.05 * side)), dark=True, height=206, padding=0),
                   caption="A larger star in the same box. The glow is cut off square."))


# How high it stands.

HEIGHTS = 0, 2, 6, 16, 40
BREADTH = WINDOW.width / WINDOW.distance        # how wide the window is, seen from the card
_X, _Y, _Z = TOWARD_WINDOW


def lifted(height: float) -> list[Shadow]:
    """The shadow of a thing so far above the card: moved away from the window, as soft as that is wide, and paler for it.

    The dark line of contact is there only where it touches.
    """
    contact = Shadow(0.8, 1.2, 2, color=with_alpha("black", 0.75 * exp(-height / 3)))
    thrown = Shadow(-_X / _Z * height, _Y / _Z * height, BREADTH * height + 1, color=with_alpha("black", 0.62 / (1 + height / 34)))
    return [contact, thrown]


BADGE, ASIDE = 100, 30         # how wide it is, and the room kept at the right and below for its shadow
PIN = Path.circle(BADGE / 2, BADGE / 2, BADGE / 2)


def badge(height: float):
    """A round enamel pin with a star for its keyline, so high above the card."""
    emblem = fitted(shapes.star(5), 54, 54)
    _, _, wide, high = emblem.bounds()
    return box(box(width=wide, height=high, border_shape=emblem, paint=mirrored(section="chisel", width=12, lean=0.7, crown=(0.1, 0.2))),
               width=BADGE, height=BADGE, flex_shrink=0, border_shape=PIN, align_items="center", justify_content="center", paint=[
                   paint.shadow(*lifted(height)), mirrored(section="round", width=7, lean=1),
                   glazed(ENAMEL, within=5.5, width=11, lean=0.5, crown=(0.62, 0.62))])


def side_on(height: float):
    """The pin from the side over its card, and the light that comes past its edges."""
    across = -_X / _Z * height
    soft = BREADTH * height / 2

    def draw(pen: Graphics):
        ground, middle, half, thick = pen.height - 9, (pen.width - ASIDE) / 2, BADGE / 2, 5
        under = ground - height
        for end in (middle - half, middle + half):
            pen.stroke(kit.PALETTE.sky)
            pen.stroke_width(0.8)
            pen.line(end + _X / _Z * 34, under - 34, end + across, ground)
        pen.no_stroke()
        pen.fill(kit.PALETTE.cell)
        pen.rect(0, ground, pen.width, 9)
        pen.fill(with_alpha(INK, 0.75 / (1 + height / 34)))
        pen.polygon([(middle - half + across - soft, ground), (middle + half + across + soft, ground),
                     (middle + half + across - soft, ground + 4), (middle - half + across + soft, ground + 4)])
        pen.fill(RED)
        pen.rect(middle - half, under - thick, BADGE, thick)
    return canvas(draw, height=86)


def heights():
    return kit.comparison(
        kit.figure(kit.well(badge(height), background=STONE, height=184, padding=(0, ASIDE, ASIDE, 0)), side_on(height),
                   kit.numeral(f"{height}", "units up" if not height else None, minor=True, font_size=26),
                   text(f"{lifted(height)[1].x:.0f} across, {lifted(height)[1].y:.0f} down, {lifted(height)[1].blur:.0f} soft", classes="caption"))
        for height in HEIGHTS)


SIGNED = {"font_family": "SignPainter", "font_weight": 600, "font_size": 54, "line_height": 1.1}
SEE_THROUGH = "#e4002b66"
UNDER = Shadow(5, 6, 0, color=INK)


def words_for_it():
    """The words a shadow has, each on something small."""
    def tile(**declared):
        return box(**{"width": 74, "height": 50, "background": PAPER, "border_radius": 9, **declared})

    def sign(color=RED, **declared):
        return text("Pies", color=color, **SIGNED, **declared)

    drop = [Shadow(step, step, color=INK) for step in range(1, 7)]
    split = [Shadow(step, step, color=STOCK) for step in (1, 2)] + [Shadow(step, step, color=INK) for step in (3, 4, 5)]
    shown = [
        ("Thinned", tile(box_shadow=Shadow(0, 12, 6, -8, "#000000a0")), "spread=-8", "Narrower than the thing."),
        ("As large", tile(box_shadow=Shadow(0, 12, 6, 0, "#000000a0")), "spread=0", "As it is without the word."),
        ("Grown", tile(box_shadow=Shadow(0, 0, 0, 8, RED)), "spread=8", "With no blur it is a second edge."),
        ("Within", tile(box_shadow=Shadow(0, 3, 5, 4, "#00000085", inset=True)), "inset=True, spread=4", "Grown inward from every side."),
        ("Drop shade", sign(text_shadow=drop), "text_shadow=[…]", "Six, a unit apart."),
        ("Split shade", sign(text_shadow=split), "text_shadow=[…]", "Two of the ground first."),
        ("Its box", tile(background=SEE_THROUGH, box_shadow=UNDER), "box_shadow", "Kept from under a see-through thing."),
        ("Its letters", sign(SEE_THROUGH, text_shadow=UNDER), "text_shadow", "Not kept: it shows through."),
        ("What is painted", sign(SEE_THROUGH, filter=f"drop-shadow(5px 6px 0 {INK})"), 'filter="drop-shadow()"', "Through, and as faint as the thing."),
    ]
    return kit.comparison((kit.figure(kit.well(what, height=112, padding=0), label=name, code=code, caption=said) for name, what, code, said in shown),
                          gap=12)
