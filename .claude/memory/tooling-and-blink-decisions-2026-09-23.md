---
name: tooling-and-blink-decisions-2026-09-23
description: "DECIDED 2026-09-23 morning (all twelve, the studies' recommendations taken): Blink adoptions and their order, and the tooling/protocol design answering the command-surface audit's ten decisions — read before Stage 5 or any tooling work"
metadata:
  type: project
---

Owner's answers, 2026-09-23 ~06:50, after reading the five studies (`reports/2026-09-20-parity-architecture/blink-*.md`):

**Blink adoptions**
- Property table: **link B (the typed declare door) BEFORE the merge** — a generated (or hand-written)
  `detail::DeclaredFields` whose only writers set the declared bit, plus one named `defaults()` no-bit door;
  links A (TOML table + generator + drift check, committed outputs) and C (generated one-line verbs, Python
  rows, formal-definition blocks, PARITY rows) at the head of Stage 5.
- Grouped style: adopt at the head of Stage 5 — class-block subgroups and a counted copy-on-write `Box<T>`
  first (one sanitizer run), the shared inherited block after Stage 5 touches the cascade. Never group the
  per-frame ComputedStyle; no keyed rare-data vector on the description. Identity = the Instance.
- Invalidation sets: bench arm + oracle first (after Stage 5); the dirty-bit walk only if the numbers say so.
- Packed cascade priority: step A (one uint64) at Stage 5's head; role defaults STAY font/paragraph/ink, so no
  single cascade map (step B); `@layer`/`!important` reserved, not built.

