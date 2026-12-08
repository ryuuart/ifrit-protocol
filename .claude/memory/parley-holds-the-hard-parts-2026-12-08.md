---
name: parley-holds-the-hard-parts-2026-12-08
description: "DIRECTION 2026-12-08 for sigil-text — the owner's model: Parley (our fork) handles the complicated parts of setting text, sigil-text only describes text and pulls results out for drawing. Line-breaking logic now written in sigil-text is to move into the fork"
metadata:
  type: project
---

During the review of branch `sigil/text-port` on 2026-12-08 the owner asked "shouldn't we centralize everything at parley?" and, after I laid out the split and its cost, said: "My assumption was parley handles the complicated stuff, ours just pulls results from parley out to use for drawing and describing. That makes sense to me as a consumer."

**My reading (not their words):** this is a yes to moving the line-breaking features into our Parley fork, knowing the fork grows past its one commit and is carried across every Parley release by hand, since it is never offered upstream ([[forks-stay-ours]]). They did not say "I accept the fork cost" in those words.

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

See [[text-port-2026-12-08]], [[critical-one-problem-at-a-time]].
