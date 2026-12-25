"""A sketch's new code given to the functions that are already running.

Where a save edited nothing that a body of the sketch ran, none is run
again: :func:`take_in_place` gives each function that is held the code of the
function it became, the classes their new methods, and the names at the top
of the file what they are now. So every variable, signal and thing goes on as
it was.

What a body ran is told by what is written: the body itself, the functions
within it but those it gave to be called later, the functions at the top of
the file that it reads and what those run in turn, and the methods it asks
for by name. A name at the top of the file that any of those reads is
something the body made things of.
"""

from __future__ import annotations

import ast
import dis
import gc
import types
from collections.abc import Callable, Iterator, Mapping
from enum import Enum
from functools import lru_cache, partial
from typing import Any

from sigil._reports import renewed
from sigil.signals import Computed
from sigil.signals.owner import Owner, Site
from . import reload
from ._edits import Edits, Scope
from ._handing import _content, code_of

__all__ = ["take_in_place"]

_DEFINED = (ast.FunctionDef, ast.AsyncFunctionDef)
#: What functools.cache and functools.lru_cache make of a function.
_Cached = type(lru_cache(len))
_CONSTANT = (type(None), bool, int, float, complex, str, bytes)


class _BodyRunsAgain(Exception):
    """What was edited is something a body ran, or cannot be put in the place of what is running."""


def take_in_place(edits: Edits, file: str, owner: Owner, body: Callable[[], object], running: dict,
                  saved: dict, held: Mapping[types.CodeType, types.CodeType]) -> Callable[[], None] | None:
    """Gives the new code of a sketch's file to what is running, and answers what undoes it.

    ``running`` is the namespace the sketch runs in, which stays that, and
    ``saved`` the one its new version was read into. ``held`` are the codes
    to put in for those of the new version, where some are to hold the
    variables of the ones they replace. ``None`` is answered,
    and nothing changed, where the ``body`` of the sketch, whose ``owner`` is
    given, or that of a row ran something that was edited.
    """
    taking = _Taking(edits, file, running, saved, held)
    try:
        ran = _Ran(owner, body, edits.tops(file)[0])
        taking.look(ran)
    except _BodyRunsAgain:
        return None
    return taking.take(ran.owners)


class _Ran:
    """What the bodies of a sketch ran, as far as it is written in one file."""

    def __init__(self, owner: Owner, body: Callable[[], object], top: Scope) -> None:
        #: The code that was run, the names at the top of the file that it reads, and all names it asks of anything.
        self.codes: set[types.CodeType] = set()
        self.reads: set[str] = set()
        self.asks: set[str] = set()
        #: The owner of each body, the outermost first.
        self.owners: list[Owner] = [owner]
        functions = {scope.name: scope.code for scope in top.inner if isinstance(scope.node, _DEFINED)}
        methods = [(scope, method) for scope in top.inner if isinstance(scope.node, ast.ClassDef) for method in scope.inner]
        later, waiting = set(), [code_of(body)]
        # The list grows as it is walked.
        for each in self.owners:
            later |= {code_of(function) for function, _ in each.given}
            waiting += [code_of(component) for rows in each.lists for component in rows.components]
            self.owners += [row for rows in each.lists for row in rows.owners()]
        # A source started what may be running still, on a thread, and that is any function within it or that it holds.
        waiting += [code for each in owner.work.feeds if callable(each.address) for code in _within(each.address)]
        while waiting:
            code = waiting.pop()
            if code is None or code in self.codes or code.co_filename != top.file:
                continue
            self.codes.add(code)
            here, top_names = _read_by(code)
            self.reads |= top_names
            self.asks |= set(code.co_names)
            for inner in code.co_consts:
                # One that only functions called later hold is run by those. The body of a class is run where it stands.
                if isinstance(inner, types.CodeType) and inner not in later and (
                        inner.co_name in here or inner.co_name.startswith("<") or not inner.co_flags & 0x02):
                    waiting.append(inner)
                    if not inner.co_flags & 0x02:
                        waiting += [each for each in inner.co_consts if isinstance(each, types.CodeType)]
            waiting += [functions[name] for name in top_names & functions.keys()]
            waiting += [method.code for scope, method in methods if self.runs(scope, method.name)]

    def runs(self, scope: Scope, method: str) -> bool:
        """Whether a method of a class may have been run, by its name."""
        return method in self.asks or scope.name in self.reads and method.startswith("__")