**Tooling and protocol (the audit's ten)**
1. Definition: ONE FlatBuffers `.fbs` beside the libraries, `rpc_service` blocks as domains, `///` docs, an
   attribute for experimental; generator `sigil_protocol` (sibling of `sigil_schema_values`) writes per-domain
   Agent/Events interfaces, a typed C++ client, a COMMITTED Python client, one reference page per domain. A P0
   spike first proves the reflected schema keeps services, docs and attributes.
2. Transport: SigilIO `ws://` through `data::Connection` on loopback, port 0, address in `<state>/protocol-address`;
   one protocol for Sketchbook, Seer and the product receiver (Seer = every host's client); `InProcess` for tests.
   Agents live in the library owning the domain; hosts only mount ([[library-entrances-not-host-verbs]]).
3. Harness: a public `sigilsketch/testing/` header = InProcess + the typed client (InProcessBrowserTest shape,
   ordered hooks, a state directory); Python drives a headless host it launches through the generated client.
4. Words: one `--to` whose extension picks the sink (png, mp4, directory = plates, publish:NAME, rows); sink
   parameters as separate flags mapping 1:1 onto protocol parameters; `--device`, `--density`, `--state`,
   `--clock fixed|live` (replaces `--pin`), `--promotion off|auto|eager`.
5. Plate ledger: ctest-labelled suites over InProcess; `sigil.py plates` keeps manifest/--rebase/--stability;
   `--compare` → `sigil.py plates compare` over `compare()` values (audit steps 0–4).
6. Thumbnails: in-app + a `caches.warmThumbnails` command; the state root replaces the env vars.
7. mise: one forwarding `sigil` task; build-then-run tasks stay.
8. Seer: `--list-textures`/`--grab` go; a `publication` domain + Python `sigil.io`.
9. Wire tools: `spellcircle send` and the feeders become thin wrappers over Python `data.Connection`.
10. Order: audit steps 0–4 after the merge; P0–P1 beside Stage 5; then P2 → step 7 → step 8 → step 10; the
    Compose inspector (P5–P9) after Stage 5; step 9 after the Python IO/Data increments.

Scope rule still stands ([[next-passes-2026-09-20]]): only the declare door is pre-merge; everything else
after `main` is fast-forwarded. Related: [[blink-studies-2026-09-22]], [[no-proof-flags]].

**Harness depth, decided 2026-09-23 08:40**
- The C++ fixture is `sketch::testing::Harness` (`TEST_F(Harness, …)`): InProcess + the typed client, ordered
  hooks, a state directory per case; `open()`, `clock()`, `step()`, `still()`, `tree()`, `style()`, `paint()`,
  `compare()` as its verbs (names provisional). `sketch::Session` keeps naming the live session.
- Python has BOTH routes: InProcess bound into the `_sigil` extension (fast headless tests, `sigil render` with
  no subprocess) and `protocol.launch()` / `connect()` over the socket for window and inspector work.
- Style provenance (which rule won each property) is recorded ONLY while a client has `style.enable`d it; a
  frame with no client pays nothing (plates and benches unaffected).
- The Endpoint is ON by default in Sketchbook and Seer (loopback, zero dispatches with no client) and OFF in
  the product receiver unless `--inspect`.
- Plate tiers = ctest cases over the Harness with a baseline and a reset flag, label `plates`; window cases
  keep the `window` label (skipped unattended); kernel changes may add an oracle switch (old pass beside new).
- Still open, later: the clock-policy agent's home (SigilMotion vs SigilSketch), the domain and address-file
  names, whether `--to`'s sink parameters ride on the sink string or stay flags (decided: flags).

- 2026-09-23 09:00–09:15 (owner, corrected): SigilWeave is its own library and CANNOT depend on Sketchbook
  (sketch consumes weave, never the reverse). What carries over is the SPIRIT — a harness for the agent's sake AT
  THE LIBRARY LEVEL: a `weave::testing` header (lay a passage under a stated font context; read back lines,
  breaks, runs, glyph placements, fit spacing and hyphenation points as VALUES; render to a raster image through
  Skia; compare to a baseline), so `weave_demo`'s eight panels become `weave_test` plate cases labelled `plates`
  over that harness (the binary and target go) — NOT Sketchbook sketches. WeaveGallery STAYS as Weave's
  interactive home. The `paragraph` protocol domain, if built, is a THIN agent over the same library value,
  mounted by a host that lays paragraphs (Sketchbook through Compose); Weave itself knows nothing of the protocol.
  PRINCIPLE, general: every Sigil library gets a library-level testing header (values in, layouts/images out,
  baselines as ctest cases); the protocol domains are the host-level mirror of those values.

**Visibility, decided 2026-09-23 09:40 (the owner's worry: an integrated harness whose seams cannot be seen
when it breaks).** Acceptance conditions of the protocol's first links:
- P0: schema round-trip and generator drift checks (`.fbs` → reflected → JSON → struct; `generate.py --check`).
- P1: the endpoint and dispatcher self-checks (socket, `<state>/protocol-address`, `/protocol` served, non-loopback
  refused, `methodNotFound` names the method, `invalidParameters` names the parameter) and `host.describe()`
  (version, mounted domains, clock policy, state root, sessions) as the FIRST command; Seer's first pane; what a
  failing Harness case prints first, with the tree, the clock and its last still.
- Every later domain adds its own `InProcess` self-check (the agent answers its command list).
- All of them under ONE ctest label (name provisional: `protocol`), so a red high-level test is triaged by running
  the layer below.
- The SigilProtocol README is the chain's canon — definition → generator → agents → dispatcher → endpoint →
  clients → panels, what each seam promises and refuses — with a diagram, written in P0/P1 before any panel.
- Errors name their seam; the libraries never know the protocol (their values are unit-tested on their own).

**Derived artefacts, decided 2026-09-23 09:50:** the rule stands — nothing derived is hand-maintained; every
derived artefact has a drift check that fails the build. PARITY.md becomes GENERATED (from the bound surface and
the manifest) BEFORE the merge, replacing the hand ledger pass. The generation LOGIC lives in Python beside each
source (typing/generate.py, the property table's, the protocol's, PARITY's); CMake's `generate` target is only the
one door calling them in order; `sigil.py check` runs every --check; scripts/README.md carries the derivation map.
No new sigil.py verb.

**Sketchbook layout plan, decided 2026-09-23 10:00** (report `reports/…/sketchbook-layout-plan.md`):
- One target per tier — yes; the TIER NAMES canvas/set/live are confusing to the owner (asked; see below).
- scry/ → SigilScry (settling + the shared engine); the three web sketches' includes move in the same link.
- The Graphite pipeline store and warm-up → SigilSkia (mechanism) + SigilMaterial (program declaration).
- ONE test binary and one bench binary per library stands: plate tiers are `plates`-labelled cases in sketch_test
  (which links the sketches); bench arms in sketch_bench. No sketch_plates / sketch_frames.
- TIER NAMES (owner 10:05): `core`, `runtime/2d` (the 2D session: Compose and Draw over a canvas — was canvas/),
  `runtime/3d` (the 3D session: a world with a camera — was set/), `host` (was live/: compile, hot reload,
  resident sessions, Moment, thumbnails, the pane view, the state root, the agents), `testing`, `python`.
  Targets SigilSketchCore / SigilSketch2D / SigilSketch3D / SigilSketchHost / SigilSketchTesting /
  SigilSketchPython (provisional). The KIND WORDS a sketch declares (`canvas`, `set`, `--kind`, ctx.canvas,
  describe) are unchanged. Runtime-agnostic session work (Moment, Montage, pane view, thumbnails) lives in host.
- book/ SPLITS into a SketchbookWindow object library + a main-only executable (the window fixture links the window).
- Inspector.qml STAYS as Sketchbook's Details drawer; only its performance block becomes a shared Ifrit.Qt
  SessionReadout.qml (over the `paint` and `session` domains) that Seer also mounts.
- plate/Compare SPLITS: a SigilImage pixel difference returning rows + a testing/PlateCompare directory walk.
- Moment (the one step-then-photograph primitive replacing Sweep, Host::still, Thumbnails, Story): UNIFY the
  stepping regime NOW (owner's choice over the parameterised default) — the plates, thumbnails and montages that
  move are rebased in the same link with the cause in the commit; that link's proof is "every move explained",
  not byte-identical.
- NAMES kept (owner 10:15): Moment, Montage (was Story), Sinks, Recents, Process (was Startup), State,
  SessionReadout, WindowAgent, SigilSketchHostDevice.
ALL ELEVEN of the layout plan's decisions are answered. Execution: pure library moves that keep plates
byte-identical may go BEFORE the protocol exists (the plan's "movable now" list) but AFTER the merge, per the
bounded scope; everything else rides the protocol links P0–P10 in the plan's order.

**Order (owner 2026-09-23 13:10):** merge first; then the harness (audit steps 0–4, P0–P2, weave::testing) BEFORE all other post-merge work.
