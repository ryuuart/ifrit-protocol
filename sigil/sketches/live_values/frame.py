"""The lever frame laid flat: twelve levers that are pulled by the pointer or a key, and under each what it works."""

from math import cos, radians, sin

from sigil import Gradient, Graphics, kit, on_mount
from sigil.elements import Element, box, canvas, row, rule, text
from sigil.events import KeyboardEvent, PointerEvent
from sigil.motion import lerp
from sigil.signals import computed

from live_values.junction import KEYS, LEVERS, OVER, PAINT
from live_values.works import Works, key_of

INK, RED, ASH, HAIR, CELL = kit.PALETTE.foreground, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.rule, kit.PALETTE.cell
LEAN = 13                                       # the degrees a lever leans to each side
TALL, PIVOT, FLOOR = 148, 176, 150              # the lever over its pivot, and how far down that and the floor are
WIDE = 92
TRAVEL = 2 * TALL * 0.8 * sin(radians(LEAN))    # how far the hand of a person goes in a whole stroke

STYLESHEET = [
    rule(".slot", width=WIDE, gap=0, position="relative", border_radius=3, align_items="stretch"),
    rule(".slot.chosen", background="#e6e1d4"),
    rule(".plate", height=76, flex_shrink=0, padding=(8, 8, 0), gap=4, align_items="flex-start"),
    rule(".lever-number", font_size=20, font_weight=700, letter_spacing=-0.4, line_height="20px"),
    rule(".key", font_family=kit.MONO, font_size=10, line_height="14px", min_width=16, text_align="center", padding=(0, 4), border=(1, "solid", HAIR),
         border_radius=3, color=ASH),
    rule(".key.down", background=RED, color="white", border_color=RED),
    rule(".duty", font_size=10.5, font_weight=600, line_height="12px"),
    rule(".fitted", height=2, background=INK),
    rule(".told", padding=(6, 8), height=44, font_size=10.5, line_height="13px", color=ASH),
    rule(".told.held", color=RED, font_weight=600),
    rule(".state", padding=(4, 8, 8), font_family=kit.MONO, font_size=10.5, color=ASH),
    rule(".state.live", color=RED),
]


def lever(number: int):
    """A lever as it is seen from the side: a bright handle, the catch before it, and a shank in its colour down to the pivot."""
    paint = PAINT[LEVERS[number].works]

    def draw(pen: Graphics):
        middle = pen.width / 2
        pen.no_stroke()
        steel = Gradient.linear(middle - 5, 0, middle + 5, 0, [("#8d8b86", 0), ("#f7f6f2", 0.3), ("#b9b7b1", 0.55), ("#5f5d59", 1)])
        pen.fill(steel)
        pen.rect(middle - 3.4, 2, 6.8, 46, 3.4)
        pen.fill("#8d8b86")
        pen.rect(middle + 6.5, 14, 2.6, 30, 1.3)            # the catch, squeezed against the handle to lift its block
        pen.rect(middle + 1, 40, 8, 3, 1)
        pen.fill(paint)
        pen.polygon([(middle - 4, 46), (middle + 4, 46), (middle + 6.5, TALL), (middle - 6.5, TALL)])
        if LEVERS[number].works == "spare":
            pen.no_fill()
            pen.stroke(kit.PALETTE.sky)
            pen.stroke_width(1)
            pen.polygon([(middle - 4, 46), (middle + 4, 46), (middle + 6.5, TALL), (middle - 6.5, TALL)])
        pen.no_stroke()
        pen.fill("#c9a24a")
        pen.rect(middle - 4.2, 66, 8.4, 12, 1)              # its brass number plate

    return draw


def quadrant(pen: Graphics):
    """The floor, the slot in it with its two notches, and the pivot under it."""
    middle = pen.width / 2
    reach = FLOOR - PIVOT
    pen.no_stroke()
    pen.fill(CELL)
    pen.rect(0, FLOOR, pen.width, pen.height - FLOOR)
    pen.stroke(INK)
    pen.stroke_width(2.4)
    half = -reach * sin(radians(LEAN)) + 9
    pen.line(0, FLOOR, middle - half, FLOOR)
    pen.line(middle + half, FLOOR, pen.width, FLOOR)
    pen.no_fill()
    pen.stroke_width(1)
    for side in (-1, 1):
        x, y = middle + side * -reach * sin(radians(LEAN)), PIVOT + reach * cos(radians(LEAN))
        pen.line(x - 6, y - 6, x + 6, y - 6)
    pen.stroke_width(1.2)
    pen.circle(middle, PIVOT, 4.5)


