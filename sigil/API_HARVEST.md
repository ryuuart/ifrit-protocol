# Sigil API harvest for Claude

**Start with local projection and camera-facing cards.** Both have independent callers, a small mathematical contract and a way to compare a replacement with the existing sketches. Try interactive orbit controls next. Defer a general context API, an asset manager and frame priorities until a pair of sketches demonstrates a need that explicit arguments and existing ownership cannot meet.

This is a review of the Python and Rust Sigil tree at `4d80e81e85`. It proposes decisions for a harvest pass. The examples labelled **current** use installed APIs. Candidate spellings below are discussion points. The class sketch protocol and the function sketch protocol both matter.

For the design pass, read [Nine-slice, layer effects and typography](DESIGN_API_HARVEST.md). It includes measured examples, candidate APIs and criteria for splitting out a module.

**Shared review question for Claude and Codex.** Can an independent package implement the candidate using only public Sigil APIs? Use the [extension SDK proposal](SIGIL_EXTENSION_SDK.md) to record the smallest working example, any private access it needs and the smallest change to the host that would remove that dependency. Distinguish a recipe, an optional package, a public extension point and a change to the engine.

## 1. Where to spend the first pass

| Order | Decision | Evidence and first callers | What would justify shipping |
|---|---|---|---|
| 1 | Prototype a local coordinate option on `scene.project` | 14 occurrences in 12 sketch families. Start with [mesh_codecs/hero.py](sketches/mesh_codecs/hero.py) and [metal_linework.py](sketches/metal_linework.py). | Two leader lines stay attached through transforms and resize. Keep the front test available to the author. |
| 2 | Extract the rotation for a card facing a point | [python_flipbook_fire.py](sketches/python_flipbook_fire.py) and [square.py](sketches/scene_through_a_camera/square.py) agree numerically. [flipbook_fire.py](sketches/flipbook_fire.py) needs an upright variant. | A single card and a batch of halos turn correctly. The flame stays upright. |
| 3 | Try a drag-to-orbit calculation | [armillary.py](sketches/armillary.py) and [spell_sphere.py](sketches/spell_sphere.py) share the mapping from displacement to angles. | Preserve each instrument’s framing, limits, reset and playback behaviour. |
| 4 | Test existing primitives before extracting more helpers | Hatching, projected labels, lit panels, timelines and assets each already have partial support. | Isolate the remaining operation with two examples and a failing comparison. |
| Separate design work | GPU data flowing directly to instances, sampled fields and scene passes | The [gust study](sketches/compute_variant/gust.py) encodes numbers into colours. The [parity ledger](PARITY.md) records the work authors do for soft flames and distortion. | A device test demonstrates a capability the current public API cannot express cleanly. |

### How much of the catalogue uses these ideas?

I parsed 924 tracked Python files under `sketches/`, grouped into 129 families. A family joins `name.py` and the files in `name/`. Counts below are families with at least one matching call. They measure code present, including studies and examples, rather than runtime frequency.

| Pattern | Families | Implication |
|---|---:|---|
| `computed(...)` / `use_time()` / `signal(...)` | 100 / 98 / 58 | Keep reactive values and plain time functions easy to combine. |
| Ordinary / fixed-step `@use_frame` | 53 / 14 | Nine use both. Preserving the order between them matters. |
| `each(...)` / `when(...)` | 12 / 11 | Exercise removal, reordering and re-entry before changing ownership. |
| `world.scene(...)` / `kit.studio(...)` | 34 / 30 | Helpers are already a substantial part of scene authoring. |
| `world.instances(...)` / `compositor.shader(...)` | 23 / 81 | Sixteen use both. Inspect these before designing a buffer API. Co-occurrence alone says nothing about data flow. |
| `compositor.previous()` / `feed.Feed(...)` | 5 / 3 | Small, identifiable sets of stateful examples make good replay and cleanup tests. |