def _within(function: Any) -> set[types.CodeType]:
    """The codes of a function, of those written in it and of those it holds."""
    found: set[types.CodeType] = set()
    waiting, seen = [function], set()
    while waiting:
        each = waiting.pop()
        if id(each) in seen:
            continue
        seen.add(id(each))
        if isinstance(each, types.CodeType):
            if each.co_flags & 0x02:
                found.add(each)
            waiting += [inner for inner in each.co_consts if isinstance(inner, types.CodeType)]
        elif isinstance(each, partial):
            waiting += [each.func, *each.args, *each.keywords.values()]
        elif isinstance(each, types.MethodType):
            waiting.append(each.__func__)
        elif isinstance(each, types.FunctionType):
            waiting += [each.__code__, *(_content(cell) for cell in each.__closure__ or ())]
        elif each is function:
            waiting.append(code_of(each))
    return found


def _read_by(code: types.CodeType) -> tuple[set[str], set[str]]:
    """The variables of its own that a code reads, without those it only hands to a function within it, and those of the file."""
    here, top = set(), set()
    for instruction in dis.get_instructions(code):
        names = instruction.argval if isinstance(instruction.argval, tuple) else (instruction.argval,)
        if instruction.opname in ("LOAD_GLOBAL", "LOAD_NAME"):
            top.update(names)
        elif instruction.opname.startswith("LOAD_FAST"):
            here.update(name for name in names if name not in code.co_cellvars)
        elif instruction.opname in ("LOAD_DEREF", "LOAD_CLASSDEREF", "LOAD_FROM_DICT_OR_DEREF"):
            here.update(names)
    return here, top