def worked(works: Works, number: int):
    """What the lever works, small: an arm on its post, a pair of blades, a bolt."""
    kind = LEVERS[number].works

    def draw(pen: Graphics):
        spoken = works.pulled() == number
        color = RED if spoken else INK
        pen.stroke_linecap("round")
        if kind in ("stop", "distant"):
            pen.translate(58, 24)
            pen.stroke(INK)
            pen.stroke_width(2.4)
            pen.line(0, -8, 0, 30)
            pen.rotate(radians(works.arm[number]()))
            pen.no_stroke()
            pen.fill(color)
            notch = 6 if kind == "distant" else 0
            pen.polygon([(4, -4.5), (-38, -4.5), (-38 + notch, 0), (-38, 4.5), (4, 4.5)])
            pen.fill(kit.PALETTE.background)
            if kind == "distant":
                pen.polygon([(-27, -4.5), (-24, -4.5), (-18, 0), (-24, 4.5), (-27, 4.5), (-21, 0)])
            else:
                pen.rect(-29, -4.5, 4, 9)
        elif kind == "points":
            moved = works.blades[number]()
            pen.stroke(INK)
            pen.stroke_width(2.4)
            for y in (12, 34):
                pen.line(8, y, 84, y)
            pen.no_fill()
            pen.bezier(38, 12, 54, 13, 66, 18, 84, 27)
            pen.bezier(38, 34, 54, 35, 66, 40, 84, 49)
            pen.stroke(color)
            pen.stroke_width(2.8)
            pen.line(12, 16.5 - 4.5 * moved, 38, 13)
            pen.line(12, 34 - 4.5 * moved, 38, 33.5)
        elif kind == "bolt":
            put = works.stroke[number]()
            pen.stroke(INK)
            pen.stroke_width(2)
            pen.no_fill()
            pen.rect(46, 14, 10, 22)
            pen.line(51, 14, 51, 20)
            pen.line(51, 30, 51, 36)
            pen.stroke(color)
            pen.stroke_width(6)
            pen.line(12 + 14 * put, 25, 38 + 14 * put, 25)
        else:
            pen.stroke(HAIR)
            pen.stroke_width(1.5)
            pen.line(30, 25, 62, 25)

    return draw


def state(works: Works, number: int) -> str:
    if number in works.told:
        return works.told[number]()
    if LEVERS[number].works == "spare":
        return "\N{EM DASH}"
    stands = works.stands[number]()
    return "moving" if stands is None else "over" if stands is OVER else "normal"


def slot(works: Works, number: int) -> Element:
    def says() -> str:
        stands = works.stands[number]()
        return works.held[number]() or ("on its way" if stands is None else "may go back" if stands is OVER else "may be pulled") if duty.works != "spare" else "works nothing"

    duty, node = LEVERS[number], works.stroke[number]
    spoken = computed(lambda: works.pulled() == number)
    begun, start = [0.0], [0.0]

    def down(event: PointerEvent):
        event.set_pointer_capture()
        begun[0], start[0] = event.x, node.peek()

    def move(event: PointerEvent):
        if event.has_pointer_capture() and abs(event.x - begun[0]) > 3:
            works.drag(number, start[0] + (event.x - begun[0]) / TRAVEL)

    def up(event: PointerEvent):
        if works.levers[number].dragged is not None:
            works.let_go(number)
        elif event.has_pointer_capture() and abs(event.x - begun[0]) <= 3:
            works.press(number)

    name = text(duty.name, classes="duty")
    fitted = box(classes="fitted", width=0)
    down_now = computed(lambda: number in works.keys_down())

    @on_mount
    def fit():
        # The rule is as long as the longest line of its name, which the layout alone knows.
        fitted.width = max(line.width for line in name.text.lines)

    return box(
        box(row(text(str(number), classes="lever-number", color=computed(lambda: RED if spoken() else INK)),
                text(key_of(number), classes=["key", {"down": down_now}]), justify_content="space-between", align_items="center", width="100%"),
            name, fitted, classes="plate"),
        box(canvas(quadrant, position="absolute", inset=0),
            box(position="absolute", left=8, top=computed(lambda: FLOOR - 4 - 120 * node()), width=4, height=computed(lambda: 120 * node()),
                background=computed(lambda: RED if spoken() else HAIR)),
            canvas(lever(number), position="absolute", left=(WIDE - 24) / 2, top=PIVOT - TALL, width=24, height=TALL, transform_origin="50% 100%",
                   rotate=computed(lambda: radians(lerp(-LEAN, LEAN, works.lean[number]())))),
            position="relative", height=196, overflow="hidden"),
        canvas(worked(works, number), height=62),
        text(computed(lambda: state(works, number)), classes=["state", {"live": spoken}]),
        text(computed(says), classes=["told", {"held": computed(lambda: works.refused() == number)}]),
        classes=["slot", {"chosen": computed(lambda: works.meant()[0] == number)}], on_pointer_down=down, on_pointer_move=move, on_pointer_up=up,
        on_pointer_enter=lambda: works.chosen.set(number), on_pointer_leave=lambda: works.chosen.set(None),
    )


def frame(works: Works) -> Element:
    """The twelve in a row. A key takes hold of its lever as it goes down and lets go of it as it comes up."""
    def key_down(event: KeyboardEvent):
        number = KEYS.get(event.key)
        if number:
            works.keys_down.set((*works.keys_down(), number))
            works.press(number)

    def key_up(event: KeyboardEvent):
        number = KEYS.get(event.key)
        if number:
            works.keys_down.set(tuple(each for each in works.keys_down() if each != number))
            works.let_go(number)

    return row(*(slot(works, number) for number in LEVERS), justify_content="space-between", on_key_down=key_down, on_key_up=key_up)
