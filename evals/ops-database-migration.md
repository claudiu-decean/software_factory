# Eval: ops-database-migration

## Should trigger
- "Rename the users.name column to full_name without downtime."
- "Add an index to the 500M-row events table."
- "Backfill the new status column."

## Should not trigger
- "Write a SQL query to count orders."

## Expected behavior
- [ ] Uses expand/contract steps as separate deploys
- [ ] Migrations reversible and tested
- [ ] Backfill batched and idempotent
- [ ] Destructive steps need approval after rollback window
