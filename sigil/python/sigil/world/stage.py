"""The scene that stands: what an element of the page shows of the things a body put in it, kept from frame to frame.

A :class:`Stage` is a maker. It holds the scene as the engine keeps it, and
beside it for each thing one :class:`_Standing`: its number there, a watcher of
every signal it follows, and what each of its words came to last. An
assignment and a signal that changed only mark. Before a picture the stage
reads what was marked and nothing else, and hands the engine all of it at
once: what came and went, then where everything that moved is in one call,
then every other word in one more, and the materials in a third.

What does not follow a signal and was not assigned to costs a frame nothing.
A thing is let go of in the frame in which what held it no longer does. The
scene is drawn as it stands when the frame is drawn, so of two frames that
were painted one after the other before either was drawn, both show the later
one's.
"""

from __future__ import annotations

import math
from array import array
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import replace
from functools import partial
from itertools import count
from typing import Any, NamedTuple

from sigil import _native
from sigil._device import device
from sigil._reports import Site, about, beside, blame
from sigil.compositor import wanted
from sigil.elements import following
from sigil.elements.clean import same
from sigil.elements.slots import is_row
from sigil.painter import Painter, Staged
from sigil.signals import Computed, Signal, Watcher
from sigil.signals import owner as owners
from .lights import DirectionalLight, DiskLight, PointLight, RectLight, SpotLight
from .materials import Material, MaterialThing, Texture
from .objects import Body, Group
from .setting import lowered, samples_at, settled, setting_described
from .thing import SceneThing, gathered
from .view import Camera, CameraThing
from .wearing import Wearing

__all__ = ["Stage"]

_LIGHTS = (DirectionalLight, PointLight, SpotLight, RectLight, DiskLight)
_PLACED = ("position", "rotation", "scale")
_AT_REST = ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0))
# The words by which a thing, and what a group holds, has a part in the scene, with what the engine has it say until it is
# told. Each is written by its own name.
_PART: Mapping[str, Any] = {"visible": True, "cast_shadow": None, "receive_shadow": None}
# What every body wears that is given no material.
_PLAIN = Material()

_numbers = count()


class _Following:
    """The watchers of what one word, or one list of things, follows."""

    __slots__ = ("watchers",)

    def __init__(self) -> None:
        self.watchers: dict[Signal[Any] | Computed[Any], Watcher[Any]] = {}

    def values(self, value: Any, hear: Callable[[], object], where: Callable[[], str]) -> dict[Any, Any]:
        """What each signal in a value holds now, each followed from here on and no other.

        One whose function raises is refused by what ``where`` says that follows it.
        """
        found = dict.fromkeys(following.sources(value))
        for source in [source for source in self.watchers if source not in found]:
            self.watchers.pop(source).close()
        for source in found:
            if source not in self.watchers:
                self.watchers[source] = Watcher(source, hear)
            try:
                found[source] = self.watchers[source].read()
            except Exception as problem:
                raise following.failed(f"{where()} follows {following.brief(source)}", problem)
        return found

    def close(self) -> None:
        for watcher in self.watchers.values():
            watcher.close()
        self.watchers.clear()


class _Refused(NamedTuple):
    """Something written that was not taken, so that what it is of is as it was."""

    problem: Exception
    #: The thing, the list of things or the material it is of.
    of: _Reading | _Holder | _Worn
    #: Which of its words, or ``""`` where they do not go together or none is to blame.
    word: str = ""
    #: Has it be tried again. It needs none where that is so in any case, as of a thing that does not stand yet.
    again: Callable[[], object] | None = None


class _Reading:
    """What a thing or a material comes to: each of its words as it is now, worked out again once it was told of."""

    __slots__ = ("stage", "thing", "told", "follows", "present", "untaken", "closed", "__weakref__")

    def __init__(self, stage: Stage, thing: SceneThing) -> None:
        self.stage, self.thing = stage, thing
        # The words to be read, in the order they were told of.
        self.told: dict[str, None] = dict.fromkeys(thing._given)
        self.follows: dict[str, _Following] = {}
        self.present: dict[str, Any] = dict(thing._unsaid)
        #: Whether what the words come to together is to be tried again, though none of them is another.
        self.untaken = False
        self.closed = False
        thing._shown += (self,)

    def tell(self, word: str) -> None:
        """Notes that a word is to be read again, by whoever wrote it or a signal it follows."""
        self.told[word] = None
        self.stage._told[self] = None

    def try_again(self) -> None:
        self.untaken = True
        self.stage._told[self] = None

    def read(self) -> dict[str, Any]:
        """Reads every word it was told of, and answers those that came to another value.

        One that is refused is as it was, and is named; the others are read all the same.
        """
        changed: dict[str, Any] = {}
        while self.told:
            word = next(iter(self.told))
            del self.told[word]
            value = self.thing._given[word]
            follows = self.follows.get(word)
            if following.holds(value):
                if follows is None:
                    follows = self.follows[word] = _Following()
                try:
                    values = follows.values(value, partial(self.tell, word), partial(self._where, word))
                except RuntimeError as failed:
                    self._refuse(word, failed)
                    continue
                try:
                    present = following.bound(value, values)
                    if following.holds(present):
                        raise TypeError("a signal holds a value and not another signal: have a computed read it")
                    value = self.thing._reads[word](word, present)
                except Exception as problem:
                    self._refuse(word, following.refusal(self._where(word), problem))
                    continue
            elif follows is not None:
                follows.close()
                del self.follows[word]
            if not same(value, self.present[word]):
                changed[word] = self.present[word] = value
        return changed

    def _where(self, word: str) -> str:
        return f"in {self.thing!r}, '{word}'"

    def _refuse(self, word: str, error: Exception) -> None:
        """Has an error of what a word came to raised once all is read, with the line that made the thing or assigned the word."""
        self.stage._problems.append(_Refused(self.thing._blamed(about(error, word)), self, word, partial(self.tell, word)))

    def close(self) -> None:
        self.closed = True
        for follows in self.follows.values():
            follows.close()
        self.follows.clear()
        self.thing._shown = tuple(each for each in self.thing._shown if each is not self)
        self.stage._told.pop(self, None)


