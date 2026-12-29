# Interpreting medical evidence

Use the sections relevant to the claim. The inspection and source requirements
in [the skill](../SKILL.md) apply across modes.

## Task, context and reference fitness

Start with the frozen solver package and the source annotation protocol. Reuse a
pinned review when the inputs, instructions, scorer and reference still match.
For each metric, identify the object measured, which direction is better and
what the metric overlooks. Investigate further when an alternative explanation
could change the conclusion.

| Question | Evidence to inspect |
| --- | --- |
| Could the solver identify the target? | Compare supplied files and actual access with the context available to annotators, including prior scans, diagnoses and other modalities. Check whether several answers fit the same input. |
| Did the scorer enforce the stated task? | Compare exact instruction and scoring clauses for scope, identity, units, coordinates and uncertainty. Try a counterexample to expose hidden assumptions. |
| Does the reference cover this claim? | Check sample identity, orientation, registration, label mapping, annotation granularity and exclusions. Leave unannotated regions unassessed unless the protocol establishes negatives. |
| Did a tool or conversion lose information? | Follow the relevant input through metadata, tool output and intermediate files. Locate truncation, missing data or geometry changes. |

Distinguish reference disagreement, limited task context, reproduced scorer
defects and supported agent errors. Several may coexist. Reserve impossibility
claims for a demonstrated information gap or contradiction. Attribute causes as
observed, supported, plausible, unresolved or refuted, with counterevidence and
the next check where needed. Avoid invented causal percentages.

Record reproduced technical defects with proof and affected scope through the
repository review workflow. Leave clinical and reference disputes open for
appropriate adjudication. Preserve the original outcome.

## Trace and failure attribution

Work backward from the final output. Reconstruct the consequential choices,
including thresholds, transforms, rejections and cleanup. Compare intermediate
and final artifacts to test which step changed the result. Trace stages such
as search, candidate selection, localization and output validation only where
observable. Give counts with denominators when available.

### Inspect exposure and decisions

| Evidence | Supported inference | Still unknown |
| --- | --- | --- |
| Crop file and geometry | A view was generated | Whether the solver received it |
| Successful display or tool observation | The view was delivered | Whether the target was discernible |
| Actual view inspected at the displayed scale and window, with target coordinates | The target was discernible | Whether the solver recognized it |
| Localized statement or action and resulting artifact | The solver made an observable choice | Whether the choice was clinically correct |

Inspect the crop the solver received, a rejected candidate or a before/after mask
as appropriate. Contrast a successful example if it distinguishes explanations.
State how much was inspected. A missing display record leaves exposure unknown.

### Attribute the outcome

Connect the claim to the observed operation and its result. Give step IDs,
timestamps or file lines beside the claim. Pin source identities and hashes in
the receipt, including the observed prefix of a changing log.

Check whether the search covered the target at useful scale, whether a candidate
was explicitly rejected, and whether transforms or output IDs changed a valid
candidate. Test competing explanations from the fitness check above. A low
score alone cannot distinguish these stages.

For example, a matched point may receive a different tissue label when the
submission samples a mask at the predicted center and the evaluator samples at
the reference center. Verify both lookups in code and show the two coordinates
on the same boundary before attributing the discrepancy.

### Explain inefficiency separately

Quantify repeated or discarded work and its consequence with a unit and
denominator. Call a proposed speedup untested until a comparable measurement
supports it. Duration or tool count alone cannot establish waste.

## Multi-run comparison

Compare task and reference digests, solver-visible inputs and assistance, tools,
model and effort, runtime, scorer and execution status. Declare `matched`,
`endpoint_only`, `diagnostic` or `not_comparable` and explain why. Report deltas
only for shared endpoints. A single run per condition cannot isolate the effect
of a model, tool or effort setting.

## Synthesis or audit

Preserve each experiment’s endpoint and review status. Combine only compatible
measures. In a source audit, distinguish the official reference, independent
evidence, suspected discrepancy and adjudicated correction.

Check what a label actually records. For example, a search that finds no mention
of a feature establishes a search result. Inspect alternate wording and the
original images before claiming the feature was absent or overlooked.
