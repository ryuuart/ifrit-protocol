"""Which picture stands at a time: one question put to every store there is, and what each file says of itself."""

import json
from bisect import bisect
from functools import partial
from math import floor

from PIL import Image as Pillow
from PIL import ImageSequence

from sigil import Graphics, kit
from sigil.elements import Element, box, row, text
from sigil.fills import Spritesheet, frame, region
from sigil.io import image as picture
from sigil.signals import computed
from sigil.video import Video

from . import films, stored
from .films import FRAMES
from .look import HAIR, INK, NIGHT, RED, WIDTH, pen, shown, words
from .stored import COLUMNS, ROWS

MOMENTS = (0, 0.30, 0.75, (FRAMES - 1) / FRAMES, 1.0, 1.6, -0.1)
SAID = ("0 s", "0.30 s", "0.75 s", "the last frame", "one frame on", "1.60 s", "−0.10 s")
CELL = 110, 78


def crossing() -> Element:
    """A row for each store and a column for each moment. A red edge is on each picture that is not the one the film answers with."""
    files = stored.stores()
    film, round_ = Video(films.one_beat()), Video(films.one_beat(), loop=True)
    held = Video(files["held.gif"], loop=True)
    starts = [start / 1000 for start in stored.begins()]
    with Pillow.open(files["held.gif"]) as clip:
        # Each is made one of red, green, blue and coverage first: handed over with its palette, its numbers are read as greys.
        pictures = [picture(each.convert("RGBA")) for each in ImageSequence.Iterator(clip)]
    sheet = stored.opened("sheet.png")
    packed = Spritesheet(stored.opened("packed.png"), files["packed.json"].read_text(encoding="utf-8"))
    tagged = Spritesheet(sheet, json.loads(files["tagged.json"].read_text(encoding="utf-8")))

    def held_at(time):
        return stored.HELD_AT[bisect(starts, (time + 1e-9) % 1) - 1]

    def goes_round(time):
        return floor(time * FRAMES + 1e-6) % FRAMES

    rows = [
        ("A film", "Video(path)\n  .frame(t)", film.frame, lambda time: min(max(floor(time * FRAMES + 1e-6), 0), FRAMES - 1), "By its rate, which it knows. Past an end, the picture at that end stands."),
        ("The same, looped", "Video(path, loop=True)\n  .frame(t)", round_.frame, goes_round, "Past an end it comes round, before the beginning too."),
        ("A GIF", 'Video("held.gif",\n  loop=True).frame(t)', held.frame, held_at, "By how long each picture is held. It has nine, and each stands for two or more of the film's."),
        ("The GIF by hand", "pictures[bisect(starts,\n  t % 1) - 1]", lambda time: pictures[bisect(starts, (time + 1e-9) % 1) - 1], held_at, "The same answer. Its file has lengths and no beginnings: they are added up."),
        ("A sheet, by place", "frame(sheet, t * 24,\n  columns=6, rows=4)", lambda time: frame(sheet, time * FRAMES, columns=COLUMNS, rows=ROWS), goes_round, "By a number that the author makes of the time. It always goes round."),
        ("Packed, by name", 'packed.frame("beat",\n  t * 24)', lambda time: packed.frame("beat", time * FRAMES), goes_round, "As above, from pictures cut, turned and strewn. The dial was not filmed for it."),
        ("Tagged, by run", 'tagged.frame("beat",\n  t * 24)', lambda time: tagged.frame("beat", time * FRAMES), goes_round, "As above. The file says how long each is held, and that is not read."),
    ]
    cells = [text("")] + [text(said, classes="over") for said in SAID] + [text("picture over time", classes="over"), text("how it is found", classes="over")]
    for name, code, asked, place, how in rows:
        cells.append(box(text(name, classes="label"), text(code, classes="code", white_space="pre"), gap=3))
        for moment in MOMENTS:
            due = rows[0][3](moment)
            cells.append(shown(asked(moment), *CELL, marked=place(moment) != due))
        cells += [pen(partial(steps, place), 98, CELL[1]), text(how, classes="caption")]
    return box(*cells, display="grid", grid_template_columns=f"176px repeat({len(MOMENTS)}, {CELL[0]}px) 98px 1fr", column_gap=8, row_gap=11, align_items="start")


