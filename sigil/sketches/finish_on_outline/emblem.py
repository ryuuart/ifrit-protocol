"""The head: one car's emblem, in chrome, enamel and resin, beside a ball that shows the room they all mirror."""

from functools import partial
from math import hypot

import numpy as np

from sigil import Graphics, Path, kit, shapes
from sigil.elements import Shadow, box, canvas, paint, radial_gradient, text

from finish_on_outline.coats import glazed, mirrored
from finish_on_outline.edges import lettered, pill, rows
from finish_on_outline.finishes import ENAMEL, INK, SKIN, STONE, gel
from finish_on_outline.room import ROOM, TOWARD_WINDOW, tilted_to

WORD = "SIGIL"
WIDTH, HEIGHT = 950, 404                       # the plate
FACE = {"font_family": "Avenir Next", "font_weight": 900, "letter_spacing": 8}
LETTERS = lettered(WORD, size=292, **FACE)
WIDE, HIGH = LETTERS.bounds()[2:]
CROWN, FOLD, BEVEL = (0.10, 0.42), 0.2, 14      # of the letters
GLASS = {"crown": (0.40, 0.50), "center": (0.5, 1.12), "rays": 76, "lean": 0.55, "width": 28}
PILL = 230, 66
RIM = 20                                        # how wide the chrome of the plate is
BALL = 86                                       # the radius of the ball


def plate(stands_in: float, radius: float):
    """The plate or what lies within its rim: a box whose corners are scooped out round one middle each."""
    return lambda width, height: shapes.inset(width, height, stands_in, corner_radius=radius, corner_shape="scoop")


def emblem(turn):
    """The badge, back to front. Every shadow falls away from the window."""
    whole = {"position": "absolute", "inset": 0}
    pill_wide, pill_high = PILL
    resin = gel(pill_high, turn=turn)
    return box(
        box(border_shape=plate(0, 64), paint=[
            paint.shadow(Shadow(3, 4, 4, color="#000000b8"), Shadow(16, 24, 36, color="#00000078")),
            mirrored(section="round", width=RIM + 3, lean=1.1, crown=(0.05, 0.3), turn=turn)], **whole),
        box(border_shape=plate(RIM, 64 - 12), paint=[
            glazed(ENAMEL, turn=turn, **GLASS),
            paint.shadow(Shadow(4, 7, 9, color="#000000a0", inset=True)),
            paint.stroke("#f2e6d8", 1.5, align="inside", shape=plate(RIM + 9, 64 - 12))], **whole),
        box(position="absolute", left=(WIDTH - WIDE) / 2, top=48, width=WIDE, height=HIGH, border_shape=LETTERS, paint=[
            paint.shadow(Shadow(2, 3, 3, color="#000000c0"), Shadow(8, 13, 15, color="#00000085")),
            mirrored(section="chisel", width=BEVEL, lean=0.9, crown=CROWN, fold=FOLD, turn=turn)]),
        box(text("No. 28", font_size=30, font_weight=800, letter_spacing="0.04em", color="#f4fbff"),
            position="absolute", left=(WIDTH - pill_wide) / 2, top=299, width=pill_wide, height=pill_high, align_items="center",
            justify_content="center", border_shape=pill, paint=[*resin[:3], paint.children, *resin[3:]]),
        position="relative", width=WIDTH, height=HEIGHT, flex_shrink=0)


# Where the window is seen, each worked out from how its coat leans.


def _nearest(places: np.ndarray, turn: float) -> tuple[float, float]:
    """Of places that lean each their own way, the one that shows the most of the window's middle."""
    x, y = places[np.linalg.norm(places[:, 2:] - tilted_to(TOWARD_WINDOW, turn), axis=1).argmin(), :2]
    return float(x), float(y)


def in_resin(turn: float) -> tuple[float, float]:
    """Along the pill by its crown, and down it by where its round is as steep as that; at the end of it, clear of the print."""
    across, down = tilted_to(ROOM["Window 3"].direction, turn)
    left = abs(down) / hypot(SKIN["lean"], down)
    return WIDTH / 2 + PILL[0] / 2 * across / 0.62 - 17, 299 + PILL[1] / 2 * (1 - left)


def _scattered(left: float, top: float, right: float, bottom: float) -> tuple[np.ndarray, np.ndarray]:
    """Places over a part of the word, and how far within its letters each is, less than 0 between them."""
    lines = np.array(rows(LETTERS)[0])
    across, down = np.meshgrid(np.linspace(left, right, 90), np.linspace(top, bottom, 70))
    places = np.stack([across.ravel(), down.ravel()], 1)
    start, along = lines[:, :2], lines[:, 2:] - lines[:, :2]
    share = np.clip(((places[:, None] - start) * along).sum(2) / (along ** 2).sum(1), 0, 1)
    away = np.linalg.norm(places[:, None] - start - share[..., None] * along, axis=2).min(1)
    return places, np.where([LETTERS.contains(*place) for place in places.tolist()], away, -away)


