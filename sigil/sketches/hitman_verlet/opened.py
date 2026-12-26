"""One step of the solver drawn stage by stage, and every step there was as a line of how wrong it left the sticks."""

import numpy as np

from sigil import Path, color

from . import raster
from .debug import BLUE, BONE, INK, RAMP, RED, STEEL, tints
from .run import BOMB, DRAG, HIT, LET_GO, LOOP, STEP, STICKS
from .solver import DRAG as VERLET_DRAG

#: What the first three stages are. Those after them are the rounds.
SAYS = {"x*": "where he was", "x": "where he is", "x'": f"x + {VERLET_DRAG}(x-x*) + a"}
ENDS = np.array(STICKS)
ASKEW = np.array([(1, 0), (0, 1), (0.42, -0.34)])            # along x, along y and towards the eye, as a carpenter draws a box
BAR = Path.rect(0, 0, 1, 1)
MOST = 0.05                                                  # the error that a bar stands for at its full height


def opened(run, width, height):
    cell = width / 7

    def draw(pen):
        pen.no_stroke()
        pen.fill(INK)
        pen.rect(0, 0, width, height)
        head(pen)
        if run.opened:
            since = (run.steps - run.opened_at) * STEP
            # All seven stand in one frame: what differs between them is where he is, and not how he is looked at.
            whole = np.array([stage.places for stage in run.opened]) @ ASKEW
            low, high = whole.min((0, 1)) - 14, whole.max((0, 1)) + 14
            scale = min((cell - 22) / (high[0] - low[0]), 158 / (high[1] - low[1]), 0.85)
            for index, stage in enumerate(run.opened):
                shown = min(max((since - 0.03 * index) / 0.06, 0.0), 1.0)
                if shown > 0:
                    figure(pen, index, stage, (low, high, scale), shown)
        chart(pen)

    def head(pen):
        raster.write(pen, f"step {run.opened_at} opened" if run.opened else "no step opened", 18, 14, BONE)
        x = width - 18 - 5 * 74
        raster.write(pen, "e = ||x2-x1|-r| / r", x - 14, 18, STEEL, 1, align=1)
        for index, (error, tint) in enumerate(RAMP):
            pen.no_stroke()
            pen.fill(tint)
            pen.rect(x + 74 * index, 14, 71, 8)
            raster.write(pen, f"{'>' if index == 4 else ''}{100 * error:.1f}%", x + 74 * index, 26, STEEL, 1)

    def figure(pen, index, stage, frame, shown):
        low, high, scale = frame
        left, top, foot = cell * index, 46, 208
        middle = np.array([left + cell / 2, (top + foot + scale * (high[1] - low[1])) / 2])

        def put(places):
            return middle + (np.array(places) @ ASKEW - ((low[0] + high[0]) / 2, low[1])) * (scale, -scale)

        places = put(stage.places)
        pen.stroke(color.with_alpha(BLUE, 0.16))
        pen.stroke_width(1)
        if index:
            pen.line(left, top, left, 300)
        pen.stroke_linecap("round")
        if index:                                            # what the stage before had, for this one to be seen against
            pen.stroke(color.with_alpha(STEEL, 0.55 * shown))
            pen.stroke_width(1)
            pen.lines(put(run.opened[index - 1].places)[ENDS].reshape(-1, 4))
        errors = stage.errors
        tint = tints(errors) if errors else np.tile(color.rgba(STEEL)[:3], (len(ENDS), 1))
        paint = np.column_stack([tint, np.full(len(ENDS), shown)])
        pen.stroke_width(2.4)
        pen.lines(places[ENDS].reshape(-1, 4), stroke=paint)
        pen.no_stroke()
        pen.fill(color.with_alpha(BONE, shown))
        pen.instances(Path.circle(0, 0, 2.1), places)

        named, does = (stage.name, SAYS[stage.name]) if stage.name in SAYS else (f"round {stage.name}", "world, sticks, knees")
        raster.write(pen, named, left + 12, foot + 10, BONE)
        raster.write(pen, does, left + 12, foot + 30, STEEL, 1)
        if errors:                                           # a bar for each of the 24
            pen.no_stroke()
            step = (cell - 26) / len(errors)
            tall = np.maximum(np.minimum(errors, MOST) / MOST * 34, 1)
            corners = np.column_stack([left + 12 + step * np.arange(len(errors)), 292 - tall])
            pen.instances(BAR, corners, scale=np.column_stack([np.full(len(errors), step - 1.2), tall]), fill=paint)
            raster.write(pen, f"max e {100 * max(errors):.2f}%", left + 12, 298, tuple(tints([max(errors)])[0]), 1)

    def chart(pen):
        """Every step of the eleven seconds, as high as the worst of its sticks is out. What was said of the last time round stays, dim."""
        left, right, foot, tall = 18, width - 18, height - 16, 44

        def at(time):
            return left + (right - left) * time / LOOP

        steps = np.array(run.history)
        known = np.flatnonzero(steps[:, 0] >= 0)
        pen.no_stroke()
        if len(known):
            high = np.maximum(np.minimum(steps[known, 0], MOST) / MOST * tall, 0.8)
            fresh = np.where(steps[known, 1] == steps[:, 1].max(), 1.0, 0.35)
            size = np.column_stack([np.full(len(known), 1.3), high])
            paint = np.column_stack([tints(steps[known, 0]), fresh])
            pen.instances(BAR, np.column_stack([at(known * STEP), foot - high]), scale=size, fill=paint)
        pen.fill(color.with_alpha(STEEL, 0.5))
        pen.rect(left, foot, right - left, 1)
        for time, name in ((HIT, "hit"), (BOMB, "bomb"), (DRAG, "drag"), (LET_GO, "drop")):
            pen.fill(color.with_alpha(RED, 0.8))
            pen.rect(at(time), foot - tall - 4, 1, tall + 8)
            raster.write(pen, name, at(time) + 5, foot - tall - 4, RED, 1)
        for second in range(round(LOOP)):
            pen.fill(STEEL)
            pen.rect(at(second), foot, 1, 5)
            raster.write(pen, f"{second}s", at(second) + 3, foot + 4, STEEL, 1)
        pen.fill(BONE)
        pen.rect(at(run.time), foot - tall - 4, 1, tall + 10)
    return draw
