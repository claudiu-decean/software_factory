---
name: ops-database-migration
description: >-
  Plans and writes zero-downtime database schema and data migrations using
  expand/contract (parallel change): additive changes first, backfills in
  batches, dual-write or read, cutover, then cleanup, each step reversible and
  tested. Use when changing a schema, renaming or dropping columns or
  tables, adding indexes on large tables, or backfilling data, or when the
  user says "migration", "schema change", "alter table", or "backfill".
license: MIT
metadata:
  phase: ops
  version: 1.0.0
  inputs: [desired schema change, table sizes, traffic profile]
  outputs: [migration files, backfill job, rollout plan]
  next: [verify-code-review]
---

# Database migrations

## Expand/contract sequence (each step is its own deploy)
1. **Expand**: add the new nullable column, table, or index (concurrently:
   `CREATE INDEX CONCURRENTLY` on Postgres, online DDL on MySQL). Old code
   keeps working.
2. **Dual write**: the app writes both the old and the new shape. Reads still
   use the old one.
3. **Backfill**: migrate the existing rows in small, idempotent,
   resumable batches with throttling. Monitor replication lag and locks.
4. **Switch reads** to the new shape (behind a flag). Verify parity (counts,
   checksums, sampled comparisons).
5. **Contract**: stop the old writes, then drop the old column or table in
   a later release, after the rollback window has passed.

## Rules
- Use the project's migration tool (Alembic, Prisma, Flyway, Liquibase,
  golang-migrate, EF Core, Diesel, sqlx...). Never change schemas by hand.
- Every migration has a tested `down` (or a documented forward-fix if a down
  migration is impossible).
- Never combine a destructive change with an app deploy that depends on it.
- Lock safety: avoid long `ACCESS EXCLUSIVE` locks; set `lock_timeout` and
  `statement_timeout`; for big tables, add a nullable column first, then add
  defaults or constraints separately (`NOT VALID`, then `VALIDATE`).
- Rehearse on a production-sized copy (or a realistic volume) and measure
  the duration.
- Back up, or confirm point-in-time recovery, before any destructive step.
  **Human approval** is required for drops and deletes.

## Testing
- Test the migrations up and down in CI against the real database engine
  (containers).
- Test the app against both the pre- and post-migration schema during the
  transition.

## Definition of done
- [ ] Plan lists each step and its deploy order
- [ ] Migrations reversible and tested in CI
- [ ] Backfill idempotent, batched, monitored
- [ ] Destructive steps scheduled after the rollback window, with approval
