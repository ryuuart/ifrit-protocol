---
name: blitz-stays-boxed
description: DECIDED 2026-12-08 — Blitz sits behind a boundary of our own and is built apart, with no impact on the rest of the build, the way Ultralight was held; the owner chose this knowing the cost. Holds the Cargo tests, what crosses the boundary, and the accepted limitations. Not built yet
metadata:
  type: feedback
---

The owner said on 2026-12-08, after I reported that the pinned Blitz keeps `sigil-text` from moving to Parley 0.14.0: "I'm not a fan of blitz, something alternative to draw web surfaces and and boxed to just that influencing the rest of our dependency chain".

**My reading (mine, not confirmed):** Blitz is one way among others to draw a web page onto a surface, its place is that one job, and they dislike it deciding anything for the other crates. Whether they also want Blitz itself replaced is not settled; I asked.

**Why:** a dependency that serves one primitive was fixing the Parley release for the text primitive.

**How to apply:** do not let a choice in `sigil-text`, or any other crate, be decided by what Blitz needs; when the two conflict, the page side gives way. Do not propose moving the workspace to whatever Blitz is on as the fix.

**Facts found the same day (Cargo resolution only, nothing built, scratch project deleted):**
- The tie is ours. `[patch.crates-io]` in `sigil/Cargo.toml` swaps Parley and fontique for every crate, Blitz included. Its one reason is `sigil/crates/sigil-page/src/page.rs:77`, `font_ctx: Some(fonts.context())`, which hands Blitz the `parley::FontContext` of `sigil_text::Fonts` so both share one font collection. Blitz calls nothing the fork adds. Only `sigil-page` uses Blitz, and only `sigil-python` depends on `sigil-page`.
- Blitz on its own registry Parley 0.13.0 beside our fork of 0.13.0 by git: Cargo accepts. `parley`, `parley_engine`, `parley_data`, `fontique` come twice; harfrust, skrifa, read-fonts and the ICU segmenter once.
- Blitz on its own 0.13 beside Parley 0.14.0: Cargo refuses, and it still refuses when Blitz is an optional dependency that is switched off. Parley 0.13 asks for `icu_segmenter ~2.3.0`, Parley 0.14 for `~2.4.0`, and one build holds one 2.x.
- So anything in the workspace that carries Parley inside fixes Parley's release for the whole workspace. Dropping the patch frees what is in the fork, not the release. Only a page crate outside the workspace, with its own lockfile and its own compiled module, cannot hold text back; fonts would cross as bytes and names, the page would come back as pixels or an encoded picture, not as a `Picture` value.
- `blitz_dom` re-exports its own `FontContext`, and takes fonts only through `DocumentConfig::font_ctx` or its own `@font-face` loading.

**DECIDED 2026-12-08:** asked whether Blitz is kept but moved out of the workspace or replaced, the owner said: "Yeah it should be pulled in externally. There should be no cost webGPU side right". So the page crate leaves the workspace and is brought in as its own built module. Replacing Blitz was not asked for. Nothing is built yet; do not start until the owner says so.

**What I answered about the GPU, from the code:**
- No cost on the GPU side, provided the page hands back its drawing and not pixels. I had said "pixels" the turn before; that was wrong and would have cost a second device or an upload per frame.
- `sigil-page` holds no GPU code today: its dependency tree has no `wgpu` and no `vello_gpu`, only `anyrender` (a trait) and `sigil-picture` with the CPU executor. Blitz paints through `anyrender`'s scene trait into `recorder.rs`, which writes a `sigil_picture::Picture` (a list of `Op`: fill, stroke, glyphs, blurred rectangle, image, layers). "Nothing is rasterised here." Our rasteriser turns the picture into a texture on our one device.
- The cost is on the CPU at the boundary: two separately built modules cannot pass a Rust value, so a picture must be written as bytes and read back, both ways (`Page::set_canvas` takes one of our pictures into a page). A `Picture` has no byte form today, only `transcript()`, a text for tests. Fonts and images should cross once by identity, not every frame.
- Accepted with the decision, as I listed them: Python loads a second module; a picture needs a byte form; a changed page costs one write and one read of its drawing per frame; text inside a page may be set by an older Parley than our own text.

**The owner then weighed the cost, same day:** "Hmmm there's costs associated moving out. It isn't like how we built a dylib with ultralight had it integrate outright with our staxk". The decision to pull it in externally was made before the cost was plain, so treat HOW FAR to box it as open again until they answer; I asked whether the hand-written boundary is worth it or Blitz stays in the build and only comes off our fork.

**What I found and told them:**
- Why Ultralight was cheap to hold apart (read from `apps/spell-circle-canvas/src/common/scry/README.md`): it ships as an SDK made to be embedded. Its vendor wrote a stable boundary (the `Platform` handlers and the GPU driver), and we only filled in our side: our driver ran its command lists on our own device and a frame was a texture on that device, wrapped without a copy.
- Blitz has a boundary of the same shape, but as a Rust trait: `anyrender`'s `PaintScene`, 9 required calls (`reset`, `push_layer`, `push_clip_layer`, `push_mask_layer`, `pop_layer`, `stroke`, `fill`, `draw_glyphs`, `draw_box_shadow`), which `sigil-page/src/recorder.rs` implements. Rust keeps no stable interface between separately built modules, so outside the build those 9 calls, and the 27 public calls of `Page` going the other way, must be restated as C functions over plain data, by us.
- CORRECTION to what I said one turn earlier: a picture needs NO byte form if the boundary is those calls. Blitz calls in, the `Picture` is built on our side, and a canvas inside a page never crosses (the page asks us to draw canvas N here).
- What an external module still costs: about 36 C-shaped functions with paths, brushes, gradients and glyph runs flattened at each call; unsafe code on both sides, kept in step with Blitz's painter trait; two builds and two dependency locks, a second binary in the wheel; fonts registered twice from the same bytes.
- The cheap alternative: stay in one build, let Blitz compile against the registry's Parley instead of our fork, hand it fonts as bytes. Cargo accepts that when both are the same release. It frees the fork's contents but Blitz still fixes the Parley release; pinned to its main branch it followed 0.14.0 within six days, pinned to published releases it has not yet. The font seam is the same work an external module would need first, so it is a step toward going external, not away from it. That is what I recommended, with the external module kept for the day the release tie blocks us.

