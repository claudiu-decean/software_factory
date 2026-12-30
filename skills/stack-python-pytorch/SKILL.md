---
name: stack-python-pytorch
description: >-
  PyTorch practices for training and serving models: installing CPU, CUDA,
  ROCm, or Apple MPS wheels with uv, reproducibility and determinism, data
  loading, training loops with mixed precision, checkpointing, testing
  models in CPU-only CI, torch.compile and profiling, DDP/FSDP basics,
  safe serialization (weights_only, safetensors), and export via torch.export
  or ONNX. Use when a Python project uses PyTorch or torchvision, trains or
  fine-tunes a model, or serves one. Load together with stack-python.
license: MIT
metadata:
  phase: stack
  version: 1.0.0
  stack: python
  framework: pytorch
  sources: [https://pytorch.org/get-started/locally/, https://docs.astral.sh/uv/guides/integration/pytorch/, https://docs.pytorch.org/docs/stable/notes/randomness.html, https://docs.pytorch.org/docs/stable/data.html, https://docs.pytorch.org/docs/stable/amp.html, https://docs.pytorch.org/docs/stable/generated/torch.load.html, https://docs.pytorch.org/docs/stable/torch.compiler.html, https://docs.pytorch.org/docs/stable/profiler.html, https://docs.pytorch.org/docs/stable/notes/ddp.html, https://docs.pytorch.org/docs/stable/export.html, https://docs.pytorch.org/docs/stable/onnx.html, https://pytorch.org/blog/pytorch-2-11-release-blog/]
  verified: 2026-12-30
  next: [build-implement-tdd, verify-performance-review]
---

# PyTorch (on the python stack)

> **Current as of 2026-12-30:** PyTorch 2.x ships about every two months
> (the cadence went from quarterly to bimonthly in 2026). Since 2.11,
> `pip install torch` from PyPI on Linux pulls **CUDA 13.0** wheels by
> default. **TorchScript is deprecated** (since 2.10); use `torch.export`.
> Check the release notes in `sources` before pinning a version.

## When to use / when not
- Use: model code, training or fine-tuning, evaluation, inference services,
  or any package that imports `torch`.
- Not: classic ML on tabular data (scikit-learn or gradient boosting are
  simpler), or calling a hosted model API (plain stack-python).
- Always together with **stack-python**, which covers uv, ruff, mypy,
  pytest, and the rest of the stack.

## Environment and install
- **Pick the wheel per platform explicitly.** The default PyPI wheel is
  CUDA on Linux and CPU/MPS on macOS. CI and CPU-only servers should use the
  CPU index to avoid gigabytes of CUDA libraries. With uv
  (`pyproject.toml`):
  ```toml
  [[tool.uv.index]]
  name = "pytorch-cpu"
  url = "https://download.pytorch.org/whl/cpu"
  explicit = true

  [tool.uv.sources]
  torch = [{ index = "pytorch-cpu", marker = "sys_platform == 'linux'" }]
  ```
  For GPU deployments, add a second index (e.g. `.../whl/cu130` or a
  ROCm index) behind an extra or a separate lock, as in the uv PyTorch
  guide. **Commit `uv.lock`.**
- Pin `torch`, `torchvision`, and `torchaudio` to **matching** versions;
  mismatches fail at import.
- Select the device once:
  ```python
  device = torch.accelerator.current_accelerator() if torch.accelerator.is_available() else torch.device("cpu")
  ```
  (or check `torch.cuda.is_available()` / `torch.backends.mps.is_available()`).
  Pass `device` down; never hardcode `"cuda"` in library code.
- Apple MPS: some operators fall back to CPU or are missing. Set
  `PYTORCH_ENABLE_MPS_FALLBACK=1` only for development, never as a fix.

## Project layout
```
src/<pkg>/
  data.py        # Dataset classes, transforms, collate_fn
  model.py       # nn.Module definitions (no I/O, no device logic)
  train.py       # training loop, entry point: python -m <pkg>.train --config ...
  evaluate.py    # metrics; pure functions where possible
  export.py      # torch.export / ONNX
configs/         # YAML or TOML experiment configs (seed, lr, batch size, paths)
tests/unit/ tests/integration/
```
- Keep configuration out of code: one config object (a dataclass or
  pydantic model) per run, logged with the run.
- Large artifacts (datasets, checkpoints) never go in git. Use object
  storage, DVC, or the experiment tracker.

## Reproducibility
- Seed everything at startup: `random.seed`, `numpy.random.seed`, and
  `torch.manual_seed(seed)`, which also seeds CUDA. Log the seed.
- For bitwise-repeatable runs (debugging, tests):
  `torch.use_deterministic_algorithms(True)`,
  `torch.backends.cudnn.benchmark = False`, and the environment variable
  `CUBLAS_WORKSPACE_CONFIG=:4096:8` on CUDA. Determinism costs speed, so
  keep it off for production training unless you need it.
- DataLoader workers: pass a seeded `generator=torch.Generator().manual_seed(seed)`
  and a `worker_init_fn` that seeds numpy and random from
  `torch.initial_seed()`.
- Record the environment with each run: torch version, CUDA version, GPU
  model, git commit, and config.

## Data loading
- Use `Dataset` (map-style) or `IterableDataset` (streams), with
  `DataLoader(batch_size, shuffle=True for train, num_workers=N,
  pin_memory=True on CUDA, persistent_workers=True when N > 0)`.
- Move batches with `tensor.to(device, non_blocking=True)` (it needs pinned
  memory to overlap).
- Do augmentation and decoding in workers, not in the training loop. Keep
  `__getitem__` free of global state, because workers are separate
  processes.
- Validate data early: shapes, dtypes, label ranges, and NaNs. Write a
  `check_batch()` and call it in tests.

## Training loop
```python
model.train()
for batch in loader:
    x, y = batch[0].to(device, non_blocking=True), batch[1].to(device, non_blocking=True)
    optimizer.zero_grad(set_to_none=True)
    with torch.autocast(device_type=device.type, dtype=torch.bfloat16):
        loss = loss_fn(model(x), y)
    loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
    optimizer.step()
    scheduler.step()
```
- **Mixed precision:** use `torch.autocast` with **bfloat16** where the
  hardware supports it (no scaler needed). With float16, use
  `scaler = torch.amp.GradScaler(device.type)`, then
  `scaler.scale(loss).backward()`, `scaler.step(optimizer)`, and
  `scaler.update()`.
- **Evaluation:** `model.eval()` plus `torch.inference_mode()` (or
  `torch.no_grad()`). Forgetting `eval()` leaves dropout and batch norm in
  training mode.
- Call `.item()` only when logging (every N steps); it forces a GPU sync.
- Gradient accumulation: divide the loss by the number of accumulation
  steps, and step the optimizer every k batches.

## Checkpointing
- Save **state dicts**, not pickled modules:
  ```python
  torch.save({"model": model.state_dict(), "optimizer": optimizer.state_dict(),
              "scheduler": scheduler.state_dict(), "scaler": scaler.state_dict() if scaler else None,
              "epoch": epoch, "step": step, "config": asdict(cfg),
              "rng": {"torch": torch.get_rng_state(), "cuda": torch.cuda.get_rng_state_all()}}, tmp_path)
  os.replace(tmp_path, final_path)   # atomic: never leave a half-written checkpoint
  ```
- Load with `torch.load(path, map_location=device, weights_only=True)`
  (the default since 2.6). Restore the optimizer and scheduler too, or
  resumed runs diverge.
- Unwrap `torch.compile`, DDP, or FSDP modules before saving
  (`model._orig_mod` or `model.module`), or save with the distributed
  checkpoint API. Otherwise the keys get prefixes.
- Ship **inference weights** as `safetensors`, which is a safe format and
  supports zero-copy loading.

## Testing
CPU-only CI must run the suite. Mark GPU tests and skip them without a GPU:
`@pytest.mark.gpu` plus `pytest.mark.skipif(not torch.cuda.is_available(), ...)`.
- **Shape and dtype contracts:** run a tiny batch through `forward` and
  assert the output shape and dtype, and that it is finite
  (`torch.isfinite(out).all()`).
- **Overfit one batch:** with a tiny model and 1–8 samples, 50–200 steps
  must drive the loss near zero. This catches broken losses, labels, or
  detached graphs fast, and it is the single most valuable model test.
- **Gradients flow:** after `backward()`, every trainable parameter has a
  non-None, non-zero `grad`. Use `torch.autograd.gradcheck` (float64) for
  custom autograd functions.
- **Determinism:** with the seed and deterministic flags set, two runs of
  N steps give identical losses (`torch.testing.assert_close`).
- **Numerics:** compare against reference values with
  `torch.testing.assert_close(actual, expected, rtol=..., atol=...)`, not
  `==`.
- **Checkpoint round-trip:** save, load into a fresh model, and get
  identical outputs. Resuming mid-run continues the loss curve.
- **Export round-trip:** the exported program or ONNX output matches eager
  output within tolerance.
- **Data pipeline:** the Dataset returns the expected keys, shapes, and
  ranges, and the collate function handles ragged inputs.
- Integration (boundary ACs): an end-to-end tiny training run on a fixture
  dataset that writes a checkpoint and a metrics file, and an inference API
  test (see stack-python) on that checkpoint.
- Keep tests fast: tiny models (a handful of parameters), 2–8 samples,
  `torch.set_num_threads(1)` for stable CPU timing.
- See [references/testing-patterns.md](references/testing-patterns.md) for
  copy-ready fixtures.

## Performance
- **Profile before optimizing:** use `torch.profiler.profile(activities=[CPU, CUDA],
  schedule=..., on_trace_ready=tensorboard_trace_handler(...))`, and check
  whether the data loader or the GPU is the bottleneck.
- `model = torch.compile(model)` often gives large speedups. Expect a slow
  first step (compilation), and watch for recompiles caused by changing
  shapes (`TORCH_LOGS=recompiles`). Mark dynamic dimensions, or pad to
  fixed buckets.
- Enable TF32 on Ampere and newer GPUs: `torch.set_float32_matmul_precision("high")`.
- Use the largest batch that fits, `channels_last` for convolutional
  networks, and fused optimizers (`fused=True` on AdamW for CUDA).
- Memory: `torch.cuda.max_memory_allocated()` per step, activation
  checkpointing (`torch.utils.checkpoint`) for deep models, and no tensors
  kept alive in Python lists across steps.

## Distributed training
- Launch with `torchrun --nproc_per_node=<gpus> -m <pkg>.train`, and
  initialize with `torch.distributed.init_process_group()`.
- **DistributedDataParallel** (DDP) when the model fits on one GPU. Use
  **FSDP2** (`torch.distributed.fsdp.fully_shard`) when it does not.
- Use `DistributedSampler`, and call `sampler.set_epoch(epoch)` each epoch,
  or every epoch sees the same order.
- Only rank 0 logs, saves checkpoints, and writes files. Barrier before
  rank 0 reads anything the others produced.
- Test the distributed path on CPU with the `gloo` backend and
  `world_size=2` in an integration test.

## Security
- **`torch.load` unpickles, and that can execute code.** Keep
  `weights_only=True` (the default since 2.6). Never pass
  `weights_only=False` for files you did not produce. Prefer
  `safetensors` for anything downloaded.
- Treat model hubs like dependencies: pin the revision or commit hash, and
  avoid `trust_remote_code=True` unless the code has been reviewed.
- Inference services: validate input size and shape limits (a huge tensor
  is a denial of service), set request timeouts, and cap batch sizes.
- Training data can contain PII. Document where it lives, and never log
  raw samples.

## Serving and export
- **`torch.export.export(model, example_args, dynamic_shapes=...)`**
  produces an `ExportedProgram`. Save it with `torch.export.save`, and use
  it for AOTInductor or other runtimes. It **replaces TorchScript**
  (deprecated).
- **ONNX:** `torch.onnx.export(model, args, dynamo=True)`. Verify with
  onnxruntime against eager outputs.
- **Online inference:**
  - Use a stack-python web service (FastAPI) that loads the model once at
    startup, calls `model.eval()`, and runs under `torch.inference_mode()`.
    Batch requests when throughput matters.
  - For large language models, prefer a dedicated server (vLLM, Triton)
    over hand-rolled loops.
- Container: start from a CUDA runtime image only when GPUs are used.
  Otherwise use CPU wheels on `python:<ver>-slim`. Keep the model weights
  out of the image, or in a separate layer.

## Observability
- Log metrics every N steps (loss, learning rate, gradient norm,
  throughput, GPU memory) to an experiment tracker: TensorBoard
  (`torch.utils.tensorboard`), MLflow, or Weights & Biases. Include the
  config, seed, and git commit.
- Alert on NaN or Inf losses: check `torch.isfinite(loss)` and stop with a
  clear error. For debugging only, use
  `torch.autograd.set_detect_anomaly(True)`.
- In production inference, record latency per batch size, queue depth, and
  GPU utilization, in addition to stack-python's service metrics.

## Common mistakes
- Forgetting `model.eval()` and `inference_mode()` during evaluation.
- Not calling `optimizer.zero_grad()`, so gradients accumulate silently.
- Calling `.item()`, `.cpu()`, or `print(tensor)` inside the hot loop,
  which forces a GPU sync every step.
- Applying softmax before `CrossEntropyLoss`, which expects logits.
- In-place operations on tensors needed for backward (`x += …` on
  activations).
- Saving `torch.save(model)` (a pickled class) instead of the
  `state_dict`.
- Validation data leaking into training (shared augmentation or
  normalization statistics computed on the full dataset).
- DataLoader with `num_workers > 0` and unseeded randomness in
  `__getitem__`, so every worker produces the same "random" augmentations.
- Mismatched `torch` and `torchvision` versions, or a CUDA wheel installed
  on CPU-only CI.

## Definition of done
- [ ] stack-python's definition of done holds (lint, types, tests, lock)
- [ ] Wheel source explicit per platform; CPU wheels in CI; `uv.lock` committed
- [ ] Seeded, config-driven runs; config, seed, versions, and commit logged
- [ ] Tests: shapes, **overfit one batch**, gradients flow, checkpoint round-trip, export parity; GPU tests marked
- [ ] Checkpoints are state dicts written atomically; loaded with `weights_only=True`
- [ ] Profiled before optimizing; `torch.compile` gains measured, not assumed
- [ ] Export via `torch.export` or ONNX (no new TorchScript)
