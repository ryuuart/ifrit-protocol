"""What saving the file of a sketch that is a function does to the one running.

A save changes what was edited. Where that is only code that runs later, it
is put in the place of the code that runs, and nothing else is touched:
:meth:`Save.in_place`. Where it is something a body ran, the body runs again
so that the edit shows, and each variable then takes up the value it had,
unless the statements that begin it were edited: :meth:`Save.handing`.

Either needs the text of both versions, so a sketch that was not read from a
file begins anew.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from . import _beside, reload
from ._edits import Edits
from ._handing import Handing
from ._in_place import take_in_place
from ._keeping import Kept
from ._reports import ran
from .session import Session
from .sketch import _MARK, Sketch

__all__ = ["Save", "goes_on", "keeping"]


def goes_on(running: Sketch, saved: Sketch) -> bool:
    """Whether a version that was saved is the running sketch, edited, and not another in its place."""
    return (running._is_function and saved._is_function and running._read is not None and saved._read is not None
            and running.path == saved.path and running.make.__name__ == saved.make.__name__)


def keeping(session: Session) -> Kept | None:
    """All that a running sketch holds, to be put back where the version that is read next fails, or ``None`` for one of no file.

    It is taken before that is read, since the files beside the sketch that
    nobody edited are the same modules for both.
    """
    running = session.sketch
    if running._read is None:
        return None
    names = _beside.brought_in(running._read, running.path)
    files = {running.path: running.namespace, **{module.__file__: vars(module) for module in running._read.modules.values()}}
    return Kept(session.instance.owner if running._is_function else None, [(files[file], names[file]) for file in files])


class Save:
    """One version of a sketch saved over the one that ``session`` runs."""

    def __init__(self, session: Session, saved: Sketch) -> None:
        self._session, self._saved = session, saved
        running = session.sketch
        modules = {**saved._read.modules, **running._read.modules}
        self._edits = Edits(running._read.texts, saved._read.texts, {name: module.__file__ for name, module in modules.items()},
                            ({running.path: running._read.code}, {saved.path: saved._read.code}))
        # The namespace of each file, as it was and as it is.
        self._before, self._after = ({sketch.path: sketch.namespace, **{
            module.__file__: vars(module) for module in sketch._read.modules.values()}} for sketch in (running, saved))

    def in_place(self) -> Callable[[], None] | None:
        """Puts the edited code in the place of what runs, and answers what undoes it, or ``None`` where a body is to run again."""
        session, running, saved = self._session, self._session.sketch, self._saved
        path, before, after = running.path, running._read, saved._read
        beside = [{file: text for file, text in read.texts.items() if file != path} for read in (before, after)]
        if beside[0] != beside[1]:
            # The functions of a file beside the sketch may be held by anything.
            return None
        held = self._edits.holding_as_before(path)
        ran(after.texts[path], held.values())
        undo = take_in_place(self._edits, path, session.instance.owner, running.make, running.namespace, saved.namespace, held)
        if undo is None:
            return None
        marked = vars(running.make)[_MARK]
        setattr(running.make, _MARK, vars(saved.make)[_MARK])
        # What was imported from beside the sketch goes on being what the running code has.
        before.bring_back()
        # What runs has the codes that were put in, which the next save is compared with.
        read = replace(after, modules=before.modules, code=held.get(after.code, after.code))
        taken = replace(running, settings=saved.settings, _read=read)
        session.take_settings(taken)
        session.context._renew()

        def revert() -> None:
            undo()
            setattr(running.make, _MARK, marked)
            session._take_back(taken, running)
            session.context._renew()

        return revert

    def patch(self) -> Callable[[], None]:
        """Gives the classes of every file their new code, and answers what undoes it."""
        undo, renewed = [], {}
        for file, namespace in self._after.items():
            if file in self._before:
                made = dict(namespace)
                undo.append(reload.patch(self._before[file], namespace))
                renewed |= {id(made[name]): (made[name], value) for name, value in namespace.items() if made[name] is not value}
        for namespace in self._after.values():
            for name, value in namespace.items():
                # One that was imported from another of the files.
                if id(value) in renewed:
                    namespace[name] = renewed[id(value)][1]
        reload.adopt((old, new) for new, old in renewed.values() if isinstance(new, type))

        def revert() -> None:
            for each in reversed(undo):
                each()

        return revert

    def handing(self, values: bool = True) -> Handing:
        """What hands the values of the running version on to the one saved, whose classes were patched, or the lines of its feeds alone."""
        return Handing(self._edits, self._before, self._after, self._session.instance.owner, values)
