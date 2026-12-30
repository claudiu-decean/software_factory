# Eval: stack-python-pytorch

## Should trigger
- "Write a training loop for this ResNet with mixed precision and checkpoints."
- "Our PyTorch model is slow on GPU, help optimize it."
- "Add tests for this model so CI (CPU only) catches regressions."

## Should not trigger
- "Train a random forest on this CSV with scikit-learn."

## Expected behavior
- [ ] Explicit wheel index per platform (CPU wheels in CI) and matching torch/torchvision versions
- [ ] Seeds and logs config; deterministic flags in tests
- [ ] Tests include shape checks, overfit-one-batch, gradient flow, checkpoint round-trip; GPU tests marked
- [ ] Checkpoints are state dicts saved atomically and loaded with `weights_only=True`
- [ ] Profiles before optimizing; uses torch.export/ONNX (not TorchScript) for export
