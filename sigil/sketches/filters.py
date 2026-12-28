"""Filters: what each can do to a picture, and what none of them can know.

A street at night is built and photographed as the sheet opens. A filter is given that photograph, or something cut out of it, and
answers another picture. It is told how bright a point is shown and how much of it there is, and never how much light fell there,
how far off it was, or what it belongs to. Each part below is one of the things that follow from that, and how it is got round.

Move the pointer over the large picture to draw the line between the picture as it was taken and as it is finished. Click a frame
under it to take that step out of the chain, or to put it back. The squares of glass in part 7 are dragged.

Every word in code under a picture is the call that made it. ``street`` is then the part of the photograph that is shown, and
``short`` the same part six stops shorter.

EDIT THESE FIRST
  CHAIN: what the photograph is put through, the first running first.
  FILTERS: every filter of the library over its own call, each with what it is tried on.
  LAMPS, GLOBE, TUBE in `filters/street.py`: what gives light in the street, and how many times as bright as white it is.
  FOCUS, APERTURE: what the lens is set for in part 3, and how fast a thing goes soft that is nearer or farther.
  HALF_LIFE in `filters/gate.py`: the seconds in which half of a trail is gone.
"""

from functools import partial
from math import log10, sin, tau

import numpy as np

from filters import gate, holder, lens, light, order
from filters.showing import GROUND, cutout, framed, piece, plate, read
from filters.lens import blur_by, defocused
from filters.light import scattered
from filters.street import (
    BILL_AT, BOLLARD, CLOCK_AT, DENSITY, GLOBE_FAR, GLOBE_LEFT, GLOBE_RADIUS, GLOBE_RIGHT, HEIGHT, LIGHT, LONG_TAKE, NEON, OPEN_AT, SHORT, SHORT_TAKE, SIGN_AT,
    WATER_AT, WIDTH, WINDOW_AT, Part, bill_drawing, developed, encoded, past_the_bollard, picture, tubes,
)
from sigil import Graphics, fills, kit, scales, sketch, use_time
from sigil.compositor import shader, stack
from sigil.elements import Element, box, image, row, rule, text
from sigil.filters import (
    bevel, bloom, blur, bright_pass, brightness, color_matrix, contrast, css, displacement_map, drop_shadow, glow, grayscale, hue_rotate, invert,
    morphology, opacity, outline, saturate, sepia,
)
from sigil.masks import mask
from sigil.plot import dots, label, rules
from sigil.signals import computed, signal

INK, RED, ASH = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash

# The chain that finishes the photograph.

FRAME_EDGE = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(vec3<f32>(smoothstep(0.26, 0.72, length(uv - 0.5))), 1.0); }")