**FINAL WORD THAT DAY, after the costs and the cheap alternative were laid out:** "I guess I only want blitz behind a boundary but without any impact kind of like ultralight". Take it as decided: Blitz is built apart, as its own module with its own dependency lock, behind a boundary we write; nothing of Blitz stays in our build. The cheap alternative (Blitz in the build, off our fork) was offered and not taken; do not bring it back.

**What "no impact" comes to, as I put it to them:**
- Our build holds no Blitz, Stylo, Taffy or html5ever. Measured: the Python extension's tree is 474 crates and about 109 are there for the page crate alone.
- No crate of ours has its Parley, or anything else, fixed by Blitz.
- A small crate of ours keeps our half of the boundary: it loads the module, offers `Page`, and turns the painter calls into a `Picture`. With the module absent, pages are unavailable and everything else builds and runs, as the Ultralight targets switched themselves off without the SDK. (I stated this as what "like Ultralight" implies; they did not object or confirm.)
- Unlike Ultralight, nobody ships the module to us: we write both halves of the boundary (the 9 painter calls in, the 27 `Page` calls out, plus `check_declaration`) and build the module ourselves.

**Accepted limitations, as listed to the owner:** we write and keep the boundary, with unsafe code on both sides; two builds, and a second binary in the Python package; text inside a page is set by Blitz's own Parley, which may be older than ours and has none of our fork; fonts are registered twice from the same bytes.

**Still theirs to decide:** where the module's project lives and what it and the boundary are called (names are the owner's); the order of work, which I asked.

**GO GIVEN 2026-12-08:** asked the order, the owner said "Yes let's handle blitz than move our fork", and then "Use opus subagents when implementing". So: Blitz behind its boundary first, then the fork to Parley 0.14.0, then the line chooser. Implementation is done by subagents on Opus; I design, brief, check and report.

**Names the owner chose (asked, 2026-12-08):** the module's project is `sigil/engines/blitz`, crate `sigil-page-blitz`, library `libsigil_page_blitz`; the crate both halves compile is `sigil-page-interface` (they picked "interface" over my "boundary"); the call on `sigil_text::Fonts` that replaces `context()` is `Fonts::sources()`. Names I chose under those and must show them when walking the result through: the exported symbol `sigil_page_engine`, the environment variable `SIGIL_PAGE_ENGINE`, the table `Engine`, the callbacks `Sink` and `Reply`, the type `FontSources`; and, added while briefing the two halves, `sigil_page::available()`, `sigil_page::set_engine_directory()`, the test switch `SIGIL_NO_PAGE_ENGINE` (after `SIGIL_NO_GPU`), Python `sigil.has_page_engine()` (beside `has_device()`) and the fixture `needs_page_engine`; the interface crate's own `ENTRY`, `ENTRY_SYMBOL`, `VERSION` and its constant modules (`verb`, `fill_rule`, `extend`, `mix`, `compose`, `color_space` and the rest). Two rules I added to the interface after reviewing it: a font file we registered comes back under our number (top bit clear) and one the engine found itself has the top bit set; a page whose function panicked fails every later call with the first reason.

**The design handed to the subagents:**
- `sigil-page-interface` (workspace member, no dependencies, no unsafe): plain `#[repr(C)]` values and two tables of function pointers. The engine exports ONE symbol that returns its table, so a mismatch between the halves is a compile error on one of them; a version number in the table catches a stale library.
- The engine (`sigil/engines/blitz`, own `[workspace]`, own lock, `cdylib`): Blitz, Stylo, the `anyrender` recorder, the canvas widget and `check_declaration`. It reduces Blitz's paint calls to a small neutral set (fill, stroke, glyphs, blurred rectangle, push layer, pop layer, canvas, report) and calls our sink with them. It is NOT shaped as our `Picture` operation list by name, because `sigil/README.md` lists that list as due to be replaced by `anyrender::Scene`.
- Our half (`sigil-page`, same public `Page`): loads the library (environment variable, then beside the Python package, then the engine's build directory known at compile time), builds the `Picture` from the sink calls, keeps canvas pictures and the image cache, mirrors fonts into the engine as bytes. `Page::new` and `from_html` become fallible; with no engine pages are unavailable and the rest works. It is the one workspace crate allowed `unsafe`.
- A panic in the engine is caught there and comes back as an error, as a Blitz panic is a Python exception today.
- Workspace manifest loses Blitz, Stylo, `anyrender` and the `[patch.crates-io]` block; `sigil-text` names the Parley fork directly by git.
- Stages: 0 the interface crate, reviewed by me; then the engine and our half in parallel; then I build both and run the Rust and Python tests.

**Found in `sigil/README.md` while preparing, told to the owner:** `unsafe` is denied across the workspace (lint `unsafe_code = "deny"`); "no drawing format of our own and no recorder of our own" is the stated direction; "How one set of fonts serves both Bevy's text and Blitz, which depend on different releases of Parley" was an open decision that bytes across the boundary settles. `crates/sigil-page/README.md` ends "fixed in a fork of Blitz and offered upstream", which contradicts [[forks-stay-ours]] and is to be corrected.
