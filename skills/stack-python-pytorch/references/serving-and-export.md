# Serving and exporting PyTorch models

Load this when exporting a model or putting it behind an inference service.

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
