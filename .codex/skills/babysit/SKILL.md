---
name: babysit
description: Pick up and supervise an authorized TB3 run or batch. Identify the live writer, verify fresh progress, repair recoverable faults, and resume through the agreed stop condition.
metadata:
  version: "2.1.0"
---

# Babysit a TB3 job

## Pick up

- Start from the named attempt, job, or [handoff](references/operation-packet.md).
  Read the latest compact session status when it can resolve the handoff.
  Resolve the TB3 workspace from `workbench.toml`. Read the owning group and
  experiment contracts and the launch rulebook in `docs/workflow.md` before
  dispatching an experiment.
- For a medical run, use `med show ATTEMPT_ID` and the latest execution and
  result evaluations to identify the experiment, case and frozen task digest.
  The attempt's `execution_path` locates its execution receipt. For `med run`,
  the same directory holds `launcher.log` and the Harbor `job/` outputs.
  Use the actual process or session and fresh activity to confirm liveness.
  A recorded `running` state can outlive its writer. Keep the runtime config
  local and out of status reports.
- Reconcile the writer and checkpoint owner before acting. Adopt a confirmed
  healthy writer under one operator. If there is no live writer, check the
  terminal receipt and result files before deciding what to resume.
- Carry forward the user's objective, stop condition, model and effort,
  task/runtime settings, acceptance rules, allowed repairs, and budget. State
  the trigger, scope, extra work or retained data, and stop condition before
  material background work. Use the latest user direction over older handoffs.
  An existing result, freeze or handoff grants no new launch authority.

Before dispatch through a new or repaired unattended route, preview in the
actual launch environment and verify rejection, interruption and resume
behavior. Reuse applicable evidence from that route.

## Monitor, repair, and resume

1. Follow the live job in the active task. Check new work, errors and resource
   headroom. Use bounded, interruptible waits. Check signs of CPU, I/O or output
   activity before treating a slow job as hung. Report meaningful changes.
2. Preserve the failure and diagnose the layer. Distinguish infrastructure,
   partial output, a scorer result, and disputed evidence. If a writer conflicts
   with diagnosis or repair, stop only that verified writer as authorized.
   Reproduce a fault with the smallest supported case. Verify the repaired
   failure and retry path before resuming. For a repaired launch route, apply
   the launch rulebook's bounded toy check.
3. Check newly completed outputs and formerly pending rows. If an existing
   Harbor result needs collection, use `med collect EXPERIMENT RESULT.json`
   on that exact result path. The same attempt retains its history. Collecting
   an unchanged result is a no-op. A fresh launch creates a new attempt.
   Use `med run ... --preview` when the case or condition needs checking
   before authorized dispatch. Keep cumulative costs across retries and stay
   within the authorized budget. See [rejection and resumption](references/failure-and-resolution.md).
4. Reconcile attempted and remaining units, then resume the permitted remainder
   after a verified repair. Preserve exclusions and quotas. Pause affected work
   for an unresolved acceptance choice, lost authority, exhausted recovery or
   resource limit. Keep one checkpoint in the existing owner with identifiers,
   evidence paths, last check and next action.

On a user stop, record no further dispatch, stop the verified owned process
as directed, confirm its exit, and preserve partial outputs. Close with what
finished, failed or remains, the evidence checked, and whether anything is
still running.
