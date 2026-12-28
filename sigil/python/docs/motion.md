# Motion: `sigil.motion`

Functions of time, with no clock of their own: `tween(time, start, end,
duration, delay, easing)`, `spring(time, start, end, stiffness, damping)`,
`keyframes(frames)`, `stagger(index, each)`, `beat`, `hold`, `step_index`,
`decay`, `loop`, `ping_pong`, `lerp`,
`remap`, `clamp`, `ease(name)`, `cubic_bezier`. Durations take numbers
or CSS times (`"600ms"`). `sigil.motion.EASINGS` names the stock curves.
What a `tween`, a `lerp` and `keyframes` go between is two numbers, two colours as CSS text, or two
arrays, lists or named tuples of numbers, such as two places. A spring goes between two
numbers or two NumPy arrays.

`sigil.color` mixes and converts colours: `mix(start, end, amount)`, in
Oklab unless `space=` is `"srgb-linear"`, as light mixes, or `"srgb"`, each
colour counting by how opaque it is, as in CSS, so that red halfway to
`"transparent"` is red seen half through,
`with_alpha`, `rgba`, `css`, and
`blend(backdrop, source, mode)`, the colour one shows painted over the
other, by the names of CSS's `mix-blend-mode`, the alpha of the source being
how much of it is laid on. A colour is CSS text, or three or four numbers
from 0 to 1; a number past either end is refused by the name of what was
given it, since a colour written from 0 to 255 would be white: write
`"rgb(230 212 173)"`.

## Many things in turn, and springs

```python
from sigil import motion

time, count = 0.7, 9
delays = [motion.stagger(index, "40ms", count=count, origin="center") for index in range(count)]
through = [motion.beat(0.4, index, count, each="40ms", origin="edges") for index in range(count)]

place = motion.Spring(0.0, period="800ms", damping_ratio=0.6)      # in `setup`
place = place.step(400, 1 / 60)                                    # in `update`: the target, and the time passed
```

- `stagger(index, each)` is the delay of one of a run of things, each
  after its neighbour. `origin=` is where the run sets out from: `"first"`,
  `"last"`, `"center"`, `"edges"` or an index, and all but `"first"` and an
  index need the `count`, which is at least 1. The item asked for is one
  from 0 to `count - 1`, or 0 or more where no `count` is given, and so is
  an `origin` given as an index; any other is refused. An `each` below 0 has
  each begin before its neighbour, and a list is when each begins, by its
  index. `total=` in its place, with the `count`, is the time from the first beginning to the last, so that a
  run of any length is through at one time
- `beat(progress, index, count)` is how far one of them is through its own
  move, 0 to 1, when the whole run is fitted to a `progress` from 0 to 1:
  for a run whose length is said and not its delays. Its `each` and its
  `duration` are lengths of time of 0 or more, and it takes a list of cues
  and a `total` as `stagger` does
- `spring(time, start, end)` is where a spring is, let go at time 0, and a
  `Spring` one that keeps its `value` and `velocity` for a target that
  moves: `step(target, delta)` answers the next, a `Spring` too, and one
  long step comes to what many short ones do. Either is said by a
  `stiffness` and a `damping`, or by a `period`, how long one swing takes
  undamped, and a `damping_ratio`, 1 for no overshoot. Damping is 0, a
  swing that never dies, or more
- `hold(time, frequency=)` is the time at which the current step began, so
  what is drawn at it moves so many times a second, and
  `step_index(time, frequency=)` which step that is; either takes a
  `period=` instead
- `decay(time, time_constant)` is 1 at time 0 and falls by the same share
  in every time constant, never quite to nothing

## Easings, signals and chance

```python
from sigil import motion

time, index = 1.25, 3
across = motion.tween(time, 0, 400, 2, easing="cubic-bezier(0.34, 1.56, 0.64, 1)")
breath = motion.sine(time, 0.9, 1.1, period="4s")
caret = motion.square(time, 0, 1, period="1.06s", duty=0.6)
note = motion.envelope(time, 1, attack="30ms", decay=0.2, sustain=0.6, release=0.5)
place = motion.random(index, 0, 1280, seed="x"), motion.random(index, 0, 720, seed="y")
shake = motion.noise(time, -4, 4, frequency=8, seed=index)
```

Wherever an easing is taken it is a name, CSS text or any function of
progress. CSS's own are its keywords and `cubic-bezier()`, `steps()` and
`linear()`, which `cubic_bezier`, `steps` and `linear` also make as
calls; given progress outside 0 to 1 they go on as CSS has them go on.
`sine`, `quad`, `cubic`, `quart`, `quint`, `expo`, `circ`, `back`,
`elastic` and `bounce` each have `-in`, `-out` and `-in-out`, and hold
at their ends. For another overshoot than `back-out`'s, write a
`cubic-bezier()` whose second or fourth number is past 1.

`sine`, `square`, `sawtooth` and `triangle` are Web Audio's oscillators,
swinging between -1 and 1 or the two numbers given. The rate is a
`frequency` in cycles a second or a `period`, and `phase` is in cycles:
a swell that begins and ends at rest is `sine(time, 0, 1, phase=-0.25)`.
`envelope` begins at time 0 and is let go at its duration; hand it the
time since something happened. `smoothstep(low, high, value)` is the
shaders' function of that name, a smooth S from 0 to 1.

`random(index, low, high)`, `random_item(index, items)` and `noise(time)`
keep nothing: the same seed and index give the same value in every
frame and in any order. A `seed` is a number or a word, and two draws at
one index that should differ take a seed each. `random` goes in steps
with `step=`; to hold a value for a while, draw it for the step the time is
in, `random(step_index(time, frequency=3))`. A tuple is a place:
`random((column, row))` is a draw for a cell of a grid, and
`noise((x, y), 0, 1, num_octaves=4)` a field, which `noise((x, y, time))`
moves.
`falloff` is a number of 0 or more. For a sequence drawn once in `setup`,
Python's `random.Random(seed)` serves as well. The waves, `noise`, `random`,
`hold`, `step_index`, `decay` and the value of `smoothstep` take a NumPy array
and give one back, and so may each part of a place be one.

## Known limits

- `motion.keyframes` with two frames at one time, which is a jump, answers the value before it at that
  very time, where a `tween` and an easing of `linear()` with a jump answer the one after. It was meant to have
  arrived. A test should assert that `keyframes([(0, 0), (1, 0), (1, 5), (2, 5)])(1)` is 5. Until then
  set the jump a hair earlier.
- `motion.noise` sets out for a new value at the same moments whatever its `seed`, and all its octaves do
  too, so two of one `frequency` stand still together at every step, and a place given by a
  seed for x and another for y goes from corner to corner in straight lines. Two seeds were meant to owe each other
  nothing. A test should assert that at `time=1` the speed of `noise(time, frequency=3, seed=seed)` is not 0
  for each of several seeds. Until then give each a time of its own, `noise(time + 0.37 * seed, ...)`.
- `motion.loop` does not allow for rounding where a period begins, as
  `hold` and `step_index` do: `loop(0.6, 0.2)` is a hair below 1 where
  `step_index(0.6, period=0.2)` is 3 already, so the two disagree for a
  frame. They were meant to turn over together. A test should assert that
  `loop(step * 0.2, 0.2)` is 0, to within a millionth, for every whole `step`
  up to 1000. The waves have it too: `square(0.6, 0, 1, period=0.2)` is 0, still at the end of
  the third swing, where it was meant to be 1. Until then take the way through a period from `hold`.
