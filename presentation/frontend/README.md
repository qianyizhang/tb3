# Browser frontend

Reader-facing language, hierarchy and provenance decisions follow
[the presentation design](../DESIGN.md). Update it when those decisions change;
this guide and the code own implementation details.

The Showcase, Workbench overview and Task Explorer use React and strict TypeScript. Python remains
the authority for records, evidence status, task composition and export assembly.
The browser is read-only. The Showcase loads its data over HTTP. The Workbench also supports portable builds.
The composed catalogue checks `presentation/i18n-coverage.json`: each brief,
dataset and group story either has authored Chinese copy or an explicit English
source fallback. A translated dataset includes its snapshot captions and sample
notes; the source IDs, links and evidence bytes remain unchanged.

## Build and develop

Use the repository's Python environment and Node 22.18 or newer:

```sh
npm ci
npm run frontend:build
uv run med present --serve
```

`make site` builds and serves the portable site with available local tours.
`make site-dev` builds a data snapshot and serves the React/TypeScript sources
through Vite.

`npm run frontend:dev` builds a local data snapshot and opens a Vite development
server on loopback. Vite serves the TypeScript entries against that generated
snapshot; restart the command after changing Python projections or source records.
Never point the development server at raw research runtime directories.

The build writes the Showcase, overview, Task Explorer and story export renderers under
`.local/frontend/`. The served Explorer also emits loadable chunks. Each entry in
`manifest.json` pins its inputs and every output file used by that renderer. Python rejects missing, modified or
stale bundles with an explicit rebuild instruction. Source changes during a build
also reject that build. Compiled assets are local outputs, not tracked source.

Vite records the modules and assets used by each renderer, including the contents
of directories expanded by glob imports. Canonical narrative stories
and the Python story compiler are excluded from bundle freshness. The build still
validates every canonical story; `python -m tb3_medical.presentation.frontend --validate-stories`
also runs that gate directly. Selected plans pin compiler and source dependencies,
and exports pin capture/encoder code separately. Changing an unrelated story does
not require a renderer rebuild; selected-source drift still blocks its export.

`med present` copies the overview bundle and assembles static story pages.
`med brief build` embeds the Explorer bundle, CSS, records, source previews,
teaching art and anatomy into one HTML file that opens directly from disk. Assets
and licenses are retained locally; the standalone browser does not fetch them.

## Shared contracts

[presentation/contracts.py](../../src/tb3_medical/presentation/contracts.py) owns
the versioned Python `TypedDict` projections, nested runtime validation and
TypeScript generation. The Showcase, overview and task-brief builders validate the actual
payload before publication. Extensible scientific fields remain with their
original source records; these interfaces describe browser-consumed fields.

```sh
# After deliberately changing a Python presentation type:
npm run contracts:generate
npm run typecheck
```

`contracts.generated.ts` is generated source; do not edit or separately format it.
`make contracts-check` and `npm run typecheck` reject drift. Browser entry parsers
also check version and essential fields, displaying an error for incompatible
payloads rather than rendering a misleading partial view.

## Component ownership

