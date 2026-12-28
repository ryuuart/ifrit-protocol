"""Where a film goes: into a room of another shape, through a pen, over other films a hundred times, and on whatever is beneath it."""

from math import floor

from sigil import Graphics, kit
from sigil.elements import Element, box, image, row, text
from sigil.fills import region
from sigil.signals import computed
from sigil.video import Video

from . import films, water
from .films import FRAMES, OVER_THE_POND
from .look import NIGHT, RED, pen, still

FITS = {
    "cover": "Filled, and what does not go in is cut off. It is as it was filmed.",
    "contain": "All of it, and the room it leaves is bare.",
    "fill": "All of it, and no longer the shape it was.",
    "none": "As many units as the film has pixels, about its middle.",
}
ROOMS = (200, 72), (74, 122)                    # a room wider than the film, and one taller
CELL = 305, 132


def laid(fit: str, room: tuple[float, float], film: tuple[float, float]) -> tuple[float, float]:
    """How large a picture is laid in a room."""
    if fit == "fill":
        return room
    shares = room[0] / film[0], room[1] / film[1]
    share = {"cover": max(shares), "contain": min(shares), "none": 1}[fit]
    return film[0] * share, film[1] * share


def fitted() -> Element:
    """Each way in both rooms, with a red line round all of the film as large as it is laid, in the room or out of it."""
    film = Video(films.small(films.pond(False), 224), loop=True)
    size = film.width, film.height

    def one(fit, room):
        wide, high = laid(fit, room, size)
        stretched = (wide / size[0]) / (high / size[1])
        kept = min(1, room[0] / wide) * min(1, room[1] / high)

        def outlined(graphics: Graphics):
            graphics.no_fill()
            graphics.stroke(RED)
            graphics.stroke_width(1)
            graphics.stroke_dasharray([3, 3])
            graphics.rect((CELL[0] - wide) / 2, (CELL[1] - high) / 2, wide, high)

        words_ = f"{kept:.0%} of it is seen" + ("" if abs(stretched - 1) < 0.01 else f", {max(stretched, 1 / stretched):.1f} times too {'wide' if stretched > 1 else 'high'}")
        return box(box(image(film, width=room[0], height=room[1], object_fit=fit, background=kit.PALETTE.cell, position="absolute", left=(CELL[0] - room[0]) / 2, top=(CELL[1] - room[1]) / 2),
                       pen(outlined, *CELL, position="absolute", inset=0), position="relative", width=CELL[0], height=CELL[1]), text(words_, classes="caption", text_align="center", color=RED if abs(stretched - 1) >= 0.01 else None), gap=2)

    return kit.comparison(*(kit.figure(*(one(fit, room) for room in ROOMS), label=fit.capitalize(), code=f'object_fit="{fit}"', caption=caption) for fit, caption in FITS.items()))


PICTURE_AT = 0.02                               # the moment of the film that a piece is cut from
PIECE = 588, 316, 160, 96                       # where the wings are hinged, in pixels of the film


def its_own_size() -> Element:
    """A picture of 160 by 96 pixels in a room of 64 by 64 units, each way, and enlarged so that its pixels are seen."""
    PICTURE = region(still(Video(films.beat()[0]).frame(PICTURE_AT), films.WIDE, films.HIGH), *PIECE)
    large, size = 148, (PICTURE.width, PICTURE.height)

    def one(fit, caption):
        small = image(PICTURE, width=64, height=64, object_fit=fit, background=NIGHT)
        pixels = still(image(PICTURE, width=64, height=64, object_fit=fit, background=NIGHT), 64, 64)
        return kit.figure(row(small, image(pixels, width=large, height=large, image_rendering="pixelated"), gap=10, align_items="flex-start"),
                          label=fit.capitalize(), code=f'object_fit="{fit}"', caption=caption, width=222, flex_shrink=0)

    def whole(graphics: Graphics):
        share = graphics.width / size[0]
        graphics.image(PICTURE, 0, 0, graphics.width, graphics.height)
        graphics.no_fill()
        graphics.stroke("#ff2f4e")
        graphics.stroke_width(2)
        graphics.rect((size[0] - 64) / 2 * share, (size[1] - 64) / 2 * share, 64 * share, 64 * share)

    return row(kit.figure(pen(whole, 247, 148, background=NIGHT), label="PICTURE", code=f"{size[0]} × {size[1]} pixels", caption="Where the wings are hinged. In red, all that “none” has of it: its middle, a pixel to a unit.", width=247, flex_shrink=0),
               one("none", "As large as it is. Every pixel is one that was filmed."), one("contain", "All of it, made smaller by two and a half."),
               one("cover", "Made smaller until it is just high enough."), one("fill", "Narrower than it was filmed."), gap=24, align_items="flex-start")


