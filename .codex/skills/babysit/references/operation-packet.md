# TB3 job handoff

Use the existing job record or checkpoint when it already covers these fields.
Link existing specifications, commands, receipts and ledgers.

| Field | Record |
| --- | --- |
| Intent | User authorization and latest clarification, objective, budget, and stop condition |
| Contract | Experiment or batch ID, fixed model/effort and runtime settings, acceptance rules, and allowed repairs |
| Pickup | Source session, revision and relevant local changes, frozen digest, attempt ID, execution receipt, job path and verified writer PID/session |
| Progress | Completed, rejected, failed, pending and remaining units, latest execution and result observations, outputs and cumulative charges |
| Resumption | Fault or next unit, evidence, test or preview, remaining budget and exact action |

Recheck live state at pickup. Preserve all attempts across retries. Record
measured and estimated costs separately. Keep credentials and raw evidence
under their existing owners.