- `showcase.tsx` owns Showcase routing. The [Showcase builder](../../src/tb3_medical/presentation/showcase.py)
  validates the ladder and task links, then packages the data and separate native
  trace resources. See [the build profiles](../README.md#build-profiles).

- `explorer.tsx` owns the application shell and browser history; `state.ts` owns
  explicit navigation/filter transitions; `model.ts` owns presentation selectors.
- `task-browser.tsx`, `task-detail.tsx` and `datasets.tsx` own their interactive
  views. Authored rich HTML is rendered through a small trusted-content boundary.
- `overview.tsx` and `overview-data.ts` own evidence browsing, URL filters and the
  displayed shared vocabulary. They do not derive scientific verdicts.
- Shared visual foundations stay in `../ui.css`; component styles use CSS Modules.
- `task-visuals/TaskVisual.tsx` owns the React stage selector, controls, legend,
  disclosures and SVG fallback. `use-scene-player.ts` owns one animation clock
  and cleans up observers and GPU resources. React updates on stage/play changes,
  not on every frame; the renderer touches only the canvas and projected labels.
- `task-visuals/recipes.ts` owns task choreography and legends. `geometry.ts` owns
  shared geometry construction; `anatomy.ts` adapts retained source meshes without
  changing them. `mode.ts` explicitly chooses spatial or 2D-first presentation.
- `task-visuals/stage.ts` is the single typed Three.js renderer. It updates existing
  GPU buffers when topology matches, draws only on demand, and rasterizes SVG
  image planes locally. Plain Three.js retains the verified offline rendering
  boundary; React Three Fiber would not simplify these existing mesh recipes.
  There is no HTML-string player, duplicate Canvas renderer or global scene API.
- [Reusable teaching assets](../assets/README.md) own task illustrations and
  plain-language action recipes. Source-derived anatomy keeps its original
  provenance, hashes and notices.

Modality is a separate authored axis from capability, research role and agent
work. Multiple tags describe a task's scope or alternative conditions; they do
not imply every input is supplied together. The filter composes with search and
other filters, and is retained in the URL. Unspecified modalities remain explicit.

## Verification

`make check` covers Python contracts and generated-type consistency.
`make presentation-check` builds real bundles, runs JavaScript checks, then uses
the disposable-browser harness for standalone and served navigation, all task
conditions, source/reference reveals, scenes, keyboard behavior and mobile views.
Run `make pages-check` for the Showcase. Follow the root macOS execution instructions for browser launches.

Default maintenance output is `.artifacts/presentation-check/site/` with reports
and screenshots in sibling `qa/`. Override `PRESENTATION_OUTPUT` and
`PRESENTATION_REPORTS` for a named run; reports must stay outside the site.
The frontend cache and development preview retain their existing `.local/` paths.

`node scripts/task_visual_review.mts PATH/TO/index.html OUTPUT_DIR` writes a local
entry-to-renderer inventory and screenshot sheet for every authored illustration,
distinguishing spatial, planar, static and fallback views. Add `--from-inventory`
to rebuild only the HTML report: saved inventory bytes and recorded errors remain
intact, and a failed inventory still returns a nonzero status.
Omitting `OUTPUT_DIR` uses `.artifacts/task-visual-review/qa/`. Retention follows
[verification bundles](../../docs/governance.md#verification-bundles); exact
acceptance witnesses remain with their declared research/export records.
New inventories identify explorer chapter-start captures and their committed
frames; old inventories show unknown metadata. Canonical endpoint witnesses live
in the existing story export's `review.html`, using its exact captured PNGs.

The commands import `presentation/tooling/` modules, checked separately with
`npm run tooling:typecheck`. Browser capture and the export page share the
`capture.ts` interface. Python owns source discovery and story compilation;
`TB3_PYTHON` selects an interpreter, otherwise tooling uses `uv run --no-sync python`.

## Canonical operation explanations

Explicit story bindings extend the existing typed feature with recipe-specific
native content or planar DOM/SVG and absolute-frame evaluation. The original
`ours` route binding remains v1. See [the explainer contract](../EXPLAINERS.md)
for ownership, dependency checks, composed export and the review boundary.


## Restoration framework slice

Four restoration explainers use the shared reader under `explainers/`, with
Python-owned selected views from `src/tb3_medical/explainers/`. Guided is the
production default; `?review=1` exposes Guided, Compare and Focus over the same
player for design review. Selected `med story build` exports use a small dedicated
entry. `med brief build --delivery served` uses relative modules, lazy story JSON
and content-addressed images; full offline exports remain available.

See [the framework record](../../docs/explainer-framework.md#first-vertical-slice)
for ownership, comparison comments and the remaining legacy boundaries.
Run `node tests/explainer_framework.cjs` after a frontend build for the focused
four-story browser regression. Its default outputs are
`.artifacts/explainer-framework-check/site/` and sibling `qa/`; optional first and
second arguments select the exact site and QA destinations. The opt-in native
reader check keeps each default QA run in a fresh `.artifacts/native-reader-check-TIME/qa/`
directory. On macOS use the approved
browser execution boundary described in the repository instructions.
