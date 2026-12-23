"""The karaoke caption: Fleischer's bouncing ball of 1924 and the CD+G wipe of 1985 on one schedule.

The line is sung from a table of cues, one a word, and the letters of a word
follow one another inside its beat. The colour crosses letter by letter, and
each letter kicks and flares as it arrives; the ball hops word by word; the
playhead crosses a ruler whose ticks stand under the letters. Four bounces on
the first word count the singer in, each bursting one of the count's dots.

EDIT THESE FIRST
  SUNG — the words, and the millisecond each one starts at.
  EACH, SWITCH — seconds from one letter to the next, and how long one takes to change colour.
  LINE — how many seconds the whole line takes: the tempo, not the shape.
  HOP, SQUASH — how high the ball's arc is, and how flat it lands.
  COUNT_BEAT — how long one beat of the count-in is.
"""

from sigil import Gradient, color, glyphs, motion, sketch, text as typeset
from sigil.compositor import shader
from sigil.elements import Shadow, Tree, box, canvas, image, row, rule, text
from sigil.glyphs import Move

SUNG = [("COME", 0), ("TAKE", 430), ("A", 900), ("TRIP", 1120), ("IN", 1560), ("MY", 1900), ("AIRSHIP", 2210)]
NEXT = "COME TAKE A SAIL AMONG THE STARS"

STAGE, GLASS, BEZEL = "#110033", "#221166", "#334477"
LIT, PALE, COMING, KEY = "#ffeeaa", "#556688", "#445577", "#000000"
LABEL, FAINT = "#88aacc", "#445588"
ROOM, FLOOR, SPILL = "#07051a", "#0e0a2c", (0.20, 0.14, 0.62, 0.55)
CUE_LIGHT = (0.16, 0.20, 0.30)  # screened over the line to come as its turn nears

EACH, SWITCH, CATCH = 0.046, 0.190, 0.420
COUNT, COUNT_BEAT, LINE, HOLD = 4, 0.40, 2.9, 1.40
LEAD_IN = COUNT * COUNT_BEAT
HOP, COUNT_HOP, DROP = 44, 26, 120
RADIUS, SQUASH, STRETCH = 7.5, 0.30, 0.16
REST = 0.62  # how much of a word's beat the ball sits on it

# How long the table takes as it is written, which LINE stretches or shortens.
SPAN = SUNG[-1][1] / 1000 + EACH * (max(len(word) for word, _ in SUNG) - 1) + SWITCH

# How far a letter is lifted, and what its colour is multiplied by, over its own beat.
FLARE = motion.keyframes([(0, (0, 1, 1, 1)), (0.6 * SWITCH, (-4, 1, 1, 1)), (SWITCH, (-5, 1, 1.07, 1.45)),
                          (CATCH, (0, 1, 1, 1))], "quad-out")

WIDTH, HEIGHT = 928, 318  # the screen
LYRIC = {"family": "Avenir Next, Futura, Helvetica Neue, sans-serif", "weight": 600, "letter_spacing": 2}

