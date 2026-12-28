"""A prompt inside a running sketch.

Lines are read on a thread of their own so the sketch keeps drawing while
someone types, and each finished statement is run by the frame loop
between two frames, on the loop's thread, in the namespace of the sketch
itself. Assigning to one of the sketch's names, changing the running
instance (``self``), or giving its class a new method shows in the next
frame; declaring a new sketch class runs it in place of the old one.

The prompt remembers the statements that declared something: imports,
functions, classes and assignments to plain names. ``save_sketch`` keeps
them in the sketchbook as a sketch file, after the text of the file the
sketch was read from when it was read from one. Statements that only
drove the session (``seek(2)``, ``self.count = 0``) are not part of it.
"""

from __future__ import annotations

import ast
import codeop
import os
import queue
import sys
import threading
import traceback

__all__ = ["Prompt", "vocabulary"]


def vocabulary() -> dict:
    """The names a prompt with no sketch file starts with: the package's own, and ``math``."""
    import math

    import sigil

    names = {name: getattr(sigil, name) for name in sigil.__all__}
    names["math"] = math
    return names


def _declares(statement: ast.stmt) -> bool:
    """Whether a statement belongs in a sketch's file: it binds names a file would hold."""
    if isinstance(statement, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return True
    if isinstance(statement, ast.Assign):
        return all(isinstance(target, ast.Name) for target in statement.targets)
    if isinstance(statement, (ast.AnnAssign, ast.AugAssign)):
        return isinstance(statement.target, ast.Name)
    return False


def _bound(tree: ast.Module) -> set[str]:
    """The names a module's top level binds."""
    names: set[str] = set()
    for statement in tree.body:
        if isinstance(statement, (ast.Import, ast.ImportFrom)):
            names.update((alias.asname or alias.name).split(".")[0] for alias in statement.names)
        elif isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(statement.name)
        else:
            names.update(node.id for node in ast.walk(statement)
                         if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store))
    return names


class Prompt:
    """Reads statements from standard input and runs them where the frame loop says."""

    def __init__(self, live, banner: str | None = None, read=input):
        self.live = live
        self.closed = False
        self._read = read
        self._pending: queue.Queue = queue.Queue()
        self._compile = codeop.CommandCompiler()
        self._banner = banner
        #: The statements run so far that declared something, as typed.
        self.typed: list[str] = []
        # The name the sketch was last kept under or opened by.
        from . import sketchbook

        self._kept: str | None = sketchbook.name_of(live.path)
        self._thread = threading.Thread(target=self._reading, name="sigil prompt", daemon=True)

    def start(self) -> None:
        try:
            import readline  # noqa: F401  line editing and history where the system has it
        except ImportError:
            pass
        if self._banner:
            print(self._banner)
        self._thread.start()

    def _reading(self) -> None:
        lines: list[str] = []
        while not self.closed:
            try:
                line = self._read("... " if lines else ">>> ")
            except EOFError:
                self.closed = True
                print()
                break
            except KeyboardInterrupt:
                lines = []
                print("\nKeyboardInterrupt")
                continue
            lines.append(line)
            source = "\n".join(lines)
            try:
                code = self._compile(source, "<prompt>", "single")
            except (SyntaxError, OverflowError, ValueError):
                traceback.print_exception(*sys.exc_info()[:2], None)
                lines = []
                continue
            if code is None:
                continue
            lines = []
            done = threading.Event()
            self._pending.put((code, done, source))
            # The next prompt waits for the statement to run, so what it
            # prints comes before the prompt and not through it.
            done.wait()

    def names(self) -> dict:
        """What the prompt can say beyond the sketch's own names."""
        live = self.live

        def seek(time: float) -> None:
            """Sets the sketch's clock."""
            live.playback.time = max(0.0, float(time))
            live.touch()

        def pause() -> None:
            live.playback.playing = False

        def play(playback_rate: float = 1.0) -> None:
            live.playback.playback_rate = float(playback_rate)
            live.playback.playing = True

        def save(path: str = "frame.png") -> str:
            """Writes the frame on show to a file, at the sketch's own pixel ratio however small it is shown."""
            from . import io

            image = live.whole()
            if image is None:
                raise RuntimeError(live.error or "no frame has been drawn yet")
            io.save(image, path)
            return path

        def save_sketch(name: str | None = None, replace: bool = False) -> str:
            """Keeps the sketch in the sketchbook: its file's text, if it has one, then what was declared here.

            With no name, the one it was last kept under or opened by.
            """
            from . import sketchbook

            name = name or self._kept
            if name is None:
                raise ValueError("give the sketch a name: save_sketch('name')")
            kept = sketchbook.keep(name, self.source(), beside=live.path, replace=replace or name == self._kept)
            self._kept = name
            if live.path is not None and os.path.samefile(live.path, kept):
                # The file now holds what was typed, and the running sketch reads it again.
                self.typed.clear()
            return kept

        def open_sketch(name: str) -> str:
            """Runs a kept sketch, or a sketch file, in place of the one running, from its ``setup``."""
            from . import sketchbook

            file = sketchbook.find(name)
            live.open(file)
            self.typed.clear()
            self._kept = sketchbook.name_of(file)
            return file

        return {
            "live": live, "session": live.session, "self": live.session.instance,
            "seek": seek, "pause": pause, "play": play, "restart": live.restart, "save": save,
            "save_sketch": save_sketch, "open_sketch": open_sketch,
        }

    def source(self) -> str:
        """The sketch as a file would hold it: the file it was read from, then what was declared here.

        A sketch started at the prompt has no file, so its text opens with
        the imports of the starting names its statements read.
        """
        typed = "\n\n".join(self.typed)
        if self.live.path is not None:
            with open(self.live.path, encoding="utf-8") as file:
                base = file.read().rstrip("\n")
            return base + ("\n\n\n" + typed if typed else "") + "\n"
        tree = ast.parse(typed)
        read = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)}
        wanted = sorted((read & set(vocabulary())) - _bound(tree))
        imports = ["import math"] if "math" in wanted else []
        package = [name for name in wanted if name != "math"]
        if package:
            imports.append("from sigil import " + ", ".join(package))
        return ("\n".join(imports) + "\n\n\n" if imports else "") + typed + "\n"

    def drain(self) -> bool:
        """Runs what was typed since the last call; says whether anything ran."""
        ran = False
        while True:
            try:
                code, done, source = self._pending.get_nowait()
            except queue.Empty:
                return ran
            namespace = self.live.namespace
            namespace.update(self.names())
            try:
                exec(code, namespace)
                if all(_declares(statement) for statement in ast.parse(source).body):
                    self.typed.append(source.strip("\n"))
            except SystemExit:
                self.closed = True
            except BaseException:
                kind, problem, trace = sys.exc_info()
                traceback.print_exception(kind, problem, trace.tb_next)
            finally:
                done.set()
            ran = True
