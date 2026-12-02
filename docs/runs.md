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
unknown purposes. An explicit attempt ID works with any purpose. Smoke status
comes from the local Harbor job registry. Use `med hub scan` to discover
unindexed jobs.

Filters match exact values. `--task` accepts a meaningful Harbor task ID or a
unique catalogue task link. When an experiment links several catalogue entries,
show displays their roles and scopes. Case (including a recorded `default`),
experiment, group and Harbor task name are independent fields. List sorts newest
first, with ties ordered by attempt ID. Other sorts include `oldest`,
`duration` (total seconds), `reward` and `tokens` (input plus output).
Missing sort values go last.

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