def by_a_pen(time) -> Element:
    """A film as the ink of a word, as the ground of a box, and as a picture that a pen lays down where it is told."""
    film = Video(films.pond(True), loop=True)
    small = Video(films.small(films.pond(True)), loop=True)

    def word(graphics: Graphics):
        graphics.no_stroke()
        graphics.text_style(kit.SANS, 236, font_weight=800, letter_spacing=-10)
        graphics.fill(film)
        graphics.text("1/40", -8, 176)

    def thrown(graphics: Graphics):
        for place in range(7):
            with graphics.state():
                graphics.translate(58 + place * 46, 92)
                graphics.rotate((place - 3) * 0.13)
                graphics.image(small.frame(time() - place * 2 / FRAMES), -72, -62 + (place - 3) ** 2 * 3.4, 144, 81)

    return kit.columns(
        kit.figure(pen(word, 516, 190), label="The ink of a word", code="graphics.fill(film)", caption="The film is as large as the drawing, and the letters are where it is let through."),
        kit.figure(box(text("A second of film", color="white", font_size=19, font_weight=700), text("and what is written over it", color="white", font_size=12), background=small, width=305, height=172, padding=14, justify_content="flex-start"),
                   label="The ground of a box", code="box(…, background=film)", caption="It is stretched over the box, whatever shape that is. No word has it cover the box and keep its own."),
        kit.figure(pen(thrown, 410, 172), label="Dealt out by a pen", code="graphics.image(film.frame(t - k / 12), …)", caption="One open file. Each is two frames behind the one before."),
        spans=(5, 3, 4))


COLUMNS, ROWS = 10, 5
LEAF = 122, 68.6
TOGETHER = 2                                    # rows of the wall that are all at one moment


def on_the_insect(film, width: float, height: float, bare: float = 0, **said) -> Element:
    """A film of the insect or of its marks laid over a picture of the pond so large, where the insect in the pond is. ``bare`` is a share left out at the left."""
    left, top, share = OVER_THE_POND
    scale = max(width / films.WIDE, height / films.HIGH)                        # the pond covers its room, and this goes with it
    x, y = (width - films.WIDE * scale) / 2 + left * scale, (height - films.HIGH * scale) / 2 + top * scale
    return box(image(film, width=films.WIDE * share * scale, height=films.HIGH * share * scale, position="absolute", left=x - bare * width, top=y),
               position="absolute", left=bare * width, top=0, width=width * (1 - bare), height=height, overflow="hidden", **said)


