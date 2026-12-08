---
name: build-cleanup-request
description: "User request 2026-09-01: clean up the build — move administrative work out of CMake into Python, fix vcpkg workarounds, group all tests under one folder and all benchmarks under one folder; audit first (scratchpad/build-audit.md)"
metadata:
  type: project
---

Three lines, the user's words (2026-09-01): "Not rely on CMake scripts
to do administrative work when it's more readable and ergonomic in
python. Fixing vcpkg workarounds. Grouping all the tests under a folder
and the same for benchmarks."

Tension to surface before executing line 3: every library README states
"each feature is its own archive with its own tests and benchmarks"
(test/ and bench/ beside the code); coverage.py, sanitize.py,
bench_ledger.py and the docs target all assume that layout. The audit
lays out both shapes; the user decides.

**How to apply:** the audit precedes any edit; execute item by item as
the user accepts them. Related: [[per-target-benchmarks]],
[[library-granularity-campaign]].

LANDED 2026-09-01: 10d69b42 sketch flags → scripts/extract_sketch_flags.py;
b1c704f6 assets → scripts/fetch_assets.py (mise run assets needs no
tree); f4bbd8ad docs → scripts/build_docs.py (sigil_add_docs kept;
docs tree diff 0/6343); 0f3b51d3 coverage regex /tests?/; be9a723c
fixture rule stated where fixtures sit; 49896fa6 `# workaround:`
markers (14/15; W-15 unmarkable: vcpkg.json + force-load list) +
CLAUDE.md sentence. Net −505 CMake lines. PENDING: port switch-over
(brief scratchpad/build-cleanup/BRIEF-port-switchover.md; needs the
tree free), gate task LANDED 2813b96 (scripts/gate.py, `mise run gate`: check / scoped tests via ninja -t inputs / quick plates / world tier when 3D sources change / --tidy; one GATE: verdict; scoped ≈20 s, full ≈75 s), sigil_add_test/bench helper +
benches-folder trial (approved, not started), skia ASan pin hardening,
diligent port on vcpkg volk.

deee449d Skia ASan layout pin hardened: static_assert
sizeof(skia_private::TArray<int>)==16 (24 when the pin misses), the
port version recorded and `"version>=": "151#2"` on skia in vcpkg.json
(+ $comment; CLAUDE.md clause: bumping the registry baseline also
raises this constraint). DISK: root volume had 23 GB free; sanitizer
lanes need ~13 GB each. Regenerable: ~/.local/share/vcpkg/buildtrees
(12 GB) + packages (4.6 GB) — deleted 2026-09-02; keep ~/.cache/vcpkg
(11 GB binary cache) and downloads. Scratch install roots under the
scratchpad also deleted.
SANITIZE PASS [address+undefined] on compose_core_test with the hardened pin (2026-09-02); build-asan/ removed after; 36 GB free.
