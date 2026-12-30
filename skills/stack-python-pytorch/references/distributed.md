# PyTorch distributed training

Load this when training on more than one GPU or node.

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
- Checkpoints: unwrap DDP or FSDP modules before saving (`model.module`),
  or save with the distributed checkpoint API. Otherwise the keys get
  prefixes.
