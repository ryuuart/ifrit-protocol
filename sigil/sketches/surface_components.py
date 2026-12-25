"""One card worn five ways: its ground is a setting, and what it shows is a child.

The same card takes a flat colour, a gradient and a colour that moves
with the clock. The last two hold a pill of blue gel, one always small,
and one small for two seconds and large for the next two. Five cards stand
in three equal columns, and in the sixth place stands the card itself, as
it is written. Beside them are the height of the second pill and the colour of
the live ground, each worked out from the clock, now and for the seconds before.

Under the cards the gel is taken apart. It is seen large with its lengths
marked by letters, nearly all of them shares of its height; then a step at a time,
each alone and over those before it; then at six heights in a row.

EDIT THESE FIRST
  card() — the component: a title, a ground and what stands under them.
  TINT — the gel's colour, from which all of its own are mixed.
  SHARES — the lengths of the gel, each a share of its height.
  gel() — the pill, painted step by step from its halo to its highlight.
"""

from functools import partial
from inspect import getsource
from math import sin

from sigil import Graphics, Path, kit, sketch
from sigil.color import css, mix, rgba, with_alpha
from sigil.elements import Shadow, Tree, box, canvas, grid, linear_gradient, paint, radial_gradient, rule, text

INK, GREY, RED = kit.PALETTE.figure, kit.PALETTE.cool, kit.PALETTE.warm
NIGHT, MIST = kit.DARK.background, kit.DARK.ash
FADE = linear_gradient("to bottom right", NIGHT, MIST)
DEEP = mix(NIGHT, RED, 0.35, space="srgb")
SMALL, LARGE, WIDE = 36, 80, 112
HEIGHTS = (20, SMALL, 56, LARGE, 112, 140)
SECONDS = 8
FIELD = 900  # the width of the eight columns the large gel stands on

TINT = (0.10, 0.64, 0.96)
PALE = (0.78, 0.96, 1)
# What the body is from its top to its foot: how far down, and how much of what is mixed into the tint.
BODY = [(0, 0.82, "black"), (0.18, 0.52, "black"), (0.49, 0.22, "black"), (0.68, 0, "black"), (0.88, 0.52, PALE), (1, 0.60, "black")]
SHARES = {
    "ends, radius": 0.5,
    "halo, down": 0.14,
    "halo, blur": 0.22,
    "highlight, down": 0.045,
    "highlight, height": 0.435,
    "highlight, radius": 0.2175,
    "recess, spread": 0.09,
    "recess, down": 0.06,
    "recess, blur": 0.12,
}
LETTERS = dict(zip(SHARES, "abcdefghi"))
STEPS = [
    ("Halo", "paint.shadow(Shadow(…))", "Light from under it, on what is behind."),
    ("Body", "paint.fill(body)", "Six stops, all mixed from one blue."),
    ("Glow", 'paint.layer(…, blend_mode="screen")', "White low down, screened over the body."),
    ("Vignette", "paint.fill(vignette)", "Darker away from the middle."),
    ("Outline", 'paint.stroke(…, align="inside")', "One unit, whatever the height."),
    ("Recess", "paint.shadow(Shadow(…, inset=True))", "A shade within, a dark and a lit rim."),
    ("Highlight", "paint.layer(paint.fill(…), clip=True)", "White over its upper half."),
]


def card(title, ground, content):
    """A title over what it holds."""
    return kit.well(
        text(title, classes="label"),
        content,
        background=ground,
        classes="card",
        dark=True,
    )


def told(words, value):
    return box(text(words, classes="caption", color=kit.DARK.foreground), kit.numeral(value, minor=True, font_size=22), classes="told")


def centred(content):
    return box(content, flex_grow=1, align_items="center", justify_content="center")


def wave(time):
    return 0.5 + 0.5 * sin(time)


def live(time):
    return mix(DEEP, RED, wave(time), space="srgb")


def height(time):
    return SMALL if time % 4 < 2 else LARGE


def channels(color):
    return [round(255 * channel) for channel in rgba(color)[:3]]