FINISH = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let color = sample(input0, uv);
    let shown = dot(color.rgb, vec3<f32>(0.299, 0.587, 0.114));
    let grain = (noise(uv * vec2<f32>(1360.0, 640.0) * 1.1) - 0.5) * params.grain * (1.0 - 0.7 * shown);
    let corners = 1.0 - params.corners * smoothstep(0.35, 0.8, length(uv - 0.5));
    return vec4<f32>(clamp(color.rgb * corners + grain, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""

COLD_SHADOWS = [1.04, 0, 0, 0, -0.012,
                0, 0.99, 0.02, 0, 0.006,
                0, 0.03, 0.90, 0, 0.030,
                0, 0, 0, 1, 0]


def edge_blur(drawing, std_deviation):
    """Soft toward the edge of the frame, as a cheap lens is. The library's blur is told one number for the whole of a picture."""
    return blur_by(drawing, FRAME_EDGE, std_deviation)


def finish(drawing, grain, corners):
    return shader(FINISH, drawing, grain=grain, corners=corners)


taken, short = LONG_TAKE, SHORT_TAKE
CONTACT = (232, 26, 184, 150)                   # what each step is shown on, at the size it has: a globe, its post, and dark windows

CHAIN = [                                       # what each step is called, and what it makes of the picture before it
    ("Lens", lambda taken: edge_blur(taken, std_deviation=5)),
    ("Damp air", lambda taken: scattered(taken, short, radius=150, strength=0.09)),
    ("Glare", lambda taken: scattered(taken, short, radius=32, strength=0.07)),
    ("Push", lambda taken: contrast(taken, 1.12)),
    ("Timing", lambda taken: color_matrix(taken, COLD_SHADOWS)),
    ("Print", lambda taken: finish(taken, grain=0.07, corners=0.5))]

# What the calls of part 2 are written with.

TURN = Part(858, 118, 330, 213)                 # the globe, the sign, the clock, the top of the bill and the café's board
FAR = Part(470, 176, 330, 213)                  # the lamps toward the far end
WET = Part(440, 420, 330, 213)                  # what lies in the water
street, lamps, wet, dimmer = TURN.taken(), FAR.taken(), WET.taken(), TURN.taken(-SHORT)
water = picture(np.repeat(WET.of(WATER_AT), 3, axis=2))

sign = tubes("HOTEL", 34, 9, color=NEON, width=3.2, room=24, down=False)
ripple = fills.turbulence(type="fractalNoise", base_frequency=(0.010, 0.085), num_octaves=2)
heat = fills.turbulence(type="fractalNoise", base_frequency=(0.05, 0.03), num_octaves=2)
CLEAR_AIR = [0, 0, 0, 0, 0.5, 0, 0, 0, 0, 0.5, 0, 0, 0, 0, 0.5, 0, 0, 0, 1, 0]
TUNGSTEN_TO_DAYLIGHT = [0.72, 0, 0, 0, 0,
                        0, 0.92, 0, 0, 0,
                        0, 0, 1.75, 0, 0,
                        0, 0, 0, 1, 0]


def enamel() -> Graphics:
    """Letters cut from sheet iron and enamelled, with room round them."""
    pen = Graphics(256, 120)
    pen.no_stroke()
    pen.fill("#f1e6cf")
    pen.text_style(font_family=kit.SANS, font_size=70, font_weight=800, letter_spacing=-1)
    pen.text_align("center", "middle")
    pen.text("CAFÉ", 128, 64)
    return pen


letters = enamel()
WALL = Part(40, 20, 256, 172, room=0)
wall = brightness(WALL.taken(), 0.75)

FILTERS = [
    # Tone and colour.
    (TURN, lambda: street, "As it was taken."),
    (TURN, lambda: brightness(street, 2), "Every number twice. A stop is less: it takes 64 to 90, not to 128."),
    (TURN, lambda: contrast(street, 1.6), "Away from the middle grey, so a night goes darker."),
    (TURN, lambda: saturate(street, 2), "Farther from its own grey."),
    (TURN, lambda: grayscale(street), "The red sign falls back among the bricks."),
    (TURN, lambda: sepia(street), "One brown for every hue."),
    (TURN, lambda: hue_rotate(street, "110deg"), "The sign turns green, and about as light as before."),
    (TURN, lambda: invert(street), "What a negative is: lamps are the dark places."),
    (TURN, lambda: stack(street, opacity(lamps, 0.5)), "A dissolve, half way: each is at half. Two exposures would add, and nothing would go darker."),
    (TURN, lambda: color_matrix(street, TUNGSTEN_TO_DAYLIGHT), "Lamplight balanced as if it were day."),
    # Softness.
    (FAR, lambda: lamps, "The far end, sharp."),
    (FAR, lambda: blur(lamps, 9), "A bell-shaped spread. No lens has one, as part 3 shows."),
    (FAR, lambda: blur(lamps, (16, 0), angle="-14deg"), "Along one line, as a hand that slipped."),
    (FAR, lambda: css(lamps, "blur(3px) contrast(1.5)"), "CSS's own text, left to right."),
    (FAR, lambda: morphology(lamps, "dilate", radius=3), "Bright grows over dark, by a square: round lamps get corners."),
    # Moved aside.
    (WET, lambda: wet, "What lies in the water, still."),
    (WET, lambda: displacement_map(wet, ripple, scale=26), "Each point from a little aside. The bollards sway too."),
    (WET, lambda: stack(wet, mask(displacement_map(wet, ripple, scale=26), water, mode="luminance")), "Kept to the water by a mask."),
    (TURN, lambda: displacement_map(street, heat, scale=9), "Finer and less: hot air over a grating."),
    (TURN, lambda: displacement_map(street, color_matrix(heat, CLEAR_AIR), scale=40), "A map of middle grey moves nothing."),
    # Shape.
    ("dark", lambda: sign, "The sign, cut out: glass tubes, and nothing round them."),
    ("dark", lambda: morphology(sign, "dilate", radius=1.6), "Driven too hard."),
    ("dark", lambda: morphology(sign, "erode", radius=0.9), "Starved to a thread."),
    ("dark", lambda: outline(sign, "#ffe3d6", width=1.5), "A line round it, with round corners."),
    ("dark", lambda: glow(sign, radius=17), "What is drawn, over its own light: dark letters would give as much."),
    ("wall", lambda: letters, "Enamelled iron on the wall."),
    ("wall", lambda: drop_shadow(letters, x=9, y=12, std_deviation=5), "Letters that stand off the wall."),
    ("wall", lambda: bevel(letters, size=5, depth=5), "Raised, and lit from the upper left."),
    ("wall", lambda: bevel(letters, size=5, depth=5, specular_exponent=40), "The same edge, glazed."),
    ("wall", lambda: drop_shadow(bevel(letters, size=5), x=5, y=7, std_deviation=3), "One in another: the innermost runs first."),
    # Light.
    (TURN, lambda: bright_pass(street, threshold=0.7), "What is bright, by itself. The bill is among the lamps."),
    (TURN, lambda: bright_pass(dimmer, threshold=0.19, knee=0.1), "The same of a take six stops shorter: lamps, and no paper."),
    (TURN, lambda: bloom(street, radius=60, threshold=0.7), "The picture under that light."),
    (TURN, lambda: bloom(street, radius=60, threshold=0.2), "Asked too low, the walls give light."),
    (TURN, lambda: bloom(brightness(street, 0.5), radius=60, threshold=0.7), "Darkened first, nothing is bright and nothing blooms."),
]
FAMILIES = [
    ("Tone and colour", "Each point is changed by itself.", 0, 10), ("Softness", "Each point is mixed with those round it.", 10, 15),
    ("Moved aside", "Each point is read from another.", 15, 20), ("Shape", "These go by where a drawing ends.", 20, 30), ("Light", "These go by how bright a point is shown.", 30, 35),
]

CELL = 256, 165


def specimen(entry) -> Element:
    on, call, caption = entry
    if isinstance(on, Part):
        shown = piece(call(), on, CELL[0])
    elif on == "wall":
        shown = cutout(call(), (letters.width, letters.height), *CELL, under=framed(wall, CELL[0], window=(0, 0, 256, 165), size=(256, 172), position="absolute", inset=0))
    else:
        shown = cutout(call(), (sign.width, sign.height), *CELL, ground=GROUND)
    return plate(shown, code=kit.source(call), caption=caption)


def every_filter() -> list[Element]:
    return [kit.section(name, kit.comparison(*map(specimen, FILTERS[start:end]), columns=5), note=note, minor=True) for name, note, start, end in FAMILIES]


def outside() -> Element:
    """Six filters on a picture that fills its frame and on a sign that does not, with the largest change that each made."""
    calls = {
        "drop_shadow": partial(drop_shadow, x=6, y=8, std_deviation=4, color="#6d8cff"), "outline": partial(outline, color="#ffffff", width=2), "bevel": partial(bevel, size=4),
        "glow": partial(glow, radius=17), "bloom": partial(bloom, radius=40, threshold=0.5), "blur": partial(blur, std_deviation=4),
    }
    size = round(TURN.width + 120), round(TURN.height + 120)
    fills_it = read([street, *(call(street) for call in calls.values())], *size)
    small = sign.width, sign.height
    back = lambda node: stack(shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(0.03, 0.035, 0.05, 1.0); }"), node)
    stands = read([back(sign), *(back(call(sign)) for call in calls.values())], round(small[0]), round(small[1]))

    def cell(name, call, at):
        def said(pictures):
            most = int(np.abs(pictures[at] - pictures[0]).max())
            return text(f"changed by up to {most} of 255" if most else "changed by 0", color=RED if not most else ASH, font_weight=700 if not most else 400, classes="caption")
        return plate(piece(call(street), TURN, 210), said(fills_it), cutout(back(call(sign)), small, 210, 88, ground="#08090d", scale=0.8), said(stands), label=name)

    return kit.section("What has no outside has no outline", kit.comparison(*(cell(name, call, at + 1) for at, (name, call) in enumerate(calls.items()))), minor=True,
                       note="Above, the photograph, which fills its frame. Below, the sign, cut out. The first four go by where a drawing ends, and a photograph ends nowhere. Nothing says so but the picture.")


# Part 1.

def brightest(rows: np.ndarray, place, across: float, down: float, share: float) -> float:
    """How bright something in the street is: the strongest of its three colours, at the place that so great a share of it is darker than."""
    x, y = place.seen
    part = rows[round((y - down) * DENSITY):round((y + down) * DENSITY), round((x - across) * DENSITY):round((x + across) * DENSITY)]
    return float(np.percentile(part.max(-1), 100 * share))


FOUND = {
    "Far window": brightest(LIGHT, WINDOW_AT, 6, 10, 0.5), "Bill": brightest(LIGHT, BILL_AT, 30, 40, 0.6), "Clock": brightest(LIGHT, CLOCK_AT, 34, 12, 0.93),
    "Café's board": brightest(LIGHT, OPEN_AT, 40, 14, 0.7), "Sign": brightest(LIGHT, SIGN_AT, 18, 90, 0.97), "Globe": brightest(LIGHT, GLOBE_RIGHT, 8, 8, 0.5),
}
number = lambda amount: round(255 * float(encoded(np.array(min(amount, 1.0)))))


def held() -> Element:
    window = (840, 74, 356, 348)
    stops = (0, -1, -2, -4, -6)
    said = ("Globe, sign, clock and board are each at 255 in their strongest colour.", "The bill is grey. The board turns from yellow to amber.", "The tubes are red to the core. The globe has not moved.", "The globe has its first tint, and the bill is all but gone.", "At last it is not white but cream. What else gives light is dim.")
    left, top, across, down = window
    rows = LIGHT[top * DENSITY:(top + down) * DENSITY, left * DENSITY:(left + across) * DENSITY]
    strips = [kit.figure(image(developed(rows, stop), width=164, height=164 * down / across), label="As it was taken" if not stop else f"{-stop} stop{'s' if stop < -1 else ''} less", caption=words)
              for stop, words in zip(stops, said)]
    shown = {"on a screen": lambda x: number(x)}
    marks = [(amount, number(amount)) for amount in FOUND.values()]
    spots = {"Far window": (8, 12, "left"), "Bill": (-6, -7, "right"), "Clock": (0, 18, "center"), "Café's board": (0, -8, "center"), "Sign": (0, 18, "center"), "Globe": (0, -8, "center")}
    curve = kit.chart(shown, rules(x=1, stroke=ASH, stroke_dasharray=(2, 3)), dots(marks, radius=3.5, fill=INK),
                      *(label(name, FOUND[name], number(FOUND[name]), offset=(dx, dy), text_align=side) for name, (dx, dy, side) in spots.items()),
                      x=scales.log((0.01, 64)), y=(0, 290), y_ticks=(0, 64, 128, 192, 255), x_ticks={0.01: "0.01", 0.1: "0.1", 1: "white", 10: "10", 64: "64"}, names_at=0.04, height=196)
    globe = FOUND["Globe"]
    return kit.section("What the picture could not hold", kit.columns(
        box(kit.comparison(*strips), kit.figure(curve, caption="Light across, by tens, and the number that the picture has for it. Past white the line is flat: everything there is 255. Of a thing with a hue it is the strongest of its three colours."), gap=20),
        box(kit.numeral(f"{globe:.0f}", "×", caption="as bright as white is the globe beside the hotel's sign. The picture has 255 for it, and 255 for what is a tenth of that. Below, the strongest of the three colours of each: the clock is cyan, and its red is not at 255."),
            kit.table([(name, f"{amount:.2g}", number(amount), f"{np.log2(amount):+.1f}") for name, amount in sorted(FOUND.items(), key=lambda pair: pair[1])], heads=("", "light", "in the picture", "stops"), marked=5), gap=20),
        spans=(8, 4)), index=1, note="A shorter exposure is the same light, less of it. What is brighter than white in the first is told apart only in a later one.")


# Part 3.

FOCUS = {"The bollard": BOLLARD.distance, "The bill": BILL_AT.distance, "The far window": WINDOW_AT.distance}
APERTURE = 42
RACK = 7.0                                      # seconds to go through the street and back


def rail(at) -> Element:
    place = lambda distance: (log10(distance) - log10(3)) / (log10(60) - log10(3))
    marks = [(place(each.distance), f"{each.distance:.1f}") for each in (BOLLARD, BILL_AT, GLOBE_FAR)] + [(place(WINDOW_AT.distance), f"{WINDOW_AT.distance:.0f} m")]
    return kit.timeline(marks, at=computed(lambda: place(at())) if callable(at) else place(at))


def rack() -> Element:
    time = use_time()
    near, far = BOLLARD.distance, WINDOW_AT.distance
    focus = computed(lambda: near * (far / near) ** (0.5 - 0.5 * sin(tau * time() / RACK - 1.1)))
    wide = 325
    stills = [plate(framed(defocused(focus=distance, aperture=APERTURE), wide), rail(distance), label=name, caption=f"focus={distance:.1f}") for name, distance in FOCUS.items()]
    moving = plate(framed(computed(lambda: defocused(focus=focus(), aperture=APERTURE)), wide), rail(focus), label="Racked", caption=computed(lambda: f"focus={focus():.1f}"))
    return kit.comparison(*stills, moving)


def discs() -> Element:
    x, y = GLOBE_FAR.seen
    window = (x - 40, y - 60, 96, 96)
    street = LONG_TAKE
    three = [
        ("The number, by a bell", lambda: blur(street, 9), "The lamp is a white of 255, and there is no more of it to spread."),
        ("The number, by a disc", lambda: defocused(street, focus=1.6, aperture=22, times=1), "The form is right, and it is hardly less dull."),
        ("The light, by a disc", lambda: defocused(street, focus=1.6, aperture=22, times=64), "Six stops shorter the lamp is not white yet, so the program knows how much there is."),
    ]
    middles = [int(read(lambda: framed(way(), 96, window=window), 96, 96)[60, 40].max()) for _, way, _ in three]
    return kit.comparison(*(plate(framed(way(), 287, window=window), label=name, code=kit.source(way), caption=f"{said} Its middle is {middle}.")
                            for (name, way, said), middle in zip(three, middles)))


def reach_of_focus() -> Element:
    curves = {name: (lambda distance, focus=focus: lens.width_of_disc(distance, focus, APERTURE)) for name, focus in FOCUS.items()}
    return kit.chart(curves, x=scales.log((3.6, 60)), y=(0, 34), x_ticks=(3.6, 6, 12, 24, 54), y_ticks=(0, 10, 20, 30), marked="The bill", height=230)


def maps() -> Element:
    size = 318, 420
    bill = Graphics(*size)
    bill.no_stroke()
    bill.fill("#241a12")
    bill.rect(0, 0, *size)
    bill.image(bill_drawing(290, 406), 14, 14, 290, 406)
    white, slant, edge = (shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(vec3<f32>(" + soft + "), 1.0); }") for soft in (
        "1.0", "clamp(abs(uv.y - 0.42) * 3.0, 0.0, 1.0)", "clamp(length((uv - 0.5) * vec2<f32>(1.0, 1.32)) * 2.0 - 0.35, 0.0, 1.0)"))

    paper = [
        ("Everywhere", lambda: blur_by(bill, white, 5), white, "One number for the whole, which is all that blur() takes."),
        ("By a slant", lambda: blur_by(bill, slant, 5), slant, "A sheet that lies tilted: one line of it is sharp."),
        ("By the edge of a lens", lambda: blur_by(bill, edge, 5), edge, "The middle holds its rules, and the corners lose theirs."),
    ]
    street, short, near, view = past_the_bollard()
    x, y = view
    places = [
        ("By how near a thing is", BILL_AT, "The bill can be read. The bollard before it is out of focus, and its soft edge lies over the bill."),
        ("The same, set for the bollard", BOLLARD, "Now the bollard is sharp to its edge, and the bill's light, though it is spread, does not come over it."),
    ]

    def under_its_map(name, shown, map_, wide, size, code, caption):
        return plate(framed(shown, wide, window=(0, 0, *size), size=size), row(framed(map_, 58, window=(0, 0, *size), size=size), text("its map", classes="caption"), gap=8, align_items="flex-end"),
                     label=name, code=code, caption=caption)
    return kit.columns(
        kit.comparison(*(under_its_map(name, way(), map_, 210, size, kit.source(way), said) for name, way, map_, said in paper)),
        kit.comparison(*(under_its_map(name, defocused(street, focus=place.distance, aperture=34, short=short, near=near, size=view, most=22, readings=2400), near, 325, view,
                                       f"defocused(street, focus={place.distance:.1f}, aperture=34, short=short, near=near)", said) for name, place, said in places)), spans=(6, 6))