class _Taking:
    """What is to be put in the place of what is running, looked for as a whole before any of it is."""

    def __init__(self, edits: Edits, file: str, running: dict, saved: dict,
                 held: Mapping[types.CodeType, types.CodeType]) -> None:
        self._edits, self._file, self._running, self._saved, self._held = edits, file, running, saved, held
        self._names: dict[str, Any] = {}
        self._classes: list[tuple[type, type]] = []
        self._defaults: list[tuple[types.FunctionType, types.FunctionType]] = []
        # What keeps the answers of functions that answer otherwise now.
        self._caches: list[Any] = []

    def look(self, ran: _Ran) -> None:
        """Finds out what is to be put where, or that a body is to run again instead."""
        before, after = self._edits.tops(self._file)
        if self._edits.does_otherwise(self._file):
            raise _BodyRunsAgain
        for scope in before.all():
            if scope.is_function and scope.code in ran.codes and (
                    scope.other is None or scope.other.code is None or _own(scope.code) != _own(self._code(scope.other))):
                raise _BodyRunsAgain
        for name in before.begun.keys() | after.begun.keys():
            self._look_at(name, before, after, ran)

    def _code(self, scope: Scope) -> types.CodeType:
        """The code of a scope of the new version as it is put in."""
        return self._held.get(scope.code, scope.code)

    def _look_at(self, name: str, before: Scope, after: Scope, ran: _Ran) -> None:
        then, now = self._running.get(name), self._saved.get(name)
        old, new = _defined(before, name), _defined(after, name)
        both = old is not None and new is not None
        if both and isinstance(new.node, _DEFINED) and _is_plain(old) and _is_plain(new) and isinstance(
                then, types.FunctionType) and isinstance(now, types.FunctionType):
            # Its code is given to it with every other's.
            self._default(name, then, now, old, new, ran)
            return
        anew = name not in after.begun or name not in before.begun or self._edits.begins_anew(after, name)
        if both and anew and isinstance(new.node, _DEFINED) and not any(
                self._reads_anew(after, each) for each in new.node.decorator_list) and (
                [ast.dump(each) for each in old.node.decorator_list] == [ast.dump(each) for each in new.node.decorator_list]):
            wrapped, over = _wrapped(then, old.code)
            made, _ = _wrapped(now, new.code)
            if wrapped is not None and made is not None:
                # What decorates it goes on, over the very function, whose code is given to it with every other's.
                self._refuse(name in ran.reads)
                self._default(name, wrapped, made, old, new, ran)
                self._caches += over
                return
        if both and isinstance(new.node, ast.ClassDef) and isinstance(then, type) and isinstance(now, type) and not (
                issubclass(then, Enum)):
            others = _others(old, new) | {
                method.name for method in old.inner if method.other is not None and None not in (method.code, method.other.code)
                and method.code.co_freevars != self._code(method.other).co_freevars}
            self._caches += [value for method, value in vars(then).items() if isinstance(value, _Cached)
                             and method in new.begun and self._edits.begins_anew(new, method)]
            if anew or others:
                self._refuse(anew and name in ran.reads or any(ran.runs(new, method) for method in others))
                self._check(now)
                self._classes.append((then, now))
        elif anew:
            self._refuse(name in ran.reads)
            if name in self._saved:
                self._names[name] = self._settled(now)

    def _default(self, name: str, then: types.FunctionType, now: types.FunctionType, old: Scope, new: Scope,
                 ran: _Ran) -> None:
        """Has a function at the top of the file take the defaults it has now, where those are others."""
        if ast.dump(old.node.args) != ast.dump(new.node.args) or self._reads_anew(new.outer, new.node.args):
            self._refuse(name in ran.reads)
            self._settled(now.__defaults__), self._settled(now.__kwdefaults__)
            self._defaults.append((then, now))

    def _refuse(self, wrong: bool) -> None:
        if wrong:
            raise _BodyRunsAgain

    def _reads_anew(self, scope: Scope, node: ast.AST) -> bool:
        """Whether an expression at the top of the file reads a name that begins otherwise."""
        return any(part.id in scope.begun and self._edits.begins_anew(scope, part.id)
                   for part in ast.walk(node) if isinstance(part, ast.Name))

    # -- what the new version made -------------------------------------------------

    def _settled(self, value: Any) -> Any:
        """A value of the new version as it is in the running one, whose functions read the names of that."""
        if isinstance(value, types.FunctionType) and value.__globals__ is self._saved:
            scope = self._edits.after(value.__code__)
            running = self._running.get(value.__name__)
            if scope is not None and scope.other is not None and isinstance(running, types.FunctionType) and (
                    running.__code__ == scope.other.code):
                return running
            return self._grafted(value)
        if type(value) in (list, tuple, set):
            return type(value)([self._settled(each) for each in value])
        if type(value) is dict:
            return {name: self._settled(each) for name, each in value.items()}
        if isinstance(value, type) and value.__module__ == self._saved.get("__name__"):
            running = self._running.get(value.__name__)
            if isinstance(running, type):
                return running
            self._check(value)
            return value
        self._refuse(self._holds_code(value))
        return value

    def _check(self, kind: type) -> None:
        """Refuses a class with a function in it that is not simply one of its methods."""
        for value in vars(kind).values():
            for each in _functions(value) or [value]:
                self._refuse(not isinstance(each, types.FunctionType) and self._holds_code(each))

    def _holds_code(self, value: Any) -> bool:
        """Whether a function of the new version is somewhere in a value."""
        waiting, seen = [value], set()
        while waiting:
            each = waiting.pop()
            if id(each) in seen or isinstance(each, (type, types.ModuleType)):
                continue
            seen.add(id(each))
            if isinstance(each, types.FunctionType):
                if each.__globals__ is self._saved:
                    return True
                waiting += each.__closure__ or ()
            else:
                waiting += gc.get_referents(each)
        return False

    def _grafted(self, function: types.FunctionType) -> types.FunctionType:
        """A function of the new version that reads the names of the running one."""
        code = self._held.get(function.__code__, function.__code__)
        grafted = types.FunctionType(code, self._running, function.__name__, function.__defaults__,
                                     function.__closure__)
        grafted.__kwdefaults__, grafted.__qualname__ = function.__kwdefaults__, function.__qualname__
        grafted.__doc__, grafted.__module__ = function.__doc__, self._running.get("__name__")
        grafted.__annotations__ = dict(function.__annotations__)
        vars(grafted).update(vars(function))
        return grafted

    def _graft(self, kind: type) -> None:
        """Has the methods of a class read the names of the running version."""
        for name, value in list(vars(kind).items()):
            functions = _functions(value)
            if not functions or all(each is None or each.__globals__ is not self._saved for each in functions):
                continue
            grafted = [None if each is None else self._grafted(each) for each in functions]
            setattr(kind, name, grafted[0] if isinstance(value, types.FunctionType)
                    else property(*grafted, value.__doc__) if isinstance(value, property) else type(value)(grafted[0]))
        kind.__module__ = self._running.get("__name__")

    # -- the taking ------------------------------------------------------------------

    def take(self, owners: list[Owner]) -> Callable[[], None]:
        """Puts everything in its place, and answers what puts back what was there."""
        undo: list[Callable[[], object]] = []
        paired = {scope.code: scope for scope in self._edits.tops(self._file)[0].all()
                  if scope.other is not None and None not in (scope.code, scope.other.code)}
        codes = {code: self._code(scope.other) for code, scope in paired.items() if scope.is_function}
        functions = [each for each in gc.get_objects() if type(each) is types.FunctionType
                     and each.__globals__ is self._running and each.__code__ in codes]

        def revert() -> None:
            for each in reversed(undo):
                each()
            self._work_out_again(functions)

        try:
            self._put(functions, codes, undo)
            self._lead(owners, {code: self._code(scope.other) for code, scope in paired.items()}, undo)
            self._work_out_again(functions)
        except BaseException:
            revert()
            raise
        return revert

    def _put(self, functions: list[types.FunctionType], codes: dict[types.CodeType, types.CodeType],
             undo: list[Callable[[], object]]) -> None:
        """Puts everything in its place, and notes for each what puts back what was there before that is done."""
        before = dict(self._running)
        undo.append(lambda: (self._running.clear(), self._running.update(before)))
        for function in functions:
            code = codes[function.__code__]
            # Where one holds others still, whatever makes it was edited, and makes the next one so.
            if code.co_freevars == function.__code__.co_freevars:
                undo.append(partial(setattr, function, "__code__", function.__code__))
                function.__code__ = code
        for then, now in self._defaults:
            for name in ("__defaults__", "__kwdefaults__"):
                undo.append(partial(setattr, then, name, getattr(then, name)))
                setattr(then, name, self._settled(getattr(now, name)))
        for then, now in self._classes:
            undo.append(reload.renew(then, now))
            self._graft(then)
        for name, value in self._names.items():
            if isinstance(value, type) and value.__module__ == self._saved.get("__name__"):
                self._graft(value)
            self._running[name] = value
        for name in self._edits.tops(self._file)[0].begun.keys() - self._saved.keys():
            self._running.pop(name, None)
        reload.adopt((self._running[name], value) for name, value in self._saved.items()
                     if isinstance(value, type) and value.__module__ == self._saved.get("__name__")
                     and isinstance(self._running.get(name), type) and self._running[name] is not value)

    def _work_out_again(self, functions: list) -> None:
        """Has every computed of some functions run its function at the next read, and what keeps answers ask for them again."""
        for each in self._caches:
            each.cache_clear()
        held = gc.get_referrers(*functions) if functions else []
        bound = [each for each in held if isinstance(each, (types.MethodType, partial))]
        for each in [*held, *(gc.get_referrers(*bound) if bound else ())]:
            if isinstance(each, Computed):
                each._run_again()

    @staticmethod
    def _lead(owners: list[Owner], codes: dict[types.CodeType, types.CodeType], undo: list[Callable[[], object]]) -> None:
        """Has what the bodies gave be known by the calls that led to it as they are written now."""
        def led(site: Site) -> Site:
            # What a body ran does what it did, so an instruction is where it was.
            return tuple([(codes.get(code, code), offset) for code, offset in site])

        # What a thing notes of the line that made it is looked for on the line that has it now.
        renewed(codes)
        undo.append(partial(renewed, {now: before for before, now in codes.items()}))
        for owner in owners:
            undo.append(partial(setattr, owner, "given", owner.given))
            owner.given = [each._replace(site=led(each.site)) for each in owner.given]
            for rows in owner.lists:
                undo.append(partial(setattr, rows, "site", rows.site))
                rows.site = led(rows.site)
        # Which feed of the next version goes on as which is told by them too.
        for feed in owners[0].work.feeds:
            undo.append(partial(setattr, feed, "calls", feed.calls))
            feed.calls = led(feed.calls)


