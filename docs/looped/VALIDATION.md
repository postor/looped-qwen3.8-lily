# Validation and observed service performance

## Scope

Hardware: M5 Max, 40 GPU cores, 128 GB unified memory, macOS 26.6. Engine baseline: `e22d58fa7cc488493fb1b5d810a198bd29730aeb`. Pinned Lily q4-xl, slider v3 adapter, abliteration lambda 1.5, MTP disabled, batch 1, q8 K/V, configured context 262144.

Checks during implementation:

- Release build.
- Five targeted GPU tests: LoRA dispatch routes/rounding, workspace operations, FP32 multiplication and directional projection.
- Two schedule/cache-budget checks, three existing GDN checks, twelve existing quant checks and two shader compilation checks. Two existing timing tests remained ignored.
- Short T=2 ordinary, repeated-prefix and streaming API requests: 241 input tokens, 240 reused tokens on the repeat, matching replies. Each reply was only two tokens: these are not throughput samples.
- T=3 startup with 80 logical blocks, normal warm-up/snapshot restoration and subsequent real service traffic.

No new broad quality, refusal-rate, image-quality, MTP or cold 256K capacity evaluation was performed. Initial T=2 API checks are not T=3 quality validation. No inference/benchmark requests were sent for publication.

## Existing logs, 2026-12-09

The fixed snapshot time is included in the JSON; later service traffic is not part of this sample. Only aggregate metadata is published: no prompts, completions, request identifiers or conversation traces. Data: [service-log-observations.json](service-log-observations.json).

| Outputs >=128 tokens | Requests | Generated tokens | Median decode token/s | Weighted decode token/s | Prompt range |
| --- | ---: | ---: | ---: | ---: | --- |
| T=2 | 5 | 6,235 | 40.40 | 39.23 | 9,714–16,954 |
| T=3 | 170 | 101,188 | 28.75 | 27.23 | 7,545–235,095 |

T=3 context groups under the same output-length filter:

| Prompt length | Requests | Median token/s | Weighted token/s | Requests with cached prompt |
| --- | ---: | ---: | ---: | ---: |
| 4K–16K | 1 | 31.0 | 30.98 | 0 |
| 16K–64K | 46 | 30.5 | 27.99 | 45 |
| >=64K | 123 | 27.1 | 26.95 | 123 |

The source contained 12 T=2 and 200 T=3 completed-request records in total. The output filter excludes short replies, but does not make these a controlled benchmark. For T=3, 168 of the 170 filtered requests reused cache.

## Interpretation

Median uses the per-request reported decode rate. Weighted throughput is total generated tokens divided by summed decode durations. Log durations are rounded, so the reconstruction is approximate. It excludes prefill, queue time and idle gaps; it is not end-to-end wall-clock throughput.

Cached input mainly affects prefill/time to first token. Separate cache states when reporting these metrics. Context, output length, configuration, power/thermal conditions and other workloads also matter. T=2 and T=3 use different prompts and contexts here: their difference cannot identify the causal cost of adding a pass.

A cached 235,095-token request demonstrates that observed workflow, not a cold 256K capacity or retrieval-quality result. Upstream Lily MTP performance and upstream adapter task scores are separate measurements, not reproduced here.

```sh
python3 tools/looped/summarize_logs.py /path/to/server.log --min-generated 128
```

The helper only reads logs. Controlled comparisons need matched prompts, sampling, cache state, MTP and power/thermal conditions.
