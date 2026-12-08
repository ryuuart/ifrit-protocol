---
name: kits-generalise-not-enumerate
description: "Standing rule (user, 2026-09-06): library/kit growth must SHORTEN sketches; kits are general, reusable shapes with props, never enumerated edge-case variants"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 1e72944e-6cad-4df9-a4a6-e0b4d5162196
  modified: 2026-09-06T07:56:13.183Z
---

When expanding the creative-coding capabilities (distributions,
statistics, data, noise, layout, components), do it so that sketches
get shorter or simpler. Kits must be less specific and less
"enumerated": one general, reusable shape with props (a `Ground` that is
a fill or a material; a `legend` whose mark is any Element) rather than
a family of near-duplicate components or a switch over edge cases.
Prefer a general primitive in the ancestor plus a thin stock value in
the kit over a kit function per situation.

**Why:** the user (2026-09-06): "I want you to do it in a way that
shortens or simplifies our sketches. I want our kits to be less
specific or 'enumerated' with edge cases. We should [have] generalized
versions of things that are more reusable especially at a kit."

**How to apply:** before adding a component or helper, ask what general
seam it is a stock value over; measure the win as lines removed from
the sketches that adopt it and as the number of hand-rolled variants it
replaces; reject an addition that serves one sketch or that adds a
variant where a prop would do. Related: [[unified-vocabulary]],
[[upgrade-ancestors]], [[overnight-queue-2026-09-06]].

**Refinement (user, 2026-09-06): "functional toggles".** The reusable
unit is a VALUE chosen once and read in many contexts — "imagine we feed
a colour for aqua y2k elements; stuff we choose so they get reused in
multiple contexts" — i.e. design tokens / looks flowing through the
theme (compose's env::Provide), the way CSS custom properties feed many
selectors. A kit component should read its look from context (theme
tokens: palette, chrome look, grain, spacing, type registers) and take
only what is specific to the call as props; a look (aqua y2k chrome,
phosphor glow, litho ink) is one token set applied to buttons, panels,
text, rails alike — not a component variant per element.
