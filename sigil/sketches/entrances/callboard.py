"""On and off a list: how a row comes and goes, at five moments of it, then live, with the line on which the next row stands. And one credit after another."""

from collections.abc import Callable
from dataclasses import dataclass

from sigil import Frame, Graphics, Path, Picture, kit, motion, use_frame
from sigil.elements import Element, Tree, box, canvas, rule, text
from sigil.signals import each, signal

from entrances.drawing import ASH, FAINT, INK, PALE, PAPER, RULE, STILL, WARM, bar, filled, stroked, through, words

NAMES = ("Overture", "Act one", "Interval", "Act two", "Calls")
IT, NEXT = "Interval", "Act two"                 # who comes and goes, and who is under it
WITHOUT = tuple(name for name in NAMES if name != IT)
MOMENTS = (0.0, 0.1, 0.2, 0.3, 0.6)              # seconds after the change
WIDE, HIGH, TALL = 112, 104, 20                 # of a list as it is shown, without a gap, and of a row
SPAN = 0.8                                      # seconds of a line that is read
CALLED = 0.2                                    # when a row that is going is called back
AWAY, BACK = 1.7, 3.4                            # of what is live: seconds until it is as before, and of a round
SEEN = 0.12                                     # and how far into the change the still has it

SHEET = [
    kit.STYLESHEET,
    rule(".line", height=TALL, overflow="hidden", flex_shrink=0, width="100%"),
    rule(".words", padding=(3, 5), min_height=TALL, font_size=11, line_height="14px", border_width=(0, 0, 1, 0), border_color=RULE),
]


@dataclass(frozen=True)
class Way:
    """What the rows are told, the list before and after, and what is written beside it."""

    said: Callable[[str, int], dict]
    code: str
    caption: str
    before: tuple[str, ...] = NAMES
    after: tuple[str, ...] = WITHOUT
    gap: float = 0
    ways: tuple[float, float, str] | None = None  # when all are on the way: the time between two, how long one takes, and who starts
    called: bool = False                         # whether the change is taken back half way
    more: str = ""                               # what else the row says, so that it is as tall as its words

    @property
    def high(self) -> float:
        return HIGH + (len(NAMES) - 1) * self.gap + (14 if self.more else 0)


def line(name: str, way: Way) -> Element:
    """A row of the running order. Its words are in a box of their own, so that it may be lower than they are."""
    place, it = NAMES.index(name), name == IT
    inside = [text(name), text(way.more)] if it and way.more else [text(name)]
    shrinks = dict(min_height=0, padding=(0, 5), overflow="hidden") if it and way.more else {}
    return box(box(*inside, **shrinks, classes="words", background=INK if it else "transparent", color=PAPER if it else INK), key=name, classes="line", **way.said(name, place))


LEAVES = "250ms quad-in"                        # quicker than it came, since the eye has done with it
OFF = dict(opacity=0, height=0)
ASIDE = dict(opacity=0, translate_x=14)

