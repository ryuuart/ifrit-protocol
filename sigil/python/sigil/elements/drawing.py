"""What a tree painted, and the drawing of what is another since.

The engine under a tree, ``sigil._native.Tree``, keeps what was drawn for
each mounted element in parts, and how each element stands in what holds
it, and puts the whole together. A :class:`Drawing` is the tree's hold on
it. Between paints it notes what the tree says of its elements: which are
mounted and in what order, which parts of one a change reached, and which
stand elsewhere. As the tree is painted it tells the engine that in one
batch of each kind, is answered the parts to draw, has the steps of
:mod:`~sigil.elements.paint` draw them, each from the element's own top
left corner, and hands the pictures over. So an element nothing reached is
never come to, and one that only moved is not drawn.

An author's own code, a step, a kind or a canvas's function, runs with
nothing of the engine in use, and may ask for what an element holds
through :func:`~sigil.elements.paint.children`.

A canvas's function is asked in every paint, since it may draw otherwise
each time. In the tree of a sketch that is a function it is followed: what
it read as it drew says when it is to be asked again, by a
:class:`~sigil.signals.run.Run`, and so for the function that moves the
pieces of a text.
"""

from __future__ import annotations

import math
from functools import partial
from itertools import count

from sigil import _native
from sigil._reports import names_a_line
from sigil.compositor import Node, is_maker, wanted
from sigil.draw import _UNPAINTED, Graphics, _State
from sigil.geometry import IDENTITY, Transform
from sigil.signals import owner as owners
from sigil.signals.run import Run
from . import effect, filtering
from . import paint as painting
from . import border as borders
from . import fill as laid
from . import shadow as shadows
from . import stroke as strokes
from . import thread as threads
from . import transform as transforming
from .kind import BOX as _CONTAINER
from .kind import CANVAS, TEXT, Kind
from .style import BOX as _DECLARED

__all__ = ["Drawing"]

_Engine = _native.Tree
_CUT, _BOX, _CONTENT, _STEPS, _OVER, _EFFECT = (_Engine.CUT, _Engine.BOX, _Engine.CONTENT, _Engine.STEPS, _Engine.OVER,
                                                _Engine.EFFECT)
_EVERY = _CUT | _BOX | _CONTENT | _STEPS | _OVER | _EFFECT

# The declarations without which a box draws nothing, and those without which nothing lies over what an element holds.
_BOXED = frozenset({"background", "box_shadow"}) | borders.NAMES
_LINED = frozenset({"stroke", "outline_color", "outline_style"})

# The classes of values that say the same whenever they are asked, with a tuple of them. A path is among them since
# an element holds a copy of its own. A function is not, nor a maker, nor a fill of an author's own class.
_SETTLED = frozenset({str, int, float, bool, type(None), shadows.Shadow, laid.LinearGradient, laid.RadialGradient,
                      laid.ConicGradient, _native.Gradient, _native.Image, _native.Pattern, _native.Path})

# The kinds that never say they are volatile, and so are not asked.
_STEADY = frozenset({type(_CONTAINER), type(TEXT)})

# How far from where layout put it an element is still taken to stand there, in units: what adding up in another
# order rounds by.
_THERE = 1e-9

# What tells the names one tree gives the compositions it shows from another's.
_trees = count(1)


class _Frame:
    """Where what an element holds is being drawn into: on a tree's surface, or by an author's drawing that paints it.

    ``placed`` is the element whose insides are drawn, or ``None`` for the
    whole tree, onto ``graphics`` as it stands, which ``owner`` is drawn
    on. ``state`` is the settings that reach an author's own drawing
    there, and ``given`` the parts drawn with them where they are not
    those the tree keeps parts drawn with. ``around`` says that the
    element itself is drawn too, its effect round it.
    """

    __slots__ = ("placed", "owner", "graphics", "state", "given", "around")

    def __init__(self, placed, owner, graphics, state, given, around=False):
        self.placed, self.owner, self.graphics, self.around = placed, owner, graphics, around
        self.state, self.given = state, given


