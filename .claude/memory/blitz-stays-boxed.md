---
name: blitz-stays-boxed
description: OWNER PREFERENCE 2026-12-08 — Blitz is only a way to draw web surfaces and must be boxed to that; it must not steer the rest of the dependency chain. DECIDED the same day: the page crate is pulled in externally, outside the workspace. Holds the Cargo tests and what crosses the boundary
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
