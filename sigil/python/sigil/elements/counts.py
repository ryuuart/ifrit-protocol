"""What a tree did: counts of its work since it was made.

A tree counts as it works, and :attr:`~sigil.elements.Tree.counts` answers
the counts so far as a :class:`Counts`. Each only goes up, so a test or a
bench reads them before and after and subtracts: what is left is the work
done in between.
"""

from __future__ import annotations

from dataclasses import dataclass, fields

__all__ = ["Counts"]


@dataclass(slots=True)
class Counts:
    """How much of each kind of work a tree did.

    ``paired`` is how many children were matched with those mounted before:
    of each list gone through that stood before, as many as the longer of
    the two has. ``stated`` is how many times an element's declarations were stated:
    styled by the rules that match it, brought to units and told to the
    layout. ``arranged`` is how many times the layout was asked to
    arrange. ``recorded`` is how many elements had anything of their own
    drawn (the box, what it shows, its strokes, its steps, an effect), each
    once in a painting. ``kept`` is how many were painted as they were
    kept, with all they hold, in an element put together again because of
    another it holds, the tree's whole picture answered again among them.
    ``textured`` is how many times a part was shown from a
    texture the graphics device keeps, in frames painted live, the parts
    of a whole picture answered again among them.
    """

    paired: int = 0
    stated: int = 0
    arranged: int = 0
    recorded: int = 0
    kept: int = 0
    textured: int = 0

    def __sub__(self, other: "Counts") -> "Counts":
        """The work done since ``other`` was read: each count less the other's."""
        return Counts(*(getattr(self, field.name) - getattr(other, field.name) for field in fields(Counts)))
