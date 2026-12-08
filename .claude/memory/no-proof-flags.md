---
name: no-proof-flags
description: "STANDING RULE 2026-09-22: never add a command-line flag, verb or script so an agent can prove or measure its work — proofs are test cases and arms of the per-library bench binary; the command surface is the owner's and is already too wide"
metadata:
  type: feedback
---

Do not add command-line flags, verbs, mise tasks or scripts to the product so that a change can be
proved or measured. A proof is a test case in the feature's `test/`; a measurement is an arm in the
library's one benchmark binary. Agent scaffolding for the shared checkout (build slot, syntax checker,
migration engine) lives outside the repository and never becomes a product entry point.

**Why:** the owner finds the existing surface (Sketchbook's flags, sigil.py's verbs, mise, Seer,
Receiver, the Python CLI) disparate and obscure, and reads a new tool or flag as a smell; a
consolidation onto one grammar is planned ([[next-passes-2026-09-20]], the command-surface audit).

**How to apply:** when briefing an agent, name the test file and the bench binary its proof goes in;
review briefs must ask "was any flag added". Related: [[code-fast-verify-once]], [[per-target-benchmarks]].
