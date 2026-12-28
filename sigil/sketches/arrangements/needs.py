"""What has to be done before the curtain may go up: each check states the minute it is due and what it needs done before it.

What may begin is worked out from that alone, and so is what is still in the way.
"""

from collections.abc import Callable
from typing import NamedTuple

from sigil import Frame, Path, kit, route, shapes, use_frame
from sigil.elements import Element, box, rule, text
from sigil.signals import computed, signal

from arrangements.pen import INK, PAPER, RULE, SKY, WARM

WIDE, HIGH = 1360, 392
PLATE = (100, 46)
FIRST = 46.0                                    # how many minutes before the curtain the sheet begins
QUICK = 2.0                                     # minutes of the evening to a second of the sheet
TURN = 14                                       # the radius of the one corner of a wire


class Check(NamedTuple):
    name: str
    minute: float
    row: int
    needs: tuple[str, ...] = ()


WEB = {check.name: check for check in (
    Check("Sound checked", 35, 0),
    Check("Way lighting tested", 45, 1),
    Check("Doors unlocked", 45, 2),
    Check("Iron down and up", 45, 3),
    Check("Alarm on", 40, 1, ("Way lighting tested",)),
    Check("Ushers in place", 40, 2, ("Doors unlocked",)),
    Check("Stage swept", 40, 3, ("Iron down and up",)),
    Check("Wheelchair places", 35, 2, ("Ushers in place",)),
    Check("House open", 30, 1, ("Sound checked", "Alarm on", "Wheelchair places", "Stage swept")),
    Check("Clearance given", 5, 1, ("House open",)),
    Check("Curtain up", 0, 1, ("Clearance given", "Stage swept")),
)}
CALLS = {"the half": 35, "the quarter": 20, "the five": 10, "beginners": 5, "curtain": 0}

STYLESHEET = [
    rule(".web", position="relative", height=HIGH),
    rule(".plate, .wire, .tip, .lacking", position="absolute"),
    rule(".plate", width=PLATE[0], height=PLATE[1], align_items="center", justify_content="center", background=PAPER, stroke=PAPER, stroke_width=2,
         font_size=12, font_weight=600, line_height=1.15, text_align="center", padding=(0, 8)),
    rule(".plate.may", stroke=INK),
    rule(".plate.done", background=INK, stroke=INK, color=PAPER),
    rule(".plate.spoken", stroke=WARM, stroke_width=3),
    rule(".wire", inset=0),
    rule(".tip", width=13, height=13, border_shape=shapes.polygon([(0, 0), (13, 6.5), (0, 13)]), transform_origin="right center"),
    rule(".lacking", left=590, top=178, width=520, padding=(12, 0, 0, 0), gap=6, border_width=(2, 0, 0, 0), border_color=WARM),
]


def middle(check: Check) -> tuple[float, float]:
    """A check stands over the minute it is due."""
    inner = WIDE - PLATE[0] - 48
    return 24 + PLATE[0] / 2 + inner * (FIRST - 1 - check.minute) / (FIRST - 1), 46 + 98 * check.row


def line(check: Check, needed: Check) -> Path:
    """From a check to one that it needs: straight, or up or down first and then along, with one round corner."""
    (x, y), (end_x, end_y) = middle(check), middle(needed)
    return route.through([(x, y), (x, end_y), (end_x, end_y)], corner_radius=TURN)