def softness() -> Element:
    return kit.section("Where it is soft", kit.comparison(
        plate(framed(blur(LONG_TAKE, 9), 670), label="A filter", code="blur(street, 9)", caption="It spreads the number. Lamps go to smudges, and what is near is as soft as what is far."),
        plate(framed(defocused(focus=BOLLARD.distance, aperture=APERTURE), 670), label="A lens", code="defocused(street, focus=3.6, aperture=42)",
                   caption="It spreads the light, by how far off each thing is. Each lamp is the form of the iris, and the word is made of its discs.")),
        kit.columns(box(discs(), gap=0), kit.figure(reach_of_focus(), label="How wide each disc is", caption="Its radius in units, by the metres to the thing, on a scale by tens. It grows faster on the near side."), spans=(8, 4)),
        kit.section("The focus racked", rack(), minor=True, note="One aperture. What moves is the plane that is sharp, and never how soft the rest may be."),
        kit.section("Softness by a map", maps(), minor=True, note="Any drawing says how soft each place is. In the first three its map is white where it is soft, and in the last two where a thing is near."),
        index=3, note="The library's blur is one bell for a whole picture. Discs, and a softness that is drawn, are written here in two short programs.")


# Part 4.

def spreading() -> Element:
    pictures, risen = light.bill_and_lamp()
    found = light.reaches()
    size, words = light.neon()
    called, declared, beside, bare_wall = light.stained()
    ways = [
        ("shadow", "Under", f'filter="drop-shadow(0 0 {light.SPREAD}px {light.HALO})"', "The letter covers its light."),
        ("glow", "Under, by glow", f'filter=partial(glow, radius={2 * light.SPREAD}, color="{light.HALO}")', "The same thing by another name, and another number."),
        ("added", "Over, and added", 'mix_blend_mode="plus-lighter"', "The light falls on the letter too."),
        ("hang", "Added, and hung low", f'mix_blend_mode="plus-lighter", translate_y={light.HANG}', "Two changes at once, so it proves neither."),
    ]
    bare = light.inside("none")
    return kit.section("Light that spreads",
        kit.section("What counts as bright", light.gates(), minor=True, note="At the left of each pair what is taken for light, and at the right that light spread, which is all that bloom adds. Down, the threshold; across, the knee."),
        kit.section("A bill is not a lamp", kit.columns(
            box(kit.figure(kit.table(risen, heads=("light added, of 255", "by the picture", "by the lamps"), marked=0),
                           caption="The bill is shown nearly as white as the globe, so by the picture it glows as much and more. The second takes its light from the exposure six stops shorter, where paper is black and a globe is worth 26."),
                kit.figure(light.gate_chart(), label="The gate at 0.6", caption="What share is taken of a point, by how bright it is shown. With no knee an edge flickers in and out of the light as it moves."), gap=20),
            kit.comparison(*(plate(shown, code=code) for code, shown in pictures)), spans=(4, 8)), minor=True, note="bloom takes its light from the picture that it falls on. Written here, the light may come from another."),
        kit.section("The near and the broad", light.halves(), kit.columns(
            kit.figure(light.reach_chart(found), label="Twelve, said two ways", caption="How bright it is so many units past a white edge. For blur, a layer's blur and a shadow 12 is one deviation. For glow and bloom it is two, so the same number goes half as far."),
            kit.figure(kit.table([(text(old, classes="code"), text(new, classes="code")) for old, new in light.WORDS], heads=("a bloom written whole", "the library's words for it"), left=[1],
                                 grid_template_columns="128px 1fr"), caption="Eleven settings, and where each is found when the light is a layer like any other."),
            kit.figure(row(called, declared, justify_content="space-between"), kit.table([("bloom(wall and lamp)", *beside[0]), ("the lamp, filter=bloom", *beside[1]), ("the wall", *bare_wall)], heads=("5 units past the lamp", "red", "green", "blue"), marked=1),
                       label="A light that is declared is laid as paint", caption="Round an element its halo covers the wall and takes the blue away. Called on a picture with the wall in it, light only adds."), spans=(4, 4, 4)), minor=True,
            note="light = bright_pass(…), laid over the drawing twice. In red, what differs from the column at its left. Deviations in units."),
        kit.section("Under the letters or over them", kit.comparison(*(plate(
            light.monitor(way, tube=False, width=325), light.monitor(way, tube=True, width=325), light.monitor(way, tube=True, width=325, height=96, scale=3.4, x=-40, y=0),
            kit.output({"middle of a stroke": f"{light.inside(way)}", "with no light": f"{bare}"}), label=name, code=code, caption=said) for way, name, code, said in ways)), minor=True,
            note=f"One deviation, {light.SPREAD}, and one centre. Then behind the tube of a monitor, and close to. The lines and the dark corners cut the light and the letter alike."),
        kit.columns(
            kit.section("The colour is not in the tube", kit.comparison(*(plate(cutout(node, size, 287, 110, ground="#0a0a0d", scale=287 / size[0]), label=name, code=code) for name, code, node in words)), minor=True,
                        note="A tube is so bright that it burns out pale. The red is in the light round it."),
            kit.section("Out of the frame", kit.comparison(*(plate(shown, kit.output({"along the left edge": f"{edge} of 255"}), label=name, code=code) for name, code, shown, edge in light.cropped())), minor=True,
                        note="A lamp stands just past the left edge."), spans=(8, 4)),
        kit.section("Halation", kit.columns(
            box(kit.figure(light.section_of_film(), caption="Light that slants past 42° cannot leave the far face. It lands 1.8 times as far off as the base is thick, or farther, and the red layer, which lies lowest, is reached first."),
                kit.figure(light.ring_chart(light.rings()), label="The red that comes back", caption=f"By units from the middle, as a share of its most. Of a point there is none nearer than {light.OFF * light.BASE:.0f} less its radius. The globe is {GLOBE_RADIUS * gate.METRE / GLOBE_LEFT.distance:.0f} in radius: what one side of it throws lands beyond the other, so past its rim there is no gap, and it only falls."), gap=20),
            kit.comparison(*(plate(*shown, label=name, code=code) for name, code, shown in light.halation())), spans=(4, 8)), minor=True,
            note="A second picture, made by the film. Above, a pinhole before a lamp: each point comes back as a ring. Below, the globe, whose rings add to a red fringe with no gap."),
        index=4, note="Light scatters in glass and in damp air. It belongs to what is bright, and falls on everything.")


