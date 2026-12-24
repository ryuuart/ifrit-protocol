"""Values that know who read them, so that a change reaches only those.

:func:`signal` holds a value that is written, and :func:`computed` is a
value worked out from others by a function. Both are read by calling them,
and are followed by whatever reads them. :mod:`sigil.signals.values` has
them, what both are, :class:`Readable`, and how anything that is no signal
follows one, a :class:`Watcher`.
"""

from .values import Computed, Readable, Signal, Watcher, computed, signal

__all__ = ["Computed", "Readable", "Signal", "Watcher", "computed", "signal"]
