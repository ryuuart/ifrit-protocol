"""What a group is: things that are one picture before they meet what is beneath them."""

from functools import cache

from sigil import Image, kit
from sigil.compositor import layer, stack
from sigil.elements import Element, box, image, linear_gradient, paint, text
from sigil.signals import computed

from .daylight import berry, by_day, gaps, husk, leaf
from .husk import Husk
from .leaf import Leaf
from .look import INK, RED, pixel, shown, still
from .shot import NOON, cut, moment, pond

PAIR = 166, 128
OVERLAP = 70, 74                                # a place of the leaf, with the husk behind it


@cache
def husk_part() -> Image:
    return husk(PAIR, Husk((104, 12, 0), 43, tilt=8, turn=22))


@cache
def leaf_part() -> Image:
    return leaf(PAIR, Leaf((10, 104, 0), -24, 122, pitch=6, roll=14, droop=30, curl=8, seed=1))


def pair(together: dict, each: dict) -> Element:
    """The husk and a leaf before it, on paper with a line across it, with something said of the box that holds the two or of each of them."""
    def part(picture: Image) -> Element:
        return image(picture, width=PAIR[0], height=PAIR[1], position="absolute", inset=0, **each)

    # The paper is a thing in the box and not the box's own background, for what is cut at a box's edge is blended before it meets that.
    paper = box(position="absolute", inset=0, background=linear_gradient("to right", ("#cfe0e6", 0.5), ("#e8c9a0", 0.5)))
    return box(paper, box(part(husk_part()), part(leaf_part()), width=PAIR[0], height=PAIR[1], position="relative", **together),
               width=PAIR[0], height=PAIR[1], overflow="hidden", position="relative", flex_shrink=0)


def as_one() -> Element:
    def one(name: str, code: str, said: str, together: dict, each: dict, measured: bool = True) -> Element:
        *seen, _ = pixel(still(pair(together, each), *PAIR), *OVERLAP)
        tick = box(position="absolute", left=OVERLAP[0] - 5, top=OVERLAP[1] - 5, width=11, height=11, border=(1.5, "solid", RED)) if measured else None
        return kit.figure(box(pair(together, each), tick, position="relative", width=PAIR[0], height=PAIR[1]), label=name, code=code,
                          caption=said + (f" At the mark {', '.join(map(str, seen))}." if measured else ""))

    shadow = {"filter": "drop-shadow(-9px 6px 4px #000000c0)"}
    return kit.comparison(
        one("Whole", "box(husk, leaf)", "The leaf hides the husk.", {}, {}),
        one("Faded as one", "opacity=0.5", "One picture, seen through.", {"opacity": 0.5}, {}),
        one("Each faded", "on each", "The husk shows through the leaf.", {}, {"opacity": 0.5}),
        one("Multiplied as one", 'mix_blend_mode="multiply"', "They meet the paper once.", {"mix_blend_mode": "multiply"}, {}),
        one("Each multiplied", "on each", "And each other.", {}, {"mix_blend_mode": "multiply"}),
        one("Shadowed as one", 'filter="drop-shadow(…)"', "One outline, one shadow.", shadow, {}, False),
        one("Each shadowed", "on each", "The leaf's falls on the husk, for that is behind it.", {}, shadow, False), gap=19)


# From noon to night.

STEPS = 5


VIEW = 528, 252                                 # how much of the shot the two are of


@cache
def noon_and_night() -> tuple[Image, Image]:
    return tuple(cut(picture, 548, 112, *VIEW) for picture in (by_day(), moment()))


def dissolved(share, added: bool):
    noon, night = noon_and_night()
    return stack(layer(noon, opacity=1 - share), layer(night, opacity=share, blend_mode="plus-lighter" if added else "normal"))


def dissolve(time) -> Element:
    size = 176, 84

    def row_of(added: bool) -> list[Element]:
        shares = [place / (STEPS - 1) for place in range(STEPS)]
        whole = [pixel(still(dissolved(share, added), *VIEW), 200, 100)[3] / 255 for share in shares]
        return [*(box(shown(dissolved(share, added), *size), text(f"{amount:.0%}", classes="caption", color=RED if amount < 0.99 else None), gap=3) for share, amount in zip(shares, whole)),
                box(shown(computed(lambda: dissolved(0.5 - 0.5 * abs(2 - time() % 4) + 0.5, added)), *size), text("by the clock", classes="caption"), gap=3)]

    named = (("Two fades", "the night at\u00a0t, over the noon at\u00a01\u00a0−\u00a0t"), ("Added", 'layer(night, opacity=t, blend_mode="plus-lighter")'))
    return box(*(box(box(text(name, classes="label"), text(code, classes="caption"), gap=4), *row_of(place == 1), display="grid", grid_template_columns=f"1fr repeat({STEPS + 1}, {size[0]}px)", gap=10)
                 for place, (name, code) in enumerate(named)), gap=8)


# What rubs out.

WORN = 350, 176
HUNG = Husk((150, 5, 0), 64, tilt=-6, turn=14)


@cache
def behind_the_skin() -> Image:
    """The pond, and before it the berry that the husk is round."""
    x, y, _ = HUNG.berry()
    return still(stack(cut(pond(NOON), 300, 236, *WORN), berry(WORN, x, y, 0.30 * HUNG.half)), *WORN, fine=2)


def worn(held: bool) -> Element:
    """A husk before the pond, and what the winter takes from its skin."""
    def whole(picture: Image, **declared) -> Element:
        return image(picture, width=WORN[0], height=WORN[1], position="absolute", inset=0, **declared)

    # A paint that is a layer of the box and what it holds, which makes a group of them and nothing else.
    skin = box(whole(husk(WORN, HUNG)), whole(gaps(WORN, HUNG), mix_blend_mode="destination-out"), position="absolute", inset=0,
               **({"paint": [paint.layer(paint.box, paint.children)]} if held else {}))
    return box(box(whole(behind_the_skin()), skin, width=WORN[0], height=WORN[1], position="relative"), width=WORN[0], height=WORN[1])


def on_checker(element: Element, width: float, height: float) -> Element:
    """An element shown apart from the page, so that what goes through it stops here."""
    return shown(still(element, width, height, fine=2), width, height)


def rubbed() -> Element:
    return kit.comparison(
        kit.figure(on_checker(worn(True), *WORN), label="Held", code="paint=[paint.layer(paint.box, paint.children)]", caption="The skin is a group. Its gaps are taken from it alone, and the berry and the pond are seen."),
        kit.figure(on_checker(worn(False), *WORN), label="Not held", code='mix_blend_mode="destination-out"', caption="The same gaps go through the skin, the berry, the pond and the page."))


# What is past the edge of a box.

SPILL = 240, 156


def spilled(overflow: str) -> Element:
    width, height = 124, 124
    view = cut(moment(), 640, 88, 1.45 * 204, 1.45 * height)
    blade = {"width": width, "height": height, "border_radius": (0, 110, 0, 110)}
    return box(box(image(view, width=204, height=height, flex_shrink=0, margin_left=-40), **blade, overflow=overflow),
               box(**blade, position="absolute", left=58, top=16, border=(2, "solid", "#ffffff")),
               width=SPILL[0], height=SPILL[1], padding=(16, 58), flex_shrink=0, position="relative")


def cut_off() -> Element:
    return kit.comparison(*(kit.figure(on_checker(spilled(word), *SPILL), label=name, code=f'overflow="{word}"', caption=said) for word, name, said in (
        ("visible", "Past the edge", "The night is wider than the leaf it is held in."), ("hidden", "Cut", "By the leaf: a box with two of its corners round."))))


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