class _Standing(_Reading):
    """One thing in the scene: its ``number`` there, once it has one, and what it holds.

    It is the one place of the thing, but for the camera a scene states and
    does not hold, which others may look through or hold too.
    """

    __slots__ = ("number", "within", "holds", "material", "changed", "lowered", "row")

    def __init__(self, stage: Stage, thing: SceneThing, within: _Holder | None = None) -> None:
        super().__init__(stage, thing)
        self.number: int | None = None
        #: What it is among, or ``None`` for a camera that nothing in the scene holds.
        self.within = within
        #: The row whose component answered it, where one did.
        self.row: Computed[Any] | None = None
        #: What is in it, where it is a group.
        self.holds: _Holder | None = None
        if isinstance(thing, Group):
            self.holds = _Holder(stage, thing._holds, repr(thing), thing._site, self)
        #: What it wears, where it is a body.
        self.material: _Worn | None = None
        #: The words that are to be written to the engine.
        self.changed: set[str] = set()
        #: A light or a camera as the engine has it.
        self.lowered: tuple[str, dict[str, Any]] | None = None

    def describe(self) -> str:
        """What it is as text, as it was last read."""
        worn = {} if self.material is None else {"material": self.material.present}
        return self.thing._said({**self.present, **worn})

    def is_in(self, other: _Reading | _Holder | _Worn) -> bool:
        """Whether it is ``other``, or in it, however deep."""
        return any(each is other or each.within is other for each in self.outward())

    def outward(self) -> Iterator[_Standing]:
        """It and each group it is in, from the inside out."""
        each: _Standing | None = self
        while each is not None:
            yield each
            each = None if each.within is None else each.within.of

    def stands_by(self, refused: _Refused) -> bool:
        """Whether what was refused is of where it is."""
        return refused.of.__class__ is _Standing and self.is_in(refused.of) and (
            refused.word in _PLACED or refused.of.number is None)

    def takes_up(self, refused: _Refused) -> bool:
        """Whether what was refused is of the room it takes up, with all that is in it."""
        of = refused.of
        if of.__class__ is _Holder:
            return of.of is not None and of.of.is_in(self)
        return self.stands_by(refused) or (of.__class__ is _Standing and isinstance(of.thing, (Body, Group))
                                           and of.is_in(self) and refused.word != "material" and refused.word not in _PART)

    def asked(self, whole: bool) -> tuple[_native.KeptScene, int]:
        """The scene as the engine keeps it, brought up to all that was written until now, and what this is there.

        That is for where it is to be told, or with ``whole`` what it takes up
        too, and is refused where something written of that is. Where what was
        written takes the thing away the answer is of nothing: its ``_place``
        is another then, or ``None``.
        """
        kept = self.stage.brought_up(self.takes_up if whole else self.stands_by)
        return kept, self.number or 0

    def component(self) -> owners.Owner | None:
        """The component whose row it is in, the innermost, or else the one that made the scene."""
        return next((each.row._made.owner for each in self.outward() if each.row is not None), self.stage._owner)

    def close(self) -> None:
        super().close()
        if self.thing._place is self:
            self.thing._place, self.thing._left = None, True
            for holder in self.thing._awaited:
                holder.tell()
        if self.holds is not None:
            self.holds.close()
        if self.material is not None:
            self.material.let_go()


