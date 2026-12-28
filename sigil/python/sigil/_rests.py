"""What the text of a file beside a sketch says that the file rests on: what it imports, and what it asks of elsewhere."""

from __future__ import annotations

import ast
import importlib.util
import os
import re
from collections import deque
from collections.abc import Iterator

__all__ = ["_Says", "_packages", "_where"]

# What a text names that asks something of the disk, the clock or another program, and what finds a module by a name made
# at run time or without importing it.
_ASKING = frozenset({"open", "load", "loadtxt", "genfromtxt", "fromfile", "memmap", "now", "today", "utcnow", "urandom", "environ",
                     "import_module", "modules"})
_ASKING_BY_ITSELF = frozenset({"open", "__file__", "__import__", "exec", "eval"})
_ASKED = frozenset({"os", "io", "pathlib", "glob", "shutil", "tempfile", "fileinput", "linecache", "importlib", "pkgutil", "runpy",
                    "subprocess", "multiprocessing", "threading", "socket", "http", "urllib", "sqlite3", "time"})
# How a text that names a file is told from any other, before the disk is asked.
_NAMES_A_FILE = re.compile(r"[^\n]{0,200}\.\w{1,8}")
# What is asked of a class by which every file that has to do with it counts: the classes made of it, and those said to be of it.
_GATHERING = frozenset({"__subclasses__", "register"})
# The methods that alter what they are asked of.
_ALTERING = frozenset({"append", "appendleft", "extend", "extendleft", "insert", "add", "update", "setdefault", "pop", "popleft",
                       "popitem", "remove", "discard", "clear", "sort", "reverse", "rotate", "move_to_end", "fill",
                       "move_to", "line_to", "quadratic_curve_to", "bezier_curve_to", "close"})
_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)


def _where(name: str, directory: str) -> str | None:
    """The file that a module of a name is in where that is beside the sketch, whose directory is given."""
    base = os.path.join(directory, *name.split("."))
    return next((file for file in (os.path.join(base, "__init__.py"), base + ".py") if os.path.isfile(file)), None)


def _packages(name: str) -> list[str]:
    """The packages that a module is in, by its name."""
    parts = name.split(".")
    return [".".join(parts[:count]) for count in range(1, len(parts))]


def _in_scopes(tree: ast.Module) -> Iterator[tuple[ast.AST, frozenset[str] | None]]:
    """Every node of a text, with the names that the functions it is in have of their own, or ``None`` at the top of the file."""
    scopes: deque[tuple[ast.AST, frozenset[str] | None]] = deque([(tree, None)])
    while scopes:
        scope, around = scopes.popleft()
        nodes = [*ast.iter_child_nodes(scope)]
        # The list grows as it is walked.
        for node in nodes:
            if not isinstance(node, _FUNCTIONS):
                nodes += ast.iter_child_nodes(node)
        own = around if scope is tree else (around or frozenset()).union(*map(_bound, nodes))
        for node in nodes:
            yield node, own
            if isinstance(node, _FUNCTIONS):
                scopes.append((node, own))


def _bound(node: ast.AST) -> tuple[str, ...]:
    """The names that a node gives something, by itself. One that is imported is that of a module wherever that is said."""
    if isinstance(node, ast.Name):
        return () if isinstance(node.ctx, ast.Load) else (node.id,)
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return node.name,
    if isinstance(node, ast.arg):
        return node.arg,
    return ()


def _reached(node: ast.expr) -> tuple[str | None, list[str], bool]:
    """The name that an expression starts from, those it goes on by from there, and whether it calls anything on the way."""
    parts: list[str] = []
    calls = False
    while not isinstance(node, ast.Name):
        if isinstance(node, ast.Attribute):
            parts.insert(0, node.attr)
            node = node.value
        elif isinstance(node, (ast.Subscript, ast.Call)):
            parts.clear()
            calls = calls or isinstance(node, ast.Call)
            node = node.func if isinstance(node, ast.Call) else node.value
        else:
            return None, [], calls
    return node.id, parts, calls