class Drawing:
    """What one tree painted, kept from one paint to the next.

    A part of an element is identified by the element and stands until the
    element is marked for it, is said to draw it no more or is let go. The
    engine keeps the parts; this keeps, by the same terms, the
    compositions each of them shows, under names that last as long, and
    the picture last answered for as long as what is painted is the same.
    """

    def __init__(self, tree):
        self._tree = tree
        #: The tree of what is painted, as the engine has it.
        self.engine = _Engine()
        # Each mounted element, by what the engine calls it.
        self._placed: dict[int, object] = {}
        # What is to be told at the next paint: the parts marked of an
        # element, the elements to say anew what is drawn for, and those
        # that may stand otherwise.
        self._marks: dict[object, int] = {}
        self._stated: dict[object, None] = {}
        self._moved: dict[object, None] = {}
        # The elements whose box, strokes or shape may be drawn otherwise
        # with nothing about them changed, and those of an author's own
        # kind that may read what they hold as they paint, each with the
        # parts of it that are so. Those are drawn anew in every paint in
        # which it or anything in it is another.
        self._unsettled: dict = {}
        # The parts of each element that are drawn with the settings of
        # whoever paints it, by what the engine calls it: an author's own
        # steps, and what a kind of an author's own shows. The package's own
        # drawing sets all it draws with.
        self._takes: dict[int, int] = {}
        # What each composition the kept parts show is, by its name, and
        # the names those of each element have by part; and those that only
        # this paint, or a painting asked for outside one, shows: of parts
        # drawn for one reading alone, and of a part drawn again in it,
        # which steps that paint what they hold twice show both drawings
        # of. They are let go as the next begins.
        self._number = next(_trees)
        self._shows: dict[str, list] = {}
        self._names: dict[object, dict[int, list[str]]] = {}
        self._passing: dict[str, list] = {}
        # How often each part that shows one was drawn in the paint under
        # way, or in a painting asked for outside one, and which of the two
        # it is.
        self._times: dict[tuple, int] = {}
        self._outside = True
        # The parts drawn and not handed over, the elements they are of in
        # this paint, where drawing is going on, the innermost last, and
        # the elements whose steps or content are being drawn.
        self._done: list = []
        self._drew: set = set()
        self._frames: list[_Frame] = []
        self._authors: list = []
        # The graphics the package's own parts are drawn on in turn, as good as new after each.
        self._pen: Graphics | None = None
        #: The picture last answered.
        self.picture: _native.Picture | None = None
        # A picture as it was last named, with it as it was and the names.
        self._named: tuple | None = None
        # What each function that is followed read as it last drew, by the element it drew for, and the elements for
        # which some of that may be another since.
        self._runs: dict[object, Run] = {}
        self._told: dict[object, None] = {}
        # The elements on their way out whose function is followed. What each drew last stands, whatever it read is now,
        # and of one that was not drawn yet nothing is.
        self._resting: set = set()
        # Whether the last paint found nothing to draw, so that one before which nothing is noted finds the same.
        self._still = False
        #: How many elements had a part drawn, a paint each.
        self.recorded = 0

    @property
    def kept(self) -> int:
        """How many elements were painted as they were kept, in what was written again round one that is another."""
        return self.engine.counts()["kept"]

    # -- what the tree says of its elements -----------------------------------

    def mount(self, placed) -> None:
        """An element is mounted, the last in the one it is in."""
        placed._node = node = self.engine.mount(None if placed.parent is None else placed.parent._node)
        self._placed[node] = placed
        self._stated[placed] = self._moved[placed] = None

    def order(self, placed) -> None:
        """What an element holds is other elements, or in another order."""
        self.engine.order(placed._node, [child._node for child in placed.children])
        self._stated[placed] = None
        if not placed.element.kind._sets_out:
            # It may read what it holds as it paints, and may hold nothing any more.
            self.mark(placed, _CONTENT)

    def release(self, roots: list) -> None:
        """Elements are let go, each with all it holds, which :meth:`forget` is told of one by one."""
        self.engine.release([placed._node for placed in roots])

    def forget(self, placed) -> None:
        """Lets go of what is kept here of one element."""
        del self._placed[placed._node]
        self._marks.pop(placed, None)
        self._stated.pop(placed, None)
        self._moved.pop(placed, None)
        self._unsettled.pop(placed, None)
        self._takes.pop(placed._node, None)
        self._unfollow(placed)
        self._resting.discard(placed)
        self._unname(placed, _EVERY)

    def close(self) -> None:
        """Follows nothing any more, the whole of the tree being let go."""
        for run in self._runs.values():
            run.close()
        self._runs, self._told = {}, {}

    def mark(self, placed, parts: int) -> None:
        """Parts of an element would now be drawn otherwise. Said while the tree is painted, it is of the next paint."""
        if placed in self._resting:
            parts &= ~_CONTENT
        self._marks[placed] = self._marks.get(placed, 0) | parts

    def renew(self) -> None:
        """Has all that is drawn for every element drawn anew, since the functions that draw may be others."""
        for placed in self._placed.values():
            self.mark(placed, _EVERY)

    def rest(self, placed) -> None:
        """An element is on its way out: what a followed function drew for it stands, and the function is not run."""
        if self._is_followed(placed):
            self._unfollow(placed)
            self._resting.add(placed)
            self.mark(placed, 0)
            self._marks[placed] &= ~_CONTENT

    def wake(self, placed) -> None:
        """An element that was on its way out is not: its function is run again, and followed."""
        if placed in self._resting:
            self._resting.remove(placed)
            self.mark(placed, _CONTENT)

    def stated(self, placed) -> None:
        """What an element declares is another, so other parts of it may be drawn."""
        self._stated[placed] = None

    def moved(self, placed) -> None:
        """How an element stands in what holds it is another."""
        self._moved[placed] = None

    def resized(self) -> None:
        """The surface is another size, which an author's own kind may read of the graphics it paints on."""
        self._pen = None
        for placed in self._placed.values():
            if placed._draws[0] & _CONTENT and not placed.element.kind._sets_out:
                self.mark(placed, _CONTENT)

    def _tell(self) -> None:
        """Tells the engine what was noted since it was last told."""
        marks, stated, moved = self._marks, self._stated, self._moved
        if not (marks or stated or moved):
            return
        self._still = False
        engine = self.engine
        if stated:
            told = []
            for placed in stated:
                drawn = self._draws(placed)
                if drawn != placed._draws:
                    self._unname(placed, placed._draws[0] & ~drawn[0])
                    placed._draws = drawn
                    told.append((placed._node, *drawn))
            if told:
                engine.draws(told)
        if moved:
            engine.place([_placing(placed) for placed in moved])
        if self._unsettled:
            for placed in self._about((*marks, *stated, *moved)):
                self.mark(placed, self._unsettled[placed])
        if marks:
            engine.mark([(placed._node, parts) for placed, parts in marks.items()])
        self._marks, self._stated, self._moved = {}, {}, {}

    def _asked_again(self) -> None:
        """Marks what a followed function drew where something it read is another, and not only written."""
        told, self._told = self._told, {}
        try:
            for placed in told:
                run = self._runs.get(placed)
                if run is not None and run.is_over():
                    self.mark(placed, _CONTENT)
        except BaseException:
            self._told = {**told, **self._told}
            raise

    def _follow(self, placed, draw) -> None:
        """Has a function draw what an element shows, to be asked again once something it reads is another."""
        run = Run(draw, partial(self._hear, placed))
        try:
            run.first()
        except BaseException:
            run.close()
            raise
        self._runs[placed] = run

    def _hear(self, placed) -> None:
        """Notes, inside the write that did it, that something a function read may be another."""
        self._told[placed] = None

    def _unfollow(self, placed) -> None:
        run = self._runs.pop(placed, None)
        if run is not None:
            run.close()
            self._told.pop(placed, None)

    def _is_followed(self, placed) -> bool:
        """Whether what an element shows is drawn by a function that is asked again only once what it read is another."""
        return self._tree._follows_drawings and self._is_by_function(placed)

    @staticmethod
    def _is_by_function(placed) -> bool:
        """Whether a function of the author's has a hand in what an element shows, as in a canvas."""
        kind = placed.element.kind
        return kind is CANVAS or kind is TEXT and (
            placed.element.options["move"] is not None or threads.of(placed) is not None)

    def _about(self, reached) -> list:
        """The unsettled elements among some and those they are in."""
        seen, found = set(), []
        for placed in reached:
            while placed is not None and placed not in seen:
                seen.add(placed)
                if placed in self._unsettled:
                    found.append(placed)
                placed = placed.parent
        return found

    def _draws(self, placed) -> tuple[int, int, bool]:
        """The parts drawn for an element, those of them in every paint, and whether its steps paint what it holds."""
        own, element = placed.own, placed.element
        painters, parts, holds = element.painters, 0, False
        if painters is None:
            steps = painting.USUAL
            if getattr(element.kind.paint, "__func__", None) is not Kind.paint:
                parts = _CONTENT
            if own and not _BOXED.isdisjoint(own):
                parts |= _BOX
        else:
            steps = painting._named(painters)
            if painters:
                parts = _STEPS
                holds = painting.children in steps or any(getattr(step, "paints_children", False) for step in steps)
        if placed.children and any(painting.clips(placed)):
            parts |= _CUT
        if own:
            if not _LINED.isdisjoint(own):
                parts |= _OVER
            if not own.keys().isdisjoint(effect.STATED):
                parts |= _EFFECT
        unsettled = 0 if _says_the_same(placed) else _EVERY
        takes = parts & (_STEPS if element.kind._sets_out else _STEPS | _CONTENT)
        if takes:
            self._takes[placed._node] = takes
            if takes & _CONTENT and placed.children:
                unsettled |= _CONTENT
        else:
            self._takes.pop(placed._node, None)
        if unsettled:
            self._unsettled[placed] = unsettled
        else:
            self._unsettled.pop(placed, None)
        return (parts, parts & _STEPS, holds)

    # -- painting ---------------------------------------------------------------

    def whole(self) -> _native.Picture:
        """The whole tree as it stands, everything that is another drawn: the picture last answered while nothing is."""
        if self._told:
            self._asked_again()
        if self._still and not (self._marks or self._stated or self._moved):
            return self.picture
        self._tell()
        engine, number = self.engine, self.engine.paint
        self._begin()
        frame = _Frame(None, None, None, _State(), None)
        self._frames, self._outside = [frame], False
        try:
            asks = self._asks(None)
            self._serve(asks, frame)
            self._hand_over()
            picture = engine.picture()
            self._still = not asks
        except BaseException:
            # What was drawn before it is kept, and the rest is asked for again.
            self._hand_over()
            raise
        finally:
            self._frames, self._authors, self._outside = [], [], True
            self.recorded += len(self._drew)
            self._drew = set()
        if self.picture is None or max(engine.changes([self._tree._root._node])[0]) >= number:
            self.picture = picture
        return self.picture

    def wants(self, time: float) -> bool:
        """Whether the whole may be another picture at ``time``: something is noted, or shows what goes on by itself.

        What is drawn in every paint without its being known why, as an
        author's own steps are, is taken to go on.
        """
        if self._told:
            self._asked_again()
        if self.picture is None or self._marks or self._stated or self._moved:
            return True
        if self._still:
            return False
        for node, part in self.engine.asks(None, False):
            placed = self._placed[node]
            if any(self._shows[name][0]._wants(time) for name in self._names.get(placed, {}).get(part, ())):
                return True
            if part == _STEPS:
                return True
            if part == _CONTENT and not self._is_followed(placed):
                # A text that no function sets is asked for only for the compositions it is coloured with, each of
                # which was asked above.
                kind = placed.element.kind
                if (wanted(placed.element.content, time) if kind._shows_a_maker
                        else kind is not TEXT or self._is_by_function(placed)):
                    return True
            elif part == _EFFECT:
                mask = placed.own.get("mask_image")
                if (isinstance(mask, Node) or is_maker(mask)) and wanted(mask, time):
                    return True
        return False

    def _begin(self) -> None:
        """Begins a paint, or a painting asked for outside one, letting go of what only the last one showed.

        What the last one showed from there is drawn again before the
        whole is painted next, since a part that shows a composition is
        drawn at every paint.
        """
        self._times, self._passing = {}, {}

    def named(self, picture: _native.Picture, painter) -> _native.Picture:
        """A picture of the tree with every composition it shows composed by ``painter`` and named as its frame names it.

        With no painter at work it is the picture itself. It is the one
        answered before for the same picture while the names are the same.
        """
        if painter is None:
            return picture
        names = {name: painter.show(*made) for name, *made in self._made(picture)}
        if not names:
            return picture
        if self._named is None or self._named[0] is not picture or self._named[1] != names:
            # What is kept goes by its lasting names.
            renamed = picture.copy()
            renamed.rename_surfaces(names)
            self._named = (picture, names, renamed)
        return self._named[2]

    def _asks(self, within: int | None, itself: bool = False) -> list[tuple[int, int]]:
        """The parts to draw, those of an unsettled element among them where anything in it is drawn."""
        asks = self.engine.asks(within, itself)
        if asks and self._unsettled:
            about = self._about([self._placed[node] for node, _ in asks])
            if about:
                self.engine.mark([(placed._node, self._unsettled[placed]) for placed in about])
                asks = self.engine.asks(within, itself)
        return asks

    def _serve(self, asks: list[tuple[int, int]], frame: _Frame, otherwise=frozenset()) -> None:
        """Draws parts in the order they are painted, for the frame drawing is going on in.

        Those among ``otherwise`` are drawn for that frame alone, an
        author's own with its settings, and the rest are to be kept.
        """
        placed_by, drew, done = self._placed, self._drew, self._done
        for each in asks:
            node, part = each
            placed = placed_by[node]
            drew.add(node)
            if part == _CUT:
                self.engine.cut(node, painting._cut(placed))
            elif each in otherwise:
                frame.given.append((node, part, self._drawn(placed, part, frame.state, frame.given)[0]))
            else:
                done.append((node, part, *self._drawn(placed, part)))

    def _drawn(self, placed, part: int, state=None, given=None) -> tuple[_native.Picture, bool]:
        """One part of an element as :meth:`_draw` draws it, or its error, which names a line of the sketch."""
        try:
            return self._draw(placed, part, state, given)
        except Exception as problem:
            # One of an author's own function names the line in that already.
            named = problem if names_a_line(problem) else self._tree._blamed(problem, placed)
            component = self._tree._component_of(placed)
            if component is not None:
                component.break_off(named)
                if component.ended_on_its_way_out():
                    # Nothing takes its place there any more.
                    return _native.Picture(), False
            raise named

    def _draw(self, placed, part: int, state, given) -> tuple[_native.Picture, bool]:
        """One part of an element, from its own corner, and whether it read what the tree is not told of.

        ``state`` is the settings an author's own drawing starts with, where
        they are others than a new graphics has, and ``given`` the parts
        drawn with them so far.
        """
        volatile, kind = False, placed.element.kind
        lent = part == _BOX or part == _OVER or part == _CONTENT and kind._sets_out
        if part == _EFFECT:
            graphics, volatile = owners.run(owners.DRAWING, self._effected, placed, given)
        elif lent:
            # Taken while it is drawn on, so one that a drawing broke off is not drawn on again.
            graphics, self._pen = self._pen or Graphics(self._tree.width, self._tree.height), None
        else:
            graphics = Graphics(self._tree.width, self._tree.height)
            if state is not None:
                graphics._state = state.copy()
        if part == _BOX:
            # A function an author gave for a fill or a shape is run in it.
            owners.run(owners.DRAWING, painting.box, graphics, placed)
        elif part == _OVER:
            painters = placed.element.painters
            owners.run(owners.DRAWING, painting._over, graphics, placed,
                       painting.USUAL if painters is None else painting._named(painters))
        elif part != _EFFECT:
            # An author's own may have what an element holds painted onto it.
            self._authors.append(placed)
            try:
                if part == _CONTENT:
                    kept = state is None
                    if kept and self._runs:
                        self._unfollow(placed)
                    if not self._is_followed(placed):
                        owners.run(owners.DRAWING, painting.content, graphics, placed)
                        volatile = kind.__class__ not in _STEADY and bool(kind.volatile(placed))
                    elif kept and placed in self._resting:
                        # Asked for because it was never drawn, as one that was transparent until now. What the function
                        # reads may be gone.
                        pass
                    elif kept:
                        self._follow(placed, partial(owners.run, owners.DRAWING, painting.content, graphics, placed))
                    else:
                        # What is drawn for one reading alone is asked for again by whoever read it.
                        owners.run(owners.DRAWING, painting.content, graphics, placed)
                else:
                    owners.run(owners.DRAWING, self._step, graphics, placed)
            finally:
                self._authors.pop()
        picture = graphics.finish()
        if graphics._shown:
            volatile = True
        if graphics._shows or placed in self._names:
            self._name(placed, part, graphics, given is not None)
        if lent:
            graphics.picture, graphics._shows, graphics._shown = _native.Picture(), [], 0
            if kind is not TEXT or part != _CONTENT:
                # A text sets nothing that outlasts it.
                graphics._state = _State()
            self._pen = graphics
        return picture, volatile

    @staticmethod
    def _step(graphics: Graphics, placed) -> None:
        """Runs the steps of an element's ``paint``."""
        for step in placed.element.painters:
            # What one step leaves the graphics set to is not the next one's.
            with graphics.state():
                painting.started(graphics, placed)
                step(graphics, placed)

    def _name(self, placed, part: int, graphics: Graphics, passing: bool) -> None:
        """Keeps what each composition a part shows is, by its name.

        In a paint each is named for the part, so that a part that shows as
        many as before is the part it was. Outside one each has a name of
        its own, since whoever asked for the painting may keep it beside
        another of the same element. A part drawn ``passing`` is for one
        reading alone, and those it had stand.
        """
        shows, others = self._shows, self._passing
        entered = {name: made for name, *made in graphics._shows if name not in shows and name not in others}
        self._times[placed, part] = times = self._times.get((placed, part), 0) + 1
        if passing:
            others.update(entered)
            return
        self._unname(placed, part, times > 1)
        if not entered:
            return
        if not self._outside:
            lasting = {name: f"{_UNPAINTED}{self._number}.{placed._node}.{part}.{place}.{times}"
                       for place, name in enumerate(entered)}
            graphics.picture.rename_surfaces(lasting)
            entered = {lasting[name]: made for name, made in entered.items()}
        self._names.setdefault(placed, {})[part] = list(entered)
        shows.update(entered)

    def _unname(self, placed, parts: int, passing: bool = False) -> None:
        """Lets go of the compositions that parts of an element show, or with ``passing`` once this paint is over."""
        names = self._names.get(placed)
        if names is None:
            return
        for part in [part for part in names if parts & part]:
            for name in names.pop(part):
                made = self._shows.pop(name)
                if passing:
                    self._passing[name] = made
        if not names:
            del self._names[placed]

    def _hand_over(self) -> None:
        """Hands the engine every part drawn and kept that it does not have yet."""
        if self._done:
            # The list itself is emptied, which whoever draws goes on adding to.
            done = self._done.copy()
            self._done.clear()
            self.engine.drawn(done)

    # -- for an author's drawing that paints what an element holds ------------------

    def children(self, graphics: Graphics, placed) -> None:
        """Paints what an element holds onto a graphics, as :func:`~sigil.elements.paint.children` says."""
        self._ready()
        self._lay(graphics, self._painted(graphics, placed))

    def subtree(self, graphics: Graphics, placed, origin: tuple[float, float]) -> None:
        """Paints an element and what it holds onto a graphics, as :func:`~sigil.elements.paint.subtree` says."""
        self._ready()
        _, transform, _, opacity, blend, blur, _ = _placing(placed)
        if opacity <= 0.0:
            return
        corner = (0.0, 0.0) if placed.parent is None else placed.parent._origin
        with graphics.state():
            graphics.translate(corner[0] - origin[0], corner[1] - origin[1])
            graphics._state.transform = graphics.transform @ Transform(transform)
            picture = self._painted(graphics, placed, True)
            if opacity < 1.0 or blend != "normal" or blur > 0.0:
                with graphics.layer(opacity=min(opacity, 1.0), blend_mode=blend, blur=blur or None):
                    self._lay(graphics, picture)
            else:
                self._lay(graphics, picture)

    def _ready(self) -> None:
        """Has the engine know what is mounted as it is, outside a paint too, and everything drawn so far."""
        if not self._frames:
            self._tree.lay_out()
            if self._told:
                self._asked_again()
            self._tell()
            self._begin()
        self._hand_over()

    def _painted(self, graphics: Graphics, placed, around: bool = False) -> _native.Picture:
        """What an element holds, or with ``around`` it with that, for a graphics to lay down, all that is another drawn.

        Where the graphics has other settings than a step starts with, they
        reach an author's own drawing in it: that is drawn with them, for
        this reading alone, and so are the effects of the elements it is
        in. All else is as the tree keeps it.
        """
        engine, node = self.engine, placed._node
        asks = self._asks(node, around)
        outer = self._frames[-1] if self._frames else None
        state, given = (_State(), None) if outer is None else (outer.state, outer.given)
        otherwise: set = set()
        if given is not None or not _alike(graphics._state, state, placed):
            every, takes = engine.every(node, around), self._takes
            otherwise = {each for each in every if takes.get(each[0], 0) & each[1]}
            if otherwise:
                within = self._around({each[0] for each in otherwise}, placed, around)
                otherwise.update((each, _EFFECT) for each in within)
                asked = set(asks)
                asks = [each for each in every if each in otherwise or each in asked]
                state, given = graphics._state.copy(), [] if given is None else given
                state.transform = IDENTITY
            else:
                state, given = _State(), None
        if not asks:
            return engine.whole_of(node) if around else engine.children(node)
        frame = _Frame(placed, self._authors[-1] if self._authors else None, graphics, state, given, around)
        self._frames.append(frame)
        try:
            self._serve(asks, frame, otherwise)
            self._hand_over()
            return engine.whole_of(node, given) if around else engine.children(node, given)
        finally:
            self._frames.pop()
            if not self._frames:
                # Nobody else hands over what was drawn before something raised.
                self._hand_over()

    def _around(self, nodes: set[int], placed, itself: bool) -> set[int]:
        """Some elements in another, and every element between them and that one, with ``itself`` that one too."""
        found = {placed._node} if itself else set()
        for node in nodes:
            each = self._placed[node]
            while each is not placed and each._node not in found:
                found.add(each._node)
                each = each.parent
        return found

    def _lay(self, graphics: Graphics, picture: _native.Picture) -> None:
        """Lays a picture of elements down where a graphics stands, the compositions in it entered there."""
        if not len(picture):
            return
        graphics.picture.append(picture, graphics._state.transform.coefficients)
        shown = self._made(picture)
        graphics._shown += len(shown)
        entered = {name for name, *_ in graphics._shows}
        graphics._shows += [show for show in shown if show[0] not in entered]

    def _made(self, picture: _native.Picture) -> list[list]:
        """What each composition a picture of elements shows is, beside the name it has there."""
        shows, passing = self._shows, self._passing
        if not (shows or passing):
            return []
        return [[name, *made] for name in picture.surfaces()
                if (made := shows.get(name) or passing.get(name)) is not None]

    def _seen(self, picture: _native.Picture) -> Graphics:
        """A picture of elements as a graphics that shows what it shows."""
        graphics = Graphics(self._tree.width, self._tree.height, picture=picture)
        graphics._shows = self._made(picture)
        return graphics

    # -- effects ---------------------------------------------------------------------

    def _effected(self, placed, given: list | None) -> tuple[Graphics, bool]:
        """What the filters, the backdrop and the mask of an element make of what it and all it holds draw."""
        self._hand_over()
        inside = self.engine.inside(placed._node, given)
        graphics, corner = Graphics(self._tree.width, self._tree.height), None
        # Either is made for where the element stands, and the first of what is beneath it.
        volatile = bool(placed.own.get("backdrop_filter")) or filtering.composes(placed.own)
        if volatile:
            standing, graphics._read, plain = self._standing(placed)
            graphics._enlarged = _enlargement(standing)
            if plain and all(math.isclose(one, other, abs_tol=_THERE) for one, other
                             in zip(standing.coefficients, (1.0, 0.0, 0.0, 1.0, *placed._origin))):
                corner = placed._origin
        filtering.paint(graphics, placed, self._seen(inside), partial(self._beneath, placed), corner,
                        None if self._outside else self._times.get((placed, _EFFECT), 0))
        return graphics, volatile

    def _standing(self, placed, frame: int = -1) -> tuple[Transform, float, bool]:
        """Where an element stands on the surface, how finely it is read there, and whether it stands there plainly.

        It is read so many times finer than at the frame's own pixels. It
        stands there plainly where it is drawn onto the surface itself,
        and not into something laid down there later. ``frame`` is the one
        of those drawing goes on in that the element is drawn for.
        """
        frame %= len(self._frames)
        here = self._frames[frame]
        holds, standing, read, plain = here.placed, IDENTITY, 1.0, True
        if here.owner is not None:
            standing, read, plain = self._read_within(here.owner, *self._standing(here.owner, frame - 1))
        elif here.graphics is not None:
            plain = False
        if here.graphics is not None:
            standing = standing @ here.graphics.transform
        if placed is holds:
            return standing, read, plain
        between, above = [], placed.parent
        while above is not None and above is not holds:
            between.append(above)
            above = above.parent
        if above is not holds:
            # The drawing of an element it is not in paints it.
            return standing, read, False
        if here.around:
            between.append(holds)
        node = None if holds is None else holds._node
        for each in reversed(between):
            if _effected(each):
                there = standing if each is holds else standing @ Transform(self.engine.placement(each._node, node))
                _, read, plain = self._read_within(each, there, read, plain)
        return standing @ Transform(self.engine.placement(placed._node, node)), read, plain

    @staticmethod
    def _read_within(placed, standing: Transform, read: float, plain: bool) -> tuple[Transform, float, bool]:
        """What :meth:`_standing` answers of an element, for what is in it."""
        if _effected(placed):
            plain = False
            if filtering.composes(placed.own):
                read *= filtering.density(_enlargement(standing), read, placed._place.width, placed._place.height)
        return standing, read, plain

    def _beneath(self, placed) -> tuple[Graphics, Transform]:
        """What was painted beneath an element so far, and where the element's corner is in it.

        It is all on the surface, or, in an element with an effect, all
        that one drew, which is worked on apart from what is beneath it.
        """
        engine, node, at, over = self.engine, placed, IDENTITY, None
        for frame in reversed(self._frames):
            holds, graphics, picture = frame.placed, frame.graphics, over or _native.Picture()
            above = holds if node is holds else node.parent
            while above is not None and above is not holds and not _effected(above):
                above = above.parent
            if node is not holds and (above is not None or holds is None):
                given, within = frame.given, None if above is None else above._node
                if above is holds and holds is not None and not frame.around:
                    # Of the element itself, only what is on the graphics so far is there.
                    alone = [(within, part, _native.Picture()) for part in (_BOX, _CONTENT, _STEPS)
                             if holds._draws[0] & part]
                    given = [*(given or ()), *alone]
                picture = engine.beneath(node._node, within, given, over)
                at = Transform(engine.placement(node._node, within)) @ at
                if above is not holds or frame.around and _effected(holds):
                    return self._seen(picture), at
            if graphics is None:
                return self._seen(picture), at
            self._passing.update({name: made for name, *made in graphics._shows if name not in self._shows})
            over = graphics.picture.copy()
            over.append(picture, graphics.transform.coefficients)
            # The layers open round it are closed over what they hold so far.
            for _ in range(graphics._layers):
                over.pop()
            at, node = graphics.transform @ at, frame.owner
            if node is None:
                break
            if node._draws[0] & _BOX:
                # What it shows is drawn over its box.
                shown, over = over, (engine.part(node._node, _BOX) or _native.Picture()).copy()
                over.append(shown, IDENTITY.coefficients)
            if _effected(node):
                break
        return self._seen(over), at


