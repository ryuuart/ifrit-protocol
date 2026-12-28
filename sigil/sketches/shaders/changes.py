"""What the program is told, one thing at a time, and what it is: another body over the same names."""

from sigil import kit
from sigil.elements import Element, box, image, span, text

from shaders import facts
from shaders.dial import DAY, OVERHEAD, PLAN, SCENE, dial, taken

RED = kit.PALETTE.warm
CLOSE = dict(away=0.62, zoom=2.2, rise=0.9, azimuth=1.05, shift=(0.0, 0.0), aim=(0.12, 0.02))


def _seen(width: int, height: int, name: str, value, caption: str, *, body: str = SCENE, **given) -> Element:
    """A picture of the dial with one word of what it is told in the accent."""
    return kit.figure(image(taken(dial(body, **given), width, height), width=width, height=height),
                      code=[f"{name}=", span(f"{value}", color=RED, font_weight=700)], caption=caption)


def section() -> list[Element]:
    places = [(23.4, "On the tropic the style is low, the sun high, and the hours about noon are crowded."),
              (35, "Everything has turned at once: the style, all of its hour lines, the sun and the lettering."),
              (50.35, "Where the dial is."), (66.6, "On the polar circle the style is steep and the hours are nearly even.")]
    suns = [(0.53, "As it is. The shadow is sharp at its foot, and at the tip as soft as the sun is wide."),
            (3, "The edge spreads with how far off the brass is that throws it."), (12, "A lamp close by. Nothing of the brass has been touched.")]
    metals = [("BRASS", facts.BRASS, "A metal has no colour of its own but in what it "
                                     "mirrors."), ("COPPER", facts.COPPER, "The sky in it turns too, and the wax does not."),
              ("SILVER", facts.SILVER, "Nearest to a mirror: the blue is the sky’s.")]
    towns = [(count, dict(list(facts.TOWNS.items())[:count])) for count in (0, 3, 6)]
    said = ["No row, and the loop is not entered.", "Where the shadow lies when it is noon in Boston, in Barbados and in Rome.",
            "Six rows, and the program is the one it was: it goes by towns_count."]
    tip = dict(away=0.95, zoom=3.6, rise=0.55, azimuth=1.0, shift=(0.0, 0.0), aim=(0.36, -0.03))
    return [
        kit.section("A number that reaches many things", kit.comparison(
            *(_seen(325, 190, "latitude", value, caption, latitude=value, zoom=2.75, shift=(0.12, 0.16)) for value, caption in places)),
            minor=True, note="The function is of a cause. One word turns five things, and they agree.", code="f32"),
        kit.section("A number that reaches one", kit.comparison(
            *(_seen(440, 230, "sun", value, caption, sun=value, **tip) for value, caption in suns)),
            minor=True, note="How wide the sun is, in degrees.", code="f32"),
        kit.section("A colour", kit.comparison(
            *(_seen(440, 230, "metal", name, caption, metal=value, **CLOSE) for name, value, caption in metals)),
            minor=True, code="vec4<f32>"),
        kit.section("A list of rows", kit.comparison(
            *(_seen(440, 300, "towns", f"{count} rows", caption, body=OVERHEAD, towns=rows, across=0.46, exposure=1.0)
              for (count, rows), caption in zip(towns, said))),
            minor=True, note="Each is an hour and how far out its name begins. An hour is where a town lies east or west of here.",
            code="array<vec4<f32>, n>   towns_count: u32"),
    ]


PLACES = [
    ("50° north, August", dict(latitude=facts.LATITUDE, season=facts.SEASON, hour=facts.HOUR)),
    ("23° north, the equinox", dict(latitude=23.4, season=0, hour=9.4)),
    ("67° north, midsummer", dict(latitude=66.6, season=23.4, hour=20.5)),
]
BODIES = [
    ("The scene", SCENE, dict(shift=(0.10, 0.14), zoom=2.0), "scene.wgsl", (None, None, None)),
    ("The engraver’s plan", PLAN, dict(across=1.18, paper="#ffffff", red=RED), "plan.wgsl",
     ("What is cut is asked for, and no light.", "The hours crowd about noon, and I and XI are left out.", "Nearly as even as a clock’s.")),
    ("The day", DAY, dict(first=0, last=24, at=-1, dark=kit.PALETTE.figure, pale=kit.PALETTE.cell), "day.wgsl",
     ("Midnight to midnight. The sun is up for fourteen "
      "hours of it.", "Up at six and down at six, and the style is too low for its shadow to reach the ring by day.",
      "The sun only touches the horizon, and the shadow goes all the way round.")),
]
# It reads one name of all that it is told.
FLAT = "\nfn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(params.brass.rgb * (1.0 - 0.45 * uv.y), 1.0); }\n"


def crossing() -> list[Element]:
    rows = []
    for name, body, own, file, captions in BODIES:
        rows.append(kit.section(name, kit.comparison(
            *(kit.figure(image(taken(dial(body, **{**own, **place}), 440, 232), width=440, height=232), label=label if body is SCENE else None,
                         caption=said) for (label, place), said in zip(PLACES, captions))), minor=True, code=f"dial(…) + {file}"))
    given = dial(FLAT)
    unread = len(given.uniforms) - 1
    rows.append(kit.section("A body that reads one name", kit.columns(
        image(taken(given, 440, 76), width=440, height=76),
        box(text(*(span(f"{name}   ", color=RED if name == "brass" else kit.PALETTE.ash, font_weight=700 if name == "brass" else 400)
                   for name, _ in given.uniforms), classes="code", line_height="18px"),
            text(f"All {len(given.uniforms)} are handed over. The other {unread} are taken without a word, cost their bytes and draw "
                 f"nothing, and the "
                 "library does not say which they are.", classes="caption"), gap=8), spans=(4, 8)), minor=True, code="params.brass"))
    return rows