# Part 5.

def which_first() -> Element:
    (white_first, blue_first), apart = order.lists()
    columns = [kit.figure(*(part for code, shown in both for part in (shown, text(code, classes="code", height=42))), kit.output({"at most": f"{most} of 255", "on the whole": f"{mean:.1f}"}), label=name, caption=said)
               for name, both, most, mean, said in order.crossing()]
    return kit.section("Which first", kit.comparison(
        plate(white_first[1], code=white_first[0], caption="The blue light is that of the letters with their thin white edge."),
        plate(blue_first[1], code=blue_first[0], caption=f"The white one is given the blue light too, and spreads that. The two are {apart} of 255 apart.")),
        kit.section("One pair changes places and hardly anything happens", kit.comparison(*columns), minor=True, note="Each pair both ways, one round the other: the inner runs first. Under them, how far the two pictures are apart."),
        index=5, note="An element may be given a list of filters. The first runs first, and the next is given what it made.")


# Part 6.

def trails() -> Element:
    shutter = gate.Gate()
    left = gate.left_over()
    small, quarter = 440, 325
    gone = gate.frames_to_nothing()
    fade = lambda half: f'previous().faded({1 - gate.kept(half, 1 / 60):.3f}, "#000000")'
    return kit.section("The last exposure, left in the gate",
        plate(shutter.over_the_street(1360), code=f'stack(solid("#000000"), {fade(gate.HALF_LIFE)}, layer(lamps, blend_mode="plus-lighter"))',
              caption=f"Two riders pass each other. Half of what is in the gate is gone in {gate.HALF_LIFE:g} s. The halo is made of what is in it, and is not put back."),
        kit.section("What it is made of", kit.comparison(
            plate(framed(LONG_TAKE, quarter, window=gate.WINDOW), label="The street", caption="One photograph, which stands still."),
            plate(shutter.alone(quarter), label="This exposure", caption="The lamps alone, held out by whatever is nearer than they are. The street's map of nearness says where."),
            plate(shutter.trail_alone(quarter), label="What is in the gate", caption="Each frame leaves a share of itself to the next. It is laid over the street as light."),
            plate(shutter.everything(quarter), label="Were the street put in with them", caption="What stands still is laid on itself until it is white, and what moves passes behind it.")), minor=True),
        kit.section("How long it lasts", kit.comparison(*(plate(shutter.over_the_street(small, half_life=half, bodies=False), label=f"Half gone in {half:g} s", code=fade(half)) for half in gate.HALVES)),
            kit.columns(
                kit.figure(kit.table([(f"{half:g} s", f"{gate.kept(half, 1 / 60):.1%}", f"{gate.kept(half, 1 / 24):.1%}", f"{half * 60 * np.log2(255):.0f}", f"{ended}") for half, ended in zip(gate.HALVES, gone)],
                                     heads=("half gone in", "kept at 60 a second", "at 24", "frames to nothing, by halves", "counted"), left=[], marked=2),
                           caption="What is kept is of a frame, and a trail is as long as a time, so the share is worked out from how long the last frame was. A slow fade ends early: once its share of what is left is less than one level of 255, faded() takes a whole level."),
                kit.figure(kit.chart(left, rules(y=12, stroke=ASH, stroke_dasharray=(2, 3)), x=(0, 160), y=(0, 255), y_ticks=(0, 64, 128, 192, 255), x_ticks=(0, 60, 120), marked="layer(opacity=)", names_at={"layer(opacity=)": 80, "faded()": 14}, height=170),
                           label="What is left at the end", caption=f"The red of one flash by frames, over a ground of 12. By an opacity it stops at {left['layer(opacity=)'][-1][1]} and leaves a ghost. faded() arrives."),
                plate(shutter.over_the_street(small, half_life=1.4, opened=0.012, bodies=False), label="A lens in the loop", code="shader(OPENED, blur(previous(), 2.2), by=0.012)",
                      caption="Each frame is drawn out and softened a little before it is laid back. What is older has been through it oftener, so it is wider and farther out."), spans=(4, 4, 4)),
            minor=True),
        index=6, note="Only what gives light may leave a trail, and only where it was seen. So the lamps of the two riders are drawn apart, and stand behind what is nearer.")


