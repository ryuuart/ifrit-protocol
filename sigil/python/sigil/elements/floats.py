"""Floats: elements at the left or right of the box they are in, beside what follows them.

An element that states ``float`` in a box whose children stack downward
takes no room among them. It stands at that side of the box, level with
the child that comes next, beside the floats before it that reach as far
down; what comes after is laid out as if it were not there, and text in it
runs round it. ``clear`` puts a child below the floats before it on the
sides it names, and the box is made tall enough to hold its floats. In a
row or a grid ``float`` says nothing, as in CSS.

The boxes know nothing of floats, so a run of them is given to the boxes
as one with no height, across the box they are in, which holds them. A box
of a height worked out here stands before each child that clears, and one
after the last child. The gap each of these would have after it is taken
back by its margin. The baseline of a box is that of the first thing in
it, so where one of these would come first another stands before it, whose
baseline is put where the first line of what is described is.
"""

from __future__ import annotations

from sigil import _length as lengths
from .standoff import margins

__all__ = ["Floats", "side"]

# What one of the boxes added here is, whatever it is for.
_ADDED = {"display": "flex", "flex-direction": "row", "align-items": "flex-start", "align-self": "stretch",
          "flex-shrink": "0", "height": "0px"}


def _stacks(placed) -> bool:
    """Whether the children of an element stack downward in the order they are described in."""
    settings = placed.settings
    display = settings.display or "block"
    return display == "block" or display == "flex" and (settings.flex_direction or "row") == "column"


def _in_flow(placed) -> bool:
    return placed.settings.position not in ("absolute", "fixed")


def side(placed) -> str | None:
    """The side an element floats at, or ``None``: one out of the flow, or in a box that does not stack, floats at none."""
    stated = placed.settings.float
    return stated if stated is not None and placed.parent is not None and _in_flow(placed) else None


def _gap(settings) -> float:
    """The room between two children stacked in a box, where it is a length."""
    stated = settings.row_gap or (settings.gap or "0px").split()[0]
    return float(stated[:-2]) if stated.endswith("px") else 0.0


def _baseline(placed) -> float:
    """How far down an element its first line stands, or its bottom edge where it has none."""
    kind, place = placed.element.kind, placed._place
    if kind.has_baseline(placed):
        across = max(0.0, place.width - place.padding[1] - place.padding[3] - place.border[1] - place.border[3])
        return place.border[0] + place.padding[0] + kind.baseline(placed, across)
    for child in placed.children:
        if _in_flow(child) and side(child) is None and child.settings.display != "none":
            return child._place.y + _baseline(child)
    return place.height


class _Run:
    """Floats with nothing between them, and the box that holds them."""

    __slots__ = ("box", "between", "floats")

    def __init__(self, box: int, between: int):
        self.box, self.between = box, between
        self.floats: list[tuple[object, str]] = []


class _Held:
    """What the floats of one element come to: their runs, the children that clear them, and the boxes added for both."""

    __slots__ = ("runs", "clears", "end", "lead", "given")

    def __init__(self, end: int):
        self.runs: list[_Run] = []
        # Each child that clears: the box before it, the sides it clears and how many runs come before it.
        self.clears: list[tuple[int, object, str, int]] = []
        self.end = end
        # The box that comes first, where another of these would, and the one in it that is as tall as its baseline is low.
        self.lead: tuple[int, int] | None = None
        # What each added box was last given that is worked out from where the floats stand.
        self.given: dict[tuple[int, str], str] = {}