# The tube over the picture: scanlines three units apart, grain in how much light each point gives up, dark corners.
TUBE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * frame.resolution / frame.scale;
    let line = select(0.0, 0.10, at.y % 3.0 < 1.5);
    let grain = fract(sin(dot(floor(at), vec2<f32>(12.9898, 78.233))) * 43758.5453) - 0.5;
    let corner = smoothstep(1.05, 2.05, length((uv - 0.5) * 2.0 / 0.62)) * 0.62;
    return vec4<f32>(0.0, 0.0, 0.0, clamp(clamp(line + grain * 0.05, 0.0, 1.0) + corner, 0.0, 1.0));
}
"""

SHEET = [
    rule(":root", family=LYRIC["family"], weight=600, letter_spacing=0.2, ink=LABEL, size=11.5),
    rule(".heading", size=24),
    rule(".caption", letter_spacing=0.3),
    rule(".song", family="Bodoni 72, Didot, Baskerville, serif", italic=True, weight=400, size=21, letter_spacing=0,
         ink=LIT),
    rule(".credit", family="Bodoni 72 Smallcaps, Bodoni 72, Didot, serif", weight=400, size=14, letter_spacing=0.9),
]


def keyline(graphics, piece, x, y, paint=KEY):
    """The black line a letter stands on, drawn under its fill."""
    [glyph] = piece.glyphs
    with graphics.state():
        graphics.translate(x + glyph.x, y + glyph.y)
        graphics.no_fill()
        graphics.stroke(paint)
        graphics.stroke_weight(5)
        graphics.stroke_join("round")
        graphics.path(piece.layout.outline(glyph))


def weight(landed, speed):
    """How wide and how high the ball is: flat where it lands, long where it flies."""
    squash = SQUASH * (1 - motion.clamp(landed / 0.38)) ** 2
    return (1 - 0.6 * STRETCH * speed) * (1 + 0.8 * squash), (1 + STRETCH * speed) * (1 - squash)


@sketch(size=(1020, 520), capture_at=LEAD_IN + LINE * 0.48, duration=LEAD_IN + LINE + HOLD)
class KaraokeWipe:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=(34, 46), gap=20, sheet=SHEET,
                         fill=Gradient.linear(0, 0, 0, 520, [(0.35, ROOM), (1, FLOOR)]))
        self.line = typeset.layout(" ".join(word for word, _ in SUNG), size=46, **LYRIC)
        self.next = typeset.layout(NEXT, size=46 * 0.78, **LYRIC)
        self.letters = glyphs.split(self.line)
        self.words = glyphs.split(self.line, "words")
        self.opens = [cue / 1000 + EACH * place for word, cue in SUNG for place in range(len(word))]
        # The ball's arc stands above the sung line and the ruler hangs below it.
        self.left = (WIDTH - max(self.line.width, self.next.width)) / 2
        self.top = (HEIGHT - (HOP + 18 + self.line.height + 56 + self.next.height)) / 2 + HOP + 18

    def draw(self):
        self.tree.render([
            row(box(text("Follow the bouncing ball", classes="heading"),
                    text("Fleischer 1924 · CD+G 1985", classes="caption"), gap=5),
                box(text("Come Take a Trip in My Airship", classes="song"),
                    text("Ren Shields and George Evans, 1904", classes="credit"), gap=3, align_items="end"),
                justify_content="space-between", align_items="end"),
            box(height=1, fill=FAINT),
            # The glass is the caption's own fill, so that the light the caption adds falls on it.
            box(canvas(self.caption, position="absolute", inset=0,
                       fill=Gradient.radial(WIDTH / 2, HEIGHT * 0.42, WIDTH * 0.62, [(0, GLASS), (1, STAGE)])),
                image(shader(TUBE), position="absolute", inset=0),
                position="relative", width=WIDTH, height=HEIGHT, border_radius=22, overflow="hidden",
                stroke=BEZEL, stroke_width=1.5, box_shadow=Shadow(0, 6, 46, color=SPILL)),
            text(f"The ball marks the word; the wipe marks progress. {len(SUNG)} cues · {EACH * 1000:.0f} ms per "
                 f"letter · {SWITCH * 1000:.0f} ms colour change."),
        ])
        return self.tree

    def caption(self, graphics):
        cycle = self.context.clock.time % (LEAD_IN + LINE + HOLD)
        sung = (cycle - LEAD_IN) * SPAN / LINE
        arrived = [motion.clamp((sung - opens) / SWITCH) for opens in self.opens]
        graphics.no_stroke()
        # Only what has been sung throws light: a copy of the line, sung from black, blurred and added beneath it.
        with graphics.layer(blur=9, blend="add"):
            self.sing(graphics, sung, arrived, KEY)
        self.sing(graphics, sung, arrived, PALE)
        self.ruler(graphics, arrived)
        self.count_in(graphics, cycle)
        self.ball(graphics, cycle, arrived)
        self.coming(graphics, cycle)

    def sing(self, graphics, sung, arrived, resting):
        catches = [FLARE(sung - opens) for opens in self.opens]
        for letter, (lift, *_) in zip(self.letters, catches):
            keyline(graphics, letter, self.left, self.top + lift)
        for letter, amount, (lift, *flare) in zip(self.letters, arrived, catches):
            red, green, blue, _ = color.mix(resting, LIT, motion.smoothstep(0, 1, amount), "srgb")
            paint = tuple(min(1, channel * times) for channel, times in zip((red, green, blue), flare))
            letter.draw(graphics, self.left, self.top, Move((0, lift)), paint=paint)

    def ruler(self, graphics, arrived):
        foot = self.top + self.line.height + 27
        lefts = [letter.box.x for letter in self.letters]
        starts = {word.box.x for word in self.words}
        for left in lefts:
            length = 15 if left in starts else 8
            graphics.fill(LABEL if left in starts else FAINT)
            graphics.rect(self.left + left, foot - length, 1, length)
        # The playhead is the wipe's own coverage: each letter gives its share of the way to the next.
        lasts = self.letters[-1].box
        ends = [*lefts[1:], lasts.x + lasts.width]
        swept = sum(amount * (end - left) for amount, left, end in zip(arrived, lefts, ends))
        graphics.fill(LIT)
        graphics.rect(self.left + swept, foot - 15, 2, 20)

    def count_in(self, graphics, cycle):
        for beat in range(COUNT):
            burst = motion.clamp((cycle - COUNT_BEAT * (beat + 1)) / 0.14)
            graphics.fill(color.with_alpha(LIT, 1 - burst))
            graphics.circle(self.left - 48.5 + 12 * beat, self.top + 24.5, 7 * motion.lerp(1, 2.6, burst))

    def ball(self, graphics, cycle, arrived):
        centres = [word.box.center.x for word in self.words]
        if cycle < LEAD_IN:
            beat, through = divmod(cycle / COUNT_BEAT, 1)
            across = centres[0]
            if beat == 0:
                up, shape = DROP * (1 - through ** 2), weight(1, through)
            else:
                up, shape = COUNT_HOP * 4 * through * (1 - through), weight(through, abs(1 - 2 * through))
        else:
            # The words' coverage summed: its whole part is the word being sung, the rest how far into it the wipe is.
            shares = iter(arrived)
            front = sum(sum(next(shares) for _ in word) / len(word) for word, _ in SUNG)
            word = min(int(front), len(SUNG) - 1)
            within = front - word
            crossing = motion.clamp((within - REST) / (1 - REST))
            across = motion.lerp(centres[word], centres[min(word + 1, len(SUNG) - 1)], crossing)
            up = HOP * 4 * crossing * (1 - crossing)
            shape = weight(1, abs(1 - 2 * crossing)) if 0 < crossing < 1 else weight(within / REST, 0)
        with graphics.state():
            graphics.translate(self.left + across, self.top - 3 - up)
            graphics.scale(*shape)
            with graphics.layer(blur=3.5, opacity=0.75):
                graphics.fill("#ffffff")
                graphics.circle(0, -RADIUS, 2 * RADIUS)
            graphics.circle(0, -RADIUS, 2 * RADIUS)

    def coming(self, graphics, cycle):
        """The line to come, brightening word by word while the sung line is held: it is next."""
        x, y = self.left, self.top + self.line.height + 56
        near = motion.clamp((cycle - LEAD_IN - LINE - 0.25) / (HOLD - 0.40))
        words = glyphs.split(self.next, "words")
        lights = [color.with_alpha(CUE_LIGHT, motion.ease("quad-in-out")(
            motion.beat(near, word.index, word.count, each="70ms", duration="320ms"))) for word in words]
        letters = [(letter, lights[letter.glyphs[0].word]) for letter in glyphs.split(self.next)]
        for letter, light in letters:
            keyline(graphics, letter, x, y, color.blend(KEY, light, "screen"))
        for letter, light in letters:
            letter.draw(graphics, x, y, paint=color.blend(COMING, light, "screen"))