def steps(place, graphics: Graphics) -> None:
    """Which picture stands from a quarter of a beat before the beginning to three beats after it."""
    left, right = -0.4, 2.4
    across = lambda time: (time - left) / (right - left) * graphics.width
    up = lambda index: graphics.height - 4 - (graphics.height - 8) * index / (FRAMES - 1)
    graphics.no_stroke()
    graphics.fill(HAIR)
    for time in (0, 1, 2):
        graphics.rect(round(across(time)), 0, 1, graphics.height)
    line, before = [], None
    many = 2 * graphics.width
    for step in range(int(many) + 1):
        time = left + (right - left) * step / many
        now = place(time)
        if before is not None and now != before:
            line.append((across(time), up(before)))
        line.append((across(time), up(now)))
        before = now
    graphics.no_fill()
    graphics.stroke(INK)
    graphics.stroke_width(1.4)
    graphics.polygon(line, closed=False)


def as_the_gif_is() -> Element:
    """The nine pictures of the GIF, whole and at one size, each over a bar as long as it is held."""
    path = stored.stores()["held.gif"]
    with Pillow.open(path) as clip:
        header = f"{clip.format}, {path.stat().st_size:,} bytes, {clip.width} × {clip.height}, {clip.n_frames} pictures, " + ("round for ever" if clip.info.get("loop") == 0 else "once")
        pictures = [picture(each.convert("RGBA")) for each in ImageSequence.Iterator(clip)]
        holds = [each.info["duration"] for each in ImageSequence.Iterator(clip)]
    starts, many = stored.begins(), len(holds)
    wide, gap = 136, (WIDTH - 136 * many) / (many - 1)
    share = WIDTH / sum(holds)

    def bars(graphics: Graphics):
        """Under each picture how long it is held, and from each to its bar the way there."""
        for place, (start, long) in enumerate(zip(starts, holds)):
            left, right, over = start * share, (start + long) * share, place * (wide + gap)
            graphics.no_stroke()
            graphics.fill(kit.PALETTE.cell)
            graphics.polygon([(over, 0), (over + wide, 0), (right - 1, 26), (left + 1, 26)])
            graphics.fill(RED if long > 100 else INK)
            graphics.rect(left + 1, 26, right - left - 2, 8)
            words(graphics, 12, RED if long > 100 else INK, 600)
            graphics.text(f"{long:.0f} ms", left + 1, 49)
            words(graphics, 11)
            graphics.text(f"from {start}", left + 1, 64)

    return kit.section("The GIF as its file is", box(row(*(shown(each, wide, wide * clip.height / clip.width) for each in pictures), gap=gap), pen(bars, WIDTH, 68)), minor=True,
                       note=f"A bar is as long as its picture is held: long where a wing turns about. Read before any picture was: {header}.", code="clip.info[\"duration\"]")


LAID = 0.80                                     # the size the packed sheet is shown at


