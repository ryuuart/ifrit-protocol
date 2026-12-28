"""A film as a matte: what of it can cut another picture, which depends on how it was shot and on what its file keeps."""

from functools import cache

import numpy as np

from sigil import kit
from sigil.compositor import stack
from sigil.elements import Element, box, image, row, text
from sigil.filters import color_matrix
from sigil.io import image as picture
from sigil.masks import mask
from sigil.video import Video

from . import films, water
from .look import numbers, shown, still

CELL = 228, 128

# The wall is bluer than it is red or green, and nothing of the insect is: what is left of one when that is taken from it, held to 0 to 1, is the matte.
WALL = [int(films.BLUE[at:at + 2], 16) / 255 for at in (1, 3, 5)]
STRONG = 1 / (WALL[2] - (WALL[0] + WALL[1]) / 2)
KEY = (1, 0, 0, 0, 0,
       0, 1, 0, 0, 0,
       0, 0, 1, 0, 0,
       STRONG / 2, STRONG / 2, -STRONG, 0, 1)


def keyed(film):
    return color_matrix(film, KEY)


def crossing() -> Element:
    """A row for each way of shooting it, and a column for each thing it is read by, all over one picture of the pond."""
    gif, flat = films.as_others_keep_it()
    # A picture through a filter has no size that a mask can go by, so it is made a picture again.
    bright = still(color_matrix(water.ground(False), (1.7, .2, 0, 0, .07, .1, 1.7, 0, 0, .07, .1, .2, 1.5, 0, .05, 0, 0, 0, 1, 0)), water.WIDTH, water.HEIGHT)
    rows = [
        ("On nothing, .mov", films.beat()[1], (0,), "It has coverage, from none to all in small steps, so a clear skin lets a little through. By light, only what is pale cuts."),
        ("On nothing, .gif", gif, (0,), "A pixel of a GIF is there or it is not. The outline is right, and the skin of a wing is all or nothing. It counts in hundredths of a second, so its frames begin a little early or late."),
        ("The .mov, as .mp4", flat, (1,), "Its coverage is gone and nothing said so: each pixel is all there, and by coverage it cuts nothing away. It is now a film on black."),
        ("On black, .mp4", films.spray(), (1,), "Light is all there is of a spark. By its light it cuts as softly as it glows."),
        ("On blue, .mp4", films.on_blue(), (2,), "The wall is told by its colour. It is seen through the skin of a wing, so the skin is cut away too, as it should be."),
    ]
    heads = ("the film", ""), ("by coverage", "mask(pond, film)"), ("by light", 'mask(…, mode="luminance")'), ("by colour", "mask(pond, keyed(film))")
    cells = [text("how it was shot", classes="over")] + [box(text(name, classes="over"), text(code, classes="code"), gap=2) for name, code in heads]
    for name, path, serves, said in rows:
        film = Video(path, loop=True)
        cells += [box(text(name, classes="label"), text(said, classes="caption"), gap=4), shown(film, *CELL)]
        for place, made in enumerate((mask(bright, film), mask(bright, film, mode="luminance"), mask(bright, keyed(film)))):
            cells.append(shown(made, *CELL, marked=place in serves))
    gives = kit.table([(".mov, ProRes 4444", "yes, in small steps", "yes", "yes"), (".webm, VP9", "yes, in small steps", "yes", "yes"), (".gif", "yes, all or none", "yes", "yes"), (".mp4, H.264", "never", "yes", "yes")],
                      heads=("What a kind of file can give", "its coverage", "its light", "its colour"), left=(1, 2, 3), grid_template_columns="3fr 3fr 2fr 2fr")
    said = text("Every matte here is a film, and it is playing: at each moment of the sketch the pond is cut by the frame of that moment. Light and colour are in every film there is, so either can cut "
                "with any. What a file can lack is coverage, and an .mp4 never has it.", classes="caption")
    return box(box(*cells, display="grid", grid_template_columns=f"1fr repeat(4, {CELL[0]}px)", column_gap=14, row_gap=12, align_items="start"), kit.columns(said, gives, spans=(4, 8)), gap=22)


