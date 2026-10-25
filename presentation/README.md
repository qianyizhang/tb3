# Medical presentation

Groups own authored stories, source-linked cards, figures and source notices.
This directory owns the React/TypeScript index and Task Explorer, reusable visuals,
and interactive tour renderer. Run `npm ci` and `npm run frontend:build`, then
`uv run med present --serve`; add `--local-media` after restoring tour inputs.
See [frontend development and contracts](frontend/README.md) and the
[reusable teaching asset home](assets/README.md).

All seven stories have portable prose. Six retain scientific figures and guided
tours; longitudinal reading remains exploratory. `med check --assets` verifies
17 exact figure extractions when needed. `med media prepare` restores the retained
derived tour snapshot from its canonical input manifest, and `med media check`
checks its display invariants. Missing local inputs never trigger downloads.

The CLI and frontend consume the same status vocabulary. Group stories display
current experiment review flags beside the authored historical synthesis. Runtime
reads do not hash every evidence file, poll jobs or use pathname relocation maps.
Historical source locators remain provenance, not fallback file resolution.

The overview, task catalogue, dataset reader and research stories share navigation
and the visual foundations in `ui.css`. Page styles own their content layouts;
the standalone Task Explorer embeds the same foundations so it needs no remote
fonts or style assets. Keep task, dataset and evidence links usable in both
standalone and integrated builds, including keyboard and narrow-screen navigation.

Use [the media guide](tours/TOOL.md) for declared rendering dependencies and
`npm run media -- --help` for video/still options. Generated arrays and videos stay
local; static figures remain in Git. The old interview is recoverable through
`archive/manifest.json`. Literature context is recorded in
[the editorial source notes](editorial/external-source-notes.md).

## Task Briefs and task navigation

The [Task Brief rulebook](task-explorer/RULEBOOK.md) defines compact explanations
with explicit assistance and input-first visuals. The source survey lives under
`presentation/external-tasks/`; internal briefs stay with groups.
The [task taxonomy](../docs/task-taxonomy.md) separates capabilities, research
roles and ownership. The root catalogue composes group catalogues and the survey;
it offers capability and repository views plus a supporting-research filter.
Build the standalone explorer with `med brief build`, check it with
`med brief check`, or scaffold a proposed brief with `med brief new --help`.
These commands use the installed native CLI and never launch a trial.

The explorer also has [dataset learning pages](../datasets/README.md): a searchable
source index, selected sample provenance, input/reference explanations and links
back to the tasks. Dataset pages are included in standalone and integrated builds.

## Explainer completion scope

Use the [selection guide](EXPLAINER-CANDIDATES.md) and `med explainer queue` before
selecting work. The [scope guide](EXPLAINER-SCOPE.md) explains eligibility; inspect
selected review rows and source audits as needed. The ledger preserves acceptance
history, while the [native-context plan](ANATOMY-TRACE-PLAN.md) tracks a separate
enhancement pass. Historical queues and acceptance counts do not select new work.
Use the [scoped workflow](EXPLAINER-WORKFLOW.md) for queue commands, dependency
deferral, worker ownership and reusable review collection.
