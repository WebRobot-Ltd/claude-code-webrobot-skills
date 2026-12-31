---
name: "webrobot-fine-tuning"
description: "Fine-tune an open-weight model (LoRA, QLoRA or full) on a WebRobot dataset or job output with a `kind: FineTuning` manifest, check the cost ceiling, start it only after the user confirms, follow training and evaluation (base vs adapter), and serve the result behind the OpenAI-compatible LLM gateway. Also music-style LoRA on ACE-Step. Use when the user wants to train, evaluate or serve a custom model on their data."
argument-hint: "[what to train on, e.g. \"classify the genre of the books from job 812\"]"
user-invocable: true
---

# Fine-tuning and serving open-weight models

A `kind: FineTuning` document is applied with `manifestApply` (alone or in the same manifest as the Project/Pipeline/Job that produces its data, see `webrobot-pipeline`). The platform runs the chain **ETL → examples → training → evaluation** on rented GPUs, one pod per stage, deleted when the stage ends.

## Tools

| Purpose | Tool |
|---|---|
| Dry-run + cost ceiling | `manifestValidate` (`yaml`) |
| Register (does NOT start) | `manifestApply` (`yaml`) → `{id, ceilingUsd, payer, ceilingCredits}` |
| Start (spends money) | `fineTuningStart` (`id`) |
| Follow | `fineTuningStatus` (`id`), `fineTuningList` (`limit`) |
| Cancel | `fineTuningCancel` (`id`) |
| Serve a model / adapter | `llmGatewayServe` (`model`, `gpu`, `hours`, `adapter`, `name`, …) |
| Served models | `llmGatewayDeployments` |
| Stop serving | `llmGatewayStop` (`execution_id`) |
| Token usage and pod cost | `llmGatewayUsage` (`hours`) |

`organization_id` is only for super admins; normal keys act on their own organization.

## Manifest

```yaml
apiVersion: webrobot.eu/v1
kind: FineTuning
metadata:
  name: book-genre-classifier
  description: Genre of a book from its title and description
spec:
  data:
    job: ref:books-job        # or a job id; alternative: dataset: <dataset id>
    run: auto                 # auto = run the ETL only if it has no output yet | always | never
  examples:                   # one training example per row; {column} placeholders must exist in the dataset
    prompt: "Classify the genre of this book. Answer with the genre only.\nTitle: {title}\nDescription: {description}"
    response: "{category}"    # OR teacher: {model, instruction, maxTokens, temperature} to have an LLM write the answers
    validation: 0.1           # share held out for the evaluation
    maxRows: 5000             # optional; system: optional system prompt
  model:
    base: Qwen/Qwen3-0.6B     # Hugging Face id of an open-weight model
    method: lora              # lora | qlora | full
    r: 16
    alpha: 32
    epochs: 3                 # optional learningRate, batchSize, maxExamples
  compute:
    engine: runpod
    gpu: ["NVIDIA RTX A5000", "NVIDIA RTX 4000 Ada Generation", "NVIDIA RTX A4000"]   # tried in order when out of stock
    hours: 0.5                # hard cap per stage; the cost ceiling is computed from it
    # credential: <RunPod credential id>  (only for organizations that pay RunPod directly)
  evaluate: true              # base model vs adapter on the validation split (exact match, F1)
```

Check column names with `getDatasetFields` before writing the placeholders; `manifestValidate` warns when a placeholder is missing.

**GPU ids must be exact** (others are rejected): `NVIDIA RTX 2000 Ada Generation` (16 GB), `NVIDIA RTX A4000` (16 GB), `NVIDIA RTX A4500` (20 GB), `NVIDIA RTX A5000` (24 GB), `NVIDIA RTX 4000 Ada Generation` (20 GB), `NVIDIA GeForce RTX 3090` (24 GB), `NVIDIA A40` (48 GB), `NVIDIA L4` (24 GB), `NVIDIA RTX A6000` (48 GB), `NVIDIA GeForce RTX 4090` (24 GB), `NVIDIA L40S` (48 GB), `NVIDIA A100 80GB PCIe`, `NVIDIA H100 80GB HBM3`. Note `GeForce` in the 3090/4090 ids. Stock changes by the minute: list 3-5 GPUs, cheapest first, a 4090 last as fallback. A 0.6-4B model fits 16 GB.