def web(time: Callable[[], float]) -> Element:
    by_hand, pointed = signal(frozenset()), signal("")
    turn = (FIRST + 4) / QUICK
    now = computed(lambda: FIRST - 0.5 - QUICK * (time() % turn))

    def done(name: str) -> bool:
        # The clock does one only when all it needs is done, as a hand may.
        return name in by_hand() or (WEB[name].minute > now() and all(done(needed) for needed in WEB[name].needs))

    states = {name: computed(lambda name=name: done(name)) for name in WEB}
    #: All that it needs, and not any one of them.
    may = {name: computed(lambda name=name: all(states[needed]() for needed in WEB[name].needs)) for name in WEB}

    @use_frame
    def begin_again(frame: Frame) -> None:
        if frame.time % turn < frame.delta and by_hand.peek():
            by_hand.set(frozenset())

    def asked() -> str:
        """The one that is pointed at, or the next that something is still in the way of."""
        return pointed() or next((name for name in WEB if not may[name]()), "Curtain up")

    spoken = computed(asked)

    def click(name: str) -> None:
        if may[name].peek():
            by_hand.set(by_hand.peek() | {name})

    def plate(check: Check) -> Element:
        name = check.name
        x, y = middle(check)
        return box(text(name), left=x - PLATE[0] / 2, top=y - PLATE[1] / 2,
                   z_index=2, classes=computed(lambda: ["plate", {"done": states[name](), "may": may[name](), "spoken": spoken() == name}]),
                   on_click=lambda: click(name), on_pointer_enter=lambda: pointed.set(name), on_pointer_leave=lambda: pointed.set(""))

    def wired(check: Check, needed: Check) -> list[Element]:
        path = line(check, needed)
        length = path.length()
        # It leaves the plate by its top, its foot or its side, and stops where the plate of the other begins.
        start = (PLATE[1] if check.row != needed.row else PLATE[0]) / 2 + 4
        color = computed(lambda: SKY if states[needed.name]() else WARM if spoken() == check.name else INK)
        # What is still in the way lies over what is not, where two run into one check together.
        over = computed(lambda: 0 if states[needed.name]() else 1)
        return [box(classes="wire", border_shape=lambda width, height: path, stroke=color, stroke_width=computed(lambda: 1.5 if states[needed.name]() else 3), z_index=over,
                    stroke_start=(start + 11) / length, stroke_end=1 - (PLATE[0] / 2 + 4) / length),
                box(classes="tip", background=color, z_index=over, offset_path=path, offset_distance=start, offset_rotate="reverse")]

    def lacking() -> list[str]:
        return [needed for needed in WEB[spoken()].needs if not states[needed]()]

    def answer() -> str:
        name = spoken()
        if states[name]():
            return "is done."
        if may[name]():
            return "may begin: all that it needs is done."
        needs = len(WEB[name].needs)
        return f"waits for {len(lacking())} of the {needs} it needs." if needs > 1 else "waits for the one it needs."

    counted = computed(lambda: [sum(states[name]() for name in WEB), sum(may[name]() and not states[name]() for name in WEB), sum(not may[name]() for name in WEB)])
    card = box(
        text(computed(lambda: spoken()), " ", computed(answer), font_size=19, font_weight=700, color=WARM, line_height=1.25),
        text(computed(lambda: "Not done:  " + ", ".join(lacking()) if lacking() else "Nothing is in the way."), font_size=13),
        text("It is all of them that count, and not any one. Click a check that may begin to do it; left alone, the clock does each at its minute.", classes="caption"),
        classes="lacking")
    wires = [wired(check, WEB[needed]) for check in WEB.values() for needed in check.needs]
    share = lambda minute: (middle(Check("", minute, 0))[0]) / WIDE
    return box(
        kit.well(wires, [plate(check) for check in WEB.values()], card, classes="web"),
        kit.timeline([(share(minute), name if minute < 1 else f"{name}, {minute}") for name, minute in CALLS.items()] + [share(minute) for minute in range(45, 0, -5)],
                     at=computed(lambda: share(min(FIRST - 0.5, max(0.0, now()))))),
        kit.legend([(INK, computed(lambda: f"{counted()[0]} done")), (box(classes="swatch", background=PAPER, stroke=INK, stroke_width=2), computed(lambda: f"{counted()[1]} may begin")),
                    (box(classes="swatch", background=PAPER, stroke=RULE, stroke_width=1), computed(lambda: f"{counted()[2]} wait"))], flex_direction="row", gap=22),
        gap=12)
