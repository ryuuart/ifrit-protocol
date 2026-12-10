---
name: rust-refactor-basics-2026-12-07
description: "DECIDED with the owner 2026-12-07 for the sigil/ Rust+Python tree — sketch is a class under @sketch, one per-frame method, self.context holds independent parts; plus the direction calls made on the way"
metadata:
  node_type: memory
  type: project
  originSessionId: 23c300e6-71ab-4473-b964-495021e47e97
  modified: 2026-12-08T08:07:08.955Z
---

Architecture interrogation of `sigil/` (the Rust + Python rewrite) by example, 2026-12-07. Paper only, nothing built.

**Basics settled by the owner**
1. A sketch is a class under `@sketch(...)`; settings are the decorator's arguments (guards misspelt settings). The function form and the `configure` + plain functions form go.
2. `update` and `draw` are separate (owner reversed the one-method choice on 2026-12-08 once catch-up under a fixed step was explained): `update` changes the data, `draw` views the data model and changes nothing. No `setup` hook; starting state is `__init__`.
4. The drawing object stays fused as in p5 (surface and verbs in one object, with a current fill and stroke), but `Pen` is the wrong name for it because a pen is a tool, not a surface: rename to "graphic or something" (owner, 2026-12-08; exact word still theirs to pick). Splitting it into shape values + tool values + a picture was REJECTED as more confusing. A sketch does not compose another sketch.
3. `self.context` holds what a sketch is given (clock, pointer). Each part is its own class that works and is tested with no sketch; the context has no behaviour. Owner chose this over explicit arguments, by-name arguments and imported ambient modules, knowing the costs (deep access, invisible to editors, reserved name): "embrace some limitations if it makes authorship easier instead of supporting everything".

5. The fused drawing object is named `Graphics` (owner leaned to it 2026-12-08); it is large but cohesive, and only drawing verbs and drawing state may live on it (`time`, `frame` come off). `draw(graphic)` reads weirdly to the owner: they want a way to denote "the main canvas" that is not p5-opinionated, since the system is more general than 2D drawing. Form undecided.
6. REQUIREMENT (owner, 2026-12-08): saving the file of a running sketch must not interrupt or reset its state; only an explicit restart of the whole sketch does.

7. `draw` takes no argument and RETURNS what is shown (owner's idea 2026-12-08: makers each produce a texture, all composed into one final product; "maybe it's something we return"). A canvas may be kept on `self` and cleared each frame (explicit `clear()`, the taught form) or made new per frame. Leaving out `clear()` for trails is an ACCEPTED exception to "draw changes nothing", with gaps under catch-up. Open: how overlays carry opacity/blend, the repeated size, the owner's word for "a thing that can be shown".

8. Hot reload (owner, 2026-12-08): on save the sketch keeps its data and takes the new code; quirks such as an edited starting value not applying are "expected hot reloading behavior". A `setup` method (not `__init__`) is where state is made, "to decouple language weirdness with us needing some lifecycle" — so the lifecycle is `setup` / `update` / `draw`. This supersedes "no setup hook" in item 2.

9. `finish` closes what `setup` opened (owner chose this over "whoever runs the sketch opens it"); all four methods optional. Replay = a script feeds the sketch's model directly.
10. BASIS ACCEPTED 2026-12-08 ("much easier basis and something similar to p5. We can start here"): @sketch class; setup/update/draw/finish; self.context parts in place before setup; Graphics made by the sketch and returned from draw; save keeps data and swaps code, restart finishes the old and builds a new one.
11. REQUESTED 2026-12-08: port SigilWeave (C++, `apps/spell-circle-canvas/src/sigilweave`, ~41k lines, FEATURES.md is its catalogue) to `sigil-text` "with full capabilities", and text must be paintable onto the sketch like a Graphics. My finding, unverified against Parley's source: Weave's line-interval layout, Knuth-Plass, hyphenation, vertical CJK, text on a contour do not sit on Parley's sealed layout, so the port is Weave's own pipeline over the shaping/segmentation crates. Approach not yet confirmed by the owner.

**Direction calls made on the way**
- `describe` / `world(ctx)` / `compose(ctx)` as return-a-description-every-frame hooks are old assumptions; trees are state that changes over time.
- Bevy is the main loop; World = anything PBR or 3D in realtime; everything is a Bevy entity.
- Full CSS selectors for the component model; authoring should be XML-like, nested function calls are cumbersome in practice.
- Replay of recorded input is driven by script, not a library door.
- Syphon is not a worry (a proof-of-concept syphon sys crate exists locally) as long as the frame is a wgpu texture.
- No measurement library: needs are queries on the value that owns them.

**Mine, not confirmed by the owner:** fixed time step as the default (asked three times, unanswered; I said I would assume it).

**Still open:** the component model's authoring form, what the method is called (`draw` vs `frame`), decorator vs base class for editor visibility, how state survives live reload.

See [[critical-one-problem-at-a-time]].
