"""What a group is: things that are one picture before they meet what is beneath them."""

from functools import cache

from sigil import Image, filters, kit
from sigil.compositor import layer, stack
from sigil.elements import Element, box, image, linear_gradient, paint, text
from sigil.signals import computed

from .look import INK, RED, pixel, shown, still
from .shot import TALL, by_day, cut, lamp, of_her, pen, towers

PAIR = 166, 128
DRAWN = 194, 150                                # the size the two are placed on
OVERLAP = 60, 50                                # her forehead, where the lamp is behind her


@cache
def her_part() -> Image:
    drawing = pen(*PAIR)
    drawing.scale(PAIR[0] / DRAWN[0])
    drawing.image(of_her(796, 36, 300, 240, fine=2), 34, 14, 170, 136)
    return still(drawing, *PAIR, fine=2)


@cache
def lamp_part() -> Image:
    drawing = pen(*PAIR)
    drawing.scale(PAIR[0] / DRAWN[0])
    # It is out, so that its cloth has a colour of its own.
    drawing.image(filters.css(cut(lamp(), 150, 250, 230, 340, 2, tall=TALL), "brightness(0.72) saturate(1.5)"), 6, 6, 108, 160)
    return still(drawing, *PAIR, fine=2)


def pair(together: dict, each: dict) -> Element:
    """The lamp and her before it, on paper with a line across it, with something said of the box that holds the two or of each of them."""
    def part(picture: Image) -> Element:
        return image(picture, width=PAIR[0], height=PAIR[1], position="absolute", inset=0, **each)

    # The paper is a thing in the box and not the box's own background, for what is cut at a box's edge is blended before it meets that.
    paper = box(position="absolute", inset=0, background=linear_gradient("to right", ("#cfe0e6", 0.5), ("#e8c9a0", 0.5)))
    return box(paper, box(part(lamp_part()), part(her_part()), width=PAIR[0], height=PAIR[1], position="relative", **together),
               width=PAIR[0], height=PAIR[1], overflow="hidden", position="relative", flex_shrink=0)


def as_one() -> Element:
    def one(name: str, code: str, said: str, together: dict, each: dict, measured: bool = True) -> Element:
        *seen, _ = pixel(still(pair(together, each), *PAIR), *OVERLAP)
        tick = box(position="absolute", left=OVERLAP[0] - 5, top=OVERLAP[1] - 5, width=11, height=11, border=(1.5, "solid", RED)) if measured else None
        return kit.figure(box(pair(together, each), tick, position="relative", width=PAIR[0], height=PAIR[1]), label=name, code=code,
                          caption=said + (f" At the mark {', '.join(map(str, seen))}." if measured else ""))

    shadow = {"filter": "drop-shadow(-9px 6px 4px #000000c0)"}
    return kit.comparison(
        one("Whole", "box(lamp, her)", "She hides the lamp.", {}, {}),
        one("Faded as one", "opacity=0.5", "One picture, seen through.", {"opacity": 0.5}, {}),
        one("Each faded", "on each", "The lamp shows through her.", {}, {"opacity": 0.5}),
        one("Multiplied as one", 'mix_blend_mode="multiply"', "They meet the paper once.", {"mix_blend_mode": "multiply"}, {}),
        one("Each multiplied", "on each", "And each other.", {}, {"mix_blend_mode": "multiply"}),
        one("Shadowed as one", 'filter="drop-shadow(…)"', "One outline, one shadow.", shadow, {}, False),
        one("Each shadowed", "on each", "Hers falls on the lamp, which is behind her.", {}, shadow, False), gap=19)


# From noon to night.

STEPS = 5


@cache
def noon_and_night() -> tuple[Image, Image]:
    return tuple(cut(picture, 250, 60, 2.4 * 176, 2.4 * 84) for picture in (by_day(), towers()))


def dissolved(share, added: bool):
    noon, night = noon_and_night()
    return stack(layer(noon, opacity=1 - share), layer(night, opacity=share, blend_mode="plus-lighter" if added else "normal"))


def dissolve(time) -> Element:
    size = 176, 84

    def row_of(added: bool) -> list[Element]:
        shares = [place / (STEPS - 1) for place in range(STEPS)]
        whole = [pixel(still(dissolved(share, added), 422, 202), 200, 100)[3] / 255 for share in shares]
        return [*(box(shown(dissolved(share, added), *size), text(f"{amount:.0%}", classes="caption", color=RED if amount < 0.99 else None), gap=3) for share, amount in zip(shares, whole)),
                box(shown(computed(lambda: dissolved(0.5 - 0.5 * abs(2 - time() % 4) + 0.5, added)), *size), text("by the clock", classes="caption"), gap=3)]

    named = (("Two fades", "the night at\u00a0t, over the noon at\u00a01\u00a0−\u00a0t"), ("Added", 'layer(night, opacity=t, blend_mode="plus-lighter")'))
    return box(*(box(box(text(name, classes="label"), text(code, classes="caption"), gap=4), *row_of(place == 1), display="grid", grid_template_columns=f"1fr repeat({STEPS + 1}, {size[0]}px)", gap=10)
                 for place, (name, code) in enumerate(named)), gap=8)


