"""Print finishing: a sheet of paper that is printed, stamped with foil, gilded, varnished and embossed.

It is for a sketch whose drawing or page is a thing of paper under a lamp.
Nothing else in the package needs it, so it is imported by its own name.
:func:`sheet` answers a material, which a plane of a scene wears::

    from sigil.finishing import FOIL, sheet
    from sigil.world import plane

    plane(4.4, 1.1, material=sheet((title, FOIL)))

A stamp is a die and its finish. The die is a path or a drawing, and
touches the sheet as far as it is opaque. The finishes of the trade are
ready made: :data:`INK`, :data:`METALLIC_INK`, :data:`FOIL`,
:data:`RAISED_FOIL`, :data:`FILMED_FOIL`, :data:`MATT_LEAF`,
:data:`BURNISHED_LEAF`, :data:`VARNISH`, :data:`BLIND_EMBOSS` and
:data:`DEBOSS`. Each is a :class:`Finish`, and ``dataclasses.replace`` makes
another of it. The papers are :data:`COTTON`, which a sheet is of unless
told otherwise, :data:`SMOOTH` and :data:`LAID`, each a :class:`Stock`.
:data:`CLAY` is the ground that leaf is laid on, left bare.

A page laid out by :mod:`sigil.elements` is finished by its colours, as a
printer's artwork is: a colour that stands for a foil is a swatch, and what
is drawn in it, by a class, a span, a border or a background, is stamped::

    sheet((page, {"#ffd679": FOIL, "#8a8a8a": BLIND_EMBOSS}), stock=LAID)

What is in no colour named is printed as it is, in ink.
"""

from .finish import (BLIND_EMBOSS, BURNISHED_LEAF, CLAY, DEBOSS, FILMED_FOIL, FOIL, INK, MATT_LEAF, METALLIC_INK,
                     RAISED_FOIL, VARNISH, Finish)
from .sheet import sheet
from .stock import COTTON, LAID, SMOOTH, Stock

__all__ = ["BLIND_EMBOSS", "BURNISHED_LEAF", "CLAY", "COTTON", "DEBOSS", "FILMED_FOIL", "FOIL", "Finish", "INK", "LAID", "MATT_LEAF",
           "METALLIC_INK", "RAISED_FOIL", "SMOOTH", "Stock", "VARNISH", "sheet"]
