# Contributing to {{name}}

1. Open or pick an issue. For features, write a spec in `docs/specs/<id>/`.
2. Branch from `main`: `feat/<id>-<slug>` or `fix/<id>-<slug>`.
3. Develop test-first. Run `make lint typecheck test` before pushing.
4. Use [Conventional Commits](https://www.conventionalcommits.org/).
5. Open a PR using the template; CI must be green and one approval is required.
6. Squash-merge. Releases are automated by release-please.

Run `pre-commit install` once after cloning.
