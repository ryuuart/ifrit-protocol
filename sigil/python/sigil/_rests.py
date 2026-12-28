"""What the text of a file beside a sketch says that the file rests on: what it imports, and what it asks of elsewhere."""

from __future__ import annotations

import ast
import importlib.util
import os
import re

__all__ = ["_Says", "_packages", "_where"]

# What a text names that asks something of the disk, the clock or another program, and what finds a module by a name made
# at run time.
_ASKING = frozenset({"open", "load", "loadtxt", "genfromtxt", "fromfile", "memmap", "now", "today", "utcnow", "urandom", "environ",
                     "import_module"})
_ASKING_BY_ITSELF = frozenset({"open", "__file__", "__import__", "exec", "eval"})
_ASKED = frozenset({"os", "io", "pathlib", "glob", "shutil", "tempfile", "fileinput", "linecache", "importlib", "pkgutil", "runpy",
                    "subprocess", "multiprocessing", "threading", "socket", "http", "urllib", "sqlite3", "time"})
# How a text that names a file is told from any other, before the disk is asked.
_NAMES_A_FILE = re.compile(r"[^\n]{0,200}\.\w{1,8}")


def _where(name: str, directory: str) -> str | None:
    """The file that a module of a name is in where that is beside the sketch, whose directory is given."""
    base = os.path.join(directory, *name.split("."))
    return next((file for file in (os.path.join(base, "__init__.py"), base + ".py") if os.path.isfile(file)), None)


def _packages(name: str) -> list[str]:
    """The packages that a module is in, by its name."""
    parts = name.split(".")
    return [".".join(parts[:count]) for count in range(1, len(parts))]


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
        #: Whether it has the numbers by chance that all share begin at a place.
        self.seeds = False
        bound: set[str] = set()
        read: set[str] = set()
        for node in ast.walk(ast.parse(text, file)):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    first = alias.name.partition(".")[0]
                    self._import(alias.name, alias.asname or first)
                    self.entirely.add(first)
            elif isinstance(node, ast.ImportFrom):
                self._import_from(node)
            elif isinstance(node, ast.Name):
                (read if isinstance(node.ctx, ast.Load) else bound).add(node.id)
            elif isinstance(node, ast.Attribute):
                self.is_told = self.is_told and node.attr not in _ASKING
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                bound.add(node.name)
            elif isinstance(node, ast.Global):
                self.is_told = False
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and _NAMES_A_FILE.fullmatch(node.value):
                self.is_told = self.is_told and not any(os.path.isfile(os.path.join(folder, node.value))
                                                        for folder in (directory, os.path.dirname(file)))
            if isinstance(node, ast.Call) and getattr(node.func, "attr", getattr(node.func, "id", None)) == "seed":
                self.seeds = True
        self.is_told = self.is_told and not read & _ASKING_BY_ITSELF - bound
        self.brought_in -= bound
        self.shared = {name: there for name, there in self.shared.items() if name not in bound}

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
