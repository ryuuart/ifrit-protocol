"""What was edited between two versions of a sketch's files.

Both versions are read as their text, which is parsed and compiled here and
never run. Each function of the one is paired with the function of the other
that it became, by where it is written, its name and the order of those of
one name; and each call in it with the call it became, by how the two read.
From that :class:`Edits` answers these questions:

- which code a function has now, and one that does the same and holds the
  variables that it held before
- which call of the other version one that ran is
- whether a variable begins otherwise than it did: whether the statements
  that begin it read otherwise, or anything that they read begins otherwise

The statements that begin a variable are those outside every function
written in it: those that bind its name, those that go on to fill or change
what it holds, and the loops and conditions that they stand in. What a
variable holds is also changed by a name that stands for a part of it, as
``first = dots[0]`` and ``for dot in dots`` make one, and by a statement that
is a call of a function which does so, or a function or class decorated with
one. A parameter begins with what the call of its function has for it, and with
its default where that leaves it out.
"""

from __future__ import annotations

import __future__

import ast
import builtins
from collections import defaultdict, deque
from collections.abc import Callable, Iterable, Iterator, Mapping
from difflib import SequenceMatcher
from functools import partial
from itertools import islice
from types import CodeType
from typing import NamedTuple, TypeAlias

__all__ = ["Call", "Edits", "Scope", "codes"]

_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
_COMPREHENSIONS = {ast.ListComp: "<listcomp>", ast.SetComp: "<setcomp>", ast.DictComp: "<dictcomp>",
                   ast.GeneratorExp: "<genexpr>"}
_SCOPES = (*_FUNCTIONS, ast.ClassDef, ast.Lambda, *_COMPREHENSIONS)
#: The methods of a class that say how one of it begins.
_BEGINS = {"__new__", "__init__", "__post_init__"}
#: What Python has by itself, of which these alone change what they are given.
_BUILT_IN, _CHANGING = frozenset(dir(builtins)), {"setattr", "delattr"}

#: A name that is read, with the attribute asked of it where one is.
_Read = tuple[str, str | None]


class _Statement(NamedTuple):
    """One statement of those that begin a variable: how it reads, with what it stands in, and the names it reads."""

    text: str
    reads: frozenset[_Read]


class Call:
    """A call, as it is written in a scope."""

    def __init__(self, node: ast.Call, scope: Scope) -> None:
        self.node, self.scope = node, scope
        self.statement = _statement([node], ())
        #: The call it became, or was.
        self.other: Call | None = None


class Scope:
    """What names are bound in: a file, a class, or a function, which a lambda and a comprehension are too."""

    def __init__(self, node: ast.AST, outer: Scope | None, file: str) -> None:
        self.node, self.outer, self.file = node, outer, file
        self.name = getattr(node, "name", None) or _COMPREHENSIONS.get(type(node), "<lambda>")
        self.inner: list[Scope] = []
        #: The statements that begin each name bound here, in the order they are written.
        self.begun: dict[str, list[_Statement]] = defaultdict(list)
        #: The names it is called with, or goes through.
        self.parameters: set[str] = set()
        #: The names it says are bound further out.
        self.elsewhere: dict[str, ast.stmt] = {}
        #: The calls that are written in it and in no scope within it, each before those that are in it.
        self.calls: list[Call] = []
        #: What is imported here from a module, by the name it has here: the module, and the name it has there.
        self.imported: dict[str, tuple[str, str]] = {}
        #: The modules imported here, by the names they have here.
        self.modules: dict[str, str] = {}
        #: The statements of a file that bind and change no name of it, which are run for what they do.
        self.others: list[_Statement] = []
        #: What each name bound here may be a part of, by the names those have.
        self.parts: dict[str, set[str]] = defaultdict(set)
        #: The names of no variable begun here whose value a statement here changes: parameters, and those bound further out.
        self.changes: set[str] = set()
        #: The statements that are a call, made for what it does.
        self.acts: list[tuple[Call, _Statement]] = []
        #: What is written over the functions and classes defined here, each as the call it makes.
        self.decorated: list[tuple[Call, _Statement]] = []
        #: The scope it became, or was.
        self.other: Scope | None = None
        self.code: CodeType | None = None

    @property
    def is_function(self) -> bool:
        return not isinstance(self.node, (ast.Module, ast.ClassDef))

    def binding(self, name: str) -> Scope | None:
        """The scope that a name read here is bound in, ``None`` for one that no scope of the file binds."""
        scope: Scope | None = self
        while scope is not None:
            if isinstance(scope.elsewhere.get(name), ast.Global):
                while scope.outer is not None:
                    scope = scope.outer
            if (scope is self or not isinstance(scope.node, ast.ClassDef)) and name not in scope.elsewhere and (
                    name in scope.parameters or name in scope.begun):
                return scope
            scope = scope.outer
        return None

    def stand_for(self, names: set[str]) -> set[str]:
        """Some names with those of all that they may be parts of."""
        found = set(names)
        waiting = [*names]
        for name in waiting:
            further = self.parts.get(name, set()) - found
            found |= further
            waiting += further
        return found - self.modules.keys()

    def all(self) -> Iterator[Scope]:
        """This one and every one in it, each before those that are in it."""
        yield self
        for scope in self.inner:
            yield from scope.all()


