"""Values that say when they ran and what they read, so that a graph of them can be drawn as it is and not as it was meant.

A signal or a computed tells nobody that it was written, worked out or read. Here each is held by a Node of its name, and what is
read through the node is noted for whichever function is running. That is a plain list of names: a computed may write no signal.
"""

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from sigil import effect, use_frame
from sigil.signals import Readable, computed, signal

SIGNAL, COMPUTED, EFFECT = "signal", "computed", "effect"


class Node:
    """A named value of the circuit. Call it to read it; ``live`` is the signal or the computed itself, for an element to follow."""

    def __init__(self, circuit: "Circuit", name: str, kind: str):
        self.circuit, self.name, self.kind = circuit, name, kind
        self.live: Readable = None      # type: ignore[assignment]
        self.reads: set[str] = set()    # what it read the last time it ran

    def __call__(self) -> Any:
        if self.circuit.running:
            reader = self.circuit.running[-1]
            reader.reads.add(self.name)
            self.circuit.wires.add((self.name, reader.name))
        return self.live()

    def peek(self) -> Any:
        return self.live.peek()

    def set(self, value: Any) -> None:
        if value != self.live.peek():
            self.circuit.happened.append((self.name, True))
            self.live.set(value)


@dataclass(frozen=True)
class Spread:
    """What came of one thing that was done: how often each node ran, how often it came out another, and which wires were read."""

    title: str = ""
    ran: Counter = field(default_factory=Counter)
    other: Counter = field(default_factory=Counter)
    read: frozenset = frozenset()


class Circuit:
    """All the nodes by name, and for each kind of thing that is done the spread of the last time it was. "done" is that of the last
    pull that came as far as an effect."""

    def __init__(self) -> None:
        self.nodes: dict[str, Node] = {}
        self.running: list[Node] = []
        self.wires: set[tuple[str, str]] = set()
        self.happened: list[tuple[str, bool]] = []      # since the frame began: a name, and whether it is another now
        self.spreads = {name: signal(Spread(), equals=False) for name in ("pull", "done", "report", "tile")}
        self.roots: dict[str, set[str]] = {}            # whose spread is being written, and the signals it set out from
        self.lately: set[str] = set()                   # the signals written in the picture before
        self.new: dict[str, str] = {}                   # the title of a spread that nothing has run for yet
        use_frame(lambda _: self._gather())

    def signal(self, name: str, value: Any) -> Node:
        node = self.nodes[name] = Node(self, name, SIGNAL)
        node.live = signal(value)
        return node

    def computed(self, name: str, function: Callable[[], Any]) -> Node:
        node, last = Node(self, name, COMPUTED), [object()]

        def run() -> Any:
            node.reads = set()
            self.running.append(node)
            try:
                answer = function()
            finally:
                self.running.pop()
            self.happened.append((name, answer != last[0]))
            last[0] = answer
            return answer

        node.live = computed(run)
        self.nodes[name] = node
        return node

    def effect(self, name: str, source: Node, act: Callable, defer: bool = True) -> None:
        """What is done once a node is another. It counts as run, and what it answers ends what it began."""
        node = self.nodes[name] = Node(self, name, EFFECT)
        node.reads = {source.name}
        self.wires.add((source.name, name))

        def run(now: Any) -> Any:
            self.happened.append((name, True))
            return act(now)

        effect(source.live, run, defer=defer)

    def begin(self, what: str, title: str, *roots: str) -> None:
        """From here on what comes of these signals is written down as the spread of this, over what was there."""
        self.roots[what] = set(roots)
        self.new[what] = title

    def _gather(self) -> None:
        """Shares out what ran in the last picture among the things that were done, each by the signals it can be traced to."""
        happened, self.happened = self.happened, []
        if not happened:
            return
        # What a write leads to runs in the picture after it, so what was written in the one before is still looked for.
        now = {name for name, _ in happened if self.nodes[name].kind == SIGNAL}
        written, self.lately = now | self.lately, now
        come_from = {name: {name} for name in written}

        def sources(name: str) -> set[str]:
            if name not in come_from:
                come_from[name] = set()
                come_from[name] = set().union(*(sources(read) for read in self.nodes[name].reads))
            return come_from[name] & written

        for what, roots in self.roots.items():
            mine = [(name, other) for name, other in happened if sources(name) & roots]
            if not mine:
                continue
            before = Spread(self.new.pop(what)) if what in self.new else self.spreads[what].peek()
            names = {name for name, _ in mine}
            spread = Spread(
                before.title, before.ran + Counter(name for name, _ in mine), before.other + Counter(name for name, other in mine if other),
                before.read | {(read, name) for name in names for read in self.nodes[name].reads})
            self.spreads[what].set(spread)
            if what == "pull" and any(self.nodes[name].kind == EFFECT for name in spread.ran):
                self.spreads["done"].set(spread)

    def count(self, kind: str) -> int:
        return sum(node.kind == kind for node in self.nodes.values())