WAYS: dict[str, Way] = {
    "Comes, each after the last": Way(
        lambda name, place: dict(transition="opacity 400ms cubic-out, translate_x 400ms cubic-out", transition_delay=motion.stagger(place, "90ms"), starting_style=ASIDE),
        "starting_style=dict(\n  opacity=0, translate_x=14)\ntransition_delay=stagger(i, \"90ms\")", "It says what it comes from, and is brought from there. What puts one after another is the wait. The room is all there at once.", (), NAMES, ways=(0.09, 0.4, "first")),
    "Goes, and its room with it": Way(
        lambda name, place: dict(ending_style=dict(**OFF, transition=LEAVES)),
        "ending_style=dict(\n  opacity=0, height=0,\n  transition=\"250ms quad-in\")", "It is still one of the rows until it has gone. The steps in the line are the page's: a row is laid out at whole units only."),
    "The same, in a gap": Way(
        lambda name, place: dict(ending_style=dict(**OFF, transition=LEAVES)),
        "gap=8", "The gap is the holder's, and does not shut with the row. It is left over, and is gone at once.", gap=8),
    "Gives the gap up too": Way(
        lambda name, place: dict(ending_style=dict(**OFF, margin_bottom=-8, transition=LEAVES)),
        "gap=8\nending_style=dict(\n  …, margin_bottom=-8)", "The row has to be told how wide the gap is.", gap=8),
    "Goes, out of the way": Way(
        lambda name, place: dict(ending_style=dict(translate_x=WIDE, position="absolute", z_index=1, transition="translate_x " + LEAVES)),
        f"ending_style=dict(\n  translate_x={WIDE}, z_index=1,\n  position=\"absolute\",\n  transition=\"translate_x 250ms …\")", "It is in nobody's way, so the rows under it are up at once, behind it. It is drawn off them sideways."),
    "All go, the last first": Way(
        lambda name, place: dict(ending_style=dict(**ASIDE, transition=LEAVES, transition_delay=motion.stagger(place, "70ms", count=5, origin="last"))),
        "transition_delay=stagger(i,\n  \"70ms\", count=5, origin=\"last\")", "What is left is still a list, from its top.", NAMES, (), ways=(0.07, 0.25, "last")),
    "Called back": Way(
        lambda name, place: dict(transition="opacity 400ms linear, height 400ms linear", ending_style=OFF),
        "names.set([…, \"Interval\", …])", f"At {CALLED:g} s. It turns round from where it is, and takes as long back.", called=True),
    "Called back, but it waits": Way(
        lambda name, place: dict(transition="opacity 400ms linear 300ms, height 400ms linear 300ms", ending_style=dict(**OFF, transition="opacity 400ms linear, height 400ms linear")),
        "transition_delay=\"300ms\"", "The wait it was given to come by is on it for good, so it hangs there half gone.", called=True),
    "As tall as its words": Way(
        lambda name, place: dict(height="auto", display="grid", grid_template_rows="1fr", transition="grid_template_rows 400ms cubic-out", starting_style=dict(grid_template_rows="0fr")) if name == IT else {},
        "display=\"grid\"\ngrid_template_rows=\"1fr\"\ntransition=\"grid_template_rows 400ms …\"\nstarting_style=dict(\n  grid_template_rows=\"0fr\")", "No height is stated. From height=0 it would be there at once, on the grey line.", WITHOUT, NAMES, more="Twenty minutes."),
}


def held(way: Way) -> tuple[list[Picture], list[float | None]]:
    """The list at the five moments, and how far down the row after the one spoken of stands: before the change, and then at every 120th of a second.

    What an element is on its way through goes by the clock of the frame that
    paints it, so the five are painted here, in one tree that is told the
    time by hand, and what is kept is the pictures.
    """
    tree = Tree(WIDE, way.high, stylesheet=SHEET, gap=way.gap, overflow="hidden")
    show = lambda names: tree.render([line(name, way) for name in names])
    show(way.before)
    for time in (0.0, 9.0):
        tree.update(time)
    stood = lambda names: tree.bounds(NEXT)[1] if NEXT in names else None
    pictures, stands, back = [], [stood(way.before)], False
    show(way.after)
    for tick in range(int(SPAN * 120) + 1):
        now = tick / 120
        if way.called and not back and now >= CALLED:
            show(way.before)
            back = True
        tree.update(9 + now)
        if any(abs(now - moment) < 1e-6 for moment in MOMENTS):
            pictures.append(tree.paint())
        stands.append(stood(way.before if back else way.after))
    return pictures, stands


DEEP = 84                                       # of the picture beside a list, down to the line of the seconds
LEAD = 16                                       # and how much of it is before the change


def seconds(pen: Graphics, x: Callable[[float], float]):
    stroked(pen, RULE, 1)
    for moment in MOMENTS:
        pen.line(x(moment), 2, x(moment), DEEP)
    stroked(pen, INK, 1)
    pen.line(0, DEEP, pen.width, DEEP)
    for moment in MOMENTS:
        words(pen, f"{moment:g}" + (" s" if moment == 0 else ""), x(moment) + 3, DEEP + 11, 9.5, ASH)


