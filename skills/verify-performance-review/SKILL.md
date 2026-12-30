---
name: verify-performance-review
description: >-
  Finds and fixes performance problems using measurements: profiling,
  benchmarks, query analysis (N+1, missing indexes), algorithmic complexity,
  memory and allocation, caching, and frontend Web Vitals. Use when something
  is slow, before launching a high-traffic feature, when latency SLOs are at
  risk, or when the user says "performance", "slow", "optimize", "latency",
  "memory", or "benchmark".
license: MIT
metadata:
  phase: verify
  version: 1.0.0
  inputs: [slow path, SLO/budget, profiles or metrics]
  outputs: [measured before/after, fixes, benchmark tests]
  next: [verify-code-review]
---

# Performance review

## Procedure
1. **Define the target**: a metric and a budget (e.g. p95 < 200 ms at
   500 rps; LCP < 2.5 s; memory < 512 MB). Without a target, do not optimize.
2. **Measure the baseline** under realistic load and data volume. Use the
   stack's tools: language profilers (py-spy, pprof, async-profiler,
   dotnet-trace, perf/flamegraph), `EXPLAIN ANALYZE` for SQL, Lighthouse
   for the web, and k6 or Locust for load.
3. **Find the bottleneck** from the profile; do not guess. Common culprits:
   - N+1 queries, missing indexes, unbounded queries
   - Accidental O(n²) loops; repeated serialization
   - Blocking I/O on hot or async paths; chatty network calls
   - Excessive allocation, or large payloads (no pagination or compression)
4. **Fix one thing at a time.** Re-measure after each fix and keep only the
   changes that move the metric.
5. **Lock it in**: add a benchmark or performance test, or a query-count
   assertion, so the regression is caught in CI.

## Rules
- Correctness first. Never trade correctness for speed without consent.
- Caching needs an invalidation strategy and metrics (hit rate).
- Report numbers: before, after, method, and environment.

## Definition of done
- [ ] Target and baseline documented
- [ ] Bottleneck identified from evidence
- [ ] Improvement measured against the target
- [ ] Regression guard added
