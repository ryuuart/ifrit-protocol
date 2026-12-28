"""Text in a file is UTF-8 on every machine, whatever encoding the machine takes where none is said."""

import ast
import os
import pathlib
import subprocess
import sys

import pytest

import sigil

from conftest import ROOT, SKETCHES

#: Sketches that read a file as the machine does, which holds nothing but ASCII, the same in every encoding a machine takes.
ASCII_ALONE = {"armillary.py", "passive_tree.py"}


def said(call: ast.Call, place: int, name: str) -> object:
    """What a call is given for an argument, by its name or its place: a constant, ``...`` for what is worked out, or ``None``."""
    given = [each.value for each in call.keywords if each.arg == name] or call.args[place:place + 1]
    return (given[0].value if isinstance(given[0], ast.Constant) else ...) if given else None


def leaves_the_encoding(call: ast.Call) -> bool:
    """Whether a call opens text, of a file or of another program, and does not say its encoding."""
    if any(each.arg in ("encoding", None) for each in call.keywords):
        return False
    # A function is called by its own name where that was imported, and else as a part of its module.
    match call.func:
        case ast.Name(id=name):
            owner = None
        case ast.Attribute(value=owner, attr=name):
            pass
        case _:
            return False
    match name:
        case "read_text":
            return not call.args
        case "write_text":
            return len(call.args) == 1
        case "fdopen":
            return "b" not in str(said(call, 1, "mode"))
        case "open" if owner is None or ast.unparse(owner) == "io":
            return "b" not in str(said(call, 1, "mode"))
        case "open":
            # A path's takes its mode first. What else is opened so is given no such word, and where there is none
            # only a path that is made on the spot is known for one.
            mode = said(call, 0, "mode")
            if mode is None:
                return isinstance(owner, ast.Call) and ast.unparse(owner.func) in ("Path", "pathlib.Path")
            return isinstance(mode, str) and set(mode) <= set("rwax+t")
        case "run" | "Popen" | "check_output":
            return any(each.arg in ("text", "universal_newlines") for each in call.keywords)
    return False


@pytest.mark.parametrize("folder", [pathlib.Path(sigil.__file__).parent, pathlib.Path(__file__).parent, ROOT / "packaging", SKETCHES],
                         ids=lambda folder: folder.name)
def test_whoever_opens_text_says_its_encoding(folder):
    left = [f"{file.relative_to(folder)}:{call.lineno}: {ast.unparse(call)}"
            for file in sorted(folder.rglob("*.py")) if file.name not in ASCII_ALONE
            for call in ast.walk(ast.parse(file.read_text(encoding="utf-8"))) if isinstance(call, ast.Call) and leaves_the_encoding(call)]
    assert not left, 'give each encoding="utf-8", since a machine may take another where none is said:\n' + "\n".join(left)


def test_a_call_that_leaves_the_encoding_is_told_from_one_that_does_not():
    def left(source):
        return leaves_the_encoding(ast.parse(source, mode="eval").body)

    for source in ("open(a)", "open(a, 'w')", "open(a, mode='a')", "a.open('a')", "a.read_text()", "a.write_text(b)", "run(a).read_text()",
                   "subprocess.run(a, text=True)", "run(a, text=True)", "Popen(a, stdout=PIPE, text=True)", "check_output(a, text=True)",
                   "io.open(a)", "os.fdopen(a, 'w')", "Path(a).open()", "pathlib.Path(a).open('w')"):
        assert left(source), source
    for source in ("open(a, 'rb')", "open(a, encoding='utf-8')", "a.open('rb')", "a.open()", "a.read_text('utf-8')", "Image.open(a)",
                   "a.write_text(b, encoding='utf-8')", "subprocess.run(a)", "subprocess.run(a, text=True, encoding='utf-8')",
                   "run(a)", "Popen(a, text=True, encoding='utf-8')", "io.open(a, 'rb')", "os.open(a, os.O_RDONLY)", "os.fdopen(a, 'wb')",
                   "Path(a).open('rb')"):
        assert not left(source), source


def test_a_sketch_reads_its_words_where_the_machine_takes_another_encoding():
    # Each reads a file that holds more than ASCII, the first of them once it runs.
    names = "feed_doors", "cosmati", "daemon_console", "genesis_fire", "ksp_mapview", "twoadvanced_v4"
    program = f"""
import locale, pathlib
from sigil import loader
from sigil.session import Session

try:
    "\\U0001f600".encode(locale.getencoding())
except UnicodeEncodeError:
    print("refused")
for name in {names!r}:
    Session(loader.load(pathlib.Path({str(SKETCHES)!r}) / (name + ".py"))).run_to(0)
"""
    # In the C locale the machine's encoding is ASCII, which refuses all else. Windows heeds no locale here and takes its code page.
    told = subprocess.run([sys.executable, "-X", "utf8=0", "-c", program], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env={**os.environ, "LC_ALL": "C", "PYTHONCOERCECLOCALE": "0", "PYTHONUTF8": "0"})
    assert told.returncode == 0, told.stderr
    if told.stdout.split() != ["refused"]:
        pytest.skip("this machine's own encoding is UTF-8, and none is taken in place of it")
