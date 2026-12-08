---
name: code-fast-verify-once
description: "STANDING RULE (user 2026-09-02, strong): code as if the library is nascent and will break often; NO per-change gates, ledgers, sanitizers, tidy or byte-identity checks — verification is ONE refinement pass right before a push or integration; if code is too integrated for that, split it"
metadata:
  type: feedback
---

User (2026-09-02, disappointed): "You had 13 hours but couldn't get
through all the sketches or changes ... I blame it entirely on the
sanitizer, tidying, formatting, 'ledgers' ... We don't run a whole CI
check per commit or change when we code. It should be expected there'd
be several breaking changes all at once as we are coding. We cannot
confirm byte perfection UNTIL we do a final pass right before we push
as a refinement pass, not as a confirmation per change ... this library
is nascent and will break often ... We will run them as a specific pass
right before pushing or integration. And if our code is too integrated
for that, it means we have to split things."

**Why:** the per-commit gate/full-tier/window-lane/sanitizer discipline
I wrote into every brief consumed the whole night; the typography
campaign was never reached.

**How to apply — for me and every agent brief:**
- Per change: edit, build the one target, look (a `--frame` or the
  window). Nothing else. Commit freely; commits may break things.
- Expect and tolerate breakage across a pass; fix forward, do not
  stop a pass to re-verify.
- ONE refinement pass right before a push or an integration point:
  check.py, tests, the plate tiers (rebase movers with cause), the
  window lane, and only then sanitizers if the pass touched memory
  ownership. That pass is where byte identity is confirmed.
- No per-scene sweeps, no ledgers mid-pass, no `gate.py` per commit.
- If a change cannot be made without the whole tree re-verifying, the
  code is too integrated: split the library/feature so the change is
  local. That is a design signal, not a reason for more checking.
- Supersedes the "VERIFICATION POLICY" paragraphs appended to the
  briefs under scratchpad/ and the gate-per-commit wording in
  [[sketch-review-campaign]].
Related: [[visual-work-is-the-users]], [[morning-review-2026-09-02]].

Baked into CLAUDE.md as the 'How to work' subsection of Build and test (2026-09-02, user's request); the gate paragraph there now says the gate is for the refinement pass before a push.

2026-09-02 (user): "I should confirm a refinement pass myself. I don't
think there's a clear line for you when pushes happen. I'll make the
call. You just ensure everything compiles and builds." → I NEVER push
and NEVER run the refinement pass on my own; my obligation is that the
whole tree configures and builds at the end of each agent's work.

SKETCHES LAST (user 2026-09-02): "I expect breaking changes so updating
SigilSketch should be last. Don't try to compile that while we are
updating the library. We'll run a final pass to update the sketches
once we've implemented all our new features." → library passes never
build SigilSketches/Sketchbook nor patch sketches; 'whole tree builds'
= libraries + their tests; one final sketch pass at the end. Baked into
CLAUDE.md's How to work.

CLAUDE.md consolidated 2026-09-02 (376 → 198 lines): map + conventions + How to work (six rules) + build essentials; the checks/ledgers detail moved to apps/spell-circle-canvas/scripts/README.md (canon for the scripts). User: 'it's not supposed to be too big' — keep it that way.

**Addendum 2026-09-14 (user: "It doesn't build all the way"):** the one
refinement pass before a push must build EVERY target (`cmake --build build
--config Release` with no --target), not only the test binaries a pass
touched. Two breaks hid for a day that way: `add_compile_options(-ffp-
contract=off)` reached the Mac app's Swift target (scope such flags with
`$<$<COMPILE_LANGUAGE:C,CXX,OBJC,OBJCXX>:…>`), and a signature change to
`Kind::open` missed a bench's kind. Fixed in 4b884d50.