# What rubs out.

WIPED = 350, 176


@cache
def hand() -> Image:
    """Where a hand went over the pane, three times from left to right."""
    drawing = pen(*WIPED)
    drawing.no_fill()
    drawing.stroke("black")
    drawing.stroke_linecap("round")
    for finger, (down, wide) in enumerate(((58, 26), (82, 30), (106, 28), (127, 20))):
        drawing.stroke_width(wide)
        drawing.bezier(62 + 7 * finger, down + 14, 130, down - 26, 220, down - 22, 288 - 6 * finger, down + 6)
    return still(stack(drawing).blurred(2.2), *WIPED)


def misted(held: bool) -> Element:
    """A street behind a misted pane, and a hand that takes the mist away."""
    window = image(cut(towers(), 330, 200, 1.5 * WIPED[0], 1.5 * WIPED[1]), width=WIPED[0], height=WIPED[1], position="absolute", inset=0)
    # A paint that is a layer of the box and what it holds, which makes a group of them and nothing else.
    mist = box(image(hand(), width=WIPED[0], height=WIPED[1], mix_blend_mode="destination-out"), position="absolute", inset=0, background="#aebccbd0",
               **({"paint": [paint.layer(paint.box, paint.children)]} if held else {}))
    return box(box(window, mist, width=WIPED[0], height=WIPED[1], position="relative"), width=WIPED[0], height=WIPED[1])


def on_checker(element: Element, width: float, height: float) -> Element:
    """An element shown apart from the page, so that what goes through it stops here."""
    return shown(still(element, width, height, fine=2), width, height)


def rubbed() -> Element:
    return kit.comparison(
        kit.figure(on_checker(misted(True), *WIPED), label="Held", code="paint=[paint.layer(paint.box, paint.children)]", caption="The mist is a group. The hand takes from it what it covers, and the street is seen."),
        kit.figure(on_checker(misted(False), *WIPED), label="Not held", code='mix_blend_mode="destination-out"', caption="The same hand goes through the mist, the street and the page."))


# What is past the edge of a box.

SPILL = 240, 156


def spilled(overflow: str) -> Element:
    width, height = 112, 128
    view = cut(towers(), 330, 200, 1.5 * 200, 1.5 * height)
    arch = {"width": width, "height": height, "border_radius": (56, 56, 0, 0)}
    return box(box(image(view, width=200, height=height, flex_shrink=0, margin_left=-44), **arch, overflow=overflow),
               box(**arch, position="absolute", left=64, top=14, border=(2, "solid", "#ffffff")),
               width=SPILL[0], height=SPILL[1], padding=(14, 64), flex_shrink=0, position="relative")


def cut_off() -> Element:
    return kit.comparison(*(kit.figure(on_checker(spilled(word), *SPILL), label=name, code=f'overflow="{word}"', caption=said) for word, name, said in (
        ("visible", "Past the pane", "The street is wider than the arch it is held in."), ("hidden", "Cut", "By the arch, for its corners are round."))))


# What makes a group.

BENEATH, HELD = "#40a0c0", "#c04040"
SAID = (("opacity=1", {"opacity": 1}, False), ("opacity=0.999", {"opacity": 0.999}, True), ('overflow="hidden"', {"overflow": "hidden"}, False),
        ('filter="blur(0px)"', {"filter": "blur(0px)"}, True), ("mask_image, all black", {"mask_image": linear_gradient("black", "black")}, True),
        ('rotate="0.01deg"', {"rotate": "0.01deg"}, True), ("z_index=1", {"z_index": 1, "position": "relative"}, True), ('mix_blend_mode="darken"', {"mix_blend_mode": "darken"}, True))


def who_parts() -> Element:
    """A multiply in a box, and what is said of that box: does the multiply meet the page, or stop at the box? Read from a picture of each."""
    rows, differ = [], []
    for place, (code, said, in_css) in enumerate(SAID):
        held = box(box(box(width=40, height=20, background=HELD, mix_blend_mode="multiply"), width=40, height=20, **said), width=40, height=20, background=BENEATH)
        *seen, _ = pixel(still(held, 40, 20), 20, 10)
        # Where the multiply met the page its red has lost to the blue beneath. Alone it is as red as it was.
        parted = seen[0] > 100 or code.startswith("mix") and seen[0] > 60
        if parted != in_css:
            differ.append(place)
        color = RED if parted != in_css else INK
        rows.append((text(code, font_family=kit.MONO, font_size=11, color=color), box(width=40, height=15, background="rgb({}, {}, {})".format(*seen)),
                     text("stops at the box" if parted else "meets the page", color=color), text("stops" if in_css else "meets", color=color)))
    return box(kit.table(rows, heads=("said of the box", "", "the multiply in it", "in a browser"), left=[2, 3], grid_template_columns="1fr 54px 120px 90px"),
               text("What is cut at the edge of a box is one picture before it meets even the background of that box.", classes="caption"), gap=8)

