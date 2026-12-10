---
name: time-as-a-value-2026-10-26
description: "DECIDED 2026-10-26 (expression survey item 1 of 15): the engine publishes its clock as a live Animatable, engine.time(); Animatable's four forms and animate/animatable/bind STAY (owner rejected renaming to cell/derive); elapsed() stays as the number for timers/hosts; two engines = two clocks; free animate() runs on the composer's engine, engine.animate(cell, tween) on a named one"
metadata:
  type: project
---

**Decision (owner, 10-26 evening, after a long design conversation).** The one missing motion door is the clock as a value: `const Animatable<float>& Engine::time() const`, a live value the engine writes on every tick (after the clock moves, before timers run), so `bind(engine.time(), …)` replaces the clock-copying timer in ~40 sketches; waveforms become `bind(time, {.ease = Oscillator{…}})`/`.wrap`; copied `cue()` becomes `animate({.delay = stagger(…)})`. `elapsed()` stays (a number now, for timers and hosts); `time().value() == elapsed().count()`. Python: `ctx.engine.time()`.

**Rejected:** renaming the value vocabulary (cell/derive/oscillate, Clock type). The owner: "what we had before under one was actually good" — keep `Animatable` with four forms and `animate`/`animatable`/`bind`.

**Clarified rules:** one engine = one clock domain; a second engine only for things that must keep separate time (a loading layer while the scene is paused/scrubbed); free `animate()` is a described motion that runs on the composer's engine; `engine.animate(cell, tween)` runs on that engine; values bound to another engine's `time()` follow it wherever drawn.

**Scope of the implementation lane:** the accessor + tests, the motion header's example and hello.cpp onto the binding (plate byte-identical or reported), the README/VALUES.md four-forms passage, Python binding + case. No sweep of the 85 sketches yet (owner paces).

**How to apply:** when a sketch needs "a value that follows time", it is `bind(engine.time(), …)`; never add a timer that copies elapsed. Related: [[expression-survey-2026-10-26]].
