---
name: inverted-pyramid-explanations
description: Docs for this user must be concept-first and example-driven (react.dev style); dense detail demoted to fine print; keep prose lean
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 2995e03c-070f-4bfc-af67-7ccd91584a4a
  modified: 2026-08-07T21:58:58.606Z
---

When writing explanations, reference docs, or artifacts for this user, lead with a concepts-by-example section in the style of react.dev's Learn pages: introduce each concept in one or two plain sentences with NO implementation detail, show a small real code example, then a 3–5 line breakdown of what the example shows. Exhaustive class-by-class reference material comes after, as a separate clearly-labelled section, with dense technical contracts (equality/pruning rules, lifetimes, copy semantics, ABI, edge cases) demoted into collapsible "fine print" blocks.

**Why:** Two rounds of feedback on the API atlas (2026-08-07). First: "vocabulary is really hard to read... use an inverted triangle." Second, after layering cards general-first: "still can't read it because it's too verbose. Start from general concepts. Think of things like a framework. Use React for example — they introduce a concept without any specifics to underlying implementation details and break it down by example."

Reinforced 2026-08-20 on the same artifact, twice in one session: "This is extremely confusing... Break it down generally then get specific," and "Most of the text here refers to code and I have no idea the context of them. I noticed the composition patterns in general tend to be code heavy. You need to start general then bring in the code."

**How to apply:** A paragraph that is a run-on list of call names is the specific anti-pattern — it reads as a glossary, not an explanation. Every snippet gets a plain-language framing sentence before it saying what to look for. Never let a term appear before it is glossed, and never reuse one short identifier for two meanings in a card. Verbosity itself is the failure mode — being selective beats being complete in the top layer. Concept sections stay under ~120 words plus one code block. Never open with jargon; gloss project terms on first use; relocate rather than delete detail. Related: [[documentation-canon]], [[reference-grounded-examples]].
