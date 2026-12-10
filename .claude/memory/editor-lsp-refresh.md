---
name: editor-lsp-refresh
description: "2026-10-22: the owner's spell_circle project keeps losing LSP after a Python interface change — fixed by a pyrightconfig.json whose extraPaths names apps/spell-circle-canvas/build/python (the build rewrites the declarations whenever sigil_python links) plus `uv sync --reinstall-package sigil-sketch` for the venv's runtime copy; do this unasked after any binding change"
metadata:
  type: feedback
---

The owner (2026-10-22): "Can you update the spell_circle dependencies for LSP support? I usually don't know how to get this working each time there's a Python interface change."

**Why:** two things read `sigil`: Grimoire runs a sketch with its compiled-in bindings, while the editor and `uv run` read the `sigil-sketch` editable install in the project's `.venv`, whose declarations and `_sigil` extension go stale the moment a binding changes (plain `uv sync` sees no change because the version did not move).

**How to apply:** `apps/grimoire/sketches/spell_circle/pyrightconfig.json` (venv `.venv`, extraPaths `../../../spell-circle-canvas/build/python`, python 3.14) makes Pyright/Pylance read the build tree's always-current declarations ahead of site-packages; after any bindings change, also run `uv sync --reinstall-package sigil-sketch` in `apps/grimoire/sketches/spell_circle` (about five minutes, its own persistent tree `build-python-{state}-{cache_tag}` per ~/.config/uv/uv.toml, shared vcpkg_installed) so `uv run` matches, and tell the owner to restart the language server. Do this unasked at the end of any pass that changed the Python surface. Related: [[python-vocabulary-decisions-2026-10-15]], [[web-values-decisions-2026-10-21]].

**Scratchpad helpers keep vanishing** (regen.sh, pytest.sh, findings3/WAVE-BRIEF.md disappeared twice mid-session): durable copies live in `memory/reports/scratchpad-scripts/`; copy them back into the session scratchpad before launching agents that are briefed to use them.