class _Worn:
    """One material of the scene: its ``number`` there, what it is now, and how many bodies wear it."""

    __slots__ = ("stage", "material", "reading", "present", "drawings", "number", "wearers", "lowered")

    def __init__(self, stage: Stage, material: Material) -> None:
        self.stage, self.material = stage, material
        self.reading = _Reading(stage, material) if isinstance(material, MaterialThing) else None
        self.present = _PLAIN
        #: The drawings it wears, which may be others in every frame.
        self.drawings: list[Texture] = []
        self.be(_PLAIN if self.reading is not None else material)
        self.number: int | None = None
        self.wearers = 0
        #: As the engine has it.
        self.lowered: dict[str, Any] | None = None

    def be(self, present: Material) -> None:
        """Takes what it is from now on, to be written to the engine."""
        self.present = present
        self.drawings = [value for value in vars(present).values() if value.__class__ is Texture]
        self.stage._repainted[self] = None
        if self.drawings:
            self.stage._drawing[self] = None
        else:
            self.stage._drawing.pop(self, None)

    def let_go(self) -> None:
        """Notes that one body fewer wears it, and lets go of it after the last."""
        self.wearers -= 1
        if not self.wearers:
            if self.reading is not None:
                self.reading.close()
            stage = self.stage
            del stage._worn[id(self.material)]
            stage._repainted.pop(self, None)
            stage._drawing.pop(self, None)
            if self.number is not None:
                self.stage._unworn.append(self.number)


class _Holder:
    """What the scene or a group holds, in order, with what among it is followed.

    ``given`` is what it was called with, and ``site`` where. ``shown`` are the rows of an
    ``each`` or a ``when`` whose things stand here, each of which is told, so
    that it ends once they do not. ``of`` is the group whose things they are,
    and ``None`` for the scene, which is at a ``depth`` of 0, and a group one
    deeper than what holds it. ``awaits`` are the things it is
    given too that stand elsewhere, each of which tells it once it has left
    there. ``refused`` are the lists and the rows whose things it could not
    take, each of which is told so for as long as it is. One that is
    ``closed`` holds and follows nothing any more.
    """

    __slots__ = ("stage", "given", "name", "site", "of", "depth", "number", "things", "follows", "shown", "ordered", "awaits",
                 "refused", "closed")

    def __init__(self, stage: Stage, given: tuple[Any, ...], name: str, site: Site, of: _Standing | None = None) -> None:
        self.stage, self.given, self.name, self.site, self.of = stage, given, name, site, of
        self.depth: int = 0 if of is None or of.within is None else of.within.depth + 1
        self.number = next(_numbers)
        #: Each thing in it with how it stands, in order.
        self.things: dict[SceneThing, _Standing] = {}
        self.follows = _Following()
        self.shown: set[Any] = set()
        #: The numbers in the order the engine has them.
        self.ordered: list[int] = []
        self.awaits: dict[SceneThing, None] = {}
        self.refused: dict[Any, None] = {}
        self.closed = False
        self.tell()

    def tell(self) -> None:
        self.stage._lists[self] = None

    def opened(self) -> dict[SceneThing, Any]:
        """The things it is to hold now, once every signal among what it was given is read, each with the row it is of, if any."""
        found: dict[SceneThing, Any] = {}
        rows: set[Any] = set()
        values: dict[Any, Any] = {}
        self._refuse_none()

        def take(things: Iterable[Any], row: Any = None) -> None:
            for each in things:
                if each.__class__ in following.FOLLOWED:
                    # Read here, so that one a list no longer has is not read again.
                    values[each] = self._value(each)
                    if is_row(each):
                        rows.add(each)
                    try:
                        take(gathered((values[each],), self.name, read=True), each if is_row(each) else row)
                    except Exception as problem:
                        # The innermost alone is told.
                        if not self.refused:
                            self.refuse(each, problem)
                        raise
                elif each in found:
                    raise each._blamed(ValueError(f"{each!r} is twice in {self.name}: a thing stands in one place, so "
                                                  "call its component again for another"))
                else:
                    found[each] = row

        take(self.given)
        for source in [source for source in self.follows.watchers if source not in values]:
            self.follows.watchers.pop(source).close()
        for row in self.shown - rows:
            row._made.shown.discard(self.number)
        for row in rows - self.shown:
            row._made.shown.add(self.number)
        self.shown = rows
        return found

    def refuse(self, source: Any, problem: Exception) -> None:
        """Tells a list or a row that things of it are not taken, which are taken or refused again as this is next opened."""
        if source._made is not None and source._made.refuse is not None:
            self.refused[source] = None
            source._made.refuse((self.number, source), blame(problem, "made here", self.site))

    def _refuse_none(self) -> None:
        for source in self.refused:
            source._made.refuse((self.number, source), None)
        self.refused = {}

    def _value(self, source: Any) -> Any:
        watcher = self.follows.watchers.get(source)
        if watcher is None:
            watcher = self.follows.watchers[source] = Watcher(source, self.tell)
        try:
            return watcher.read()
        except Exception as problem:
            raise following.failed(f"in {self.name}, what {following.brief(source)} answers", problem)

    def wait(self, things: dict[SceneThing, None]) -> None:
        """Awaits these things from now on, and no other."""
        for thing in self.awaits:
            if thing not in things:
                thing._awaited = tuple(each for each in thing._awaited if each is not self)
        for thing in things:
            if thing not in self.awaits:
                thing._awaited += (self,)
        self.awaits = things

    def ask_again(self, thing: SceneThing) -> None:
        """Has a thing be refused again that it is given and that stands elsewhere, if it still does."""
        self.wait({each: None for each in self.awaits if each is not thing})
        self.tell()

    def close(self) -> None:
        self.closed = True
        self._refuse_none()
        self.wait({})
        self.follows.close()
        for row in self.shown:
            row._made.shown.discard(self.number)
        self.shown = set()
        self.stage._lists.pop(self, None)
        for standing in self.things.values():
            standing.close()
        self.things = {}


