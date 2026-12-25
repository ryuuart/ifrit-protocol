"""Values that know who read them, so that a change reaches only those.

:func:`signal` holds a value that is written, and :func:`computed` is a value
worked out from others by a function. Both are read by calling them, and are
followed by whatever reads them, but inside :func:`untrack`.
:mod:`sigil.signals.values` has them, what both are, :class:`Readable`,
:func:`access` for what may be one or a plain value, and how anything that is
no signal follows one, a :class:`Watcher`. :mod:`sigil.signals.components` has
:func:`each` and :func:`when`, which answer a computed of what a component
makes for every item of a list, or while a condition holds, and
:mod:`sigil.signals.rows` when such a component runs, rests and ends.
:mod:`sigil.signals.boundary` has :func:`error_boundary`, which answers one of
what a component makes until something of that fails, and of a fallback then.

:class:`ReadOnceWarning` is what is warned of where a body reads one, as
:mod:`sigil.signals.reading` says it. :mod:`sigil.signals.owner` has whose the
running code is, which a sketch that is a function goes by, and
:mod:`sigil.signals.run` follows what one run of a function read.
"""

from .boundary import error_boundary
from .components import each, when
from .reading import ReadOnceWarning
from .values import Computed, Readable, Signal, Watcher, access, computed, signal, untrack

__all__ = ["Computed", "ReadOnceWarning", "Readable", "Signal", "Watcher", "access", "computed", "each",
           "error_boundary", "signal", "untrack", "when"]
