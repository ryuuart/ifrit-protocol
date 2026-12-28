"""Filters: what each can do to a picture, and what none of them can know.

A street at night is built and photographed as the sheet opens. A filter is given that photograph, or something cut out of it, and
answers another picture. It is told how bright a point is shown and how much of it there is, and never how much light fell there,
how far off it was, or what it belongs to. Each part below is one of the things that follow from that, and how it is got round.

Move the pointer over the large picture to draw the line between the picture as it was taken and as it is finished. Click a frame
under it to take that step out of the chain, or to put it back. The squares of glass in part 7 are dragged.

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
from filters.street import (
    BILL_AT, BOLLARD, CLOCK_AT, DENSITY, GLOBE_RIGHT, HEIGHT, LIGHT, LONG_TAKE, NEAR_MAP, NEON, OPEN_AT, SIGN_AT, WATER_AT, WIDTH, WINDOW_AT,
    Part, bill_drawing, developed, encoded, picture, tubes,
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

FRAME_EDGE = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(vec3<f32>(smoothstep(0.32, 0.78, length(uv - 0.5))), 1.0); }")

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
    return lens.blur_by(drawing, FRAME_EDGE, std_deviation)


def finish(drawing, grain, corners):
    return shader(FINISH, drawing, grain=grain, corners=corners)


CHAIN = [
    ("Lens", partial(edge_blur, std_deviation=5), "edge_blur, std_deviation=5"),
    ("Damp air", partial(bloom, radius=130, threshold=0.8, strength=0.9), "bloom, radius=130, strength=0.9"),
    ("Glare", partial(bloom, radius=20, threshold=0.9, strength=0.5), "bloom, radius=20, strength=0.5"),
    ("Push", partial(contrast, amount=1.18), "contrast, amount=1.18"),
    ("Timing", partial(color_matrix, values=COLD_SHADOWS), "color_matrix, COLD_SHADOWS"),
    ("Print", partial(finish, grain=0.05, corners=0.5), "finish, grain=0.05")]

# What the calls of part 2 are written with.

TURN = Part(858, 118, 330, 213)                 # the globe, the sign, the clock, the top of the bill and the café's board
FAR = Part(470, 176, 330, 213)                  # the lamps toward the far end
WET = Part(440, 420, 330, 213)                  # what lies in the water
street, lamps, wet = TURN.taken(), FAR.taken(), WET.taken()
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
    (TURN, lambda: stack(street, opacity(lamps, 0.5)), "Two exposures on one frame, the second at half."),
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
    ("wall", lambda: letters, "Enamelled iron on the wall."),
    ("wall", lambda: drop_shadow(letters, x=9, y=12, std_deviation=5), "Letters that stand off the wall."),
    ("wall", lambda: bevel(letters, size=5, depth=5), "Raised, and lit from the upper left."),
    ("wall", lambda: bevel(letters, size=5, depth=5, specular_exponent=40), "The same edge, glazed."),
    ("wall", lambda: drop_shadow(bevel(letters, size=5), x=5, y=7, std_deviation=3), "One in another: the innermost runs first."),
    ("dark", lambda: glow(outline(sign, "#ffe3d6"), radius=17, color="#ff2412"), "An outline, then the light of a tube."),
    # Light.
    ("dark", lambda: glow(sign, radius=17), "What is drawn, over its own light."),
    (TURN, lambda: bright_pass(street, threshold=0.7), "What is bright, by itself. The bill is among the lamps."),
    (TURN, lambda: bloom(street, radius=60, threshold=0.7), "The picture under that light."),
    (TURN, lambda: bloom(street, radius=60, threshold=0.2), "Asked too low, the walls give light."),
    (TURN, lambda: bloom(brightness(street, 0.5), radius=60, threshold=0.7), "Darkened first, nothing is bright and nothing blooms."),
]
FAMILIES = [
    ("Tone and colour", "Each point is changed by itself.", 0, 10), ("Softness", "Each point is mixed with those round it.", 10, 15),
    ("Moved aside", "Each point is read from another.", 15, 20), ("Shape", "These go by where a drawing ends.", 20, 30), ("Light", "These go by what is bright.", 30, 35),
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
    said = ("The clock and the lamps are one white, and the bill is near it.", "The bill is grey, and the lamps are as they were.", "The café's board has its amber.", "The tubes turn red.", "Only the globe is left, and it has its colour.")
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
        box(kit.comparison(*strips), kit.figure(curve, caption="Light across, by tens, and the number that the picture has for it. Past white the line is flat: everything there is 255."), gap=20),
        box(kit.numeral(f"{globe:.0f}", "×", caption="as bright as white is the globe beside the hotel's sign. The picture has 255 for it, and 255 for what is a tenth of that."),
            kit.table([(name, f"{amount:.2g}", number(amount), f"{np.log2(amount):+.1f}") for name, amount in sorted(FOUND.items(), key=lambda pair: pair[1])], heads=("", "light", "in the picture", "stops"), marked=5), gap=20),
        spans=(8, 4)), index=1, note="A shorter exposure is the same light, less of it. What is brighter than white in the first is told apart only in a later one.")


# Part 3.

FOCUS = {"The bollard": BOLLARD.distance, "The sign": SIGN_AT.distance, "The far window": WINDOW_AT.distance}
APERTURE = 42
RACK = 7.0                                      # seconds to go through the street and back


def rail(at) -> Element:
    place = lambda distance: (log10(distance) - log10(3)) / (log10(60) - log10(3))
    marks = [(place(3.6), "3.6"), (place(8.2), "8.2"), (place(11.7), "11.7"), (place(23), "23"), (place(54.2), "54 m")]
    return kit.timeline(marks, at=computed(lambda: place(at())) if callable(at) else place(at))


def rack() -> Element:
    time = use_time()
    focus = computed(lambda: 3.6 * (54 / 3.6) ** (0.5 - 0.5 * sin(tau * time() / RACK - 1.1)))
    wide = 325
    stills = [plate(framed(lens.defocused(focus=distance, aperture=APERTURE), wide), rail(distance), label=name, caption=f"focus={distance:.1f}") for name, distance in FOCUS.items()]
    moving = plate(framed(computed(lambda: lens.defocused(focus=focus(), aperture=APERTURE)), wide), rail(focus), label="Racked", caption=computed(lambda: f"focus={focus():.1f}"))
    return kit.comparison(*stills, moving)


def discs() -> Element:
    one = Part(300, 48, 134, 134, room=0)
    window = (one.x, one.y, one.width, one.height)
    three = [
        ("The number, by a bell", "blur(street, 9)", blur(LONG_TAKE, 9), "A white of 255 is thinned to grey."),
        ("The number, by a disc", "times=1", lens.defocused(focus=1.6, aperture=22, times=1.0), "The form is right, and it is as dull."),
        ("The light, by a disc", "times=16", lens.defocused(focus=1.6, aperture=22), "Twenty-six times white, thinned, is white still."),
    ]
    return kit.comparison(*(plate(framed(node, 287, window=window), label=name, code=code, caption=said) for name, code, node, said in three))


def reach_of_focus() -> Element:
    curves = {name: (lambda distance, focus=focus: lens.width_of_disc(distance, focus, APERTURE)) for name, focus in FOCUS.items()}
    return kit.chart(curves, x=scales.log((3, 60)), y=(0, 42), x_ticks=(3, 6, 12, 24, 54), y_ticks=(0, 10, 20, 30, 40), marked="The sign", height=230)


def maps() -> Element:
    size, wide, window = (318, 420), 256, (0, 0, 318, 205)
    bill = Graphics(*size)
    bill.no_stroke()
    bill.fill("#241a12")
    bill.rect(0, 0, *size)
    bill.image(bill_drawing(290, 406), 14, 14, 290, 406)
    white, slant, edge = (shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(vec3<f32>(" + soft + "), 1.0); }") for soft in (
        "1.0", "clamp(abs(uv.y - 0.27) * 4.4, 0.0, 1.0)", "clamp(length((uv - vec2<f32>(0.5, 0.24)) * vec2<f32>(1.0, 1.32)) * 2.2 - 0.2, 0.0, 1.0)"))

    def one(name, map_, picture_, caption, window=window, size=size, says="soft"):
        return plate(row(framed(map_, 78, window=window, size=size), text(f"its map: white is {says}", classes="caption", width=150), gap=8, align_items="flex-end"),
                     framed(picture_, wide, window=window, size=size), label=name, caption=caption)
    far = dict(window=(330, 60, 760, 490), size=(WIDTH, HEIGHT), says="near")
    close = dict(window=(80, 372, 268, 173), size=(WIDTH, HEIGHT), says="near")
    return kit.comparison(
        one("Everywhere", white, lens.blur_by(bill, white, 5), "One number for the whole, which is what blur() takes."),
        one("By a slant", slant, lens.blur_by(bill, slant, 5), "A sheet that lies tilted: one line of it is sharp."),
        one("By the edge of a lens", edge, lens.blur_by(bill, edge, 5), "The middle holds its rules, and the corners lose theirs."),
        one("By how near a thing is", NEAR_MAP, lens.defocused(focus=8.2, aperture=APERTURE), "The bill is sharp, and what stands before and behind it is not. A lamp in the water is as far off as the lamp.", **far),
        one("Soft before sharp", NEAR_MAP, lens.defocused(focus=11.7, aperture=56), "A near thing out of focus spreads over what is behind it, and what is behind it never over a near thing that is sharp.", **close))


def softness() -> Element:
    return kit.section("Where it is soft", kit.comparison(
        plate(framed(blur(LONG_TAKE, 9), 670), label="A filter", code="blur(street, 9)", caption="It spreads the number. Lamps go to smudges, and what is near is as soft as what is far."),
        plate(framed(lens.defocused(focus=BOLLARD.distance, aperture=APERTURE), 670), label="A lens", code="defocused(street, focus=3.6)",
                   caption="It spreads the light, by how far off each thing is. Each lamp is the form of the iris, and the word is made of its discs.")),
        kit.columns(box(discs(), gap=0), kit.figure(reach_of_focus(), label="How wide each disc is", caption="Its radius in units, by the metres to the thing, on a scale by tens. It grows faster on the near side."), spans=(8, 4)),
        kit.section("The focus racked", rack(), minor=True, note="One aperture. What moves is the plane that is sharp, and never how soft the rest may be."),
        kit.section("Softness by a map", maps(), minor=True, note="Any drawing says how soft each place is. The bill's fine rules show what is lost."),
        index=3, note="The library's blur is one bell for a whole picture. Discs, and a softness that is drawn, are written here in two short programs.")


# Part 4.

def spreading() -> Element:
    both, risen = light.bill_and_lamp()
    found = light.reaches()
    size, words = light.neon()
    alone, part, whole = light.cropped()
    called, declared, beside, bare_wall = light.stained()
    ways = [
        ("shadow", "Under", f'filter="drop-shadow(0 0 {light.SPREAD}px …)"', "The letter covers its light."), ("glow", "Under, by glow", f"filter=partial(glow, radius={2 * light.SPREAD}, …)", "The same thing by another name, and another number."),
        ("added", "Over, and added", 'mix_blend_mode="plus-lighter"', "The light falls on the letter too."), ("hang", "Added, and hung low", f"translate_y={light.HANG}", "Two changes at once, so it proves neither."),
    ]
    bare = light.inside("none")
    interiors = {way: light.inside(way) for way, *_ in ways}
    film = light.halation()
    return kit.section("Light that spreads", kit.columns(
        kit.section("What counts as bright", light.gates(), minor=True, note="Taken for light, and the picture under it. Down, the threshold; across, the knee."),
        box(kit.figure(light.gate_chart(), label="The gate at 0.6", caption="What share is taken of a point, by how bright it is shown. With no knee an edge flickers in and out of the light as it moves."),
            plate(box(*(piece(node, light.CORNER, 217) for node in both), flex_direction="row", gap=6), code="bloom(street)  ·  bright_pass(short)", label="A bill is not a lamp",
                       caption="The bill is shown nearly as white as the globe, so the first has it glow. The second takes its light from the exposure four stops shorter, where paper is grey."),
            kit.table(risen, heads=("light added, of 255", "by the picture", "by the lamps")), gap=18), spans=(8, 4)),
        kit.section("The near and the broad", light.halves(), kit.columns(
            kit.figure(light.reach_chart(found), label="Twelve, said two ways", caption="How bright it is so many units past a white edge. For blur, a layer's blur and a shadow 12 is one deviation. For glow and bloom it is two, so the same number goes half as far."),
            kit.figure(kit.table([(text(old, classes="code"), text(new, classes="code")) for old, new in light.WORDS], heads=("a bloom written whole", "the library's words for it"), left=[1],
                                 grid_template_columns="128px 1fr"), caption="Eleven settings, and where each is found when the light is a layer like any other."),
            kit.figure(row(called, declared, justify_content="space-between"), kit.table([("bloom(wall and lamp)", *beside[0]), ("the lamp, filter=bloom", *beside[1]), ("the wall", *bare_wall)], heads=("5 units past the lamp", "red", "green", "blue"), marked=1),
                       label="A light that is declared is laid as paint", caption="Round an element its halo covers the wall and takes the blue away. Called on a picture with the wall in it, light only adds."), spans=(4, 4, 4)), minor=True,
            note="light = bright_pass(…), laid over the drawing twice. In red, what differs from the column at its left. Deviations in units."),
        kit.section("Under the letters or over them", kit.comparison(*(kit.figure(
            light.monitor(way, tube=False, width=325), light.monitor(way, tube=True, width=325), box(light.monitor(way, tube=True, width=325, height=96, scale=3.4, x=-40, y=0)),
            label=name, code=code, caption=said) for way, name, code, said in ways)),
            kit.comparison(*(kit.output({"middle of a stroke": f"{interiors[way]}", "with no light": f"{bare}"}) for way, *_ in ways)), minor=True,
            note=f"One deviation, {light.SPREAD}, and one centre. Then behind the tube of a monitor, and close to. The lines and the dark corners cut the light and the letter alike."),
        kit.columns(
            kit.section("The colour is not in the tube", kit.comparison(*(plate(cutout(node, size, 287, 110, ground="#0a0a0d", scale=287 / size[0]), label=name, code=code) for name, code, node in words)), minor=True,
                        note="A tube is so bright that it burns out pale. The red is in the light round it."),
            kit.section("Out of the frame", kit.comparison(plate(framed(part, 210, window=(0, 0, alone.width, alone.height), size=(alone.width, alone.height)), code="bloom(part)", caption="A lamp past the edge gives it nothing."),
                                                          plate(piece(whole, light.PAST, 210), code="part(bloom)", caption="Cut after, it has the lamp's light.")), minor=True), spans=(8, 4)),
        kit.section("Halation", kit.columns(
            kit.figure(light.section_of_film(), caption="Light that slants past 42° cannot leave the far face. It lands 1.8 times as far off as the base is thick, and the red layer, which lies lowest, is reached first."),
            kit.comparison(*(plate(piece(node, light.FILM, 210), label=name, code=code) for name, code, node in film)), spans=(4, 8)), minor=True,
            note="A second picture, made by the film. It is a ring and not a haze, it is red, and it follows only the brightest light."),
        index=4, note="Light scatters in glass and in damp air. It belongs to what is bright, and falls on everything.")


# Part 5.

def which_first() -> Element:
    (white_first, blue_first), apart = order.lists()
    crossed, told = order.crossing(), order.pairs()
    names = ["glow(radius=6, color=white)", "glow(radius=26, color=blue)"]
    columns = [kit.figure(text(f"{first}, then {second}", classes="code"), shown[0], text(f"{second}, then {first}", classes="code"), shown[1],
                          kit.output({"at most": f"{most} of 255", "on the whole": f"{mean:.1f}"}), caption=said[-1])
               for ((first, second), shown, most, mean), said in zip(crossed, told)]
    return kit.section("Which first", kit.comparison(
        plate(white_first, code=f"filter=[{names[0]}, {names[1]}]", caption="The blue light is that of the letters with their thin white edge."),
        plate(blue_first, code=f"filter=[{names[1]}, {names[0]}]", caption=f"The white one is given the blue light too, and spreads that. The two are {apart} of 255 apart.")),
        kit.section("One pair changes places and hardly anything happens", kit.comparison(*columns), minor=True, note="Each pair both ways, and how far the two pictures are apart."),
        index=5, note="An element may be given a list of filters. The first runs first, and the next is given what it made.")


# Part 6.

def trails() -> Element:
    shutter = gate.Gate()
    left = gate.left_over()
    halves = (0.1, 0.3, 1.0)
    small, quarter = 440, 325
    return kit.section("The last exposure, left in the gate",
        shutter.over_the_street(1360),
        kit.columns(
            kit.section("What it is made of", kit.comparison(
                plate(framed(LONG_TAKE, quarter, window=gate.WINDOW), label="The street", caption="One photograph, which stands still."),
                plate(shutter.alone(quarter), label="This exposure", caption="The lamps alone, held out by whatever is nearer than they are. The street's map of nearness says where."),
                plate(shutter.trail_alone(quarter), label="What is in the gate", caption="Each frame leaves a share of itself to the next. It is laid over the street as light."),
                plate(shutter.everything(quarter), label="Were the street put in with them", caption="What stands still is laid on itself until it is white, and what moves passes behind it.")), minor=True), spans=(12,)),
        kit.section("How long it lasts", kit.comparison(*(plate(shutter.over_the_street(small, half_life=half, bodies=False), label=f"Half gone in {half:g} s", code=f"previous().faded({1 - gate.kept(half, 1 / 60):.3f}, …)") for half in halves)),
            kit.columns(
                kit.figure(kit.table([(f"{half:g} s", f"{gate.kept(half, 1 / 60):.1%}", f"{gate.kept(half, 1 / 24):.1%}", f"{round(half * 60 * np.log2(255))}") for half in halves],
                                     heads=("half gone in", "kept at 60 a second", "at 24", "frames to nothing at 60")), caption="What is kept is of a frame, and a trail is as long as a time. The share is worked out from how long the last frame was."),
                kit.figure(kit.chart(left | {}, rules(y=12, stroke=ASH, stroke_dasharray=(2, 3)), x=(0, 160), y=(0, 255), y_ticks=(0, 64, 128, 192, 255), x_ticks=(0, 60, 120), marked="layer(opacity=)", names_at={"layer(opacity=)": 80, "faded()": 14}, height=170),
                           label="What is left at the end", caption=f"The red of one flash by frames, over a ground of 12. By an opacity it stops at {left['layer(opacity=)'][-1][1]} and leaves a ghost. faded() arrives."),
                plate(shutter.over_the_street(small, half_life=0.6, opened=0.02, bodies=False), label="A lens in the loop", code="shader(OPENED, previous())", caption="Each frame is drawn out a little before it is laid back, so what is older is farther out."), spans=(4, 4, 4)),
            minor=True),
        index=6, note="Only what gives light may leave a trail, and only where it was seen. So the lamps of the two riders are drawn apart, and stand behind what is nearer.")


# Part 7.

def in_a_holder() -> Element:
    no = lambda: text("no", color=RED, font_weight=700)
    slates = [plate(box(holder.slate(does), classes="slate_field"), label=name, code=code) for name, code, does in holder.SLATES]
    return kit.section("In a holder before the lens", kit.columns(
        plate(holder.matte_box(900), code="backdrop_filter=", caption="Five squares of glass, which can be dragged. Each takes in what is under it, the glass under it too."),
        box(kit.figure(kit.table([
            ("a function round a drawing", "the drawing, at the size it is shown at", "within that size", "yes"), ("filter=", "what the element painted, and no more", "past the box, by the library's own", no()),
            ("backdrop_filter=", "what the page has under the element", "inside its outline", no()),
        ], heads=("where it stands", "what it is given", "where it may draw", "keeps the frame before"), left=[1, 2, 3], grid_template_columns="84px 1fr 1fr 62px"), label="Where a filter stands"),
            limits(), gap=22), spans=(8, 4)),
        kit.comparison(*slates), index=7, note="A filter may be round a drawing, on an element, or before what lies beneath one.")


def limits() -> Element:
    plain = lambda **said: box(text("PAST", font_size=30, font_weight=800, color="#f1e6cf"), background="transparent", **said)
    field = lambda *things: box(*things, height=74, background="#101114", align_items="flex-start", justify_content="center", padding_left=24)
    return kit.comparison(
        plate(field(plain(filter=partial(drop_shadow, x=40, color="#e4002b"))), code="drop_shadow(x=40)", caption="The library's own says how far it reaches."),
        plate(field(plain(filter=holder.aside)), code="aside(drawing)", caption="A sketch's own cannot. What it lays past the ink is cut."))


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
        name, _, words = ("Plain", None, "the street") if at < 0 else CHAIN[at]
        toggle = (lambda: None) if at < 0 else (lambda: kept.set(kept() ^ {at}))
        return box(framed(computed(lambda: after(at + 1)), wide, window=(970, 90, 390, 260)), text(name if at < 0 else f"{at + 1}  {name}", classes="label"), text(words, classes="code"), gap=6, on_click=toggle,
                   opacity=computed(lambda: 1 if at < 0 or at in kept() else 0.35), width=wide)

    return box(big, row(*(contact(at) for at in range(-1, len(CHAIN))), gap=12, align_items="flex-start"), gap=12)


@sketch(size=(1440, 10400), capture_at=1.85, fps=60)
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
        footer="The street is a model, photographed as the sheet opens. What stands in the water is the street seen from under the ground, since the renderer mirrors no body in another. What was measured was read off these pictures. "
               "Not shown: a filter that is told how far off a thing is, or how bright it was past white, since none of the library's is.",
        stylesheet=[kit.STYLESHEET, *light.TUBE_RULES, *holder.RULES, rule(".title", font_size=72),
                    rule(".on_picture", position="absolute", bottom=12, color="#ffffff", font_size=12, font_weight=600)],
    )
