"""Every file the sheet reads: one insect filmed once each way, and the stores its frames are put in.

Each is written the first time it is asked for, into the folder this machine keeps temporary files in, under a name that is a digest of what makes it,
so that an edit to that is another file. It takes a minute or two the first time.
"""

import hashlib
import inspect
import tempfile
from collections.abc import Callable, Iterator
from math import cos, pi, sin, tau
from pathlib import Path


from sigil import Graphics, Image, Session, sketch, use_time
from sigil import Path as Outline
from sigil.compositor import shader, stack
from sigil.elements import Element, box, canvas, image
from sigil.fills import turbulence
from sigil.filters import displacement_map
from sigil.signals import computed
from sigil.video import Video, save

from . import darter, water

HERE = Path(__file__).parent
FRAMES = 24                                     # to a beat, which is a second of the film
BEATS = 40                                      # that the insect makes in a second: large dragonflies make 29 to 46
WHOLE = 2 * FRAMES                              # before the body, too, is where it was
FINE = 240                                      # frames to a beat of the film that slits are cut from
WIDE, HIGH = 1280, 720


def kept(name: str, *makers: str | Callable) -> Path:
    """Where a file is, named for the text of what makes it: files beside this one, functions, and values as they are written. It may not be there yet."""
    text = "".join(inspect.getsource(maker) if callable(maker) else (HERE / maker).read_text(encoding="utf-8") if maker.endswith((".py", ".wgsl")) else maker for maker in makers)
    stem, dot, kind = name.partition(".")
    path = Path(tempfile.gettempdir(), "sigil", "moving_pictures", f"{stem}-{hashlib.sha256(text.encode()).hexdigest()[:12]}{dot}{kind}")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def dial(beat) -> Element:
    """A hand that goes round once in a beat, at the lower left of every frame. In the second beat there is a dot at its middle."""
    def draw(pen: Graphics):
        now = beat()
        middle, turn = pen.width / 2, tau * now - pi / 2
        pen.no_fill()
        pen.stroke("#8f8a7e")
        pen.stroke_width(5)
        pen.circle(middle, middle, middle - 4)
        pen.stroke("#ff2f4e")
        pen.stroke_width(9)
        pen.line(middle, middle, middle + (middle - 8) * cos(turn), middle + (middle - 8) * sin(turn))
        if now % 2 >= 1 - 1e-6:
            pen.no_stroke()
            pen.fill("#ff2f4e")
            pen.circle(middle, middle, 11)
    return canvas(draw, position="absolute", left=26, bottom=26, width=84, height=84)


def shot(frames: int, a_beat: int, size: tuple[int, int] = (WIDE, HIGH), ground: str | None = None, dialled: bool = True, **stage) -> Iterator[Image]:
    """The insect filmed, so many frames of a beat, on nothing unless there is a ground. A narrower picture has the sides cut off."""
    width, wide = size[0], HIGH * size[0] // size[1]

    @sketch(size=(wide, HIGH), pixel_ratio=width / wide, fps=60)
    def film():
        time = use_time()
        beat = computed(lambda: round(time() * 60) / a_beat)
        return box(darter.stage(beat, width=wide, height=HIGH, position="absolute", inset=0, **stage), dial(beat) if dialled else None,
                   width=wide, height=HIGH, background=ground)

    session = Session(film)
    for frame in session.frames(frames):
        yield frame.render()


def beat() -> tuple[Path, Path]:
    """The film the sheet is about, two beats on nothing, and a small copy of it for where it is shown small."""
    whole, small = kept("beat.mov", "darter.py", shot, dial, beat), kept("beat_small.mov", "darter.py", shot, dial, beat)
    if not small.exists():
        frames = [*shot(WHOLE, FRAMES)]
        save(frames, whole, fps=FRAMES)
        save(frames, small, fps=FRAMES, width=320)
    return whole, small


def played(draw: Callable, frames: int, size: tuple[int, int] = (WIDE, HIGH), of: tuple[int, int] = (WIDE, HIGH)) -> Iterator[Image]:
    """The frames of what ``draw`` answers when it is told the time, a live value in beats."""
    @sketch(size=of, pixel_ratio=size[0] / of[0], fps=60)
    def film():
        time = use_time()
        return draw(computed(lambda: round(time() * 60) / FRAMES))

    for frame in Session(film).frames(frames):
        yield frame.render()


def tips() -> Path:
    """The four red marks alone, gilded and seen on black, as Marey gilded the tip of a wasp's wing: each as far as it went in a frame."""
    path = kept("tips.mov", "darter.py", played, tips)
    if not path.exists():
        def draw(beat):
            def lit(pen: Graphics):
                pen.no_fill()
                pen.stroke_linecap("round")
                for far in range(3, -1, -1):
                    line = [tuple(darter.seen(darter.tips(beat() + part / 8 / FRAMES)[far:far + 1], WIDE, HIGH)[0]) for part in range(9)]
                    near = 1.0 if far < 2 else 0.55
                    for wide, color in ((46, "#ff9a2e0a"), (30, "#ff9a2e14"), (18, "#ffa63c2e"), (9, "#ffc56a90"), (4.5, "#fff0c8")):
                        pen.stroke(color)
                        pen.stroke_width(wide * near)
                        pen.polygon(line, closed=False)
            return box(canvas(lit, width=WIDE, height=HIGH), width=WIDE, height=HIGH, background="#000000")
        save(played(draw, WHOLE, (960, 540)), path, fps=FRAMES)
    return path


