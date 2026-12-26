"""One hundred leaves of film on one sheet, and six more laid over one another above them, all from five open files.

A leaf is an element that shows a video. The wall has fifty pairs of them: a
sky, and over it dust, thrown paint or a dancer. Each file is decoded once
however many leaves show it, so every leaf of one film is at one frame, and
the card at the top says which.

Dust, stars and paint are on black, and laid over a sky as they are they would
hide it. Added in light, `plus-lighter`, black is nothing and only what was
lit arrives. The dancer is on nothing: his file has alpha, and he stands over
the sky as he is. In the panel he is there twice, once laid over and once added.

The five films stand in for footage. Programs in the folder beside this file
draw them when the sketch is first opened, which takes the better part of half
a minute with nothing to be seen, and they are kept from then on. A path to a
film of your own does as well as `films.DUST.file()`.

EDIT THESE FIRST
  PANEL: the six leaves of the panel from the bottom up, each a film, where it lies, how it meets what is under it, and
    how strong it is.
  DAY, NIGHT, DUST, BURST, DANCER: the films, how fast each runs, and where in it the sketch begins.
  SKIES, OVER: what the pairs of the wall are made of, by turns.
"""

from collections import Counter
from typing import NamedTuple

from video_compose import films

from sigil import kit, sketch, use_time
from sigil.arrange import cells
from sigil.elements import box, image, row, rule, text
from sigil.signals import computed
from sigil.video import Video

WIDTH, HEIGHT, PANEL_HEIGHT = 1080, 1920, 760
COLUMNS, ROWS = 5, 10


class Film(NamedTuple):
    name: str
    footage: films.Footage
    rate: float  # how many of its seconds pass in one of the sketch's
    start: float  # where in it the sketch begins, in seconds
    fit: str = "cover"


DAY = Film("Day sky", films.DAY_SKY, 0.72, 0.0)
NIGHT = Film("Night sky", films.NIGHT_SKY, 0.85, 0.41)
DUST = Film("Dust", films.DUST, 0.98, 0.82)
BURST = Film("Colour burst", films.BURST, 1.11, 1.23)
DANCER = Film("Dancer", films.DANCER, 1.24, 1.64, fit="contain")
FILMS = DAY, NIGHT, DUST, BURST, DANCER


class Leaf(NamedTuple):
    film: Film
    place: tuple[float, float, float, float]  # left, top, width, height
    blend: str = "normal"
    opacity: float = 1.0


PANEL = [
    Leaf(DAY, (0, 0, WIDTH, PANEL_HEIGHT)),
    Leaf(DUST, (40, 190, 470, 300), "plus-lighter"),
    Leaf(NIGHT, (300, 250, 470, 320), "plus-lighter", 0.80),
    Leaf(BURST, (610, 190, 430, 260), "plus-lighter", 0.88),
    Leaf(DANCER, (700, 400, 340, 340)),
    Leaf(DANCER, (60, 520, 230, 230), "plus-lighter", 0.88),
]
SKIES, OVER = (DAY, NIGHT), (DUST, BURST, DANCER)

STYLESHEET = [
    # What is shown here gives off light, so the words are light on dark.
    kit.stylesheet(kit.DARK),
    rule(".sheet", width=WIDTH, height=HEIGHT),
    # What holds blended leaves cuts them to itself, so each is mixed with what is in there and not with the whole sheet.
    rule(".layers, .pair", position="absolute", overflow="hidden"),
    rule(".leaf", position="absolute"),
    rule(".card", position="absolute", left=42, top=34, width=WIDTH - 84, padding=18, gap=14, background=kit.DARK.background),
    rule(".title_card", padding=0),
    rule(".title", font_size=40, letter_spacing=-1.2),
    rule(".films", gap=24),
    rule(".film", flex=1, gap=4),
]


def wall(width: float, height: float) -> list[tuple[Leaf, Leaf]]:
    """The pairs of the wall: a sky, and what lies over it."""
    pairs = []
    for number in range(COLUMNS * ROWS):
        sky, over, room = SKIES[number % len(SKIES)], OVER[number % len(OVER)], (0, 0, width, height)
        # A dancer over the day hides it, and one over the night is added to it.
        blend = "normal" if over is DANCER and sky is DAY else "plus-lighter"
        pairs.append((Leaf(sky, room), Leaf(over, room, blend, 0.9 if over is DUST else 1.0)))
    return pairs


@sketch(size=(WIDTH, HEIGHT), capture_at=4.25, pixel_ratio=2)
def video_compose():
    time = use_time()
    videos = {film.name: Video(film.footage.file(), loop=True, playback_rate=film.rate, current_time=film.start)
              for film in FILMS}

    def shown(leaf: Leaf):
        left, top, width, height = leaf.place
        return image(videos[leaf.film.name], object_fit=leaf.film.fit, classes="leaf", left=left, top=top, width=width,
                     height=height, mix_blend_mode=leaf.blend, opacity=leaf.opacity)

    places = cells(0, PANEL_HEIGHT, WIDTH, HEIGHT - PANEL_HEIGHT, columns=COLUMNS, rows=ROWS)
    pairs = wall(*places[0][2:])
    leaves = Counter(leaf.film.name for leaf in [*PANEL, *(leaf for pair in pairs for leaf in pair)])
    decoded = {film.name: videos[film.name].fps * film.rate for film in FILMS}
    alone = sum(count * decoded[name] for name, count in leaves.items())

    def standing(film: Film):
        """How many leaves show a film, and the frame that every one of them shows."""
        video = videos[film.name]
        # `video.current_time` is where the last frame that was drawn had it, which no signal follows. This is the time of the
        # frame that is being drawn, by the rule that the film plays by.
        at = computed(lambda: (film.start + film.rate * time()) % video.duration)
        return box(
            kit.meter(computed(lambda: at() / video.duration), film.name, f"{leaves[film.name]} leaves", bar=kit.DARK.figure),
            text(computed(lambda: f"frame {int(at() * video.fps) + 1} of {video.duration * video.fps:.0f}"), classes="caption"),
            classes="film")

    return box(
        box(*map(shown, PANEL), classes="layers", left=0, top=0, width=WIDTH, height=PANEL_HEIGHT),
        *(box(*map(shown, pair), classes="pair", left=left, top=top, width=width, height=height)
          for pair, (left, top, width, height) in zip(pairs, places)),
        box(kit.title_card(
                "One hundred video leaves",
                subtitle="Shared playback · layered panel · additive effects · native alpha",
                notes=[text(f"{sum(decoded.values()):.0f} frames a second are decoded for {leaves.total()} leaves.\n"
                            f"If each read its own file it would be {alone:,.0f}.", classes="caption", white_space="pre")]),
            row(*map(standing, FILMS), classes="films"), classes="card"),
        classes="sheet", stylesheet=STYLESHEET,
    )
