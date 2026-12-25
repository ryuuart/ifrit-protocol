"""Colours as values.

A colour anywhere in this package is CSS colour text (``"#efb87e"``,
``"rebeccapurple"``, ``"oklch(70% 0.1 200)"``) or three or four numbers
from 0 to 1: red, green, blue and an alpha that is not premultiplied. The
functions here turn either into numbers, mix them, blend one with another
and write them back as text a style property takes. A number past either end is refused, since a
colour written from 0 to 255 would be white: ``"rgb(230 212 173)"`` is how
CSS writes one.
"""

from __future__ import annotations

import re
from typing import Literal, Sequence, get_args

from ._native import parse_color

__all__ = ["Color", "rgba", "with_alpha", "mix", "blend", "css"]

Color = str | Sequence[float]

# One value of several in CSS text: a name, or a function with what its brackets hold.
_PART = re.compile(r"[^\s()]+(?:\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))?")


def parts(text: str) -> list[str]:
    """The values CSS text states one after the other, a function such as ``rgb(1 2 3)`` whole."""
    return _PART.findall(text)


# How far past an end a number is still taken as that end: what arithmetic
# on numbers from 0 to 1 may leave them by, and no level of colour shows.
_ROUNDING = 1e-4


def in_range(name: str, numbers: Sequence[float]) -> tuple[float, ...]:
    """A colour's numbers, each from 0 to 1, or a refusal of one that is not, naming what was given it."""
    for number in numbers:
        if not -_ROUNDING <= number <= 1.0 + _ROUNDING:
            written = tuple(numbers)
            hint = (f": a colour from 0 to 255 is CSS text, such as 'rgb({' '.join(f'{part:g}' for part in written[:3])})'"
                    if len(written) in (3, 4) and all(0 <= part <= 255 for part in written) else "")
            raise ValueError(f"{name} takes a colour's numbers from 0 to 1, not {written if hint else number}{hint}")
    return tuple(min(max(float(number), 0.0), 1.0) for number in numbers)


def rgba(color: Color) -> tuple[float, float, float, float]:
    """Red, green, blue and straight alpha, each from 0 to 1."""
    if isinstance(color, str):
        return parse_color(color)
    values = in_range("a colour", tuple(float(value) for value in color))
    if len(values) == 3:
        return (*values, 1.0)
    if len(values) == 4:
        return values
    raise ValueError(f"a colour has three or four numbers, not {len(values)}")


def with_alpha(color: Color, alpha: float) -> tuple[float, float, float, float]:
    """The colour at another opacity."""
    red, green, blue, _ = rgba(color)
    return (red, green, blue, *in_range("'alpha'", (float(alpha),)))