class Stage:
    """The maker behind a scene that is an element: the scene as the engine keeps it, drawn over the room it is given.

    What is kept for a thing goes by the thing itself, is another once a
    word of it is written or a signal it follows changes, and is let go of
    as the thing leaves. What is kept for a material goes by the material:
    bodies given one material share it, and it is let go of with the last.
    All of it ends with the component that made the scene.
    """

    def __init__(self, things: tuple[Any, ...]) -> None:
        self.width = self.height = 1.0
        self.scale = 1.0
        self._owner = owners._owner
        #: Whether the component that made it has ended, and with it all that is known of what stood here.
        self.ended = False
        self._kept = _native.KeptScene()
        self._renderer: _native.World | None = None
        # What was told of since it was last read, and what each reading refused.
        self._told: dict[_Reading, None] = {}
        self._lists: dict[_Holder, None] = {}
        self._problems: list[_Refused] = []
        self._worn: dict[int, _Worn] = {}
        # The materials that are to be written, those that wear a drawing, and the numbers of those let go.
        self._repainted: dict[_Worn, None] = {}
        self._drawing: dict[_Worn, None] = {}
        self._unworn: list[int] = []
        self._unstood: list[int] = []
        self._changed: dict[_Standing, None] = {}
        # Each thing by its number there.
        self._numbered: dict[int, SceneThing] = {}
        # What the scene states, as it was given, settled, and as the engine has it.
        self._stated: dict[str, Any] | None = None
        self._setting: dict[str, Any] = settled({})
        self._lowered: dict[str, Any] | None = None
        # The camera it states, and how that stands where nothing in the scene holds it.
        self._camera: CameraThing | None = None
        self._aside: _Standing | None = None
        self._seen_through: int | None = None
        # Why it is not known through which it is seen, where that is so.
        self._blind: str | None = None
        # Whether nothing came, went or changed its place among the others since the last picture, and whether nothing
        # else did either but what is told of above.
        self._settled = False
        self._drawn = False
        self._root = _Holder(self, things, "scene(...)", owners.nearest())
        if self._owner is not None:
            self._owner.work.shows[self] = None
            self._owner.cleanups.append(self.end)

    # -- what it is told ----------------------------------------------------------

    def show(self, width: float, height: float, camera: CameraThing | None, setting: Mapping[str, Any]) -> None:
        """Says how large it is drawn, which camera it is seen through and what the scene states beside its things."""
        if (width, height) != (self.width, self.height):
            self.width, self.height, self._drawn = width, height, False
        if camera is not self._camera:
            self._camera = camera
            self._stand_aside()
        if self._stated != setting:
            self._setting = settled(setting)
            self._stated = dict(setting)
            self._drawn = False

    @property
    def children(self) -> tuple[Any, ...]:
        """What the scene was given to hold."""
        return self._root.given

    def standing(self, group: Group | None = None) -> list[SceneThing]:
        """What stands in the scene now, or in a group of it, in order: the things of the rows that show in place of these."""
        holder = self._root if group is None else getattr(group._place, "holds", None)
        return [] if holder is None else [*holder.things]

    def every(self) -> Iterable[_Standing]:
        """Everything that stands in the scene, each group before what is in it."""
        return self._every(self._root)

    def component_of(self, of: _Reading | _Holder | _Worn) -> owners.Owner | None:
        """The component that a thing stands in: that of the row it is in, else the one that made the scene.

        That of a material is the one that the first body wearing it stands in.
        """
        standing = of.of if isinstance(of, _Holder) else of if isinstance(of, _Standing) else next(
            (each for each in self.every() if each.material is of or each.material is not None and each.material.reading is of), None)
        return self._owner if standing is None else standing.component()

    def end(self) -> None:
        """Follows nothing more, and lets go of everything in it."""
        self.ended = True
        self._root.close()
        if self._aside is not None:
            self._aside.close()
        self._told.clear()
        self._changed.clear()
        self._numbered.clear()
        if self._owner is not None:
            self._owner.work.shows.pop(self, None)

    # -- keeping up ---------------------------------------------------------------

    def catch_up(self) -> None:
        """Has what the scene and its groups hold be what they are given now, whether or not a picture is made.

        What has left is let go of here, so a row that showed it ends in the
        frame it is gone from. The other scenes of the sketch are brought up
        with it, since a thing may go from any of them to any other.
        """
        _catch_up([self] if self._owner is None else [*self._owner.work.shows])

    def _rests(self) -> bool:
        """Whether what made the scene is on its way out, and reads nothing any more."""
        return self._owner is not None and self._owner.rests()

    def _stand_aside(self) -> None:
        """Has the camera the scene states stand in it by itself, for as long as nothing in the scene holds it."""
        camera = self._camera
        if camera is not None and isinstance(camera._place, _Standing) and camera._place.stage is self:
            camera = None
        aside = self._aside
        if aside is not None and aside.thing is not camera:
            self._aside = None
            self._forget(aside)
        if camera is not None and self._aside is None:
            self._aside = _Standing(self, camera)
            self._told[self._aside] = None
        self._settled = False

    def _let_go(self, holder: _Holder, thing: SceneThing) -> None:
        self._forget(holder.things.pop(thing))

    def _forget(self, standing: _Standing) -> None:
        """Lets go of a thing and of all it holds."""
        if standing.number is not None:
            self._unstood.append(standing.number)
        for each in [standing, *(() if standing.holds is None else self._every(standing.holds))]:
            self._changed.pop(each, None)
            self._numbered.pop(each.number, None)
        standing.close()
        self._settled = False

    def _take(self, holder: _Holder, things: dict[SceneThing, Any]) -> None:
        held: dict[SceneThing, _Standing] = {}
        elsewhere: dict[SceneThing, None] = {}
        for thing in things:
            standing = holder.things.get(thing)
            if standing is None:
                if thing._place is not None:
                    elsewhere[thing] = None
                    problem = thing._blamed(ValueError(
                        f"{thing!r} comes into {holder.name}, and stands in another already: a thing stands in one place, so "
                        "call its component again for another"))
                    if thing not in holder.awaits:
                        self._problems.append(_Refused(problem, holder, again=partial(holder.ask_again, thing)))
                    if things[thing] is not None:
                        holder.refuse(things[thing], problem)
                    continue
                standing = thing._place = _Standing(self, thing, holder)
                self._told[standing] = None
            standing.row = things[thing]
            held[thing] = standing
        holder.wait(elsewhere)
        if [*held] != [*holder.things]:
            self._settled = False
        holder.things = held

    def _read(self) -> None:
        """Reads every word that was told of, and notes what is to be written for it."""
        while self._told:
            reading = next(iter(self._told))
            del self._told[reading]
            changed = reading.read()
            if isinstance(reading, _Standing):
                if "material" in changed or isinstance(reading.thing, Body) and reading.material is None:
                    self._wear(reading, reading.present["material"] or _PLAIN)
                if changed or reading.number is None:
                    reading.changed.update(changed)
                    self._changed[reading] = None
            elif changed or reading.untaken:
                worn, reading.untaken = self._worn[id(reading.thing)], False
                try:
                    worn.be(reading.thing._present(reading.present))
                except Exception as problem:
                    refused = reading.thing._at_odds(following.refusal(f"in {reading.thing!r}", problem), changed)
                    self._problems.append(_Refused(refused, reading, again=reading.try_again))

    def _wear(self, standing: _Standing, material: Material) -> None:
        worn = self._worn.get(id(material))
        if worn is None:
            worn = self._worn[id(material)] = _Worn(self, material)
            if worn.reading is not None:
                self._told[worn.reading] = None
        if standing.material is not worn:
            worn.wearers += 1
            before, standing.material = standing.material, worn
            standing.changed.add("material")
            if before is not None:
                before.let_go()

    def _keep_up(self) -> None:
        self.catch_up()
        if not self._rests():
            self._read()

    def find(self) -> None:
        """Has what the scenes hold be what they are given now, for a thing to be asked that may have come by that."""
        self.catch_up()
        self._take_back()

    def brought_up(self, concerns: Callable[[_Refused], bool]) -> _native.KeptScene:
        """The scene as the engine keeps it, brought up to all that was written until now, with no picture made.

        It is for a question, which is refused where something written was
        that it ``concerns``, and that is said of it. Whether it does or not,
        nothing stays noted: what was refused is read again the next time, so
        a picture says only what is wrong as that is made, as it does where
        nothing is asked. A drawing that a material wears is painted for a
        picture alone, so a material that is new is there without its drawings
        until the next one.
        """
        self._keep_up()
        others = not self._settled
        if self._put_on() or others or self._changed or self._unstood:
            self._write_things()
            if others:
                self._look()
            self._drawn = False
        _raise([refused.problem for refused in self._take_back() if concerns(refused)])
        return self._kept

    def _take_back(self) -> list[_Refused]:
        """Has all that was refused of the scenes of the sketch be tried again, and answers what was of this one."""
        found: list[_Refused] = []
        for stage in [self] if self._owner is None else {self: None, **self._owner.work.shows}:
            problems, stage._problems = stage._problems, []
            for refused in problems:
                if refused.again is not None and not refused.of.closed:
                    refused.again()
            if stage is self:
                found = problems
        return found

    def seen(self, bodies: bool = False) -> _native.KeptScene:
        """The scene brought up to all that was written, to be asked how it is seen, or with ``bodies`` what of it is."""
        kept = self.brought_up(lambda refused: self._sees(refused) or bodies and _is_met(refused))
        if self._blind is not None:
            raise ValueError(self._blind)
        return kept

    def met(self) -> _native.KeptScene:
        """The scene brought up to all that was written, to be asked what of it stands in the way of a ray."""
        return self.brought_up(_is_met)

    def _sees(self, refused: _Refused) -> bool:
        """Whether what was refused is of the camera the scene is seen through."""
        if refused.of.__class__ is _Holder:
            # A camera that is not stated may be among what it holds.
            return self._camera is None
        return any(refused.of is camera or camera.stands_by(refused) for camera in self._cameras()
                   if self._camera is None or camera.thing is self._camera)

    def _cameras(self) -> list[_Standing]:
        return [standing for standing in [*self._every(self._root), *([] if self._aside is None else [self._aside])]
                if isinstance(standing.thing, Camera)]

    def thing(self, number: int) -> SceneThing:
        """What goes by a number in the scene as the engine keeps it."""
        return self._numbered[number]

    def _put_on(self) -> bool:
        """Has the engine hold what is asked of the materials, and says whether any was another.

        Those that are new are added, without their drawings, for what wears
        them to stand, and those that are seen from both sides now or no
        more are written so. All else of them is left for the next picture.
        """
        wearing = Wearing(None)
        added = [worn for worn in self._repainted if worn.number is None]
        turned = [worn for worn in self._repainted if worn.lowered is not None
                  and worn.lowered["double_sided"] != worn.present.double_sided]
        for worn in added:
            worn.lowered = wearing.material(_bare(worn.present))
        for worn in turned:
            worn.lowered = {**worn.lowered, "double_sided": worn.present.double_sided}
        if added:
            numbers = self._one_by_one(self._kept.add_materials, [(worn, worn.lowered) for worn in added])
            for worn, number in zip(added, numbers):
                worn.number = number
        if turned:
            self._one_by_one(self._kept.set_materials, [(worn, (worn.number, worn.lowered)) for worn in turned])
        return bool(added or turned)

    def _wants(self, time: float) -> bool:
        """Whether a picture now would be another than the last: something changed, or a drawing worn in it may have."""
        self._keep_up()
        if not (self._drawn and self._settled) or self._changed or self._repainted or self._problems:
            return True
        around = self._setting["environment"]
        drawings = [drawing for worn in self._drawing for drawing in worn.drawings]
        return any(not isinstance(drawing.source, (_native.Image, _native.Picture)) and wanted(drawing.source, time)
                   for drawing in (drawings if around is None else [*drawings, around.texture]))

    # -- drawing ------------------------------------------------------------------

    def _paint(self, painter: Painter) -> Staged:
        """The scene brought up to all that was told of, for the frame ``painter`` paints."""
        self._keep_up()
        wearing = Wearing(painter)
        self._write_setting(wearing)
        self._write_materials(wearing)
        others = not self._settled
        self._write_things()
        if others:
            self._look()
        refused, self._problems = self._problems, []
        found = [(self.component_of(each.of), each.problem) for each in refused]
        if self._blind is not None:
            found.append((self._owner, ValueError(self._blind)))
        self._drawn = not found
        problems, broken_off = [], None
        for component, problem in found:
            try:
                if component is not None:
                    component.break_off(problem)
                problems.append(problem)
            except owners.BrokenOff as raised:
                broken_off = raised
        _raise(problems)
        if broken_off is not None:
            raise broken_off
        return Staged(self, self, {}, wearing.wears)

    def _write_setting(self, wearing: Wearing) -> None:
        stated = lowered(self._setting, wearing)
        if stated != self._lowered:
            self._kept.set_setting(stated)
            self._lowered = stated

    def _write_materials(self, wearing: Wearing) -> None:
        """Adds and writes the materials that are others.

        One that wears a drawing has it painted in every frame, and is another
        too where the name of what was painted is.
        """
        lowered_now: dict[_Worn, dict[str, Any]] = {}
        for worn in {**self._repainted, **self._drawing}:
            if worn in self._repainted or worn.lowered is None:
                lowered_now[worn] = wearing.material(worn.present)
            elif not (named := wearing.drawings(worn.present)).items() <= worn.lowered.items():
                lowered_now[worn] = {**worn.lowered, **named}
        added = [worn for worn in lowered_now if worn.number is None]
        if added:
            numbers = self._one_by_one(self._kept.add_materials, [(worn, lowered_now[worn]) for worn in added])
            for worn, number in zip(added, numbers):
                worn.number = number
        written = [worn for worn, made in lowered_now.items() if worn not in added and made != worn.lowered]
        if written:
            self._one_by_one(self._kept.set_materials,
                             [(worn, (worn.number, lowered_now[worn])) for worn in written])
        for worn, made in lowered_now.items():
            worn.lowered = made
        self._repainted = {worn: None for worn in self._repainted if worn.number is None}

    def _one_by_one(self, write: Callable[[list[Any]], list[int]], writes: list[tuple[_Standing | _Worn, Any]],
                    word: Callable[[Any], str] | None = None) -> list[int | None]:
        """Has the engine take what is to be written, each beside what it is of, all in one call.

        Where it refuses one, which refuses the call, each is given to it by
        itself, so that the others are taken and the one is named; that has
        ``None`` for an answer. ``word`` says which word of a thing a write
        is, where the writes are of words, so that one may be tried again.
        """
        try:
            return [*write([each for _, each in writes])]
        except ValueError as problem:
            if len(writes) == 1:
                of, written = writes[0]
                thing = of.material if isinstance(of, _Worn) else of.thing
                refused = following.refusal(f"in {thing!r}", problem)
                named = "" if word is None else word(written)
                self._problems.append(_Refused(thing._blamed(refused) if isinstance(thing, SceneThing) else refused, of, named,
                                               partial(self._write_again, of, named) if named else None))
                return [None]
        return [answer for each in writes for answer in self._one_by_one(write, [each], word) or [None]]

    def _write_again(self, standing: _Standing, word: str) -> None:
        standing.changed.add(word)
        self._changed[standing] = None

    def _write_things(self) -> None:
        """Lets go of what has left, mounts what has come, and writes every word that changed, all of a kind in one call."""
        if self._unstood:
            self._kept.release(self._unstood)
            self._unstood = []
        if not self._settled:
            self._settled = self._mount(self._root, None)
        turns: tuple[list[_Standing], list[float]] = [], []
        quaternions: tuple[list[_Standing], list[float]] = [], []
        writes: list[tuple[_Standing | _Worn, tuple[int, str, Any]]] = []
        for standing in self._changed:
            changed, present = standing.changed, standing.present
            if standing.number is None or not changed:
                continue
            if standing.lowered is None:
                if not changed.isdisjoint(_PLACED):
                    placed, rows = turns if len(present["rotation"]) == 3 else quaternions
                    placed.append(standing)
                    rows += *present["position"], *present["rotation"], *present["scale"]
                if "mesh" in changed:
                    writes.append((standing, (standing.number, "mesh", present["mesh"]._lower())))
                if "instances" in changed:
                    writes.append((standing, (standing.number, "instances", _places(present["instances"]))))
                if "material" in changed:
                    writes.append((standing, (standing.number, "material", standing.material.number)))
            elif not changed <= _PART.keys():
                self._describe(standing)
                writes.append((standing, (standing.number, *standing.lowered)))
            writes += ((standing, (standing.number, word, present[word])) for word in _PART if word in changed)
            standing.changed = set()
        for placed, rows in (turns, quaternions):
            if placed:
                self._place(placed, rows)
        if writes:
            self._one_by_one(self._kept.set, writes, lambda written: written[1])
        self._changed.clear()
        # Last, since a body wears another by now.
        if self._unworn:
            self._kept.release_materials([number for number in self._unworn if number is not None])
            self._unworn = []

    def _place(self, placed: list[_Standing], rows: list[float]) -> None:
        """Says where things are, with as many of ``rows`` for each, all in one call.

        Where the engine refuses one, which refuses the call, each is given to
        it by itself: the others are where they say, and the one is named and
        stays where it was.
        """
        try:
            self._kept.place(array("Q", [standing.number for standing in placed]), array("d", rows))
        except ValueError as problem:
            if len(placed) == 1:
                said = str(problem).replace(f"node {placed[0].number}", repr(placed[0].thing))
                self._problems.append(_Refused(placed[0].thing._blamed(ValueError(said)), placed[0], "position",
                                               partial(self._write_again, placed[0], "position")))
                return
            each = len(rows) // len(placed)
            for index, standing in enumerate(placed):
                self._place([standing], rows[index * each:(index + 1) * each])

    def _mount(self, holder: _Holder, parent: int | None) -> bool:
        """Mounts what came into a holder, in the order it stands there, and then what came into each group in it.

        It answers whether all of it stands now.
        """
        every = [*holder.things.values(), *([self._aside] if parent is None and self._aside is not None else ())]
        come = [standing for standing in every if standing.number is None and self._stands(standing)]
        if come:
            numbers = self._one_by_one(partial(self._kept.mount, parent),
                                       [(standing, self._mounted(standing)) for standing in come])
            for standing, number in zip(come, numbers):
                standing.number = number
                if number is not None:
                    self._numbered[number] = standing.thing
                # A thing comes with every other word than these: it is at rest in what holds it, and has all its part.
                standing.changed = {"position"} if standing.lowered is None and tuple(
                    standing.present[word] for word in _PLACED) != _AT_REST else set()
                standing.changed.update(word for word, unsaid in _PART.items() if standing.present.get(word, unsaid) != unsaid)
                self._changed[standing] = None
        order = [standing.number for standing in every if standing.number is not None]
        if order != holder.ordered:
            if order:
                self._kept.order(parent, order)
            holder.ordered = order
        whole = len(order) == len(every)
        for standing in every:
            if standing.holds is not None and standing.number is not None:
                whole = self._mount(standing.holds, standing.number) and whole
        return whole

    def _stands(self, standing: _Standing) -> bool:
        """Whether a thing that came can be mounted: one whose words do not go together is refused and waits for others."""
        if isinstance(standing.thing, (*_LIGHTS, Camera)):
            self._describe(standing)
            return standing.lowered is not None
        return standing.present.get("mesh", ...) is not None

    def _describe(self, standing: _Standing) -> None:
        """Has a light or a camera be what its words come to together, or as it was where they do not go together."""
        try:
            made = standing.thing._present(standing.present)
        except Exception as problem:
            refused = standing.thing._at_odds(following.refusal(f"in {standing.thing!r}", problem), standing.changed)
            self._problems.append(_Refused(refused, standing, again=partial(self._write_again, standing, "position")))
        else:
            standing.lowered = ("camera" if isinstance(standing.thing, Camera) else "light", made._lower())

    def _mounted(self, standing: _Standing) -> Any:
        if standing.holds is not None:
            return []
        if standing.lowered is not None:
            return standing.lowered
        assert standing.material is not None, "a body wears something once it was read"
        present = standing.present
        return (present["mesh"]._lower(), standing.material.number, _places(present["instances"]))

    def _look(self) -> None:
        """Names the camera the scene is seen through, where it states one, and refuses several with none named."""
        cameras = {camera.thing: camera.number for camera in self._cameras() if camera.number is not None}
        self._blind = None
        if self._camera is None and len(cameras) > 1:
            self._settled = False
            self._blind = (f"a scene with {len(cameras)} cameras in it is told which one it is seen through: scene(..., "
                           "camera=...)")
        seen = cameras.get(self._camera) if self._camera is not None else next(iter(cameras.values()), None)
        if seen != self._seen_through:
            self._kept.look_through(seen)
            self._seen_through = seen

    def _every(self, holder: _Holder) -> Iterable[_Standing]:
        for standing in holder.things.values():
            yield standing
            if standing.holds is not None:
                yield from self._every(standing.holds)

    def _stage(self, lowered: dict[str, Any], wears: dict[str, object], scale: float) -> _native.World:
        """The renderer readied with the scene at ``scale`` pixels a unit, for a frame on the device to draw."""
        pixels = (max(1, math.ceil(self.width * scale)), max(1, math.ceil(self.height * scale)))
        if self._renderer is None:
            self._renderer = _native.World(device(), *pixels)
        self._renderer.stage_kept(self._kept, wears, *pixels, samples_at(self._setting, scale, *pixels))
        return self._renderer

    def describe(self) -> str:
        """The scene as text, what is in a group set in under it, for reading and for comparing."""
        lines = [setting_described(self._setting)]
        if self._aside is not None:
            lines.append(self._aside.describe())
        elif not any(isinstance(standing.thing, Camera) for standing in self._every(self._root)):
            lines.append(Camera().describe())

        def say(holder: _Holder, within: str) -> None:
            for standing in holder.things.values():
                said = standing.describe()
                lines.extend(within + line for line in said.split("\n"))
                if standing.holds is not None:
                    say(standing.holds, within + "  ")

        say(self._root, "")
        return "\n".join(lines)


