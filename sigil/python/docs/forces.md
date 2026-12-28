# Points under forces: `sigil.physics`

Particles, a flock, a rope and a cloth are one thing, `Points`: arrays of
positions and velocities that a sketch makes in `setup` and moves on in
`update`. It needs NumPy, and is imported by `from sigil import physics`.

```python
import math

import numpy as np

from sigil import physics

birds = physics.Points()
birds.emit(physics.Emitter(position=((0, 640), (0, 360)), speed=120, lifetime=math.inf), 200)
sparks = physics.Points()
mouth = physics.Emitter(position=(320, 340), rate=300, angle=(-1.8, -1.3), speed=(300, 420),
                        lifetime=(1, 2),
                        values={"size": (2, 5)})
cloth = physics.cloth(100, 40, 240, 160, columns=25, rows=17, pins=(0, 12, 24))

for _ in range(60):                                        # what `update` does, once a step of the sketch's clock
    birds.step(1 / 60, physics.flock(cohesion=1.2), physics.attract(320, 180, radius=200))
    birds.positions %= (640, 360)                          # out at one side and in at the other
    sparks.step(1 / 60, physics.gravity(620), physics.drag(0.3), emitters=[mouth],
                constraints=[lambda positions: np.minimum(positions, (math.inf, 350))])
    cloth.step(1 / 60, physics.gravity(), physics.drag(1), physics.wind(150))

threads = cloth.positions[cloth.links]                     # both ends of every link: links × 2 × (x, y)
```

`step` is given the seconds that passed and takes whole steps of the
points' own `time_step`, a 120th of a second until given; what is left over
waits for the next call. So the motion is the same at any frame rate, and
the same again for the same seeds.

What acts is said in the call, so a force that follows the pointer is
written with the pointer in it. A force is a function of positions and
velocities, arrays of rows `(x, y)`, that answers an acceleration for each
point or one for all, and yours stands beside the stock ones:

- `gravity(y, x=)`, `drag(amount)`
- `attract(x, y, strength, radius=)`, which pushes away when negative
- `wind(strength, frequency=, seed=)`, a field of `motion.noise` that
  swirls without gathering the points. It stands still; read at positions
  that move, it drifts
- `flock(separation=, alignment=, cohesion=)`: each point steers away from
  those within `separation_radius`, along with those within `radius` and
  towards their middle, at `max_speed` and turning by `max_force` at most

`neighbors(positions, radius)` answers every pair nearer than a radius,
for a force of your own between points.

An `Emitter` says how points are born, and each of its numbers may be a
range `(low, high)` that chance draws between: `position`, `angle`, `speed`,
`lifetime` and the named `values` a point carries. Given to `step` it bears
`rate` a second, and `points.emit(emitter, count)` bears a number at once;
`points.add(positions, velocities, lifetime=, **values)` adds points placed by
hand. A point is retired at the end of its lifetime, and `points.keep(which)`
removes by any other rule. `points.progress` is how much of its lifetime each
has lived, `points.values["size"]` what it carries.

`points.connect(first, second, length)` keeps points a length apart, or
within a range of lengths, and `points.disconnect(which)` cuts links. A
point that is `pinned` stays where the sketch puts it:
`points.pinned[0] = True`, then `points.positions[0] = pointer.x,
pointer.y`. `rope(x0, y0, x1, y1, count)` and `cloth` are points linked
so. `iterations=` makes links stiffer. A constraint is a function of positions that answers where
they may be, such as above a floor.

To draw many points give `graphics.instances` their arrays:
`graphics.instances(mark, points.positions, scale=points.values["size"])`.
`graphics.lines` draws the lines between them. `sketches/forces.py` draws
birds, drops and threads so.

## Known limits

- `sigil.physics` reads whatever it is given two numbers at a time. Two rows of three,
  `Points([[1, 2, 3], [4, 5, 6]])`, are three points, and `neighbors` of fifty places in space
  answers pairs that name places past the fiftieth. Rows that are not `(x, y)` were meant to
  be refused. A test should assert that both raise and name the width they were given. Until
  then hand over `places[:, :2]`.
- What is tied is slowed by the step, though no `drag` is given: a speed is worked out anew from where a link leaves a point.
  A `rope` of two points let swing keeps two thirds of its swing after twelve seconds in steps of 1/120, and
  a fifth in steps of 1/30, so a rope or a cloth is heavier in the hand at another `time_step`. It was meant to swing on until a
  `drag` slows it. A test should assert that it comes as high after twelve seconds as at first, at either step, within a tenth.
  Until then choose the `time_step` before the `drag`, and keep it.
- A force of your own that goes by the velocity and turns it gives speed to what it turns, since each step takes the velocity it
  began with for all of itself. A point that sets out at 1 under `lambda positions, velocities: numpy.stack([-velocities[:, 1],
  velocities[:, 0]], 1)` goes at 1.3 after ten times round in steps of 1/120, and at 1.7 in steps of 1/60, and its circle opens. It was
  meant to go round at one speed. A test should assert that it goes at 1 within a hundredth after ten rounds. Until then
  take a smaller `time_step`, or set the length of `points.velocities` again after each step.
- `points.values` holds a name that an `Emitter` gives only once a point was born of it, so in the first frame, where no time has passed,
  `points.values["size"]` is a `KeyError`. It was meant to be an empty array then, one number for each of no points. A test should
  assert that after `points.step(0, emitters=[emitter])` it has a length of 0. Until then call `points.emit(emitter, 0)` as the points are
  made, which bears none and makes the name known.
- A range of an `Emitter` whose first end is above its second is taken as the numbers between them, so
  `angle=("350deg", "10deg")` throws every way but the narrow one that was meant, over the right. It was meant to be read as the
  short way round, or refused. A test should assert the one or the other. Until then write `("-10deg", "10deg")`.
