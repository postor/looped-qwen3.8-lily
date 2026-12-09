# Looped Qwen3.8 for Lily

[English](README.md) · [HF 配套包](https://huggingface.co/postor/Looped-Qwen3.8-Flash-Next-Lily-Adapters) · [验证记录](docs/looped/VALIDATION.md)

在 Lily Metal 引擎上运行 slider v3 循环适配器，并可独立启用运行时 abliteration。项目基于 [Fabio Greter 的 Lily Qwen3.8 移植](https://github.com/fabiogreter/lily-qwen3.8-flash-next)，底层来自 [Perplexity Lily](https://github.com/perplexityai/pplx-garden/tree/main/lily)。这是独立的推理引擎衍生仓库；保留上游历史、许可证和署名，没有重新训练模型。

## 当前范围

- M5 或更新的 Apple GPU（family 10）、macOS 26；本机为 M5 Max、40 核 GPU、128 GB 内存。
- 前 16 层执行一次，中间 16 层执行 T 次，末尾 16 层执行一次；T=2 共 64 次，T=3 共 80 次。权重共用，每个逻辑层独立保存缓存。
- 实际加载 workspace、跨轮 mixer、条件 LoRA 和 coda 前 8 层 LoRA，并非简单重复调用原层。
- 循环路径要求专家权重常驻，关闭 MTP 和跨会话并行解码；DFlash bridge 不启用。上游原版的 64 GB 专家流式加载尚未适配到循环路径。
- 构建、针对性 GPU/缓存检查与 T=2 短 API 验收通过；T=3 已用于真实请求。没有新的质量、拒绝率或无缓存 256K 容量基准。

## 安装与运行

需要 Xcode 命令行工具、`rust-toolchain.toml` 指定的 Rust、Python 3 和 curl。

```sh
git clone https://github.com/postor/looped-qwen3.8-lily.git
cd looped-qwen3.8-lily
cargo build --release --locked --bin lily

# 默认只下载约 281 MB 配套包，支持 .part 续传和校验。
python3 tools/looped/download_assets.py --component companion

# 没有现成 Lily 基座时，才需要下载约 106.9 GB。
python3 tools/looped/download_assets.py --component base --plan
python3 tools/looped/download_assets.py --component base

tools/looped/run.sh
```

已有基座时跳过下载，直接复用：

```sh
LILY_MODEL=/path/to/Qwen3.8-Flash-Next-lily-q4-xl tools/looped/run.sh
```

启动默认 T=2、abliteration λ=1.5、MTP 关闭、单请求解码、262144 上下文、8G 会话缓存。服务在前台运行，不安装后台服务，也不修改客户端。API 地址：`http://127.0.0.1:8000/v1`。

```sh
# T=3 使用同一权重，不需要转换。
LILY_LOOP_PASSES=3 tools/looped/run.sh

# 只启用循环。
LILY_LOOP_ABLITERATION=0 tools/looped/run.sh

# 原版 48 层路径，绕过全部循环适配器与投影。
LILY_LOOP_PASSES=1 LILY_LOOP_ABLITERATION=0 tools/looped/run.sh
```

切换前先停止旧进程，避免同时加载两份大模型。T=1 对照仍关闭 MTP，比较速度时必须对齐 MTP、缓存和上下文等条件。更高 T 不保证质量更好；此移植的使用记录主要覆盖 T=2、T=3。

## 配套权重

1. [Lily q4-xl 基座](https://huggingface.co/fabiogreter/Qwen3.8-Flash-Next-lily-q4-xl)：单独下载，原权重直接复用。
2. [Lily 配套包](https://huggingface.co/postor/Looped-Qwen3.8-Flash-Next-Lily-Adapters)：原始 slider 适配器、原始元数据、方向配置及来源/许可/校验文件。
3. T=2、T=3 共用同一适配器，不需要合并基座或重复下载 107 GB。

本引擎读取 Lily 专用格式，不能直接换成 MLX、NVIDIA FP4 或 GGUF。配套包中的 `abliteration_config.json` 不能覆盖基座的 `config.json`。

`assets.lock.json` 固定 revision、大小与哈希。下载器复用已校验文件，中断后续传 `.part`，校验成功才改成正式文件名。也可使用镜像：

```sh
HF_ENDPOINT=https://hf-mirror.com python3 tools/looped/download_assets.py --component companion
python3 tools/looped/download_assets.py --component companion --verify-only
```

## 真实日志观测

发布时没有新增测速请求，只汇总已有 M5 Max 128 GB 日志。T=3 共 200 次请求，其中 170 次输出不少于 128 token：生成中位数 **28.75 token/s**，按生成总量/耗时加权约 **27.23 token/s**；输入长度 7,545–235,095 token，168 次复用了缓存。

T=2 只有 5 次较长输出，中位数 40.4 token/s；输入和上下文不同，不能据此计算 T=3 的因果降速比例。235K 缓存请求也不等同于无缓存 256K 测试。详见[验证记录](docs/looped/VALIDATION.md)。

```sh
# 只读日志，不发送请求。
python3 tools/looped/summarize_logs.py /path/to/server.log --min-generated 128
```

## 致谢与许可

感谢 [Fabio Greter](https://github.com/fabiogreter/lily-qwen3.8-flash-next)、[Perplexity Lily](https://github.com/perplexityai/pplx-garden/tree/main/lily)、[sliderforthewin](https://huggingface.co/sliderforthewin/Looped-Qwen3.8-Flash-Next)、[Jason Titus](https://github.com/jasontitus/loopedqwen-next)、[alesha-pro](https://huggingface.co/alesha-pro/Looped-Qwen3.8-Flash-Next)、[AikoKiss 的 Looped FP4 Abliterated r2](https://huggingface.co/AikoKiss/Looped-Qwen3.8-Flash-Next-FP4-Abliterated-r2)、[lesj0610 的投影实现](https://github.com/lesj0610/fp4local-abliterated)与[方向配置](https://huggingface.co/lesj0610/Qwen3.8-Flash-Next-FP4-Local-Abliterated)、[windowsxp811203](https://huggingface.co/windowsxp811203/Qwen3.8-Flash-Next-Abliterated)，以及 Qwen、Apple/MLX 社区。

本版实际使用 slider 适配器，没有使用 Aiko 适配器或 FP4 权重。上游质量分数和速度不能当作本移植的测量结果。

引擎代码保留 Apache-2.0，循环适配器保留 MIT，基座和方向来源配置各自保留模型许可。见 [LICENSE](LICENSE)、[NOTICE](NOTICE)、[第三方说明](third_party/README.md)及 HF 模型卡。
