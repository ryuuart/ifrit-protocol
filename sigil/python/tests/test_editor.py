"""What an editor offers while a sketch is written and what it marks, asked of a language server as an editor asks.

Each line here is written after :data:`SKETCH`, in the body of its function
under ``use_frame``. ``|`` is where the author has written to.
"""

import itertools
import json
import os
import pathlib
import shutil
import subprocess
import sys
import sysconfig
import threading

import pytest

import sigil

SKETCH = '''\
from sigil import Frame, sketch, use_frame
from sigil.elements import Element, box, image, rule, ruby, span, text
from sigil.signals import computed, signal


@sketch(size=(640, 360))
def page() -> Element:
    level = signal(0.5)
    card = box(text("Level"), width=240)

    @use_frame
    def follow(frame: Frame) -> None:
        '''


class Server:
    """A language server over a folder, asked one thing at a time."""

    def __init__(self, command: str, folder: pathlib.Path):
        self.folder, self.numbers, self.marks = folder.resolve(), itertools.count(1), {}
        self.process = subprocess.Popen([command, "--stdio"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, cwd=folder,
                                        env={**os.environ, "PYRIGHT_PYTHON_IGNORE_WARNINGS": "1"})
        # One that answers nothing is stopped, which ends the reading of its answer.
        self.patience = threading.Timer(120, self.process.kill)
        self.patience.start()
        self.asked("initialize", processId=None, rootUri=self.folder.as_uri(),
                   workspaceFolders=[{"uri": self.folder.as_uri(), "name": "sketches"}],
                   capabilities={"workspace": {"configuration": True}})
        self.send(method="initialized", params={})

    def close(self) -> None:
        self.patience.cancel()
        self.process.kill()
        self.process.communicate()

    def send(self, **message) -> None:
        body = json.dumps({"jsonrpc": "2.0", **message}).encode()
        self.process.stdin.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
        self.process.stdin.flush()

    def received(self) -> dict:
        """The next message, with what the server asks answered and what it marks kept."""
        length = 0
        while line := self.process.stdout.readline().strip():
            name, _, value = line.partition(b":")
            length = int(value) if name.lower() == b"content-length" else length
        assert length, "the language server ended before it answered"
        message = json.loads(self.process.stdout.read(length))
        if message.get("method") == "workspace/configuration":
            self.send(id=message["id"], result=[{"pythonPath": sys.executable} if item.get("section") == "python" else {}
                                                for item in message["params"]["items"]])
        elif message.get("method") == "textDocument/publishDiagnostics":
            self.marks[message["params"]["uri"]] = message["params"]["diagnostics"]
        elif "method" in message and "id" in message:
            self.send(id=message["id"], result=None)
        return message

    def asked(self, method: str, **parameters):
        number = next(self.numbers)
        self.send(id=number, method=method, params=parameters)
        while (message := self.received()).get("id") != number or "method" in message:
            pass
        assert "error" not in message, message
        return message["result"]

    def opened(self, line: str) -> tuple[dict, dict]:
        """The sketch with a line in its function, in a file of its own, and where in it ``|`` was."""
        before, _, after = line.partition("|")
        document = {"uri": (self.folder / f"sketch_{next(self.numbers)}.py").as_uri()}
        self.send(method="textDocument/didOpen",
                  params={"textDocument": {**document, "languageId": "python", "version": 1,
                                           "text": f"{SKETCH}{before}{after}\n\n    return card\n"}})
        written = SKETCH + before
        return document, {"line": written.count("\n"), "character": len(written) - written.rfind("\n") - 1}

    def offered(self, line: str) -> list[str]:
        """What is offered at ``|``, in the order the server has it in."""
        document, position = self.opened(line)
        answer = self.asked("textDocument/completion", textDocument=document, position=position)
        return [each["label"] for each in (answer["items"] if isinstance(answer, dict) else answer or ())]

    def marked(self, line: str) -> list[tuple[str, str]]:
        """What is marked in a line: the text each mark is under, and the rule it breaks."""
        document, position = self.opened(line)
        while document["uri"] not in self.marks:
            self.received()
        found = []
        for mark in self.marks[document["uri"]]:
            start, end = mark["range"]["start"], mark["range"]["end"]
            if mark.get("severity") == 1:
                assert start["line"] == end["line"] == position["line"], mark
                before = position["character"] - len(line)
                found.append((line[start["character"] - before:end["character"] - before], mark["code"]))
        return found


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    scripts = os.pathsep.join([sysconfig.get_path("scripts"), os.environ.get("PATH", "")])
    command = shutil.which("pyright-langserver", path=scripts)
    if command is None:
        pytest.skip("pyright-langserver is not installed: install it with `pip install pyright`")
    folder = tmp_path_factory.mktemp("sketches")
    (folder / "pyrightconfig.json").write_text(json.dumps({"extraPaths": [str(pathlib.Path(sigil.__file__).parents[1])]}), encoding="utf-8")
    server = Server(command, folder)
    yield server
    server.close()


@pytest.mark.parametrize("line, among", [
    ("card.|", ["width", "background", "translate_x", "opacity", "content", "classes", "bounds", "repaint",
                "shape", "place", "parent", "to_local", "to_global", "contains_point", "intersects", "elements_from_point",
                "text", "text_rects", "measure", "computed_style"]),
    ("card.computed_style.|", ["background", "opacity", "width", "padding_left", "font_size"]),
    ("card.text.|", ["lines", "glyphs", "width", "baseline"]),
    ("card.place.|", ["x", "y", "width", "height", "padding", "border", "inner"]),
    ("card.shape.|", ["bounds", "contains", "nearest", "transformed"]),
    ("card.trans|", ["translate_x", "translate_y", "transition", "transform_origin"]),
    ("box(|)", ["width=", "background=", "opacity=", "classes=", "key=", "paint=", "stylesheet=", "layout="]),
    ("box(back|)", ["background=", "backdrop_filter="]),
    ("text('One', |)", ["font_size=", "max_lines=", "text_wrap=", "column_count=", "paint="]),
    ("image(card, |)", ["object_fit=", "width="]),
    ("span('One', |)", ["font_size=", "color=", "vertical_align=", "initial_letter="]),
    ("ruby('One', 'one', |)", ["ruby_align=", "font_size="]),
    ("card.text_|", ["text_decoration", "text_indent", "text_transform", "text_autospace"]),
    ("rule('.card', |)", ["background=", "object_fit=", "column_count="]),
    ("frame.|", ["time", "delta", "size", "pointer", "keys"]),
])
def test_an_editor_completes_the_names_a_line_may_go_on_with(server, line, among):
    offered = server.offered(line)
    assert set(among) <= set(offered), sorted(set(among) - set(offered))


@pytest.mark.parametrize("line, others", [
    ("text('One', |)", ["object_fit=", "vertical_align="]), ("box(|)", ["column_count=", "object_fit=", "max_lines="]),
    ("span('One', |)", ["width=", "padding="]),
])
def test_an_editor_offers_a_call_no_keyword_of_another_kind(server, line, others):
    assert not {*others} & {*server.offered(line)}


@pytest.mark.parametrize("line, words", [
    ('box(align_items="|")', {"normal", "stretch", "center", "start", "end", "flex-start", "flex-end", "self-start",
                              "self-end", "baseline"}),
    ('box(flex="|")', {"auto", "none", "initial"}),
    ('card.display = "|"', {"flex", "grid", "block", "flow-root", "none"}),
    ("text('One', word_break='|')", {"normal", "break-all", "keep-all"}),
    ("rule('.card', position='|')", {"static", "relative", "absolute", "fixed", "sticky"}),
])
def test_an_editor_completes_the_words_of_a_declaration_inside_its_quotes(server, line, words):
    assert {word.strip("'\"") for word in server.offered(line)} == words


@pytest.mark.parametrize("line", [
    'box(colour="red")', 'text("One", colour="red")', "image(card, colour='red')", "rule('.card', colour='red')",
    "span('One', colour='red')", "text('One', object_fit='cover')", "span('One', width=3)",
])
def test_an_editor_marks_a_keyword_that_is_no_declaration(server, line):
    keyword, = {name for name in ("colour", "object_fit", "width") if name + "=" in line}
    assert server.marked(line) == [(keyword, "reportCallIssue")]


@pytest.mark.parametrize("line, under, rule", [
    ('card.colour = "red"', "colour", "reportAttributeAccessIssue"),
    ("card.widht = 3", "widht", "reportAttributeAccessIssue"),
    ("card.opacity = '3'", "'3'", "reportAttributeAccessIssue"),
    ("card.position = 'absolut'", "'absolut'", "reportAttributeAccessIssue"),
    ("card.classes = 3", "3", "reportAttributeAccessIssue"),
    ("card.bounds = 3", "3", "reportAttributeAccessIssue"),
    ("card.shape = 3", "3", "reportAttributeAccessIssue"),
    ("card.place = 3", "3", "reportAttributeAccessIssue"),
    ("card.computed_style.widht", "widht", "reportAttributeAccessIssue"),
    ("card.parent = card", "card", "reportAttributeAccessIssue"),
    ("card.intersects(3)", "3", "reportArgumentType"),
    ("card.kind = card.kind", "card.kind", "reportAttributeAccessIssue"),
    ("card.children = ()", "()", "reportAttributeAccessIssue"),
    ("card.key = 'one'", "'one'", "reportAttributeAccessIssue"),
    ("card.options = card.options", "card.options", "reportAttributeAccessIssue"),
    ("card.painters = ()", "()", "reportAttributeAccessIssue"),
    ("frame.tine", "tine", "reportAttributeAccessIssue"),
])
def test_an_editor_marks_a_misspelt_attribute_and_a_value_it_does_not_take(server, line, under, rule):
    assert server.marked(line) == [(under, rule)]


@pytest.mark.parametrize("line", [
    'box(color="red", padding=(4, 8), background=["red", "blue"], opacity=level, width=computed(lambda: level() * 9))',
    'box(**dict(width=64, color="red", padding=(4, 8)), key="one", classes=["card", {"lit": level}])',
    'box(**({} if frame.time else {"color": "red"}), gap=4)',
    'card.color = "red"; card.width = level; card.padding = ("1em", 4); card.float = "left"; card.background = None',
    'card.translate_x += 5 * frame.delta; card.width = card.width / 2 + 3; card.classes = ["card", {"lit": level}]',
    'text("One ", span("two", color="red"), 3, text_wrap="balance", column_count=2, paint=[])',
    'rule(".card", color="red", column_count=2, starting_style={"opacity": 0}, transition="opacity 1s")',
    'print(card.kind.name, card.key, len(card.children), card.options.get("move"), card.painters)',
])
def test_an_editor_marks_nothing_in_a_line_that_is_right(server, line):
    assert server.marked(line) == []