def _linear(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def _encoded(channel: float) -> float:
    channel = min(max(channel, 0.0), 1.0)
    return channel * 12.92 if channel <= 0.0031308 else 1.055 * channel ** (1 / 2.4) - 0.055


def _to_oklab(red: float, green: float, blue: float) -> tuple[float, float, float]:
    red, green, blue = _linear(red), _linear(green), _linear(blue)
    long = (0.4122214708 * red + 0.5363325363 * green + 0.0514459929 * blue) ** (1 / 3)
    medium = (0.2119034982 * red + 0.6806995451 * green + 0.1073969566 * blue) ** (1 / 3)
    short = (0.0883024619 * red + 0.2817188376 * green + 0.6299787005 * blue) ** (1 / 3)
    return (
        0.2104542553 * long + 0.7936177850 * medium - 0.0040720468 * short,
        1.9779984951 * long - 2.4285922050 * medium + 0.4505937099 * short,
        0.0259040371 * long + 0.7827717662 * medium - 0.8086757660 * short,
    )


def _from_oklab(lightness: float, redness: float, yellowness: float) -> tuple[float, float, float]:
    long = (lightness + 0.3963377774 * redness + 0.2158037573 * yellowness) ** 3
    medium = (lightness - 0.1055613458 * redness - 0.0638541728 * yellowness) ** 3
    short = (lightness - 0.0894841775 * redness - 1.2914855480 * yellowness) ** 3
    return (
        _encoded(4.0767416621 * long - 3.3077115913 * medium + 0.2309699292 * short),
        _encoded(-1.2684380046 * long + 2.6097574011 * medium - 0.3413193965 * short),
        _encoded(-0.0041960863 * long - 0.7034186147 * medium + 1.7076147010 * short),
    )


def mix(start: Color, end: Color, amount: float,
        space: Literal["oklab", "srgb-linear", "srgb"] = "oklab") -> tuple[float, float, float, float]:
    """The colour ``amount`` of the way from ``start`` to ``end``, in a space by the name CSS has for it.

    In ``"oklab"`` the way between two colours keeps an even lightness, so
    a blue and a yellow meet in a grey that is as light as both; in
    ``"srgb-linear"`` the light of the two is mixed, as two lamps on one
    wall are; in ``"srgb"`` the encoded channels are mixed as they are,
    which is what most image editors do and is darker in the middle. An ``amount`` past
    either end, as a spring overshoots, carries the colour on as far as
    its channels go.

    As CSS has it, each colour counts by how opaque it is, so red halfway
    to ``"transparent"`` is red seen half through.
    """
    if space not in _SPACES:
        raise ValueError(f"{space!r} is not a space colours mix in: use oklab, srgb-linear or srgb")
    into, out = _SPACES[space]
    first, second = rgba(start), rgba(end)
    alpha = first[3] + (second[3] - first[3]) * amount
    channels = [one * first[3] + (other * second[3] - one * first[3]) * amount
                for one, other in zip(into(*first[:3]), into(*second[:3]))]
    if alpha > 0.0:
        channels = [channel / alpha for channel in channels]
    return (*out(*channels), min(max(alpha, 0.0), 1.0))


#: The way into each space colours mix in from encoded channels, and the way back.
_SPACES = {
    "oklab": (_to_oklab, _from_oklab),
    "srgb-linear": (lambda *encoded: tuple(map(_linear, encoded)), lambda *linear: tuple(map(_encoded, linear))),
    "srgb": (lambda *encoded: encoded, lambda *mixed: tuple(min(max(channel, 0.0), 1.0) for channel in mixed)),
}


def _hard_light(under: float, over: float) -> float:
    return 2.0 * under * over if over <= 0.5 else under + (2.0 * over - 1.0) * (1.0 - under)


def _color_dodge(under: float, over: float) -> float:
    if under == 0.0:
        return 0.0
    return min(under / (1.0 - over), 1.0) if over < 1.0 else 1.0


def _color_burn(under: float, over: float) -> float:
    if under == 1.0:
        return 1.0
    return 1.0 - min((1.0 - under) / over, 1.0) if over > 0.0 else 0.0


def _soft_light(under: float, over: float) -> float:
    if over <= 0.5:
        return under - (1.0 - 2.0 * over) * under * (1.0 - under)
    raised = ((16.0 * under - 12.0) * under + 4.0) * under if under <= 0.25 else under ** 0.5
    return under + (2.0 * over - 1.0) * (raised - under)


# What a channel comes to, by the backdrop's and the source's.
_BY_CHANNEL = {
    "normal": lambda under, over: over,
    "multiply": lambda under, over: under * over,
    "screen": lambda under, over: under + over - under * over,
    "overlay": lambda under, over: _hard_light(over, under),
    "darken": min,
    "lighten": max,
    "color-dodge": _color_dodge,
    "color-burn": _color_burn,
    "hard-light": _hard_light,
    "soft-light": _soft_light,
    "difference": lambda under, over: abs(under - over),
    "exclusion": lambda under, over: under + over - 2.0 * under * over,
}


def _luminosity(channels: Sequence[float]) -> float:
    return 0.3 * channels[0] + 0.59 * channels[1] + 0.11 * channels[2]


def _spread(channels: Sequence[float]) -> float:
    return max(channels) - min(channels)


def _saturated(channels: Sequence[float], spread: float) -> list[float]:
    """The channels with their least at 0 and their greatest at ``spread``."""
    least, own = min(channels), _spread(channels)
    return [(channel - least) * spread / own if own else 0.0 for channel in channels]


def _lit(channels: Sequence[float], luminosity: float) -> list[float]:
    """The channels at another luminosity, those that leave the range drawn in toward it."""
    carried = luminosity - _luminosity(channels)
    moved = [channel + carried for channel in channels]
    least, greatest = min(moved), max(moved)
    if least < 0.0:
        moved = [luminosity + (channel - luminosity) * luminosity / (luminosity - least) for channel in moved]
    if greatest > 1.0:
        moved = [luminosity + (channel - luminosity) * (1.0 - luminosity) / (greatest - luminosity)
                 for channel in moved]
    return moved


# What all three channels come to, where each depends on the others.
_BY_COLOR = {
    "hue": lambda under, over: _lit(_saturated(over, _spread(under)), _luminosity(under)),
    "saturation": lambda under, over: _lit(_saturated(under, _spread(over)), _luminosity(under)),
    "color": lambda under, over: _lit(over, _luminosity(under)),
    "luminosity": lambda under, over: _lit(under, _luminosity(over)),
}

_Mode = Literal["normal", "multiply", "screen", "overlay", "darken", "lighten", "color-dodge", "color-burn",
                "hard-light", "soft-light", "difference", "exclusion", "hue", "saturation", "color", "luminosity",
                "plus-lighter"]


def blend(backdrop: Color, source: Color, mode: _Mode = "normal") -> tuple[float, float, float, float]:
    """The colour that ``source`` painted over ``backdrop`` shows, the two blended by ``mode``.

    The modes are those of CSS's ``mix-blend-mode``, ``"plus-lighter"``, which
    sums the two, among them, as a layer of a graphics takes them. As there,
    the encoded channels are what is blended, and the alpha of ``source`` is
    how much of it there is: ``blend(ink, with_alpha(flash, 0.5), "screen")``
    is an opaque ink half way to ``flash`` screened onto it.

    ``"multiply"`` only darkens. ``"color-dodge"`` is what multiplies a
    channel by more than one: over a ``source`` channel of ``1 - 1 / 1.45``
    it is 1.45 times as much, and never more than full.
    """
    (*under, held), (*over, opacity) = rgba(backdrop), rgba(source)
    if mode == "plus-lighter":
        alpha = min(held + opacity, 1.0)
        painted = [one * held + other * opacity for one, other in zip(under, over)]
    else:
        if mode in _BY_CHANNEL:
            met = map(_BY_CHANNEL[mode], under, over)
        elif mode in _BY_COLOR:
            met = _BY_COLOR[mode](under, over)
        else:
            raise ValueError(f"{mode!r} is not how one colour blends with another: use one of "
                             f"{', '.join(get_args(_Mode))}")
        alpha = opacity + held * (1.0 - opacity)
        # The source is blended only as far as there is a backdrop to blend with.
        painted = [opacity * (other + (blended - other) * held) + (1.0 - opacity) * held * one
                   for one, other, blended in zip(under, over, met)]
    if alpha == 0.0:
        return (0.0, 0.0, 0.0, 0.0)
    red, green, blue = (min(max(channel / alpha, 0.0), 1.0) for channel in painted)
    return (red, green, blue, alpha)


def css(color: Color) -> str:
    """The colour as text a style property takes."""
    if isinstance(color, str):
        return color
    red, green, blue, alpha = rgba(color)
    channels = (round(min(max(value, 0.0), 1.0) * 255) for value in (red, green, blue, alpha))
    return "#" + "".join(f"{channel:02x}" for channel in channels)