def small(path: Path, width: int = 256) -> Path:
    """A smaller copy of a film, for where it is shown small: whatever shows a film takes the pixels it has and leaves out the rest."""
    copy = path.with_name(f"{path.stem}-{width}{path.suffix}")
    if not copy.exists():
        film = Video(path)
        frames, size = round(film.duration * film.fps), (width, round(width * film.height / film.width))
        save(played(lambda now: image(computed(lambda: film.frame(now())), width=film.width, height=film.height), frames, size, (film.width, film.height)), copy, fps=FRAMES)
    return copy


OVER_THE_POND = -90, -58, 0.98                  # where the film of the insect is laid on the picture of the pond, and how large


def pond(dusk: bool) -> Path:
    """The same two beats before a pond: the insect filmed again in the light there is, and once more in the water, soft and shaken."""
    path = kept("dusk.mp4" if dusk else "pond.mp4", "darter.py", "water.py", shot, played, dial, pond, repr(OVER_THE_POND))
    if path.exists():
        return path
    if dusk:
        lit = kept("beat_dusk.mov", "darter.py", shot)
        if not lit.exists():
            save(shot(WHOLE, FRAMES, (960, 540), dialled=False, panels=darter.DUSK_PANELS), lit, fps=FRAMES)
        lit = Video(lit)
    else:
        lit = Video(beat()[0])
    reed, ground = water.reed(water.DUSK if dusk else water.DAY), water.ground(dusk)
    (left, top, share), line = OVER_THE_POND, 486

    def draw(beat):
        whole = {"position": "absolute", "left": 0, "top": 0, "width": WIDE, "height": HIGH}

        def at():
            return beat()

        def under():
            pen = Graphics(WIDE, HIGH)
            pen.translate(0, 2 * line)
            pen.scale(1, -1)
            with pen.layer(clip=Outline.rect(150, 0, WIDE, HIGH)):
                pen.image(lit.frame(at()), left, top, WIDE * share, HIGH * share)
            shaken = turbulence(type="fractalNoise", base_frequency=(0.006, 0.06), num_octaves=2, evolution=at() / 2)
            return displacement_map(stack(pen).blurred(3.5), shaken, scale=30)

        def over(pen: Graphics):
            with pen.layer(clip=Outline.rect(110, 0, WIDE, HIGH)):
                pen.image(lit.frame(at()), left, top, WIDE * share, HIGH * share)

        return box(image(ground, **whole), image(computed(under), opacity=0.42, **whole), canvas(over, **whole), image(reed, **whole), dial(beat),
                   width=WIDE, height=HIGH, overflow="hidden")

    save(played(draw, WHOLE, (960, 540)), path, fps=FRAMES)
    return path


SPRAY_FRAMES = 48


def spray() -> Path:
    """Drops thrown up, as a tail that dips to lay its eggs throws them. A program for the graphics device draws them, and they come round."""
    path = kept("spray.mp4", "spray.wgsl", played, spray)
    if not path.exists():
        program = (HERE / "spray.wgsl").read_text(encoding="utf-8")
        whole = SPRAY_FRAMES / FRAMES

        def draw(beat):
            return box(width=WIDE, height=HIGH, background=computed(lambda: shader(
                program, aspect=WIDE / HIGH, time=beat(), length=whole, gravity=1.9, shutter=0.018, warm="#ffd79a", cold="#cfe4ff")))
        save(played(draw, SPRAY_FRAMES, (960, 540)), path, fps=FRAMES)
    return path


BLUE = "#1f49d6"


def on_blue() -> Path:
    """The film before a blue wall, which is lit evenly and gives nothing of its light to the insect."""
    path = kept("blue.mp4", "darter.py", shot, dial, beat, played, on_blue)
    if not path.exists():
        film = Video(beat()[0])
        save(played(lambda now: box(image(computed(lambda: film.frame(now())), width=WIDE, height=HIGH), width=WIDE, height=HIGH, background=BLUE), WHOLE, (960, 540)), path, fps=FRAMES)
    return path


def as_others_keep_it() -> tuple[Path, Path]:
    """The film on nothing, saved again as a GIF and as an .mp4. Each keeps what it can of how much there is of every pixel."""
    small = beat()[1]
    kinds = kept("beat.gif", "darter.py", shot, dial, beat, as_others_keep_it), kept("beat.mp4", "darter.py", shot, dial, beat, as_others_keep_it)
    for path in kinds:
        if not path.exists():
            film = Video(small)
            save(played(lambda now: image(computed(lambda: film.frame(now())), width=film.width, height=film.height), WHOLE, (film.width, film.height), (film.width, film.height)), path, fps=FRAMES)
    return kinds


def fine() -> Path:
    """Two beats at two hundred and forty frames to a beat, on black, for whatever asks for more moments than a film has."""
    path = kept("fine.mp4", "darter.py", shot, fine)
    if not path.exists():
        save(shot(2 * FINE, FINE, (640, 360), ground="#000000", dialled=False), path, fps=60)
    return path


def one_beat() -> Path:
    """The first beat alone, small and nearly square: twenty-four frames, which is what each of the stores has."""
    path = kept("one_beat.mov", "darter.py", shot, dial, one_beat)
    if not path.exists():
        save(shot(FRAMES, FRAMES, (320, 240)), path, fps=FRAMES)
    return path