class _Reader:
    """Reads a file's text into its scopes, and the calls of each name, wherever in the file they are."""

    def __init__(self, text: str, file: str, code: CodeType | None) -> None:
        # By the name that is called, or by a name and the attribute of it that is.
        self.calls: dict[_Read, list[Call]] = defaultdict(list)
        # By the line and the column that a call ends at, which no two do at one.
        self.ends: dict[tuple[int | None, int | None], Call] = {}
        tree = ast.parse(text, file)
        self.top = Scope(tree, None, file)
        self._block(self.top, tree.body, ())
        # A module that was imported was compiled apart from whatever imported it.
        self._give_codes(code or compile(text, file, "exec", dont_inherit=True))

    def holding(self, further: Mapping[Scope, set[str]]) -> dict[CodeType, CodeType]:
        """Each code of the file, with what it is where some functions hold ``further`` variables that they do not read."""
        added: list[Callable[[], object]] = []
        for scope, names in further.items():
            # Never run, and left out of the code, but a name that is written in a function is one it holds.
            read: ast.expr = ast.Tuple([ast.Name(name, ast.Load()) for name in sorted(names)], ast.Load())
            node = scope.node
            if isinstance(node, ast.Lambda):
                added.append(partial(setattr, node, "body", node.body))
                node.body = ast.copy_location(ast.IfExp(ast.Constant(True), node.body, read), node.body)
                ast.fix_missing_locations(node)
            elif isinstance(node, _FUNCTIONS):
                added.append(node.body.pop)
                node.body.append(ast.copy_location(ast.If(ast.Constant(False), [ast.Expr(read)], []), node.body[-1]))
                ast.fix_missing_locations(node)
        code = self.top.code
        try:
            held = compile(self.top.node, self.top.file, "exec", code.co_flags & __future__.annotations.compiler_flag, True)
        finally:
            for each in added:
                each()
        return dict(zip((code, *codes(code)), (held, *codes(held))))

    # -- the statements of a scope ---------------------------------------------

    def _block(self, scope: Scope, statements: list[ast.stmt], within: tuple[_Statement, ...]) -> None:
        for statement in statements:
            if isinstance(statement, (*_FUNCTIONS, ast.ClassDef)):
                self._defined(scope, statement, within)
                continue
            if isinstance(statement, (ast.Global, ast.Nonlocal)):
                scope.elsewhere |= dict.fromkeys(statement.names, statement)
                continue
            blocks = [(name, value) for name, value in ast.iter_fields(statement)
                      if name in ("body", "orelse", "finalbody", "handlers", "cases")]
            heads = [value for name, value in ast.iter_fields(statement) if name not in dict(blocks)]
            if not blocks:
                self._begins(scope, statement, [statement], within)
                continue
            # What stands in a loop or a condition begins otherwise where that does.
            head = self._begins(scope, statement, heads, within)
            for _, block in blocks:
                for part in block:
                    if isinstance(part, ast.stmt):
                        self._block(scope, [part], (*within, head))
                    else:
                        case = self._begins(scope, part, [value for name, value in ast.iter_fields(part) if name != "body"],
                                            within)
                        self._block(scope, part.body, (*within, head, case))

    def _defined(self, scope: Scope, node, within: tuple[_Statement, ...]) -> None:
        outside = [*node.decorator_list, *(node.bases + node.keywords if isinstance(node, ast.ClassDef) else [node.args])]
        for part in outside:
            self._look(scope, part, set())
        inner = Scope(node, scope, scope.file)
        scope.inner.append(inner)
        if isinstance(node, ast.ClassDef):
            self._block(inner, node.body, ())
            read = _without_methods(node)
        else:
            self._parameters(inner, node.args)
            self._block(inner, node.body, ())
            read = node
        noted = _statement([read], within)
        self._note(scope, node.name, noted)
        for each in node.decorator_list if not isinstance(scope.node, ast.ClassDef) else ():
            call = each if isinstance(each, ast.Call) else ast.Call(each, [ast.Name(node.name, ast.Load())], [])
            scope.decorated.append((Call(call, scope), noted))

    def _parameters(self, scope: Scope, given: ast.arguments) -> None:
        every = [*given.posonlyargs, *given.args, *given.kwonlyargs, given.vararg, given.kwarg]
        scope.parameters |= {each.arg for each in every if each is not None}

    def _begins(self, scope: Scope, statement: ast.AST, parts: list, within: tuple[_Statement, ...]) -> _Statement:
        """Notes a statement, or the head of one that holds others, for each name it binds or changes, and answers it."""
        nodes = [each for part in parts for each in (part if isinstance(part, list) else [part]) if isinstance(each, ast.AST)]
        noted, names = _statement(nodes, within), set()
        for node in nodes:
            self._look(scope, node, names)
        if isinstance(statement, ast.ExceptHandler) and statement.name:
            names.add(statement.name)
        self._name_parts(scope, statement)
        scope.changes |= names & scope.elsewhere.keys()
        if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call):
            scope.acts.append((self.ends[statement.value.end_lineno, statement.value.end_col_offset], noted))
        for name in names - scope.parameters - scope.elsewhere.keys():
            if not isinstance(statement, (ast.Import, ast.ImportFrom)):
                self._note(scope, name, noted)
        if isinstance(statement, (ast.Import, ast.ImportFrom)):
            for alias in statement.names:
                name = alias.asname or alias.name.split(".")[0]
                if isinstance(statement, ast.ImportFrom) and statement.module is not None:
                    scope.imported[name] = statement.module, alias.name
                elif isinstance(statement, ast.Import):
                    scope.modules[name] = alias.name if alias.asname else name
                self._note(scope, name, _statement([type(statement)(**{**_fields(statement), "names": [alias]})], within))
        elif isinstance(scope.node, ast.Module) and not names and not (
                isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant)):
            scope.others.append(noted)
        return noted

    def _note(self, scope: Scope, name: str, statement: _Statement) -> None:
        scope.begun[name].append(statement)

    def _look(self, scope: Scope, node: ast.AST, names: set[str]) -> None:
        """Goes through what is written in a scope itself, for the names bound and changed, the calls, and the scopes in it."""
        if isinstance(node, _SCOPES):
            inner = Scope(node, scope, scope.file)
            scope.inner.append(inner)
            if isinstance(node, ast.Lambda):
                self._parameters(inner, node.args)
                self._look(scope, node.args, names)
                self._look(inner, node.body, set())
            else:
                bound: set[str] = set()
                for generator in node.generators:
                    self._look(inner, generator.target, bound)
                inner.parameters |= bound
                for part in ast.iter_child_nodes(node):
                    self._look(inner, part, set())
            return
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            names.add(node.id)
        elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
            names.add(node.name)
        elif isinstance(node, ast.MatchMapping) and node.rest:
            names.add(node.rest)
        elif isinstance(node, (ast.Attribute, ast.Subscript)) and isinstance(node.ctx, (ast.Store, ast.Del)):
            names |= self._changed(scope, node)
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute):
            # A call for what it does, such as items.append(3), goes on to fill what the name holds.
            names |= self._changed(scope, node.value.func)
        if isinstance(node, ast.Call):
            call = self.ends[node.end_lineno, node.end_col_offset] = Call(node, scope)
            scope.calls.append(call)
            if isinstance(node.func, ast.Name):
                self.calls[node.func.id, None].append(call)
            elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                self.calls[node.func.value.id, node.func.attr].append(call)
        for part in ast.iter_child_nodes(node):
            self._look(scope, part, names)

    @staticmethod
    def _changed(scope: Scope, node: ast.expr) -> set[str]:
        """The names begun in a scope that something which is written to is a part of; the others it is one of are noted there."""
        names = scope.stand_for(_held_by(node))
        scope.changes |= names - scope.begun.keys()
        return names & scope.begun.keys()

    @staticmethod
    def _name_parts(scope: Scope, statement: ast.AST) -> None:
        """Notes what the names that a statement binds are parts of."""
        def name(target: ast.expr, of: ast.expr, item: bool) -> None:
            if isinstance(target, (ast.Tuple, ast.List)):
                several = _side_by_side(of, item, len(target.elts))
                for index, each in enumerate(target.elts):
                    name(each, of if several is None else several[index], item)
            elif isinstance(target, ast.Starred):
                name(target.value, of, item)
            elif isinstance(target, ast.Name):
                scope.parts[target.id] |= _held_by(of) - {target.id}

        if isinstance(statement, (ast.For, ast.AsyncFor)):
            name(statement.target, statement.iter, True)
        elif isinstance(statement, ast.Assign):
            for target in statement.targets:
                name(target, statement.value, False)
        elif isinstance(statement, ast.AnnAssign) and statement.value is not None:
            name(statement.target, statement.value, False)

    # -- the code of a scope -----------------------------------------------------

    def _give_codes(self, code: CodeType) -> None:
        written: dict[tuple[str, int], list[Scope]] = defaultdict(list)
        for scope in self.top.all():
            if scope.outer is not None:
                decorators = getattr(scope.node, "decorator_list", None)
                first = decorators[0] if decorators else scope.node
                written[scope.name, first.lineno].append(scope)
        compiled: dict[tuple[str, int], list[CodeType]] = defaultdict(list)
        self.top.code = code
        for each in codes(code):
            compiled[each.co_name, each.co_firstlineno].append(each)
        for key, scopes in written.items():
            # Some are not compiled apart, as a list comprehension may not be, and then none of that line's are.
            if len(scopes) == len(compiled[key]):
                for scope, each in zip(scopes, compiled[key]):
                    scope.code = each


