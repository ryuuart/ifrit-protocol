"""What the program is told, one thing at a time, and what it is: another body over the same names."""

import numpy as np

from sigil import io, kit
from sigil.elements import Element, box, image, span, text

from shaders import facts
from shaders.dial import DAY, OVERHEAD, PLAN, SCENE, dial, engraved, taken
from shaders.hero import clocked, sun_at

RED = kit.PALETTE.warm
CLOSE = dict(away=0.62, zoom=2.2, rise=0.9, azimuth=1.05, shift=(0.0, 0.0), aim=(0.12, 0.02))


def _seen(width: int, height: int, name: str, value, caption: str, *, body: str = SCENE, **given) -> Element:
    """A picture of the dial with one word of what it is told in the accent."""
    return kit.figure(image(taken(dial(body, **given), width, height), width=width, height=height),
                      code=[f"{name}=", span(f"{value}", color=RED, font_weight=700)], caption=caption)


def section() -> list[Element]:
    places = [(23.4, "On the tropic the style lies low, and the hours about noon are crowded."),
              (35, "The style has risen and the hours have spread."), (50.35, "Where the dial at the head of the sheet stands."),
              (66.6, "At the polar circle the style is steep, the hours are nearly even, and they are cut all the way round.")]
    suns = [(0.53, "As it is. The shadow is sharp near the style, and a little soft at its tip."),
            (3, "Six times as wide. The further the shadow falls, the softer its edge."),
            (12, "Twenty-three times as wide. The tip is all but gone.")]
    metals = [("BRASS", facts.BRASS, "The colour is given once. All that the metal reflects is tinted by it."),
              ("COPPER", facts.COPPER, "The reflections turn with it. The wax in the lines does not."),
              ("SILVER", facts.SILVER, "Hardly tinted, so the colours are those of the sky.")]
    towns = [(count, dict(list(facts.TOWNS.items())[:count])) for count in (0, 3, 6)]
    said = ["No rows, so the loop over them does nothing.", "The shadow lies on these lines when it is noon in Boston, Barbados and Rome.",
            "Six rows and the same program: it reads how many there are in towns_count."]
    tip = dict(away=0.95, zoom=3.6, rise=0.55, azimuth=1.0, shift=(0.0, 0.0), aim=(0.36, -0.03))
    return [
        kit.section("A number that reaches many things", kit.comparison(
            *(_seen(325, 190, "latitude", value, f"{caption} The sun is {sun_at(facts.HOUR, value)[0]:.0f}° high.",
                    latitude=value, zoom=2.75, shift=(0.12, 0.16)) for value, caption in places)),
            minor=True, note=f"The latitude turns four things together: the style, the hour lines, the numerals and the "
                             f"sun. All at {clocked(facts.HOUR)}.",
            code="f32"),
        kit.section("A number that reaches one", kit.comparison(
            *(_seen(440, 230, "sun", value, caption, sun=value, **tip) for value, caption in suns)),
            minor=True, note="How wide the sun looks, in degrees. Only the edge of the shadow depends on it.", code="f32"),
        kit.section("A colour", kit.comparison(
            *(_seen(440, 230, "metal", name, caption, metal=value, **CLOSE) for name, value, caption in metals)),
            minor=True, note="What the dial is made of.", code="vec4<f32>"),
        kit.section("A list of rows", kit.comparison(
            *(_seen(440, 300, "towns", f"{count} rows", caption, body=OVERHEAD, towns=rows, across=0.46, exposure=1.0)
              for (count, rows), caption in zip(towns, said))),
            minor=True, note="A row is a town: the hour here when it is noon there, and how far out its name begins.",
            code="array<vec4<f32>, n>   towns_count: u32"),
    ]


PLACES = [
    ("50° north in August", dict(latitude=facts.LATITUDE, season=facts.SEASON, hour=facts.HOUR)),
    ("23° north at the equinox", dict(latitude=23.4, season=0, hour=9.4)),
    ("67° north at midsummer", dict(latitude=66.6, season=23.4, hour=20.5)),
]


def _day(place: dict, width: int = 440, height: int = 232):
    """The picture of a day from midnight to midnight at one of the places."""
    return taken(dial(DAY, first=0, last=24, at=-1, dark=kit.PALETTE.figure, pale=kit.PALETTE.cell, **place), width, height)


def _reaches(place: dict) -> tuple[float, float]:
    """The hour before noon at which the shadow leaves the ring, and that after noon at which it comes back, read off the picture of the day."""
    wide = 24 * 30
    dark = io.to_array(_day(place, wide, 240))[:, :, 0] < 90
    some = np.flatnonzero(dark.any(0) & ~dark.all(0)) * 24 / dark.shape[1]
    return some[some < 12].max(), some[some > 12].min()


def _bodies() -> list[tuple]:
    leaves, returns = _reaches(PLACES[1][1])
    return [
        ("The scene", SCENE, dict(shift=(0.10, 0.14), zoom=2.0), "scene.wgsl", "The dial in its place, lit by the sun.",
         ("The shadow lies between IIII and V.", "The style is low, and its shadow short.",
          "Half past eight in the evening, and the sun is still up. The shadow has gone past VI and VII.")),
        ("The engraver’s plan", PLAN, dict(across=1.18, paper="#ffffff", red=RED), "plan.wgsl", "What is cut into the brass, and no light at all.",
         ("The hours are cut from four in the morning to eight in the evening: the longest day here.",
          "The hours crowd about noon, so XI and I are left out and their neighbours are cut smaller.",
          "The sun is up all night at midsummer, so all twenty-four hours are cut. "
          f"There is room to number {len(engraved(PLACES[2][1]['latitude'])['numerals'])} of them.")),
        ("The day", DAY, None, "day.wgsl", "Midnight to midnight from left to right, and the ring of the hours down the side. Black is "
                                           "shadow, or night.",
         ("The sun is up for fourteen hours.",
          f"The sun is up from six to six. The style is so low that its shadow reaches the ring only until about {clocked(leaves)}, and again "
          f"from about {clocked(returns)}.",
          "The sun only touches the horizon, at midnight. The shadow goes all the way round the ring.")),
    ]


# It reads one name of all that it is told.
FLAT = "\nfn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(params.brass.rgb * (1.0 - 0.45 * uv.y), 1.0); }\n"


def crossing() -> list[Element]:
    rows = []
    for name, body, own, file, note, captions in _bodies():
        figures = []
        for (label, place), said in zip(PLACES, captions):
            picture = _day(place) if own is None else taken(dial(body, **{**own, **place}), 440, 232)
            figures.append(kit.figure(image(picture, width=440, height=232), caption=said,
                                      label=f"{label}, {clocked(place['hour'])}" if body is SCENE else None))
        rows.append(kit.section(name, kit.comparison(*figures), minor=True, code=f"dial(…) + {file}", note=note))
    given = dial(FLAT)
    unread = len(given.uniforms) - 1
    rows.append(kit.section("A body that reads one name", kit.columns(
        image(taken(given, 440, 76), width=440, height=76),
        box(text(*(span(f"{name}   ", color=RED if name == "brass" else kit.PALETTE.ash, font_weight=700 if name == "brass" else 400)
                   for name, _ in given.uniforms), classes="code", line_height="18px"),
            text(f"All {len(given.uniforms)} values are handed over, and this program reads one of them. The other {unread} cost their bytes "
                 "and change nothing, and the library does not say which they are.", classes="caption"), gap=8), spans=(4, 8)),
        minor=True, code="params.brass", note="The same call with a program that uses only the colour of the metal."))
    return rows
