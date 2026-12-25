"""Flows: what the text of one tree runs round and on into, worked out from where the boxes stand.

What a text runs round stands where layout puts it, and how tall the text
then is moves what comes after, so the box layout lays its boxes out,
gives each text the areas in its room that this answers, and lays them out
again while that is not what the text was set in. A tree in which nothing
floats, is wrapped round or is continued is laid out once and is never
walked; in one that has any, what is described is walked when that
changes, and a text is set again only when an area in its room is another
or elsewhere.

Where one text ends decides where the next begins, so there may be more
than one arrangement that every text agrees with, and which of them is
come to depends on where the search starts. Every layout therefore starts
from no areas, no height added for a float and no room in any thread, as
the first one does, and a kept tree comes to what a new one comes to.
"""

from __future__ import annotations

from . import standoff
from .columns import Area
from .containing import _position
from .floats import Floats, side
from .flowing import COLUMNS
from .kind import TEXT
from .thread import AREAS, SETTINGS, THREAD, Left, Thread, inner

__all__ = ["Flows"]

# The settings that make an element one that flows, or one text flows round.
_FLOWING = ("float", "wrap_flow", "flow_into", "flow_from")
# Those that change what is in the boxes added for floats.
_ORDERING = ("float", "clear", "position", "display", "flex_direction", "gap", "row_gap")
# Those that change which text runs round what.
_GATHERED = (*_FLOWING, "clear", "position", "display", "flex_direction")
# Those a text's own setting depends on.
_SET = (*sorted(COLUMNS - {"column_rule"}), "column_gap", "gap")

# The side of an element text runs along, by ``wrap_flow``, as the side what it leaves open is closed on.
_CLOSED = {"both": "none", "start": "right", "end": "left", "clear": "both"}
# The same for text whose lines run down the page, which is above it or beneath it.
_CLOSED_DOWN = {"both": "none", "start": "bottom", "end": "top", "clear": "height"}


def _differ(names, before, after) -> bool:
    return any((None if before is None else getattr(before, name)) != getattr(after, name) for name in names)