def stood(way: Way, stands: list[float | None]):
    """Where the next row stands, down as on the page, against the time. Where all are on the way, when each of them is."""
    def draw(pen: Graphics):
        long = (pen.width - LEAD) / SPAN        # of a second
        x, y = lambda time: LEAD + long * time, lambda down: 14 + (down - 40) * 1.4
        seconds(pen, x)
        if way.ways:
            apart, lasts, origin = way.ways
            for place in range(len(NAMES)):
                bar(pen, x(motion.stagger(place, apart, count=len(NAMES), origin=origin)), 16 + 15 * place, long * lasts, 11, "cubic-out" if way.after else "quad-in")
            return
        if way.more:
            stroked(pen, FAINT, 1.6)
            through(pen, [(x(0), y(stands[0])), (x(0), y(stands[-1])), (x(SPAN), y(stands[-1]))])
        if way.called:
            stroked(pen, INK, 1)
            pen.line(x(CALLED), 2, x(CALLED), DEEP)
            words(pen, "called back", x(CALLED) + 4, 10, 9.5, INK)
        stroked(pen, INK, 1.8)
        corners, before = [(0, y(stands[0]))], stands[0]
        for tick, stand in enumerate(stands[1:]):
            if abs(stand - before) > 3:         # further than a row goes in one tick: it is a jump, and drawn as one
                corners.append((x(tick / 120), y(before)))
            corners.append((x(tick / 120), y(stand)))
            before = stand
        through(pen, corners)
        words(pen, f"{stands[0]:.0f}", 0, y(stands[0]) + (12 if stands[-1] <= stands[0] < 70 else -4), 9.5, ASH)
        words(pen, f"{stands[-1]:.0f}", pen.width - 2, y(stands[-1]) - 4, 10, INK, 700, "right")
    return draw


def live(way: Way):
    """The same rows of the page itself, on its clock."""
    names = signal(way.before)

    @use_frame
    def turn(frame: Frame):
        since = (frame.time - STILL + SEEN) % BACK
        names.set(way.after if since < (CALLED if way.called else AWAY) else way.before)

    return box(each(names, lambda name: line(name, way)), gap=way.gap, width=WIDE, height=way.high, overflow="hidden", stylesheet=SHEET[1:])


def board():
    """A line for each way."""
    heads = [box(), *(text(f"{moment:g} s", classes="caption") for moment in MOMENTS), text("Live", font_size=11, font_weight=700, color=WARM), text("How far down Act two stands, or when each is on its way", classes="caption")]
    lines = []
    for name, way in WAYS.items():
        pictures, stands = held(way)
        top = dict(border_width=(1, 0, 0, 0), border_color=RULE, padding=(9, 0, 12, 0))
        lines += [
            box(text(name, font_size=12.5, font_weight=700), text(way.code, classes="code", white_space="pre"), text(way.caption, classes="caption"), gap=5, **top),
            *(box(canvas(lambda pen, picture=picture: pen.draw(picture), width=WIDE, height=way.high), **top) for picture in pictures),
            box(live(way), **top),
            box(canvas(stood(way, stands), height=DEEP + 14), **top),
        ]
    return box(*heads, *lines, display="grid", grid_template_columns=f"minmax(0px, 1fr) repeat(6, {WIDE}px) 300px", column_gap=18, row_gap=0)


# One goes and one comes: two credits over one place, and how much of the place is covered, at the least, on the way from one to the other.

LONG, FINE = 0.4, 384                            # seconds that a change takes, and in how many parts it is drawn

