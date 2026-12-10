---
name: visual-pulse-screenshots
description: During long implementation runs, regularly send rendered screenshots to the user and put significant visuals into a sketch
metadata:
  type: feedback
---

While doing long autonomous visual/engine work, pulse regular screenshots
(headless renders sent with SendUserFile) so the user can follow along, and
when a result is significant enough to be shown, capture it as a sketch under
`compose/sketch/sketches/` (one file, hot-reload + gallery scene).

**Why:** the user is away during overnight runs and wants to see progress
visually, not just read a summary; sketches are how they explore visuals
themselves later.

**How to apply:** after each meaningful rendering milestone, render headless
(world_demo / ComposeGallery --headless --scene) and send the PNG; author a
sketch for the headline visual. See [[compose-sketch]].