#: The calls that led to a run of a function, each by the function it called, with ``None`` for the component of a row or
#: of the sketch, which no code of the author's calls.
Led: TypeAlias = "Mapping[Scope, Call | None]"


def codes(code: CodeType) -> Iterator[CodeType]:
    """Every code within a code, each before those within it."""
    for constant in code.co_consts:
        if isinstance(constant, CodeType):
            yield constant
            yield from codes(constant)


def _fields(node: ast.AST) -> dict:
    return dict(ast.iter_fields(node))


def _held_by(node: ast.expr) -> set[str]:
    """The names of what an expression may be, or be a part or an item of: ``dots`` for ``dots[0]`` and ``sorted(dots)`` alike."""
    if isinstance(node, ast.Name):
        return {node.id}
    if isinstance(node, (ast.Attribute, ast.Subscript, ast.Starred, ast.NamedExpr)):
        return _held_by(node.value)
    if isinstance(node, ast.Call):
        of = node.func
        if isinstance(of, ast.Attribute) or isinstance(of, ast.Name) and of.id in _BUILT_IN:
            return set().union(*map(_held_by, [*([of.value] if isinstance(of, ast.Attribute) else []), *node.args]))
    if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        return set().union(*map(_held_by, node.elts))
    if isinstance(node, ast.IfExp):
        return _held_by(node.body) | _held_by(node.orelse)
    if isinstance(node, ast.BoolOp):
        return set().union(*map(_held_by, node.values))
    if isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp)):
        return set().union(*[_held_by(each.iter) for each in node.generators])
    return set()


