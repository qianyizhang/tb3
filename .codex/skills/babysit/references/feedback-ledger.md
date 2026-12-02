# Feedback ledger for babysit

- Current skill version `2.1.0`
- Canonical source `.codex/skills/babysit/`

## Active lessons

Verify recovery paths with [rejection and resumption](failure-and-resolution.md)
when a guard can stop a batch. Reconcile attempted work before dispatching a
successor. Keep the checkpoint in the existing job owner.

## History

The TB3 skill was adapted from the user-directory `babysit` version `1.1.1`.
The rejection lesson and handoff checklist preserve its operating guidance.
The TB3 entry point uses its launch rulebook and preserved attempt records.

Version `2.1.0` adds the TB3 pickup commands and distinguishes process
liveness, result collection and fresh dispatch.