ONE, OTHER = ("Written by", "Ines Moll"), ("Music by", "Noor Halm")
CHANGES: dict[str, tuple[Callable[[float], tuple[float, float]], str]] = {
    "A cut": (lambda t: (float(t < 0.2), float(t >= 0.2)), "It is all there on every frame. Nothing says that they are two."),
    "One, then the other": (lambda t: (motion.tween(t, 1, 0, 0.2, 0, "linear"), motion.tween(t, 0, 1, 0.2, 0.2, "linear")), "For a moment nobody is on, and the eye goes elsewhere."),
    "Both at once": (lambda t: (motion.tween(t, 1, 0, 0.4, 0, "linear"), motion.tween(t, 0, 1, 0.4, 0, "linear")), "Two halves over one another are three quarters. The ground shows through."),
    "The new over the old": (lambda t: (float(t < 0.4), motion.tween(t, 0, 1, 0.4, 0, "linear")), "Whole all the way. It is only for what covers what it comes over."),
    "One pushes the other": (lambda t: (motion.tween(t, 1, 0, 0.4, 0, "cubic-out"), motion.tween(t, 0, 1, 0.4, 0, "cubic-out")), "As much comes as goes, and both can be read. The credits of the film do it."),
}
PUSHED = "One pushes the other"                  # the one in which neither is seen through


def covered(name: str, now: float) -> float:
    """How much of the ground is covered: by one beside the other, or by one over the other, each of which may be seen through."""
    first, second = CHANGES[name][0](now)
    return min(first + second, 1) if name == PUSHED else 1 - (1 - first) * (1 - second)


def changes(time):
    def plate(pen: Graphics, now: float, name: str, x: float, y: float, wide: float, high: float, new="#8b8577"):
        for there, way, (role, who), ground, ink in zip(CHANGES[name][0](now), (-1, 1), (ONE, OTHER), (INK, new), (PAPER, "white")):
            if there <= 0:
                continue
            pushed = name == PUSHED
            with pen.layer(opacity=1 if pushed else min(there, 1.0), clip=Path.rect(x, y, wide, high)):
                down = y + (way * high * (1 - there) if pushed else 0)
                filled(pen, ground)
                pen.rect(x, down, wide, high)
                words(pen, role, x + 4, down + 14, 6.2, ink)
                words(pen, who, x + 4, down + 26, 8, ink, 700)

    def one(name: str):
        change, says = CHANGES[name]
        least = min(covered(name, LONG * tick / FINE) for tick in range(FINE + 1))

        def still(pen: Graphics):
            wide = (pen.width - 4 * 6) / 5
            for place, now in enumerate((0, 0.1, 0.2, 0.3, 0.4)):
                x = place * (wide + 6)
                stroked(pen, RULE, 1)
                pen.rect(x + 0.5, 0.5, wide - 1, 35)
                plate(pen, now + (1e-6 if name == "One, then the other" else 0), name, x, 0, wide, 36)
                words(pen, f"{now:g} s" if place == 0 else f"{now:g}", x, 48, 9.5, ASH)
            foot, high = 104, 44
            filled(pen, PALE)
            pen.polygon([(0, foot), *((pen.width * tick / FINE, foot - high * covered(name, LONG * tick / FINE)) for tick in range(FINE + 1)), (pen.width, foot)])
            stroked(pen, INK, 1.4)
            for which in (0, 1):
                through(pen, [(pen.width * tick / FINE, foot - high * change(LONG * tick / FINE)[which]) for tick in range(FINE + 1)])
            stroked(pen, INK, 1)
            pen.line(0, foot, pen.width, foot)

        def now_shown(pen: Graphics):
            since = (time() - STILL + 0.13) % 1.6
            plate(pen, since, name, 0, 0, pen.width, 36, WARM)
        return kit.figure(canvas(still, height=106), row_of(canvas(now_shown, width=96, height=36), text(f"{least:.2f}", font_size=22, font_weight=700, letter_spacing="-0.02em"), text("covered,\nat the least", classes="caption", white_space="pre")),
                          label=name, caption=says)
    return kit.comparison(*map(one, CHANGES), columns=5)


def row_of(*parts):
    return box(*parts, flex_direction="row", gap=10, align_items="center")