def wall(time) -> Element:
    """Fifty pairs: a pond, and over it the marks of its insect, a second insect or drops. Beneath, how far each of the files is."""
    beds = [("The pond", films.small(films.pond(False)), 1.0, 0.0), ("At dusk", films.small(films.pond(True)), 1.0, 0.0)]
    overs = [("Its tips", films.small(films.tips()), 1.0, 0.0), ("Another", films.beat()[1], 0.8, 0.5), ("The spray", films.small(films.spray()), 0.9, 0.7)]
    files = {name: (Video(path, loop=True, playback_rate=rate, current_time=start), rate, start) for name, path, rate, start in beds + overs}

    def leaf(name, place):
        film, rate, start = files[name]
        # No file is asked for more than eight moments at once, which is as many as it is read at.
        behind = 0 if place // COLUMNS < TOGETHER else place // COLUMNS - TOGETHER + place % COLUMNS // 2
        # A leaf that is at its film's own place shows the film. One that is behind asks for its moment.
        maker = film if not behind else computed(lambda: film.frame(start + rate * time() - 2 * behind / FRAMES))
        if name == "Its tips":
            return on_the_insect(maker, *LEAF, mix_blend_mode="plus-lighter")
        if name == "Another":
            return image(maker, width=LEAF[0] * 0.62, height=LEAF[1] * 0.62, position="absolute", left=LEAF[0] * 0.40, top=LEAF[1] * 0.40)
        return image(maker, width=LEAF[0], height=LEAF[1], position="absolute", inset=0, object_fit="cover", **({"mix_blend_mode": "plus-lighter", "opacity": 0.9} if name == "The spray" else {}))

    pairs = []
    for place in range(COLUMNS * ROWS):
        bed, over = beds[place % 2][0], overs[place % 3][0]
        pairs.append(((bed, over), box(leaf(bed, place), leaf(over, place), position="relative", width=LEAF[0], height=LEAF[1], overflow="hidden", flex_shrink=0)))
    many = {name: sum(name in names for names, _ in pairs) for name in files}
    due = {name: film.fps * rate for name, (film, rate, _) in files.items()}

    def standing(name):
        film, rate, start = files[name]
        at = computed(lambda: (start + rate * time()) % film.duration)
        return box(kit.meter(computed(lambda: at() / film.duration), name, computed(lambda: f"{floor(at() * film.fps + 1e-6)}")), text(f"on {many[name]} leaves; {due[name]:.0f} due a second", classes="caption"), gap=3)

    alone = sum(many[name] * due[name] for name in files)
    leaves = box(*(pair for _, pair in pairs), display="grid", grid_template_columns=f"repeat({COLUMNS}, 1fr)", gap=6.6)
    return box(leaves, row(*(box(standing(name), width=168, flex_shrink=0) for name in files), text(
        f"Worked out from the rates, and not measured: at one moment all together, the five have {sum(due.values()):.0f} frames a second to be read for {sum(many.values())} leaves, and would have {alone:,.0f} with a file open for each. "
        f"Two rows are at one moment. Beneath, each row and each second leaf is two frames further back: {ROWS - TOGETHER - 1 + (COLUMNS - 1) // 2 + 1} moments.", classes="caption", flex_grow=1, flex_basis=0), gap=18), gap=12)


def on_what() -> Element:
    """A painting of the pond, the insect laid on it, and over that its gilded marks, laid down and added."""
    ground = water.ground(False)
    insect, marks = Video(films.beat()[0], loop=True), Video(films.tips(), loop=True)
    size = 412, 228

    def one(label, code, caption, *over):
        return kit.figure(box(image(ground, width=size[0], height=size[1], object_fit="cover", position="absolute", inset=0), *over, position="relative", width=size[0], height=size[1], overflow="hidden"),
                          label=label, code=code, caption=caption)

    def flying():
        return on_the_insect(insect, *size, bare=0.09)

    return kit.comparison(
        one("Filmed on nothing", "beat.mov", "The film says for each pixel how much of it there is, so it is laid down as it is.", flying()),
        one("Filmed on black, laid over that", "tips.mov", "The marks of its four wings, gilded and shot alone. Black is a colour like another: it lies on all of it but the edges.", flying(), on_the_insect(marks, *size)),
        one("Filmed on black, and added", 'mix_blend_mode="plus-lighter"', "Black adds nothing. What was lit is all that comes, and it falls on the tips.", flying(), on_the_insect(marks, *size, mix_blend_mode="plus-lighter")))
