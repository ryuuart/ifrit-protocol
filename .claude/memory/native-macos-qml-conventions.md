---
name: native-macos-qml-conventions
description: "User wants HIG-native macOS QML (vibrancy, palette theme, native controls); labs MenuBar must be deferred or it crashes"
metadata: 
  node_type: memory
  type: project
  originSessionId: 830a46c7-3342-40a4-a1a9-45b7f2807532
  modified: 2026-07-18T06:01:14.421Z
---

Long wants the spell-circle-canvas QML apps to feel native-macOS per Apple HIG: liquid-glass vibrancy windows, palette-driven `Ifrit.Ui` Theme (no hardcoded hex chrome colors), native controls (checkboxes over switches, pop-up ComboBoxes, native ColorDialog color wells, ToolButton over custom chips), rounded inset canvas panels (`Ui.GlassPanel`), native menu bars, and window-frame persistence via QML `Settings`.

**Why:** Established July 2026 across the theming/HIG passes; avoids hand-maintaining light/dark styling.

**How to apply:** Use `Ui.WindowChrome.applyVibrancy()` + `color: "transparent"` for new windows; derive colors from `Ui.Theme`; prefer native QtQuick.Controls (no `Controls.Basic` import). CRITICAL: `Qt.labs.platform` MenuBar must be created deferred (Loader + `Qt.callLater`, see app `Main.qml`) — instantiating it while a window adopts a Settings-restored frame SIGTRAPs in AppKit `_NSTrackingAreaAKManager` (macOS 26 + Qt 6.11). `IFRIT_NO_VIBRANCY=1` is the compositing debug escape hatch. Settings presents as a native sheet (`Qt.Sheet` flag) with Done/Cancel (Cancel = reload saved JSON), fixed width, per-pane height; `Qt.Dialog` fallback elsewhere. Never hard-lock macOS: every native touch needs a cross-platform fallback (labs MenuBar gated to `Qt.platform.os === "osx"` with an in-window QQC2 MenuBar Loader elsewhere — gating also prevents double shortcut registration; WindowChrome has non-Apple stubs; ApplicationWindow needs `background: null` or it paints over the glass). Beware: StackLayout minimum height follows its tallest hidden page — set `Layout.minimumHeight: 0` when panes differ.
