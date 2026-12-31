# Inspect indexed runs

Use `med runs` to find the attempt ID, read recorded results and locate
available local traces. [The execution workflow](workflow.md) covers launching,
collecting and retaining attempts.

```sh
uv run med runs list --limit 15
uv run med runs list --all --agent oracle
uv run med runs list --task tb3-ct-organ-segmentation --case default --sort reward
uv run med runs show ATTEMPT_ID
uv run med runs trace ATTEMPT_ID
```

List defaults to model research attempts, including diagnostic, interrupted
and errored attempts. Use `--all` to include indexed controls, smoke jobs and
unknown purposes. An agent filter keeps this default. If only other purposes
match, the human-readable output suggests the matching `--all --agent` command.
An explicit attempt ID works with any purpose. Smoke status
comes from the local Harbor job registry. Jobs without an indexed attempt
do not appear here.

Filters match exact values. `--task` accepts a meaningful Harbor task ID or a
unique catalogue task link. When an experiment links several catalogue entries,
show displays their roles and scopes. Case (including a recorded `default`),
experiment, group and Harbor task name are independent fields. List sorts newest
first, with ties ordered by attempt ID. Other sorts include `oldest`,
`duration` (total seconds), `reward` and `tokens` (input plus output).
Missing sort values go last. The displayed UTC time uses the same timestamp as
the date sort. `DECLARED` shows whether the selected evaluation names a trace.
Use `med runs trace` to check whether the files are available.

List and show read the record index even when the raw job is missing. Show
includes the selected execution evaluation and its observation history. Replay
and trace observations appear in the history. Before the first execution
observation, the attempt's stored launch state is shown. State, outcome and
reward are separate fields. A completed run can have a continuous reward and
`no_verdict`. An execution error can carry a recorded reward of zero.
The retained flag describes the attempt record in the owning experiment.
A recorded trace declaration describes evidence named in the selected evaluation.

Trace checks local availability in the recorded trial or, for an uncollected
launch, in its own job directory. It reports the launch receipt and candidate
trials when applicable. Missing files are normal. The default output lists
workspace-relative paths. Add `--print` to print the trajectory or, if that is
unavailable, the sole session log. With multiple candidate trials or session
logs, use `--file PATH` with an exact listed path. Each command supports
`--json`. JSON trace output includes file content only when printing a file.

## Compare attempts

```sh
uv run med runs stats
uv run med runs stats --task abdomen-f01
uv run med runs stats --experiment EXPERIMENT_ID --with-cost --json
```

Stats shares the list filters and population. The ranking counts model
research attempts by unique catalogue task ID. When a catalogue identity is
ambiguous or absent, the ranking uses the experiment ID. `--all` includes
counts for each purpose alongside the model count. `--limit N` caps the ranking
rows in text and JSON. When the limit truncates the ranking, the terminal shows
how many rows are displayed. JSON includes the full count in `task_rankings_total`.
Totals and drill-down groups cover the full selection. Task and experiment
drill-downs omit the terminal ranking table when only one task matches.

A task or experiment filter adds per-attempt IDs and summaries within each
recorded experiment, case, condition, Harbor task, purpose, agent, model and
effort. The grouping uses the observation's task digest where available and the
Harbor task checksum for older results. Groups with neither record an unknown
task revision. Rewards stay inside these groups, including when different
experiments share a Harbor task name.

- **Outcomes and states** count every selected attempt. Outcome coverage counts
  pass and fail verdicts and shows unknown outcomes separately from no verdict.
- **Rewards** summarize reported numbers for completed attempts without a
  recorded partial result or exception. The eligible count includes attempts
  missing a numeric reward. Continuous rewards remain valid measurements when
  the binary verdict is unavailable. Execution errors are counted separately.
- **Timing and tokens** use available values over all selected attempts, including
  errors. Each field shows how many attempts reported it. Cached input is
  already part of input. Input plus output requires both fields.
- **Cost** is opt-in. `--with-cost` reads Harbor's reported USD field only for
  selected attempts whose raw result bytes match the selected evaluation hash.
  Coverage distinguishes missing, changed, unverified and unreported cost.
  A reported zero contributes to coverage and totals.

## Preview smoke cleanup

```sh
uv run med runs prune --registered-smoke
uv run med runs prune --attempt ATTEMPT_ID
uv run med runs prune --job .local/CAMPAIGN/jobs/SMOKE --json
```

Prune defaults to a dry run. Select exact job paths or indexed attempt IDs.
The plan lists scope, logical bytes, file count and protection reasons. The JSON
plan enumerates file paths and hashes for eligible jobs. An indexed attempt,
including a failed or diagnostic research run, stays protected. Historical run
roots, shared freezes, inputs and record folders are protected scopes.

Apply eligibility requires a registered smoke job in `.local/` or `.artifacts/`,
a terminal Harbor job result with the expected terminal trials, and a disjoint
scope with no tracked files or evidence references. Prune checks workbench
records, working-tree and staged files, and local metadata under both `.local/`
and `.artifacts/` (JSON, JSONL, TOML, Markdown, YAML and TXT). Each search
covers all selected candidates together. A reference inside one selected job
can protect another selected job. Unsafe file types also block apply. Terminal
Harbor receipts establish recorded completion. Check for live processes separately
and stop any external writer using the job before applying a plan.

After reviewing an eligible plan, repeat its exact selectors and add
`--apply PLAN_SHA256` using the digest shown in the preview. Apply checks
registration, terminal Harbor receipts, references, file identities and bytes again.
Select eligible smoke jobs individually if a larger plan includes protected
entries. Registry entries remain in place. A missing directory selected only
through the registry is reported as `absent` and skipped. Applying a reviewed
plan containing only absent entries succeeds with zero removals. An explicit missing
`--job`, an inaccessible path or a symlink blocks apply. If removal is interrupted, a reported
`.med-prune-*` holding directory may contain the remaining files.

Use [artifact retention](artifact-retention.md) for payloads with exact recovery
obligations.