class Floats:
    """The floats of one tree of boxes.

    ``lined`` answers whether any elements are lined up by their
    baselines, and ``parts`` the boxes an element's content is given as
    where it is parted at its baseline.
    """

    def __init__(self, boxes, lined, parts):
        self._boxes, self._lined, self._parts = boxes, lined, parts
        self._held: dict[object, _Held] = {}

    def __bool__(self) -> bool:
        return bool(self._held)

    def _add(self, gap: float) -> int:
        box = self._boxes.create()
        for name, value in _ADDED.items():
            self._boxes.set(box, name, value)
        if gap:
            self._boxes.set(box, "margin-bottom", f"{lengths.written(-gap)}px")
        return box

    def let_go(self, placed) -> None:
        held = self._held.pop(placed, None)
        if held is not None:
            for run in held.runs:
                self._boxes.set_children(run.box, [])
            for box in [held.end, *(held.lead or ()), *(run.box for run in held.runs), *(run.between for run in held.runs),
                        *(clear[0] for clear in held.clears)]:
                self._boxes.remove(box)

    def order(self, placed) -> None:
        """Gives an element's box what is in it: its children's boxes, and those added where some of them float."""
        if placed.element.kind.measured:
            # It holds nothing: what is in its box is its content's.
            return
        self._boxes.set_children(placed.handle, [])
        self.let_go(placed)
        if not _stacks(placed) or not any(side(child) for child in placed.children):
            self._boxes.set_children(placed.handle, [child.handle for child in placed.children]
                                     or self._parts(placed))
            return
        gap = _gap(placed.settings)
        held = self._held[placed] = _Held(self._add(0.0))
        if gap:
            self._boxes.set(held.end, "margin-top", f"{lengths.written(-gap)}px")
        # Where the box is shorter than what it holds, this gives way before anything described does.
        self._boxes.set(held.end, "flex-shrink", "1000000")
        self._boxes.set(held.end, "min-height", "0px")
        inside, run = [], None
        for child in placed.children:
            clears, at = child.settings.clear, side(child)
            if clears is not None and _in_flow(child):
                box = self._add(gap)
                held.clears.append((box, child, clears, len(held.runs)))
                inside.append(box)
                run = None
            if at is None:
                inside.append(child.handle)
                run = None if _in_flow(child) else run
                continue
            if run is None:
                run = _Run(self._add(gap), self._boxes.create())
                self._boxes.set(run.between, "flex-grow", "1")
                held.runs.append(run)
                inside.append(run.box)
            run.floats.append((child, at))
        for run in held.runs:
            left = [child.handle for child, at in run.floats if at == "left"]
            right = [child.handle for child, at in run.floats if at == "right"]
            if left and right:
                self._boxes.set_children(run.box, [*left, run.between, *reversed(right)])
                continue
            # Floats at one side go on beneath the first of them where the box is too narrow for the next.
            self._boxes.set(run.box, "flex-direction", "row-reverse" if right else "row")
            self._boxes.set(run.box, "flex-wrap", "wrap")
            self._boxes.set(run.box, "align-content", "flex-start")
            self._boxes.set_children(run.box, left or right)
        if placed.children and inside[0] != next((child.handle for child in placed.children if side(child) is None), None):
            held.lead = lead, line = self._add(gap), self._boxes.create()
            self._boxes.set(line, "flex-shrink", "0")
            self._boxes.set_children(lead, [line])
            inside.insert(0, lead)
        self._boxes.set_children(placed.handle, [*inside, held.end])

    def _give(self, held: _Held, box: int, name: str, amount: float) -> bool:
        """Gives an added box a length, and says whether it is another than it had."""
        value = f"{lengths.written(max(0.0, amount))}px"
        if held.given.get((box, name), "0px") == value:
            return False
        held.given[(box, name)] = value
        self._boxes.set(box, name, value)
        return True

    def begin(self) -> None:
        """Takes back every length worked out from where the floats stood."""
        for held in self._held.values():
            for box, name in held.given:
                self._boxes.set(box, name, "0px")
            held.given.clear()

    def settle(self, changed: list) -> bool:
        """Puts each float where its run stands, and says whether an added box is to be another size than it had.

        The floats whose place that changed are added to ``changed``.
        """
        moved = False
        for placed, held in self._held.items():
            place = placed._place
            inner_left = place.border[3] + place.padding[3]
            inner_right = place.width - place.border[1] - place.padding[1]
            # How far each float before reaches into the box from its side and down it, a list for each run.
            reaching: list[tuple[str, float, float]] = []
            counts = [0]
            for run in held.runs:
                (x, y, _, _), *_ = self._boxes.placed(run.box)
                for at in ("left", "right"):
                    beside = max((into for on, into, down in reaching if on == at and down > y), default=0.0)
                    moved |= self._give(held, run.box, f"padding-{at}", beside)
                for child, at in run.floats:
                    (across, down, width, height), *_ = self._boxes.placed(child.handle)
                    if (child._place.x, child._place.y) != (x + across, y + down):
                        child._place = child._place._replace(x=x + across, y=y + down)
                        changed.append(child)
                    top, right, bottom, left = margins(child)
                    into = (x + across + width + right - inner_left if at == "left"
                            else inner_right - (x + across - left))
                    reaching.append((at, into, y + down + height + bottom))
                counts.append(len(reaching))

            def foot(sides: str, runs: int) -> float:
                return max((down for on, _, down in reaching[:counts[runs]] if sides in ("both", on)), default=0.0)

            for box, child, clears, runs in held.clears:
                top = self._boxes.placed(box)[0][1]
                moved |= self._give(held, box, "height", foot(clears, runs) - top - margins(child)[0])
            moved |= self._give(held, held.end, "height", foot("both", -1) - self._boxes.placed(held.end)[0][1])
            if held.lead is not None and self._lined():
                lead, line = held.lead
                moved |= self._give(held, line, "height", _baseline(placed) - self._boxes.placed(lead)[0][1])
        return moved

    def beside(self):
        """Each child laid out beside or after floats, with the floats that come before it in the box they share."""
        for placed, held in self._held.items():
            before = []
            runs = iter(held.runs)
            floating = set()
            for child in placed.children:
                if child in floating:
                    continue
                if side(child):
                    run = next(runs)
                    before = [*before, *run.floats]
                    floating.update(each for each, _ in run.floats)
                elif before and _in_flow(child):
                    yield child, before
