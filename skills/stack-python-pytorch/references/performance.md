# PyTorch performance

Load this before optimizing training or inference speed or memory. Measure every change against a profiled baseline.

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
