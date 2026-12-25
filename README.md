# Bonsai 2.5 27B — Blackwell-Optimized Docker Setup

Production-ready Docker Compose setup for serving **Bonsai 2.5 27B** (ternary **PTQ1\_0** + MTP draft head) with the PrismML llama.cpp fork. Tuned for **NVIDIA Blackwell** GPUs (`sm\_120a`) with 16 GB VRAM and validated in long-running agentic sessions (Goose).

This is the successor to [`local-llama-bonsai-pq2`](https://github.com/Halt-Art/local-llama-bonsai-pq2). The original stack proved that a 27B-class ternary model can run long agentic sessions on 12 GB VRAM (RTX 3060, 65K context, \~25 t/s). This rebuild keeps that proven foundation — the Docker Compose workflow, the agentic chat template and the whole Goose compatibility layer — but adapts the runtime for Blackwell, moves to Bonsai 2.5, and strips out configuration that is no longer relevant.

## Why this repository exists

* **Blackwell is a different hardware profile.** Consumer RTX 50xx is compute capability 12.0 and needs a CUDA 12.8+ build with arch-specific kernels. The Ampere-tuned image (CUDA 12.4, `CUDA\_ARCH=86`) leaves performance on the table — or does not run at all.
* **Bonsai 2.5 is a much stronger agent at the same size.** FP16-level tool calling (77.2 vs 77.7) and 90% of FP16 agentic coding, up from 63% for Bonsai 2. The `PTQ1\_0` packing is the fastest decode on every NVIDIA GPU measured, and the MTP variants add a draft head for speculative decoding.
* **Less moving parts.** The embedding sidecar and the runtime template download were removed; the chat template is now vendored in the repo and baked into the image. Startup is faster, reproducible and works offline.

Everything that was already proven — Goose prompt overrides, `CHAT\_KWARGS`, single-slot policy, context-shift protection — is carried over **unchanged**.

## 🚀 Features

* **Ternary PTQ1\_0 quantization + MTP draft head** — 6.23 GB file, 27B-class reasoning, fastest packing on CUDA
* **MTP speculative decoding** (`--spec-type draft-mtp`), draft head fully resident on the GPU (`--spec-draft-ngl 999`)
* **192K token context window** (196,608) with Q4\_0 KV-cache, fits in 16 GB VRAM alongside the draft head
* **Agentic Jinja chat template** (Moore2877/Qwen-Fixed-Chat-Templates-llamacpp) with XML tool calls, reasoning-effort steering, loop detection and skill/todo kwargs — vendored in the repository, no runtime download
* **Vendor-recommended sampler defaults** for Bonsai 2.5: no repetition penalties, `min\_p=0`, `top\_k=20`
* **Automated bootstrap**: model GGUF is downloaded from Hugging Face into a shared Docker volume on first start, with size validation and an offline mode
* **Optional vision**: the `mmproj` projector is downloaded and wired in only when `LOAD\_VISION=1`
* **Single inference slot** (`--parallel 1`) with `--context-shift` and `--keep 8192` for long agent loops
* **OpenAI-compatible API** on `:8080`, plus `/metrics` for scraping

## 📋 Requirements

* **GPU**: NVIDIA Blackwell, compute capability 12.0 (`sm\_120a`) — RTX 50xx / RTX PRO Blackwell
* **VRAM**: 16 GB for the shipped profile (192K context + MTP)
* **CUDA**: 12.8 container runtime; the host driver must support CUDA 12.8 (tested with 576.02)
* **Docker**: Docker Desktop with WSL2 GPU support / NVIDIA Container Toolkit
* **Disk**: \~20 GB free (build layers + the 6.23 GB GGUF)

> \*\*Other architectures\*\*: the shipped `CUDA\_ARCH=120a-real` emits a cubin for `sm\_120a` only — it will not run on other GPUs. For Ampere/Ada set `CUDA\_ARCH=86` / `89` (CUDA 12.8 covers them all) and lower `CTX\_SIZE`; the 12 GB profile is what the \[previous repository](https://github.com/Halt-Art/local-llama-bonsai-pq2) was tuned for.

### Tested Configuration

|Component|Specification|
|-|-|
|GPU|NVIDIA RTX 5070 Ti 16 GB|
|Driver|576.02|
|CUDA|12.9 host / 12.8.1 container|
|OS|Windows 10 Pro 22H2 (10.0.19045), Docker Desktop|
|RAM|32 GB|
|Context|196,608 tokens (192K), Q4\_0 K/V|
|Inference Speed|\~90–160 t/s decode (MTP on)|
|Agent client|Goose on a separate Windows 11 laptop, OpenAI-compatible API over LAN|

Average generation throughput in tokens/s

```
# HELP llamacpp:predicted_tokens_seconds Average generation throughput in tokens/s
# TYPE llamacpp:predicted_tokens_seconds gauge
llamacpp:predicted_tokens_seconds 116.442
```

Roughly **4–6× the \~25 t/s** of the previous stack. This is not a like-for-like comparison — the GPU changed as well; the gain is the hardware, the `PTQ1\_0` kernels and MTP together. The rest of the host setup is unchanged.

## 🔄 What changed vs `local-llama-bonsai-pq2`

### Runtime and build

|Item|Previous|This repo|Why|
|-|-|-|-|
|CUDA runtime|`12.4.1`|`12.8.1`|Blackwell `sm\_120` requires CUDA 12.8+|
|`CUDA\_ARCH`|`86`|`120a-real`|Arch-specific Blackwell cubin, real-only (no PTX JIT at startup)|
|Fork ref|`prism` (floating branch)|`prism-b12220-41c86f7` (pinned tag)|Reproducible builds; the ref is a tested release|
|Web UI|built by default|`-DLLAMA\_BUILD\_UI=OFF`, `-DLLAMA\_USE\_PREBUILT\_UI=OFF`, `build/tools/ui/dist` removed|No node/npm fetch during the build; server-only image|
|CMake|distro package|`pip install "cmake>=3.30"` + Ninja|Newer CMake required by the current fork|
|Entrypoint|`llama-server` binary directly|`scripts/docker-entrypoint.sh`|Appends `--mmproj` only when vision is enabled, fails fast if the file is missing|
|Image tag|`local/prism-llama.cpp:server-cuda-pq2`|`local/prism-llama.cpp:server-cuda-bonsai25`|Side-by-side with the old image|
|Project / container|`local-llama-bonsai-pq2` / `llama-server-pq2`|`local-llama-bonsai-pq2-v2` / `llama-server-pq2-v2`|Both stacks can coexist (use different `API\_PORT` to run them at once)|

### Model and decoding

|Item|Previous|This repo|
|-|-|-|
|Model|Bonsai 2 27B `PQ2\_0` (\~7.2 GB)|Bonsai 2.5 27B `PTQ1\_0-mtp` (6.23 GB, draft head included)|
|HF repo / file|`prism-ml/Ternary-Bonsai-2-27B-gguf`|`prism-ml/Ternary-Bonsai-2.5-27B-GGUF` / `Ternary-Bonsai-2.5-27B-PTQ1\_0-mtp.gguf`|
|Alias|`bonsai-2-27b`|`bonsai-2.5-27b`|
|Speculative decoding|none|`--spec-type draft-mtp --spec-draft-n-min 0 --spec-draft-n-max 2 --spec-draft-p-min 0.1 --spec-draft-ngl 999`|
|Context|65,536|196,608 (the model supports 262,144 natively)|
|Batch / ubatch|2048 / 256|512 / 128|
|Sampler|temp 0.4, top\_k 0, min\_p 0.05, presence 0.1, repeat 1.05, freq 0.25|temp 0.7, top\_k 20, min\_p 0.0, presence 0.0, repeat 1.0, freq 0.0|

**MTP notes.** PrismML's CUDA preset for datacenter and Blackwell cards uses 3 drafts at `p\_min 0.1`; this stack ships **2** (`SPEC\_N\_MAX=2`) to keep the compute buffers inside 16 GB at a 192K context — try `3` if you have headroom. Drafting speeds up decode but **slows prefill** in released builds, so for long prompts with short answers drop the drafting flags. `--spec-draft-ngl 999` keeps the head entirely on the GPU.

**Sampler notes.** The anti-repetition stack of the previous repo is gone on purpose: PrismML recommends no presence/repetition penalty for Bonsai 2.5 in thinking mode, and `--min-p 0` explicitly overrides llama.cpp's default of 0.05. `TEMPERATURE=0.7` is slightly cooler than the model card's 1.0 — set it to `1.0` to match the published benchmarks. Bonsai 2.5 supports `xhigh` (default) and `medium` reasoning effort; `low` is not supported and behaves like `xhigh`, so the kwargs keep `medium` pinned.

**Batch notes.** 512/128 trades a little prefill throughput for smaller compute buffers — that is what makes 192K of Q4\_0 KV cache plus the draft head fit into 16 GB.

### Bootstrap and chat template

|Item|Previous|This repo|
|-|-|-|
|Chat template|`init-template` service, curl from HF at every first start (with Cloudflare/HTML fallbacks)|Vendored at `templates/chat\_template.jinja`, `COPY templates/ /app/templates/` at build time|
|Template provenance|none|`templates/SOURCE.md`: upstream commit, version, SHA256, license|
|Template update|re-run the init container|`python scripts/update-template.py` + rebuild `llama-server` (CUDA layers are cached)|
|Init image|`python:3.11-slim`, `pip install huggingface\_hub` on every run|Prebuilt `local/prism-llama-init:py311-hf`|
|Offline start|not supported|`HF\_HUB\_OFFLINE=1` after the first successful download|
|Integrity|size check on the main file|Size checks on both files, atomic tmp → dest move, explicit fatal errors|
|Vision|`LOAD\_VISION` env only|`LOAD\_VISION=0` by default; `init-models` fetches `mmproj-Q8\_0` (0.63 GB) and the entrypoint adds `--mmproj` only when enabled|

The vendored template is `qwen3.8-llamacpp-agentic-v20.1`, upstream commit `087f107e`, 54,479 bytes — see `templates/SOURCE.md` for the full SHA256. **The running container never contacts huggingface.co for the template.**

### Removed

* `ollama-embed` and `pull-support` services, the `ollama\_pq2\_data` volume and port `11435`
* `OLLAMA\_PORT`, `OLLAMA\_NUM\_GPU`, `EMBED\_MODEL`
* `init-template` service and `TEMPLATE\_REPO` / `TEMPLATE\_REF` / `TEMPLATE\_FILE`

If you need local embeddings for RAG, run Ollama separately or keep the old stack for that role — this repository is now a single-purpose inference server.

### Unchanged (carried over as-is)

* External volume **`local-llama-bonsai2\_llama\_models`** — same name, so an existing download volume is reused; the two models have different file names and coexist
* API port `8080`, `--parallel 1`, `--threads 8`, `--flash-attn on`, `q4\_0` K/V cache
* `--predict 16384`, `--context-shift`, `--keep 8192`, `--metrics`, `--reasoning-budget 8192`, `--jinja`
* `CHAT\_KWARGS` — byte-identical to the previous repository
* Goose prompt overrides `system.md` / `compaction.md` — byte-identical
* Healthcheck, GPU reservation, `restart: unless-stopped`, `depends\_on: init-models`

## 📁 Repository layout

```
.env                                  # all tunables: build, model, context, sampling, MTP, kwargs
docker-compose-pq2.yml                # llama-server + init-models (inline Dockerfiles)
scripts/
  docker-entrypoint.sh                # execs llama-server, adds --mmproj when LOAD\_VISION=1
  update-template.py                  # manual refresh of the vendored chat template + SOURCE.md
templates/
  chat\_template.jinja                 # vendored agentic template, baked into the image
  SOURCE.md                           # upstream commit, version, SHA256, license
Block/goose/config/prompts/
  system.md                           # Goose system prompt override (Windows/cmd.exe)
  compaction.md                       # structured JSON compaction prompt
```

## ⚡ Quick Start

### 1\. Clone the repository

```bash
git clone https://github.com/Halt-Art/local-llama-Bonsai2.5-Blackwell.git
cd local-llama-Bonsai2.5-Blackwell
```

### 2\. Create the volume

The model volume is external and shared with the previous stack:

```bash
docker volume create local-llama-bonsai2\_llama\_models
```

### 3\. Build the Docker image

The image is built locally from the PrismML llama.cpp fork with custom ternary CUDA kernels, compiled for `sm\_120a` against CUDA 12.8:

```bash
docker compose -f docker-compose-pq2.yml --env-file .env build llama-server
```

### 4\. Bootstrap the model

The init service downloads the GGUF (\~6.23 GB, MTP head included) from Hugging Face into the shared Docker volume:

```bash
docker compose -f docker-compose-pq2.yml --env-file .env run --rm init-models
```

After the first successful download you can set `HF\_HUB\_OFFLINE=1` in `.env` — the container will start without touching the network.

### 5\. Start the server

```bash
docker compose -f docker-compose-pq2.yml --env-file .env up -d llama-server
```

### 6\. Verify after launch

Check container states (`llama-server-pq2-v2` healthy, init container exited 0):

```bash
docker compose -f docker-compose-pq2.yml ps
```

API health-check:

```bash
curl http://localhost:8080/v1/models
```

Verify the flags the server actually received:

```bash
docker exec llama-server-pq2-v2 sh -c "tr '\0' '\n' < /proc/1/cmdline"
```

Watch logs in real time:

```bash
docker logs -f llama-server-pq2-v2
```

### 7\. An optional step to perform if you have changed the launch parameters

```bash
docker compose -f docker-compose-pq2.yml down
docker compose -f docker-compose-pq2.yml up -d
```

### Optional: enable vision

Set `LOAD\_VISION=1` in `.env`, re-run `init-models` (it fetches `Ternary-Bonsai-2.5-27B-mmproj-Q8\_0.gguf`, 0.63 GB) and restart the server. The entrypoint adds `--mmproj` automatically and refuses to start if the projector is missing. Vision costs extra VRAM — lower `CTX\_SIZE` if you enable it.

### Optional: refresh the chat template

```bash
python scripts/update-template.py            # latest main, or --ref <commit>
docker compose -f docker-compose-pq2.yml --env-file .env build llama-server
docker compose -f docker-compose-pq2.yml --env-file .env up -d llama-server
```

The script resolves the ref to an immutable commit, verifies the response really is a Jinja template and rewrites `templates/SOURCE.md`. Only the last image layers are rebuilt.

### Tuning knobs

|Variable|Default|Effect|
|-|-|-|
|`CTX\_SIZE`|`196608`|First thing to lower on OOM; 192K is the safe maximum for 16 GB with MTP on the GPU|
|`SPEC\_N\_MAX`|`2`|Drafts per pass; `3` matches the vendor preset, `0` effectively disables drafting|
|`SPEC\_P\_MIN`|`0.1`|Draft probability cut-off; `0` drafts unconditionally (the RTX 4090 preset)|
|`BATCH\_SIZE` / `UBATCH\_SIZE`|`512` / `128`|Prefill throughput vs compute-buffer size|
|`CUDA\_ARCH`|`120a-real`|Must match your GPU; `86` Ampere, `89` Ada, `120a-real` Blackwell|
|`LOAD\_VISION`|`0`|`1` downloads and loads the mmproj projector|
|`HF\_HUB\_OFFLINE`|`0`|`1` forbids any download; startup fails if a file is missing|

## 🧠 Agent Harness Compatibility

* ✅ Validated in multi-hour agentic sessions with **Goose** — MCP extensions, long agent loops, context compression, skill library
* ✅ **Any OpenAI-compatible client** (`http://127.0.0.1:8080/v1`), but first remove the five Goose-only keys below

**Important:** your agent harness must trigger context compression before the window fills. Recommended threshold: 65% of `CTX\_SIZE` (127,795 tokens at 196,608).

```
ctx ≥ compression\_ratio\_threshold × ctx + max\_tool\_response\_chars + n\_predict

196608 ≥ 127795 (0.65) + 6000 + 16384 = 150179   ✔
```

The 192K window leaves 46,429 tokens of headroom at 0.65, so the threshold can be raised — the arithmetic ceiling with these kwargs is \~0.88. Keeping 0.65 is the tested, conservative setting.

### Goose Compatibility

#### Prompts

Copy the overrides from this repository into the Goose config directory (Windows example):

```
"%APPDATA%\\Block\\goose\\config\\prompts"
```

Or paste them in Goose Desktop → Settings → Prompts → Edit (system.md, compaction.md). Enable the Todo extension under Settings → Extensions. Start a new session — templates are read at session start and override the built-ins permanently.

**system.md** — what changed and why (required Goose Desktop Windows):

Windows client only: the prompts assume cmd.exe.

|Change|Why|
|-|-|
|MOIM passthrough block (`moim\_system\_prompt\_block`)|Without it the todo extension stores notes the model never sees again|
|cmd.exe command cookbook, `\&\&` for dependent steps, `findstr` fallback|The default prompt gives no shell guidance; broken placeholders and PowerShell syntax waste turns|
|Working state protocol (`plan.md`)|Durable task state; after compaction the agent resumes instead of re-exploring the project|
|Safety rules, no subagent delegation|PID-only kills (a broad `taskkill` kills Goose's own extension servers); one inference slot|
|Static rules first, dynamic blocks last|Keeps the cached prompt prefix stable|

**compaction.md** — structured JSON summary that keeps file paths, commands and unresolved errors verbatim, the checklist state, and the location of plan.md with the next action. Stock summarisation drops exactly the details needed to continue.

#### Tools

**CHAT\_KWARGS**

Goose exposes tools as extension\_\_tool, and the template matches names exactly — upstream defaults do not recognise Goose, so several agent layers stay silently disabled. The shipped .env sets:

|kwarg|Value|Why|
|-|-|-|
|`todo\_tools`|`todo\_write todo\_\_todo\_write …`|Goose's actual tool names; otherwise todo-aware layers never fire|
|`todo\_nudge\_after`|`0`|Goose's todo extension forbids re-verifying completed items; template reconciliation would contradict it. Durability comes from `plan.md` + MOIM|
|`mutating\_tools`|`write edit developer\_\_write …`|Goose write tools exempt from loop detection. `shell` is deliberately excluded — repeated identical shell output is the real stuck signal|
|`read\_tools`|`tree developer\_\_tree …`|Read tools exempt from content-based failure markers|
|`warn\_vanished\_tools`|`false`|Goose toggles extensions per request; the "tool server died" note would be a false positive|
|`enable\_skill\_routing`|`false`|No skill catalog here; removes routing instructions from every prompt|
|`skill\_loader\_tools`|`load summon\_\_load …`|Goose ≥ 1.25 loads skills via Summon; kept for future use|
|`max\_tool\_arg\_chars`|`8000`|Raised from 3000 — over-truncated write arguments force re-reads of files just written|
|`max\_tool\_response\_chars`|`6000`|Bounds the cost of a single command|
|`long\_run\_nudge\_after`|`32`|Earlier closeout checkpoint, sized for single-slot throughput|
|`tool\_call\_format` / `reasoning\_effort`|`xml` / `medium`|Pinned: XML keeps grammar enforcement, `medium` avoids reasoning blowup and truncation|

Three rules when editing: keep everything in one JSON object (a second flag overrides, not merges); set kwargs on the server command line (some harnesses drop client-side values); mutating\_tools and read\_tools replace the upstream lists — extend them when adding MCP extensions.

#### Goose-only kwargs

These five keys are tuned for Goose and **degrade other harnesses**. Remove them from `CHAT\_KWARGS` to fall back to the template's cross-harness defaults.

|kwarg|Value here|Effect on other harnesses|
|-|-|-|
|`mutating\_tools`|`write edit developer\_\_write developer\_\_edit todo\_write todo\_\_todo\_write`|**Replaces** the upstream \~55-name union. Other harnesses' write tools lose their no-progress exemption → false loop warnings on productive writes|
|`read\_tools`|`tree developer\_\_tree read read\_file view`|**Replaces** the upstream \~30-name union. Other harnesses' read tools lose the failure-marker exemption → error-shaped file content misread as tool failure|
|`warn\_vanished\_tools`|`false`|Silences the dead-MCP-server note. Needed for Goose (it toggles extensions per request), but harnesses with a static tool list lose a real diagnostic|
|`enable\_skill\_routing`|`false`|Turns off skill routing. Harnesses that publish a skill catalog (e.g. OpenCode) stop loading skills|
|`todo\_nudge\_after`|`0`|Disables plan reconciliation. Matches Goose's lightweight todo notes, but disables useful checkpoints elsewhere|

Everything else in `CHAT\_KWARGS` is portable: `todo\_tools` and `skill\_loader\_tools` keep the upstream names and only add Goose's, so they are inert elsewhere; the remaining keys are harness-neutral.

## 📖 Upstream Projects

* [Bonsai 2.5 27B (GGUF)](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF) — ternary 27B agentic model by Prism ML, PTQ1\_0 packing with the MTP draft head
* [PrismML llama.cpp fork](https://github.com/PrismML-Eng/llama.cpp) — custom ternary hybrid-attention CUDA kernels and MTP speculative decoding (pinned tag `prism-b12220-41c86f7`)
* [Bonsai-demo](https://github.com/PrismML-Eng/Bonsai-demo) — PrismML's tested setups and run scripts; the source of truth for flags as the kernels evolve
* [MTP CUDA presets](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/blob/main/presets/llama.cpp/mtp-cuda.json) — vendor draft settings per device class
* [Qwen Fixed Chat Templates](https://huggingface.co/Moore2877/Qwen-Fixed-Chat-Templates-llamacpp) — agentic Jinja template with loop detection and skill routing
* [local-llama-bonsai-pq2](https://github.com/Halt-Art/local-llama-bonsai-pq2) — the predecessor stack for Ampere / 12 GB VRAM

## 📄 License

This project is licensed under the Apache License 2.0 - see the LICENSE file for details.

### Component Licenses

This project includes the following components under their respective licenses:

* Bonsai 2.5 27B by Prism ML - Apache 2.0
* llama.cpp fork by PrismML-Eng - MIT License
* Qwen Chat Template by Moore2877 - Apache 2.0 (base: froggeric/Qwen-Fixed-Chat-Templates v21.3; agentic layer: Moore2877)

