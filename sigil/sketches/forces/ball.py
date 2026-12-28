"""A bounce, which is two lines after a step, and a box of balls that shows it as a camera does with a lamp that flashes."""

import numpy as np

from sigil import Frame, Graphics, kit, physics, use_frame
from sigil.elements import Element, text
from sigil.events import PointerEvent
from sigil.signals import signal

from .air import GRAVITY
from .pen import ASH, BALL, CELL, FAINT, INK, RED, arrow, filled, stroked, well, words

KEEPS = 0.8                                     # the share of its speed a ball has left after it has met the floor or a wall
FLASH = 6                                       # the steps of a 120th of a second from one flash to the next
WIDE, HIGH, RADIUS = 896, 330, 8.0
FLOOR, FIRST = HIGH - 18.0, 30.0                # how far down the floor is, and where the first ball is let go
AGAIN, LIVES = 11.0, 9.5                        # the seconds after which it begins anew, and those a ball is there


def turned_back(body: physics.Points, right: float, floor: float, keeps: float, left: float = 0.0) -> None:
    """Whatever is past a side and still going goes back with a share of its speed, and so does the way it had gone too far."""
    places, speeds = body.positions, body.velocities
    for axis, side, way in ((0, left, -1), (0, right, 1), (1, floor, 1)):
        past = (way * (places[:, axis] - side) > 0) & (way * speeds[:, axis] > 0) & ~body.pinned
        places[past, axis] = side - keeps * (places[past, axis] - side)
        speeds[past, axis] *= -keeps


def tops(step: float = 1 / 120, count: int = 5) -> list[float]:
    """How high a ball comes after each time it meets the floor, as shares of where it was let go."""
    ball, rising, found = physics.Points([(0, FIRST)], time_step=step), False, []
    while len(found) < count:
        ball.step(ball.time_step, physics.gravity(GRAVITY))
        turned_back(ball, np.inf, FLOOR - RADIUS, KEEPS)
        if rising and ball.velocities[0, 1] >= 0:
            found.append((FLOOR - RADIUS - ball.positions[0, 1]) / (FLOOR - RADIUS - FIRST))
        rising = ball.velocities[0, 1] < 0
    return found


def box_of_balls() -> Element:
    """Balls that are thrown, one by nobody and more by a pull of the pointer, with where each was at every flash."""
    balls, seen, drawn = physics.Points(), [], signal(0)
    balls.add((), whose=(), number=())
    counted, pulled = [0, 0], signal(None)

    def throw(x: float, y: float, across: float, down: float, whose: int) -> None:
        counted[0] += 1
        balls.add((x, y), (across, down), lifetime=LIVES, whose=whose, number=counted[0])

    @use_frame(time_step=1 / 120)
    def step(frame: Frame) -> None:
        # One step of the points to one call, so that what is done after it is done once a step at any frame rate.
        before, now = (frame.time - frame.delta) % AGAIN, frame.time % AGAIN
        for begins, thrown in ((0.1, (RADIUS, FIRST, 104, 0, 0)), (4.6, (WIDE - 40, 150, -300, -230, 1))):
            if before < begins <= now:
                throw(*thrown)
        balls.step(frame.delta, physics.gravity(GRAVITY))
        turned_back(balls, WIDE - RADIUS, FLOOR - RADIUS, KEEPS, left=RADIUS)
        counted[1] += 1
        if counted[1] % FLASH == 0:
            seen.append((frame.time, balls.positions.copy(), balls.values["whose"].copy(), balls.values["number"].copy()))
            while seen[0][0] < frame.time - LIVES:
                seen.pop(0)
        drawn.set(drawn.peek() + 1)

    def paint(pen: Graphics) -> None:
        drawn()
        drop = FLOOR - RADIUS - FIRST
        for bounce in range(5):
            high = FLOOR - RADIUS - drop * KEEPS ** (2 * bounce)
            stroked(pen, FAINT, 1)
            pen.line(0, high, WIDE, high)
            words(pen, f"{KEEPS ** (2 * bounce):.0%}", WIDE - 6, high - 4, 11, ASH, 500, "right")
        filled(pen, INK)
        pen.rect(0, FLOOR, WIDE, 2)
        alive = set(balls.values["number"].tolist())
        inks = {0: INK, 1: "#8f897b", 2: RED}
        for whose, ink in ((1, inks[1]), (0, inks[0]), (2, inks[2])):
            places = [at[(who == whose) & np.isin(number, list(alive))] for _, at, who, number in seen]
            places = np.concatenate(places) if places else np.empty((0, 2))
            pen.fill(CELL)
            pen.stroke(ink)
            pen.stroke_width(1.2)
            pen.instances(BALL, places, scale=RADIUS - 0.6, stroke_scaling=False)
            filled(pen, ink)
            pen.instances(BALL, balls.positions[balls.values["whose"] == whose], scale=RADIUS)
        if (pull := pulled()) is not None:
            (x, y), (across, down) = pull
            stroked(pen, RED, 1.6)
            pen.circle(x, y, RADIUS)
            arrow(pen, (x, y), (x - across, y - down), RED, 1.6, 9)
        words(pen, "Pull and let go: one more.", 10, FLOOR + 14, 10.5, ASH)

    def down(event: PointerEvent) -> None:
        event.set_pointer_capture()
        pulled.set((field.to_local(event.x, event.y),) * 2)

    def move(event: PointerEvent) -> None:
        if pulled() is not None:
            pulled.set((pulled()[0], field.to_local(event.x, event.y)))

    def up(event: PointerEvent) -> None:
        if pulled() is not None:
            (x, y), (across, down) = pulled()
            throw(float(np.clip(x, RADIUS, WIDE - RADIUS)), min(y, FLOOR - RADIUS), 5 * (x - across), 5 * (y - down), 2)
            pulled.set(None)

    field = well(paint, WIDE, HIGH,
                 on_pointer_down=down, on_pointer_move=move, on_pointer_up=up)
    return field


def bounce() -> Element:
    came = tops()
    return kit.columns(
        kit.figure(box_of_balls(), label="A ball that keeps four fifths",
                   caption="It is seen twenty times a second, so the room between two rounds is its speed. The lines are at 0.8 squared of each other, and the tops come to them."),
        kit.figure(kit.listing("body.step(delta, gravity())", "", "past = (y > floor) & (down > 0)", "y[past] -= 1.8 * (y[past] - floor)", "down[past] *= -0.8",
                               marked=("past", "-0.8"), font_size=12.5),
                   kit.table([(f"top {place + 1}", f"{KEEPS ** (2 * place + 2):.3f}", f"{found:.3f}") for place, found in enumerate(came)],
                             heads=("of the first drop", "to be", "is")),
                   text("There is no word for a bounce. A constraint says where a point may be, and the speed is then worked out from where it was put, so a floor that is one can only stop. "
                        "These lines stand after the step, and are called once for every step of a 120th of a second.", classes="caption")),
        spans=(8, 4))