class Flows:
    """The floats, the elements wrapped round, and the threads of one tree of boxes.

    ``remeasure`` is told of each text to be measured anew; ``lined`` and
    ``parts`` are what the floats ask, as :class:`Floats` has them.
    """

    def __init__(self, boxes, remeasure, lined, parts):
        self._remeasure = remeasure
        self._floats = Floats(boxes, lined, parts)
        # The elements that state one of ``_FLOWING``.
        self._flowing: set = set()
        # The elements whose children are to be given to the boxes anew.
        self._unordered: set = set()
        # Whether what is described changed since the tree was last walked.
        self._changed = False
        self._threads: dict[str, Thread] = {}
        # The elements on their way out, and what each of those in them that showed a flow goes on showing.
        self._leaving: set = set()
        self._left: dict[object, Left] = {}
        # Every text that may have an area in its room, and what may be in it.
        self._floated: list[tuple[object, list]] = []
        self._wrapped: list[tuple[object, list]] = []
        # The areas each text was given, and the standoffs of each element by the side they are closed on, with what
        # each was made from.
        self._areas: dict[object, tuple] = {}
        # Those each text had when the last layout was done, which it is painted with.
        self._painted: dict[object, tuple] = {}
        self._standoffs: dict[object, dict[str, tuple]] = {}

    # -- what is described ------------------------------------------------

    def stated(self, placed, before) -> bool:
        """An element's settings were ``before`` and are now ``placed.settings``; says whether anything may move."""
        settings = placed.settings
        for thread in self._threads.values():
            if thread.source is placed:
                self._repaint(thread)
        left = placed._leaving is not (placed in self._leaving)
        if left:
            (self._leaving.add if placed._leaving else self._leaving.discard)(placed)
            left = bool(self._flowing)
            self._changed = self._changed or left
        if before is settings:
            return left
        if any(getattr(settings, name) is not None for name in _FLOWING):
            self._flowing.add(placed)
        else:
            self._flowing.discard(placed)
        moved = left
        if (self._flowing or self._floats or self._threads or self._areas) and _differ(_GATHERED, before, settings):
            self._changed = moved = True
        if (self._flowing or self._floats) and _differ(_ORDERING, before, settings):
            self._unordered.update(each for each in (placed, placed.parent) if each is not None)
            moved = True
        if before is not None and placed.element.kind is TEXT and _differ(_SET, before, settings):
            self._anew(placed)
            for thread in self._threads.values():
                if thread.source is placed:
                    self.remeasured(placed)
            moved = True
        return moved or placed in self._flowing and _differ(("shape_outside", "shape_margin"), before, settings)

    def ordered(self, placed) -> bool:
        """An element's children are others, or in another order; ``True`` where the boxes are to be given them later."""
        if not self._flowing and not self._floats:
            return False
        self._changed = True
        self._unordered.add(placed)
        return True

    def released(self, placed) -> None:
        self._floats.let_go(placed)
        if placed in self._flowing:
            self._flowing.discard(placed)
            self._changed = True
        self._unordered.discard(placed)
        self._leaving.discard(placed)
        self._left.pop(placed, None)
        self._areas.pop(placed, None)
        self._painted.pop(placed, None)
        self._standoffs.pop(placed, None)
        self._changed = self._changed or bool(self._flowing or self._threads)

    def remeasured(self, placed) -> None:
        """A text's state is empty: it is given again what this keeps there, and what shows its text is measured anew."""
        areas = self._areas.get(placed)
        if areas:
            placed.state[AREAS] = areas
        if placed in self._left:
            placed.state[THREAD] = (self._left[placed], 0)
        for thread in self._threads.values():
            if placed in thread.regions:
                placed.state[THREAD] = (thread, thread.regions.index(placed))
            if thread.source is placed:
                self._repaint(thread)
                for region in thread.regions:
                    if not region._released:
                        self._remeasure(region)

    @staticmethod
    def _repaint(thread: Thread) -> None:
        for region in thread.regions:
            region.repaint()

    def _anew(self, placed) -> None:
        """A text is to be set again, as it is, in another room."""
        placed.state.pop("settings", None)
        placed.state.pop(SETTINGS, None)
        placed.repaint()
        self._remeasure(placed)

    def before(self, root) -> None:
        """Brings what is kept of the tree up to what is described, before the boxes are laid out."""
        while self._unordered:
            self._floats.order(self._unordered.pop())
        if self._changed:
            self._gather(root)
            self._changed = False
        self._begin()

    def _begin(self) -> None:
        """Takes back what the last layout came to, so that the next starts where that of a new tree does."""
        for text in self._areas:
            text.state.pop(AREAS, None)
            self._remeasure(text)
        self._areas.clear()
        self._floats.begin()
        for thread in self._threads.values():
            thread.begin()
            for region in thread.regions:
                self._remeasure(region)

    def settled(self) -> None:
        """Has every text painted anew whose room or place in a thread is not the one it was last painted with."""
        for text in self._areas.keys() | self._painted.keys():
            if self._areas.get(text) != self._painted.get(text):
                text.repaint()
        self._painted = dict(self._areas)
        for thread in self._threads.values():
            if thread.moved():
                self._repaint(thread)

    def _gather(self, root) -> None:
        """Walks the tree for the floats, what is wrapped round, and the threads."""
        sources: dict = {}
        regions: dict[str, list] = {}
        exclusions = []
        leaving = []

        def walk(placed, left: bool) -> None:
            settings, left = placed.settings, left or placed._leaving
            if placed in self._flowing:
                name = settings.flow_into
                if name is not None and not left:
                    if name in sources:
                        raise ValueError(f"two texts flow into '{name}': a flow is one text, whose parts are spans")
                    if TEXT.vertical(placed):
                        raise ValueError(f"a text whose writing_mode is '{placed.element.options['writing_mode']}' does "
                                         f"not flow into '{name}': only one whose lines run across goes on from one "
                                         f"element to the next")
                    sources[name] = placed
                if settings.flow_from is not None:
                    (leaving if left else regions.setdefault(settings.flow_from, [])).append(placed)
                if settings.wrap_flow is not None and _position(placed) in ("absolute", "fixed"):
                    exclusions.append(placed)
            for child in placed.children:
                walk(child, left)

        walk(root, False)
        for placed in self._left.keys() - set(leaving):
            left = self._left.pop(placed)
            if placed.state.get(THREAD, (None,))[0] is left:
                del placed.state[THREAD]
                placed.repaint()
                self._remeasure(placed)
        for placed in leaving:
            shown = placed.state.get(THREAD)
            if shown is not None and placed not in self._left:
                self._left[placed] = Left(*shown)
                placed.state[THREAD] = (self._left[placed], 0)
        self._floated = [(text, floats) for child, floats in self._floats.beside()
                         for text in _texts(child, True)]
        self._wrapped = [(exclusion, [text for text in _texts(_around(exclusion), False) if not _within(text, exclusion)])
                         for exclusion in exclusions]
        threads = {}
        for name, shown in regions.items():
            thread = self._threads.pop(name, None)
            if thread is None or thread.source is not sources.get(name) or thread.regions != shown:
                if thread is not None:
                    self._disband(thread)
                thread = Thread(sources.get(name), shown)
                for index, region in enumerate(shown):
                    region.state[THREAD] = (thread, index)
                    self._remeasure(region)
                    region.repaint()
            threads[name] = thread
        for thread in self._threads.values():
            self._disband(thread)
        self._threads = threads

    def _disband(self, thread: Thread) -> None:
        """A thread is no more: what showed it shows its own text."""
        for region in thread.regions:
            if not region._released and region.state.get(THREAD, (None,))[0] is thread:
                del region.state[THREAD]
                region.repaint()
                self._remeasure(region)

    # -- where it stands --------------------------------------------------

    def place(self, changed: list) -> bool:
        """Puts each float where it stands, and says whether the boxes are to be laid out again for it."""
        return bool(self._floats) and self._floats.settle(changed)

    def settle(self) -> bool:
        """Gives each text the areas in its room as the boxes now stand; says whether any is to be measured anew."""
        if not (self._floated or self._wrapped or self._areas or self._threads):
            return False
        found: dict[object, list] = {}
        for text, floats in self._floated:
            for floating, at in floats:
                # A float is level with the head of a text whose lines run down, which goes by beneath it.
                self._reach(found, text, floating, "top" if _runs_down(text) else at)
        for exclusion, texts in self._wrapped:
            for text in texts:
                closed = _CLOSED_DOWN if _runs_down(text) else _CLOSED
                self._reach(found, text, exclusion, closed[exclusion.settings.wrap_flow])
        again = False
        for text in self._areas.keys() | found.keys():
            areas = tuple(found.get(text, ()))
            if areas == self._areas.get(text, ()):
                continue
            if areas:
                self._areas[text] = text.state[AREAS] = areas
            else:
                del self._areas[text]
                text.state.pop(AREAS, None)
            self._remeasure(text)
            again = True
        for thread in self._threads.values():
            for region in thread.settle():
                self._remeasure(region)
                again = True
        return again

    def _reach(self, found: dict, text, placed, closed: str) -> None:
        """Adds what an element keeps clear to the areas of a text whose room it reaches."""
        made_from, make = standoff.of(placed, closed)
        sides = self._standoffs.setdefault(placed, {})
        kept = sides.get(closed)
        if kept is None or kept[0] != made_from:
            kept = sides[closed] = (made_from, make())
        (left, top), (across, down) = _corner(text), _corner(placed)
        place = text._place
        area = Area(kept[1], across - left - place.border[3] - place.padding[3],
                    down - top - place.border[0] - place.padding[0])
        x0, y0, x1, y1 = area.edges
        width, height = inner(text)
        if x0 < width and x1 > 0.0 and y1 > 0.0 and y0 < height:
            if _runs_down(text) and text.element.options["writing_mode"] == "vertical-rl":
                # Its first column stands at the right of its room, and what it runs round is written from there.
                area = area._replace(x=area.x - width)
            found.setdefault(text, []).append(area)


def _runs_down(text) -> bool:
    """Whether the lines an element shows run down the page; what is shown of a flow runs across, whoever shows it."""
    return THREAD not in text.state and TEXT.vertical(text)


def _corner(placed) -> tuple[float, float]:
    """Where an element's box stands on the surface."""
    x = y = 0.0
    while placed is not None:
        x, y, placed = x + placed._place.x, y + placed._place.y, placed.parent
    return (x, y)


def _around(placed):
    """The element whose text runs round one that is wrapped: the nearest it is in that is positioned, or the surface."""
    around = placed.parent
    while around.parent is not None and _position(around) == "static":
        around = around.parent
    return around


def _within(placed, around) -> bool:
    while placed is not None and placed is not around:
        placed = placed.parent
    return placed is around


def _texts(placed, beside: bool) -> list:
    """The texts in an element, itself among them.

    ``beside`` leaves out those a float before the element does not reach:
    in a box that is laid out apart, which is any but a plain block.
    """
    if placed.element.kind is TEXT:
        return [placed]
    if beside and (placed.settings.display not in (None, "block") or _position(placed) in ("absolute", "fixed")):
        return []
    return [text for child in placed.children if not (beside and side(child)) for text in _texts(child, beside)]
