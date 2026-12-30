# Daily workflow

Follow [development setup](../CONTRIBUTING.md#setup), then inspect work from the
repository root:

```sh
uv run med list --kind group
uv run med list landmark
uv run med show anatomical-landmarks-br040
```

`uv run med` uses the installed package. With `.venv` activated, use `med` directly.
It discovers `workbench.toml` from the current directory; use
`med --root /path/to/workspace ...` from elsewhere. Inspection does not download
scans or start a model. Model execution requires an explicit `med run` without preview or `med batch --execute`.

## Find and capture ideas

Read the owning group's README and AGENTS.md, then search before researching again.
The [research design guide](research-design.md) covers references, controls and
what a result can support. For a new idea:

```sh
uv run med idea anatomical-landmarks idea-example --title 'Example' --question 'What is unresolved?' --source 'codex://threads/TASK'
uv run med decide idea-example parked --reason 'Needs adjudicated references' --actor assistant --source 'codex://threads/TASK'
```

Ideas are Markdown with a small TOML header. Keep prior findings, research/visual
links, decisions and reopening conditions concise. `--actor assistant` records a
recommendation; it cannot replace an accepted disposition. Use `--actor user`, or
`--accepted` with the actual user decision's source, only for an accepted decision.

## Author and run

```sh
uv run med new anatomical-landmarks my-study --title 'A focused question'
```

Edit the generated `experiment.toml`, `protocol.md` and `task/` under the group.
Link the experiment from the group's `presentation/catalog.json` with its task
definition and explicit scope; see [task taxonomy](task-taxonomy.md). A new
model/effort condition normally reuses a brief, while a changed contract may
need a separate definition or revision.
The config holds machine-used settings; the protocol explains the question,
inputs/reference, method, findings and limits. The scaffold's verifier and oracle
are placeholders. Implement them for the intended study; controls are required
before a nondiagnostic model launch. No hand-authored freeze, plan or dependency
graph is needed.

New tasks default to the local Linux ARM64 image
`tb3-longitudinal-runtime:codex-0.180.0` and a 3600-second agent timeout.
Build the generated `environment/Dockerfile` with `environment/` as its context.
The scaffold creates `/app/work` for scratch files and declares `/app/answer`
for collection. Compose overrides under `environment/` and `tests/` set
`services.main.init: true` to forward shutdown signals and reap children.
Harbor loads the second override for a separate verifier. Preserve the init
setting when adding services. Map any required task environment variables
explicitly in Compose. Keep solver credentials and proxies out of the
verifier. Qualify the complete topology before using it for new reads.
On shared Colima use the [guarded build](#shared-colima).
It installs the [preflight entry point](../src/tb3_medical/experiments/codex_preflight.py)
alongside the original web-search-disabled launcher. Using the bare base image
directly skips this step. Keep the generated files together when adding data,
Compose isolation or a separate verifier. A custom preparation method that
replaces the Dockerfile must explicitly adopt the new runtime and check.
Leave existing experiments and frozen tasks pinned. To migrate, create a new
revision and repeat route verification and controls.

For an authorized study, replace the example model and runtime paths:

```sh
uv run med run my-study --model openai/MODEL --effort high --diagnostic --preview
uv run med run my-study --model openai/MODEL --effort high --diagnostic --harbor /path/to/harbor
uv run med run my-study --agent oracle --harbor /path/to/harbor
uv run med run my-study --agent nop --harbor /path/to/harbor
```

Preview checks the selected task without launching. A launch snapshots its task,
assigns a fresh attempt and records the condition. Run records go under
`.local/run-records/` and appear in `med list` and `med show`. Each launch uses
one attempt with no automatic retry. Harbor, Docker and provider routing are
separately managed optional runtimes; maintenance and inspection never install them.
Keep secrets out of authored records.

A launch exits zero for a single, complete, checksum-bound verifier pass **or
fail**. Read `outcome` for the verdict. Infrastructure errors, missing, partial,
ambiguous or unbound observations exit nonzero. The JSON separates
`launcher_state`, `observation_state` and effective `execution_state`. Raw
`execution.json` still describes Harbor alone. Keep `collected` IDs for audit.
Callers must save stdout even when the command exits nonzero.

A managed trial must match the declared agent, model and reasoning effort.
A mismatch yields `condition_mismatch` and `no_verdict`. Inspect the task and
Harbor configuration before proceeding. A mismatched result cannot supply a
control or qualify a read.

The outer Harbor deadline adds the agent and verifier timeouts, the solver
build allowance, a separate verifier build allowance when applicable and
300 seconds for orchestration. The generated single-step task allows 4560
seconds in total. This leaves the inner agent timeout unchanged. On expiry
the launcher signals its own process group, allows up to ten seconds for
graceful exit, then kills remaining members. `launcher_timeout` never
authorizes a retry. Check the daemon and attempt directory for lingering
work before recovery. A stopped host process cannot prove container exit.

Read `timeout_seconds` and `phase_seconds` in new execution receipts.
`launcher` includes the whole Harbor process. `handoff` spans agent finish
to verifier start, including artifact transfer and solver shutdown in
separate mode. `verifier` includes the verifier environment lifecycle.
Missing phase timestamps give null or absent durations. Compare equivalent
toys and inspect both handoff and verification before tuning teardown.
Keep the separate verifier and the declared networks and capabilities.

### Shared Colima

Start with `uv run med doctor`. This reports the selected Docker route alongside
default Colima disk space, base identity, running container count, cooperative
owners, recent model conditions and errors. A null probe means unknown.
It does not inspect credentials, test entitlement or send a prompt.

For the default profile, explicitly select `DOCKER_CONTEXT=colima` or the
default Colima socket via `DOCKER_HOST` for Harbor. Only explicit selections
enable disk admission on launches. Other Docker routes keep their own policies.
For an authorized build, use:

```sh
uv run med runtime build path/to/task/environment --reserve-mib 2048
```

This builds on default Colima with networking disabled for build steps and
returns the image ID. Pin that ID in the prepared task. Budget three copies of
the context plus the requested margin (default 2 GiB). Launches budget three
copies of the task plus 1 GiB. These estimates cover typical staging and
extraction. Increase the margin for expansive layers. Nothing prunes caches,
changes quota or starts Colima.

Builds, individual launches and the full batch queue hold per-user leases
in the shared OS temporary directory. Concurrent reservations count against
free space. OS locks expire on process exit. For an explicitly authorized
shutdown, `uv run med runtime stop` requires exclusive access and zero running
containers. Check other owners first. Raw Docker commands, older supervisors,
other users and processes with a different temporary directory do not share
these locks. Never infer that a daemon is idle from a container count alone.

### Independent case batches

Use a batch even for one case when automatic replacement is authorized.
Plan the cases with the same model and effort. Include replacement reads
in the budget. Pass `--transport-retries 0` for a strict one-read limit.

```sh
uv run med batch my-study --id audit-01 --case a --case b --jobs 2 --transport-retries 2 --model openai/MODEL --effort high --diagnostic --harbor /path/to/harbor --agent-env-file /private/path/profile.json
```

The default prints a plan only. Follow the [launch rulebook](#local-codex-launch-rulebook)
before adding `--execute`. Keep the staged login available until all workers
exit. Concurrency defaults to one. Each case uses the ordinary single-launch
controls and stores its own collected evidence. Results include per-case
attempt IDs and counts. Batch exit is nonzero if any case remains blocked,
pending or unresolved. A verifier failure is a completed execution.

Each case has two independent retry budgets. Both are bounded to 0–2.

| Option | New batch default | Required evidence |
| --- | --- | --- |
| `--preflight-retries` | 0 | Exact transient catalog rejection before inference, with no session or answer files |
| `--transport-retries` | 2 | [Watchdog stop](#websocket-fallback) after a confirmed fallback, without an answer |

Both retry paths require a single bound trial, a terminal receipt and a
hash-verified Harbor `artifacts/manifest.json` confirming collection of the
standard answer directory or its parent. The answer directory must be
present and empty. A failed transfer, missing or malformed manifest,
conflicting session completion or uncertain delivery blocks replacement.
The manifest is metadata. For a preflight retry, any other artifact file
or session file still vetoes dispatch.

Each replacement starts a fresh session with the same frozen task and model
settings. Keep the original attempts, exposures and costs. A replacement
after a turn has started consumes an additional read. Never count the
interrupted attempt as a negative finding or a model failure. A normal
verifier failure, an unknown interruption or an old unmarked log cannot
trigger replacement. Existing plans without a transport budget retain zero.

Inspect a batch without credentials or a launch lease with
`uv run med batch status --id audit-01`. The summary shows checkpoint
status, the latest visible phase, last file activity, attempt count,
replacement budgets and failure reasons. A replacement counts when it
starts. File timestamps can lag a running container. Confirm process ownership
before acting on apparent inactivity.

For interrupted or blocked work:

1. Inspect the attempt with `med runs show`. Once the writer has stopped,
   [collect](#collect-and-inspect) any final result from the same trial.
2. Restore the authorized credential and transport. Repeat the original
   batch command with `--execute --resume` and all original settings.
   Resume verifies the latest observation of the sole trial, its files,
   receipt, frozen task and launch condition. A verified final verdict
   can close a previously missing or partial result, including one collected
   after a keyboard interruption. This keeps the original launcher receipt.
3. New attempts record batch ID and position independently of the mutable
   checkpoints in `.local/batches/ID/`. Missing, shortened, reordered or
   conflicting history stops dispatch. Resume reconciles earlier plans
   without indexed attempts but cannot dispatch fresh work from them.
   Investigate unresolved evidence with the study owner. Never edit a
   checkpoint or choose a fresh batch ID to replenish a budget.

### Local Codex launch rulebook

#### Preflight

1. Confirm authorization, active ownership, model and effort. Check Codex quota
   once at the start of the task run, before model dispatch. If less than 20%
   remains, propose a specific less costly model or effort and a shorter timeout
   (normally 30 minutes), and ask the user to choose before launching. Keep the
   authorized model and effort until the user accepts a change; record an accepted
   change as a separate experiment condition. Do not poll quota during the run or
   stop an in-progress attempt solely because the balance crosses 20%. The
   default attempt timeout remains one hour (3600 seconds). If quota cannot be
   read, report that limitation and use the otherwise authorized settings.
2. Inspect the solver image, Codex version, `task.toml` and
   `environment/docker-compose.yaml` when present. Check the requested model
   in the [solver catalog](#solver-catalog) with the intended login and transport.
   Neither a host listing nor an offline `--preview` verifies the container.
3. For a new or repaired route, run one bounded toy with the same image, network,
   capabilities and verifier arrangement. Require a completed turn, correct
   shell-produced answer and passing verifier before the medical attempt.
   For an imaging route, check that the solver opened the synthetic image.

#### Solver catalog

Check the local base before building. The ARM64 image used on 2026-12-29 had
ID `sha256:47dfd115c9965f3f91c64216699ab1df1bc5b689995141acf74ad6a216b3fa79`.
It extends `tb3-longitudinal-runtime:validated-v1` with the Linux ARM64 Codex
0.180.0 binaries under `/opt/codex`. The tag is local to the Docker daemon.
If missing, obtain the verified image or qualify a replacement before launch.
Do not silently fall back to the old client.

```sh
docker image inspect tb3-longitudinal-runtime:codex-0.180.0 --format '{{.Id}}'
```

For a catalog-only check, run `codex preflight --model openai/MODEL` **inside
the built solver** with the intended transport and a fresh, private
`CODEX_HOME` containing the staged login. Discard that home after the check.
This command sends no inference prompt. Harbor supplies a fresh home for each
trial. The generated launcher repeats the check automatically on `codex exec`
after Harbor stages auth and before sending the instruction.

- With ChatGPT login, the launcher requires the pinned client, successful
  `codex login status` and an exact visible model slug in a newly fetched
  `models_cache.json`. A stale cache or bundled `codex debug models` output
  cannot establish access. The model and effort are forwarded unchanged.
  New wrappers check a configured HTTPS proxy's TCP readiness and allow
  up to three catalog probes in the same home with one- and two-second
  backoffs for proxy unavailability, missing cache or timeout. Invalid
  login, version, catalog or slug stops dispatch. Catalog-only success and
  exhausted transient checks report probe count and elapsed
  milliseconds. No retry sends an inference prompt.
- With API-key auth, it checks the client and local login only. Verify model
  access on that provider's route separately.
- On 2026-12-29 the generated solver listed `gpt-6.3-astra` and `gpt-6.2-sol`
  with the tested ChatGPT login and rejected a nonexistent slug. Inference and
  image handling still require the authorized toy above.
  The [five-scan protocol](../groups/longitudinal-reading/experiments/ct-series-read-v1/protocol.md)
  records later synthetic image delivery with that earlier wrapper.
  The [seven-scan study](../groups/longitudinal-reading/experiments/ct-seven-v1/protocol.md)
  resumed after the default profile grew from 50 to 100 GiB. The initial
  disk-blocked checkpoint is historical. Neither check qualifies a newly
  built wrapper.

#### WebSocket fallback

The generated solver watches the live JSON stream from `codex exec --json`.
Use `/app/answer/` for deliverables and keep scratch work elsewhere. For
custom output paths adapt and qualify the wrapper before enabling retries.
Earlier images keep their original behavior, including the previous half-second
wait where applicable. Rebuild a new task revision and
verify with a bounded synthetic image before medical use.

| Signal | Action |
| --- | --- |
| Reconnecting, a closed WebSocket or a slow command | Keep monitoring. These alone never stop a read. |
| Active turn emits an `item.completed` error starting with `Falling back from WebSockets to HTTPS transport.` | Wait five seconds for progress or completion when no answer is present. On expiry stop the solver process group and leave Harbor to collect evidence. |
| Successful command completion after fallback | A structured completed command with exit code zero gives another 30 seconds of idle time. Failed commands and repeated warnings add no time. All grace ends within 180 seconds of the first fallback or at the original timeout, whichever is earlier. |
| Answer already present or output status uncertain | Allow up to 180 seconds from detection, bounded by the original timeout. A second warning cannot extend the grace period. Preserve output for review if the grace period expires. |
| Turn completes | Let the verifier and collection finish. Never replace a completed turn. |

The wrapper writes `TB3_CODEX_TRANSPORT_DEGRADED` in `agent/codex.txt` only
when it stops a client. Collection records an infrastructure error with
`no_verdict` even if Harbor ran the verifier. For replacement, require a
single bound trial, the original log with the structured fallback and final
`answer=absent` marker, no completed turn or saved answer, and unchanged
input and evidence hashes. A timeout on its own is ineligible. Inspect
`failure_reason` and `retryable_transport` on the attempt result. A single
`med run` stops early but leaves replacement to the operator. In a batch,
let the checkpoint owner handle replacement and never start a second writer.

#### Authentication and network

| Setting | Rule |
| --- | --- |
| API key | Harbor's default auth path uses `OPENAI_API_KEY`. |
| ChatGPT login | Set `CODEX_AUTH_JSON_PATH`, or `CODEX_FORCE_AUTH_JSON="1"` for the default cache. |
| Direct networking | Use the verified container-reachable proxy for that task. |
| Isolated proxy sidecar | Inherit Compose's proxy, such as `http://transport:3128`. Do not override it with a host/LAN proxy. |
| Restricted capabilities | Uploaded auth may retain the host owner. With `cap_drop: [ALL]`, even container root may be unable to read a host-owned 0600 file. Use the temporary-copy recipe below. |

`med run --agent-env-file PATH` accepts a flat JSON object of string values:

- Relative paths resolve from the workbench root.
- Values become Harbor `agents[].env`; host proxy variables are not automatically forwarded.
- Preview validates settings and shows key names only; it does not test login or connectivity.
- Values remain in local runtime files; keep profiles private and out of Git.
- Reuse settings only when the task's network and permission requirements match.

#### Temporary auth copy for restricted containers

- Copy the existing login into a fresh **0700 host directory**; set only the copy to **0644**.
- Pass the copy through `CODEX_AUTH_JSON_PATH`; leave proxy settings to the task's Compose file.
- Keep the copy until Harbor exits, then remove it. Never print credentials or change the original file's permissions.

Run from the repository root with an authorized experiment, model and effort:

```python
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory(prefix="tb3-codex-auth-") as directory:
    private = Path(directory)
    auth = private / "auth.json"
    shutil.copyfile(Path.home() / ".codex/auth.json", auth)
    auth.chmod(0o644)
    profile = private / "agent-env.json"
    profile.write_text(json.dumps({"CODEX_AUTH_JSON_PATH": str(auth)}))
    profile.chmod(0o600)
    subprocess.run([
        ".venv/bin/med", "run", "my-study",
        "--model", "openai/gpt-6-astra", "--effort", "medium",
        "--harbor", str(Path(".venv/bin/harbor").resolve()),
        "--agent-env-file", str(profile), "--diagnostic",
    ], check=True)
```

This starts a model. Add `--preview` for validation without inference.

#### Failure checks

| Symptom | Check first |
| --- | --- |
| Missing key / 401 | Selected auth method and whether the solver can read the uploaded credential |
| Network unreachable | Compose isolation and whether an agent override replaced the sidecar proxy |
| Model rejected / metadata missing | Exact client version and route used by the failing attempt |
| `TB3_CODEX_PREFLIGHT_FAILED` at start of `agent/codex.txt` | Inspect the reason locally. Collection records an execution error even if Harbor continued to the verifier and wrote a zero reward. |
| `TB3_CODEX_TRANSPORT_DEGRADED` | Follow the [WebSocket fallback rule](#websocket-fallback) and inspect the remaining batch budget. |
| Turn completes but no reward | Verifier image, test script and output permissions |

Retain execution errors and fix the failing layer before retrying. These errors
alone do not prove model failure or account-wide unavailability.

[Verified routing incident and evidence](../groups/lesion-localization/history/2026-09-23-codex-routing.md).

### Controls and interpretation

Diagnostic runs may precede controls. A model run without `--diagnostic` requires
an oracle pass and expected no-op failure for the exact task, and an assessment
other than `needs_review` or `invalidated`. These local checks do not certify
submission eligibility. Diagnostic origin remains visible after reassessment.

Control reuse also respects the supplying experiment's review state, including
reuse by a different experiment with identical task bytes. A questioned or
invalidated supplier needs explicit scoped reassessment before its controls become
eligible again. A neutral reset cannot clear an adverse assessment. Never-assessed
controls remain eligible when their current execution evidence and exact task
binding satisfy the checks.

The latest execution/result observation governs an attempt. A later incomplete,
erroneous or unbound observation does not fall back to an earlier passing result;
a separate valid control attempt may still satisfy the requirement. Saved-output
replays and comparative/trace reviews are separate observations. An operational
launcher failure retains its receipt and returns a nonzero CLI exit status; a
normally completed model attempt may have a failing scorer outcome without being
an operational command failure.

## Collect and inspect

[Inspect indexed runs](runs.md) to filter attempts, read observation history,
locate local traces and compare recorded executions.

For authorized pickup, monitoring or recovery of an existing job, use
[babysit](../.codex/skills/babysit/SKILL.md). Start from its attempt or handoff
and reconcile live ownership before dispatching more work.

`med collect EXPERIMENT RESULT.json ...` imports externally launched Harbor
outputs or collects after interruption. Repeated collection preserves attempt
identity and appends changed observations. Partial results and execution errors
remain distinct from scorer failure.

Collecting the unchanged latest result is a no-op. If the result changes and later
returns to earlier bytes, collection appends that return as a new observation;
the older observation remains intact.

When an attempt belongs in the durable research history, run
`med retain ATTEMPT [ATTEMPT ...]` with the chosen model and control attempts.
This copies their freeze, attempt and evaluation records into their owning
experiments for review before staging. Local copies and raw evidence keep their
original paths. To retain additional observations collected later, repeat the
same command.

### Harbor Hub job sharing

Existing local runs are Harbor **jobs**, not Harbor datasets. To inventory their
upload format and inspect one job before using Harbor Hub's trace viewer:

```sh
uv run med hub scan
uv run med hub scan --purpose smoke
uv run med hub scan --purpose research
uv run med hub inspect ATTEMPT_ID
uv run med hub inspect runs/EXISTING-JOB
```

The scan reports job purpose separately from upload readiness. It uses recorded
attempts and their latest execution observations to identify model research jobs
and oracle or no-op controls. For historical imports it matches the trial result
path to a unique attempt. Unlinked trials or conflicting purposes leave the
job purpose `unknown`. A smoke registration takes precedence and preserves
any known experiment link. To label known
runtime smoke checks, put their workspace-relative job directories in the
`jobs` array in the local file `.local/smoke-jobs.json`. The scan includes those
jobs even when they live outside the usual Harbor directories.

`inspect` lists the files in Harbor 0.14's job/trial upload archives, their total
size and any structural blockers. `ready_for_content_review` means the job is
complete and the listed JSON has no nonempty `env` object. It does **not** mean
that logs, trajectories, artifacts, images or source licenses permit transfer.
Review those files and the underlying data terms before uploading; private Hub
storage is still an external transfer. Jobs with copied agent environment values
are blocked because Harbor uploads job config, trial config and trial result data.
The original jobs and research records are never rewritten by this inspection.

After that review, use the exact local attempt ID or job path:

```sh
.venv/bin/harbor auth login
uv run med hub upload ATTEMPT_ID --reviewed
# Public visibility requires an additional explicit flag:
uv run med hub upload ATTEMPT_ID --reviewed --public
```

The command passes `--private` explicitly by default. It invokes Harbor's
existing upload CLI; it does not publish task or dataset packages. Re-uploads
are idempotent in Harbor, but an explicit visibility flag can update a job's
Hub visibility. Inspect the current Hub job before re-uploading when visibility
matters. Source and evaluator packages need a separate redistribution and
solver/reference-boundary review before any dataset publication.

```sh
uv run med show my-study
npm run frontend:build
uv run med present --serve
# Open http://127.0.0.1:8765
```

Reads parse known metadata and show stored status and timestamps. They do not poll
jobs, inspect Docker or rehash all raw evidence. An old running observation is not
proof of a live process. The [shared vocabulary](status-vocabulary.md) defines the
progress/assessment badges and the attention queue.

## Review conclusions

```sh
uv run med issue ATTEMPT_OR_EXPERIMENT --reason 'Specific reproduced defect' --evidence path/to/receipt.json
uv run med review EXPERIMENT usable --reason 'Narrower conclusion survives' --scope 'Cases and claims retained' --resolves ISSUE_ID --evidence path/to/reassessment.json
```

Issues name affected runs and flag the experiment and dependent summaries/exports.
Reviews record scoped assessments without changing old scores. Unassessed evidence
creates no review task; an acknowledged withdrawal may remain invalidated without
occupying the attention queue. A narrower conclusion needs explicit reassessment.

To reassess a diagnostic attempt against later controls, add
`--qualify-attempt ATTEMPT_ID` to a review. It checks the selected task binding,
unchanged inputs, completed scoring and matching controls. Reuse for submission
still depends on the target's requirements.

You may resolve an issue and qualify an attempt in the same scoped `usable`
review. The command checks the proposed resolution in memory and publishes the
review only if every requested qualification succeeds. It does not briefly expose
an optimistic usable assessment on failure.

Continue with [reproduction and presentation](reproduce.md) for saved-output replay,
views and media, use the [evidence explanation workflow](evidence-explanations.md)
for a pinned result/GT/trace explanation, or continue to
[exports and submission](submission.md) for a fresh package.
For code/docs changes, follow [contribution checks](../CONTRIBUTING.md). Neither
routine validation nor documenting a proposal authorizes an experiment.