WIDER = (14, 3.2), (52, 4.4)                    # how far the light of a drop is spread, in pixels of the film, and how much of it is given back: twice, for a gain on a
                                                # layer of 256 steps shows them, and two small ones less than one large


def lit_by_a_film() -> Element:
    """The pond at night, and as it is by day where the light of the spray falls: one film of it, twice, and a second film that says where."""
    drops, pond = Video(films.spray(), loop=True, current_time=0.4), Video(films.pond(False), loop=True)
    night = color_matrix(pond, (.12, .08, .02, 0, 0, .09, .12, .05, 0, .004, .12, .17, .15, 0, .02, 0, 0, 0, 1, 0))
    day = color_matrix(pond, (1.35, .10, 0, 0, .015, 0, 1.35, 0, 0, .015, 0, .1, 1.2, 0, .015, 0, 0, 0, 1, 0))

    def soft(wide: float):
        """The drops made soft for a room so wide: how far a blur reaches is said in units of where it is shown."""
        light = drops
        for far, gain in WIDER:
            light = color_matrix(stack(light).blurred(far * wide / drops.width), (gain, 0, 0, 0, 0, 0, gain, 0, 0, 0, 0, 0, gain, 0, 0, 0, 0, 0, 1, 0))
        return light

    lit = mask(day, soft(drops.width), mode="luminance", size=(drops.width, drops.height))
    whole = {"position": "absolute", "left": -92, "top": -70, "width": 1000, "height": 562}
    large = box(image(night, **whole), image(lit, **whole), image(drops, mix_blend_mode="plus-lighter", opacity=0.5, **whole), position="relative", width=860, height=420, overflow="hidden", flex_shrink=0)

    def part(shown_, name, caption):
        return row(shown(shown_, 164, 92), box(text(name, classes="label"), text(caption, classes="caption"), gap=4, flex_grow=1, flex_basis=0), gap=14)

    return row(large, box(part(night, "The film beneath", "The pond, playing, made dark and blue."), part(drops, "The film that lights it", "Drops, shot on black. It is added last, at half its strength."),
                          part(soft(164), "Its light, made soft", "So that a drop lights what is round it. This is the matte."),
                          part(lit, "What it uncovers", "The pond again, by day, held to where the matte is light."), gap=17, flex_grow=1), gap=22)


PLACE = 0.30                                    # the moment of the film whose wing is looked at
WING = 393, 290, 102, 54                         # a piece of it, in pixels of a frame 960 wide


@cache
def coverages() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """How much there is of every pixel of one frame: as it was filmed, as the key finds it, and as its light says."""
    size = 960, 540
    true = numbers(still(Video(films.beat()[0]).frame(PLACE), *size))
    film = Video(films.on_blue()).frame(PLACE)
    by_colour = numbers(still(keyed(film), *size))[..., 3]
    seen = true[..., :3] * true[..., 3:]
    return true[..., 3], by_colour, seen @ np.array((0.2126, 0.7152, 0.0722))


def a_clear_wing() -> Element:
    """A piece of a wing at four times its size, as coverage in white: true, by colour and by light."""
    true, by_colour, by_light = coverages()
    x, y, wide, high = WING
    there = (true > 0.02) & (np.indices(true.shape)[1] > 130)
    body = true > 0.985

    def one(values, label, caption):
        piece = values[y:y + high, x:x + wide]
        return kit.figure(image(picture(np.repeat(piece[..., None], 3, 2)), width=wide * 4, height=high * 4, image_rendering="pixelated"), label=label, caption=caption)

    off = lambda values: np.abs(values - true)[there].mean()
    return kit.columns(one(true, "As it was filmed, on nothing", f"The skin of the wing has {np.median(true[(true > 0.05) & (true < 0.3)]):.0%} of a pixel, and its veins nearly all."),
                       one(by_colour, "By colour, from the blue", f"Off by {off(by_colour):.0%} on the mean, where there is anything of the insect. The file keeps one colour to four pixels, and the edges show it."),
                       one(by_light, "By light", f"Off by {off(by_light):.0%}. The body is all there, and its light says {by_light[body].mean():.0%}: it is red, and red is dark."), spans=(4, 4, 4))