## Workflow

1. `manifestValidate` → show the user the **cost ceiling** (`ceilingUsd`, `ceilingCredits`) and the payer it returns. Never quote your own estimate.
2. `manifestApply` → `id`. Applying starts nothing.
3. Only after the user confirms the spend: `fineTuningStart(id)`. Organizations on credits are refused if the balance does not cover the ceiling; organizations that pay RunPod directly need `compute.credential`.
4. Poll `fineTuningStatus(id)` (the platform advances it by itself; do not restart it): `pending` → `etl` → `preparing` → `training` → `evaluating` → `completed` | `failed` | `cancelled`. `metrics.preparation` has the example counts, `metrics.training` the loss before/after and the adapter path (`output`), `metrics.evaluation` the base vs adapter scores; `metrics.waitingForGpu` while no GPU is free.
5. Report the evaluation honestly: if the adapter does not beat the base model, say so.
6. `fineTuningCancel(id)` stops it; time already used is charged.

## Music fine-tuning (`model.type: music`)

A LoRA of the open-weight music model **ACE-Step 1.5** (`ACE-Music/Ace-Step1.5`, MIT) that learns a style from recordings.

- **Data:** the dataset needs the audio file of each row in the organization's storage, written by the ETL stage `downloadMedia` (adds `media_path` + `media_status`; `ok`/`exists` = usable). Use ONLY public-domain, CC0 or CC BY recordings, keep licence and author per row, never commercial or protected artists. Add descriptive columns (form, instruments, tempo): they become each clip's caption.
- **Manifest:**
```yaml
kind: FineTuning
metadata: {name: classical-style}
spec:
  data: {job: 1534, run: never}
  examples:
    audio: media_path
    caption: "Classical-era {form}, {instruments}, {tempo}, instrumental"
    clipSeconds: 60
    maxRows: 64
    prompts:                  # 3-6 captions for the listening test
      - "Classical-era piano sonata, solo piano, bright allegro, instrumental"
  model: {base: ACE-Music/Ace-Step1.5, type: music, method: lora, r: 64, epochs: 100, listenSeconds: 30}
  compute: {engine: runpod, gpu: ["NVIDIA GeForce RTX 4090", "NVIDIA RTX A5000", "NVIDIA GeForce RTX 3090"], hours: 1.5}
  evaluate: true
```
- 30-60 clips → 100-150 epochs. Old noisy recordings teach the noise too.
- **Evaluation = listening:** `fineTuningStatus` → `metrics.evaluation.audio[]` with `{prompt, seed, base, adapter, baseUrl, adapterUrl}`; the URLs are valid one hour: give them to the user to compare.

## Serving the result

`llmGatewayServe` runs the model with vLLM on a GPU pod behind an OpenAI-compatible gateway (chat/completions with streaming and tool calls) until `hours`, then the pod deletes itself.

- **Spends money:** tell the user the GPU's hourly price × `hours` and get their OK first.
- `model`: the base model's Hugging Face id; `adapter`: the adapter path from `fineTuningStatus` → `metrics.training.output`, served as `name` next to the base model; `gpu`: an exact GPU id as above.
- `llmGatewayDeployments` shows `model`, `ready` (false while loading, typically 3-10 min), `stopsAt`, `costPerHr` and the `gateway` base URL for clients.
- `llmGatewayUsage` reports tokens, requests, latency and the serve pods' cost, to compare an own pod with per-token pricing.
- `llmGatewayStop(execution_id)` stops it now.
- **On the user's own computer**: `llmGatewayServe` with `provider: "local"` and only `model` (and `name`) runs the model on their NVIDIA card: no GPU cost, no `gpu` or `hours`, on until `llmGatewayStop`. It needs a connected computer with the **Local AI image** (KVM or Proxmox; not VirtualBox, VMware or Hyper-V), from Infrastructure > Local Computers. The other images run Spark and agents, which call models elsewhere. The first start downloads the model and can take half an hour. In preview.
- `mode: "serverless"` (RunPod) keeps no GPU on while idle; the default `dedicated` is a pod until `hours`.
