---
name: stack-python-pytorch
description: >-
  PyTorch practice: wheels per device, determinism, training loops, CPU CI
  tests, export. Use when a project trains or serves PyTorch models.
license: MIT
metadata:
  phase: stack
  version: 1.1.0
  stack: python
  framework: pytorch
  sources: https://pytorch.org/get-started/locally/, https://docs.astral.sh/uv/guides/integration/pytorch/, https://docs.pytorch.org/docs/stable/notes/randomness.html, https://docs.pytorch.org/docs/stable/data.html, https://docs.pytorch.org/docs/stable/amp.html, https://docs.pytorch.org/docs/stable/generated/torch.load.html, https://docs.pytorch.org/docs/stable/torch.compiler.html, https://docs.pytorch.org/docs/stable/profiler.html, https://docs.pytorch.org/docs/stable/notes/ddp.html, https://docs.pytorch.org/docs/stable/export.html, https://docs.pytorch.org/docs/stable/onnx.html, https://pytorch.org/blog/pytorch-2-11-release-blog/
  verified: "2026-12-30"
  next: build-implement-tdd, verify-performance-review
---

# PyTorch (on the python stack)

> **Current as of 2026-12-30:** PyTorch 2.x ships about every two months.
> Since 2.11, `pip install torch` on Linux pulls **CUDA 13.0** wheels by
> default. **TorchScript is deprecated** (since 2.10); use `torch.export`.
> Check the release notes in `sources` before pinning a version.

## When to use / when not
- Use: training, fine-tuning, evaluation, inference, any code importing `torch`.
- Not: classic ML on tabular data (scikit-learn is simpler), or calling a
  hosted model API (plain stack-python).
- Always together with **stack-python** (uv, ruff, mypy, pytest, and the rest).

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
- One config object (a dataclass or pydantic model) per run, logged with it.
- Datasets and checkpoints never go in git (object storage, DVC, a tracker).

## Reproducibility
- Seed `random`, `numpy`, and `torch.manual_seed(seed)` (it also seeds
  CUDA) at startup, and log the seed.
- For bitwise-repeatable runs (debugging, tests):
  `torch.use_deterministic_algorithms(True)`,
  `torch.backends.cudnn.benchmark = False`, and the environment variable
  `CUBLAS_WORKSPACE_CONFIG=:4096:8` on CUDA. Determinism costs speed, so
  keep it off for production training unless you need it.
- DataLoader workers: pass a seeded `generator=torch.Generator().manual_seed(seed)`
  and a `worker_init_fn` that seeds numpy and random from
  `torch.initial_seed()`.
- Log torch and CUDA versions, the GPU model, the commit, and the config.

## Data loading
- `DataLoader(batch_size, shuffle=True for train, num_workers=N,
  pin_memory=True on CUDA, persistent_workers=True when N > 0)`, and move
  batches with `tensor.to(device, non_blocking=True)`.
- Augment and decode in workers. Keep `__getitem__` free of global state:
  workers are separate processes.
- Validate data early (shapes, dtypes, label ranges, NaNs) with a
  `check_batch()` that tests call.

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
- **Mixed precision:** `torch.autocast` with **bfloat16** where supported
  (no scaler). float16 needs `torch.amp.GradScaler(device.type)` around
  `backward()` and `step()`.
- **Evaluation:** `model.eval()` plus `torch.inference_mode()`.
- Gradient accumulation: divide the loss by k and step every k batches.
  Call `.item()` only when logging; it forces a GPU sync.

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
- Unwrap `torch.compile` modules before saving (`model._orig_mod`), or the
  keys get prefixes. DDP and FSDP: see the distributed reference.
- Ship **inference weights** as `safetensors`, which is a safe format and
  supports zero-copy loading.

## Testing
CPU-only CI must run the suite; mark GPU tests `@pytest.mark.gpu` and skip
them without a GPU. Each model needs these tests (details and copy-ready
fixtures in [references/testing-patterns.md](references/testing-patterns.md)):
- **Shape and dtype contract** on a tiny batch, with finite outputs.
- **Overfit one batch** with dropout and weight decay off: every loss term, not
  just the total, nears its floor in 50–200 steps. The most valuable model test.
- **Loss at init** is near chance, and **samples do not mix** in a batch.
- **Gradients flow** to every trainable parameter (`gradcheck` for custom autograd).
- **Determinism**, **checkpoint round-trip**, and **export parity**, all
  compared with `torch.testing.assert_close`, never `==`.
- Integration (boundary ACs): a tiny end-to-end training run that writes a
  checkpoint, and an inference API test on it.

## Performance
Profile with `torch.profiler` before optimizing, then measure each change
(`torch.compile`, TF32, batch size, memory) against that baseline. Read
[references/performance.md](references/performance.md) first.

## Distributed training
Launch with `torchrun`; use DistributedDataParallel (DDP) when the model
fits on one GPU and FSDP2 when it does not. Read
[references/distributed.md](references/distributed.md) before changing it.

## Security
- **`torch.load` unpickles, and that can execute code.** Keep
  `weights_only=True` (the default since 2.6). Never pass
  `weights_only=False` for files you did not produce. Prefer
  `safetensors` for anything downloaded.
- Treat model hubs like dependencies: pin the revision or commit hash, and
  avoid `trust_remote_code=True` unless the code has been reviewed.
- Inference services: limit input sizes and shapes (a huge tensor is a
  denial of service), set timeouts, and cap batch sizes.
- Training data can contain PII: document where it lives, never log samples.

## Serving and export
Export with `torch.export` (it replaces the deprecated TorchScript) or ONNX,
and check parity with eager outputs. For inference services and containers,
read [references/serving-and-export.md](references/serving-and-export.md).

## Observability
- Log loss, learning rate, gradient norm, throughput, and GPU memory every
  N steps to an experiment tracker (TensorBoard, MLflow, or W&B), with the
  config, seed, and git commit.
- Stop with a clear error on a NaN or Inf loss (`torch.isfinite(loss)`).
  `torch.autograd.set_detect_anomaly(True)` is for debugging only.
- In production inference, also record latency per batch size, queue
  depth, and GPU utilization.

## Common mistakes
- Forgetting `model.eval()` and `inference_mode()` during evaluation, or
  `optimizer.zero_grad()` in training (gradients accumulate silently).
- `.item()`, `.cpu()`, or `print(tensor)` in the hot loop: a GPU sync per step.
- Softmax before `CrossEntropyLoss`, which expects logits.
- In-place operations on tensors needed for backward (`x += …`).
- `torch.save(model)` (a pickled class) instead of the `state_dict`.
- Validation leaking into training (normalization statistics computed on
  the full dataset).
- Unseeded randomness in `__getitem__` with `num_workers > 0`: every worker
  repeats the same "random" augmentations.
- Mismatched `torch` and `torchvision`, or CUDA wheels on CPU-only CI.

## Definition of done
- [ ] stack-python's definition of done holds (lint, types, tests, lock)
- [ ] Wheel source explicit per platform; CPU wheels in CI; `uv.lock` committed
- [ ] Seeded, config-driven runs; config, seed, versions, and commit logged
- [ ] Tests: shapes, loss at init, samples do not mix, **overfit one batch**, gradients flow, checkpoint round-trip, export parity; GPU tests marked
- [ ] Checkpoints are state dicts written atomically; loaded with `weights_only=True`
- [ ] Profiled before optimizing; `torch.compile` gains measured, not assumed
- [ ] Export via `torch.export` or ONNX (no new TorchScript)
