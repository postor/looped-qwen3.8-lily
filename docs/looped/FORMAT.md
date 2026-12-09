# Looped adapter interface

This is the implemented slider v3 recipe, not a general LoRA loader.

## Files and environment

Base: `fabiogreter/Qwen3.8-Flash-Next-lily-q4-xl@0f94842e3682b49acace4daeb4cf2e65a6f94f83`, unchanged. See the inherited [checkpoint specification](../qwen38-flash-next-checkpoint-format.md).

```text
model.safetensors          slider ckpt_final.safetensors, unchanged bytes
adapter_config.json       slider ckpt_final.json, unchanged bytes
abliteration_config.json  direction-source config.json, unchanged bytes
provenance.json
SHA256SUMS
licenses/
```

Adapter SHA256: `43d88b48fac6721978301cb424fdf7fffc5617653df03fd211b2a4fa467aca81`. It holds 863 tensors: 854 consumed, nine DFlash bridge tensors explicitly inactive. Unsupported recipes fail rather than being approximated.

| Variable read by the engine | Meaning |
| --- | --- |
| `LILY_LOOP_ADAPTER` | Adapter directory; absent means original base execution |
| `LILY_LOOP_PASSES` | 1–8, default 2 with an adapter; T=1 skips adapter reads and loop scratch |
| `LILY_ABLITERATION_CONFIG` | Optional file supplying `abliteration_config.direction` and `lambda` |

The wrapper also handles `LILY_LOOP_ABLITERATION`, `LILY_MODEL`, `LILY_ADAPTER`, `LILY_BIN`, `LILY_BIND`, `LILY_MAX_SEQ` and `LILY_CACHE_BYTES`. These wrapper variables are not additional engine CLI flags.

```sh
LILY_LOOP_ADAPTER=/path/to/companion \
LILY_LOOP_PASSES=3 \
LILY_ABLITERATION_CONFIG=/path/to/companion/abliteration_config.json \
./target/release/lily --model /path/to/lily-q4-xl \
  --bind 127.0.0.1:8000 --max-seq 262144 --cache-bytes 8G \
  --mtp-drafts 0 --max-batch 1 --disk-cache-bytes 0
```

Omit the direction-config variable to disable projection. Restart to change execution settings. Intervened persistence keys include actual adapter-content/direction-config hashes and T; when both interventions are absent, the original persistence key is retained. The wrapper disables disk caching, but keeps resident prefix reuse.

## Graph and numerical conventions

Schedule: `0..15`, T visits to `16..31`, then `32..47`. The first core visit has no LoRA or cross-pass intervention. Later visits use the anchor-grounded entry, the previous round's fixed `core_exit` message and pass/remaining-pass-conditioned LoRA. The first eight coda blocks use their trained LoRA once.

Weights are shared. Every logical visit gets independent GDN or QSA state. Snapshots, serialization, growth and accounting count logical visits. Direct row-batch APIs reject intervened execution, and the server selects its single-session path.

Adapter norms store direct gains; base norms retain Lily's zero-centered `1+weight` convention. LoRA follows the recipe's FP32/BF16 evaluation choice and rounding boundaries. Fused projections use correctly reordered block-diagonal deltas, rather than copying MLX's packed byte order.

Abliteration normalizes the supplied direction in FP32 and applies `x - lambda * dot(x, direction) * direction` to text embeddings and residual writers: GDN/QSA outputs, aggregate MoE output and PLE value projection. Base weight files are not edited. No refusal-rate claim is made for this port.

Lily's original FP32 router is retained; MLX precision, quantization and reduction order differ. Token-for-token/logit parity with other engines is not claimed.

## Unsupported combinations

Looping and abliteration require `--mtp-drafts 0`. Native MTP intervention/rollback is not implemented here. Streamed expert loading and multi-session row batching are unsupported in the looped path. DFlash, alternate mixer recipes and LoopCD are not enabled. Base execution remains available when both interventions are absent.
