"""Elements that enter, leave and change, each saying only what it is and how it gets there.

Every three seconds the description is another one: three rows or two, a
bar short or long. The rows and the bars hold no time; the tree moves them
on the sketch's clock.
"""

from sigil import kit, sketch
from sigil.elements import Tree, box, row, rule, text

PALETTE = kit.PALETTE
TURN = 3.0
NAMES = ("intake", "review", "dispatch", "archive")

AWAY = dict(opacity=0, translate_x=36)
SHUT = dict(opacity=0, height=0, margin_bottom=0)

RULES = (
    rule(".list", height=190, width="90%", position="relative"),
    rule(".item", height=38, margin_bottom=10, padding=(0, 12), align_items="center", overflow="hidden",
         background=PALETTE.rule, color=PALETTE.figure, font_size=13, border_radius=4),
    rule(".enters", transition="600ms cubic-out", starting_style=AWAY),
    rule(".shuts", transition="1s ease-in-out", starting_style=SHUT, ending_style=SHUT),
    rule(".lifts", transition="1s ease-in-out", starting_style=AWAY, ending_style={**AWAY, "position": "absolute"}),
    rule(".bar", height=30, background=PALETTE.rule, border_radius=4, margin_bottom=18,
         transition="width 1s, background 1s, rotate 1s, border_radius 1s"),
    rule(".long", background=PALETTE.warm, border_radius=15),
)


def item(name: str, how: str, **declared):
    return row(text(name), key=name, classes=f"item {how}", **declared)


@sketch(size=(1200, 700), capture_at=3.5)
class Presence:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=[kit.STYLESHEET, *RULES], background=PALETTE.background)

    def draw(self):
        turn = int(self.context.clock.time / TURN) % 2
        some = [name for name in NAMES if not (turn and name == "review")]
        bar = "bar long" if turn else "bar"
        self.tree.render(kit.stage(
            kit.comparison(
                kit.figure(box((item(name, "enters", transition_delay=0.15 * index)
                                for index, name in enumerate(NAMES)), key=turn, classes="list"),
                           label="Enters", code="starting_style=dict(opacity=0, translate_x=36)",
                           caption="What it changes from on the frame it first appears; each row waits a little longer."),
                kit.figure(box((item(name, "shuts") for name in some), classes="list"),
                           label="Leaves in the flow", code="ending_style=dict(opacity=0, height=0)",
                           caption="It keeps its place among the rows until it has gone, so the gap closes with it."),
                kit.figure(box((item(name, "lifts") for name in some), classes="list"),
                           label="Leaves out of the flow", code='ending_style=dict(position="absolute")',
                           caption="It stands where it stood, and the rows below take its place at once."),
            ),
            kit.comparison(
                kit.figure(box(box(width=260 if turn else 80, classes=bar), width="100%", height=48),
                           label="Changes", code='transition="width 1s, background 1s"',
                           caption="A length and a colour, each through the values between."),
                kit.figure(box(box(width=260 if turn else 80, classes=bar, transition_timing_function="steps(4)"),
                               width="100%", height=48),
                           label="By steps", code='transition_timing_function="steps(4)"',
                           caption="Any easing the package has."),
                kit.figure(box(box(width=48, height=48, flex_shrink=0, classes=bar, rotate="90deg" if turn else 0), width="100%",
                               height=48),
                           label="Turns", code='transition="rotate 1s"', caption="Its place in the layout holds still."),
            ),
            title="Presence", subtitle="How an element enters, leaves and changes",
        ))
        return self.tree
