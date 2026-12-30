# Architecture

tb3-medical is a local, file-backed research workbench. Groups own the scientific
question and evidence; the Python package provides a common workflow; a static
frontend makes the records and explanations browsable. JSON, TOML and Markdown
source records are authoritative. There is no separate database or application
server holding research state.

Read this page for component responsibilities and data flow, the
[repository layout](repository-layout.md) for file placement, and the
[daily workflow](workflow.md) for commands. [Governance](governance.md) defines
evidence retention and ownership.

[Coding style](coding-style.md) defines contract, validation and reuse rules.

The [Repo Canvas map](../.repo-canvas/architecture.json) is a source-backed visual
projection of these responsibilities, with nested scopes and source references.
It is not an exhaustive import graph; this guide and the owning code define the
contracts. Its annotations retain review limits and evidence boundaries.

## System map

```mermaid
flowchart TD
    CLI[med CLI] --> Core[Record loading and current-state projection]
    Records[Groups, datasets, discussions and export records] --> Core
    CLI --> Workflow[Prepare, freeze, run and collect]
    Workflow --> Methods[Declared experiment method]
    Workflow --> Runtime[External Harbor / Docker / model runtime]
    Runtime --> Raw[Local raw outputs and execution receipts]
    Raw --> Collect[Collect observations]
    Collect --> Records
    Workflow --> Records
    CLI --> Review[Issues and scoped reviews]
    Review --> Records
    Core --> Presentation[Static workbench and Task Explorer build]
    Content[Group stories, briefs, figures and shared UI assets] --> Presentation
    Presentation --> Browser[Read-only browser]
    CLI --> Export[Verified bundle or export]
    Core --> Export
    Raw --> Export
```

Arrows show service calls and data flow, not a strict import hierarchy. In
particular, the portable-package adapter calls the reproduction module to append a replay
observation. A static page build is derived output; it does not execute studies or
write research decisions back from the browser.

## Research records and current state

| Entity | Responsibility |
| --- | --- |
| Group | Enduring question and ownership of ideas, methods, experiments, findings and presentation. |
| Idea and decision | Proposed work, prior findings, disposition and who accepted or recommended it. |
| Dataset | Source/release, sample selections, receipts and access/reference limits. Experiments own exact transformations and solver visibility. |
| Experiment | A defined condition or comparison, protocol, task inputs and declared execution/reproduction support. |
| Freeze and attempt | Exact task-file identity and one execution under a recorded model/runtime condition. |
| Evaluation | An observation about an attempt, such as execution status, scored result or saved-output replay. |
| Issue and review | A problem affecting named evidence and a scoped assessment of what conclusions remain supported. |
| Finding and export | A claim or package with explicit links to the experiments it depends on. |

[core.py](../src/tb3_medical/core.py) discovers local and retained records
through `RECORD_GLOBS` and validates their kinds and required fields. A
byte-identical retained copy and its local original resolve to one record.
Other duplicate IDs are rejected. Local run records are visible when their
owning experiment is present in the checkout.
`projection()` combines stored decisions, evaluations and reviews into `current`
state for the CLI and presentation. [vocabulary.json](../src/tb3_medical/vocabulary.json)
defines shared status axes; the [status guide](status-vocabulary.md) explains them.

The latest execution/result observation governs an attempt. A replay or trace
analysis is a separate observation, not a fresh execution. Reviews propagate
attention through explicit experiment links without rewriting original scores.
Inspection reads stored metadata and timestamps; it does not poll jobs or audit
all raw files. Missing local inputs are reported by the operation that needs them.

## Package responsibilities

The installed entry point is `med = tb3_medical.cli:main` in
[pyproject.toml](../pyproject.toml). `core.workspace()` finds
[workbench.toml](../workbench.toml) above the current directory, or uses `--root`.

