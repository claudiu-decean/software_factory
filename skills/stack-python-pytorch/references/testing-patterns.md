# PyTorch testing patterns (copy-ready)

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
import torch
from torch.testing import assert_close

from mypkg.model import Classifier


def tiny():
    return Classifier(in_features=4, hidden=8, classes=3)


def test_forward_shape_and_finite():
    out = tiny()(torch.randn(5, 4))
    assert out.shape == (5, 3)
    assert out.dtype == torch.float32
    assert torch.isfinite(out).all()


def test_overfits_one_batch():
    model, x, y = tiny(), torch.randn(8, 4), torch.randint(0, 3, (8,))
    opt = torch.optim.AdamW(model.parameters(), lr=1e-2)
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