def _catch_up(stages: list[Stage]) -> None:
    """Has every scene of a sketch hold what it is given now, those on their way out aside, which read nothing any more."""
    if not any(stage._lists for stage in stages):
        return
    here: list[Stage] = []
    for stage in stages:
        if stage._owner is not None and stage._owner.has_left():
            # What it held may stand elsewhere in this very frame.
            stage.end()
        elif not stage._rests():
            here.append(stage)
    changed: dict[Stage, None] = {}
    while told := [holder for stage in here for holder in stage._lists]:
        found: list[tuple[_Holder, dict[SceneThing, Any]]] = []
        # What goes from anywhere goes first, so that it may come anywhere else. The outermost are asked before those in
        # them, since one in a group that goes is closed with it and is not to be asked or filled.
        for holder in sorted(told, key=lambda holder: holder.depth):
            if holder.closed:
                continue
            stage = holder.stage
            changed[stage] = None
            del stage._lists[holder]
            try:
                things = holder.opened()
            except Exception as problem:
                stage._problems.append(_Refused(blame(problem, "made here", holder.site), holder, again=holder.tell))
                continue
            for thing in [thing for thing in holder.things if thing not in things]:
                stage._let_go(holder, thing)
            found.append((holder, things))
        for holder, things in found:
            holder.stage._take(holder, things)
    for stage in changed:
        stage._stand_aside()


def _is_met(refused: _Refused) -> bool:
    """Whether what was refused is of what a ray meets, or of where that is."""
    of = refused.of
    if of.__class__ is _Standing:
        return isinstance(of.thing, (Body, Group))
    return of.__class__ is _Holder or refused.word in ("double_sided", "")


def _raise(problems: list[Exception]) -> None:
    """Raises the first of what is wrong, if anything is, which says the others with the lines of each."""
    if problems:
        raise beside(problems[0], problems[1:])


def _bare(material: Material) -> Material:
    """A material without the drawings it wears."""
    return replace(material, **{name: None for name, value in vars(material).items() if value.__class__ is Texture})


def _places(instances: Any) -> _native.Instances | None:
    return None if instances is None else instances._native
