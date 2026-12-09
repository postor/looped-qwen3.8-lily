#!/usr/bin/env bash
# Run in the foreground; models and adapters are never modified.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
if [[ "${1:-}" == --help || "${1:-}" == -h ]]; then
  cat <<'HELP'
Usage: tools/looped/run.sh [additional Lily flags]
LILY_MODEL                Existing Lily q4-xl checkpoint directory
LILY_ADAPTER              Companion adapter directory
LILY_BIN                  Engine binary (default: target/release/lily)
LILY_LOOP_PASSES          1..8 (default: 2; T=1 bypasses every loop adapter)
LILY_LOOP_ABLITERATION    0 or 1 (default: 1)
LILY_ABLITERATION_CONFIG  Direction config (default: adapter/abliteration_config.json)
LILY_BIND                 Listen address (default: 127.0.0.1:8000)
LILY_MAX_SEQ              Context ceiling (default: 262144)
LILY_CACHE_BYTES          Session cache budget (default: 8G)
MTP and cross-session decode batching are disabled in this launcher.
HELP
  exit 0
fi
LILY_BIN="${LILY_BIN:-$ROOT/target/release/lily}"
LILY_MODEL="${LILY_MODEL:-$ROOT/models/Qwen3.8-Flash-Next-lily-q4-xl}"
LILY_ADAPTER="${LILY_ADAPTER:-$ROOT/models/looped-adapter}"
export LILY_LOOP_PASSES="${LILY_LOOP_PASSES:-2}"
case "$LILY_LOOP_PASSES" in [1-8]) ;; *) echo 'LILY_LOOP_PASSES must be 1..8' >&2; exit 2 ;; esac
case "${LILY_LOOP_ABLITERATION:-1}" in
  1) export LILY_ABLITERATION_CONFIG="${LILY_ABLITERATION_CONFIG:-$LILY_ADAPTER/abliteration_config.json}"
     [[ -f "$LILY_ABLITERATION_CONFIG" ]] || { echo 'Missing direction config; download the companion assets.' >&2; exit 2; } ;;
  0) unset LILY_ABLITERATION_CONFIG ;;
  *) echo 'LILY_LOOP_ABLITERATION must be 0 or 1' >&2; exit 2 ;;
esac
export LILY_LOOP_ADAPTER="$LILY_ADAPTER"
[[ -x "$LILY_BIN" ]] || { echo 'Build the engine with cargo build --release --locked --bin lily' >&2; exit 2; }
[[ -f "$LILY_MODEL/config.json" ]] || { echo 'Set LILY_MODEL to a Lily q4-xl checkpoint.' >&2; exit 2; }
if [[ "$LILY_LOOP_PASSES" != 1 ]]; then
  [[ -f "$LILY_ADAPTER/model.safetensors" && -f "$LILY_ADAPTER/adapter_config.json" ]] || {
    echo 'Missing loop adapter; run download_assets.py --component companion' >&2; exit 2;
  }
fi
exec "$LILY_BIN" --model "$LILY_MODEL" --bind "${LILY_BIND:-127.0.0.1:8000}" \
  --max-seq "${LILY_MAX_SEQ:-262144}" --cache-bytes "${LILY_CACHE_BYTES:-8G}" \
  --mtp-drafts 0 --max-batch 1 --disk-cache-bytes 0 "$@"
