# Looped Qwen3.8 for Lily

[简体中文](README.zh-CN.md) · [Companion assets](https://huggingface.co/postor/Looped-Qwen3.8-Flash-Next-Lily-Adapters) · [Validation](docs/looped/VALIDATION.md)

Run the slider v3 **Looped Qwen3.8-Flash-Next** adapter on the **Lily Metal engine**, with optional inference-time abliteration. This independent derivative builds on [Fabio Greter's Qwen3.8 Lily port](https://github.com/fabiogreter/lily-qwen3.8-flash-next), itself based on [Perplexity's Lily](https://github.com/perplexityai/pplx-garden/tree/main/lily). Upstream history, licenses and notices are retained.

The base checkpoint stays unchanged. Layers 0–15 run once; layers 16–31 run T times with the trained workspace, cross-pass mixers and conditioned LoRA; layers 32–47 run once. T=2 executes 64 logical blocks; T=3 executes 80. Repeated blocks share weights and have independent recurrent/attention caches. This is an inference integration, not new training.

## Status and requirements

Experimental, exercised on **M5 Max, 40 GPU cores, 128 GB unified memory, macOS 26.6**. The engine builds, targeted GPU operations and cache-accounting checks pass, and short T=2 API checks cover ordinary output, streaming and prefix reuse. T=3 has been used through the local service. See the [validation record](docs/looped/VALIDATION.md) for scope and existing-log observations.

You need M5 or newer (Apple GPU family 10), macOS 26, 128 GB memory for the configuration exercised, Xcode command-line tools, the Rust toolchain in `rust-toolchain.toml`, Python 3 and curl. Allow about 107 GB disk for the base, 281 MB for the companion, plus build/cache space. Existing compatible base weights can be reused.

The looped/abliterated path currently requires **resident experts, MTP off and one decoding request at a time**. DFlash bridges are inactive. A 256K window is configurable, but no cold 256K capacity benchmark or broad quality/refusal-rate evaluation has been performed for this port. Upstream benchmarks are not this integration's results.

## Quick start

```sh
git clone https://github.com/postor/looped-qwen3.8-lily.git
cd looped-qwen3.8-lily
cargo build --release --locked --bin lily

# Small companion only; interrupted transfers resume from .part files.
python3 tools/looped/download_assets.py --component companion

# Download the 106.9 GB base only if you do not already have it.
python3 tools/looped/download_assets.py --component base --plan
python3 tools/looped/download_assets.py --component base

tools/looped/run.sh
```

To reuse an existing Lily base, skip the base download:

```sh
LILY_MODEL=/path/to/Qwen3.8-Flash-Next-lily-q4-xl tools/looped/run.sh
```

The API listens on `http://127.0.0.1:8000/v1`. The launcher defaults to **T=2, abliteration lambda 1.5, MTP off, batch 1, 262144 context and an 8G session-cache budget**. It runs in the foreground and does not install a service or change client configuration.

```sh
curl http://127.0.0.1:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"Qwen3.8-Flash-Next","messages":[{"role":"user","content":"Hello"}],"reasoning_effort":"none","max_tokens":64}'
```

### T=3 and independent switches

```sh
# Same base and adapter; no T-specific conversion or download.
LILY_LOOP_PASSES=3 tools/looped/run.sh

# Looping without abliteration.
LILY_LOOP_ABLITERATION=0 tools/looped/run.sh

# Original 48-block execution; all loop adapters and projection bypassed.
LILY_LOOP_PASSES=1 LILY_LOOP_ABLITERATION=0 tools/looped/run.sh
```

Stop the previous process before launching another: two full models can exceed available memory. The T=1 control above still uses MTP=0 and batch=1; compare under matching settings. The loader accepts T=2–8 for this layout, but this release's observations concern T=2 and T=3. Higher T is not a quality guarantee.

`tools/looped/run.sh --help` lists overrides for model/adapter directories, binary, bind address, context ceiling and cache budget. See [configuration and format](docs/looped/FORMAT.md) to run the binary directly.

## Which weights are needed?

| Asset | Source | Required? |
| --- | --- | --- |
| Lily q4-xl base, about 106.9 GB | [fabiogreter/Qwen3.8-Flash-Next-lily-q4-xl](https://huggingface.co/fabiogreter/Qwen3.8-Flash-Next-lily-q4-xl) | Yes; reused unchanged |
| slider v3 adapter, 280,990,760 bytes | [Lily companion](https://huggingface.co/postor/Looped-Qwen3.8-Flash-Next-Lily-Adapters), originally [sliderforthewin](https://huggingface.co/sliderforthewin/Looped-Qwen3.8-Flash-Next) | T>1 |
| Direction configuration | Same companion, originally [lesj0610](https://huggingface.co/lesj0610/Qwen3.8-Flash-Next-FP4-Local-Abliterated) | Only with abliteration |

No merged full checkpoint or second base copy is needed. T=2 and T=3 use identical adapter bytes. The Lily base has a loader-specific affine format; MLX, NVIDIA FP4 and GGUF packs are not interchangeable with it. Do not overwrite the base's `config.json` with the companion direction config.

[`assets.lock.json`](assets.lock.json) pins revisions, sizes and checksums. The download helper verifies existing files before reusing them, and verifies partial files before renaming them. Invalid existing files are not overwritten. `--verify-only` checks local assets offline. Public downloads can use a mirror:

```sh
HF_ENDPOINT=https://hf-mirror.com python3 tools/looped/download_assets.py --component companion
```

## Existing service-log observations

No benchmark requests were sent for publication. On M5 Max 128 GB, **170 T=3 requests with at least 128 generated tokens** had a median decode rate of **28.75 token/s** and a generated-token-weighted rate of **27.23 token/s**. Prompts ranged from 7,545 to 235,095 tokens; 168 reused cached prompt state. This is observational usage, not a controlled benchmark or cold 256K test.

Five longer T=2 requests had a median of 40.4 token/s, but used different prompts and contexts. These groups cannot establish the causal slowdown of adding a pass. No user conversations are published. Aggregate counts and limitations are in [VALIDATION.md](docs/looped/VALIDATION.md).

```sh
# Reads your existing logs; sends no requests.
python3 tools/looped/summarize_logs.py /path/to/server.log --min-generated 128
```

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md), [the looped interface](docs/looped/FORMAT.md) and inherited [architecture docs](docs/architecture.md). Baseline: `fabiogreter/lily-qwen3.8-flash-next@e22d58fa7cc488493fb1b5d810a198bd29730aeb`. The preserved [upstream README](docs/UPSTREAM_README.md) describes the base engine; its MTP, batching, smaller-machine support and performance are not claims for this looped path.

## Credits

- **Fabio Greter** — [Lily Qwen3.8 engine](https://github.com/fabiogreter/lily-qwen3.8-flash-next) and [q4-xl conversion](https://huggingface.co/fabiogreter/Qwen3.8-Flash-Next-lily-q4-xl).
- **Perplexity AI** — [the original Lily](https://github.com/perplexityai/pplx-garden/tree/main/lily).
- **Jason Titus / sliderforthewin** — [merged loop adapter](https://huggingface.co/sliderforthewin/Looped-Qwen3.8-Flash-Next) and [loopedqwen-next](https://github.com/jasontitus/loopedqwen-next).
- **Alexey / alesha-pro** — [the recurrence scaffold](https://huggingface.co/alesha-pro/Looped-Qwen3.8-Flash-Next) and [Strata](https://github.com/alesha-pro/Strata), credited by the merged adapter's authors.
- **AikoKiss** — [Looped FP4 Abliterated r2](https://huggingface.co/AikoKiss/Looped-Qwen3.8-Flash-Next-FP4-Abliterated-r2), a reference for combining recurrence and abliteration. This port uses the slider adapter, not Aiko's adapter or FP4 weights.
- **lesj0610** — [projection reference](https://github.com/lesj0610/fp4local-abliterated) and [direction config](https://huggingface.co/lesj0610/Qwen3.8-Flash-Next-FP4-Local-Abliterated); the direction is credited upstream to [windowsxp811203](https://huggingface.co/windowsxp811203/Qwen3.8-Flash-Next-Abliterated).
- **Qwen, Apple/MLX and the Apple Silicon community** — model, kernel and runtime foundations.

This independent derivative does not imply endorsement by upstream authors.

## License

Engine code is **Apache-2.0**, with inherited/additional notices in [NOTICE](NOTICE). The loop adapter is **MIT**. Base and direction-source assets retain their own model terms. Engine licensing does not relicense downloaded weights or configuration. See [third-party notices](third_party/README.md) and the companion card.
