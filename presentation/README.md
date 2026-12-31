# TB3 Medical presentations

## Build profiles

Run `npm ci` and `npm run frontend:build` first. Each command serves one build on loopback.

| Reader | Command | Default directory |
| --- | --- | --- |
| TB3 Medical Showcase · selected tasks, scores and recorded methods | `uv run med present --profile pages --serve` | `.local/showcase-site/` |
| TB3 Medical Workbench · research records, stories and Task Explorer | `uv run med present --serve` | `.local/site/` |

The [Showcase manifest](showcase/content.json) owns the bilingual narrative,
task links and selected illustrations. Keep numerical evidence with the groups.
The Pages build replays recorded images and uses measured charts and step descriptions where scans stay local.
The optional local preview adds native players and hash-checked frames from `.local/showcase/`
with `--local-media --output .local/showcase-review`. It fails if any required
private figure is missing or changed. Keep that preview out of publication.
[Figure sources and terms](showcase/README.md) describe the evidence boundary.

## Workbench

Add `--local-media` after restoring the Workbench tour inputs.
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
with explicit assistance and input-first visuals. Groups own the briefs.
The [task taxonomy](../docs/task-taxonomy.md) separates capabilities, research
roles and ownership. The root catalogue composes group catalogues and
it offers capability and repository views plus a supporting-research filter.
Build the standalone explorer with `med brief build`, check it with
`med brief check`, or scaffold a proposed brief with `med brief new --help`.
These commands use the installed native CLI and never launch a trial.

The explorer also has [dataset learning pages](../datasets/README.md): a searchable
source index, selected sample provenance, input/reference explanations and links
back to the tasks. Dataset pages are included in standalone and integrated builds.

## External research index

Filter [tasks.csv](external-tasks/tasks.csv) by modality, category or agent work.
Join `brief_id` to [sources.csv](external-tasks/sources.csv) to find the original
contract, revision, conditions and case links. For example, `healthagentbench`
groups ten chest CT inventory items under one task definition. Use
`repository_id` and `source_id` together for the source key. Import IDs as text.

The 2026-09-21 survey covers seven repositories. The 159 summaries and 284
source items describe upstream definitions, cases and release variants. They
do not count agent runs or grant dataset access. Check the cited source before
reuse. The TB3 paths resolve at each row's `tb3_revision`. The last full
presentation before retirement is available at `d4adcf97`.

The index has no player or build dependency. The [original sample receipt](external-tasks/samples.json)
stays at its pinned path for dataset ownership checks, previews and provenance.
The [ReX split audit](external-tasks/sources/rex-topcow-audit.json) supports
the [TopCoW record](../datasets/topcow.json) for case 012.
[Group walkthroughs](EXPLAINERS.md) remain available in the Workbench.