| Component | Owns |
| --- | --- |
| [cli.py](../src/tb3_medical/cli.py) | Root parser, shared output and exit status. [Explainer CLI](../src/tb3_medical/explainers/cli.py) owns the `story` and `explainer` parsers and dispatch. `build_parser()` does not execute commands. |
| [core.py](../src/tb3_medical/core.py) | Record validation, relationships, current-state projection and idea, decision and issue writes. |
| [storage.py](../src/tb3_medical/storage.py) | Workspace path containment, serialization, SHA-256, atomic exclusive publication and explicit replacement writes. It knows nothing about experiments or runtimes. |
| [tasks.py](../src/tb3_medical/experiments/tasks.py) | Experiment scaffolding, validation and exact task snapshots. Launch preparation freezes the selected file hashes and uses that snapshot for Harbor and the attempt record. |
| [codex_preflight.py](../src/tb3_medical/experiments/codex_preflight.py) | Default solver image and standalone entry point copied into new tasks. Checks the client and ChatGPT catalog inside the solver before dispatch. The Harbor importer recognizes its failure marker. |
| [controls.py](../src/tb3_medical/experiments/controls.py) | Exact-task controls and scoped review writes. All attempts in a proposed review are qualified against one record projection, with evidence files verified at use. |
| [reproduction.py](../src/tb3_medical/experiments/reproduction.py) | Bundle lineage and saved-output replay records for portable task packages. |
| [methods.py](../src/tb3_medical/experiments/methods.py) | `ExperimentMethod` and explicit `landmarks` / `task_package` adapters for prepare, evaluate, replay and view. |
| [harbor.py](../src/tb3_medical/harbor.py) | Read external Harbor results and classify execution/result evidence for collection. |
| [runs/](../src/tb3_medical/runs/) | [Execution, collection and retention](../src/tb3_medical/runs/execute.py), indexed attempt summaries, execution history, local trace lookup, comparable statistics and reviewed smoke cleanup. |
| [hub.py](../src/tb3_medical/hub.py) | Inventory Harbor upload payloads and gate explicit, reviewed Hub job uploads. |
| [landmarks.py](../src/tb3_medical/experiments/landmarks.py), [scoring.py](../src/tb3_medical/scoring.py), [score_ct.py](../src/tb3_medical/score_ct.py), [score_mri.py](../src/tb3_medical/score_mri.py) | Native landmark inputs and views, answer contracts and scoring. |
| [task_package.py](../src/tb3_medical/task_package.py), [packaging.py](../src/tb3_medical/packaging.py) | Portable task recovery/evaluation and selected-input exports with manifests and hashes. |
| [evidence.py](../src/tb3_medical/evidence.py) | Pinned evidence inventories and explanation artifacts. |
| [artifact_retention.py](../src/tb3_medical/artifact_retention.py) | Bounded artifact inventories, deduplicated recovery stores and explicitly authorized retirement. |
| [presentation/site.py](../src/tb3_medical/presentation/site.py), [presentation/showcase.py](../src/tb3_medical/presentation/showcase.py), [presentation/catalog.py](../src/tb3_medical/presentation/catalog.py), [presentation/briefs.py](../src/tb3_medical/presentation/briefs.py) | TB3 Medical Workbench build, standalone TB3 Medical Showcase (`--profile pages`), catalogue composition, validated briefs and the Task Explorer. The catalogue retains each entry’s declaring file for authoring and batch lookup. |
| [presentation/contracts.py](../src/tb3_medical/presentation/contracts.py), [presentation/frontend.py](../src/tb3_medical/presentation/frontend.py) | Canonical browser payloads, runtime validation, generated TypeScript and the frontend build command. Packaging reads verified renderer bytes from [presentation/frontend_assets.py](../src/tb3_medical/presentation/frontend_assets.py). |
| [explainers/stories.py](../src/tb3_medical/explainers/stories.py), [explainers/authoring.py](../src/tb3_medical/explainers/authoring.py), [explainers/batches.py](../src/tb3_medical/explainers/batches.py) | Parse-once story compilation, explicit recipe semantics, unbound drafts, selected dependency snapshots and typed export-receipt verification. |
| [explainers/queue.py](../src/tb3_medical/explainers/queue.py), [explainers/reviews.py](../src/tb3_medical/explainers/reviews.py) | Scope-filtered live queue, explicit per-entry dependency deferral, pinned production/regression packets and evidence-checked reviewer sign-off. |
| [datasets/registry.py](../src/tb3_medical/datasets/registry.py), [datasets/previews.py](../src/tb3_medical/datasets/previews.py), [presentation/media.py](../src/tb3_medical/presentation/media.py) | Dataset source/receipt contracts, pinned previews and explicit local media operations. |
| [workload.py](../src/tb3_medical/workload.py) | Read-only, local workload report over an external Codex Usage Tracker index and workbench med results; generated output stays under `.local/`. |
| [presentation/](../presentation/README.md) | React/TypeScript views, shared styles, reusable teaching assets and tour renderers; scientific stories and internal briefs live with groups. |

