# PyTorch: checkpoints, performance, distributed training, serving, observability

## Contents
- Checkpointing
- Performance
- Distributed training
- Serving and export
- Observability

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
