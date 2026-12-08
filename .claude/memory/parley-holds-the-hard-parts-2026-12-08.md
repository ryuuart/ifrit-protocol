---
name: parley-holds-the-hard-parts-2026-12-08
description: "DIRECTION 2026-12-08 for sigil-text — the owner's model: Parley (our fork) handles the complicated parts of setting text, sigil-text only describes text and pulls results out for drawing. Line-breaking logic now written in sigil-text is to move into the fork"
metadata:
  type: project
---

During the review of branch `sigil/text-port` on 2026-12-08 the owner asked "shouldn't we centralize everything at parley?" and, after I laid out the split and its cost, said: "My assumption was parley handles the complicated stuff, ours just pulls results from parley out to use for drawing and describing. That makes sense to me as a consumer."

**CONFIRMED the same day:** "Yeah we should grow the fork since it's more established." The fork grows past its one commit and is carried across every Parley release by hand, since it is never offered upstream ([[forks-stay-ours]]). Every change to it is walked through with the owner ([[walk-through-fork-changes]]).

**The dividing rule I proposed and they did not object to:** what fits on a line and how it ends is Parley's; where a line may go is described by us and handed to Parley; reading the result is ours.
- To the fork: a hyphen at a line's end, the ellipsis and the line limit, `balance` and `pretty`, columns that read downward (shaping is already there; standing the layout on end is not), and the loop that walks a flow's bands.
- Stays in `sigil-text`: the description (`Paragraph`, and the geometry of a flow: `Block`, `Exclusions`, `Frames`), reading the result out (glyph, letter and word numbers), outlines, placed glyphs, text along a path, recording into a picture.

**Why:** as it stands about four tenths of `sigil-text` (`fill.rs`, `hyphen.rs`, `wrap.rs`, `clamp.rs`, `vertical.rs`) does the complicated part itself, by steering Parley's breaker from outside along three separate paths (`Paragraph::set`), which is why `balance`/`pretty` are ignored in a flow and `writing_mode` is ignored in a flow, both silently (confirmed by a run).

**Facts read from the pinned fork's source (Parley 0.13.0 plus our one commit):**
- Parley has no hyphen at a break, no ellipsis or line clamp, no balance or pretty.
- Its breaker (`BreakLines`, `BreakerState`, `YieldData`) hands control back after every line so the caller sets where the next line goes; it also yields `MaxHeightExceeded` when a line outgrows `set_line_max_height`, which our filler does not use (it guesses a band's height and retries).
- `parley_engine` has explicit `Analyzer` → `Analysis` and `Shaper` → `ShapedText` stages, and a `parley::Layout` can be broken into lines any number of times without being shaped again. Nothing in Parley keeps shaped text between layouts.

**How to apply:** a text feature that decides anything about a line starts in the fork (`~/REI/parley`, branch `sigil/vertical`, remote `fork`), never in `sigil-text`. Proposed order, not yet confirmed: hyphen, ellipsis, then balance and pretty; study Parley's line, alignment and cursor code before promising vertical columns. Do not start the move until the owner says so: they are still working through what the library does ("I've been directing you to write code but now I want to understand what we're doing").

**Still open:** who holds shaped text between frames (the author as a value, or `layout()` remembering it; I recommended the latter with the split explicit in Rust), unanswered.

**Measured, development build, proportions only:** the `text_columns.py` body (1,376 characters into three columns round a ring) fills its flow once plain, 5 times hyphenated, 4 times with an ellipsis (each a fresh shaping), 20 times with both; shaping is roughly four fifths of a plain call. Most of that waste is my implementation, not a law of being outside Parley.

**Can Parley do what SigilWeave's caching did? Explored 2026-12-08 after the owner said "Woah that's a significant concern. The caching and pretext inspired design drove sigil weave." Their decision on the one loss is still owed.**
- SigilWeave kept three things: every word shaped alone and kept by content (typeface, size, spacing, script, direction, features, language and the word's text), so a changed word is the only one shaped again; break decisions kept per measure; shaping only as far as the layout has reached (`ensureShapedTo`).
- Shape once and break many times is Parley's own: a built `Layout` re-breaks at any width or into any bands without shaping. `sigil-text` throws this away today, because `layout()` shapes on every call. That is my implementation, not Parley.
- Parley keeps no shaped text between builds (its three small caches hold font data, font instances and shape plans). A changed paragraph is shaped again whole.
- Measured in a scratch copy of the fork, release build, this container, 16 px, the `text_columns.py` body without soft hyphens (1,153 characters, 219 words, 37 lines) in Inter: build 221 microseconds, of which analysis 37 and the shaper proper (harfrust) about 107; breaking again 11. So a build is about twenty breaks, and about 0.2 microseconds a character. Roboto: build 150, harfrust 40. A 13 character label builds in under 4. Ten bodies (11,539 characters) build in 2.3 milliseconds.
- So a word cache added inside the fork's shaper could save at most the harfrust share, a half with Inter and a quarter with Roboto, never SigilWeave's "one word in twenty" economy, because Parley analyses, chooses fonts and assembles the paragraph whole whatever the shaper is handed. It would also change results (nothing kerns or joins across a space) and cut across where upstream is heading (flags for where shaped text is safe to cut, for bounded shaping again).
- What I recommended: accept shaping a changed paragraph whole; keep built layouts between frames by content, one `Layout` per paragraph (the text between line breaks) so only the paragraph that changed pays and a paragraph the flow never reaches is never shaped; give the fork's new breaker a table of pieces (width, trailing space, hyphen) made once per built layout, which is SigilWeave's word list again and what `wrap.rs` now gets by breaking at width nothing.
- The scratch copy with its timing test is not kept; it is rebuilt by copying the fork's checkout and adding a test under `parley/src/tests/`.

See [[text-port-2026-12-08]], [[critical-one-problem-at-a-time]].
