---
name: network-naming-decisions-2026-09-14
description: DECIDED by the user 2026-09-14 night — artist-floor type is `data::Connection`, handler verb is `on`, the product Receiver stays on its own UdpReceiver for now, the hub is always spelled (no ambient current hub); `dispatch` stays provisional
metadata:
  type: project
---

Asked through one prompt after the feed, sketches and Seer landed; the user chose every recommended option:

- **Type:** `data::Connection desk(ctx.assets.hub(), "osc://:9000")` — the artist floor in SigilData (feature `connection/`, target `SigilDataConnection`), over `io::Feed`.
- **Handler verb:** `desk.on("/sky/gust", handler)`; the handlers run on the frame through the hub's dispatch (the hub grows `onDispatch`, a lease, so a connection is driven by `Assets::dispatch(seconds)` with no host code naming it).
- **Product:** leave SpellCircle's Receiver alone for now; `Arrival::from` carries the sender so a later switch is contained.
- **Hub spelling:** always explicit; no ambient current hub.
- **Round 3 (asked after osc_desk/feed_events):** `Connection::reply(message)` / `reply(address, arguments)` answers the sender of the message being handled (else the newest sender), on `OpenedFeed::sendTo` / `Feed::sendTo(to, bytes)`; `Connection::otherwise(handler)` runs for messages no on() name matched; the unread queue behind receive() fills only from the first receive() call; the WebSocket CLIENT stands on libcurl's `websockets` feature (enabled in the manifest), not ixwebsocket.
- **Round 4 (2026-09-15, after the friendly header):** generator name `sigil_schema_values` and the `<schema ns>::values` namespace KEPT; typed door = `Connection::latest<T>()` through the generated read (the generator emits the trait); heavy wires: the user chose ALL THREE — gRPC (grpc port + flatc stubs), WebRTC (libdatachannel), QUIC (msquic) — to be added; pictures in (Syphon/NDI) deferred.
- Still provisional (not asked): `dispatch`, `latest()`, `receive()`, `send()`, `channel()` (the motion output; lives where motion is known, not in SigilData), `schema<T>()`.

**Why:** naming is the user's call; these were proposed with recommendations and confirmed. **How to apply:** build the connection floor with exactly these spellings; do not reopen them. See [[feed-implementation-2026-09-14]], [[library-entrances-not-host-verbs]], [[full-words-in-everything]].

## Round 5 (2026-09-15, morning after the wires landed)
- **Push**: yes — main pushed to origin at 02fe0d8c (37 commits since 51474d87).
- **libdatachannel**: patch it now in sigil-vcpkg-registry (port carried there, baseline bumped) — the user owns that repo and said go.
- **Product Receiver**: MOVE BOTH FRONTENDS NOW onto `hub.feed("udp://:27015")`; the product's `UdpReceiver` (SpellCircleNet) and `SCKNetworkRuntime` go. Reverses the round-1 "leave it for now".
- **Next round** (all three picked): Seer `--peer <uri>` + `--say <message>` with photographed MIDI/DMX forms; Syphon IN as a frame source a body wears (chapter 12's last case; the Receiver app's subscription lifted into the library); a benchmark per door in io_bench with a ledger entry. NOT picked: "stop and write the review".

## Round 6 (2026-09-15, afternoon)
- **Inert catches**: PATCH BOTH PORTS NOW — yoga (registry shadow, RTTI on) and skia 151#3 (raw codec off unless asked, or built with RTTI); baseline bumped; cases in weave_test + io_test; finding deleted. Skia rebuild accepted.
- **Attribution**: EACH COMMIT NAMES THE MODEL THAT WROTE IT — subagent commits carry their own harness's Opus line; mine carry Fable. History unrewritten.
- **Next work picked**: ephemeral signalling port for WebRTC (door reports its address; `?signal=ws://:0/…`); a guest as a material slot (`guest_body`); settle live_settling under load. NOT picked: NDI in (SDK not installed; user would have to download it).
