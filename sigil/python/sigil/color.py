"""Colours as values.

A colour anywhere in this package is CSS colour text (``"#efb87e"``,
``"rebeccapurple"``, ``"oklch(70% 0.1 200)"``) or three or four numbers
from 0 to 1: red, green, blue and an alpha that is not premultiplied. The
functions here turn either into numbers, mix them, and write them back as
text a style property takes. A number past either end is refused, since a
colour written from 0 to 255 would be white: ``"rgb(230 212 173)"`` is how
CSS writes one.
"""

from __future__ import annotations

from typing import Sequence

from ._native import parse_color

__all__ = ["Color", "rgba", "with_alpha", "mix", "css"]

Color = str | Sequence[float]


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


def _from_oklab(lightness: float, a: float, b: float) -> tuple[float, float, float]:
    long = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
    medium = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
    short = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        _encoded(4.0767416621 * long - 3.3077115913 * medium + 0.2309699292 * short),
        _encoded(-1.2684380046 * long + 2.6097574011 * medium - 0.3413193965 * short),
        _encoded(-0.0041960863 * long - 0.7034186147 * medium + 1.7076147010 * short),
    )


def mix(start: Color, end: Color, amount: float, space: str = "oklab") -> tuple[float, float, float, float]:
    """The colour ``amount`` of the way from ``start`` to ``end``.

    In ``"oklab"`` the way between two colours keeps an even lightness, so
    a blue and a yellow meet in a grey that is as light as both; in
    ``"srgb"`` the encoded channels are mixed as they are, which is what
    most image editors do and is darker in the middle. An ``amount`` past
    either end, as a spring overshoots, carries the colour on as far as
    its channels go.
    """
    first, second = rgba(start), rgba(end)
    alpha = min(max(first[3] + (second[3] - first[3]) * amount, 0.0), 1.0)
    if space == "srgb":
        return (*(min(max(a + (b - a) * amount, 0.0), 1.0) for a, b in zip(first[:3], second[:3])), alpha)
    if space != "oklab":
        raise ValueError(f"'{space}' is not a space colours mix in: use oklab or srgb")
    lab = (a + (b - a) * amount for a, b in zip(_to_oklab(*first[:3]), _to_oklab(*second[:3])))
    return (*_from_oklab(*lab), alpha)


def css(color: Color) -> str:
    """The colour as text a style property takes."""
    if isinstance(color, str):
        return color
    red, green, blue, alpha = rgba(color)
    channels = (round(min(max(value, 0.0), 1.0) * 255) for value in (red, green, blue, alpha))
    return "#" + "".join(f"{channel:02x}" for channel in channels)
