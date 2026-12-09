# Changelog

## 0.1.1 — 2026-12-09

- Run engine CI compilation on macOS, matching its Apple-framework dependencies, and check the server binary as well as the library. The job does not load models or run GPU inference.
- Keep the same runtime implementation and pinned companion assets.

## 0.1.0 — 2026-12-09

Initial independent Looped Qwen3.8 Lily integration, based on `fabiogreter/lily-qwen3.8-flash-next@e22d58fa7cc488493fb1b5d810a198bd29730aeb`.

- Shared-weight repetition with workspace, cross-pass mixers and conditioned LoRA.
- Independent state/snapshots/accounting for logical layer visits.
- Optional runtime abliteration without editing the base checkpoint.
- T=1/projection-off control path; looped modes require resident experts, MTP off and single-session decoding.
- Portable launcher, resumable verified downloads, pinned manifest and HF companion.
- English/Chinese documentation, source credits and aggregate log observations.

No new training, quality scores or controlled throughput benchmark.
