# Artifact ownership and retention

The medical workbench is active for user-authorized work. The original interview
and selection queue are historical. The [existing submission](submission.md)
remains independently owned. Use [current documentation](README.md) for operations
and [the archive](../archive/README.md) for historical sources and recovery.

## Keep the checkout lean

Keep a file in the working tree when a current reader, supported replay or
evidence obligation needs it. Document the consumer before adding a large
payload. A dated link, old build command or retirement-only test can point to
history. Trace imports, manifests, relative assets, exports, licenses and
external handoffs before deciding.

- **Research.** Keep protocols, original observations, negative results, limits,
  source attribution and unique evidence. Retiring a player or prototype leaves
  the scientific record intact. Preserve frozen bytes, verifier boundaries and
  supported reproduction packages.
- **Presentation.** Start with a concise source-linked brief. Add an interactive
  view when the reader needs to inspect a measurement, operation or comparison.
  Share one maintained comparison across variants where possible. Keep the
  displayed figure and its digest, source revision, selector and rights. Include
  a larger source container only when an active consumer needs it.
- **Retirement.** After authorization, remove a retired feature together with its
  dedicated builders, fixtures, registrations and obsolete checks. Keep tests for
  surviving behavior. For tracked material recoverable from Git, verify the
  actual bytes at a named revision, including any LFS payloads, then delete the
  working copies directly. Record the revision in the [archive index](archive-index.md)
  when future readers need it. Avoid a second archive of the same files.
- **Local material.** Check ownership, writers and symlink targets. Delete
  disposable intermediates and redundant copies once their surviving sources
  are verified. For unique material that can move off the live path, use the
  [retention workflow](artifact-retention.md) to deduplicate, compress and test a
  fresh restore before retiring originals. Keep required live paths intact.
  If a consumer or recovery route is unclear, hold just that scope.

Verify the retained experience in a clean checkout. Check missing and changed
payloads as well as the success path. Report tracked checkout bytes separately
from local storage and Git history.

## Lifecycles

Classify material by its role and consumers. Use the
[layout guide](repository-layout.md) for locations; a directory or file extension
does not determine retention.

| Material | Authority and treatment |
| --- | --- |
| Research questions, protocols, findings and authored explanations | Groups own scientific meaning. Revise with source links and explicit decisions; keep original observations separate. |
| Frozen inputs, results, evaluations and acceptance witnesses | Preserve exact bytes, hashes, roles and review scope. Append corrections and reassessments; refactoring does not rewrite evidence. |
| Implementation and current operating guides | Code, configuration, tests and their guides change together under the relevant checks. Retained historical implementations remain evidence, not refactoring targets. |
| Completed campaigns and design history | Keep decisions, rationale, limits and recovery links in existing dated records. Current instructions link to history rather than repeat its old queues or commands. |
| Derived builds and caches | Replace from declared sources when no evidence or recovery consumer requires the exact output. Build freshness is separate from scientific acceptance. |
| Routine maintenance output | Keep in a verification bundle while needed to decide or debug; remove spent output after checking consumers and active writers. |
| Acquired data, raw runs, credentials and environments | Keep under their research/runtime owner with access, licensing and recovery obligations. Maintenance does not delete or reprovision them. |

An export or capture cited as an acceptance or research witness has an exact-byte
retention obligation even if it was generated. A successful test log does not gain
that obligation merely by being saved. Unknown roles or consumers remain on hold.
Keep frozen paths and acceptance locators valid. When an approved retirement
ends immediate access, retain the original path, digest and tested restore route. `.local/` contains several lifecycles and is never a
whole-directory cleanup scope.

## Verification bundles

Routine maintenance output follows installed `practices/artifacts.md`. Keep one
README manifest per major outcome in ignored `.artifacts/<outcome>/`, recording
result, source reference, final checks, limits and retention. Promote useful
conclusions, then delete spent process output. Review leftovers older than
30 days; an exception needs a named active use and next review date.

Presentation checks default to `.artifacts/presentation-check/site/` and sibling
`qa/`. Keep screenshots and reports outside publishable output. Explicit output
paths remain available for a named run. The frontend build cache remains
`.local/frontend/`; research exports and their review witnesses retain their
declared locations and evidence obligations.

Frozen task inputs, original scientific outcomes, necessary replay evidence,
licenses and recovery manifests remain protected by their actual consumers.
Ordinary cleanup receipts do not require permanent per-file inventories or new
archive/restore exercises. Use `med artifacts` when exact payload recovery is
still required; this policy does not authorize running or deleting experiments.

Attempts identify executions. Evaluations identify observations or replays.
Reviews assess experiment conclusions; they do not alter original scores. Groups,
findings and exports cite experiments directly. An unresolved issue flags that
experiment and its summaries for review, retaining the affected run list.
New execution records stay local until explicitly [retained](workflow.md#collect-and-inspect).
Acknowledged withdrawal and narrower reassessment remain explicit historical
events. Missing local inputs are an operation-specific availability issue, not a
scientific verdict. Reads use stored state and timestamps, never a live audit.

The Git-index artifact gate rejects runtime roots, credentials by filename,
compiler output, symlinks, submodules and unresolved merges. First-party JSON and
TOML must parse. Binaries and files over 1 MiB require exact path, SHA-256 and
reason entries in configs/artifact-policy.json. This is not a general secret
scanner or a clinical/task qualification certificate. The discussions policy keeps
local working artifacts out of Git; it does not exempt allowlisted records from
validation. Elsewhere, do not blanket-ignore docs, probes, JSON, archives or license
files to bypass the gate.

For exact recovery, retain the original Git commit and verify any required
bundle against it. Reuse existing bundles that cover the evidence. Archive
only enumerated, verified material and record required local artifacts separately. A same-disk copy is
recovery convenience, not independent backup. No scheduled deletion, history
rewrite or `git clean -fdx`. CI never starts Docker, inference or authoring scripts
that overwrite historical evidence. Stage only your owned changes, then run
Python 3.12 checks and inspect a clean tree before committing.

## Efficient local artifact storage

Use [artifact retention](artifact-retention.md) and `med artifacts` for bounded
inventory, exact-file deduplication, compressed recovery and fresh restoration.
Preserve occurrence paths, roles and original evidence hashes while sharing byte
objects. A verified pack is additive; retiring originals remains an enumerated
operation under the ownership and recovery rules above.
