---
name: sigil-vcpkg-registry-local
description: "The sigil-vcpkg-registry checkout lives at ~/REI/sigil-vcpkg-registry; ports (skia, diligent-engine, choreograph) are fixed or added THERE and pushed to GitHub, then vcpkg-configuration.json's baseline is bumped (user reminder 2026-09-01)"
metadata:
  type: reference
---

Local checkout: `~/REI/sigil-vcpkg-registry` (GitHub:
https://github.com/ryuuart/sigil-vcpkg-registry). The user (2026-09-01):
"we always have the option to update the ports or create new ones at
~/REI/sigil-vcpkg-registry and updating the GitHub repo from there."

**How to apply:** a vcpkg workaround whose right home is a port (the
skia -framework strings and flattened deps, the codeless avif feature,
diligent-engine's volk, a Syphon port) is fixed in that checkout, pushed,
and the `baseline` in apps/spell-circle-canvas/vcpkg-configuration.json
is bumped to the new HEAD; the workflow is in the registry's README.
Related: [[build-cleanup-request]].

2026-09-01: skia port 151#2 pushed (registry 27314a3): frameworks
resolved to absolute .framework paths via find_library (NOT
-Wl,-framework — swiftc rejects that), deps exported as imported
targets, avif feature depends on libavif[dav1d]. CONSUMER FOLLOW-UPS
PENDING (need the build tree free): bump vcpkg-configuration.json
baseline to 27314a34a148d4605279f899c7a2f2ba5a8b0c20; delete
CMakeLists.txt:253-269 (-no_warn_duplicate_libraries block; keep
CMP0156/CMP0179); delete vcpkg.json libavif entry + revise
image/CMakeLists.txt:16-20 comment; gate on image_decode_test AVIF;
try SpellCircleMacBridge STATIC (old config ALSO passed the swift
test on this toolchain — W-2's premise did not reproduce; if the link
fails the cause is Syphon/Ultralight rpath/ICU, rewrite the comment).

ADOPTED 2026-09-01: 7b8927e1 baseline bump (skia 151#2 rebuilt 3.9 min);
5a1b3ad8 -no_warn_duplicate_libraries STAYS — causes are OUR double
find_package of glm/OpenImageIO (fixed: CMAKE_FIND_PACKAGE_TARGETS_GLOBAL
ON, 63→30 warnings) and upstream configs mixing targets and raw paths
(freetype, minizip-ng, OpenImageIO) — comments now name these;
6cde13b6 libavif manifest entry dropped (AVIF tests assert frame
counts); f8225140 Mac bridge stays SHARED — blocker is ABSEIL's
`-Wl,-framework,CoreFoundation` in abslTargets.cmake (upstream vcpkg),
not Skia. Side finding: Release link lines carry debug-tree archives
(debug/lib/libdav1d.a, libcrypto.a, libssl.a) from upstream configs —
unchased. Full gate + full tier byte-neutral; pushed.

DILIGENT PORT 2026-07-22#2 pushed (registry 64012d1b): vulkan feature
depends on volk; new target unofficial::diligent-engine::volk
(volk::volk_headers + VK_USE_PLATFORM_METAL_EXT=1 on Apple); the volk
STATIC lib is not linked (no platform defines in vcpkg's build);
VK_USE_PLATFORM_MACOS_MVK dropped (surplus). CONSUMER FOLLOW-UPS
PENDING (after the substitutions agent, before library-shape move 2):
baseline → 64012d1bec0fd0637c896fc292eb407e522a41a2; delete
src/common/world/diligent/thirdparty/ (volk 321); VolkShim.c and
AdoptDevice.cpp include <volk.c>/<volk.h>; world/diligent/CMakeLists
link ::volk, drop the workaround paragraph (9-18) and the APPLE
set_source_files_properties block (96-105); world README 907-908; dead
exclusions in .clang-format-ignore:6, .clang-tidy:53, check.py:75,
coverage.py:71. Gate: world_diligent_test on this machine (Vulkan
runtime present).

2026-09-02 (user): "Remember we have our private registry if you need to
write the ports yourself" — when a mechanism exists in a library not in
the manifest, the answer is a PORT in ~/REI/sigil-vcpkg-registry (or
upstream vcpkg's port), never a vendored copy or a from-scratch
rewrite. The dependency audit records such cases as ADD A PORT.
