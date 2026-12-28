"""The eight strips standing apart, each on the ground that its kind is judged on, and a table read from them, top first."""

from collections.abc import Callable

from sigil import kit
from sigil.compositor import Layer
from sigil.elements import Element, box, image, text
from sigil.signals import Signal, computed

from .look import CHECKER
from .shot import MOMENT, alone, cut, matte_of, place_of, strips

PART = 372, 0, 860, 600                         # what is shown of each strip: the part of the shot that is round the lantern
SMALL = 0.40                                    # of its size there
STEP = 158                                      # from one sheet to the next
WITHOUT = {"night": "a lantern on nothing", "water": "it hangs in the air", "spray": "a lantern that grew on no stem", "net": "its cage throws nothing on the leaves",
           "dew": "a dry night", "lantern": "lit leaves, and no cause", "sparks": "a lamp, and not a fire", "glow": "a flame that lights no air"}


def ground_of(strip: Layer):
    """Light is judged on black, pigment on white, and what covers on a checkerboard."""
    return {"plus-lighter": "#000000", "screen": "#000000", "multiply": "#ffffff"}.get(strip.blend_mode, CHECKER)


def standing(out: Signal[frozenset], toggle: Callable[[str], Callable]) -> Element:
    wide, high = PART[2] * SMALL, PART[3] * SMALL

    def sheet(index: int, name: str, strip: Layer) -> Element:
        gone = computed(lambda: name in out())
        return box(
            box(image(cut(alone(name), *PART), width=wide, height=high),
                width=wide, height=high, background=ground_of(strip), scale_x=0.43, skew_y="-9deg", transform_origin="0 0",
                border=(1, "solid", "#ffffff"), opacity=computed(lambda: 0.12 if gone() else 1.0), transition="opacity 0.3s"),
            box(text(str(index + 1), classes="index", background="#ffffff", color="#000000"), text(name, font_size=11.5, font_weight=600, color="#ffffff"),
                position="absolute", left=0, top=high + 8, flex_direction="row", gap=6, align_items="baseline"),
            position="absolute", left=22 + STEP * index, top=66, on_click=toggle(name))

    return kit.well(*(sheet(index, *each) for index, each in enumerate(strips(MOMENT).items())), dark=True, height=340, position="relative", overflow="hidden")


COLUMNS = "26px 74px 112px 66px 200px 196px 92px 78px 1fr"


def read(out: Signal[frozenset], toggle: Callable[[str], Callable]) -> Element:
    """Every cell is read from the layer it speaks of, but for the last, and but for one word: a layer that says no matte and covers in part is its own."""
    def line(index: int, name: str, strip: Layer) -> Element:
        place, matte = place_of(strip), matte_of(strip)
        across, _, _, down, _, y = place.coefficients
        where = "as it was drawn" if across == down == 1 else f"scale {across:g}, {down:g} about y {y / (1 - down):.0f}"
        cells = str(index + 1), name, strip.blend_mode, f"{strip.opacity:g}", where, *(matte or ("its own coverage" if strip.blend_mode == "normal" and index else "none", "", "")), WITHOUT[name]
        return box(*(text(cell, classes=f"cell_{place}") for place, cell in enumerate(cells)), classes=["strip_row", {"out": computed(lambda: name in out())}],
                   grid_template_columns=COLUMNS, on_click=toggle(name))

    heads = box(*(text(word) for word in ("", "strip", "blend_mode", "opacity", "place", "matte", "read by", "and", "without it")), classes="strip_heads",
                grid_template_columns=COLUMNS)
    return box(heads, *(line(index, *each) for index, each in reversed(list(enumerate(strips(MOMENT).items())))))
