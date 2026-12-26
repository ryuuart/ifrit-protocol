"""One hundred leaves of film on one sheet, and six more laid over one another above them, all from five open files.

A leaf is an element that shows a video. The wall has fifty pairs of them: a
sky, and over it dust, thrown paint or a dancer. Each file is decoded once
however many leaves show it, so every leaf of one film is at one frame, and
the band between says which.

Dust, stars and paint were filmed against black, and laid over a sky as they
are they hide it. Added in light, `plus-lighter`, black is nothing and only
what was lit arrives. In the panel each of the three lies there as filmed at
first, on its black, and then that goes. The dancer was filmed on nothing:
her file has alpha, and she stands over the sky as she is.

The films are made by the folder beside this file when the sketch is first
opened, which takes some seconds, and kept.

EDIT THESE FIRST
  PANEL: the six leaves of the panel from the bottom up, each a film, where it lies, how it meets what is under it,
    how strong it is, and when its black goes.
  RATES, STARTS: how fast each film runs, and where in it the sketch begins.
  OVER: what lies over the skies of the wall, by turns.
"""

from collections import Counter
from typing import NamedTuple

from video_compose import films

from sigil import kit, sketch, use_time
from sigil.arrange import cells
from sigil.elements import box, image, row, rule, text
from sigil.motion import keyframes
from sigil.signals import computed
from sigil.video import Video

WIDTH, HEIGHT, PANEL_HEIGHT, BAND = 1080, 1920, 760, 100
COLUMNS, ROWS = 5, 10
AROUND = 14.0  # seconds until the panel is laid again

DAY, NIGHT, DUST, BURST, DANCER = range(5)
FOOTAGE = films.DAY_SKY, films.NIGHT_SKY, films.DUST, films.BURST, films.DANCER
NAMES = "Day sky", "Night sky", "Dust", "Colour burst", "Dancer"
GROUNDS = "opaque", "on black", "on black", "on black", "with alpha"
RATES = 0.72, 0.85, 0.98, 1.11, 1.24
STARTS = 0.0, 0.41, 0.82, 1.35, 1.64


class Leaf(NamedTuple):
    film: int
    place: tuple[float, float, float, float]  # left, top, width, height
    blend: str = "normal"
    opacity: float = 1.0
    black_goes: float = 0.0  # seconds; a film that was shot on no black has none


PANEL = [
    Leaf(DAY, (0, 0, WIDTH, PANEL_HEIGHT)),
    Leaf(DUST, (40, 190, 470, 300), "plus-lighter", 1.0, 1.6),
    Leaf(NIGHT, (300, 250, 470, 320), "plus-lighter", 0.80, 3.0),
    Leaf(BURST, (610, 190, 430, 260), "plus-lighter", 0.88, 5.0),
    Leaf(DANCER, (700, 400, 340, 340)),
    Leaf(DANCER, (60, 520, 230, 230), "plus-lighter", 0.88),
]
OVER = DUST, BURST, DANCER

STYLESHEET = [
    kit.STYLESHEET,
    rule(".sheet", width=WIDTH, height=HEIGHT),
    # What holds blended leaves cuts them to itself, so each is mixed with what is in there and not with the whole sheet.
    rule(".layers, .pair", position="absolute", overflow="hidden"),
    rule(".leaf", position="absolute"),
    rule(".frame", position="absolute", border="1px solid #ffffff55"),
    rule(".black", position="absolute", background="#000000"),
    rule(".said", position="absolute", padding="3px 6px", translate_y="-100%", font_size=11, line_height=1.2,
         background=kit.PALETTE.background, color=kit.PALETTE.foreground),
    rule(".said.spoken", background=kit.PALETTE.warm, color=kit.PALETTE.background),
    rule(".title_card", position="absolute", left=42, top=42, width=WIDTH - 84, height=132, padding=18, align_items="flex-end",
         background=kit.PALETTE.background),
    rule(".title.minor", font_size=48, letter_spacing=-1.6),
    rule(".number", font_size=92),
    rule(".numeral", gap=2),
    rule(".band", position="absolute", top=PANEL_HEIGHT, width=WIDTH, height=BAND, background=kit.PALETTE.background),
    rule(".source", width=WIDTH / COLUMNS, padding=14, gap=5),
]


