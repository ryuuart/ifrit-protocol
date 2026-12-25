"""What the calls that make elements are given beside their declarations, and the keywords each of them gathers.

A type here says what a value is for, and is no more held to it than a
declaration given in a call is: every keyword takes what a dictionary spread
into the call may hold.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, TypeAlias, TypedDict

from sigil.signals import Readable
from ._declared import Declarations, ImageDeclarations, TextDeclarations
from .handlers import Handlers
from .paint import Step
from .span import Span
from .stylesheet import Rule, Stylesheet

if TYPE_CHECKING:
    #: What a text is made of.
    Words: TypeAlias = "Span | str | float | None | Readable[Any] | Iterable[Words]"
    #: Rules and stylesheets in order, with a signal or a computed for those that come and go.
    Styles: TypeAlias = "Stylesheet | Rule | None | Readable[Any] | Iterable[Styles]"
else:
    # Each names itself, which nothing but a type checker works out.
    Words = Styles = Any

__all__ = ["BoxKeywords", "Classes", "ImageKeywords", "PieceKeywords", "Steps", "Styles", "TextKeywords", "Words"]

_Class: TypeAlias = str | Readable[Any] | Mapping[str, object]
#: Class names: in one text, one by one, or by a condition for each.
Classes: TypeAlias = _Class | Iterable[_Class] | None
#: A step an element is painted by, or a list of them.
Steps: TypeAlias = Step | Sequence[Step] | None


class _Beside(Handlers, total=False):
    stylesheet: Styles | object
    layout: object


class BoxKeywords(Declarations, _Beside, total=False):
    """What a box, a row, a grid and a canvas gather of their keywords."""


class TextKeywords(TextDeclarations, _Beside, total=False):
    """What a text gathers of its keywords."""


class ImageKeywords(ImageDeclarations, _Beside, total=False):
    """What an image gathers of its keywords."""


class PieceKeywords(BoxKeywords, total=False):
    """What a function gathers that hands every keyword on to a box, those a box names itself among them."""

    key: Hashable | object
    classes: Classes | object
    paint: Steps | object
