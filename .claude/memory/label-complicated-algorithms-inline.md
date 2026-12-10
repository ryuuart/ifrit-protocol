---
name: label-complicated-algorithms-inline
description: OWNER FEEDBACK 2026-12-08 — where an algorithm is complicated, label its steps in line in the code; said while accepting the hyphen change to the Parley fork
metadata:
  type: feedback
---
**What the owner said (2026-12-08), accepting the hyphen change to the Parley fork after I walked them through it:** "It should be good. I want you to label the algorithms more in line if it's complicated".

**My reading, which is mine and was not confirmed word for word:** in code we write (the fork and `sigil/`), a complicated algorithm carries short comments in line that name each step where it happens, so the code can be followed step by step without a separate explanation. Simple code needs none. I also take it as a hint for my explanations: name the steps of an algorithm where they sit, not only in a summary above.

**How to apply:** brief subagents to label the steps of any non-trivial algorithm in line (numbered where order matters). The labels follow the repository's comment conventions: they describe the code beside them, with no citations, measurements or history. When showing the owner a change, show the labelled code.

**First use:** the hyphen change in the fork (`line_break.rs`: when a line ends at a soft hyphen, which hyphen the face can show, replacing it, counting its room, stepping back) was relabelled before it was pushed.

Related: [[walk-through-fork-changes]].
