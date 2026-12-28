# An extension SDK for Sigil

**Decision for the harvest.** Could a designer publish a package that other people can install, inspect, animate, render and test without editing Sigil or importing its internals? Start by making that possible for two packages with different needs. Treat discovery, execution and compatibility as separate decisions.

This is a proposal against `sigil/` at `3dc599397`. All source paths below are relative to that directory. The meter example runs today. The drawing adapter and capability declarations are proposals.

## Shared review for Claude and Codex

For each candidate in [the API harvest](API_HARVEST.md) or [the design studies](DESIGN_API_HARVEST.md), review both sides of the same example.

- **Package author.** Show the public imports and the shortest working call. Identify the first point that requires private access or a change to Sigil. If the public API suffices, record the example and stop there.
- **Host maintainer.** For each gap, identify the value that must cross the boundary, who owns it, what invalidates it and when it is released. Name the smallest change and a test that would distinguish it from the current behaviour.

Keep the two observations together in the harvest result. Say whether the example belongs in a sketch, a separately installable package, an existing public interface or the engine. Keep proposed names out of the reference until they ship.

## Choose the least powerful interface that can express the work

| What an author contributes | Existing route | Where the host must help |
|---|---|---|
| A nine-slice skin, halftone, foil or animation selector | Import a Python function that produces a fill, paint step, composition, material or motion | Document valid return types, units and backend requirements. No registration needed. |
| A measured music staff, equation or interactive dial | `Kind`, `Element`, `placed.state`, explicit declarations and paint steps | Make measurement, baseline, hit bounds and invalidation testable. Use a component owner for external resources. |
| A radial or constraint layout | Give a `Layout` to a `Tree`, or derive from `BoxLayout` | Layout selection is per tree. A custom layout inside one ordinary box needs a deliberate bridge for sizing, input and focus. |
| A reactive drawing used as a mask, texture and filtered layer | A retained `Tree` or `Graphics` with author-managed updates | Prototype a small public drawing adapter. Keep the painter and native scene private. |
| A live controller, tracker or external renderer | `Feed` for messages, `guest` for live pictures on supported hosts | Specify when input is sampled, how stale input behaves and what export replays. |
| A persistent GPU simulation or a different shaping engine | A focused native integration | Host ownership of scheduling, resources, versioning and failure recovery. Require two real integrations before designing a common binary interface. |

The useful division is **what value crosses the boundary**. A drawing can become a texture. A layout must return places. A live controller emits values. A typography engine must preserve clusters, metrics and source ranges. They can share packaging and tests without sharing one execution model.

## The first new extension point I would try

A designer can write a callback for a canvas today. Reusing the same reactive drawing as an independent source in a composition takes extra work. In `python/sigil/compositor.py`, `is_maker` looks for `_paint` and `wanted` consults `_wants`. In `python/sigil/painter.py`, the painter maps a maker's identity to a surface and walks known node kinds. Publishing those internals would bind extension authors to how a frame is assembled.

First try a typed helper around a retained tree or graphics, using the existing public operations. Compare it with a proposed `drawing(width, height, paint)` that returns an ordinary drawable source. A useful public guarantee would be that the same source can be consumed twice without stepping the simulation twice. If a helper satisfies the tests, keep it a helper.

- Give the callback a local graphics surface and logical dimensions. Use a declared signal or owner for time. Painting may be repeated, so advance simulation in the frame lifecycle.
- Separate a paint change from a size change. Allow conservative repainting. Track reads only where the host can unsubscribe on disposal. Check resize, scale, two independent instances and two consumers of one instance.
- For effects that grow, declare output extent separately from the input area needed for a requested crop. Blur can need neighbouring pixels. Feedback needs a reset and seek policy. A shader over the current image does not by itself provide either contract.
- Keep state with the mounted instance. A failed reload should leave the last good instance usable. On replacement, unsubscribe and close owned resources once. Avoid module-level mutable registries.

**Second question for the host.** Can an author expose a parameter once and have the inspector, presets and automation agree about it? Try optional metadata on two real effects, with stable parameter IDs, units, defaults, ranges, animatability and versioned saved values. Keep these separate from the Python call signature where a value is a callback or live source. A preset should reopen without serialising a GPU handle or executing a stored Python expression.

## Where to draw the line in typography

A package can turn a delimiter rule into spans, animate a shaped group or place a complete measured block. A `Kind` can report a baseline for that block. It cannot decide the breaks inside a neighbouring paragraph. For baseline grids, fallback diagnostics and keep-with-next decisions, first expose results and bounded choices from `sigil-text`. Try an immutable snapshot of runs and placements before a callback inside shaping. The existing custom flow's `band` answers geometry, and recursively laying out text during setting is already restricted. Keep per-glyph work in Rust where it runs at frame frequency.

## Package and compatibility model

