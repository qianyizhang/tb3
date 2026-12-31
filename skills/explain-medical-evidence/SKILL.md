---
name: explain-medical-evidence
description: Interpret medical experiment results, compare runs, trace failures or audit a reference or scorer against source evidence. Optional for early exploration. Use author-task-brief for task-only explanations.
metadata:
  version: "1.2.0"
---

# Explain Medical Evidence

Explain what happened, what supports that conclusion and what remains uncertain.
For early case discovery, use just the checks that matter to the question.
A direct source audit can start from a supplied dataset without an experiment.

## Check the claim

- Identify the source, version and cases reviewed. For a score, establish what
  the solver saw, what help it received, what it had to return and how the
  evaluator used the private reference. Give the exact result, unit and
  denominator before interpreting it.
- Inspect the actual inputs, outputs, references and relevant intermediate
  artifacts. For visual claims, open the images at a useful scale and show
  the decisive views with coordinates, derivation and a legend for overlays.
  Label selected crops and private reference reveals. Reuse prior inspection
  only if it covers this claim. Name missing evidence and narrow the conclusion.
- Separate the stage where the result diverged from the cause. Check
  [task, context and reference fitness](references/modes.md#task-context-and-reference-fitness)
  for every score. Weigh evidence for and against each material explanation,
  including agent error. Say what would resolve a dispute.
- Tie each consequential claim to an artifact and location. For a trace,
  include the attempt and step or line. Cover every requested condition,
  including those that remain unresolved.

Use the relevant guidance for [trace attribution](references/modes.md#trace-and-failure-attribution),
[comparisons](references/modes.md#multi-run-comparison) or
[reference audits](references/modes.md#synthesis-or-audit).
For visual presentation, follow the workspace’s Show Me guidance.

## Preserve the evidence

In TB3, use `med evidence` to collect the relevant records and check any saved
manifest before relying on it. Follow `docs/evidence-explanations.md` for durable
experiment findings. Reuse a suitable group finding and preserve review links.
Checking a manifest cannot establish what an image or trace shows.

Keep evaluator material private, frozen scores intact and diagnostic recalculations
separate. Missing artifacts do not establish model failure. This skill grants no
permission to launch trials or change clinical labels.

At closeout read **Active lessons** in the [ledger](references/feedback-ledger.md).
Record only reusable feedback with the invoked version. If the canonical ledger is
out of scope, suggest an entry. Use the [review cases](references/behavioral-cases.md)
when revising this skill.