@sketch(size=(WIDTH, HEIGHT), capture_at=4.25)
def video_compose():
    time = use_time()
    videos = [Video(footage.file(), loop=True, playback_rate=rate, current_time=start)
              for footage, rate, start in zip(FOOTAGE, RATES, STARTS)]
    leaves = Counter()  # how many have been made of each film

    def leaf(film: int, place, blend="normal", opacity=1.0):
        leaves[film] += 1
        left, top, width, height = place
        return image(videos[film], object_fit="contain" if film == DANCER else "cover", classes="leaf",
                     left=left, top=top, width=width, height=height, mix_blend_mode=blend, opacity=opacity)

    def laid(layer: Leaf, number: int):
        """A leaf of the panel over its black, for as long as that is there; its edge; and how it meets what is under it."""
        left, top, width, height = layer.place
        lands = 0.15 * number
        there = keyframes([(lands, 0), (lands + 0.2, 1), (AROUND - 0.6, 1), (AROUND - 0.2, 0)])
        black = keyframes([(lands, 0), (lands + 0.2, 1), (layer.black_goes, 1), (layer.black_goes + 0.6, 0)])
        shows = computed(lambda: there(time() % AROUND))
        as_filmed = computed(lambda: time() % AROUND < layer.black_goes)
        met = computed(lambda: "on its black" if as_filmed() else f"{layer.blend} at {layer.opacity:g}")
        where = dict(left=left, top=top, width=width, height=height)
        return (
            box(classes="black", opacity=computed(lambda: black(time() % AROUND) if layer.black_goes else 0), **where),
            leaf(layer.film, layer.place, layer.blend, computed(lambda: layer.opacity * shows())),
            box(classes="frame", opacity=shows, **where),
            text(computed(lambda: f"{number}  {NAMES[layer.film]}, {met()}"), opacity=shows,
                 classes=["said", {"spoken": as_filmed}], left=left, top=top + height),
        )

    ground, *others = PANEL
    laid_over = [laid(layer, number) for number, layer in enumerate(others, 2)]
    panel = box(leaf(*ground[:4]),
                *(part for black, film, _, _ in laid_over for part in (black, film)),
                *(edge for _, _, edge, _ in laid_over), *(words for *_, words in laid_over),
                classes="layers", left=0, top=0, width=WIDTH, height=PANEL_HEIGHT)

    wall = []
    for number, (left, top, width, height) in enumerate(
            cells(0, PANEL_HEIGHT + BAND, WIDTH, HEIGHT - PANEL_HEIGHT - BAND, columns=COLUMNS, rows=ROWS)):
        sky, over, room = number % 2, OVER[number % len(OVER)], (0, 0, width, height)
        # A dancer over the day hides it, and one over the night is added to it.
        blend = "normal" if over == DANCER and sky == DAY else "plus-lighter"
        wall.append(box(leaf(sky, room), leaf(over, room, blend, 0.9 if over == DUST else 1.0),
                        classes="pair", left=left, top=top, width=width, height=height))

    decoded = sum(video.fps * rate for video, rate in zip(videos, RATES))
    alone = sum(count * videos[film].fps * RATES[film] for film, count in leaves.items())

    def source(film: int):
        """What the file of a film has and where it stands, which is where every leaf of it stands."""
        video = videos[film]
        at = computed(lambda: (STARTS[film] + RATES[film] * time()) % video.duration)
        return box(
            kit.meter(computed(lambda: at() / video.duration), NAMES[film], f"{leaves[film]} leaves", bar=kit.PALETTE.figure),
            text(computed(lambda: f"frame {int(at() * video.fps) + 1} of {video.duration * video.fps:.0f}"), classes="caption"),
            text(f"{video.width} × {video.height}, {GROUNDS[film]}, runs at {RATES[film]:g}", classes="caption"),
            classes="source")

    return box(
        panel, *wall,
        kit.title_card(
            "One hundred video leaves",
            subtitle=f"{leaves.total() - len(PANEL)} on the wall below and {len(PANEL)} laid over one another here, "
                     f"from {len(videos)} open files",
            notes=[kit.numeral(f"{decoded:.0f}", caption=f"frames a second to decode; {alone:,.0f} if each leaf read its own")]),
        row(*map(source, range(len(videos))), classes="band"),
        classes="sheet", stylesheet=STYLESHEET,
    )