def named(color):
    """A colour as six digits: none here is seen through."""
    return css(color)[:7]


tint = partial(mix, TINT, space="srgb")


def gel(height, steps=slice(None)):
    """A pill of gel: light from under it, a recess and a lit edge, and a highlight across its upper half."""
    ends, halo_down, halo_blur, down, deep, corner, spread, fallen, blur = (share * height for share in SHARES.values())
    body = linear_gradient(*((tint(other, amount), at) for at, amount, other in BODY))
    glow = linear_gradient(("#ffffff00", 0.55), (with_alpha(tint("white", 0.86), 0.64), 0.865),
                           (with_alpha(tint("white", 0.25), 0.154), 1))
    vignette = radial_gradient("transparent", ("transparent", 0.37), ((0.015, 0.035, 0.08, 0.34), 0.67))
    # White at the top of the highlight, and gone a little before its foot.
    lit, tall = SHARES["highlight, down"], SHARES["highlight, height"]
    highlight = linear_gradient(((1, 1, 1, 0.9), lit), ("#ffffff00", lit + 0.92 * tall))

    def lens(across, _):
        return Path.rounded_rect(0.028 * across, down, 0.944 * across, deep, corner)

    return box(width=WIDE, height=height, flex_shrink=0, border_radius=ends, paint=[
        paint.shadow(Shadow(0, halo_down, halo_blur, color=with_alpha(tint("white", 0.15), 0.24))),
        paint.fill(body),
        paint.layer(paint.fill(glow), blend_mode="screen", clip=True),
        paint.fill(vignette),
        paint.stroke(with_alpha(tint("black", 0.55), 0.6), align="inside"),
        paint.shadow(
            Shadow(-0.36, -0.77, 0.6, 0.885, (0.015, 0.035, 0.09, 0.72), inset=True),
            Shadow(0.36, 0.77, 0.6, 0.885, (0.82, 0.94, 1, 0.85), inset=True),
            Shadow(0, fallen, blur, spread, with_alpha(tint("black", 0.64), 0.315), inset=True)),
        paint.layer(paint.fill(highlight, lens), clip=True),
    ][steps])


def cards(time):
    """The five cards, each over the call that made it, and the function they all are."""
    worn = [
        ("NIGHT", lambda: card("Solid", NIGHT, told("The ground is one flat colour.", NIGHT))),
        ("FADE", lambda: card("Gradient", FADE, told("The same setting takes a gradient.", f"{NIGHT} to {MIST}"))),
        ("live", lambda: card("Live ground", live(time), told("The colour is worked out every frame.", named(live(time))))),
        ("SMALL", lambda: card("Gel, fixed size", NIGHT, centred(gel(SMALL)))),
        ("height(time)", lambda: card("Gel, resizing", NIGHT, centred(gel(height(time))))),
    ]
    return grid(
        (kit.figure(call(), kit.listing(kit.source(call), marked=word, classes="call")) for word, call in worn),
        kit.figure(kit.well(text("The card itself", classes="label"),
                            kit.listing(*getsource(card).splitlines(), marked=("ground", "content"), font_size=11), classes="card"),
                   text("What differs from card to card is what it is given.", classes="caption")),
        grid_template_columns="repeat(3, 1fr)", gap=(18, 20))


