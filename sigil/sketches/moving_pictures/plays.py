"""How one file is played: at a rate, round and round, backward, standing, by hand, and by a curve; and beneath each where in the film it is."""

from functools import partial
from math import cos, sin, tau

from sigil import Graphics, kit
from sigil.elements import Element, text
from sigil.signals import computed, signal
from sigil.video import Video

from . import films
from .films import FRAMES
from .look import ASH, HAIR, INK, RED, pen, shown

LONG = 2                                        # seconds, the film
SHOWN = 6                                       # seconds of the sketch that a line goes over: the six that hold the present
SLOW, ROUND = 0.9, 3                            # how far the rate of the last one goes below and over 1.1, and how long before it comes back


def ramp(time: float) -> float:
    """The place in the film for a rate that goes up and down: what the rate comes to when it is added up over the time."""
    return 1.1 * time + SLOW * ROUND / tau * sin(tau * time / ROUND)


def said(code: str) -> Element:
    """What was written for one of them, two lines high whether it has one or two."""
    return text(code, classes="code", white_space="pre", height=30)


def players(time) -> Element:
    path = films.beat()[1]
    held = signal(0.42)                         # a share of the film, by hand

    wells = [
        ("As it is", "loop=True", Video(path, loop=True), lambda t: t % LONG, "One second of film in one of the sketch."),
        ("A quarter as fast", "playback_rate=0.25", Video(path, playback_rate=0.25), lambda t: min(t / 4, LONG), None),
        ("Twice as fast", "playback_rate=2\nloop=True", Video(path, loop=True, playback_rate=2), lambda t: 2 * t % LONG, "Forty-eight a second. A screen of 60 has them all."),
        ("Backward", "playback_rate=-1\nloop=True", Video(path, loop=True, playback_rate=-1), lambda t: -t % LONG, "It comes round at its beginning to its end."),
        ("From a place in it", "current_time=0.8", Video(path, current_time=0.8), lambda t: min(0.8 + t, LONG), None),
        ("Standing", "paused=True\ncurrent_time=0.4", Video(path, paused=True, current_time=0.4), lambda t: 0.4, "Until play() is called. Press it."),
    ]

    def line(place, graphics: Graphics, film: Video | None = None):
        across, up = lambda t: t / SHOWN * graphics.width, lambda at: graphics.height - 4 - (graphics.height - 8) * at / LONG
        graphics.no_stroke()
        graphics.fill(HAIR)
        for at in (0, 1, 2):
            graphics.rect(0, round(up(at)), graphics.width, 1)
        graphics.no_fill()
        graphics.stroke(INK)
        graphics.stroke_width(1.3)
        begun, run = time() // SHOWN * SHOWN, []
        for step in range(301):
            t = SHOWN * step / 300
            now = place(begun + t)
            if run and abs(now - run[-1][2]) > LONG / 2:
                graphics.polygon([(x, y) for x, y, _ in run], closed=False)
                run = []
            run.append((across(t), up(now), now))
        graphics.polygon([(x, y) for x, y, _ in run], closed=False)
        graphics.no_stroke()
        graphics.fill(RED)
        graphics.circle(across(time() - begun), up(film.current_time if film else place(time())), 3)

    figures = []
    for name, code, film, place, caption in wells:
        picture, pressed = shown(film, 142, 107), None
        if film.paused:
            pressed = film                      # Its place is not known from the time once it is pressed, so it is asked.
            picture.on_click = lambda event, film=film: film.play() if film.paused else film.pause()
        if caption is None:
            # Asked of the time as well, for a film says nothing when it comes to its end.
            caption = computed(lambda film=film: "It has ended, and its last frame stands." if time() and film.ended
                               else "Six frames a second. Each stands for 167 ms." if film.playback_rate < 1 else "It begins there, and runs to its end.")
        figures.append(kit.figure(picture, pen(partial(line, place, film=pressed), 142, 52), said(code), label=name, caption=caption))

    whole = Video(path)

    def by_hand(graphics: Graphics):
        graphics.no_stroke()
        graphics.fill(HAIR)
        graphics.rect(0, 25, graphics.width, 2)
        graphics.fill(ASH)
        for frame in range(0, 2 * FRAMES + 1, 6):
            graphics.rect(round((graphics.width - 1) * frame / 2 / FRAMES), 30, 1, 5 if frame % 24 else 10)
        graphics.fill(RED)
        graphics.rect(min(graphics.width - 7, max(0, held() * graphics.width - 3.5)), 14, 7, 24)

    track = pen(by_hand, 142, 52)

    def pull(event) -> None:
        if event.type == "pointer_down":
            # Kept, so that a hand that slips off the line still pulls.
            event.set_pointer_capture()
        if event.pressed:
            held.set(min(max(track.to_local(event.x, event.y)[0] / 142, 0), 1))

    track.on_pointer_down = track.on_pointer_move = pull
    figures.append(kit.figure(shown(computed(lambda: whole.frame(held() * (LONG - 1e-3))), 142, 107), track, said("film.frame(\n  place())"), label="By hand",
                              caption=computed(lambda: f"Pull the red bar. It is at frame {int(held() * (LONG - 1e-3) * FRAMES + 1e-6)}.")))
    looped = Video(path, loop=True)
    figures.append(kit.figure(shown(computed(lambda: looped.frame(ramp(time()))), 142, 107), pen(partial(line, lambda t: ramp(t) % LONG), 142, 52), said("film.frame(\n  ramp(time()))"), label="By a curve",
                              caption=computed(lambda: f"The place is the rate added up. Its rate now is {1.1 + SLOW * cos(tau * time() / ROUND):.2f}.")))
    return kit.comparison(*figures)
