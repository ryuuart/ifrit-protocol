---
name: library-entrances-not-host-verbs
description: STANDING RULE 2026-09-14 — high-level (artist) abstractions live in SigilIO/SigilData as their own entrances, never as verbs on SketchContext; Sketchbook is one program that links them
metadata:
  type: feedback
---

The user rejected `ctx.live()/ctx.on()/ctx.send()/ctx.describe()` on the sketch context: "Sketchbook is an independent program, but the SigilData and SigilIO entrances should work independent of those cases. We should have higher levels of abstractions while still being able to support something more technical if required."

**Why:** The product (SpellCircle), a test and a plain `main()` must reach the easy layer without a sketch host; a verb on the context makes the easy path a Sketchbook-only path. Layers are a library concern: the artist floor (`data::Live`), the author floor (`data::Model<State>`), the technical floor (`io::Feed`), each made of the one below and hiding nothing.

**How to apply:** When designing any authoring-facing convenience, put it in the library that owns the concern (bytes move → SigilIO, bytes mean → SigilData) as a front door with the technical layer reachable underneath; the host's part is at most a pump/poll and a mount. Sketch samples spell the hub explicitly (`ctx.assets.hub()`); an ambient "current hub" is a proposal the user has not blessed. See [[schema-per-sketch-2026-09-14]], [[upgrade-ancestors]], [[kits-generalise-not-enumerate]].