def _side_by_side(node: ast.expr, item: bool, many: int) -> list[ast.expr] | None:
    """What each of several names is given by an expression, or by an ``item`` of one, where that is written side by side."""
    if not item:
        parts = node.elts if isinstance(node, (ast.Tuple, ast.List)) else []
    elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.args and node.func.id in ("zip", "enumerate"):
        parts = [ast.Constant(0), node.args[0]] if node.func.id == "enumerate" else node.args
    else:
        parts = []
    return [*parts] if len(parts) == many and not any(isinstance(each, ast.Starred) for each in parts) else None


def _statement(nodes: Iterable[ast.AST], within: tuple[_Statement, ...]) -> _Statement:
    text, reads = [each.text for each in within], [each.reads for each in within]
    found: set[_Read] = set()
    for node in nodes:
        text.append(ast.dump(node))
        for part in ast.walk(node):
            if isinstance(part, ast.Attribute) and isinstance(part.value, ast.Name):
                found.add((part.value.id, part.attr))
            elif isinstance(part, ast.Name) and isinstance(part.ctx, ast.Load):
                found.add((part.id, None))
    return _Statement("\n".join(text), frozenset(found).union(*reads))


def _without_methods(node: ast.ClassDef) -> ast.ClassDef:
    """A class with none of the methods that say nothing of how one of it begins."""
    kept = [part for part in node.body if not isinstance(part, _FUNCTIONS) or part.name in _BEGINS]
    return ast.ClassDef(**{**_fields(node), "body": kept or [ast.Pass()]})


