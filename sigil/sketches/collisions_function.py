"""Pieces of any shape that react as they touch, in a sketch that measures them and keeps no sizes of its own.

Seven pieces drift and turn in a field. Which of them touch is asked of the
pieces themselves, `one.intersects(other)`, by the outlines they are seen
with: a corner that only looks close is no touch, and what passes through the
hole of the ring meets nothing. While two touch they are red, what they have
in common is drawn over them in black, and each counts the meeting. What
stands under the two hairlines is asked of the field, front first, and is
ringed. The hairlines are the pointer's place while that is on the frame, and
go their own way until then.

The sketch says how fast a piece goes and nothing else of it: where it is,
how large and how it lies is read of the piece, after it was moved, in the
same function.

EDIT THESE FIRST
  pieces, in collisions() — each with its name, how fast it goes across, down and round, and its look.
  STYLESHEET — what each condition looks like.
"""

from dataclasses import dataclass, field
from itertools import chain, combinations
from math import cos, sin

from sigil import Frame, Graphics, Path, paths, shapes, sketch, use_frame
from sigil.elements import Element, box, canvas, row, rule, text
from sigil.signals import Signal, computed, signal

INK, RED, GROUND, HAIR = "#111111", "#e4002b", "#f5f5f2", "#c9c9c4"

RING = paths.subtract(shapes.circle(radius=100), shapes.circle(radius=68))
WEDGE = Path.polygon([(0, 0), (100, 100), (0, 100)])

STYLESHEET = [
    rule(":root", background=GROUND, color=INK, font_family="Helvetica Neue", font_size=12, line_height=1.35),
    rule(".side", position="absolute", left=32, top=30, width=172),
    rule(".title", font_size=24, font_weight=700, letter_spacing=-0.4, margin_bottom=16),
    rule(".line", justify_content="space-between", padding=(5, 0), border_top=(1, "solid", HAIR)),
    rule(".met", color=RED),
    rule(".under", font_weight=700),
    rule(".point", margin_top=18),
    rule(".field", position="absolute", left=236, top=0, right=0, bottom=0, border_left=(1, "solid", INK), overflow="hidden"),
    rule(".piece", position="absolute", background=INK),
    rule(".touching", background=RED),
    rule(".pointed", outline=(1.5, "solid", INK), outline_offset=5),
    rule(".hair", position="absolute", background=INK),
]


@dataclass(eq=False)
class Piece:
    """A piece that drifts: how fast it goes across and down, in units a second, and round, in radians; and how it fares."""

    name: str
    across: float
    down: float
    turning: float
    met: Signal[int] = field(default_factory=lambda: signal(0))
    touching: Signal[bool] = field(default_factory=lambda: signal(False))
    pointed: Signal[bool] = field(default_factory=lambda: signal(False))
    face: Element = field(init=False)

    def stand(self, **look) -> "Piece":
        """Makes what shows it, which is asked for all else."""
        self.face = box(classes=["piece", {"touching": self.touching, "pointed": self.pointed}], **look)
        return self

    def drift(self, room: Element, seconds: float):
        """Moves it on, and turns it back from the sides of the room it was seen to pass."""
        self.face.translate_x += self.across * seconds
        self.face.translate_y += self.down * seconds
        self.face.rotate += self.turning * seconds
        left, top, width, height = self.face.shape.bounds()
        x, y, wide, high = room.shape.bounds()
        self.across = abs(self.across) if left < x else -abs(self.across) if left + width > x + wide else self.across
        self.down = abs(self.down) if top < y else -abs(self.down) if top + height > y + high else self.down


@sketch(size=(960, 540), capture_at=2.0)
def collisions():
    pieces = [
        Piece("Ring", 26, 14, 0).stand(left=60, top=48, width=216, height=216, border_shape=RING),
        Piece("Bar", -30, 24, 0.16).stand(left=390, top=80, width=270, height=26, rotate=-0.55),
        Piece("Square", 34, -40, -0.3).stand(left=330, top=390, width=104, height=104, rotate=0.3),
        Piece("Pill", -44, 18, 0).stand(left=560, top=390, width=148, height=52, border_radius=26),
        Piece("Wedge", -20, 26, 0.22).stand(left=540, top=200, width=124, height=124, border_shape=WEDGE),
        Piece("Disc", 14, 12, 0).stand(left=122, top=120, width=64, height=64, border_radius=32),
        Piece("Leaf", 38, -14, 0.4).stand(left=40, top=390, width=92, height=92, border_radius=(0, 92, 0, 92)),
    ]
    together, shared = [], signal([])
    point, under = signal((0.0, 0.0)), signal("nothing")

    def common(pen: Graphics):
        pen.no_stroke()
        pen.fill(INK)
        for part in shared():
            pen.path(part)

    def line(piece: Piece) -> Element:
        return row(text(piece.name), text(piece.met),
                   classes=["line", {"met": piece.touching, "under": piece.pointed}])

    room = box((piece.face for piece in pieces), classes="field")

    @use_frame(time_step=1 / 120)
    def drift(frame: Frame):
        nonlocal together
        for piece in pieces:
            piece.drift(room, frame.delta)
        now = [pair for pair in combinations(pieces, 2) if pair[0].face.intersects(pair[1].face)]
        for piece in chain.from_iterable(pair for pair in now if pair not in together):
            piece.met.set(piece.met() + 1)
        together = now

    @use_frame
    def look(frame: Frame):
        touching = set(chain.from_iterable(together))
        shared.set([paths.intersect(one.face.shape, other.face.shape) for one, other in together])
        x, y, inside, _ = frame.pointer
        if not inside:
            x, y = 598 + 260 * cos(0.5 * frame.time), 270 + 170 * sin(0.7 * frame.time)
        point.set((x, y))
        front = room.elements_from_point(x, y)[:1]
        for piece in pieces:
            piece.touching.set(piece in touching)
            piece.pointed.set(piece.face in front)
        under.set(next((piece.name for piece in pieces if piece.face in front), "nothing"))

    return box(
        room,
        canvas(common, position="absolute", inset=0),
        box(classes="hair", left=236, right=0, height=1, top=computed(lambda: point()[1])),
        box(classes="hair", top=0, bottom=0, width=1, left=computed(lambda: point()[0])),
        box(text("Collisions", classes="title"), map(line, pieces),
            text(computed(lambda: f"{point()[0]:.0f}, {point()[1]:.0f}"), classes="point"),
            text("over ", under), classes="side"),
        stylesheet=STYLESHEET,
    )