def trace(time):
    """The height of the resizing gel over the last seconds, between its two heights."""
    def draw(pen: Graphics):
        across, foot = pen.width - 30, pen.height - 6
        rise = (foot - 6) / (LARGE - SMALL)
        pen.text_style(kit.SANS, 11, font_variant_numeric="tabular-nums")
        pen.text_align("right", "middle")
        for high in (SMALL, LARGE):
            pen.stroke(kit.PALETTE.rule)
            pen.line(0, foot - rise * (high - SMALL), across, foot - rise * (high - SMALL))
            pen.no_stroke()
            pen.fill(kit.PALETTE.ash)
            pen.text(f"{high}", pen.width, foot - rise * (high - SMALL))
        turns = [time - SECONDS, *(2 * turn for turn in range(int((time - SECONDS) // 2) + 1, int(time // 2) + 1)), time]
        points = [(across * (1 + (at - time) / SECONDS), foot - rise * (height((start + end) / 2) - SMALL))
                  for start, end in zip(turns, turns[1:]) for at in (start, end)]
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(2.5)
        pen.polygon(points, closed=False)
        pen.no_stroke()
        pen.fill(RED)
        pen.circle(*points[-1], 5)

    return canvas(draw, height=74)


def readings(time):
    """What moves on the sheet: the height of one gel, and the colour of one ground."""
    past = [time - SECONDS * (1 - (place + 0.5) / 80) for place in range(80)]
    now, other = height(time), height(time + 2)
    return [
        kit.section("The gel that is resized", kit.numeral(f"{now}", "units", caption=f"high for two seconds, then {other} for the next two"),
                    trace(time), code="height(time)"),
        kit.section("The live ground", box(kit.strip([(live(at), wave(at)) for at in past], height=84),
                                           kit.timeline([(second / SECONDS, f"\N{MINUS SIGN}{SECONDS - second} s" if second < SECONDS else "now")
                                                         for second in range(0, SECONDS + 1, 2)]), margin_right=30),
                    kit.table([(name, least, most, text(now, color=RED, font_weight=700)) for name, least, most, now in
                               zip(("red", "green", "blue"), channels(DEEP), channels(RED), channels(live(time)))],
                              heads=("Channel, of 255", "at its darkest", "at its reddest", "now")),
                    code="mix(DEEP, RED, wave(time))", minor=True),
    ]


def large():
    """The large gel four and a half times as large, with its lengths marked beside it by the letters of the table.

    A fine line goes from either end of a length to the part of the gel it is measured on.
    """
    left, top, scale = 196, 44, 4.5
    across, high = scale * WIDE, scale * LARGE
    share = SHARES
    ends = share["ends, radius"] * high
    corner = share["highlight, radius"] * high

    # Those that go down, one after another: where the first starts, and which side of the gel they stand on.
    runs = [(0, -1, ["highlight, down", "highlight, height"]), (1, -1, ["halo, down", "halo, blur"]),
            (0, 1, ["recess, spread", "recess, down", "recess, blur"])]
    marks, levels = [], []
    for at, side, names in runs:
        levels.append((at, side))
        for name in names:
            beside = dict(left=left + across + 20) if side > 0 else dict(right=FIELD - left + 20, flex_direction="row-reverse")
            marks.append(kit.dimension(f"{LETTERS[name]}   {share[name]:g}", orientation="vertical", position="absolute",
                                       top=top + at * high, height=share[name] * high, **beside))
            at += share[name]
            levels.append((at, side))

    def draw(pen: Graphics):
        look = kit.DARK
        pen.text_style(kit.SANS, 11, font_variant_numeric="tabular-nums")
        # From each length to the flat of the gel's top or of its foot, where all of them are measured.
        pen.stroke((1, 1, 1, 0.35))
        for at, side in levels:
            start, end = (left - 20, left + ends) if side < 0 else (left + across - ends, left + across + 20)
            pen.line(start, top + at * high, end, top + at * high)
        # The radius of an end and of the highlight, each from its middle outward.
        for x, y, name, way in ((left + across - ends, top + high / 2, "ends, radius", 1),
                                (left + 0.028 * across + corner, top + share["highlight, down"] * high + corner,
                                 "highlight, radius", -1)):
            pen.stroke("white")
            pen.line(x, y, x + way * share[name] * high, y)
            pen.no_stroke()
            pen.fill("white")
            pen.circle(x, y, 2.5)
            pen.text_align("right" if way > 0 else "left", "middle")
            pen.text(f"{LETTERS[name]}   {share[name]:g}", x - way * 9, y)
        # The stops of the body, on a scale of its height.
        x = left + across + 104
        pen.stroke(look.cool)
        pen.line(x, top, x, top + high)
        for at, amount, other in BODY:
            y = top + at * high
            pen.stroke(look.cool)
            pen.line(x, y, x + 7, y)
            pen.no_stroke()
            pen.fill(tint(other, amount))
            pen.rect(x + 12, y - 5, 10, 10)
            pen.fill(look.figure)
            pen.text_align("left", "middle")
            pen.text(f"{at:g}", x + 28, y)

    return kit.well(
        box(gel(LARGE), position="absolute", left=left, top=top, scale=scale, transform_origin="0 0"),
        canvas(draw, position="absolute", inset=0), marks, dark=True, height=556, position="relative")


def shares(now):
    """Every length of the gel as a share of its height, and what it comes to at the two heights the cards show."""
    def column(high):
        live = high == now
        return lambda words: text(words, color=RED if live else INK, font_weight=700 if live else 400)

    small, big = column(SMALL), column(LARGE)
    return kit.table(
        [(kit.tag(LETTERS[name], name), f"{share:.4f}".rstrip("0"), small(f"{share * SMALL:.1f}"), big(f"{share * LARGE:.1f}"))
         for name, share in SHARES.items()],
        heads=("", "share", small(f"at {SMALL}"), big(f"at {LARGE}")))


def stops():
    """What the body is mixed of from its top to its foot, each beside the place its scale has it at."""
    return kit.section("Its body is mixed from one blue", kit.table(
        [(kit.legend([(tint(other, amount), f"{at:g}")]), "pale blue" if other is PALE else other if amount else "nothing", f"{amount:.0%}")
         for at, amount, other in BODY], heads=("How far down", "mixed in", "of it")), code="tint(other, amount)", minor=True)


def apart():
    """Each step of the paint alone, and over those before it."""
    return kit.comparison(
        kit.figure(box(kit.well(gel(60, slice(place, place + 1)), background=kit.PALETTE.sky, height=112),
                       kit.well(gel(60, slice(place + 1)), dark=True, height=112)),
                   kit.listing(code, font_size=11, line_height=1.25, white_space="pre-wrap", min_height=28), text(said, classes="caption"),
                   index=place + 1, label=name)
        for place, (name, code, said) in enumerate(STEPS))


def heights(now):
    return kit.comparison(
        kit.figure(kit.well(gel(high), dark=True, height=196),
                   kit.numeral(f"{high}", None if place else "units high", minor=True, color=RED if high == now else INK))
        for place, high in enumerate(HEIGHTS))


@sketch(size=(1440, 2030), capture_at=2.5)
class SurfaceComponents:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=[
            kit.STYLESHEET,
            rule(".card", height=208, padding=14, align_items="stretch", justify_content="flex-start", gap=6),
            rule(".told", flex_grow=1, justify_content="space-between"),
            rule(".call", font_size=11, line_height=1.25, white_space="pre-wrap", min_height=42),
        ])

    def draw(self):
        time = self.context.clock.time
        now = height(time)
        self.tree.render(kit.stage(
            kit.columns(
                kit.section("Five cards", cards(time), note="In red, what each is given that the others are not.",
                            code="card(title, ground, content)"),
                readings(time), spans=(8, 4)),
            kit.columns(
                kit.section("The gel, four and a half times as large", large(),
                            note="Its lengths, and at the right the stops of its body.", code="box(gel(LARGE), scale=4.5)"),
                kit.section("Its lengths are shares of its height", shares(now),
                            text("Its width, its outline and the two lines of its rim are the same at every height.", classes="caption"),
                            stops()),
                spans=(8, 4)),
            kit.section("Laid down in seven steps", apart(),
                        note="Above, each step alone on grey. Under it, with all those before it.", code="box(paint=[…])"),
            kit.section("At any height", heights(now),
                        note="Each end is a half circle. Once the gel is higher than it is wide, it stands on them.", code="gel(height)"),
            title="One card, worn five ways",
            subtitle="What it stands on is a setting, and what it shows is a child. "
                     "Two of them hold a pill of gel, which is painted, not a picture.",
        ))
        return self.tree
