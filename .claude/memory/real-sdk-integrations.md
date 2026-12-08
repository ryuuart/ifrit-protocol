---
name: real-sdk-integrations
description: "Integrate with X" means the vendor's real SDK, installed like the other hand-installed libraries (~/.local/opt/<name>/<version>) and discovered by setup.py — not a look-alike
metadata:
  type: feedback
---

When the user asks to "integrate with the Substance SDK" (or a similar
vendor toolkit), they mean the actual SDK they downloaded — install it under
`~/.local/opt/<name>/<version>/` (the convention Qt already uses), teach
`scripts/setup.py` to discover it and write the preset, keep it optional in
CMake (warn and skip when absent), and never vendor licensed sources.

**Why:** the first pass reproduced Substance's *naming conventions* instead
of using the SDK; the user corrected: "I really meant using their SDK here
which I just downloaded... install it to the system like other libraries."

**How to apply:** look in `~/Downloads` for the unpacked SDK, read its
cmake config, install to `~/.local/opt/`, wire setup.py + CMake, wrap it in
a small Sigil* library with a README, and test against the SDK's own sample
assets. See [[visual-pulse-screenshots]] for the reporting cadence.