`types.Document` represents extensible JSON/TOML objects. Checked function
signatures do not replace domain validation: `storage.read_object()` verifies
object shape, then the owning validator checks its fields. `storage.read()` also
supports arbitrary serialized payloads. `core.project_records()` derives state
from already-loaded records without altering them; `projection()` is its
workspace-loading entry point. Harbor normalizes raw trial JSON into an
`ImportedTrial` model, and collection serializes it only when writing an
evaluation. Collection resolves candidate ownership into a verified task binding
and a final observation state before `evaluation_from_trial()` projects the
persisted record. Task validation and imported result-state mapping return named
dataclass values.
Static imports across `tb3_medical` must remain acyclic, including imports inside functions.
The [package import check](../tests/test_package_imports.py) reports a dependency chain on failure.
Import storage operations from `storage` and `MedicalError` from `errors`.
Collection derives attempt ownership from retained execution receipts; callers
do not supply a binding override. The `py.typed` marker ships package annotations;
optional imaging/model dependencies remain separately provisioned.

Renderer freshness covers maintained browser code and bundled assets. A selected
story pins its own sources and compiler implementation/runtime lock context;
capture/encoder inputs belong to export snapshots. Whole-catalogue validation
remains a build gate without making every narrative an input to every bundle.
Canonical sample selection is a pure tooling function; the existing export bridge,
player and stage own capture. Explorer UX captures retain their distinct surface.
See [canonical explainers](../presentation/EXPLAINERS.md) for compatibility and
review semantics. These snapshots verify current sources and never assign
scientific or visual acceptance.

## Execution, presentation and export boundaries

1. **Inspect:** `med list` and `med show` use the record projection. `med check`
   validates records and presentation contracts without launching a model.
   [`med runs`](runs.md) inspects indexed attempts and locates their local traces.
