# PyTorch testing patterns (copy-ready)

## Contents
- [What to test, and why](#what-to-test-and-why)
- [Fixtures](#fixtures): `conftest.py`, unit tests, training smoke test

## What to test, and why
CPU-only CI must run the suite. Mark GPU tests and skip them without a GPU:
`@pytest.mark.gpu` plus `pytest.mark.skipif(not torch.cuda.is_available(), ...)`.
- **Shape and dtype contracts:** run a tiny batch through `forward` and
  assert the output shape and dtype, and that it is finite
  (`torch.isfinite(out).all()`).
- **Overfit one batch:** with a tiny model and 1–8 samples, 50–200 steps
  must drive the loss near its floor (zero, unless targets are soft). This
  catches broken losses, labels, or detached graphs fast, and it is the
  single most valuable model test. Turn augmentation, dropout, drop path,
  weight decay and label smoothing off. Set the rates through the
  constructor or config: a loop over `nn.Dropout` modules misses
  `nn.MultiheadAttention`, which keeps its own rate. With several loss
  terms, assert each one: a good total can hide a term that never learns.
  If a correct tiny model stalls, try another seed or learning rate before
  you widen it: a wide model can fit the batch with detached features.
- **Loss at init:** a new classifier's loss is near chance, `ln(classes)`
  for softmax. A large value points to the final layer, the output bias, or
  the loss scaling.
- **Samples do not mix:** the gradient of output `i` is zero for every other
  input in the batch. This catches a wrong `reshape` or `transpose`. Use
  eval mode, because BatchNorm in train mode mixes samples by design.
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

## Fixtures

```python
# tests/conftest.py
import random

import numpy as np
import pytest
import torch


@pytest.fixture(autouse=True)
def _seed_and_determinism():
    random.seed(0)
    np.random.seed(0)
    torch.manual_seed(0)
    torch.use_deterministic_algorithms(True, warn_only=True)
    torch.set_num_threads(1)
    yield


@pytest.fixture
def device():
    return torch.device("cpu")          # CI default; GPU tests use the gpu marker


gpu = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs CUDA")
```

```python
# tests/unit/test_model.py
import math

import torch
from torch.testing import assert_close

from mypkg.model import Classifier


def tiny():
    return Classifier(in_features=4, hidden=8, classes=3, dropout=0.0)


def test_forward_shape_and_finite():
    out = tiny()(torch.randn(5, 4))
    assert out.shape == (5, 3)
    assert out.dtype == torch.float32
    assert torch.isfinite(out).all()


def test_loss_at_init_is_chance():
    x, y = torch.randn(64, 4), torch.randint(0, 3, (64,))
    loss = torch.nn.functional.cross_entropy(tiny()(x), y)
    assert abs(loss.item() - math.log(3)) < 0.3


def test_samples_do_not_mix():
    model, x = tiny().eval(), torch.randn(4, 4, requires_grad=True)   # batch = features: a transpose runs
    model(x)[1, 0].backward()   # one element: a sum is constant after softmax or LayerNorm
    assert x.grad[1].abs().sum() > 0
    assert x.grad[[0, 2, 3]].abs().sum() == 0


def test_overfits_one_batch():
    model, x, y = tiny(), torch.randn(8, 4), torch.randint(0, 3, (8,))
    opt = torch.optim.AdamW(model.parameters(), lr=3e-2, weight_decay=0.0)
    for _ in range(200):
        opt.zero_grad(set_to_none=True)
        loss = torch.nn.functional.cross_entropy(model(x), y)
        loss.backward()
        opt.step()
    assert loss.item() < 0.05


def test_all_trainable_params_get_gradients():
    model = tiny()
    torch.nn.functional.cross_entropy(model(torch.randn(4, 4)), torch.tensor([0, 1, 2, 0])).backward()
    for name, p in model.named_parameters():
        if p.requires_grad:
            assert p.grad is not None and p.grad.abs().sum() > 0, name


def test_checkpoint_round_trip(tmp_path):
    model, x = tiny(), torch.randn(2, 4)
    torch.save({"model": model.state_dict()}, tmp_path / "ckpt.pt")
    fresh = tiny()
    fresh.load_state_dict(torch.load(tmp_path / "ckpt.pt", weights_only=True)["model"])
    model.eval(); fresh.eval()
    with torch.inference_mode():
        assert_close(fresh(x), model(x))


def test_export_matches_eager():
    model, x = tiny().eval(), torch.randn(2, 4)
    exported = torch.export.export(model, (x,))
    with torch.inference_mode():
        assert_close(exported.module()(x), model(x))
```

```python
# tests/integration/test_train_smoke.py
import json

import pytest

from mypkg.train import main


@pytest.mark.integration
def test_tiny_training_run_writes_checkpoint_and_metrics(tmp_path):
    main(["--config", "configs/tiny.toml", "--out", str(tmp_path), "--max-steps", "5"])
    assert (tmp_path / "checkpoint.pt").exists()
    metrics = json.loads((tmp_path / "metrics.json").read_text())
    assert metrics["step"] == 5 and metrics["loss"] == metrics["loss"]   # not NaN
```
