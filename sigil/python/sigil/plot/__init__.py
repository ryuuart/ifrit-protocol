"""A plot: layers drawn over one another by an x and a y scale, in whatever box layout gives them.

It is for a sketch that shows data: a line over time, bars by name, a
scatter. Nothing else in the package needs it, so it is imported by its
own name. One call answers one element, which is placed, sized and styled
as any other::

    from sigil.plot import area, axis, line, plot

    plot(
        axis("x"),
        axis("y", grid=True),
        area(readings),
        line(readings, stroke="#e6d4ad"),
        width=480, height=240,
    )

``x`` and ``y`` are scales of :mod:`sigil.scales`, or a domain alone: two
numbers are a linear scale, two moments a scale of time, and names a
band scale. Whatever range a scale has gives way to the plot's box, x
running across it and y up. A scale left out is made from the data: what
the layers hold, rounded outward to a tick, or a band for each name.

A plot is drawn in the ``color`` and the type of the element it stands in,
so a plot under a stylesheet is dressed by it: it carries the class
``plot``. The words along its axes are inside its box, which leaves the
data the room they do not take. With no size stated and none asked of it,
a plot is 300 by 150, as a picture with no size of its own is on a page.

The layers are :func:`line`, :func:`area`, :func:`bars` and :func:`dots`
for the data, and :func:`axis`, :func:`rules` and :func:`label` for what it
is read against. A drawing to measure is a plot too: a ``view_box`` in place
of the two scales gives it units of its own, or an ``origin`` and a ``unit``
do, :func:`path` draws an outline in them and :func:`dimension` marks a
length. Any function of a graphics and the plot's :class:`Field` is a layer
too, and a plot with one is painted in every frame.

:func:`paint` draws the same plot on a graphics, for a sketch with no tree.
"""

from .geometry import dimension, path
from .layers import Channel, Curve, Field, Layer, area, axis, bars, dots, label, line, rules
from .plot import paint, plot

__all__ = ["Channel", "Curve", "Field", "Layer", "area", "axis", "bars", "dimension", "dots", "label", "line", "paint",
           "path", "plot", "rules"]
