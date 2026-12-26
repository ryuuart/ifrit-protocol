"""When each part is made, and the room that all of it is seen in."""

from sigil import Gradient, Graphics

PERIOD = 22.0
# The seconds each part begins and ends at. All that stood is taken away first.
WHEN = {"away": (1.6, 2.8), "leaf": (4.4, 7.8), "stone": (8.2, 12.2), "punch": (12.8, 17.0),
        "line": (2.8, 4.6), "tube": (4.0, 6.4), "band": (5.8, 8.4), "sparks": (7.8, 10.6)}


def share(time: float, part: str) -> float:
    """How far a part of the making has come, from 0 to 1."""
    begins, ends = WHEN[part]
    return min(max((time % PERIOD - begins) / (ends - begins), 0.0), 1.0)


def stands(time: float) -> bool:
    """Whether what was made the last time round is still there, or some of it."""
    return share(time, "away") < 1


def counted(time: float, part: str, count: int) -> int:
    """How many of the ``count`` pieces of a part there are."""
    return count if stands(time) else round(share(time, part) * count)


def stretch(time: float, part: str) -> tuple[float, float]:
    """The part of the loop that is there: what stood goes from its start on, and what is made comes from the start."""
    return (share(time, "away"), 1.0) if stands(time) else (0.0, share(time, part))


def room() -> Graphics:
    """What the metals mirror: a grey room with a dark floor, a wide window before the board and a narrow one at the side."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#77756f", 0), ("#c4c1b8", 0.3), ("#6a6862", 0.5), ("#25241f", 0.52),
                                            ("#3a372f", 1)]))
    pen.rect(0, 0, 1024, 512)
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#fffdf600", 0.1), ("#fffdf660", 0.42), ("#fffdf630", 0.56), ("#fffdf600", 0.7)]))
    with pen.layer(blur=24):                # the wall behind the viewer, which is lit
        pen.rect(-60, 0, 230, 512)
        pen.rect(860, 0, 230, 512)
    pen.fill("white")
    with pen.layer(blur=3):
        for x, y, wide, high in ((60, 60, 190, 120), (420, 90, 150, 100), (770, 50, 50, 210)):
            pen.rect(x, y, wide, high)
    return pen
