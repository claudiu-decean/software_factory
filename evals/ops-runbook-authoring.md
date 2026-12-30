# Eval: ops-runbook-authoring

## Should trigger
- "Write a runbook for the HighErrorRate alert."
- "Document how to rotate the database credentials."
- "Create on-call docs for the queue workers."

## Should not trigger
- "Fix the alert threshold bug."

## Expected behavior
- [ ] One runbook per alert/task, linked from the alert
- [ ] Diagnosis steps are read-only and come first
- [ ] Risky steps marked as requiring approval
- [ ] Has escalation and Last verified date