def _face() -> np.ndarray:
    """Places on the flat of the first letter, and how the sheet leans at each."""
    places, within = _scattered(0, 0, 0.24 * WIDE, HIGH)
    places = places[within > BEVEL + 3]
    x, y = (places / (WIDE, HIGH) * 2 - 1).T
    leans = np.stack([CROWN[0] * x + 0.6 * FOLD * np.sin(3.1 * y + 5.3 * x), CROWN[1] * y + FOLD * np.sin(7.6 * x + 0.9 * y)], 1)
    return np.hstack([places + ((WIDTH - WIDE) / 2, 48), leans])


def _ground() -> np.ndarray:
    """Places on the enamel between the first two letters, where neither hides it, and how the glass leans at each."""
    left, top = (WIDTH - WIDE) / 2, 48
    places, within = _scattered(0.18 * WIDE, RIM + 26 - top, 0.27 * WIDE, 0.6 * HIGH)
    places = places[within < -10] + (left, top)
    at = (places - RIM) / (WIDTH - 2 * RIM, HEIGHT - 2 * RIM) * 2 - 1
    return np.hstack([places, at * GLASS["crown"]])


in_chrome, in_enamel = (partial(_nearest, places) for places in (_face(), _ground()))

SEEN_IN = [("chrome", "all of it", in_chrome), ("enamel", "4 parts in 100", in_enamel), ("resin", f"{SKIN['clear'] * 100:.0f} in 100", in_resin)]
NAMED = {"Window": TOWARD_WINDOW, **{name: panel.direction for name, panel in ROOM.items() if not name.startswith("Window")}}
LABELS = {"Window": (-1, -0.86), "Bank": (0.9, -1.02), "Strip": (1.14, -0.55), "Lamp": (1.14, 0.22)}


def marks(turn, corner, middle):
    """The number of each image of the window, and the names of the panels round the ball."""
    def draw(pen: Graphics):
        now = turn()
        pen.text_style(font_family=kit.SANS, font_size=11)
        for count, (_, _, place) in enumerate(SEEN_IN, 1):
            x, y = (a + b for a, b in zip(corner, place(now)))
            pen.no_stroke()
            pen.fill(INK)
            pen.circle(x, y, 9)
            pen.fill("white")
            pen.text_align("center", "middle")
            pen.text(str(count), x, y)
        for name, direction in NAMED.items():
            across, down = tilted_to(direction, now)
            size = hypot(across, down, 1)
            x, y = middle[0] + BALL * across / size, middle[1] + BALL * down / size
            aside, over = LABELS[name]
            end = middle[0] + BALL * aside, middle[1] + BALL * over
            pen.stroke(INK)
            pen.stroke_width(0.8)
            pen.line(x, y, *end)
            pen.no_stroke()
            pen.fill(INK)
            pen.circle(x, y, 1.8)
            pen.text_align("left" if aside > 0 else "right", "middle")
            pen.text(name, end[0] + (4 if aside > 0 else -4), end[1])
    return canvas(draw, position="absolute", inset=0)


def stage(turn):
    """The emblem on a card in the light of the window, and the ball at its side."""
    left, top, beside = 40, 74, 1142
    ball = Path.circle(BALL, BALL, BALL)
    return box(
        box(emblem(turn), position="absolute", left=left, top=top),
        box(position="absolute", left=beside - BALL, top=top + 42, width=2 * BALL, height=2 * BALL, border_shape=ball, paint=[
            paint.shadow(Shadow(3, 5, 5, color="#00000090"), Shadow(14, 22, 26, color="#00000070")),
            mirrored(section="round", width=BALL, lean=1, crown=(0, 0), turn=turn)]),
        marks(turn, (left, top), (beside, top + 42 + BALL)),
        box(text("The room, in a ball of steel", classes="label"),
            text("A ball shows all of a room at once. Every shine on this sheet is a piece of this picture, "
                 "turned by how the surface leans there.", classes="caption"),
            kit.table([(kit.tag(count, f"in {name}"), share) for count, (name, share, _) in enumerate(SEEN_IN, 1)],
                      heads=("The window", "of its light")),
            position="absolute", left=beside - 98, top=top + 246, width=204, gap=7, classes="on_stone"),
        position="relative", height=552, flex_shrink=0, overflow="hidden", background=[
            radial_gradient("#a9a49b", ("#8d8880", 0.55), "#6f6a63", at="26% 18%", size="farthest-corner"), STONE])
