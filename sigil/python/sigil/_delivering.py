"""Which things of a sketch hear of what the pointer and the keys did, and in what order.

A host reports whenever it learns something, and nothing of the sketch runs
then: a report waits for the next frame, at the start of which all of them are
handed on in the order they came. Of several moves in a row one is handed on.
Each is taken by itself: what stands under the pointer is asked for anew, so
the second of two presses in one frame meets what the first one left.

What is under the pointer is what the things of the page and of its scenes
answer when they are asked the same, front first. The nearest hears first, then what holds it,
out to the page, and then the next nearest with what holds that, until one
of them ends it. A thing that has no handler hides nothing.

A :class:`Delivery` keeps, between the reports, which things the pointer is
over, which were under it as a button went down, and which one keeps it. All of
that is of things that stand: what leaves the page is let go of and hears no
more.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from functools import partial
from typing import TYPE_CHECKING, Any, NamedTuple, TypeAlias

from ._reports import is_told_by, noted
from .elements import handlers, selector
from .elements.element import Element
from .events import KeyboardEvent, PointerEvent, WheelEvent
from .signals import owner as owners
from .signals import rows

if TYPE_CHECKING:
    from .context import Context
    from .world.measuring import Intersection

__all__ = ["Delivery"]

#: How long after a click another at the same place makes the two a double one, in seconds of the sketch's clock, and how
#: far apart the two may be, in units.
TWICE_WITHIN, TWICE_ACROSS = 0.5, 5.0

_MODIFIERS = {"shift_key": "Shift", "ctrl_key": "Control", "alt_key": "Alt", "meta_key": "Meta"}
_COMING = ("on_pointer_enter", "on_pointer_leave")
_OF_KEYS = ("on_key_down", "on_key_up")
_OF_POINTER = tuple(sorted(handlers.NAMES.difference(_OF_KEYS)))


class _Report(NamedTuple):
    """What a host said once, with how everything else stood then."""

    word: str
    x: float
    y: float
    inside: bool
    #: The buttons that were held down from then on, and the keys.
    buttons: frozenset[int]
    keys: frozenset[str]
    #: What the sketch's clock said.
    time: float
    button: int = 0
    #: How far the pointer moved, or the wheel was turned.
    across: float = 0.0
    down: float = 0.0
    key: str = ""


#: Something the pointer may be over: a thing, and of many of one body which of them it is.
_Over: TypeAlias = "tuple[Any, int | None]"


class _Hit(NamedTuple):
    """A thing under the pointer and what holds it, inside first, and where it was met if it is a body."""

    path: tuple[Any, ...]
    met: Intersection | None

    def overs(self) -> list[_Over]:
        """Each thing of the path, and which of many of one body it is where it is what was met."""
        met = self.met
        return [(thing, met.instance if met is not None and met.body is thing else None) for thing in self.path]


class _Click(NamedTuple):
    time: float
    x: float
    y: float
    things: dict[_Over, tuple[Any, ...]]


class _Way:
    """The way of one event, which a handler on it may end, and may have a thing keep the pointer."""

    __slots__ = ("delivery", "stopped", "path")

    def __init__(self, delivery: Delivery) -> None:
        self.delivery, self.stopped = delivery, False
        self.path: tuple[Any, ...] = ()

    def stop(self) -> None:
        self.stopped = True

    def keep(self, thing: Any) -> None:
        self.delivery.keep(self.path[self.path.index(thing):])

    def let_go(self, thing: Any) -> None:
        if self.keeps(thing):
            self.delivery.let_go()

    def keeps(self, thing: Any) -> bool:
        return self.delivery.keeper is thing


class _Coming(_Way):
    """The way of the pointer coming over a thing, which hides what comes after that where its handler ends it.

    What is hidden and was come over before is left in that very call, so
    that what the handler writes after it stands.
    """

    __slots__ = ("hide",)

    def __init__(self, delivery: Delivery, hide: Callable[[], None]) -> None:
        super().__init__(delivery)
        self.hide = hide

    def stop(self) -> None:
        if not self.stopped:
            self.stopped = True
            self.hide()


class Delivery:
    """What was reported to one run of a sketch and is still to be handed on, and what the pointer is over, holds and is kept by."""

    def __init__(self, context: Context, owner: owners.Owner) -> None:
        self._context, self._owner = context, owner
        pointer = context.pointer
        self._reports: list[_Report] = []
        # What was last said: where the pointer is, and which buttons are held.
        self._at = pointer.x, pointer.y
        self._inside = pointer.inside
        self._down: set[int] = {0} if pointer.pressed else set()
        # What was last handed on.
        self._last = self._report("pointer_move")
        # Whether a picture was made since it was last asked what is under the pointer, so that it may be something else.
        self._seen = False
        # Each thing the pointer is over, the nearest first, with what holds it.
        self._over: dict[_Over, tuple[Any, ...]] = {}
        # Those of them that hide what comes after them, as the handler said that was told the pointer came.
        self._hiding: set[_Over] = set()
        # What was under the pointer as each button that is held went down, each thing with what holds it.
        self._pressed: dict[int, dict[_Over, tuple[Any, ...]]] = {}
        # Those of them that the press of the main button came to, before a handler ended it.
        self._active: set[_Over] = set()
        # The elements a stylesheet's ":hover" and ":active" hold for now.
        self._shown: dict[Element, frozenset[str]] = {}
        # What keeps the pointer, with what holds it.
        self._kept: tuple[Any, ...] = ()
        self._click: _Click | None = None
        self._problems: list[Exception] = []

    # -- what a host says ---------------------------------------------------------

    def pointer(self, x: float, y: float, pressed: bool | None, inside: bool, button: int) -> None:
        """Notes where the pointer is, and with ``pressed`` whether ``button`` is held down now."""
        x, y = float(x), float(y)
        if (x, y, inside) != (*self._at, self._inside):
            # One that comes back from elsewhere did not move across what is between.
            came = inside and not self._inside and not self._down
            across, down = (0.0, 0.0) if came else (x - self._at[0], y - self._at[1])
            self._at, self._inside = (x, y), inside
            before = self._reports[-1] if self._reports else None
            if before is not None and before.word == "pointer_move":
                self._reports.pop()
                across, down = across + before.across, down + before.down
            self._reports.append(self._report("pointer_move", across=across, down=down))
        if pressed is not None and pressed is not (button in self._down):
            (self._down.add if pressed else self._down.discard)(button)
            self._reports.append(self._report("pointer_down" if pressed else "pointer_up", button=button))

    def wheel(self, delta_x: float, delta_y: float) -> None:
        self._reports.append(self._report("wheel", across=float(delta_x), down=float(delta_y)))

    def key(self, name: str, pressed: bool) -> None:
        self._reports.append(self._report("key_down" if pressed else "key_up", key=name))

    def _report(self, word: str, **more: Any) -> _Report:
        return _Report(word, *self._at, self._inside, frozenset(self._down), self._context.keys.held, self._context.clock.time,
                       **more)

    def forget(self) -> None:
        """Lets go of what was reported and not handed on yet, which was meant for the version before.

        Where the pointer is now is no event, and is looked at in the next frame.
        """
        self._reports.clear()
        self._last, self._seen = self._report("pointer_move"), True
        for button in self._pressed.keys() - self._down:
            # Its release was among them.
            del self._pressed[button]
        if not self._down:
            self._kept = ()

    def leave(self) -> None:
        """Tells everything the pointer is over that it is left, as this version makes way for another.

        That is told of what it is over there. Should it fail, this one goes
        on with all it held before, so what the pointer is over stays noted.
        """
        for over, path in self._over.items():
            if _stand(path):
                self._tell("on_pointer_leave", over, None, self._last, _Way(self))

    def seen(self) -> None:
        """Notes that a picture is made, in which something may have moved under a pointer that rests."""
        self._seen = True

    def under(self, x: float, y: float) -> list[tuple[Any, ...]]:
        """What the pointer would meet at a point, the nearest first, each with what holds it."""
        return [hit.path for hit in self._met(self._last._replace(x=x, y=y, inside=True))]

    # -- handing it on ------------------------------------------------------------

    def hand_on(self) -> None:
        """Calls every handler that hears of what was reported since the last frame.

        One that raises keeps none of the others from being called, nor the
        frame from going on. What they raised is held for :meth:`raised`.
        """
        if not (self._reports or self._looks_again()) or self._context._described() is None:
            # Where nothing stands, as after something was refused, what was reported waits until something does.
            return
        reports, self._reports = self._reports, []
        for report in reports:
            self._hand(report)
        if self._looks_again():
            self._bring_up()
            self._come_and_go(self._met(self._last), self._last)

    def raised(self) -> list[Exception]:
        """What handlers raised since this was last asked, each saying of which word and which thing it is, with the line of that."""
        problems, self._problems = self._problems, []
        return problems

    def add(self, problems: list[Exception]) -> None:
        """Has what was raised as messages were heard be told with what the handlers raised."""
        self._problems += problems

    def _looks_again(self) -> bool:
        """Whether something else may be under the pointer than was last found there, and anything is to be told of it."""
        return (self._seen and not self._kept and bool(self._last.inside or self._over)
                and (handlers.heard(self._owner.work, *_COMING) or selector.named("hover")))

    def _hand(self, report: _Report) -> None:
        self._bring_up()
        word = f"on_{report.word}"
        if word in _OF_KEYS:
            self._press_key(word, report)
            return
        self._last = report
        if self._kept:
            self._hand_to_keeper(word, report)
        elif (handlers.heard(self._owner.work, *((word, *_COMING) if word == "on_pointer_move" else _OF_POINTER))
              or word != "on_wheel" and selector.named("hover", "active")):
            # For the sake of nobody nothing is asked.
            hits = self._met(report)
            if word != "on_wheel":
                self._come_and_go(hits, report)
            if word == "on_pointer_down":
                self._pressed[report.button] = _with_holders(hits)
            pressed = self._pressed.pop(report.button, {}) if word == "on_pointer_up" else {}
            reached = self._send(word, hits, report)
            if word == "on_pointer_down" and report.button == 0:
                self._active = reached
            if pressed and report.button == 0:
                self._bring_up()
                self._press_and_release(_under_both(hits, _standing(pressed)), report)
        self._bring_up()

    def _hand_to_keeper(self, word: str, report: _Report) -> None:
        """Tells what keeps the pointer what that did, and then what holds that, from the inside out."""
        keeper = self._kept[0]
        released = word == "on_pointer_up"
        # Where a body is met is known only by asking, and whether the pointer is over what keeps it at the end.
        hits = self._met(report) if released or word == "on_pointer_down" or not isinstance(keeper, Element) else []
        over = [_Hit(self._kept, hit.met) for hit in hits if keeper in hit.path]
        if word == "on_pointer_down":
            self._pressed[report.button] = _with_holders(over)
        pressed = self._pressed.pop(report.button, {}) if released else {}
        reached = self._send(word, over[:1] or [_Hit(self._kept, None)], report)
        if word == "on_pointer_down" and report.button == 0:
            self._active = reached
        if pressed and report.button == 0:
            self._bring_up()
            self._press_and_release(_under_both(over, _standing(pressed))[:1], report)
        if released and not report.buttons:
            self._kept = ()
            self._bring_up()
            self._come_and_go(self._met(report), report)

    def _press_and_release(self, hits: list[_Hit], report: _Report) -> None:
        """Tells what was pressed and let go that it was clicked, and once more where that was the second time."""
        if not hits:
            return
        self._send("on_click", hits, report)
        before, self._click = self._click, _Click(report.time, report.x, report.y, _with_holders(hits))
        if (before is not None and 0.0 <= report.time - before.time <= TWICE_WITHIN
                and max(abs(report.x - before.x), abs(report.y - before.y)) <= TWICE_ACROSS):
            self._bring_up()
            twice = _under_both(hits, _standing(before.things))
            if twice:
                self._click = None
                self._send("on_double_click", twice, report)

    def _press_key(self, word: str, report: _Report) -> None:
        if not handlers.heard(self._owner.work, word):
            return
        for thing in [thing for thing in self._every() if (thing._hears or {}).get(word) is not None]:
            self._call(word, thing, KeyboardEvent(type=report.word, current_target=thing, key=report.key, **_modifiers(report)))

    def _come_and_go(self, hits: list[_Hit], report: _Report) -> None:
        """Tells what the pointer left, and then what it came over, each time the nearest first and from the inside out.

        One that ends its coming hides what comes after it for as long as
        the pointer is over it: what holds it and what is further back is not
        come over, and is left where it was.
        """
        self._seen = False
        met: dict[_Over, tuple[_Hit, int]] = {}
        for hit in hits:
            for index, over in enumerate(hit.overs()):
                # What holds several is met where the nearest of them is.
                met.setdefault(over, (hit, index))
        self._hiding &= met.keys()
        found = [*met]
        end = next((place for place, over in enumerate(found, 1) if over in self._hiding), len(found))
        before = self._over
        self._over = {over: met[over][0].path[met[over][1]:] for over in found[:end] if over in before}
        for over, path in before.items():
            if over not in self._over and _stand(path):
                self._tell("on_pointer_leave", over, None, report, _Way(self))

        for place, over in enumerate(found[:end], 1):
            if over in self._over:
                continue
            hit, index = met[over]
            self._over[over] = hit.path[index:]
            self._tell("on_pointer_enter", over, hit.met, report, _Coming(self, partial(self._hide, over, found[place:end], report)))
            if over in self._hiding:
                break
        self._over = {over: self._over[over] for over in found if over in self._over}
        self._look()

    def _hide(self, over: _Over, behind: list[_Over], report: _Report) -> None:
        """Has one thing hide those that come after it, each of which is left where it was come over."""
        self._hiding.add(over)
        for each in behind:
            if each in self._over:
                self._tell("on_pointer_leave", each, None, report, _Way(self))
                del self._over[each]

    def _look(self) -> None:
        """Has ``:hover`` hold for the elements the pointer is over, and ``:active`` for those a press of the main button came to."""
        held: dict[Element, set[str]] = {}
        for state, overs in (("hover", self._over), ("active", self._active.intersection(self._pressed.get(0, ())))):
            for thing, _ in overs:
                if isinstance(thing, Element) and thing._placed is not None:
                    held.setdefault(thing, set()).add(state)
        before, self._shown = self._shown, {thing: frozenset(states) for thing, states in held.items()}
        for thing in {**before, **self._shown}:
            states = self._shown.get(thing, frozenset())
            if states != before.get(thing, frozenset()):
                self._context.tree._put_in_state(thing, states)

    def _tell(self, word: str, over: _Over, met: Intersection | None, report: _Report, way: _Way) -> None:
        """Tells one thing alone that the pointer came over it or left it."""
        thing, instance = over
        if (thing._hears or {}).get(word) is not None:
            way.path = self._over.get(over, (thing,))
            event = self._event(PointerEvent, word, thing, thing, met, report, way)
            event.instance = instance if met is None else met.instance
            self._call(word, thing, event)

    def _send(self, word: str, hits: list[_Hit], report: _Report) -> set[_Over]:
        """Calls the handlers for a word along the way of an event: of each thing that was met and then of what holds it.

        Answers what it came to, whether or not that has a handler. A move
        goes no further than the pointer does that came over things.
        """
        way, reached = _Way(self), set()
        for hit in hits:
            way.path = hit.path
            for over in hit.overs():
                thing, _ = over
                reached.add(over)
                if (thing._hears or {}).get(word) is not None:
                    if word == "on_wheel":
                        event = self._event(WheelEvent, word, thing, hit.path[0], hit.met, report, way)
                        event.delta_x, event.delta_y = report.across, report.down
                    else:
                        event = self._event(PointerEvent, word, thing, hit.path[0], hit.met, report, way)
                        event.button = report.button
                        if word == "on_pointer_move":
                            event.movement_x, event.movement_y = report.across, report.down
                    self._call(word, thing, event)
                if way.stopped or word == "on_pointer_move" and over in self._hiding:
                    return reached
        return reached

    def _event(self, made: type[Any], word: str, thing: Any, target: Any, met: Intersection | None, report: _Report, way: _Way) -> Any:
        where = {} if met is None else {
            "point": met.point, "normal": met.normal, "distance": met.distance, "instance": met.instance}
        return made(type=word.removeprefix("on_"), current_target=thing, target=target, x=report.x, y=report.y,
                    pressed=bool(report.buttons), _sent=way, **where, **_modifiers(report))

    def _call(self, word: str, thing: Any, event: Any) -> None:
        try:
            with owners.At(handlers.HANDLER, self._owner):
                handlers.call(thing._hears[word], event)
        except Exception as problem:
            made = thing._element._site if isinstance(thing, Element) else thing._site
            assigned = (thing._assigned or {}).get(word)
            said = f"raised by the {word} of {thing!r}"
            if assigned or made:
                noted(problem, f"{said}, which was assigned here" if assigned else f"{said}, which is made here", assigned or made,
                      repr(thing))
            else:
                problem.add_note(said)
            component = thing._component()
            if component is None or not component.handed(problem):
                self._problems.append(problem)

    # -- keeping the pointer --------------------------------------------------------

    @property
    def keeper(self) -> Any:
        """What keeps the pointer, or ``None``."""
        return self._kept[0] if self._kept else None

    def keep(self, path: tuple[Any, ...]) -> None:
        """Has the first of a path keep the pointer, which goes on until no button is held or one of the path is gone."""
        # As it was at what is being handed on, since the button may be up by now.
        if not self._last.buttons:
            raise RuntimeError(f"{path[0]!r} is to keep the pointer while no button is held, so nothing would have it let go: "
                               "call event.set_pointer_capture() in the handler of on_pointer_down, or while event.pressed")
        self._kept = path

    def let_go(self) -> None:
        self._kept, self._seen = (), True

    # -- what stands ------------------------------------------------------------------

    def _bring_up(self) -> None:
        """Has what a handler brought and took be there and be gone, rows among them, and lets go of what is gone.

        What a new row gave to be called in every frame is called in its turn, later in this one.
        """
        work = self._owner.work
        assert work.stand is not None, "a component says how what it made comes to stand"
        try:
            work.stand()
            for shows in [*work.shows][:1]:
                shows.catch_up()
            rows.bring_up(work, work.stand)
        except Exception as problem:
            self._hold(problem)
        for button, things in self._pressed.items():
            self._pressed[button] = _standing(things)
        self._over = {over: path for over, path in self._over.items() if _stand(path)}
        self._hiding &= self._over.keys()
        if self._kept and not _stand(self._kept):
            self.let_go()
        self._look()

    def _met(self, report: _Report) -> list[_Hit]:
        """What is under the pointer, the nearest first, each thing that holds none nearer with all that holds it."""
        tree = self._context._described()
        if tree is None or not report.inside:
            return []
        hits: list[_Hit] = []
        holding: set[Any] = set()
        try:
            for page in [child._thing for child in tree.root.children if child._thing is not None]:
                for thing in page.elements_from_point(report.x, report.y):
                    if thing in holding:
                        continue
                    path = tuple(_outward(thing._placed))
                    placed = thing._placed
                    found = [_Hit((*within, *path), met) for within, met in placed.element.kind._met(placed, report.x, report.y)]
                    if not found and placed.inherited.get("pointer_events") == "none":
                        continue
                    hits += found or [_Hit(path, None)]
                    holding.update(path)
        except Exception as problem:
            self._hold(problem)
        return hits

    def _hold(self, problem: Exception) -> None:
        """Keeps what cannot be asked or brought up, for something that a handler wrote, to be told with what the handlers raised.

        It is told once, though it is met again for everything that happened.
        """
        if not any(is_told_by(problem, each) for each in self._problems):
            self._problems.append(problem)

    def _every(self) -> Iterator[Any]:
        """Every thing that stands, each before what it holds."""
        tree = self._context._described()
        if tree is not None and tree.root is not None:
            for placed in tree._walk(tree.root):
                if placed._thing is not None:
                    yield placed._thing
                yield from placed.element.kind._stand_in(placed)


def _outward(placed: Any) -> Iterator[Any]:
    """The things from a mounted one out to the page."""
    while placed is not None:
        if placed._thing is not None:
            yield placed._thing
        placed = placed.parent


def _with_holders(hits: Iterable[_Hit]) -> dict[_Over, tuple[Any, ...]]:
    """Each thing that was met or holds one that was, with what holds it in turn."""
    return {over: hit.path[index:] for hit in hits for index, over in enumerate(hit.overs())}


def _under_both(hits: Iterable[_Hit], before: dict[_Over, tuple[Any, ...]]) -> list[_Hit]:
    """What of ``hits`` was among the things ``before`` too.

    A thing that was not is left out of the way. What holds it was, and is
    itself what was met there, but where it hears already of something it
    holds that was.
    """
    hits = [*hits]
    reached = {thing for hit in hits if hit.overs()[0] in before for thing in hit.path}
    found = []
    for hit in hits:
        overs = hit.overs()
        path = tuple(over[0] for over in overs if over in before)
        if path and (overs[0] in before or path[0] not in reached):
            reached.update(path)
            found.append(_Hit(path, hit.met))
    return found


def _standing(things: dict[_Over, tuple[Any, ...]]) -> dict[_Over, tuple[Any, ...]]:
    return {thing: path for thing, path in things.items() if _stand(path)}


def _stand(path: tuple[Any, ...]) -> bool:
    """Whether every one of some things stands, an element on its page and a body in its scene, and is not on its way out."""
    for thing in path:
        place = thing._placed if isinstance(thing, Element) else thing._place
        if place is None or isinstance(thing, Element) and place.leaving:
            return False
    return True


def _modifiers(report: _Report) -> dict[str, bool]:
    return {name: key in report.keys for name, key in _MODIFIERS.items()}
