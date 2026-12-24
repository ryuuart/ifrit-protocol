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
"""

from __future__ import annotations

import math
from functools import partial
from itertools import count

from sigil import _native
from sigil.draw import _UNPAINTED, Graphics, _State
from sigil.geometry import IDENTITY, Transform
from . import effect, filtering
from . import paint as painting
from . import border as borders
from . import fill as laid
from . import shadow as shadows
from . import stroke as strokes
from . import transform as transforming
from .kind import BOX as _CONTAINER
from .kind import TEXT, Kind
from .style import BOX as _DECLARED

__all__ = ["Drawing"]

_Engine = _native.Tree
_CUT, _BOX, _CONTENT, _STEPS, _OVER, _EFFECT = (_Engine.CUT, _Engine.BOX, _Engine.CONTENT, _Engine.STEPS, _Engine.OVER,
                                                _Engine.EFFECT)
_EVERY = _CUT | _BOX | _CONTENT | _STEPS | _OVER | _EFFECT

# The declarations without which a box draws nothing, and those without which nothing lies over what an element holds.
_BOXED = frozenset({"fill", "box_shadow"}) | borders.NAMES
_LINED = frozenset({"stroke", "outline_color", "outline_style"})

# The classes of values that say the same whenever they are asked, with a tuple of them. A path is among them since
# an element holds a copy of its own. A function is not, nor a maker, nor a fill of an author's own class.
_SETTLED = frozenset({str, int, float, bool, type(None), shadows.Shadow, laid.Linear, laid.Radial, laid.Sweep,
                      _native.Gradient, _native.Image, _native.Pattern, _native.Path})

# The kinds that never say they are volatile, and so are not asked.
_STEADY = frozenset({type(_CONTAINER), type(TEXT)})

# How far from where layout put it an element is still taken to stand there, in units: what adding up in another
# order rounds by.
_THERE = 1e-9

# What tells the names one tree gives the compositions it shows from another's.
_trees = count(1)


class _Frame:
    """Where what an element holds is being drawn into: on a tree's surface, or by a step that paints it.

    ``placed`` is the element whose insides are drawn, or ``None`` for the
    whole tree, onto ``graphics`` as it stands, whose steps ``owner``
    paints. ``state`` is the settings it is drawn with, and ``given`` the
    parts drawn with them where they are not those the tree keeps parts
    drawn with. ``around`` says that the element itself is drawn too, its
    effect round it.
    """

    __slots__ = ("placed", "owner", "graphics", "state", "given", "around", "pen")

    def __init__(self, placed, owner, graphics, state, given, around=False):
        self.placed, self.owner, self.graphics, self.around = placed, owner, graphics, around
        self.state, self.given = state, given
        # The graphics the package's own boxes and contents are drawn on in turn, as good as new after each.
        self.pen: Graphics | None = None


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
        # What each composition the kept parts show is, by its name, and
        # the names those of each element have by part; and those of parts
        # drawn for one reading alone, let go as the paint ends.
        self._number = next(_trees)
        self._shows: dict[str, list] = {}
        self._names: dict[object, dict[int, list[str]]] = {}
        self._passing: dict[str, list] = {}
        # How often each part that shows one was drawn in the paint under way, and the
        # names a part drawn again in one had till then: steps that paint
        # what they hold twice show both, until they are run again in the
        # next paint.
        self._times: dict[tuple, int] = {}
        self._outgoing: list[str] = []
        # The parts drawn and not handed over, the elements they are of in
        # this paint, where drawing is going on, the innermost last, and
        # the element whose steps are.
        self._done: list = []
        self._drew: set = set()
        self._frames: list[_Frame] = []
        self._stepping: list = []
        #: The picture last answered.
        self.picture: _native.Picture | None = None
        # A picture as it was last named, with it as it was and the names.
        self._named: tuple | None = None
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
        for names in self._names.pop(placed, {}).values():
            for name in names:
                del self._shows[name]

    def mark(self, placed, parts: int) -> None:
        """Parts of an element would now be drawn otherwise. Said while the tree is painted, it is of the next paint."""
        self._marks[placed] = self._marks.get(placed, 0) | parts

    def stated(self, placed) -> None:
        """What an element declares is another, so other parts of it may be drawn."""
        self._stated[placed] = None

    def moved(self, placed) -> None:
        """How an element stands in what holds it is another."""
        self._moved[placed] = None

    def resized(self) -> None:
        """The surface is another size, which an author's own kind may read of the graphics it paints on."""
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
        if parts & _CONTENT and placed.children and not element.kind._sets_out:
            unsettled |= _CONTENT
        if unsettled:
            self._unsettled[placed] = unsettled
        else:
            self._unsettled.pop(placed, None)
        return (parts, parts & _STEPS, holds)

    # -- painting ---------------------------------------------------------------

    def whole(self) -> _native.Picture:
        """The whole tree as it stands, everything that is another drawn: the very picture last answered while nothing is."""
        if self._still and not (self._marks or self._stated or self._moved):
            return self.picture
        self._tell()
        engine, number = self.engine, self.engine.paint
        self._frames = [_Frame(None, None, None, _State(), None)]
        # The steps that showed these are run in this paint, or are not in what it shows.
        for name in self._outgoing:
            del self._shows[name]
        self._outgoing = []
        try:
            asks = self._asks(None)
            self._serve(asks)
            self._hand_over()
            picture = engine.picture()
            self._still = not asks
        except BaseException:
            # What was drawn before it is kept, and the rest is asked for again.
            self._hand_over()
            raise
        finally:
            self._frames, self._stepping, self._passing, self._times = [], [], {}, {}
            self.recorded += len(self._drew)
            self._drew = set()
        if self.picture is None or max(engine.changes([self._tree._root._node])[0]) >= number:
            self.picture = picture
        return self.picture

    def named(self, picture: _native.Picture, painter) -> _native.Picture:
        """A picture of the tree with every composition it shows composed by ``painter`` and named as its frame names it.

        With no painter at work it is the picture itself. It is the one
        answered before for the same picture while the names are the same.
        """
        if painter is None or not self._shows:
            return picture
        names = {name: painter.show(*self._shows[name]) for name in picture.surfaces() if name in self._shows}
        if not names:
            return picture
        if self._named is None or self._named[0] is not picture or self._named[1] != names:
            # What is kept goes by its lasting names.
            renamed = picture.copy()
            renamed.rename_surfaces(names)
            self._named = (picture, names, renamed)
        return self._named[2]

    def _asks(self, within: int | None) -> list[tuple[int, int]]:
        """The parts to draw, those of an unsettled element among them where anything in it is drawn."""
        asks = self.engine.asks(within)
        if asks and self._unsettled:
            about = self._about([self._placed[node] for node, _ in asks])
            if about:
                self.engine.mark([(placed._node, self._unsettled[placed]) for placed in about])
                asks = self.engine.asks(within)
        return asks

    def _serve(self, asks: list[tuple[int, int]]) -> None:
        """Draws parts in the order they are painted, for the frame drawing is going on in."""
        placed_by, drew, frame = self._placed, self._drew, self._frames[-1]
        given, done = frame.given, self._done
        for node, part in asks:
            placed = placed_by[node]
            drew.add(node)
            if part == _CUT:
                self.engine.cut(node, painting._cut(placed))
                continue
            picture, reads = self._drawn(placed, part, frame)
            if given is None:
                done.append((node, part, picture, reads))
            else:
                given.append((node, part, picture))

    def _drawn(self, placed, part: int, frame: _Frame) -> tuple[_native.Picture, int]:
        """One part of an element, from its own corner, and what it read that the tree is not told of."""
        reads, kind = 0, placed.element.kind
        if part == _EFFECT:
            graphics, reads = self._effected(placed)
        elif part == _STEPS:
            graphics = self._graphics(frame)
            self._stepping.append(placed)
            try:
                for step in placed.element.painters:
                    # What one step leaves the graphics set to is not the next one's.
                    with graphics.state():
                        painting.started(graphics, placed)
                        step(graphics, placed)
            finally:
                self._stepping.pop()
        else:
            if part != _CONTENT or kind._sets_out:
                # Taken from the frame while it is drawn on, so one that a drawing broke off is not drawn on again.
                graphics, frame.pen = frame.pen or self._graphics(frame), None
            else:
                graphics = self._graphics(frame)
            if part == _CONTENT:
                painting.content(graphics, placed)
                if kind.__class__ not in _STEADY and kind.volatile(placed):
                    reads = _Engine.READS_OTHER
            elif part == _BOX:
                painting.box(graphics, placed)
            else:
                painters = placed.element.painters
                painting._over(graphics, placed, painting.USUAL if painters is None else painting._named(painters))
        picture = graphics.finish()
        if graphics._shown:
            reads |= _Engine.READS_OTHER
        if graphics._shows or placed in self._names:
            self._name(placed, part, graphics, frame)
        if part == _BOX or part == _OVER or part == _CONTENT and kind._sets_out:
            graphics.picture, graphics._shows, graphics._shown = _native.Picture(), [], 0
            if kind is not TEXT or part != _CONTENT:
                # A text sets nothing that outlasts it.
                graphics._state = frame.state.copy()
            frame.pen = graphics
        return picture, reads

    def _graphics(self, frame: _Frame) -> Graphics:
        """A graphics as large as the surface, with nothing on it and the settings ``frame`` draws with."""
        graphics = Graphics(self._tree.width, self._tree.height)
        graphics._state = frame.state.copy()
        return graphics

    def _name(self, placed, part: int, graphics: Graphics, frame: _Frame) -> None:
        """Gives the compositions a part shows names that stand for as long as the part shows as many."""
        entered = {name: made for name, *made in graphics._shows if name not in self._shows}
        self._times[placed, part] = times = self._times.get((placed, part), 0) + 1
        if frame.given is not None:
            self._passing.update(entered)
            return
        names = self._names.setdefault(placed, {})
        for name in names.pop(part, ()):
            if times > 1:
                self._outgoing.append(name)
            else:
                del self._shows[name]
        if entered:
            lasting = {name: f"{_UNPAINTED}{self._number}.{placed._node}.{part}.{place}.{times}"
                       for place, name in enumerate(entered)}
            graphics.picture.rename_surfaces(lasting)
            names[part] = list(lasting.values())
            self._shows.update((lasting[name], made) for name, made in entered.items())
        elif not names:
            del self._names[placed]

    def _hand_over(self) -> None:
        """Hands the engine every part drawn and kept that it does not have yet."""
        if self._done:
            # The list itself is emptied, which whoever draws goes on adding to.
            done = self._done.copy()
            self._done.clear()
            self.engine.drawn(done)

    # -- for steps that paint what an element holds -------------------------------

    def children(self, graphics: Graphics, placed) -> None:
        """Paints what an element holds onto a graphics, as :func:`~sigil.elements.paint.children` says."""
        frame, node = self._entered(graphics, placed), placed._node
        self._frames.append(frame)
        try:
            if frame.given is None:
                self._serve(self._asks(node))
                self._hand_over()
                picture = self.engine.children(node)
            else:
                self._serve(self.engine.every(node))
                picture = self.engine.children(node, frame.given)
        finally:
            self._frames.pop()
        self._lay(graphics, picture)

    def subtree(self, graphics: Graphics, placed, origin: tuple[float, float]) -> None:
        """Paints an element and what it holds onto a graphics, as :func:`~sigil.elements.paint.subtree` says."""
        self._ready()
        node, transform, _, opacity, blend, blur, _ = _placing(placed)
        if opacity <= 0.0:
            return
        corner = (0.0, 0.0) if placed.parent is None else placed.parent._origin
        with graphics.state():
            graphics.translate(corner[0] - origin[0], corner[1] - origin[1])
            graphics.apply(Transform(transform))
            frame = self._entered(graphics, placed, True)
            self._frames.append(frame)
            try:
                picture = self._standing_alone(placed, frame)
            finally:
                self._frames.pop()
            if opacity < 1.0 or blend != "normal" or blur > 0.0:
                with graphics.layer(opacity=min(opacity, 1.0), blend=blend, blur=blur or None):
                    self._lay(graphics, picture)
            else:
                self._lay(graphics, picture)

    def _standing_alone(self, placed, frame: _Frame) -> _native.Picture:
        """All an element and what it holds draw, its own parts drawn for this and those in it where they are another."""
        engine, node, given = self.engine, placed._node, frame.given
        parts, _, holds = placed._draws
        self._serve([(node, part) for part in (_CUT, _BOX, _CONTENT, _STEPS) if parts & part])
        if not holds:
            self._serve(self._asks(node) if given is None else engine.every(node))
        if parts & _OVER:
            self._serve([(node, _OVER)])
        if parts & _EFFECT:
            self._serve([(node, _EFFECT)])
            return (self._done if given is None else given)[-1][2]
        self._hand_over()
        return engine.inside(node) if given is None else engine.inside(node, given)

    def _ready(self) -> None:
        """Has the engine know what is mounted as it is, outside a paint too, and everything drawn so far."""
        if not self._frames:
            self._tree.lay_out()
            self._tell()
            self._passing = {}
        self._hand_over()

    def _entered(self, graphics: Graphics, placed, around: bool = False) -> _Frame:
        """What an element holds, or with ``around`` it with that, about to be drawn onto a graphics."""
        self._ready()
        outer = self._frames[-1] if self._frames else None
        drawn_with = _State() if outer is None else outer.state
        given = None if outer is None else outer.given
        state = graphics._state
        # Its fill is set for whatever is drawn, and so is every setting of type the element has.
        if not (state.unplaced()[1:9] == drawn_with.unplaced()[1:9] and state.align == drawn_with.align
                and state.even_odd == drawn_with.even_odd and state.type.keys() <= placed.inherited.keys()):
            drawn_with = state.copy()
            drawn_with.transform = IDENTITY
            given = [] if given is None else given
        return _Frame(placed, self._stepping[-1] if self._stepping else None, graphics, drawn_with, given, around)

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
        if not (self._shows or self._passing):
            return []
        return [[name, *made] for name in picture.surfaces()
                if (made := self._shows.get(name) or self._passing.get(name)) is not None]

    def _seen(self, picture: _native.Picture) -> Graphics:
        """A picture of elements as a graphics that shows what it shows."""
        graphics = Graphics(self._tree.width, self._tree.height, picture=picture)
        graphics._shows = self._made(picture)
        return graphics

    # -- effects ---------------------------------------------------------------------

    def _effected(self, placed) -> tuple[Graphics, int]:
        """What the filters, the backdrop and the mask of an element make of what it and all it holds draw."""
        self._hand_over()
        given = self._frames[-1].given
        inside = self.engine.inside(placed._node) if given is None else self.engine.inside(placed._node, given)
        graphics, reads, corner = Graphics(self._tree.width, self._tree.height), 0, None
        if placed.own.get("backdrop_filter"):
            reads = _Engine.READS_PLACEMENT | _Engine.READS_BENEATH
        if filtering.composes(placed.own):
            reads |= _Engine.READS_PLACEMENT
        if reads:
            standing, graphics._read, plain = self._standing(placed)
            graphics._enlarged = _enlargement(standing)
            if plain and all(math.isclose(one, other, abs_tol=_THERE) for one, other
                             in zip(standing.coefficients, (1.0, 0.0, 0.0, 1.0, *placed._origin))):
                corner = placed._origin
        filtering.paint(graphics, placed, self._seen(inside), partial(self._beneath, placed), corner,
                        self._times.get((placed, _EFFECT), 0))
        return graphics, reads

    def _standing(self, placed, frame: int = -1) -> tuple[Transform, float, bool]:
        """Where an element stands on the surface, how finely it is read there, and whether it stands there plainly.

        It is read so many times finer than at the frame's own pixels. It stands there plainly where it is drawn onto the surface itself,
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
            # The steps of an element it is not in draw it.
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
                read *= filtering.density(_enlargement(standing), read, placed.place.width, placed.place.height)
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
                    # Of the element itself, only what its steps drew so far is there, on the graphics.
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
            if node is None or _effected(node):
                break
        return self._seen(over), at


def _effected(placed) -> bool:
    """Whether an element is drawn apart for an effect to be made of it."""
    return bool(placed._draws[0] & _EFFECT)


def _placing(placed) -> tuple:
    """How an element stands in what holds it, as the engine takes it."""
    own, place, (across, down) = placed.own, placed.place, placed._offset
    transform = (1.0, 0.0, 0.0, 1.0, place.x + across, place.y + down)
    hidden = not painting.shown(placed)
    if not own:
        return (placed._node, transform, place.z, 1.0, "normal", 0.0, hidden)
    moved = transforming.matrix(own, place.width, place.height, place.x, place.y)
    if moved is not None:
        transform = (Transform(transform) @ moved).coefficients
    return (placed._node, transform, place.z, own.get("opacity", 1.0), own.get("blend", "normal"), own.get("blur", 0.0),
            hidden)


def _says_the_same(placed) -> bool:
    """Whether an element's box and lines are known to be drawn the same while it states the same and stands the same."""
    if placed.place.border.__class__ is not tuple:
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
