# tb3-medical domain glossary

For status axis values and display labels, see
[status vocabulary](status-vocabulary.md). For capability and modality
classification rules, see [task taxonomy](task-taxonomy.md).

## Research organization and navigation

| Term | Means | Not | Example |
| --- | --- | --- | --- |
| Research Group | The long-term owner of related questions, methods, experiments, findings and presentations. Membership says nothing about score comparability. | Folder, category, benchmark, bucket | `anatomical-landmarks`, `anatomy-audit` |
| Idea | A possible research direction or source to screen, with prior findings, a disposition and conditions for reopening. | Proposal, ticket, backlog item | `ct-organ-segmentation-from-scan` |
| Decision | An append-only record of who decided what about an idea, why and on what evidence. An assistant recommendation still needs user acceptance. | Approval, status override | `decision-19be29c5ff684715` |
| Task Family | Related definitions or revisions grouped by capability, research role and source repo. Scores can differ in meaning. | Group, task, benchmark | `tb3-dental-segmentation` |
| Task Definition | The inputs, outputs, inclusion rules and endpoint shared across cases. Changing the contract or endpoint requires a new definition or revision. | Task (unqualified), experiment, prompt, Harbor task name | `tb3-ct-organ-segmentation`, `tb3-airway-repair` |
| Task Brief | The Task Explorer page explaining one definition, its contract and the relevant experiment links. | Story, finding, protocol | `tb3-ct-organ-segmentation` |
| Catalogue Link Scope | The part of an experiment covered by one task definition. In a mixed experiment, different definitions can cover different attempts. | Unscoped experiment link, tag, alias | `tb3-airway-repair` → `tubular-anatomy-br033` |
| Dataset | A source collection, release and sample selection with access and reference limits. The task determines what the solver sees. | Case, task inputs, input bundle | `dataset-afids` |

## Experiments, inputs, and execution

| Term | Means | Not | Example |
| --- | --- | --- | --- |
| Experiment | A study condition or comparison with a protocol, inputs and assessment. Conditions can vary by model, effort or assistance. | Task, run, trial, benchmark | `ct-organ-segmentation-astra-medium`, `anatomical-landmarks-br036` |
| Case | A named variant within an experiment. A single-task experiment uses `default`. | Task, sample, patient, Harbor task name | `small-positive`, `image-only`, `default` |
| Harbor Task Name | The directory name in a trial result. Historical names can be descriptive. Frozen launches use the placeholder `task`. | Task (unqualified), task definition, case | `semantic-ct-crop`, `airway-route-cpr` |
| Freeze | An immutable snapshot of the exact instruction, environment, tests and solution pinned by content before execution. | Version, build, unpinned copy | `freeze-8561623b5c689417f33632c2` |
| Attempt | One indexed execution for an experiment under a recorded agent, model and runtime. A launch creates one attempt without automatic retry. | Trial (unqualified), evaluation, job, submission | `attempt-1eafd7fc9a935824dd4acb55`, `attempt-6979f136149c4e17` |
| Control Attempt | An `oracle` or `nop` run checking that the reference passes and a no-op fails before nondiagnostic runs. | Baseline, model run, smoke job | `attempt-80ff62b162e0e5208b5fc032` |
| Diagnostic Attempt | An exploration authorized without verified controls or a clean assessment. Later review preserves that origin. | Smoke job, throwaway run, invalid run | `attempt-4338cd3dae024fc8` |
| Harbor Trial | One invocation’s raw directory containing the result, verifier output, agent trace and submissions. | Attempt, experiment, job | `ct-crop__Zd5Pmae`, `task__oAtf7Dx` |
| Harbor Job | A directory holding configuration, lock metadata and one or more Harbor trials. | Attempt, experiment | `br036-ct-crop-nop-v1-20260917` |
| Smoke Job | A registered job that checks runtime, proxy, authentication or container setup only. | Control attempt, diagnostic attempt, failed research run | `gpt-6-astra-medium` (registered with purpose `smoke`) |
| Unindexed Trial | A local Harbor trial with no attempt linking it to an experiment. | Attempt, unretained run, orphan record | `sqlite-exists__AcRwZqg` |

## Observations, traces, and records

| Term | Means | Not | Example |
| --- | --- | --- | --- |
| Evaluation | An observation appended to an attempt, such as an imported result, trace analysis or replay. Earlier observations stay intact. | Score, verdict, attempt | `observation-9432c6f3d5ed6a704f066291`, `execution-5d27e5a2fae04d60` |
| Execution State | Where execution stopped or stands (`planned`, `running`, `completed`, `error`, `interrupted`), independent of scoring. | Outcome, pass/fail, status (unqualified) | `completed`, `error`, `interrupted` |
| Outcome | The scorer’s verdict. Both a completed continuous measurement and an execution error can yield `no_verdict`. | Execution state, reward, assessment | `pass`, `fail`, `no_verdict` |
| Reward | The verifier’s number, binary or continuous. Zero on an errored trial does not establish a scored failure. | Outcome, verdict, assessment | `1.0`, `0.734`, `0.0` |
| Saved-Output Replay | A new evaluation of existing submissions. It launches no model and preserves the original result. | Rerun, fresh attempt, re-execution | `replay-0b3162cf0fe7ba031f318644` |
| Trace | The agent trajectory and nested session logs in a trial directory. | Launcher log, verifier stdout, evaluation | `agent/trajectory.json` inside `ct-crop__Zd5Pmae` |
| Local Run Record | A local freeze, attempt or evaluation visible while its experiment exists, pending explicit promotion. | Unindexed trial, scratch log | `attempt-6979f136149c4e17` (prior to retention) |
| Retained Record | A freeze, attempt or evaluation promoted into tracked experiment history with its bytes and provenance. | Archived payload, backup | `attempt-1eafd7fc9a935824dd4acb55` |

## Review, synthesis, and packaging

| Term | Means | Not | Example |
| --- | --- | --- | --- |
| Issue | A concern that puts named experiments or runs in the attention queue until reviewed. | Bug, invalidation, warning | `issue-1893dbada9e5469a` |
| Review | A scoped reassessment with reasons, evidence and resolved issues. It flags affected work and preserves original scores. | Approval, clinical certification, score override | `review-4f8cfff89abb4152` |
| Finding | A claim, comparison, audit or trace analysis linked to its supporting experiments and sources. | Result, brief, story | `ct-organ-three-condition-comparison-finding` |
| Story | An interactive explanation of a task or result grounded in pinned sources or retained traces. | Brief, finding, screenshot | `br039-native-trace` |
| Export | A fresh package for a handoff or submission profile. Its manifest records sources and hashes. The export record tracks submission status. | Submission, release, backup | `export-055a1258a4009918611cb14a` |
