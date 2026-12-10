---
name: inert-base-class-catches
description: FIXED 2026-09-15 — catch (const std::exception&) was inert in every Sigil binary linking libyogacore.a/libskia.a (built -fno-rtti); fixed by registry ports yoga 3.2.1#1 and skia 151#4 (RTTI on throughout) plus dropping the tree's own two -fno-rtti flags; three guard cases stand
metadata:
  type: project
---

Cause (verified 2026-09-15): an object compiled with `-fno-rtti` that throws or catches a standard exception emits a hidden, non-unique copy of that type's typeinfo; the linker binds every other object's reference to it; libc++'s ARM64 comparison holds a non-unique typeinfo unequal to the unique one a libc++ throw carries, so `catch (const std::exception&)` matched nothing the standard library throws and the process terminated. Suppliers were Yoga (its cmake passed -fno-rtti), Skia's raw codec (`-fexceptions` under Skia's `no_rtti` default), and our own PaintOrder.cpp and spellcircle_test (compiled -fno-rtti to match Skia).

Fix landed 3d39f9fa (app) with registry ports yoga 3.2.1#1 (RTTI left on) and skia 151#4 (`no_rtti` removed from default_configs — Skia with RTTI throughout; building the raw codec alone with RTTI cannot link, since its typeinfo then names base classes built without). Guard cases: `StandardExceptions` in weave_test, `IOStandardExceptions` in io_test, `ComposeStandardExceptions` in compose_test; every test binary carries zero hidden `__ZTISt9exception`.

**How to apply:** base-class catches are trustworthy again; never add `-fno-rtti` to a target in this tree (Skia no longer needs matching); if a new static dependency is built without RTTI and throws standard exceptions, it needs the same port treatment — check with `nm -m lib.a | grep 'private external __ZTISt'`. Related: [[sigil-vcpkg-registry-local]].