def as_the_packer_left_it() -> Element:
    files = stored.stores()
    said = json.loads(files["packed.json"].read_text(encoding="utf-8"))
    sheet = stored.opened("packed.png")
    packed = Spritesheet(sheet, said)
    chosen = next(name for name, entry in said["frames"].items() if entry["rotated"] and name.startswith("beat_1"))

    def draw(graphics: Graphics):
        graphics.image(sheet, 0, 0, graphics.width, graphics.height)
        for name, entry in said["frames"].items():
            x, y, wide, high = (entry["frame"][side] * LAID for side in "xywh")
            if entry["rotated"]:
                wide, high = high, wide
            graphics.no_fill()
            graphics.stroke("#ff2f4e" if entry["rotated"] else "#6f6b60")
            graphics.stroke_width(1.5 if name == chosen else 0.75)
            graphics.rect(x + 0.5, y + 0.5, wide - 1, high - 1)
            words(graphics, 8.5, "#ff6a80" if entry["rotated"] else "#a19d92")
            graphics.text(name.removesuffix(".png"), x + 3, y + 10)

    entry = said["frames"][chosen]
    cut, whole = entry["frame"], entry["sourceSize"]
    lies = region(sheet, cut["x"], cut["y"], cut["h"], cut["w"])
    share = 1.0

    def back(graphics: Graphics):
        graphics.image(packed.frames[chosen], 0, 0, graphics.width, graphics.height)
        graphics.no_fill()
        graphics.stroke("#ff2f4e")
        graphics.stroke_width(1)
        at = entry["spriteSourceSize"]
        graphics.rect(*(at[side] * graphics.width / whole["w"] for side in "xywh"))

    area = sum(each["frame"]["w"] * each["frame"]["h"] for each in said["frames"].values()) / (len(said["frames"]) * whole["w"] * whole["h"])
    return kit.section("The packed sheet as its file is", row(
        pen(draw, sheet.width * LAID, sheet.height * LAID, background=NIGHT),
        box(row(kit.figure(shown(lies, cut["h"] * share, cut["w"] * share, fit="fill"), label="As it lies", caption=f"{cut['w']} × {cut['h']}, a quarter turned"),
                kit.figure(pen(back, whole["w"] * share, whole["h"] * share, background=NIGHT), label="As it comes back", code=f'packed.frames["{chosen}"]',
                           caption=f"Upright, and {whole['w']} × {whole['h']} again. The red line is all that was kept."), gap=16),
            text(f"What is seen is {area:.0%} of what was filmed. Two runs come of the names alone, up to the number at the end: {' and '.join(f'“{name}”, of {len(run)}' for name, run in packed.animations.items())}.",
                 classes="caption"), gap=12, flex_grow=1),
        gap=20), minor=True, note="Trimmed of what is clear, and turned a quarter where the outline is red.", code="Spritesheet(image, json)")


def tags_and_the_wrap(time) -> Element:
    """Three runs of one sheet, playing, over the places each goes through; and a playhead that runs past the end."""
    files = stored.stores()
    tagged = Spritesheet(stored.opened("sheet.png"), files["tagged.json"].read_text(encoding="utf-8"))
    lanes = {"beat": lambda step: step % 24, "back": lambda step: 23 - step % 24, "to and fro": lambda step: 12 - abs(step % 24 - 12)}

    def lane(place):
        def draw(graphics: Graphics):
            now = floor(time() * FRAMES) % 48
            across, up = lambda step: (step + 0.5) / 48 * graphics.width, lambda at: graphics.height - 3 - (graphics.height - 6) * at / 23
            graphics.no_stroke()
            for step in range(48):
                graphics.fill(RED if step == now else INK)
                graphics.rect(across(step) - 1.6, up(place(step)) - 1.6, 3.2, 3.2)
        return draw

    runs = [kit.figure(shown(computed(partial(lambda name: tagged.frame(name, time() * FRAMES), name)), 226, 170), pen(lane(place), 226, 44),
                       label=f"“{name}”", code=f'.frame("{name}", t * 24)', caption=caption, width=226, flex_shrink=0)
            for (name, place), caption in zip(lanes.items(), ("Forward.", "Reverse.", "Ping-pong: each end is shown once."))]
    wrap = row(*(box(shown(tagged.frame("beat", 22 + step), 83, 62), text(f"{22 + step}", classes="reading_of"), text(f"shows {(22 + step) % 24}", classes="caption", color=RED if step > 1 else None), gap=2)
                 for step in range(6)), gap=6)
    return row(kit.section("Runs of the one sheet, by Aseprite's tags", row(*runs, gap=20), minor=True, note="Two times through, a dot for each picture.", width=718, flex_shrink=0),
               kit.section("A playhead that runs on", wrap, text("There are twenty-four, from 0. A sheet has no end to stand at: whoever wants one holds the number, min(place, 23).", classes="caption"),
                           kit.table([("A film", "its rate", "the author", "stands, or goes round"), ("A GIF", "each picture's", "by itself", "stands, or goes round"), ("A sheet", "nothing", "the author", "goes round"),
                                      ("Its JSON", "each picture's: not read", "names, tags", "goes round")],
                                     heads=("What each knows", "of time", "of order", "past the end"), left=(1, 2, 3)),
                           minor=True, note="From place 22.", flex_grow=1), gap=20)
