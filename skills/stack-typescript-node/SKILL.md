---
name: stack-typescript-node
description: >-
  TypeScript on Node.js practices for this factory: Node LTS and pnpm,
  strict tsc, ESLint flat config with typescript-eslint, Prettier, Vitest
  unit and integration tests (testcontainers, inject or supertest, msw),
  security pitfalls, lockfiles and install scripts, ESM packaging, Docker,
  CI, and OpenTelemetry. Use when writing, testing, reviewing, or setting up
  TypeScript or JavaScript on Node, or when a project picks the
  typescript-node stack.
license: MIT
metadata:
  phase: stack
  version: 1.0.0
  stack: typescript-node
  sources: [https://nodejs.org/en/about/previous-releases, https://www.typescriptlang.org/tsconfig/, https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/, https://typescript-eslint.io/getting-started/, https://eslint.org/blog/2026/02/eslint-v10.0.0-released/, https://vitest.dev/guide/, https://pnpm.io/settings, https://node.testcontainers.org/, https://mswjs.io/docs/, https://opentelemetry.io/docs/languages/js/]
  verified: 2026-12-30
  next: [build-implement-tdd]
---

# TypeScript / Node stack

> **Template baseline vs current (2026-12-30):** the scaffold uses Node 22
> (CI also runs 24). Node **26** became Active LTS on 2026-10-28, Node 24
> is in maintenance, and Node 22 ends support on 2027-04-30. For new
> projects, use **24 or 26**, and run CI on both. **TypeScript 7** (the
> native compiler, shipped 2026-07-08) is the current `tsc`; its full
> programmatic API arrives in 7.1, so tools such as typescript-eslint may
> still need a 6.x `typescript` package alongside it. **ESLint 10** (flat
> config only) and **Vitest 4** are current.

## Toolchain
| Concern | Tool | Command (via `make`) |
|---|---|---|
| Runtime | Node LTS, pinned in `.nvmrc` and `engines` | `node --version` |
| Package manager | **pnpm** (pinned via `packageManager`, run through corepack) | `make setup` |
| Types | **tsc** strict, `--noEmit` | `make typecheck` |
| Lint | **ESLint** flat config + `typescript-eslint` `strictTypeChecked` | `make lint` |
| Format | **Prettier** | `make format` |
| Tests | **Vitest** + v8 coverage (80% thresholds) | `make test` |
| Vulnerabilities | `pnpm audit --prod`, Dependabot (npm), CodeQL `javascript-typescript` | `make audit` |

## Project layout
```
package.json  pnpm-lock.yaml (committed)  tsconfig.json  tsconfig.build.json
eslint.config.js  vitest.config.ts
src/        # ESM ("type": "module"), NodeNext resolution
test/       # unit/ and integration/
dist/       # build output (gitignored)
```
- **Service/API:**
  - Use `fastify` (or the chosen framework) with schema validation (`zod`
    or TypeBox).
  - Build the app in a factory function, `buildApp(deps)`, so tests can
    inject dependencies.
- **Web app:** scaffold with the framework's CLI (Vite, Next.js) into the
  repo, then re-apply the factory's lint, test, and CI configs.
- **Library:**
  - Declare `exports` in `package.json` with `types`.
  - Use no default exports.
  - Consider `tsup` if you need dual CJS and ESM output.

## Lint, format, and types
- tsconfig: `"strict": true`, `"noUncheckedIndexedAccess": true`,
  `"exactOptionalPropertyTypes": true`, `"module": "NodeNext"`,
  `"verbatimModuleSyntax": true`, `"isolatedModules": true`. Each closes a
  class of runtime surprises (undefined indexes, mixed import styles).
- ESLint:
  - Use `tseslint.configs.strictTypeChecked` and `stylisticTypeChecked`
    with `parserOptions.projectService: true`.
  - Keep `no-floating-promises` and `no-misused-promises` on: unhandled
    promises are the top Node bug.
- Prettier owns formatting. Turn off ESLint's stylistic rules that
  conflict with it (`eslint-config-prettier`).
- No `any`: use `unknown` and narrow, or a zod schema at the boundary.
  Ban `@ts-ignore`, and allow `@ts-expect-error` only with a description.

## Unit tests
- Vitest: `describe`/`it`, one behavior per test. Run in the `node`
  environment, and use `jsdom` or `happy-dom` only for DOM code.
- Inject dependencies (clock, ID generator, HTTP client) through
  parameters. Use `vi.useFakeTimers()` for time, and avoid `vi.mock` of
  internal modules.
- Use `it.each` for tables of cases, and `fast-check` for property tests of
  parsers and serializers.
- Coverage thresholds go in `vitest.config.ts` (`coverage.thresholds`), and
  CI fails below them.

## Integration tests
Required for every acceptance criterion that crosses a boundary; see
define-test-plan.
- Put them in `test/integration/`, in a separate Vitest project or with
  `--project integration`. Run them in their own CI job if they are slow.
- **Your HTTP API:** use `app.inject()` (Fastify) or `supertest`
  (Express) against the real app, with real routing, validation, and
  serialization.
- **Databases and queues:** use **Testcontainers for Node**
  (`@testcontainers/postgresql`). Start the container in `globalSetup`, run
  migrations once, and use a transaction or a truncate per test.
- **HTTP APIs you call:** use **msw** (`setupServer`) to intercept them at
  the network layer and assert on the requests. Never call real third
  parties in CI.
- Close servers, pools, and containers in `afterAll`. Leaked handles make
  Vitest hang.

## Security
- Validate every external input (HTTP, env, files, queue messages) with a
  schema at the edge, and parse env once at startup (zod).
- Never use `eval` or `new Function`. Use `child_process.execFile` or
  `spawn` with argument arrays, not `exec` with string interpolation.
- Prototype pollution: never deep-merge untrusted objects into plain
  objects. Use `Object.create(null)` or a `Map` for dictionaries keyed by
  user input.
- SQL: use parameterized queries or a query builder or ORM, never template
  strings.
- HTTP services:
  - Set security headers (`@fastify/helmet` or `helmet`) and rate limits.
  - Cap body size.
  - Set timeouts on outbound `fetch` (`AbortSignal.timeout(ms)`).
- **Install scripts:** pnpm 10 does not run dependency lifecycle scripts by
  default. Allow only the packages you need in `onlyBuiltDependencies`.
- Secrets come from the environment or a secret manager; never import them
  from committed `.env` files.

## Dependencies
- Commit `pnpm-lock.yaml`. CI runs `pnpm install --frozen-lockfile`.
- Pin the package manager (`"packageManager": "pnpm@<version>"`), and set
  `engines.node`.
- Keep runtime `dependencies` minimal; tooling goes in `devDependencies`.
  `pnpm audit --prod` only checks what ships.
- Upgrades: Dependabot groups minor and patch versions; major versions get
  their own PR with a changelog read (see ops-dependency-upgrade).

## Packaging, Docker, and CI
- Build: `tsc -p tsconfig.build.json`, which writes to `dist/` (source maps
  on). Run `node dist/index.js`; do not run `ts-node` in production. Node's
  built-in type stripping is fine for scripts, not for builds.
- Docker (`--docker` add-on): multi-stage.
  - The builder is `node:<lts>-bookworm-slim` and runs `pnpm install
    --frozen-lockfile`, `pnpm build`, and `pnpm prune --prod`.
  - The runtime is `gcr.io/distroless/nodejs<lts>-debian12:nonroot`, with
    only `dist/` and production `node_modules`.
- CI: `pnpm/action-setup` plus `actions/setup-node` with the pnpm cache, a
  matrix over the LTS lines, then `make lint typecheck test build audit`.
  The aggregate `ci` job is the required check.

## Observability
- Logging: `pino` (Fastify's default logger) as JSON, with request IDs and
  redaction paths for secrets (`redact: ["req.headers.authorization"]`).
- OpenTelemetry: `@opentelemetry/sdk-node` plus
  `@opentelemetry/auto-instrumentations-node`, loaded before the app
  (`node --import ./dist/otel.js`). Export via OTLP and configure with
  `OTEL_*` env variables.
- Handle `SIGTERM`: stop accepting connections, drain them, close pools,
  then exit. Add health and readiness routes.

## Common mistakes
- Floating promises (an async call without `await` or `.catch`): an
  unhandled rejection crashes the process. Lint catches it; don't
  disable the rule.
- Mixing CJS and ESM (`require` in ESM, missing `.js` extensions in
  relative imports under NodeNext).
- Using `JSON.parse` output as a typed value without validation.
- Blocking the event loop with synchronous file or crypto calls, or large
  JSON parsing, on request paths.
- Number precision for money and IDs: use integer minor units or `BigInt`,
  and keep 64-bit IDs as strings.
- Tests that pass alone but fail together because of shared module state.
  Reset with factories, not globals.

## Definition of done
- [ ] `make lint typecheck test build audit` green locally and in CI (all LTS lines in the matrix)
- [ ] No `any`, no floating promises, no unexplained `@ts-expect-error`
- [ ] Unit tests for logic; **integration tests** for every boundary AC (inject/supertest, testcontainers, msw)
- [ ] `pnpm-lock.yaml` committed; new install scripts explicitly allowed or avoided
- [ ] Inputs validated at the edge; outbound calls have timeouts
- [ ] Structured logs with redaction; graceful shutdown on SIGTERM
