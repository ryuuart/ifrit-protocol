---
name: derive-generalisation-2026-09-21
description: "Compose OPERATORS model — BUILT 2026-09-21 on branch sigil/compose-operators (worktree ~/REI/ifrit-operators); the decisions, what landed, how to resume, what waits in FINDINGS.md until the reshape effort finishes"
metadata: 
  node_type: memory
  type: project
  originSessionId: dd0aa381-ebf2-4742-945e-913e4906b15b
  modified: 2026-09-22T05:24:50.832Z
---

**State (2026-09-22):** the operator model is built on
`sigil/compose-operators` at `8e3bc5a0` and the user had it FAST-FORWARDED
onto `codex/python-ui-refinement` in the shared checkout (`~/REI/ifrit-protocol`
is now at 8e3bc5a0 with their ~100 uncommitted edits intact; the four
overlapping sketch files were three-way merged by hand — night_network's
rails became the map's operators inside their restructured legend version).
The remote `origin/codex/python-ui-refinement` needs the user's own push (a
tool push to a shared branch is refused). Continue ON codex/python-ui-refinement
from here. The `~/REI/ifrit-operators` worktree and the local
`sigil/compose-operators` branch were DELETED 2026-09-22 (the remote branch
`origin/sigil/compose-operators` still exists as a record; the shared
checkout's own build tree is the one to build in now). Worktree `~/REI/ifrit-operators`
(own build tree `apps/spell-circle-canvas/build`, Release, a user preset
pointing at the shared `vcpkg_installed`; Debug never built). The shared
checkout `~/REI/ifrit-protocol` is another hand's and stays untouched.
Verified: compose_test 1254/1254, Python suite 684 OK, `generate.py --check`
clean, `sigil.py docs --reference-only --strict` passes. Sketchbook does NOT
link at f7f3d2b2 because `hitman_verlet/Panels.cpp` and
`slitscan_2001/Stage.cpp` are the other hand's uncommitted work; plates were
rendered by applying their diff locally and reverting it (never committed).

**The model, as decided by the user:** elements state typed FACTS
(`Element::attribute`, `Attributes`, `point()`); OPERATORS applied on a node
with `.operators({…})` read them — arranging ones place/turn the direct
children during layout (`Arrangement`, `Arrangement::Child`), adding ones run
after layout and attach elements to a node or the scope (`Scope`,
`Scope::Node`); one word "operator", one list, list order = chain order and
paint order with `zIndex` override; scopes CLOSED (a nested node with
operators is one node from outside); an addition belongs to what it is
about; a node keeps one addition slice per scope. Kit: `layouts::Radial`
(lane/divisions/facing), `AlongPath` (facing), `Jitter`, `connect::Between`
/ `ByLane` / `Along` with `connect::Dressing`, `pin::ByLane` + `pin::Request`,
`outline::Around` / `Hull`, `stamp::ByLane`, `drawWith` (pen door). Retired:
`connector`, `rail`, `tether`, `band(around)`, `around`, `routesAt`.
Python binds the seam and Python-authored operators (equality by `__eq__`
when defined, else never). Proposal doc:
https://claude.ai/code/artifact/dbb4620c-37db-4f9c-a0c9-ff3d741fedf4

**Why:** the user found connector/rail/tether a constrained special case
and derivations "out of tree"; the vertex-attribute framing is theirs.

**How to apply / resume:** the reshape effort ([[next-passes-2026-09-20]])
builds ON this branch. FIVE follow-ups sit in
`apps/spell-circle-canvas/FINDINGS.md` and are to be cleared AFTER the reshape
finishes, not before: wire hit-testing + `hitTestable` on additions; delete
`Scope`'s implicit copy; the order report names keyless nodes; the `Scope`
header's stale "later operator reads an addition" claim; Python bindings for
`connect::Along`/pin/outline/stamp. Step 5 (routes handed outlines and
obstacles) also waits. Rebase onto the other hand's work when it lands so
Sketchbook links. Python suite: from `apps/python/sigil`,
`PYTHONPATH=../../spell-circle-canvas/build/python
~/.local/share/mise/installs/python/3.14.3/bin/python3 -m unittest discover
-s test -p 'test_*.py'`; declarations: from `apps/python`,
`PYTHONPATH=<tree>/build/python
~/REI/ifrit-protocol/apps/spell-circle-canvas/build/typing-tools/bin/python
sigil/typing/generate.py`. Traps met: a defaulted `operator==` on a model
deriving from an abstract operations base is deleted; `Scope` excludes the
node it is applied on, so an operator that must see that node goes on the
box around it. Related: [[library-entrances-not-host-verbs]],
[[kits-generalise-not-enumerate]], [[full-words-in-everything]],
[[five-hour-window-rule]].
