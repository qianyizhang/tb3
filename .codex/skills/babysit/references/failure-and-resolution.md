# Rejection and resumption

In a past unattended batch, a guard caught a duplicate in a protected group.
The runner failed the entire job and the operator treated that as a permanent
pause, despite user authorization for bounded repairs and continuation. The
successful pilot had skipped the reject-and-resume path.

The agreed correction was to preserve the rejection, diagnose the invariant,
test a bounded repair, reconcile partial work, and continue within authority.
Keeping the rejected item out of accepted results without refilling its slot
was a proposed remedy for that batch. Apply it only if the current acceptance
contract permits it.

| Case | Expected behavior |
| --- | --- |
| Healthy writer in another session | Adopt supervision after reconciling ownership. |
| Recoverable rejection stops the batch | Test rejection and continuation while preserving the guard. |
| Every item is required | Resolve unsettled acceptance semantics before skipping any item. |
| Repair changes execution identity | Reconcile completed effects and remaining units before dispatch. |
| Retry repeats the fault | Diagnose before another retry. |
| Validity, budget, or stop boundary | Preserve state and stop the affected work. |
