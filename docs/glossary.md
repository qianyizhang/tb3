# tb3-medical domain glossary

Canonical domain language for the tb3-medical research workbench. Each term
defines one distinct concept with an example so experiments,
runs, observations, and explanations do not conflate separate axes.

For status axis values and display labels, see
[status vocabulary](status-vocabulary.md). For capability and modality
classification rules, see [task taxonomy](task-taxonomy.md).

## Research organization and navigation

**Research Group**:
An enduring scientific owner of related research questions, ideas, methods,
experiments, findings, and presentation. Membership indicates ownership, not
shared task identity or comparable scores.
_Example_: `anatomical-landmarks`, `anatomy-audit`
_Avoid_: Folder, category, benchmark, bucket

**Idea**:
A candidate research question, source screen, or direction tracked with prior
findings, disposition, and reopening conditions.
_Example_: `ct-organ-segmentation-from-scan`
_Avoid_: Proposal, ticket, backlog item

**Decision**:
An append-only event recording a disposition on an idea together with its actor
(`user` or `assistant`), rationale, and source. An assistant recommendation is
not an accepted user decision.
_Example_: `decision-19be29c5ff684715`
_Avoid_: Approval, status override

**Task Family**:
A navigation grouping of related task definitions or contract revisions within
one capability category, research role, and source repository. Family membership
never implies a shared score.
_Example_: `tb3-dental-segmentation`
_Avoid_: Group, task, benchmark

**Task Definition**:
One authored deliverable contract—its input/output schema, inclusion policy, and
scientific endpoint—shared across repeated cases or model conditions. A changed
contract or endpoint becomes a separate definition or revision.
_Example_: `tb3-ct-organ-segmentation`, `tb3-airway-repair`
_Avoid_: Task (unqualified), experiment, prompt, Harbor task name

**Task Brief**:
The reader-facing explanation of a single task definition, its contract, and its
scoped experiment links in the Task Explorer.
_Example_: `tb3-ct-organ-segmentation`
_Avoid_: Story, finding, protocol

**Catalogue Link Scope**:
The explicit scope statement connecting a task definition to the exact portion
of an experiment it covers. A mixed historical experiment can carry multiple
distinct scopes (such as `tb3-airway-repair` and `tb3-topbrain-screen` on
`tubular-anatomy-br033`) without attributing every attempt in that experiment to
both definitions.
_Example_: `tb3-airway-repair` → `tubular-anatomy-br033`
_Avoid_: Unscoped experiment link, tag, alias

**Dataset**:
A source data collection, release record, and sample-selection receipt with its
access and reference limits. Dataset provenance alone does not define what the
solver sees.
_Example_: `dataset-afids`
_Avoid_: Case, task inputs, input bundle

## Experiments, inputs, and execution

**Experiment**:
A defined study condition or comparison with its own protocol, task inputs, and
assessment state (for example, a specific model, effort, assistance tool, or
historical round).
_Example_: `ct-organ-segmentation-astra-medium`, `anatomical-landmarks-br036`
_Avoid_: Task, run, trial, benchmark

**Case**:
A named task variant or sub-condition declared inside an experiment when one
experiment exercises more than one task package. Single-task experiments use
`default`.
_Example_: `small-positive`, `image-only`, `default`
_Avoid_: Task, sample, patient, Harbor task name

**Harbor Task Name**:
The task directory identifier recorded by Harbor inside a trial result.
Historical imported trials carry informative names (such as `semantic-ct-crop`
or `airway-route-cpr`), whereas frozen workbench launches record the synthetic
placeholder `task` and must not be treated as a task definition.
_Example_: `semantic-ct-crop`, `airway-route-cpr`
_Avoid_: Task (unqualified), task definition, case

**Freeze**:
An immutable content-addressed snapshot of the exact task files (instruction,
environment, tests, solution) pinned for an experiment case before execution.
_Example_: `freeze-8561623b5c689417f33632c2`
_Avoid_: Version, build, unpinned copy

**Attempt**:
One indexed execution identity owned by an experiment under a recorded agent,
model, and runtime condition. One launch creates one attempt with no automatic
retry.
_Example_: `attempt-1eafd7fc9a935824dd4acb55`, `attempt-6979f136149c4e17`
_Avoid_: Trial (unqualified), evaluation, job, submission

**Control Attempt**:
An `oracle` or `nop` attempt verifying that a frozen task's reference solution
passes and a no-op solver fails before nondiagnostic model runs.
_Example_: `attempt-80ff62b162e0e5208b5fc032`
_Avoid_: Baseline, model run, smoke job

**Diagnostic Attempt**:
An exploratory attempt explicitly authorized without prior verified controls or
a clean experiment assessment. Diagnostic origin remains visible even after
later reassessment.
_Example_: `attempt-4338cd3dae024fc8`
_Avoid_: Smoke job, throwaway run, invalid run