def _defined(top: Scope, name: str) -> Scope | None:
    """The function or the class that a name at the top of a file is, where it is bound to that alone."""
    found = [scope for scope in top.inner if scope.name == name and isinstance(scope.node, (*_DEFINED, ast.ClassDef))]
    return found[0] if len(found) == 1 and len(top.begun.get(name, ())) == 1 else None


def _is_plain(scope: Scope) -> bool:
    """Whether a function is what its name stands for: nothing but ``@sketch`` is over it."""
    for decorator in scope.node.decorator_list:
        called = decorator.func if isinstance(decorator, ast.Call) else decorator
        if (called.id if isinstance(called, ast.Name) else getattr(called, "attr", None)) != "sketch":
            return False
    return True


def _own(code: types.CodeType) -> tuple:
    """What a code does itself: that of the functions within it is left out, and so are the lines it stands on."""
    return (code.co_code, code.co_names, code.co_varnames, code.co_freevars, code.co_cellvars, code.co_flags,
            code.co_argcount, code.co_posonlyargcount, code.co_kwonlyargcount, code.co_exceptiontable,
            tuple(_constant(each) for each in code.co_consts))


def _constant(value: object) -> object:
    if isinstance(value, types.CodeType):
        return "code", value.co_name
    if isinstance(value, (tuple, frozenset)):
        return type(value).__name__, tuple(sorted(map(repr, value)) if isinstance(value, frozenset) else map(_constant, value))
    return type(value).__name__, repr(value)


