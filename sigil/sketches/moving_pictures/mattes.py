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

CELL = 186, 104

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
    bright = water.ground(True)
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
    return box(*cells, display="grid", grid_template_columns=f"1fr repeat(4, {CELL[0]}px)", column_gap=14, row_gap=12, align_items="start")


def lit_by_a_film() -> Element:
    """The pond at night, and lit where the spray is, by the light of the spray."""
    film = Video(films.spray(), loop=True)
    pond = water.ground(False)
    night = color_matrix(pond, (.10, .06, .02, 0, 0, .08, .10, .04, 0, .004, .10, .14, .12, 0, .02, 0, 0, 0, 1, 0))
    day = color_matrix(pond, (1.5, .25, 0, 0, .02, .1, 1.45, 0, 0, .02, 0, .1, 1.1, 0, .02, 0, 0, 0, 1, 0))
    # The light of a drop reaches round it: the film made soft, and as bright again as that made it dim.
    gain = 4.2
    def soft(wide: float):
        """The film made soft for a room so wide: how far a blur reaches is said in units of where it is shown."""
        return color_matrix(stack(film).blurred(30 * wide / pond.width), (gain, 0, 0, 0, 0, 0, gain, 0, 0, 0, 0, 0, gain, 0, 0, 0, 0, 0, 1, 0))

    lit = mask(day, soft(pond.width), mode="luminance", size=(pond.width, pond.height))
    fills = {"position": "absolute", "left": 0, "width": 860, "height": 484, "top": -80}
    large = box(image(night, **fills), image(lit, **fills), image(film, mix_blend_mode="plus-lighter", **fills), position="relative", width=860, height=400, overflow="hidden", flex_shrink=0)

    def part(shown_, name, caption):
        return row(shown(shown_, 164, 92), box(text(name, classes="label"), text(caption, classes="caption"), gap=4, flex_grow=1, flex_basis=0), gap=14)

    return row(large, box(part(night, "The night", "One painting of the pond, dark and turned to blue."), part(film, "The film", "Drops, on black. It is what comes last, added."), part(soft(164), "Softened", "It is made soft so that a drop lights what is round it."),
                          part(lit, "What it cuts", "The same painting with all its light, held to where the film is light."), gap=10, flex_grow=1), gap=22)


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
    """A piece of a wing at six times its size, as coverage in white: true, by colour and by light."""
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