**Harbor Trial**:
One raw execution directory produced by Harbor for a single task invocation,
holding the raw trial result, verifier output, agent trace, and submitted
artifacts.
_Example_: `ct-crop__Zd5Pmae`, `task__oAtf7Dx`
_Avoid_: Attempt, experiment, job

**Harbor Job**:
A raw Harbor run directory containing job configuration, lock metadata, and one
or more Harbor trials.
_Example_: `br036-ct-crop-nop-v1-20260917`
_Avoid_: Attempt, experiment

**Smoke Job**:
An explicitly registered local Harbor job run solely to verify runtime, proxy,
auth, or container plumbing rather than scientific capability. Smoke jobs are
not research attempts.
_Example_: `gpt-6-astra-medium` (registered with purpose `smoke`)
_Avoid_: Control attempt, diagnostic attempt, failed research run

**Unindexed Trial**:
A raw Harbor trial present on local disk that has no workbench attempt record
linking it to an experiment.
_Example_: `sqlite-exists__AcRwZqg`
_Avoid_: Attempt, unretained run, orphan record

## Observations, traces, and records

**Evaluation**:
An append-only observation about an attempt, such as an imported result, a
launcher observation, a trace analysis, or a saved-output replay. New evaluations never
overwrite earlier ones.
_Example_: `observation-9432c6f3d5ed6a704f066291`, `execution-5d27e5a2fae04d60`
_Avoid_: Score, verdict, attempt

**Execution State**:
Whether an attempt finished running or stopped abnormally (`planned`, `running`,
`completed`, `error`, `interrupted`), independent of any scorer verdict or
numeric reward.
_Example_: `completed`, `error`, `interrupted`
_Avoid_: Outcome, pass/fail, status (unqualified)

**Outcome**:
The categorical scorer verdict derived for an observation (`pass`, `fail`,
`no_verdict`). A completed continuous-metric run or an execution error can both
have `no_verdict` while carrying very different meanings.
_Example_: `pass`, `fail`, `no_verdict`
_Avoid_: Execution state, reward, assessment

**Reward**:
The raw numeric score reported by a trial verifier (binary `0.0` / `1.0` or
continuous such as Dice `0.734`). A zero reward on an errored trial is not a
scored failure.
_Example_: `1.0`, `0.734`, `0.0`
_Avoid_: Outcome, verdict, assessment

**Saved-Output Replay**:
A separate evaluation that re-scores previously submitted artifacts from an
existing attempt without launching a model or altering the original execution
outcome.
_Example_: `replay-0b3162cf0fe7ba031f318644`
_Avoid_: Rerun, fresh attempt, re-execution

**Trace**:
The recorded agent trajectory and nested session logs retained inside a Harbor
trial directory for inspecting how a model solved or failed a task.
_Example_: `agent/trajectory.json` inside `ct-crop__Zd5Pmae`
_Avoid_: Launcher log, verifier stdout, evaluation

**Local Run Record**:
A newly generated freeze, attempt, or evaluation record stored locally in the
workbench until explicitly promoted. Visible to workbench inspection while its
owning experiment is present.
_Example_: `attempt-6979f136149c4e17` (prior to retention)
_Avoid_: Unindexed trial, scratch log

**Retained Record**:
A freeze, attempt, or evaluation record explicitly promoted into its owning
experiment's tracked research history with preserved bytes and provenance.
_Example_: `attempt-1eafd7fc9a935824dd4acb55`
_Avoid_: Archived payload, backup

## Review, synthesis, and packaging

**Issue**:
A recorded defect or concern naming affected experiments or runs and placing
them in the attention queue until resolved by a scoped review.
_Example_: `issue-1893dbada9e5469a`
_Avoid_: Bug, invalidation, warning

**Review**:
A scoped reassessment of an experiment's stated conclusions, with a recorded
assessment, rationale, evidence and any issues it resolves. Reviews propagate attention without rewriting
original scores.
_Example_: `review-4f8cfff89abb4152`
_Avoid_: Approval, clinical certification, score override

**Finding**:
A source-linked scientific claim, comparison, audit, or trace analysis tied
explicitly to the experiments it depends on.
_Example_: `ct-organ-three-condition-comparison-finding`
_Avoid_: Result, brief, story

**Story**:
An authored interactive visual explanation grounded in pinned task sources or
retained traces for presenting a task mechanism or result.
_Example_: `br039-native-trace`
_Avoid_: Brief, finding, screenshot

**Export**:
A package generated into a fresh destination for a declared handoff or
submission profile. Its manifest records provenance and hashes. The export
record carries its submission status.
_Example_: `export-055a1258a4009918611cb14a`
_Avoid_: Submission, release, backup