class _Says:
    """What the text of a file says of what it rests on."""

    def __init__(self, text: str, name: str, file: str, directory: str) -> None:
        self._name, self._directory = name, directory
        self._package = name if os.path.basename(file) == "__init__.py" else name.rpartition(".")[0]
        #: Every module it may import, by its name, with the file beside the sketch that is, or ``None`` where it is none.
        self.imports: dict[str, str | None] = {}
        #: Those it may hold as a module, through which it reaches every module in them.
        self.entirely: set[str] = set()
        #: The names that it has from packages which are not beside the sketch, and gives nothing else.
        self.brought_in: set[str] = set()
        #: The names that it has from modules beside the sketch, and gives nothing else, each with the module and the name there.
        self.shared: dict[str, tuple[str, str]] = {}
        #: Whether it can be told from the text what the file rests on.
        self.is_told = True
        #: Whether what it does goes by what every other file did, as the numbers by chance that all share do.
        self.gathers = False
        #: Whether it has something of another package be otherwise for every file, as a font that is registered is.
        self.sets = False
        #: What it alters beside the sketch, but for what is at its own top as that runs: each as a module and the name there,
        #: or ``None`` where it is a name of that module which is given another value.
        self.alters: set[tuple[str, str | None]] = set()
        # The modules beside the sketch that it has under a name.
        self._modules: dict[str, str] = {}
        # Each thing that it alters by a name, with whether that is as one of its functions runs; and the names it sets something by.
        altered: list[tuple[str, list[str], bool]] = []
        setting: set[str | None] = set()
        bound: set[str] = set()
        read: set[str] = set()
        for node, own in _in_scopes(ast.parse(text, file)):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    first = alias.name.partition(".")[0]
                    if self._import(alias.name, alias.asname or first):
                        self._modules[alias.asname or first] = alias.name if alias.asname else first
                    self.entirely.add(first)
            elif isinstance(node, ast.ImportFrom):
                self._import_from(node)
            elif isinstance(node, ast.Name):
                (read if isinstance(node.ctx, ast.Load) else bound).add(node.id)
            elif isinstance(node, ast.Attribute):
                # Much else than a program has modules.
                self.is_told = self.is_told and (node.attr not in _ASKING or node.attr == "modules" and _reached(node)[0] != "sys")
                self.gathers = self.gathers or node.attr in _GATHERING
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                bound.add(node.name)
            elif isinstance(node, ast.Global):
                self.is_told = False
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and _NAMES_A_FILE.fullmatch(node.value):
                self.is_told = self.is_told and not any(os.path.isfile(os.path.join(folder, node.value))
                                                        for folder in (directory, os.path.dirname(file)))
            changed = None
            if isinstance(node, (ast.Attribute, ast.Subscript)) and not isinstance(node.ctx, ast.Load):
                changed = _reached(node.value)
                setting.add(changed[0] if own is None or changed[0] not in own else None)
            elif isinstance(node, ast.Call):
                called = getattr(node.func, "attr", getattr(node.func, "id", ""))
                self.gathers = self.gathers or called == "seed"
                name, _, _ = _reached(node.func)
                if called.startswith(("set", "register")) and (own is None or name not in own):
                    setting.add(name)
                if called in _ALTERING and isinstance(node.func, ast.Attribute):
                    changed = _reached(node.func.value)
            # What a call answers is mostly made by it.
            if changed is not None and changed[0] is not None and not changed[2] and (own is None or changed[0] not in own):
                altered.append((changed[0], changed[1], own is not None))
        self.is_told = self.is_told and not read & _ASKING_BY_ITSELF - bound
        self.brought_in -= bound
        self.shared = {name: there for name, there in self.shared.items() if name not in bound}
        self.sets = not self.brought_in.isdisjoint(setting)
        for name, parts, runs_later in altered:
            if name in self._modules:
                self.alters.add(self._part(self._modules[name], parts))
            elif name in self.shared:
                self.alters.add(self.shared[name])
            elif runs_later and name in bound:
                self.alters.add((self._name, name))

    def _part(self, module: str, parts: list[str]) -> tuple[str, str | None]:
        """The module that is reached from another by some names, with the first of them that is none of a module."""
        for part in parts:
            if _where(f"{module}.{part}", self._directory) is None:
                return module, part
            module = f"{module}.{part}"
        return module, None

    def _import(self, module: str, name: str | None) -> bool:
        """Notes that a module may be imported, with the packages it is in, for a name; says whether it is beside the sketch."""
        # A file rests on nothing of a package by being in it.
        for each in (*(set(_packages(module)) - {self._name, self._package, *_packages(self._package)}), module):
            self.imports[each] = _where(each, self._directory)
        is_beside = any(self.imports.get(each) for each in (*_packages(module), module))
        if module.partition(".")[0] in _ASKED and not is_beside:
            self.is_told = False
        if name is not None and not is_beside:
            self.brought_in.add(name)
        return is_beside

    def _import_from(self, node: ast.ImportFrom) -> None:
        try:
            module = importlib.util.resolve_name("." * node.level + (node.module or ""), self._package) if node.level else node.module
        except ImportError:
            # Running it says what is wrong with it.
            return
        is_beside = self._import(module, None)
        for alias in node.names:
            if alias.name == "*":
                self.is_told = self.is_told and not is_beside
                continue
            part = f"{module}.{alias.name}"
            self.imports[part] = _where(part, self._directory)
            if self.imports[part]:
                self.entirely.add(part)
                self._modules[alias.asname or alias.name] = part
            elif is_beside:
                self.shared[alias.asname or alias.name] = module, alias.name
            else:
                self.brought_in.add(alias.asname or alias.name)
                self.is_told = self.is_told and alias.name not in _ASKING

    def rests_on(self, module: str) -> bool:
        """Whether the file imports a module, or holds a package that it is in."""
        return module in self.imports or any(module.startswith(each + ".") for each in self.entirely)

    def finds_the_same(self) -> bool:
        """Whether each import would find the file that it found."""
        return all(_where(name, self._directory) == file for name, file in self.imports.items())
