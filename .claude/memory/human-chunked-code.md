---
name: human-chunked-code
description: "The purpose of the granularity work is code a human can read in chunks — one subject per file, named for it, small, directories as outlines, every file opening with what it is; split big files by subject in the same pass that moves them"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: a4a607cf-2ea4-43a9-a67d-6085fd385c4a
  modified: 2026-08-30T01:28:57.851Z
---

Optimise the tree for a human reader who opens a directory, reads its
listing as a table of contents, opens one file and holds its whole
subject in mind. Rules: one subject per file (a header = one idea's
vocabulary, a .cpp = one idea's implementation), named for the subject;
a few hundred lines is the smell threshold — a longer file must be one
algorithm and say so at the top; the directory listing should read like
the README's header map; every file starts with a `/** @file` summary.
Big multi-domain files (Paint.cpp 4.4k / five domains, Compose.cpp
2.4k, Element.h 1.2k, WorldTest.cpp 4.3k) get split by subject in the
same pass that moves them into feature directories.

**Why:** the user (2026-08-29): "You really should be building this in a
way that is parseable in chunks as a human reader. That's why I'm having
you do this." Dependency arrows alone are not the goal.

**How to apply:** definition of done for every split = target + test +
bench + files a person can read one at a time. When a file grows past
the threshold, split by subject before adding to it. Related:
[[library-granularity-campaign]], [[per-target-benchmarks]].

2026-09-02 (user): compose/core/Element.cpp (1,266 lines) holds RichText/TextEffect/Selector definitions (not Element's) and every verb — split by subject: the text values' definitions go to typography with their headers; Element's own verbs into ElementPaint/Mask/Transform/Layout/Text/Marks .cpp (†). In the consistency brief.