class Edits:
    """What was edited between the files ``before`` and ``after``, each the text of every file by its path.

    ``modules`` are the names under which the files beside the sketch's own
    are imported, each with its path. ``codes`` are what files were compiled
    to, before and after, where that is known.
    """

    def __init__(self, before: Mapping[str, str], after: Mapping[str, str], modules: Mapping[str, str] = {},
                 codes: tuple[Mapping[str, CodeType], Mapping[str, CodeType]] = ({}, {})) -> None:
        self._modules = modules
        self._before, self._after = ({file: _Reader(text, file, compiled.get(file)) for file, text in texts.items()}
                                     for texts, compiled in zip((before, after), codes))
        for file in self._before.keys() & self._after.keys():
            _pair(self._before[file].top, self._after[file].top)
            # One that was moved, as from a loop into a comprehension, reads as it did.
            _pair_by(*([call for scope in read.top.all() for call in scope.calls] for read in (
                self._before[file], self._after[file])), lambda call: call.statement.text)
        for version in (self._before, self._after):
            self._note_fills(version)
        # The scope of each code, by the file and by what the code is, which no two of one file are alike in.
        self._scopes = [{(file, scope.code): scope for file, read in version.items() for scope in read.top.all()
                         if scope.code is not None} for version in (self._before, self._after)]
        # Whether each name of a scope of the new version that was asked for begins otherwise, in a run it was led to so.
        self._anew: dict[tuple, bool] = {}

    # -- what calls change ---------------------------------------------------------

    def _note_fills(self, version: Mapping[str, _Reader]) -> None:
        """Has each statement that is a call, and each decorator, begin the variables beside it whose value that call changes."""
        changed: dict[Scope, set[tuple[Scope, str]]] = {}
        for read in version.values():
            for scope in read.top.all():
                fills = []
                for call, statement, decorates in (*((*each, False) for each in scope.acts),
                                                   *((*each, True) for each in scope.decorated)):
                    names = {name for where, name in self._changed_by(version, call, changed, decorates) if where is scope}
                    if isinstance(call.node.func, ast.Attribute):
                        # What an object is told of, as in @kinds.add, is something it may keep.
                        names |= scope.stand_for(_held_by(call.node.func))
                        # What a method of the sketch's own does is no part of how its class reads, nor of the statement.
                        run = _statement([each.node for each in self._methods(version, call.node.func.attr)], ())
                        fills += [(name, run) for name in names if run.text]
                    fills += [(name, statement) for name in names]
                kept = {each.name for each in scope.inner} | scope.modules.keys() | {
                    name for name, (module, _) in scope.imported.items() if module not in self._modules}
                for name, statement in fills:
                    if name in scope.begun and name not in kept and statement not in scope.begun[name]:
                        scope.begun[name].append(statement)

    def _changed_by(self, version: Mapping[str, _Reader], call: Call, changed: dict,
                    decorates: bool = False) -> set[tuple[Scope, str]]:
        """The variables whose value a call changes, each by where it is bound.

        A call that ``decorates`` runs what it answers too, a function written in the one that is called.
        """
        node, scope, given = call.node, call.scope, []
        found: set[tuple[Scope, str]] = set()
        function = self._function(version, scope, node.func)
        if function is not None:
            run = [*function.all()] if decorates else [function]
            for where, name in set().union(*[self._changes(version, each, changed) for each in run]):
                if where not in run:
                    found.add((where, name))
                elif where is function and (argument := _argument(node, function, name)) is not None:
                    given += node.args if argument is node else [argument]
        elif isinstance(node.func, ast.Attribute) and (methods := self._methods(version, node.func.attr)):
            found |= {(where, name) for each in methods for where, name in self._changes(version, each, changed)
                      if where is not each}
        elif self._is_unknown(scope, node.func):
            given = [*node.args, *(each.value for each in node.keywords)]
        for name in scope.stand_for(set().union(*map(_held_by, given))):
            where = scope.binding(name)
            if where is not None:
                found.add((where, name))
        return found

    def _changes(self, version: Mapping[str, _Reader], function: Scope, changed: dict) -> set[tuple[Scope, str]]:
        """The variables bound outside a function whose value it changes, and its own parameters, as names bound in it."""
        found = changed.get(function)
        if found is None:
            # One that calls itself changes no more by that.
            found = changed[function] = set()
            for name in function.changes:
                where = function.binding(name)
                if where is not None:
                    found.add((where, name))
            for call, _ in function.acts:
                found |= {(where, name) for where, name in self._changed_by(version, call, changed)
                          if where is not function or name in function.parameters}
        return found

    def _function(self, version: Mapping[str, _Reader], scope: Scope, called: ast.expr) -> Scope | None:
        """The function of the sketch's files that a call runs, that which begins the objects of a class among them."""
        if isinstance(called, ast.Name):
            top, name = scope.binding(called.id), called.id
            if top is not None and name in top.imported:
                module, name = top.imported[name]
                read = version.get(self._modules.get(module, ""))
                top = None if read is None else read.top
        elif isinstance(called, ast.Attribute) and isinstance(called.value, ast.Name):
            bound = scope.binding(called.value.id)
            read = None if bound is None else version.get(self._modules.get(bound.modules.get(called.value.id, ""), ""))
            top, name = None if read is None else read.top, called.attr
        else:
            return None
        found = [] if top is None else [each for each in top.inner if each.name == name]
        if len(found) == 1 and isinstance(found[0].node, ast.ClassDef):
            found = [each for each in found[0].inner if each.name == "__init__"]
        return found[0] if len(found) == 1 and isinstance(found[0].node, _FUNCTIONS) else None

    @staticmethod
    def _methods(version: Mapping[str, _Reader], name: str) -> list[Scope]:
        """The methods of a name that the classes of the sketch's files have."""
        return [method for read in version.values() for kind in read.top.inner if isinstance(kind.node, ast.ClassDef)
                for method in kind.inner if method.name == name]

    def _is_unknown(self, scope: Scope, called: ast.expr) -> bool:
        """Whether nothing is known of a function but that it comes from another package, so it may change what it is given."""
        module = None
        if isinstance(called, ast.Name):
            bound = scope.binding(called.id)
            if bound is None:
                return called.id in _CHANGING
            module = bound.imported.get(called.id, (None, None))[0]
        else:
            root = called
            while isinstance(root, ast.Attribute):
                root = root.value
            bound = scope.binding(root.id) if isinstance(root, ast.Name) else None
            module = None if bound is None else bound.modules.get(root.id)
        return module is not None and module.split(".")[0] != "sigil" and module not in self._modules

    def does_otherwise(self, file: str) -> bool:
        """Whether the statements of a file that bind none of its names do otherwise than they did, as what they call does."""
        before, after = self.tops(file)
        return [each.text for each in before.others] != [each.text for each in after.others] or any(
            self.begins_anew(*each) for statement in after.others
            # What stands under the name of the file is not run where that is imported, as a sketch is.
            if ("__name__", None) not in statement.reads for each in self._bindings(after, statement.reads))

    def brought_in(self, file: str) -> set[str]:
        """The names at the top of a file, as it was, that it has from modules which are none of the sketch's."""
        return {name for name, (module, _) in self._before[file].top.imported.items() if module not in self._modules}

    # -- what was asked ------------------------------------------------------------

    def before(self, code: CodeType) -> Scope | None:
        """The scope that a code of the old version was written as."""
        return self._scopes[0].get((code.co_filename, code))

    def after(self, code: CodeType) -> Scope | None:
        """The scope that a code of the new version is written as."""
        return self._scopes[1].get((code.co_filename, code))

    def call(self, code: CodeType, offset: int, before: bool = False) -> Call | None:
        """The call that an instruction makes, of the old version or the new, or ``None`` where what it does is not written as one."""
        read = (self._before if before else self._after).get(code.co_filename)
        if read is None:
            return None
        _, line, _, column = next(islice(code.co_positions(), offset // 2, None))
        return read.ends.get((line, column))

    def tops(self, file: str) -> tuple[Scope, Scope]:
        """What stands at the top of a file, as it was and as it is."""
        return self._before[file].top, self._after[file].top

    def holding_as_before(self, file: str) -> dict[CodeType, CodeType]:
        """The codes of a file as they are now, each with one that does the same and holds the variables the one before did.

        A function that is running can be given no code that holds others.
        Where all hold what they did, or what one held is there no more,
        nothing is answered for them.
        """
        before, after = self.tops(file)
        further = {}
        for old in before.all():
            new = old.other
            if new is None or old.code is None or new.code is None or not old.is_function:
                continue
            names = {name for name in set(old.code.co_freevars) - set(new.code.co_freevars) if new.binding(name) is not new}
            if names:
                further[new] = names
        try:
            return self._after[file].holding(further) if further else {}
        except SyntaxError:
            return {}

    def begins_anew(self, scope: Scope, name: str, led: Led = {}) -> bool:
        """Whether a name bound in a scope of the new version begins otherwise than it did.

        ``led`` are the calls that led to the one run of the scope that is
        meant. Where one is not known, a parameter begins otherwise where
        any call of its function does.
        """
        asked = scope, name, frozenset(led.items())
        known = self._anew.get(asked)
        if known is None:
            known = self._anew[asked] = self._reaches_an_edit([(scope, name)], led)
        return known

    def is_bound_anew(self, given: Call, scope: Scope, count: int, which: int | str, led: Led) -> bool:
        """Whether an argument bound to a function with ``partial`` is another expression than it was, or reads what begins otherwise.

        ``given`` is the call that the function was given by, ``count`` how
        many arguments are bound by their order and ``which`` the place or
        the name of the one meant. Where that is not written there, nor in
        one other place, it is not known and answered with ``False``.
        """
        def binds(call: Call, of: Scope | None = scope) -> bool:
            bound = call.node.args[0] if call.node.args else None
            return of is not None and len(call.node.args) == count + 1 and (
                bound is of.node or getattr(bound, "id", None) == of.name)

        within = {id(node) for node in ast.walk(given.node)}
        calls = [call for call in given.scope.calls if binds(call)]
        calls = [call for call in calls if id(call.node) in within] or calls
        if len(calls) != 1:
            return False
        if calls[0].other is None or not binds(calls[0].other, scope.other):
            return True
        return self._reads_otherwise(calls[0], lambda node: node.args[which + 1] if isinstance(
            which, int) else next((each.value for each in node.keywords if each.arg == which), node), led)

    def is_asked_anew(self, given: Call, method: str, led: Led) -> bool | None:
        """Whether the object that a method given in a call is asked of is another than it was; ``None`` where none is written there."""
        def asked(node: ast.Call) -> ast.expr:
            return next((each.value for part in (*node.args, *(each.value for each in node.keywords)) for each in ast.walk(part)
                         if isinstance(each, ast.Attribute) and each.attr == method), node)

        return None if asked(given.node) is given.node else self._reads_otherwise(given, asked, led)

    def is_listed_anew(self, given: Call | None, led: Led) -> bool:
        """Whether what a call of ``each`` or ``when`` is given first is another than it was, or cannot be told."""
        def first(node: ast.Call) -> ast.expr:
            if getattr(node.func, "id", getattr(node.func, "attr", None)) not in ("each", "when"):
                return node
            return next(iter((*node.args, *(each.value for each in node.keywords if each.arg in ("items", "condition")))), node)

        return given is None or self._reads_otherwise(given, first, led)

    def is_given_anew(self, given: Call, led: Led) -> bool:
        """Whether what a call is given first is another than it was."""
        return self._reads_otherwise(given, lambda node: node.args[0] if node.args else node, led)

    def asks_an_edited_method(self, names: Iterable[str]) -> bool:
        """Whether a method of the sketch's classes that goes by one of some names was edited, or one that it asks for, or what
        they read at the top of their files."""
        waiting, seen = [*names], set()
        # The list grows as it is walked.
        for name in waiting:
            if name in seen:
                continue
            seen.add(name)
            then, now = ([ast.dump(each.node) for each in self._methods(version, name)] for version in (self._before, self._after))
            if then != now:
                return True
            for each in self._methods(self._after, name):
                top = each.outer.outer
                if self._reaches_an_edit(self._bindings(top, _statement([each.node], ()).reads), {}):
                    return True
                waiting += [part.attr for part in ast.walk(each.node) if isinstance(part, ast.Attribute)]
        return False

    def _reads_otherwise(self, call: Call, part: Callable[[ast.Call], ast.expr], led: Led) -> bool:
        """Whether a part of a call was edited, or reads what begins otherwise."""
        now = part(call.node)
        if call.other is None or ast.dump(now) != ast.dump(part(call.other.node)):
            return True
        return self._reaches_an_edit(self._bindings(call.scope, _statement([now], ()).reads), led)

    def is_known(self, scope: Scope, name: str, led: Led) -> bool:
        """Whether it is written what a parameter is given, or that it is given nothing."""
        if scope in led and led[scope] is None:
            # The one thing that is given to such a component is the item of its row.
            return name not in _listed(scope)[:1] and name in _defaults(scope)
        return bool(self._called(self._after, scope))

    def is_called_otherwise(self, scope: Scope) -> bool:
        """Whether the calls of a function, by its name in any file, are others than they were, or read what begins otherwise.

        They are, of one that is called by its name nowhere, since nothing is known of those.
        """
        return not self._called(self._after, scope) or self._reaches_an_edit(self._calls(scope), {})

    def _called(self, version: Mapping[str, _Reader], scope: Scope) -> list[Call]:
        """The calls of a function in all the files of a version, by its name or as an attribute of its module."""
        names = [(scope.name, None), *((module, scope.name) for module, file in self._modules.items() if file == scope.file)]
        return [call for read in version.values() for name in names for call in read.calls.get(name, ())]

    def _reaches_an_edit(self, waiting: list[tuple[Scope, str] | None], led: Led) -> bool:
        """Whether any of some names begins otherwise, or any that the statements that begin it read, and so on."""
        seen, run = set(waiting), frozenset(led.items())
        # The list grows as it is walked.
        for each in waiting:
            if each is None or self._anew.get((*each, run)):
                return True
            for further in self._begun_by(*each, led):
                if further not in seen:
                    seen.add(further)
                    waiting.append(further)
        return False

    def _begun_by(self, scope: Scope, name: str, led: Led) -> list[tuple[Scope, str] | None]:
        """The names that the statements beginning a name read, with ``None`` among them where those were edited."""
        if scope.other is None:
            return [None]
        if name in scope.parameters:
            return self._given(scope, name, led)
        now, then = scope.begun.get(name, []), scope.other.begun.get(name, [])
        if [each.text for each in now] != [each.text for each in then]:
            return [None]
        module, there = scope.imported.get(name, (None, name))
        found = self._beside(module, there)
        for each in now:
            found += self._bindings(scope, each.reads)
        return found

    def _given(self, scope: Scope, name: str, led: Led) -> list[tuple[Scope, str] | None]:
        """The names that what a parameter is given reads, with ``None`` among them where that was edited."""
        call = led.get(scope)
        left_out = scope in led and call is None
        if call is not None and _is_of(call, scope):
            now, then = (_argument(each.node, of, name) for each, of in ((call, scope), (call.other or call, scope.other)))
            if (now is None) is not (then is None) or now is not None and ast.dump(now) != ast.dump(then):
                return [None]
            if now is not None:
                return self._bindings(call.scope, _statement([now], ()).reads)
            left_out = True
        found = [] if left_out else self._calls(scope)
        now, then = _defaults(scope).get(name), _defaults(scope.other).get(name)
        if now is not None:
            if then is None or ast.dump(now) != ast.dump(then):
                return [None]
            found += self._bindings(scope.outer, _statement([now], ()).reads)
        return found

    def _calls(self, scope: Scope) -> list[tuple[Scope, str] | None]:
        """The names that the calls of a function read, with ``None`` among them where those were edited."""
        calls = self._called(self._after, scope)
        then = [] if scope.other is None else self._called(self._before, scope.other)
        if [each.statement.text for each in calls] != [each.statement.text for each in then]:
            return [None]
        # What the function itself reads is no part of what it is called with.
        return [bound for each in calls for bound in self._bindings(
            each.scope, [read for read in each.statement.reads if scope.name not in read])]

    def _bindings(self, scope: Scope, reads: Iterable[_Read]) -> list[tuple[Scope, str] | None]:
        found: list[tuple[Scope, str] | None] = []
        for read, attribute in reads:
            bound = scope.binding(read)
            if bound is not None:
                found += [(bound, read)] if attribute is None else self._beside(read, attribute)
        return found

    def _beside(self, module: str | None, name: str) -> list[tuple[Scope, str] | None]:
        """A name of a file beside the sketch, where the module is one."""
        read = self._after.get(self._modules.get(module, "")) if module is not None else None
        return [] if read is None else [(read.top, name)]


def _listed(scope: Scope) -> list[str]:
    """The names of the parameters of a function that a call may give by their order alone."""
    given = getattr(scope.node, "args", None)
    listed = [] if given is None else [each.arg for each in (*given.posonlyargs, *given.args)]
    # The object a method is of is no argument of the call.
    is_method = scope.outer is not None and isinstance(scope.outer.node, ast.ClassDef) and "staticmethod" not in [
        each.id for each in scope.node.decorator_list if isinstance(each, ast.Name)]
    return listed[1:] if is_method else listed


def _defaults(scope: Scope) -> dict[str, ast.expr]:
    """What each parameter that a call may leave out has then."""
    given = getattr(scope.node, "args", None)
    if given is None:
        return {}
    listed = [each.arg for each in (*given.posonlyargs, *given.args)]
    return {**dict(zip(listed[len(listed) - len(given.defaults):], given.defaults)),
            **{each.arg: default for each, default in zip(given.kwonlyargs, given.kw_defaults) if default is not None}}


def _is_of(call: Call, scope: Scope) -> bool:
    """Whether a call is written as one of a function: by its name, or by that of the class it begins the objects of."""
    function = call.node.func
    name = function.id if isinstance(function, ast.Name) else getattr(function, "attr", None)
    return name == scope.name or (scope.name in _BEGINS and scope.outer is not None and name == scope.outer.name)


def _argument(call: ast.Call, scope: Scope, name: str) -> ast.expr | None:
    """What a call gives for a parameter of a function, all of the call where that cannot be told, or ``None`` for nothing."""
    listed = _listed(scope)
    index = listed.index(name) if name in listed else len(listed)
    if any(isinstance(each, ast.Starred) for each in call.args[:index + 1]):
        return call
    if index < min(len(listed), len(call.args)):
        return call.args[index]
    for each in call.keywords:
        if each.arg == name:
            return each.value
    several = getattr(scope.node, "args", None)
    if any(each.arg is None for each in call.keywords) or several is not None and name in [
            each.arg for each in (several.vararg, several.kwarg) if each is not None]:
        return call
    return None


def _pair(before: Scope, after: Scope) -> None:
    """Pairs two scopes that are one, and those in them: of one name those that read alike first, and the rest in order."""
    before.other, after.other = after, before
    named: dict[str, tuple[list[Scope], list[Scope]]] = defaultdict(lambda: ([], []))
    for which, scope in enumerate((before, after)):
        for inner in scope.inner:
            named[inner.name][which].append(inner)
    for old, new in named.values():
        matcher = SequenceMatcher(None, [ast.dump(scope.node) for scope in old], [ast.dump(scope.node) for scope in new], False)
        for _, start, end, first, last in matcher.get_opcodes():
            for one, other in zip(old[start:end], new[first:last]):
                _pair(one, other)
    _pair_calls(before.calls, after.calls)


def _pair_calls(before: list[Call], after: list[Call]) -> None:
    """Pairs the calls of two scopes that are one: those that read alike first, and then those edited where they stand."""
    edited = []
    texts = [[each.statement.text for each in calls] for calls in (before, after)]
    for kind, start, end, first, last in SequenceMatcher(None, *texts, False).get_opcodes():
        if kind == "equal":
            for one, other in zip(before[start:end], after[first:last]):
                one.other, other.other = other, one
        elif kind == "replace":
            edited.append((before[start:end], after[first:last]))
    # One that was moved reads as it did.
    _pair_by(before, after, lambda call: call.statement.text)
    for old, new in edited:
        _pair_by(old, new, lambda call: ast.dump(call.node.func))


def _pair_by(before: list[Call], after: list[Call], known: Callable[[Call], str]) -> None:
    """Pairs, in order, the calls with no other that are known by the same."""
    waiting: dict[str, deque[Call]] = defaultdict(deque)
    for one in before:
        if one.other is None:
            waiting[known(one)].append(one)
    for other in after:
        if other.other is None and waiting[known(other)]:
            one = waiting[known(other)].popleft()
            one.other, other.other = other, one
