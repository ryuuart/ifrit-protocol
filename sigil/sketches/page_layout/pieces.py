"""Every piece of the kit, each in a field over the call that made it, and all that is live following the week."""

from re import findall

from sigil import Path, kit, shapes
from sigil.elements import box, image, row, rule, text
from sigil.page import Page, div
from sigil.plot import dimension, label, path, plot, rules
from sigil.signals import computed
from sigil.world import camera, scene
from . import lakes
from .lakes import FIRSTS, FULL, HELD, HOLDS, MONTHS, NONE, SHARE, TOTAL, WEEKS
from .sort import DEEP, sort

PALETTE = kit.PALETTE
INK, RED, ASH, HAIR, SKY = PALETTE.figure, PALETTE.warm, PALETTE.ash, PALETTE.rule, PALETTE.sky
FIELD = 130
STYLESHEET = [
    rule(".piece", background=PALETTE.cell, height=FIELD, padding=12, justify_content="center", overflow="hidden"),
    rule(".piece.open", background="transparent", border=(1, "solid", HAIR)),
    rule(".piece.room", padding=0, outline=(1, "solid", HAIR)),
]

STARS = [
    ("Sharp", {}, "The star as it is made."),
    ("Rounded", {"corner_radius": 0.12}, "One radius on all ten corners."),
    ("Bevelled", {"corner_radius": 0.12, "corner_shape": "bevel"}, "The same radius, cut straight across."),
]


def stars():
    """Three fields side by side, and what was measured of what stands in them."""
    figures, measured = [], []
    for index, (name, settings, caption) in enumerate(STARS, 1):
        star = shapes.star(5, **settings)
        left, top, wide, high = star.bounds()
        shown = plot(path(star, fill=INK), path(Path.circle(0, 0, 1), stroke=RED, stroke_width=1),
                     dimension(f"{wide:.2f}", (left, 1), (left + wide, 1), anchor="bottom", offset=10),
                     dimension(f"{high:.2f}", (1, top), (1, top + high), anchor="right", offset=10),
                     origin=(110, 85), unit=68, color=ASH, font_size=11)
        figures.append(kit.figure(kit.well(shown, height=190, place="stretch"), index=index, label=name, caption=caption,
                                  code=["shapes.star(5)", *(f"{key}={value!r}" for key, value in settings.items())][-1]))
        measured.append((kit.tag(index, name), *(f"{measure:.2f}" for measure in (star.length(), wide, high))))
    return kit.columns(
        kit.comparison(figures),
        box(kit.table(measured, heads=("Measured", "outline", "width", "height")),
            text("Three figures in a comparison, each a well under its name and its number. The number ties a row of the table to its figure. "
                 "The points lie on the red circle, of radius 1, until they are rounded away from it.", classes="caption"), gap=10),
        spans=(9, 3))


def written(stylesheet: str):
    """A page of HTML under a stylesheet, as a picture of itself."""
    page = Page(434, 174, stylesheet=stylesheet)
    page.render(kit.page(div("A page of HTML has the same classes.", classes="well"), title="Lakes", subtitle="52 weeks"))
    return image(page, height=FIELD, align_self="center")