2. **Execute an authorized study:** `med run` validates the selected task, checks
   controls for a nondiagnostic model run, freezes exact task bytes and launches
   the declared Harbor executable. A fresh attempt is recorded before execution;
   runtime config/logs/payloads stay under `.local/attempts/`. There is one attempt
   per launch. [Batch execution](../src/tb3_medical/runs/batch.py) uses that
   same path for each case. Planning shares one catalog snapshot and one hash
   inventory per task directory. Dispatch validates inputs again. Independent
   attempt records bind batch ID and position so resume can verify checkpoint
   order and retry budgets. [Supervision](../src/tb3_medical/runs/supervision.py)
   bounds the Harbor process group and reports observed phases. The [solver wrapper](../src/tb3_medical/experiments/codex_preflight.py)
   owns WebSocket fallback detection and stops only its own client group.
   Harbor collection binds the requested agent, model and effort and retains
   the stop evidence. The batch runner checks [retry evidence](../src/tb3_medical/runs/retry.py)
   including the artifact manifest
   before [replacing a read](workflow.md#websocket-fallback).
   [Runtime coordination](../src/tb3_medical/runs/runtime.py) owns cooperative
   leases, storage admission and read-only route diagnostics.
   See the [operating guide](workflow.md#shared-colima).
3. **Collect and assess:** collection retains attempt identity and appends changed
   observations; collecting the unchanged latest result is a no-op. Execution
   errors and partial results remain distinct from scorer failure. Issues and
   reviews change supported conclusions without replacing the retained outcome.
4. **Explain:** `med present` builds static pages and `records.json` from records,
   group stories and shared assets. It includes the Task Explorer; `med brief
   build` also builds that explorer independently. `--serve` serves generated
   files on localhost. Local-media inclusion is explicit; builds do not download
   missing scans or perform inference. The separate `--profile pages` path builds
   TB3 Medical Showcase directly from its manifest, recorded frames and
   dataset records. Only the local-media preview compiles full native story plans.
   Neither path assembles the Workbench catalogue or ledger.
5. **Recover or export:** `med bundle` uses declared reproduction support;
   `med export` uses a recipe with pinned Git/artifact origins. Both target fresh
   destinations. `med verify-package` checks a package without discovering a
   workbench first. Verification or saved-output replay does not certify a fresh
   model run or submission readiness. See [reproduction](reproduce.md).

Task instructions and environment inputs are solver-visible; evaluator references
and oracle solutions have separate roles. Group authoring guidance and result
explanations must not silently become solver inputs. Dataset provenance alone
does not define that visibility boundary; the experiment/task contract does.

## Extending the system

The accepted design uses ordinary modules, directories and compact authoring
records. Generate snapshots, receipts and export manifests during operations;
do not make authors maintain them by hand. Retain historical execution records
without requiring a native implementation for every old trial. Extract scientific
helpers when maintained methods demonstrate reuse. Follow the
[development checks](../CONTRIBUTING.md#checks); selected runs, replays and exports
validate their own inputs. [Governance](governance.md#lifecycles) separates current
implementation, research sources, immutable evidence and disposable output.

Keep command syntax in `cli`, reusable operation logic in its owning service, and
scientific record fields with their validators. Add task-specific preparation,
scoring and inspection to a group method first. Extend `ExperimentMethod` when
another maintained method needs its operations, with explicit selection in
`method_for()`. Run execution and collection belong in `runs.execute`.
An authored task can also declare `task_path` and an explicit `prepare_command`
without introducing a new method adapter.

Use normal package imports for shared code. Two deliberate portability boundaries
remain: `task_package.py` is copied into bundles as `reproduce.py`, and the
[LiteMedSAM adapter](../src/tb3_medical/skills/litemedsam/scripts/segment.py) runs in
its separate runtime. Both stay free of workbench imports. Historical authoring
modules may mutate evidence on import and must not become inspection dependencies.

Update this map when entry points, storage boundaries or component ownership
change. Update the layout guide when a canonical home changes, and use the
[contribution checks](../CONTRIBUTING.md#checks) for the affected surface.

## Canonical explanation projection

`explainers/stories.py` parses group-owned story scripts, explicitly resolves
shared teaching fixtures and projects Python-owned browser plans. The existing
typed task-visual feature and Three.js stage render them; the existing media
exporter accepts a story source. See [the explainer contract](../presentation/EXPLAINERS.md).

`med story` uses [explainers/authoring.py](../src/tb3_medical/explainers/authoring.py) for
unbound drafts and compiler checks, and
[explainers/batches.py](../src/tb3_medical/explainers/batches.py) for selected export batches
and receipt verification. Draft creation and compilation share `recipe_policy()`
in `explainers/stories.py` for asset-pack binding, story provenance and reference
policy; asset-level provenance remains with asset validation.
Drafts do not alter catalogue bindings; batch checks do
not assign visual acceptance. The batch runner invokes the existing exporter and
stops on source changes or the first execution failure.

Frontend build freshness is per entry. The builder validates the full canonical
story catalogue first, then records each renderer's transitive files, shared build
inputs, consumed source-pack evidence, glob directory membership and emitted
outputs. Adding or changing an unrelated asset does not stale a selected renderer.
Glob membership is conservative within each glob's source directory. Unsupported
side dependencies (CSS preprocessing/imports/URLs, worker builds, variable imports
and `new URL(..., import.meta.url)` assets) fail the build until their dependencies
are captured; direct `?raw`, `?url` and `?inline` imports are tracked.

Schema-2 export batches pin the selected renderer identities. Their whole frontend
manifest hash records build provenance, so an unrelated rebuild does not invalidate
the selected identities. Schema-1 batches retain their original global checks;
historical receipts, story dependencies and visual acceptance are never rewritten.

[skill_checks.py](../src/tb3_medical/skill_checks.py) checks portable skill resources
and optionally compares installed mirrors. It never installs skills or runs their
workflows; canonical ownership remains with the repository skill directories.

## Local artifact retention

`artifact_retention.py` owns retention jobs, occurrence manifests, compressed
objects keyed by SHA-256, integrity verification and fresh restoration. `cli.py`
exposes these operations through `med artifacts`. Packing preserves sources;
explicit `retire` verifies the pinned manifest, stored objects, restored copy and
current source before removing enumerated files. The module reuses `storage.py`
path and publication primitives; scientific acceptance remains unchanged. See
[artifact retention](artifact-retention.md) for the provenance and recovery contract.
