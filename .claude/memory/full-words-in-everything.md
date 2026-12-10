---
name: full-words-in-everything
description: STANDING RULE 2026-09-14 — no shortened identifiers anywhere I write (samples, design docs, proposals), no one-letter lambda parameters; a proposed type name must say what the thing is ("Live" rejected as vague)
metadata:
  type: feedback
---

The user, on the artist-layer proposal: "Live is very vague. Stop using shortened contractions."

**Why:** CLAUDE.md already forbids invented abbreviations in the tree ("names say what they act on"); the user applies the same rule to everything I write, including design samples in an artifact. A name like `Live` (an adjective) or a parameter like `m`, `s`, `a`, `f`, `sim`, `args`, `buf` hides what is acted on.

**How to apply:** In samples and proposals write `message`, `state`, `arrival`, `handler`, `simulation`, `arguments`, `bytes`, `builder`, `circle`, `radius`. Keep only the tree's own established spellings (`ctx` for a `SketchContext&` is the repo's convention in every sketch). Propose type names that name the thing (`Connection` provisional over `Exchange`/`Messages`/`Feed` for the artist floor), and offer a slate, since naming is the user's call ([[animation-grammar-priority]], [[unified-vocabulary]]). See [[library-entrances-not-host-verbs]].
