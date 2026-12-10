---
name: sketchbook-window-checks
description: "How to run and check the sketchbook window (sigil/hosts/sketchbook) in a cloud container with no display: Xvfb, lavapipe, xdotool, and the traps that look like bugs but are the harness"
metadata:
  type: reference
---

The window host is `sigil/hosts/sketchbook` (binary `sketchbook`), built
apart from the workspace; its README is the canon. This note is only the
recipe for exercising it where there is no display.

**Set up once in a container** (apt needs `apt-get update` first):
`apt-get install -y xdotool x11-utils libxkbcommon-x11-0 libwayland-dev libxkbcommon-dev pkg-config`.
ImageMagick's `import` is already there. Rust must be at the workspace's
`rust-version` (`rustup update stable`).

**Run**: `Xvfb :99 -screen 0 1280x800x24 -nolisten tcp &`, then with
`DISPLAY=:99 VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json` start
`setsid hosts/sketchbook/target/debug/sketchbook SKETCH > log 2>&1 < /dev/null &`.
Capture with `import -window $(xdotool search --name sketchbook | head -1) shot.png`.

**Traps that are the harness, not the program:**
- No window manager runs, so keys reach the window only after
  `xdotool windowfocus <id>`.
- Keep ONE host running. Two windows overlap at 0,0 and
  `xdotool search` returns the older one: clicks land on one, keys on
  the other. Record the pid from `$!` of the `setsid` line itself, not
  of a subshell around it, and kill by that pid.
- A background job ignores SIGINT; to check Ctrl+C, signal a process
  started with SIGINT at its default.
- `xdotool windowclose` destroys the window from outside, which no
  window manager does. A close button sends a `WM_DELETE_WINDOW` client
  message; send that (a few lines of ctypes over libX11) to check that
  the sketch's `finish` runs.
- A sketch's `print` needs `flush=True` to show in a redirected log.
- The Xvfb screen is 1280x800: a larger sketch's bar is off screen.

**Constraint worth remembering when the host changes**: the host and
`sigil-world` cannot share one Cargo build while the world builds its own
`DefaultPlugins` app: features unify, the world's Bevy gains winit, and
`World::new` fails off the main thread. That is why the host is outside
the workspace.
