"""Easings and signals: every curve `sigil.motion` has, plotted under the words that make it.

An easing is drawn over progress from 0 to 1, a signal over two seconds.
Where two are drawn, the quiet one is `-in` and the bright one `-out`. The
dot on each is where it is now.

EDIT THESE FIRST
  CSS, FAMILIES, SIGNALS — the curves, each by its name or its call.
  LASTS — how long the dots take to cross.
"""

from sigil import kit, motion, sketch

CSS = [
    "linear", "ease", "ease-in", "ease-out", "ease-in-out", "cubic-bezier(.3, 1.6, .6, 1)",
    "step-start", "step-end", "steps(4)", "steps(4, jump-none)", "steps(4, jump-both)", "linear(0, .25 75%, 1)",
]
FAMILIES = ["sine", "quad", "cubic", "quart", "quint", "expo", "circ", "back", "elastic", "bounce"]
MOVES = {
    "spring": lambda t: motion.spring(t * 2, 0, 1, damping=9),
    "keyframes": motion.keyframes([(0, 0), (0.3, 1, "ease-out"), (0.6, 0.4), (1, 1, "back-out")]),
}
SIGNALS = {
    "sine": lambda t: motion.sine(t, 0, 1),
    "triangle": lambda t: motion.triangle(t, 0, 1),
    "sawtooth": lambda t: motion.sawtooth(t, 0, 1),
    "square": lambda t: motion.square(t, 0, 1),
    "square, duty=0.2": lambda t: motion.square(t, 0, 1, duty=0.2),
    "sine, phase=-0.25": lambda t: motion.sine(t, 0, 1, phase=-0.25),
    "envelope": lambda t: motion.envelope(t, 1.3, attack=0.2, decay=0.3, sustain=0.5, release=0.5),
    'envelope, easing="expo-out"': lambda t: motion.envelope(t, attack=0.1, decay=1.8, sustain=0, easing="expo-out"),
    "sine * envelope": lambda t: (
        0.5 + 0.5 * motion.sine(t, frequency=6) * motion.envelope(t, 0.4, attack=0.4, release=1.6)),
    "random": lambda t: motion.random(int(t * 8)),
    "noise": lambda t: motion.noise(t, 0, 1, frequency=4),
    "noise, num_octaves=4": lambda t: motion.noise(t, 0, 1, frequency=4, num_octaves=4),
}
LASTS = "4s"

LEFT, TOP, COLUMNS = 40, 132, 6
ACROSS, DOWN = 202, 136
WIDTH, HEIGHT = 170, 60
SAMPLES = 510


@sketch(size=(1280, 920), capture_at=1.4)
class Signals:
    def draw(self):
        canvas = self.context.canvas
        canvas.clear(kit.PALETTE.background)
        canvas.fill(kit.PALETTE.foreground)
        canvas.text_style(kit.SANS, 26)
        canvas.text("Easings and signals", LEFT, 56)
        canvas.text_style(kit.MONO, 10)

        cells = [(name, [motion.ease(name)]) for name in CSS]
        cells += [(f"{name}-in, {name}-out", [motion.ease(f"{name}-in"), motion.ease(f"{name}-out")])
                  for name in FAMILIES]
        cells += [(name, [move]) for name, move in MOVES.items()]
        cells += [(name, [lambda along, signal=signal: signal(along * 2)]) for name, signal in SIGNALS.items()]
        now = motion.loop(self.context.clock.time, LASTS)
        for index, (name, curves) in enumerate(cells):
            row, column = divmod(index, COLUMNS)
            with canvas.state():
                canvas.translate(LEFT + column * ACROSS, TOP + row * DOWN)
                self.plot(canvas, name, curves, now)

    def plot(self, canvas, name, curves, now):
        canvas.fill(kit.PALETTE.ash)
        canvas.text(name, 0, -28)
        canvas.no_fill()
        canvas.stroke_width(1)
        canvas.stroke(kit.PALETTE.rule)
        canvas.line(0, 0, WIDTH, 0)
        canvas.line(0, HEIGHT, WIDTH, HEIGHT)
        inks = [kit.PALETTE.warm] if len(curves) == 1 else [kit.PALETTE.ash, kit.PALETTE.warm]
        for curve, ink in zip(curves, inks):
            canvas.no_fill()
            canvas.stroke(ink)
            canvas.stroke_width(1.5)
            places = [index / SAMPLES for index in range(SAMPLES + 1)]
            canvas.polygon([(at * WIDTH, HEIGHT * (1 - curve(at))) for at in places], closed=False)
            canvas.no_stroke()
            canvas.fill(ink)
            canvas.circle(now * WIDTH, HEIGHT * (1 - curve(now)), 3)