1. **Explicit imports first.** Publish an ordinary package with a dependency range for `sigil-sketch`, examples and tests. Verify a clean installation with the built wheel. Check that a package imports only public names and can run beside another extension without global registration. Provide migration notes for the public contracts that change.
2. **Optional discovery for authoring tools.** Python [entry points](https://packaging.python.org/en/latest/guides/creating-and-discovering-plugins/) can advertise providers. Enumerate metadata separately from loading code. Show package identity, version and required capabilities before activation. Use a qualified identifier for collisions. An imported extension runs with the host's permissions. Use a separately isolated process when code requires a trust boundary.
3. **Capabilities per operation.** Distinguish CPU rendering, device rendering, live-only input, deterministic replay and persistent state. Make an unsupported export identify the specific operation and available fallback. Keep any fallback visible to the author.
4. **One conformance suite with optional sections.** Test construction, two instances, paint reuse, independent disposal, retained versus fresh frames, resize, pixel ratio, session finish, failed reload and headless export. Add effect-specific probes for bounds and temporal dependencies. Only offer compatibility claims for the combinations actually tested.

## Concrete evidence

Under `sigil/`, run this example with `.venv/bin/python` on a device-enabled host. The test deliberately records paint calls in a list. The element runs through the stock tree and compositor. It needs no plugin loader.

```python
from sigil import Session, filters, sketch
from sigil.compositor import stack
from sigil.elements import PAINT, Element, Kind, Tree
from sigil.signals import signal

calls = []

class Meter(Kind):
    name = "meter"
    declares = PAINT | {"level"}

    def paint(self, graphics, placed):
        x, y, width, height = placed.inner
        level = placed.own["level"]
        calls.append(level)
        graphics.no_stroke()
        graphics.fill("white")
        graphics.rect(x, y, width * level, height)

meter = Meter()
level = signal(0.25)
tree = Tree(120, 30)
tree.render(Element(meter, level=level, width=120, height=30))

@sketch(size=(120, 30))
class Study:
    def draw(self):
        return stack(tree, filters.glow(tree, radius=2))

session = Session(Study)
try:
    alpha = []
    for index, value in enumerate((0.25, 0.25, 0.75)):
        level.set(value)
        image = session.frame(index / 60).render("device", 1)
        alpha.append(image.rgba8()[4 * (15 * 120 + 60) + 3])
    print(calls, alpha)
    assert calls == [0.25, 0.75]
    assert alpha == [0, 0, 255]
finally:
    session.finish()
```

On Metal, the three frames gave two paint calls and centre alpha values of 0, 0 and 255. This checks retained element painting with two consumers. It does not count GPU passes or prove that an arbitrary third-party source can render on every backend.

**Lifecycle gap confirmed on CPU.** Register a callback with `from sigil import on_cleanup` inside a function sketch returning a box. Rendering one frame with an explicit `Session` and calling `finish()` invoked the callback once. The same callback registered on a fresh run through `sigil.render(..., to="cpu")` had not fired when the call returned. This is already recorded in `python/docs/running.md`. Address it before promising resource cleanup for every host path. Use an explicit session and a finally block in the meantime.

## What to borrow from other SDKs

- [Solid ownership and cleanup](https://docs.solidjs.com/reference/solid-js/advanced/specialized-reactivity/on-cleanup/) give the lifetime question. Which owner is responsible for the subscription?
- [React Three Fiber extend](https://r3f.docs.pmnd.rs/api/objects) adds constructors to a renderer's vocabulary. Sigil authors can already use ordinary Python constructors directly. Registration becomes useful when a host needs a catalogue or a saved document must resolve an identifier.
- [TouchDesigner custom operators](https://docs.derivative.ca/Custom_Operators) distinguish families by the data they exchange. [OpenFX effect actions](https://openfx.readthedocs.io/en/latest/Reference/ofxImageEffectActions.html) give a precise model for spatial and temporal dependencies.
- [Bevy plugins](https://docs.rs/bevy/latest/bevy/app/trait.Plugin.html) configure an application. Reserve that authority for host integration. Sigil's own `crates/sigil-page-interface/src/version.rs` fingerprints a specific interface. That is a useful precedent for version checks and a narrower promise than long-term binary compatibility.

**Source trail.** Read `python/docs/elements/extending.md`, `python/docs/testing.md`, `python/docs/messages.md`, `python/docs/guest-pictures.md`, `python/docs/live.md`, `python/docs/composition.md` and `python/docs/text.md`. Look at `sketches/interface_gloss/controls.py` and `sketches/arrangements/called.py` for custom kinds, `sketches/outlines/nine.py` for a reusable fill, and `python/sigil/finishing/dies.py` for a domain-specific protocol.

**First milestone.** Install a nine-slice package and an animated lettering package into a clean environment. Render both independently and combine them in one sketch. Resize the panel, edit the caption, use its drawing twice and remove one instance. Report which operations needed private imports, new engine facts or an undocumented lifecycle assumption. Those findings should determine the first public SDK surface.
