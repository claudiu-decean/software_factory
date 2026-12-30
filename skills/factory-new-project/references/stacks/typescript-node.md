# Stack guide: typescript-node

**Tools:** Node 22 LTS (CI also tests 24), pnpm (via `packageManager` +
corepack), TypeScript strict (+ `noUncheckedIndexedAccess`), ESLint flat
config with `typescript-eslint` strictTypeChecked, Prettier, Vitest + v8
coverage (80% thresholds), `pnpm audit`. CodeQL: `javascript-typescript`.

**Layout:** `src/` (ESM, NodeNext), `test/`; build output in `dist/` via
`tsc -p tsconfig.build.json`.

**After scaffolding:**
1. `pnpm install` creates `pnpm-lock.yaml`. Commit it.
2. Service/API: add `fastify` (or the chosen framework) with schema
   validation (`zod`/TypeBox). Web app: prefer scaffolding with the
   framework's CLI (Vite/Next) into the repo, then re-apply the lint and
   test configs.
   Library: add `exports` to package.json and consider `tsup` for dual builds.
3. Validate env config at startup (zod).

**Conventions:** no `any` (use `unknown` and narrow); errors as `Error`
subclasses; no default exports in libraries.