def _alike(state: _State, drawn_with: _State, placed) -> bool:
    """Whether an author's drawing in an element comes out the same from either settings.

    Its fill is set for whatever is drawn, and so is every setting of type
    the element has.
    """
    return (state.unplaced()[1:9] == drawn_with.unplaced()[1:9] and state.align == drawn_with.align
            and state.even_odd == drawn_with.even_odd and state.type.keys() <= placed.inherited.keys())


def _effected(placed) -> bool:
    """Whether an element is drawn apart for an effect to be made of it."""
    return bool(placed._draws[0] & _EFFECT)


def _placing(placed) -> tuple:
    """How an element stands in what holds it, as the engine takes it."""
    own, place, (across, down) = placed.own, placed._place, placed._offset
    transform = (1.0, 0.0, 0.0, 1.0, place.x + across, place.y + down)
    hidden = not painting.shown(placed)
    if not own:
        return (placed._node, transform, place.z_index, 1.0, "normal", 0.0, hidden)
    moved = transforming.matrix(own, place.width, place.height, place.x, place.y)
    if moved is not None:
        transform = (Transform(transform) @ moved).coefficients
    return (placed._node, transform, place.z_index, own.get("opacity", 1.0), own.get("mix_blend_mode", "normal"),
            own.get("blur", 0.0), hidden)


def _says_the_same(placed) -> bool:
    """Whether an element's box and lines are known to be drawn the same while it states the same and stands the same."""
    if placed._place.border.__class__ is not tuple:
        return False
    for name, value in placed.own.items():
        if value.__class__ not in _SETTLED and name in _DECLARED and not _settled(value):
            return False
    return True


def _settled(value) -> bool:
    if value.__class__ is strokes.Stroke:
        return _settled(value.paint)
    return value.__class__ in _SETTLED or value.__class__ is tuple and all(map(_settled, value))


def _enlargement(standing: Transform) -> float:
    """How many times larger than its units what stands so is laid down, the more so of its two directions."""
    across, skew, lean, down, _, _ = standing.coefficients
    return max(math.hypot(across, skew), math.hypot(lean, down))
