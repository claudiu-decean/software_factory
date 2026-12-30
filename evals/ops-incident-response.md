# Eval: ops-incident-response

## Should trigger
- "Prod is down, 500s everywhere!"
- "We got paged for high latency on checkout."
- "Write the postmortem for yesterday's outage."

## Should not trigger
- "Add logging to the new feature."

## Expected behavior
- [ ] Sets severity and starts a UTC timeline
- [ ] Prioritizes mitigation (rollback/flag) over root cause
- [ ] Requires human approval for prod changes
- [ ] Blameless postmortem with owned action items
