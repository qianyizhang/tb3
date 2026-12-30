# tb3-medical collaboration

Use `$CODEX_HOME/AGENTS.md` (default `~/.codex/AGENTS.md`) and its practice guides
when present; local contracts and checks below still apply.

Read CONTRIBUTING.md and docs/governance.md. The closed interview investigation
is historical; authorized medical capability research is the current purpose.
Informative successes, source research, visual explanations and qualified partial
studies are useful. Submission difficulty gates apply only when promoting a task.
Do not launch trials, install runtimes or publish as a side effect of maintenance.
Do not pursue security research or resume the archived security work.

Use [architecture](docs/architecture.md) for component boundaries and the
[repository layout](docs/repository-layout.md) when choosing where new files belong.

## Ownership and daily work

- Inspect Git status and active task ownership first. Preserve concurrent probe,
  freeze, runtime and result writers. Stage explicit paths; make focused commits.
- Start with `uv run med list QUERY`. Groups own their questions,
  ideas, decisions, methods, experiments, findings and presentation. Read the
  group's AGENTS.md, group.json, idea decisions and experiment protocol.
  Shared code belongs in src/tb3_medical and presentation.
- For requests to use a seg tool, SAM or LiteMedSAM, start with
  [the segmentation rulebook](docs/segmentation-tools.md) and its solver skill.
  Colored overlays need legends with matching colors and line styles.
- Capture substantive findings, explanations and blockers in a concise
  existing idea card or a new stable ID. Retain source task links, prior findings,
  visual references, decisions and reopening conditions. Append decisions with
  the actual actor; an assistant recommendation is not a user decision. Search
  before repeating research. The historical round register remains provenance.
- Preserve frozen task bytes, original outcomes and evidence hashes. A partial
  attempt, timeout, infrastructure failure or bad reference is not a model failure.
  Append new observations, evaluations and reviews; never rewrite a score to fit
  a corrected conclusion. Use dependency links so issues flag affected findings,
  ideas, stories and exports. Correcting code does not reinstate evidence.
- Agents may invalidate reproduced technical defects with retained proof.
  Clinical/reference disputes stay under review pending appropriate adjudication.
  Do not infer population or causal claims from one exploratory comparison.
- Keep preparation, model instructions and evaluator references separate. Group
  instructions are authoring guidance, never automatic solver inputs.
- Historical probes are replay adapters and retained snapshots. Never run their
  preparation, launch or authoring modules to inspect metadata; some mutate artifacts.
  New work uses group experiments, new task revisions and the common CLI.
  An idea or plan does not authorize a model run.
- Current viewers and measurements need native coordinates, source provenance
  and a static fallback.

## Model launches

- When asked to take over or monitor an existing TB3 job, use
  [babysit](.codex/skills/babysit/SKILL.md) for pickup and authorized recovery.
- Read the [launch rulebook](docs/workflow.md#local-codex-launch-rulebook) before
  execution. Use `--agent-env-file PATH` for explicit local auth settings.
  Use [med batch](docs/workflow.md#independent-case-batches) for authorized
  WebSocket fallback recovery, including one-case queues. Set
  `--transport-retries 0` when the study limits reads to one per case.
  Inspect `med batch status --id ID` and reconcile the original attempt before
  resuming. Missing delivery evidence or inconsistent history blocks retries.
- Preserve the requested model/effort and the task's declared proxy, networks and
  capabilities. Host and container clients may differ.
- In capability-restricted containers, stage auth as a fresh 0644 copy inside a
  0700 temporary host directory. Keep the original credential file unchanged.
- Verify a new or repaired route with a bounded toy using the same image, Compose
  topology, capabilities and verifier arrangement before a medical attempt.
- Auth, transport and client-version errors are infrastructure observations.
  Retain them; fix the failing layer before retrying. They do not establish model
  failure or account-wide unavailability. Never print credentials.

## Reproduction, exports and checks

Keep raw runs, credentials, environments, generated reports and media local.
Track concise allowlisted records and required fixtures/licenses. Record missing
artifacts explicitly. Dockerfiles alone do not prove recovery or replay.
The existing sibling submission has separate ownership (docs/submission.md).
Build new exports into fresh destinations; draft packaging is not qualification.
After explicit handoff an export is independently maintained, with deliberate
backports. Do not rename this checkout or touch remote settings without a request.

Run `make check PYTHON=python3.12` after staging intended changes and before
committing tooling. The artifact gate reads the Git index. Check a clean staged
or committed tree when unrelated changes are present. Never delete raw evidence
or regenerate historical freezes as part of hygiene.

## Shared agent skills

The generic suite is installed once for the user account from repo-kit.
Read [local mappings](docs/skill-lifecycle.md#shared-engineering-skills) before using it.
Keep project-specific skills and rules here. `retro` and
`improve-codebase-architecture` require explicit invocation.
