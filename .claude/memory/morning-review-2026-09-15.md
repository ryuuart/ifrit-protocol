---
name: morning-review-2026-09-15
description: Round 5 of the network work, 2026-09-15 — everything landed and pushed, refinement pass green, and the ONE decision waiting: fix the inert base-class catches in the yoga/skia ports
metadata:
  type: project
---

The user left mid-round ("we're about to work, we'll come back to this later") with everything clean. State on leaving:

- **main pushed to origin** through 6c41c2ac (round 5: 11 commits after 02fe0d8c). Refinement pass 4: whole build clean, ctest 3906/3906 (one skipped by design), plates 213/213 byte-neutral, clang-format and ruff clean.
- **Landed this round**: Seer `--peer`/`--say` (be4434f4); io_bench arms per door (2b4327c1) + WebRTC arm (3e4301f2) + stale row dropped (a4b7b608); product onto the feed, both frontends, SpellCircleNet + SCKNetworkRuntime deleted, `starting` removed (42eb14a5, style 73a9a5b4); Syphon in: `sketch::Subscription`/`subscribe()` + Receiver on it (4bda1b12), `sketch::Guest` + `guest_picture` (bc999e49), docs (174c84a1); libdatachannel from the registry (port 0.24.3#1, `guarded-threads.patch`, registry 3b10a41 + README 021da46, baseline bumped) + WebRTC guards catch-all + in-process case (3530080b, reshaped in 34595c5e); io README (6c41c2ac).
- **Guide artifact** "Writing a Sketch" at Version 32: every catalog wire marked built, pictures-in included.
- **FINDINGS.md** holds two entries: live_settling (plate moves under a loaded sweep) and the INERT BASE-CLASS CATCHES (see [[inert-base-class-catches]]).

**THE DECISION WAITING (prompt when the user returns):** fix the inert `catch (const std::exception&)` at the root — yoga port compiled with RTTI (its build passes -fno-rtti; 10 objects emit hidden typeinfo) and skia's `raw.SkRawCodec.o` likewise (or the raw feature dropped), both in sigil-vcpkg-registry with the baseline bumped; a Skia rebuild is long. Until then every base-class catch of a standard exception in the tree is inert; new code should catch(...) or the exact type.

**Also to mention:** three lanes' commits carry `Co-Authored-By: Claude Opus 5 (1M context)` (4bda1b12, bc999e49, 174c84a1, 3e4301f2) rather than the Fable line — left as is, history unrewritten; the user may want one convention. The registry README's port table now lists syphon (was missing).

**Next candidates (not started):** NDI in beside Syphon; `webrtc://…?signal=ws://:0/…` reporting its signalling address so a sketch can show an ephemeral port; the material-slot form of a Guest (`Leaf` over an image on a recorder); Seer `--peer` on the product.


## Round 6 (2026-09-15 afternoon/evening) — DONE, refinement green, PUSHED through 3d39f9fa
- Yoga 3.2.1#1 and Skia 151#4 (RTTI throughout) from the registry; two tree -fno-rtti flags dropped; three guard cases; finding closed (see [[inert-base-class-catches]]).
- WebRTC door reports its signalling address; `?signal=ws://:0/…` works; suite picks no port (843b7357).
- Guest as a material slot: `Guest::texture()` → `material::Texture`, guest_body sketch; picture reaches the world by CPU readback (Diligent has no Metal) (b62579c9, 63372b02, 9f3eae76).
- Settle judged on engine passes (6577a5f1); live_settling REDIAGNOSED as a KnuthPlass clock-floor race — finding rewritten, decision pending.
- User-reported contour_poses collapse → compose fix: a covering node given a size stands in the flow (e70b6ac0); contour_poses + frame_grid plates rebased locally.
- Disk: vcpkg buildtrees/packages deleted when root hit 99%.
- DECISIONS PENDING: (1) KnuthPlass floor — count of break candidates (renames Element::live's / KnuthPlassOptions' parameter) vs joining the deterministic promotion pin; (2) split "peer up" from "paired" in the WebRTC peer cases (finding e2d942c8) — small, no decision needed beyond go; (3) NDI needs the SDK downloaded by the user.

**Review artifact** (the user asked for a written review): https://claude.ai/code/artifact/bd77e20d-bf74-4eea-84ee-bb38e97d5aeb ("Every Wire Stands", Version 1; republish after the candidates-floor and peer-split lanes land). Decisions taken 2026-09-15 evening: floor counted in break candidates named `candidates`; peer-up split; NDI waits on the SDK.

**LATE EVENING:** e93fa19b candidates floor (Element::live(on, candidates), KnuthPlassOptions::candidates; live_settling stable); a3? test rename (floor names); 7de9c8dc peer-up split + calling door re-offers (kept); FINDINGS.md DELETED (empty). Final ctest running (chain8); then push, republish review (Version 2) + guide (Version 34).

**CLOSED 2026-09-15 ~21:00:** final ctest 3914/3914; pushed through the findings-file deletion; review artifact Version 2 (complete), guide Version 34. FINDINGS.md deleted (empty). Open for the user: NDI SDK download; the WebRTC re-offer hunk in 7de9c8dc to keep or drop. Nothing running.

**NDI DROPPED (user, 2026-09-15 evening): overhead not wanted for now; do not propose it again unless asked.** Remaining decision from the round: keep/drop the WebRTC re-offer hunk (7de9c8dc). Provisional names never asked: dispatch, latest(), receive(), send(), channel().

**LATE 2026-09-15, IN FLIGHT:** user found shared_sky's door only checked at Sketchbook start. Diagnosed: (1) Hub::feed hands back the one feed per URI and Feed::opened takes one end ever, so a failed open stays failed for the process; (2) the shm door maps once and never re-resolves the name (sender unlinks+recreates on restart → stale mapping). Lane running: door re-resolves by name (device+inode check ~1/s), absence is not a failure; hub reopens a failed feed on the next ask; three cases; sketch/sender comments drop 'writer stands first'. After it lands: io_test whole, plates shared_sky byte-identical, push.

**2026-09-16 00:30 — DOOR FIX LANDED ON MAIN 9cf01cac (cherry-picked from 72c472e1, which sits on another hand's branch codex/python-sketch-experiment — the shared checkout is on that branch with uncommitted Python-sketch edits; never switch it; use a scratch worktree on main for main-side commits).** shm door holds the name, re-resolves ~1/s, identity by message (macOS fstat gives dev=0 ino=0 for shm — workaround marker); hub reopens a failed feed on the next ask; 4 new cases, io_test 168/168, plate byte-identical, live check green. Pushed.
