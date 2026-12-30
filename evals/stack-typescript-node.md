# Eval: stack-typescript-node

## Should trigger
- "Add a Fastify route with zod validation and tests."
- "Configure ESLint and strict TypeScript for this Node project."
- "Write integration tests for our Postgres-backed API in TypeScript."

## Should not trigger
- "Refactor this Rust parser."

## Expected behavior
- [ ] Strict tsconfig, no `any`, no floating promises
- [ ] Integration tests via `inject`/supertest, Testcontainers, and msw for outbound HTTP
- [ ] Lockfile committed; install scripts allowed explicitly only when needed
- [ ] Outbound calls have timeouts; logs via pino with redaction