To repeat the count, parse the files from `git ls-files -- 'sketches/*.py'` with Python’s `ast`. Resolve module-level imports from `sigil`, including aliases, and count call expressions by qualified callee, once per family. For `use_frame`, inspect function decorators and split on the `time_step` keyword. This misses indirect calls, local imports and bare decorators such as `@computed` in the call count. It does not resolve shadowed variables. For projection, match calls of the form `s.to_local(*s.project(p)[:2])` with the same receiver. Inspect the hits before treating two of them as the same job.

## 2. Vocabulary and the behaviour each word promises

Use [Solid’s reactivity model](https://docs.solidjs.com/concepts/reactivity/) for dependency tracking and ownership, [React Three Fiber](https://r3f.docs.pmnd.rs/api/objects) for scene composition, [Three.js](https://threejs.org/docs/pages/Mesh.html) for the graphics terms underneath it, and [Drei](https://drei.docs.pmnd.rs/controls/introduction) for the boundary between primitives and reusable components. Keep one Python spelling for each operation. Teach translations in prose.

### How to name an operation

| What the author needs | Prefer | Avoid |
|---|---|---|
| A value derived from other values | A pure function or `computed` | An effect that copies state every frame |
| A component-owned subscription or live measurement | A `use_*` function with an explicit lifetime | A `use_*` prefix on a stateless calculation |
| A gesture | An `on_*` handler and explicit ownership of capture | Global pointer state for an element-local drag |
| A reusable composition | An ordinary component with explicit arguments | A new engine feature for a particular studio setup |
| A familiar name with different semantics | Document the difference and keep one canonical spelling | A compatibility alias that implies identical behaviour |

### Reactive state and component lifetime

| Author’s question | Existing Sigil vocabulary | Detail worth preserving |
|---|---|---|
| What gets created once? | Component, function sketch, owner | A function sketch builds its tree once per mount. Ordinary helper calls share the active owner. A row can have its own lifetime. A class sketch has a separate setup/update/draw protocol. |
| What can change? | `signal`, `.set(value)`, `.peek()` | Calling a signal reads it. Pass the signal itself to a property for a live binding. Python evaluates `width=count()` immediately. A callable passed to `.set` is not an updater shorthand. |
| How do I derive another value? | `computed`, `Readable`, `access`, `untrack` | A [memo](https://docs.solidjs.com/reference/solid-js/reactivity/create-memo/) is the nearest Solid concept. Sigil recomputes lazily on read. Writes inside a computed are forbidden. Use `access` for values that may be plain or reactive. |
| How do I synchronise with something external? | `effect(source, action)`, `on_mount`, `on_cleanup` | Compare Solid’s [two-phase effect](https://docs.solidjs.com/reference/solid-js/reactivity/create-effect/). Sigil takes an explicit signal or computed source. Reads in the action do not add triggers. A returned cleanup runs before replacement and on disposal. |
| What stays alive in a changing collection? | `each`, `when`, `error_boundary` | Solid’s [For](https://docs.solidjs.com/reference/solid-js/components-jsx/for/) has several keying modes. Sigil matches hashable items by value, accounts for duplicates and can supply a live index. Use stable IDs for mutable records. A row leaving through a transition can return before disposal. |

**Example, current.** Given a signal `level`, pass `level` through a component and bind `computed(lambda: 2 * level())` to a width. Reading `level()` once in the component body captures a number. Replacing a binding with a plain assignment disconnects it. Give each animated property one writer.

A useful regression test changes a source twice before the next frame and checks that its effect observes the final value once. A read between writes can still see the intermediate value. This distinction matters before introducing a public batching API.

Inspect [signal values](python/sigil/signals/values.py), [effects](python/sigil/signals/effects.py), [owner](python/sigil/signals/owner.py), [rows](python/sigil/signals/rows.py), [list and condition](python/sigil/signals/components.py). The public imports for `effect`, `on_mount` and `on_cleanup` come from `sigil`. The signal constructors come from `sigil.signals`.

### Scene composition, timing and input

| Familiar term | Sigil’s current term | Where a direct translation breaks |
|---|---|---|
| R3F `Canvas`, Three `Scene` | `scene(...)` inside a function sketch | It is a layout element. The host owns the device and clock. `elements.canvas` is a 2D drawing. Class sketches can explicitly render through `World`. |
| Three `Mesh` / geometry | Body / `body.mesh` | A body combines geometry, material and placement. `model(mesh, ...)` constructs one in a function sketch. A material shared between bodies changes on all of them. Scale an existing body when only its display size changes. |
| Ref | The Python object returned during construction | Keep the handle. Updating `body.rotation.y` needs no wrapper. Assigning over a bound axis detaches that axis. |
| Camera and transform | `camera`, `position`, `rotation`, `quaternion`, `scale` | Numeric field of view is radians. Prefer `fov="40deg"` in examples. Sigil’s combined rotations correspond to Three’s ZYX convention. Include multi-axis poses in tests. |
| [R3F events](https://r3f.docs.pmnd.rs/api/events) | `on_click`, `on_pointer_down`, `event.point`, `event.stop_propagation()` | Hits propagate nearest first through ancestors, then farther hits. R3F adds capture to the hit list. Sigil routes captured events exclusively through the holder and its ancestors. Off the body, `event.point` can be `None`. |
| [useFrame](https://r3f.docs.pmnd.rs/api/hooks) | `@use_frame`, `@use_frame(time_step=...)` | Ordinary callbacks start with zero delta and may run without a new picture. Fixed callbacks advance by their own step. Pure motion can instead derive directly from `use_time()`. |
| [On-demand rendering](https://r3f.docs.pmnd.rs/advanced/scaling-performance) | Retained scene, reactive invalidation, `Session.frame` | Reusing the previous picture, waking a host and advancing simulation time are three separate decisions. An idle scene can coexist with a live feed. |

The useful order in [component.py](python/sigil/component.py) and [frame.py](python/sigil/frame.py) is input against the previous presentation → update time and transitions → feeds → due fixed steps → ordinary callbacks → reconcile rows and settle layout/effects → paint changed output. New rows can receive their first zero-delta callback as they are brought in. This is a summary of dependencies, not a promise of one layout pass.

For authors, distinguish **hidden** (`visible=False`, retains the object and removes it from picking), **removed** (a conditional child leaves its parent) and **disposed** (the owner has ended and released its work). Hiding is no substitute for stopping an external subscription. See [scene semantics](python/docs/scenes.md) and [input](python/docs/sketch/events.md).

## 3. Three extractions to try

### A. Project a world point into the right coordinate system

**Current.** [Mesh codecs](sketches/mesh_codecs/hero.py) updates leader endpoints while a piece turns. [Metal linework](sketches/metal_linework.py) takes a measurement for a fixed view. [Feed doors](sketches/feed_doors/drum.py) applies offsets after conversion. All three use a variation of this expression.

```python
x, y = space.to_local(*space.project(body.to_global(point))[:2])
```

It crosses three coordinate spaces and discards the camera test. [Projected](python/sigil/world/measuring.py) already returns `x, y, in_front`. A point in front can be outside the viewport or behind another object. [The riding label](sketches/point_and_press/riding.py) uses a ray for occlusion and converts to a separate overlay’s coordinates. Keep that distinction.

**Candidate.** Try `space.project(world_point, relative_to=overlay)`, retaining the existing page default and the `Projected` result. Passing `space` as the target covers the repeated case. First test the current explicit sequence with the front check intact. Add the option only if it improves those callers, including the separate overlay. Keep the input in world coordinates. A point on a body still starts with `body.to_global(point)`.

- Put the conversion alongside `project` in [world/measuring.py](python/sigil/world/measuring.py) and align the [typed scene surface](python/sigil/world/element.py). Reuse the destination’s existing transform and error behaviour.
- Run the probe below. Then offset, rotate and resize the overlay independently, move the camera, hide the anchor behind the near plane, and put an opaque panel in front of it. Check against explicit conversion for valid points. A failed front test must let the label disappear. Occlusion remains a separate choice.
- Keep placement policy, clipping, leader design and label typography in the sketch. Avoid introducing a new label system just to remove a coordinate conversion.

### B. Face an eye position, an upright axis or the camera plane

**Current.** Compare `facing` in [the Python flame cards](sketches/python_flipbook_fire.py), [the halo batch](sketches/scene_through_a_camera/square.py) and [the fire basket](sketches/flipbook_fire.py). The first two independently compute pitch and yaw toward an eye point. The third only rotates about Y. [Drei’s Billboard](https://drei.docs.pmnd.rs/abstractions/billboard) is a useful naming precedent, but its [implementation](https://github.com/pmndrs/drei/blob/master/src/core/Billboard.tsx) uses camera orientation and compensates for the parent rotation. Off-axis perspective makes these choices visibly different.

**Candidate.** Try a plain function such as `facing(position, target, *, upright)` for a positive-Z card. Take one position or a batch. Specify positions and target in the same coordinate system. Start with a required target and explicit upright choice. Return values usable by `rotation=` on a body or `instances`. A general billboard component can wait until a sketch actually needs camera-plane alignment or inherited transform handling.

**Numerical check.** I evaluated both existing batch functions with NumPy’s `default_rng(0).uniform(-3, 3, (512, 3))`, eye `(1, 2, 5)` and the flame’s `"square"` mode. All rotations agreed to absolute tolerance `1e-12`. Rotating the local +Z direction reproduced the normalised vector from each point to the eye. This checks the point-facing case only.

**Before promotion.** Compare an off-centre halo, an upright fire, a rolled camera and a rotated parent. Define coincident eye/point and vertical-axis behaviour explicitly. With an orthographic camera, parallel cards make a useful counterexample to pointing each at the eye. Preserve bulk input and measure any new conversion. Keep a per-instance Python loop out of the library. Inspect [instance packing](python/sigil/_instances.py) and [world objects](python/sigil/world/objects.py) first.

### C. Separate the drag gesture from the camera shot

**Current.** [Armillary](sketches/armillary.py) and [Spell Sphere](sketches/spell_sphere.py) latch the starting pointer and angles. One viewport width changes yaw by a full turn and one height changes pitch by half a turn before clamping. They have different pitch limits, projection, framing and autoplay rules. Both are class sketches. [kit.orbit_camera](python/sigil/kit/light.py) already solves a timed orbit. [fit_camera](python/sigil/world/view.py) solves framing.

**Candidate.** First share a pure drag-to-angles calculation in a trial, using the actual interaction rectangle. Keep press state, target, zoom, damping, key bindings and reset behaviour with the caller. For a function sketch, try a thin control using capture and an explicit camera argument. [Drei controls](https://drei.docs.pmnd.rs/controls/introduction) provide a useful model for teardown and ordering. Avoid a helper that silently binds to the first camera or takes ownership of an unrelated property.

**Test.** A quarter-width drag from the same starting point produces the same yaw change at two sizes, regardless of event count. Drag past the boundary, release, and move again. Then remove the component while held. Check that no callback or capture survives disposal, the next drag has no jump, and both instruments still reset to their own view.

## 4. Decisions to hold until the evidence changes

### Context and implicit scene hooks

A Solid [provider](https://docs.solidjs.com/reference/solid-js/components-context/use-context/) is most useful when unrelated intermediate components forward the same dependency. Look for two examples where ordinary arguments or a closure impose that cost. The existing [runtime Context](python/sigil/context.py) carries sketch state. It is a different concept.

Python evaluates `scene(instrument())` before `scene` can establish an enclosing scope for `instrument`. A temporary Python context manager also exits before later rows mount. An owner can outlive a scope and can create children under different providers. A single mutable field on that owner cannot distinguish those siblings.

If a provider earns its place, prototype a child factory with a captured environment at registration. Check nested overrides, sibling isolation, a row first opened on a later frame, leave/re-entry, cleanup, reload and two concurrent sessions. Define whether an object moved between groups inherits from its creator or its current spatial parent. Prefer lexical ownership for services. Keep cameras explicit until the multiple-scene case is resolved. `use_bounds(scene_element)` and `frame.size` already cover different measurements.

### Assets and asynchronous resources

[R3F useLoader](https://r3f.docs.pmnd.rs/api/hooks) combines cached loading with suspension. Sigil already has [file resolution and caching](python/sigil/_files.py), [image loading](python/sigil/io.py), [mesh reading](python/sigil/solids.py), [feeds](python/sigil/feed.py) and error boundaries. The file cache uses absolute path, read options, modification time and size, with weighted eviction. External-buffer `.gltf` files deliberately bypass the mesh cache. Mesh reading flattens geometry and omits movement and materials. An animated scene loader is a separate design.

Test a slow image swap and a slow mesh swap before adding a resource primitive. Start A, then B, complete B first, unmount one of two consumers, then finish A. The live consumer keeps B. Only the last consumer can release shared work. Include failure, retry, dependency changes and a save during a pending load. Deliver completion on the sketch thread. Publish loading and failure state only when those transitions are useful to authors. Keep synchronous reads simple. Reuse feed lifetime lessons from [feed doors](sketches/feed_doors/crossing.py) without treating an event stream like an immutable asset.

### Frame priorities, stores and invalidation

[Positive render priority in R3F](https://r3f.docs.pmnd.rs/api/hooks) can transfer responsibility for rendering to a callback. That is a much larger contract than ordering callbacks. First express a camera following a moving target by deriving both poses from one value, or update them explicitly in one callback. If two independently mounted controls still need ordering, trial a stable order **within a phase**. Keep equal-priority registration order and simulation timestamps, including after reload. Do not let an ordering argument take over rendering.

A general store, transaction, suspense boundary, portal or renderer hook needs an independent use case. For a stale drawing, first check signal reads, in-place array mutation and the drawing’s existing `repaint()`. For a paused simulation, check host wake-up and time advancement separately. [Live behaviour](python/docs/live.md) and [session controls](python/sigil/session.py) are the starting points.

### Keep helpers small and respect the medium

- **Hatching.** [Arms](sketches/arms_function/drawing.py), [metal sections](sketches/metal_linework/holds.py) and [the sight study](sketches/point_and_press/sight.py) clip long strokes. [brush.hatch](python/sigil/brush.py) cuts centre lines to the region. Origin, phase, perpendicular spacing and end caps affect the result. Compare an adjacent pair of regions and a thick line at a hole before replacing any of them.
- **Lighting.** [kit.studio](python/sigil/kit/studio.py) already returns a scene. It has separate lamp and surroundings helpers. [Soft boxes](sketches/soft_boxes/lamps.py) adds visible faces and housings. Isolate the alignment of a light and its visible emitter before generalising the rig. Check reflected appearance and avoid doubling illumination.
- **Time and trails.** [kit.timeline](python/sigil/kit/readings.py) displays marks. [motion](python/docs/motion.md) evaluates time functions. A cue sequence owns ordering and replay. Likewise [brush.ribbon](python/sigil/brush.py) makes a 2D outline and [curves.ribbon](python/sigil/curves.py) builds a spatial strip. A trail additionally owns history. Test the missing behaviour before creating a third ribbon spelling.

## 5. The VFX work that needs new primitives

Use a signal for a control value, a field for a spatial sample, a buffer for structured data, a texture for an image or grid, a pass for work and a body or drawing for presentation. Reserve `effect` for reactive side effects. A material can use a texture without owning the simulation that produced it.

### First experiment with instanced leaves in a gust

[gust.py](sketches/compute_variant/gust.py) packs each number into three colour channels, evolves a picture with `previous()`, then converts it back through `io.to_array`. This is a particular study within the sketch. The live falling-leaf scene does not rely on that readback every frame. [gpu.rs](crates/sigil-compositor/src/gpu.rs) specifies RGBA8 unorm for compositor textures. That fact alone says nothing about the precision of every internal lighting pass.

Try a fixed-capacity buffer of positions and velocities. Advance it once per simulation step. Let the draw consume the results directly, as in the [Three.js storage buffer workflow](https://threejs.org/docs/pages/StorageBufferNode.html). Keep explicit readback for inspection. Before exposing a spelling, decide stride, component type, live count, who owns the allocation, device affinity and which writes each pass sees. Separate previous and next state when neighbours read one another.

1. Compare a small seeded run against the sketch’s `stepped` NumPy implementation. State the numerical tolerance and account for the old packing quantisation.
2. Draw the same state in two views. Confirm both see the same step and that neither draw advances it. Check a zero-step frame and several fixed steps before one picture.
3. Inspect transfers to show that drawing consumes the buffer without a synchronous CPU round trip. Test resize, restart, changed layout after a save, removal and fresh replay. Check disposal when the last consumer goes away.
4. Find a second user before promoting a general compute interface. Try the flock in [forces](sketches/forces.py), where neighbourhoods matter. A constant-capacity buffer does not cure all-pairs neighbour cost. Leave a full point-operator network outside this pass, consistent with [PARITY](PARITY.md).

A floating-point target would improve feedback precision but would still leave the buffer-to-draw problem. Evaluate typed image formats separately. Preserve existing colour and premultiplied alpha behaviour. A velocity or distance texture should not be colour corrected.

### Two further experiments

**Fields.** [Tides](sketches/noise_and_flow/tides.py) returns velocities, [brushes](sketches/brushes/fields.py) uses a turning rule, [physics](python/sigil/physics.py) expects acceleration from a force, and [distance fills](python/sigil/fills/patterns.py) already return a painted result. These carry different units. First sample one explicit two-component velocity field in a streamline and an advected mark. Document domain, units, time, edges and interpolation. Require a conversion to heading for hatching or a defined force law for particles. Postpone a universal field class until a second representation needs it.

**Scene outputs.** Start with opaque scene colour and depth from the same camera. [Three.js render targets](https://threejs.org/docs/pages/RenderTarget.html) give useful terms. Use [fire baskets](sketches/flipbook_fire.py) to test a flame fading as it intersects iron. Define whether depth is device depth or linear view distance, how background and multisampling resolve, and which surfaces contribute. A transparent card must not sample an attachment it is writing. Keep colour blending, depth fade and distortion separate. Ask for normals, IDs or motion vectors when another sketch needs them.

Python describes work and retains handles. Keep native loops in the crate that owns the data. [The Python bridge](crates/sigil-python) translates arguments. The compositor and world should exchange a device resource through their existing boundary. Avoid introducing a device singleton into the public authoring model.

### Keep these separate from API extraction

| Request | Existing foothold | First question to resolve |
|---|---|---|
| Audio, MIDI and external control | [Feed and OSC decoding](python/docs/messages.md), [controller adapters](sketches/control_surfaces/wires.py) | Can two devices deliver time-stamped input and reproduce the same changes from a recording? Keep optional device dependencies at the edge. |
| Simulation caching and scrubbing | [Session](python/sigil/session.py), [keyed composition history](python/docs/composition.md) | Can restoring a checkpoint reproduce a fresh replay including random state, events and feedback surfaces? A saved image alone cannot resume a simulation. |
| Performance inspector | [Element benchmarks](python/benches/elements.py), [live host](python/sigil/live.py) | Can an author distinguish Python updates, layout, CPU submission, device work and readback? Avoid presenting CPU submission time as GPU time. |
| Wet media and evolving finishes | [Brush studies](sketches/brushes.py), [surface maps](python/docs/surfaces.md) | Does a second stroke really transfer pigment from the first? Separate material state from how lights reveal it. |

## 6. Verification and handoff

**Current, runnable.** From `sigil/`, feed the following block to `.venv/bin/python -B`. This checks construction, coordinates, hit identity, input, binding and frame mutation without drawing a device frame. It also demonstrates why `in_front` cannot be labelled “visible”.

```python
from math import isclose
from sigil import Session, sketch, use_frame
from sigil.signals import computed, signal
from sigil.world import cuboid, material, scene
from sigil.elements import box

made = []
@sketch(size=(640, 360))
def example():
    selected = signal(False)
    size = computed(lambda: 1.4 if selected() else 1.0)
    cube = cuboid(1, 1, 1, scale=size,
                  material=material("#e4002b", unlit=True),
                  on_click=lambda: selected.set(not selected.peek()))
    view = scene(cube, position="absolute", left=100, top=60,
                 width=300, height=180)
    made.append((cube, view))

    @use_frame
    def spin(frame):
        cube.rotation.y += frame.delta

    return box(view)

s = Session(example)
try:
    s.frame(0)
    cube, view = made[0]
    p = view.project(cube.to_global((0, 0, 0)))
    assert p.in_front and (p.x, p.y) == (250, 150)
    assert view.to_local(p.x, p.y) == (150, 90)
    assert view.raycast(p.x, p.y)[0].body is cube
    assert not view.project((0, 0, 10)).in_front
    assert view.project((100, 0, 0)).in_front
    for i, scale in enumerate((1.4, 1.0), 1):
        s.pointer(p.x, p.y, True)
        s.pointer(p.x, p.y, False)
        s.frame(i / 2)
        assert isclose(cube.scale.x, scale, abs_tol=1e-5)
        assert isclose(cube.rotation.y, i / 2, abs_tol=1e-5)
        assert len(made) == 1
finally:
    s.finish()
```

**Checks performed on the existing SDK.** All 604 tests in the eight modules below passed in the device-enabled run. The restricted attempt could not access a graphics adapter and yielded 472 passes, 107 skips and 25 failures. The same selection passed with Metal available. No whole-repository, performance or proposed-API result is implied.

```sh
.venv/bin/python -B -m pytest -p no:cacheprovider -q -rs \
  python/tests/test_signals.py python/tests/test_signals_components.py \
  python/tests/test_effects.py python/tests/test_frame.py \
  python/tests/test_use_bounds.py python/tests/test_world_standing.py \
  python/tests/test_world_measuring.py python/tests/test_delivering.py
```

### Other direct checks on the current tree

- Reorder A/B to B/A, then remove A. No row remounted on reorder. A cleaned up on removal and B on session finish.
- Change a signal read only in an effect’s action. No rerun. Write the source twice before the next frame. Cleanup precedes the one new action, with the last value.
- Register an ordinary callback first, then fixed callbacks A at 0.25 seconds and B at 0.125 seconds. Advancing from zero to 0.25 gave an initial frame, B, A, B, then the ordinary frame. A and B shared a due time and kept registration order.
- The projection and card checks validate existing mathematics and state. They do not establish pixel equality of a future extraction.

### What to return from the harvest

For each candidate, record the callers, the smallest shared operation, its one public home if earned, the observable change and the cases intentionally left local. Show the previous and proposed call sites together. Run the relevant module tests, compare a fresh run with a retained run after editing and removal, and inspect representative frames before and after the migration. For interactive sketches, replay the same inputs. Keep device, CPU and page-engine results separate. Preserve a reference image independently of the candidate render.

Update the [authoring guide](python/README.md) and its relevant subject page for accepted APIs. Check [the documentation test](python/tests/test_readme.py) and [sketch examples](python/tests/test_sketches.py). Amend the parity ledger only where the capability changes. Keep design proposals here out of the public reference until implemented. A decision to leave an operation in a sketch is a useful result when the evidence says it belongs there.