# Part 7.

def in_a_holder() -> Element:
    no = lambda words: text(words, color=RED, font_weight=700)
    return kit.section("In a holder before the lens", kit.columns(
        plate(holder.matte_box(900, 492), code='backdrop_filter="blur(7px)"', caption="Five squares of glass, which can be dragged. Each takes in what is under it, the glass under it too. The call is that of the ground glass."),
        kit.figure(kit.table([
            ("a function round a drawing", "the drawing, at the size it is shown at", "within that size", "yes"),
            ("filter=", "what the element painted, and no more", "past the box, by the library's own", no("only if its box has a background")),
            ("backdrop_filter=", "what the page has under the element", "inside its outline", "yes"),
        ], heads=("where it stands", "what it is given", "where it may draw", "keeps the frame before"), left=[1, 2, 3], grid_template_columns="84px 1fr 1fr 92px"), limits(), label="Where a filter stands"), spans=(8, 4)),
        kit.comparison(*(plate(shown, label=name, code=code) for name, code, shown in holder.slates())), index=7, note="A filter may be round a drawing, on an element, or before what lies beneath one.")


def limits() -> Element:
    past = lambda **said: box(text("PAST", font_size=30, font_weight=800, color="#f1e6cf"), background="transparent", **said)
    field = lambda *things: box(*things, height=74, background="#101114", align_items="flex-start", justify_content="center", padding_left=24)
    return kit.comparison(
        plate(field(past(filter=partial(drop_shadow, x=40, color="#e4002b"))), code='filter=partial(drop_shadow, x=40, color="#e4002b")', caption="The library's own says how far it reaches."),
        plate(field(past(filter=holder.aside)), code="filter=aside", caption="A sketch's own cannot. What it lays past the ink is cut."),
        plate(holder.passing("filter"), code="filter=lingering", caption="A lamp to and fro, and no trail. filter= is given what is drawn, cut close: as the lamp moves, that is another picture."),
        plate(holder.passing("filter", background="transparent"), code='background="transparent", filter=lingering', caption="A background that shows nothing holds the picture to the box, and the trail stays."), columns=2)


