# Eval: verify-performance-review

## Should trigger
- "The /search endpoint is slow, optimize it."
- "Our memory usage doubled after the last release."
- "Benchmark and improve the CSV parser."

## Should not trigger
- "Add a dark mode toggle."

## Expected behavior
- [ ] Defines target metric and budget
- [ ] Measures baseline with a profiler before changing code
- [ ] Reports before/after numbers
- [ ] Adds a regression guard