def groups(week, time):
    """What each piece is for, its call, and the field it stands in, under what the pieces do."""
    share = computed(lambda: lakes.share(week()))
    level, reading = computed(lambda: share() or 0), computed(lambda: lakes.percent(share()))
    held = computed(lambda: lakes.grouped(lakes.of(TOTAL, week())))
    at = computed(lambda: week() / (WEEKS - 1))
    live = computed(lambda: RED if share() is not None else "transparent")
    parts = [computed(lambda region=region: (lakes.of(HELD[region], week()) or 0) / FULL) for region in HOLDS]
    turn = computed(lambda: f"{360 * week() / WEEKS - 90:.1f}deg")
    day = computed(lambda: lakes.day(week()))
    ago = computed(lambda: f"{TOTAL[week()] - TOTAL[week() - 1]:+}".replace("-", "\N{MINUS SIGN}") if 0 < week() < len(TOTAL) else NONE)
    year = list(enumerate(SHARE))
    firsts = {MONTHS[place][:3]: SHARE[first] for place, first in enumerate(FIRSTS)}
    month = computed(lambda: MONTHS[lakes.MONDAYS[week()].month - 1][:3])
    quarters = {FIRSTS[place]: MONTHS[place][:3] for place in (0, 3, 6, 9)}
    scales = {"x_ticks": quarters, "y_ticks": 2, "y_tick_format": ".0%", "height": 106}
    run = computed(lambda: 30 * time())
    marks = computed(lambda: [(RED if place == week() else INK, each) for place, each in enumerate(SHARE)] + [(HAIR, 1)])
    rows = [(region, f"{lakes.day(held.index(max(held)))}", f"{max(held) / HOLDS[region]:.0%}") for region, held in HELD.items()]
    ROW, VIEW = 18, FIELD - 24
    listed = [text(lakes.day(place), classes="code", height=ROW, line_height=f"{ROW}px", color=computed(lambda place=place: RED if place == week() else ASH))
              for place in range(WEEKS)]
    weeks = box(box(listed, translate_y=computed(lambda: -at() * (WEEKS * ROW - VIEW))), height=VIEW, overflow="hidden", flex=1)
    log = [(f"{day:14}{held}", state) for day, held, state in (
        (lakes.day(lakes.LOWEST), f"{SHARE[lakes.LOWEST]:.1%}", "low"), (lakes.day(FIRSTS[6]), f"{SHARE[FIRSTS[6]]:.1%}", None),
        (lakes.day(lakes.HIGHEST), f"{SHARE[lakes.HIGHEST]:.1%}", "high"), (lakes.day(WEEKS - 1), "no reading", "none"))]

    def line():
        return kit.chart(year, x_ticks=(), y_ticks=(), height=70)

    def view():
        return camera((-2.7, 2.3, 5.2), (0, -0.04, 0.1), fov="23deg")
    letter = {"reach": 1.7, "floor": -DEEP / 2}
    room = {"flex_grow": 1}
    window = {"Window": kit.LightPanel("-75deg", "25deg", 5, 4, 4, illuminance=5200, shadows=True), "Rim": kit.LIGHT_PANELS["Rim"]}
    lined = {"gap": 12, "padding": 14, "flex_grow": 1, "justify_content": "center"}
    river = kit.Palette(background="#eef1f0", cell="#d5dddb", warm="#0b6e6e", figure="#12302f", foreground="#12302f")
    small = {"size": (560, 224), "width": 297, "background": "transparent"}

    def swatches(palette):
        names = ("background", "cell", "rule", "sky", "ash", "cool", "figure", "warm", "rose")
        return row((box(box(height=48, background=getattr(palette, name), outline=(1, "solid", HAIR)), text(name, font_size=9.5, height=12, white_space="nowrap", rotate="90deg", transform_origin="left top", translate_x=14, translate_y=4),
                        flex=1, min_width=0) for name in names), gap=4, height=106)

    def said():
        return kit.meter(level, "Level", reading), kit.tag("a", day), text("said beside it", classes="caption")

    return {
        ("Frames a sheet", "each at half its size", "piece open"): [
            ("The whole surface: a title, what it holds, and a line at the foot.",
             lambda: kit.thumbnail(kit.stage(line(), title="Lakes", subtitle="How full, in 52 weeks", footer="BFE", stylesheet=kit.stylesheet(spacious=False)), **small)),
            ("Parts on twelve columns, each as many of them wide as is said.",
             lambda: kit.thumbnail(kit.columns(kit.well("8", height=218), kit.well("4", height=218), spans=(8, 4)), **small)),
            ("A heading under a rule, and what stands under it. minor is for a part of a part.",
             lambda: kit.thumbnail(kit.section("Lakes", kit.section("Valais", line(), minor=True), index=1, note="four regions", code="held / holds"), **small)),
            ("Figures of one width, in rows of as many as is said.",
             lambda: kit.thumbnail(kit.comparison((kit.well(name, height=96) for name in HOLDS), columns=2), **small)),
        ],
        ("Holds others", "", "piece open"): [
            ("A field to show something on, and a dark one for what gives off light.",
             lambda: row(kit.well(kit.dial(turn), flex=1), kit.well(kit.dial(turn), dark=True, flex=1), gap=8, flex_grow=1)),
            ("A field with lines of its own, and one at its far edge.",
             lambda: kit.panel(kit.meter(level), eyebrow="Region", title="All four", note=day, ruled=True)),
            ("A title between its lines.",
             lambda: kit.title_card("Lakes", eyebrow="Plate 9", subtitle="52 weeks", notes=[day, reading], ruled=True)),
            ("A picture small, and what is read from it, each under a heading of its own.",
             lambda: kit.instrument(kit.thumbnail(line(), size=(260, 84), width=130, background=PALETTE.cell), held, picture_label="The year", readings_label="GWh now")),
        ],
        ("Shows a value", "", "piece"): [
            ("One figure, and what is said beside it.",
             lambda: kit.numeral(reading, minor=True, font_size=54, label="How full", aside=kit.output({"GWh": held, "gained": ago}))),
            ("How much of a whole.", lambda: kit.meter(level, "All lakes", reading)),
            ("The parts of one whole, laid end to end.", lambda: kit.meter(parts, "By region", held, bar=[RED, INK, INK, INK])),
            ("The same round a dial, over three quarters or a half.",
             lambda: row(kit.gauge(level, reading, bar=live), kit.gauge(level, bar=live, start="-180deg", end="0deg"), gap=24, justify_content="center")),
            ("Which way something points: here once round in a year.", lambda: kit.dial(turn, ticks=48, align_self="center")),
            ("Where it stands among marks, some with no name.",
             lambda: kit.timeline([(0, "Jan"), 1 / 8, (1 / 4, "Apr"), 3 / 8, (1 / 2, "Jul"), 5 / 8, (3 / 4, "Oct"), 7 / 8, (1, "Dec")], at=at)),
            ("Readings, each with its name.", lambda: kit.output({"Monday": day, "full": reading, "GWh": held})),
            ("What a thing is spoken of by, before its name.", lambda: box(kit.tag("a", "Valais"), kit.tag(12, "Grisons"), kit.tag("iv", "Ticino"), gap=10)),
        ],
        ("Shows many", "", "piece"): [
            ("A curve, and where it stands now.",
             lambda: kit.chart(year, at=week, y=(0, 1), x_ticks=quarters, y_ticks=2, y_tick_format=".0%", height=106)),
            ("A bar for each value, one of them spoken of.",
             lambda: kit.chart(firsts, kind="bar", marked=month, y=(0, 1), y_tick_format=".0%", y_ticks=2, height=106)),
            ("A curve over what sigil.plot draws under and on it.",
             lambda: kit.chart(year, rules(y=0.5, stroke=RED), label("half full", 1, 0.5, text_align="left", text_baseline="bottom", color=RED), y=(0, 1), **scales)),
            ("A mark for each of many, in the colour of its state.", lambda: kit.strip(marks, height=60)),
            ("Numbers under one another, with words ranged left and room for a row to come.",
             lambda: kit.table(rows, heads=("Region", "fullest on", "at"), left=[1], marked=0, min_rows=4, line_height="13px")),
            ("What each colour stands for.",
             lambda: kit.legend([(RED, "live", "this week"), (INK, "drawn", "a reading"), (HAIR, "the rest", "none yet")])),
            ("Lines in one voice, each in the colour of its level.",
             lambda: kit.console(log, visible=4, levels={"low": RED, "high": PALETTE.cool, "none": SKY})),
            ("How much of a list is in view, and where.",
             lambda: row(weeks, kit.scrollbar(view=VIEW, content=WEEKS * ROW, at=at, margin=2), gap=12, height=VIEW)),
        ],
        ("Runs, and code", "", "piece"): [
            ("The same, lying down.", lambda: kit.scrollbar(view=8, content=WEEKS, at=at, orientation="horizontal")),
            ("A strip that runs past with no seam.",
             lambda: kit.ticker(*(f"{region} {lakes.grouped(HOLDS[region])} GWh" for region in HOLDS), scrolled=run, gap=22)),
            ("Lines of code, some words of them in red.",
             lambda: kit.listing("week = signal(35)", "share = computed(…)", "week.set(36)", marked=("signal", "computed", "set"))),
            ("What a function is written in. The calls here are read by it.",
             lambda: text(kit.source(lakes.share), classes="code", font_size=9.5, line_height="13px")),
        ],
        ("Rooms for bodies", "one sort, a piece of metal type", "piece room"): [
            ("Five panels of light, each a lamp and each mirrored.", lambda: kit.studio(sort(), view(), **letter, **room)),
            ("The same with panels of its own, a window and a rim.",
             lambda: kit.studio(sort(), view(), panels=window, **letter, **room)),
            ("Its two halves apart, for a scene that has the rest: here with no floor.",
             lambda: scene(sort(), view(), kit.studio_lamps(reach=1.7), environment=kit.studio_surroundings(kit.LIGHT_PANELS), tonemap="neutral", **room)),
            ("Three lamps with nothing round them to mirror, and a camera that goes round. Metal is flat in it.",
             lambda: scene(sort(), kit.three_point(shadows=True), kit.orbit_camera(time, radius=5.9, height=2.3, fov="23deg", azimuth="-27deg"), background=PALETTE.cell, **room)),
        ],
        ("The look, on other surfaces", "", "piece room"): [
            ("A page of HTML in the same look: written() renders kit.page(…), with these rules.", lambda: written(kit.PAGE_STYLESHEET)),
            ("And in the dark palette.", lambda: written(kit.page_stylesheet(kit.DARK))),
            ("Part of a sheet in another palette: the dark one.", lambda: box(said(), stylesheet=kit.stylesheet(kit.DARK), **lined)),
            ("Or in one of the sketch's own.", lambda: box(said(), stylesheet=kit.stylesheet(river), **lined)),
        ],
        ("What it is set in", "", "piece open"): [
            ("The colours by name. One is an accent, and rose is its tint.", lambda: swatches(kit.PALETTE)),
            ("The same names on a dark ground.", lambda: swatches(kit.DARK)),
            ("The two families, for what is said and for code.",
             lambda: box(text("Storage 0123", font_family=kit.SANS), text("storage 0123", font_family=kit.MONO), font_size=32)),
            ("The rules, and those whose wells hold at the top left.",
             lambda: row(box(kit.well("a well", height=106), stylesheet=kit.STYLESHEET, flex=1), box(kit.well("a well", height=106), stylesheet=kit.PLAIN_STYLESHEET, flex=1), gap=8)),
        ],
    }


def shown(piece, said: str, field: str):
    """A piece in its field, over its call with the kit's own names in red, and what it is for."""
    call = kit.source(piece)
    return box(
        box(piece(), classes=field),
        kit.listing(call.replace("kit.", ""), marked=findall(r"kit\.(\w+)", call), font_size=10.5, line_height=1.3, white_space="normal"),
        text(said, classes="caption"), gap=6)


def pieces(week, time):
    """All of them, and a count of how many of the kit's names the sheet says."""
    all_of = groups(week, time)
    said = " ".join([*(kit.source(piece) for group in all_of.values() for _, piece in group), kit.source(written), kit.source(shown), kit.source(pieces), kit.source(stars), kit.source(groups)])
    named = {name for name in kit.__all__ if f"kit.{name}" in said}
    left = sorted(set(kit.__all__) - named)
    return kit.columns(
        box(stars(), (kit.section(heading, kit.comparison((shown(piece, use, field) for use, piece in group), columns=4, row_gap=14), minor=True, note=note, gap=9)
                      for (heading, note, field), group in all_of.items()), gap=12),
        spans=(12,)), len(named), left
