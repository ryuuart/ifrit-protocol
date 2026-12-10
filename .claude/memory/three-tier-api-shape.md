---
name: three-tier-api-shape
description: "STANDING DESIGN RULE 2026-09-24 (owner): every Sigil library's public surface is shaped in three tiers — tier 1 one-line common cases with defaults (fits on one screen), tier 2 one options struct per verb for customisation, tier 3 control behind advanced headers; the hub-style object is still always spelled at the call site"
metadata:
  type: feedback
---

Owner, on the first SigilIO reshape samples (2026-09-24): "SigilIO is really confusing to read
even though I can pick it apart after a while. It just doesn't feel as ergonomic as I hoped. I get
that we need some control, but what about some defaults for common cases and configuration for
customization?" Shown a three-tier shape: "Yes, this looks way better. I want you to update the
samples with this in mind. This goes for the other library passes."

**Why:** the first samples put the front door and the plumbing in one header — a reader wanting
"listen to OSC and read the latest number" met FeedPolicy, Lease, Inlet, Transport,
registerTransports, Probable, Decoder, retain/preload, NetworkOptions and advance before latest().
Every mechanism had a reason; only two or three were ever the caller's business.

**How to apply (every library, every reshape pass, every new entrance):**
- **Tier 1** — the common cases, one call each, every other parameter defaulted; the whole tier
  fits on one screen (< ~25 signatures); measured from what consumers actually call
  (`auto sky = hub.listen("osc://:9000"); sky.latest(); hub.read(uri); hub.replay(uri, take);`).
- **Tier 2** — one optional options struct as the LAST argument of each tier-1 verb, designated
  initialisers, defaults, a brief per field; library-wide setup is one struct passed once. An
  option no consumer would set does not exist.
- **Tier 3** — control (transport authors, hosts, executors, tests) behind `sigil<lib>/advanced/`
  or its feature header, never on the README's first page; nothing is deleted for being tier 3.
- Still inside every tier: the hub (or such object) is spelled at the call site, never a hidden
  process default ([[network-naming-decisions-2026-09-14]]); full words; intent verbs; one
  vocabulary across libraries ([[unified-vocabulary]]).
The brief is `reports/2026-09-24-api-reshape/BRIEF-tiers.md`. Sits with
[[api-reshape-exploration-2026-09-24]], [[library-entrances-not-host-verbs]],
[[kits-generalise-not-enumerate]].

**Reaffirmed (owner, 2026-09-25 ~03:45), after seeing it applied across IO, Data, Material, Motion,
Media, Measure and Geometry:** "The tiering system is especially good for our use cases honestly."
Treat it as the default shape for every future library surface and for every README's first page,
not only for this reshape: tier 1 measured from real call sites and kept to one screen, tier 2 one
options struct per verb, tier 3 behind `advanced/`.
