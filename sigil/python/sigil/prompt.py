"""A prompt inside a running sketch.

Lines are read on a thread of their own so the sketch keeps drawing while
someone types, and each finished statement is run by the frame loop
between two frames, on the loop's thread, in the namespace of the sketch
itself. Assigning to one of the sketch's names, changing the running
instance (``sketch``), or giving its class a new method shows in the next
frame; declaring a new sketch class runs it in place of the old one.
"""

from __future__ import annotations

import codeop
import queue
import sys
import threading
import traceback

__all__ = ["Prompt"]


class Prompt:
    """Reads statements from standard input and runs them where the frame loop says."""

    def __init__(self, live, banner: str | None = None, read=input):
        self.live = live
        self.closed = False
        self._read = read
        self._pending: queue.Queue = queue.Queue()
        self._compile = codeop.CommandCompiler()
        self._banner = banner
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
            self._pending.put((code, done))
            # The next prompt waits for the statement to run, so what it
            # prints comes before the prompt and not through it.
            done.wait()

    def names(self) -> dict:
        """What the prompt can say beyond the sketch's own names."""
        live = self.live

        def seek(seconds: float) -> None:
            """Sets the sketch's clock."""
            live.clock.time = max(0.0, float(seconds))
            live.touch()

        def pause() -> None:
            live.clock.playing = False

        def play(rate: float = 1.0) -> None:
            live.clock.rate = float(rate)
            live.clock.playing = True

        def save(path: str = "frame.png") -> str:
            """Writes the frame on show to a file."""
            from . import io

            if live.image is None:
                raise RuntimeError("no frame has been drawn yet")
            io.save(live.image, path)
            return path

        return {
            "live": live, "session": live.session, "sketch": live.session.instance,
            "seek": seek, "pause": pause, "play": play, "restart": live.restart, "save": save,
        }

    def drain(self) -> bool:
        """Runs what was typed since the last call; says whether anything ran."""
        ran = False
        while True:
            try:
                code, done = self._pending.get_nowait()
            except queue.Empty:
                return ran
            namespace = self.live.namespace
            namespace.update(self.names())
            try:
                exec(code, namespace)
            except SystemExit:
                self.closed = True
            except BaseException:
                kind, problem, trace = sys.exc_info()
                traceback.print_exception(kind, problem, trace.tb_next)
            finally:
                done.set()
            ran = True