def _others(old: Scope, new: Scope) -> set[str]:
    """The methods that only one of two versions of a class has, or that are called or decorated otherwise."""
    then, now = ({scope.name: (ast.dump(scope.node.args), [ast.dump(each) for each in scope.node.decorator_list])
                  for scope in version.inner if isinstance(scope.node, _DEFINED)} for version in (old, new))
    return {name for name in then.keys() | now.keys() if then.get(name) != now.get(name)}


def _functions(value: Any) -> list[types.FunctionType | None]:
    """The functions a method is made of, or none where a value is no method written as one."""
    parts: Iterator[Any] = iter((value,))
    if isinstance(value, (classmethod, staticmethod)):
        parts = iter((value.__func__,))
    elif isinstance(value, property):
        parts = iter((value.fget, value.fset, value.fdel))
    found = list(parts)
    return found if all(each is None or isinstance(each, types.FunctionType) for each in found) and any(found) else []


def _wrapped(value: Any, code: types.CodeType | None) -> tuple[types.FunctionType | None, list[Any]]:
    """The function of a code that a value made by its decorators runs, with the caches over it.

    None is answered for a value that holds anything but the function and
    plain constants, since that may have been made of what it did before.
    """
    caches = []
    while code is not None:
        if isinstance(value, _Cached):
            caches.append(value)
            value = value.__wrapped__
        elif not isinstance(value, types.FunctionType):
            break
        elif value.__code__ == code:
            return value, caches
        else:
            held = [each.cell_contents for each in value.__closure__ or ()]
            further = [each for each in held if isinstance(each, (types.FunctionType, _Cached))]
            if len(further) != 1 or not all(each is further[0] or isinstance(each, _CONSTANT) for each in held):
                break
            value = further[0]
    return None, []