# The head.

def head() -> Element:
    time = use_time()
    hand = signal(None)
    kept = signal(frozenset(range(len(CHAIN))))
    line = computed(lambda: hand() if hand() is not None else 0.5 + 0.30 * sin(tau * time() / 24 - 0.95))

    def after(steps: int):
        node = LONG_TAKE
        for at in sorted(kept()):
            if at < steps:
                node = CHAIN[at][1](node)
        return node

    big = box(
        framed(LONG_TAKE, WIDTH),
        box(box(framed(computed(lambda: after(len(CHAIN))), WIDTH), position="absolute", right=0, top=0), position="absolute", top=0, bottom=0, right=0, overflow="hidden",
            width=computed(lambda: WIDTH * (1 - line()))),
        box(position="absolute", top=0, bottom=0, width=1, background="#ffffffcc", left=computed(lambda: WIDTH * line())),
        text("As it was taken", classes="on_picture", left=16), text("As it is finished", classes="on_picture", right=16),
        width=WIDTH, height=HEIGHT, position="relative", overflow="hidden",
        on_pointer_move=lambda event: hand.set(min(max((event.x - 40) / WIDTH, 0), 1)), on_pointer_leave=lambda: hand.set(None))

    wide = (WIDTH - 6 * 12) / 7

    def contact(at: int) -> Element:
        name, call = ("Plain", lambda: taken) if at < 0 else CHAIN[at]
        toggle = (lambda: None) if at < 0 else (lambda: kept.set(kept() ^ {at}))
        return box(framed(computed(lambda: after(at + 1)), wide, window=CONTACT), text(name if at < 0 else f"{at + 1}  {name}", classes="label"), text(kit.source(call), classes="code"), gap=6, on_click=toggle,
                   opacity=computed(lambda: 1 if at < 0 or at in kept() else 0.35), width=wide)

    return box(big, row(*(contact(at) for at in range(-1, len(CHAIN))), gap=12, align_items="flex-start"), gap=12)


@sketch(size=(1440, 11970), capture_at=1.85, fps=60)
def filters() -> Element:
    return kit.stage(
        head(),
        held(),
        kit.section("Every filter, where it matters", *every_filter(), outside(), index=2, note="Each over its own call, on a part of the street or on something cut out of it. The sizes are in units of the picture."),
        softness(),
        spreading(),
        which_first(),
        trails(),
        in_a_holder(),
        title="Filters",
        subtitle="A filter is given a picture, and knows only what reached it.",
        footer="The street is a model, photographed as the sheet opens. What stands in the water is the street seen from under the ground, since the renderer mirrors no body in another. What was measured was read off these pictures, and off runs of them as the sheet opened. "
               "Not shown: a filter that is told how far off a thing is, or how bright it was past white, since none of the library's is.",
        stylesheet=[kit.STYLESHEET, *light.TUBE_RULES, *holder.RULES, rule(".title", font_size=72),
                    rule(".on_picture", position="absolute", bottom=12, color="#ffffff", font_size=12, font_weight=600)],
    )
