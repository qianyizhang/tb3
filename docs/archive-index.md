# TB3 archive index

If you remember a **filename**, search the file list below. If you remember a **study, checkout or handoff**, use the tables to find its owner, recovery route and reason to keep it. This index covers the TB3 checkout and its ignored local archives as of **2026-12-03**. Local payloads and recovery packages require the machine or backup that holds them. Independent backup of the shared store remains unverified.

## Find one file

| What you remember | Where to look |
| --- | --- |
| A loose archive, data package or manifest that exists on disk | The [searchable local file list](../.local/artifact-representation-20261202/archive-files-20261203.tsv.gz) gives the workspace-relative path, collection, payload kind and logical bytes. It includes ignored files, array containers, archive-named fixtures and shared-store objects. |
| A source path that disappeared during repository cleanup | For retired medical probes use [probe recovery](#medical-probe-recovery). For older pilot files and tool checks use [retired evidence](#retired-pilot-evidence). For other files search `original_path` in the [retired-file manifest](../archive/manifest.json). Its entry gives the source commit, hash, retirement reason and local copy. |
| A path inside an archived worker checkout or old HTML build | Search the occurrence manifests in `.local/artifact-store/manifests/`. The matching JSON filename gives the manifest digest. Use the owning campaign index to confirm the pin before restoring. [Recovery procedure](../archive/README.md#recover-consolidated-explainer-files) |
| An original execution, result, trace or review | Start with the experiment or attempt ID. Follow its recorded paths into `runs/` or `.local/attempts/`. The owning group links the protocol, findings and review history. [Run inspection](runs.md) · [Research history](../archive/README.md#retained-research) |

For example, from the checkout root these searches find the physical BR-042 showcase ZIP and the manifest for the retired IU X-Ray worker tar:

```sh
gzip -dc .local/artifact-representation-20261202/archive-files-20261203.tsv.gz | rg -F 'BR-042-research-showcase.zip'
rg -l -F 'committed-baseline.tar' .local/artifact-store/manifests
```

The file list contains 23,726 entries. It reconciles the December signature census with regular files still present, adds current archive-named files and all 267 store manifests, and omits retired originals. Newly found entries labeled `filename:` are classified by suffix only. Nested members are looked up in their owning archive. Logical size includes bytes shared by clones. Before a drop decision, recheck the path, its consumers and its private allocation. The [archive rulebook](artifact-retention.md#archive-rulebook) gives the decision criteria.

## Source history and rollback packages

| Archive and location | What you can recover | Before dropping it |
| --- | --- | --- |
| **Pre-medical snapshot.** `.cache/migration/pre-tb3-medical.bundle` and `archive/legacy/pre-medical/` | The repository before the medical pivot. Use the entry-specific commit for a later retirement. [Retired-file manifest](../archive/manifest.json) | A verified repository must retain the required history. Check the local-copy field before removing a convenience copy. |
| **September 21–22 document and session retirements.** The dated `docs-audit`, `session-reports`, `docs-cleanup` and `docs-prune` directories under `archive/legacy/` | Earlier guides, session reports and discussion material. The rollback files are `.cache/docs-cleanup-20260922/pre-cleanup.bundle` and `pre-discussions.bundle`, `pre-prune.bundle`, `retired-docs.tar.gz` under `.cache/docs-prune-20260922/`. [Rollback records](../archive/README.md#recover-retired-files) | Identify the exact retirement and check its source commit or archive hash. The similarly named bundles capture different states. |
| **September 26 repository cleanup.** `archive/legacy/docs-prune-2026-09-26/` and `.local/repository-cleanup-20260926-01a0db21/docs-prune/pre-prune.bundle` | The later pre-cleanup state and its retired documents. [Source-package quality record](../discussions/records/source-package-quality.json) | Check the original file against this retirement’s bundle or commit. Preserve any unique local patch still needed for recovery. |
| **October 2 worktrees.** `archive/legacy/worktree-consolidation-20261002/` | `23dd.tar.gz`, `explainer-commits.tar.gz` and `typed-harbor-collection.tar.gz` restore the three checkout trees, including ignored outputs and symlinks. `history.bundle` supplies Git history. Each tar has a per-file manifest. [Heads, hashes and contents](../archive/worktree-consolidation-20261002.json) | Merged commits recover tracked source. Review ignored files, environment contents and symlink targets separately before releasing a checkout tar. |
| **October source-history chain.** `.local/artifact-migration-20261002/source.bundle` and `.local/artifact-reference-consolidation-20261002/source-increment.bundle` | The baseline and subsequent source history used by the explainer migrations. Fetch the baseline before the increment in a fresh repository. [Chain and verification](../.local/artifact-reference-consolidation-20261002/RECOVERY.md) | The increment requires its base. Test recovery of both historical revisions from the proposed replacement. |

## Lab handoffs

The [downstream labs](downstream-repos.md) own new work. For the original
files use `git show 4c23bb99:PATH`. To list retired paths for a directory
use `git ls-tree -r --name-only 4c23bb99 -- DIRECTORY`. The source bytes
were verified before retirement. No additional archive is needed.

| Historical source under TB3 | Current use |
| --- | --- |
| `groups/longitudinal-reading/methods/longitudinal-ct-*/` | The five single-use operators and their preparation, finalization and preflight scripts retired. Keep scored contracts, analysis and evidence in TB3. |
| `.codex/skills/run-series-study/` and `tests/test_run_series_study.py` | The manual skill moved to `longitudinal-lab`. Its packet receipt check replaces the old CT directory checker for new studies. |
| `groups/longitudinal-reading/methods/ispy2-paired-extent/` | Original P03 transfer, checks, residual analysis and rendering are historical. The predictions stay here. The lab owns the reusable signal rules. |
| `groups/tubular-anatomy/methods/vessel_recovery/` | The lab reproduced the original calibration JSON exactly. The three historical scripts include a TB3-specific seal check. |
| `groups/tubular-anatomy/methods/topcow012/` | The lab viewer replaces `rig/` for inspection. V1–V5 came from `refine.py`, `connectivity.py`, `networks.py`, `tributaries.py` and `arterial_review.py`. Keep the reviewed path ledgers here. |

Git holds source, not the original scans, seals or private outputs. Keep
the original geometry, review volumes and manifests needed for import.
Inspect old recipes in their revision, with their original dependency and
access limits. Never rerun dispatch or regenerate a freeze for recovery.

## Retired pilot evidence

The closed nonmedical pilots and setup checks no longer need live copies under
`docs/evidence/`. Use `git show 8a07094d:docs/evidence/FILENAME` for a file
named in a historical summary. To find an original name, run
`git ls-tree -r --name-only 8a07094d docs/evidence`.

The [September bundle](../archive/README.md#recover-retired-files) restored
all 57 files with matching bytes and executable flags. These include 50 pilot
files for barycentric, cache, Clipper, collision, Dremel, homology, instrument,
Ninja, projector, quad, SQLite, static Linux and stress, plus seven Docker,
environment, test and Git checkpoint records. The original survey and
specification summaries remain in the checkout.

## Medical probe recovery

The original 668 tracked files under `probes/` are recoverable from Git.
Use a fresh directory to read a dated source or verify a frozen input.

```sh
revision=8a07094da83d74012030b57d8c7df38819b9a29d
history_dir=$(mktemp -d /tmp/tb3-probes.XXXXXX)
git archive "$revision" probes | tar -x -C "$history_dir"
```

The expected Git tree at `$revision:probes` is
`5e5ca080b10192c8aa7f02965eb6a27643437bba`. The same tree was present
at `97bb3e7a` on origin/main and immediately before retirement at `64ad6b45`.
The [September bundle](../archive/README.md#recover-retired-files)
`.cache/docs-prune-20260922/pre-prune.bundle` restored every tracked file
with matching bytes and executable flags into an empty repository. Preserve
the source history and verified bundle while frozen evidence depends on them.
Original paths, notices and licenses apply inside the restored tree. Raw runs,
local data, environments and credentials are separate. Never run a historical
authoring module to inspect a record.

| Under `probes/` | Current use |
| --- | --- |
| `dicom-anatomy-audit`, `revisions/br004-single`, `revisions/br004-sol` | Recover the eight-case task, individual versions and scope corrections from Git. The registration source reader still imports `dicom-anatomy-audit/authoring/fetch_sources.py`. |
| `revisions/anatomy-history`, `revisions/br015`, `registration`, `registration-reconstruction`, `vessel-repair`, `longitudinal-reading` | Retired retrospective and BR-015/019/020/026/037 authoring sources. Dated links in round records, group histories and reproduction provenance resolve at the original revision. |
| `mr-frame-association` | Synthetic dataset fixtures and MRI importer checks. |
| `revisions/br011`, `revisions/br012` | Recover the BR-011 screen and scorer and BR-012 `screen_verse.py` from Git. BR-039 [CT acquisition](../probes/semantic-landmarks/authoring/br039/fetch_ct.py) still imports the [VerSe range reader](../probes/revisions/br012/authoring/fetch_verse.py). |
| `dicom-label-audit`, `dicom-triplanar-svg` | BR-003 retired with the [historical audit](#retired-walkthroughs). Use the original probe tree above for the 42 frozen files, including both archive copies. |
| [Cardiac reconstruction](../probes/cardiac-reconstruction/README.md) | Recover `authoring/levels/` (BR-031), `authoring/real_echo/` (BR-032) and `authoring/pathological_echo/` (BR-034) from Git. Keep `real_echo/prepare.py` for preview provenance and the BR-035 mechanics dependencies. The [BR-034 reproduction package](../groups/cardiac-motion/experiments/br034/reproduction/README.md) owns supported replay. |
| `brain-routing`, `registration-deformation` | Source audits, calibration and teaching-asset rebuilds. |
| `airway-routing`, `semantic-landmarks`, `vessel-geometry`, `revisions/br016`, `revisions/br017` | Current readers link reproduction guides. BR-017 reconstruction also imports `revisions/br013` and `revisions/br014`. |

Dated BR-011, BR-012, BR-031 and BR-032 reports retain their original links.
Resolve retired paths in the restored tree. Original receipts and results
remain unchanged.

The [BR-004 protocol](../groups/anatomy-audit/experiments/br004/protocol.md)
links the original study. The restored files matched all 241 hash entries
across its three freezes, including repeated cases, and all seven authoring
hashes in the [BR-026 freeze](evidence/br026-freeze.json). This verifies
source recovery only. Scores and observation history are unchanged.

## Retired walkthroughs

Use `96ebca772345fb588172c5dbdf245df1d34a89dd` for the last checkout with
the following interactive views. Their briefs, findings, source terms and audit
records remain available. The [checkout retention policy](governance.md#keep-the-checkout-lean)
explains the decision.

| Historical view | Current comparison or record |
| --- | --- |
| Anatomy curation, geometric mask shortcuts and anonymous object identity | [Anatomy audit briefs](../groups/anatomy-audit/presentation/briefs/) |
| TopBrain prediction and TopCoW vessel screening | [Tubular anatomy briefs](../groups/tubular-anatomy/presentation/briefs/) |
| HuBMAP inventory and TIGER tissue context | [Pathology briefs](../groups/lesion-localization/presentation/briefs/) and their pilot protocols |
| Two-query RESECT pilot | [Single-query correspondence](../groups/registration/presentation/briefs/resect-mri-us-correspondence.md) |
| Original dental segmentation and image-only CT | [F002 comparison](../groups/anatomy-audit/presentation/briefs/tb3-dental-v2.md) and [revised CT](../groups/longitudinal-reading/presentation/briefs/tb3-longitudinal-ct-revised.md) |

For an entire historical reader, export the revision into a fresh directory.
To inspect one original file, use `git show 96ebca77:PATH`. In
[the figure index](../presentation/assets.json), `source_revision` and
`source_path` locate the original container. Match `source_sha256` before using
the recorded selector. Current checks verify the published image directly.
The September source bundle at `3ddaebfc` also contains the retired research
payloads. Use `96ebca77` for the later dental builder and manifest that reference
the shared license. For exported review media, use
[historical explainer recovery](#historical-explainer-exports).

Use revision `97bb3e7a0a88f64bc38953c9367298fce6a60719` for the full
[BR-003 source study](../groups/anatomy-audit/findings/history-sourcing-calibration.md)
audit, the historical ledger and the five [cardiac](../groups/cardiac-motion/README.md)
players for BR-025, BR-027, BR-029, BR-032 and BR-034. To inspect a receipt
without restoring a checkout, run

```sh
git show 97bb3e7a:presentation/EXPLAINER-LEDGER.json | less
```

Use `git archive` into a fresh directory for related files. The original
campaign bundle `.local/artifact-migration-20261002/source.bundle` at
`3ddaebfc4ce85b2e8c10a4f54ac3763ff01b4177` also contains the ledger,
player assets and frozen DICOM packages. Its BR-003 story uses the earlier
local analysis locator. The later version points to the archive manifest.
Keep the original research terms, review receipts and Git history. Git does
not restore local runs, acquired scans or private inspections.

## Shared store and retired working copies

The store at `.local/artifact-store/` shares payloads across occurrence manifests. Each occurrence preserves a path and original file identity. The [December 3 census](../archive/README.md#storage-cleanup-ledger) covered 267 manifests and 10,478 payload files. The [December 31 explainer retirement](#historical-explainer-exports) added ten manifests.

| Collection | How to reuse it | Before dropping it |
| --- | --- | --- |
| **Initial explainer migration.** 219 manifests for 36 worker baseline tar paths, 185 copied workspaces and 814 superseded HTML paths | Find the scope in `.local/artifact-migration-20261002/index.json`, then restore its manifest into a fresh directory. [Index pin and provenance](../archive/artifact-migration-20261002.json) | Preserve the occurrence index, shared payloads, filesystem metadata sidecars and separately retained files required for a full reconstruction. |
| **Referenced-workspace follow-up.** 47 manifests for copied source | Use `.local/artifact-reference-consolidation-20261002/index.json`. Combine restored source with the retained task assets, reports and evidence at their recorded paths. [Recovery record](../archive/referenced-workspace-consolidation-20261002.json) | Check the owner’s retained-file list and original rebuild references. One RadAgent copy has exact bytes but no recorded historical HEAD. |
| **IU X-Ray committed worker baseline.** One additional manifest | The loose `committed-baseline.tar` was retired. Restore its original path from the shared store. [Manifest, command and expected tar hash](../.local/artifact-representation-20261202/loose-worker-baseline/README.md) | Its recipe reuses objects held for other manifests. Review every dependent manifest before dropping shared bytes. |
| **Compacted HTML and baseline recipes.** Representations of payloads in the store above | For a portable HTML restore, take the [verified copy list for that manifest](../.local/artifact-representation-20261202/html-rollout/verified), the manifest itself, the store marker and the recipe-aware reader. Delta pages also require `zstd`. | Keep every required gzip base, including bases outside the occurrence list. Count the complete portable package when judging a replacement. |
| **Five September gate workspaces.** `task-anatomy`, `task-3d`, `task-3d-polish`, `sam-lite-bench-20260921`, `model-route-smoke-20260923` | The disposable source trees were retired. Rebuild one by name from main repository history and the local overlay. Four rebuild their Git indexes. [Rebuild command and dependencies](../.local/artifact-representation-20261202/gate-workspaces-20261203/README.md) | Preserve the reachable Git blobs, manifests and ten overlay blobs while rebuilds matter. The smoke workspace’s WSI fixtures and the owners’ original gate logs remain live. |

## Historical explainer exports

The December 31 retirement replaced the original-path requirement for the
September explainer campaigns under `.local/explainers/`. The 150 acceptance
receipts, research inputs and live rebuild dependencies remain in place.
Review pages, media, worker evidence and site snapshots now restore on demand.
The [ledger revision](#retired-walkthroughs) still identifies the original reviews.

1. Check the [local recovery index](../.local/explainer-retirement-93ea3d8f/index.json)
   against SHA-256 `5a2d75795d31bf1ed8268e99defd3fe9127f8a5297c8eacf0099d19330700380`.
   Use the original path to find its
   [occurrence manifest](../archive/README.md#recover-consolidated-explainer-files).
   For a discarded duplicate, look up its surviving path in `duplicates.json.gz`
   beside the index first. For the earlier cleanup's replacement paths, follow
   the same lookup. The index describes each sidecar and pins its hash.
2. Compare the manifest digest with the index. Use the
   [verify and restore commands](artifact-retention.md#cli-scaffold) with
   `.local/artifact-store/`, `zstd` and a fresh directory per manifest.
   A review can span the pages manifest and its campaign manifest.
3. For historical replay, assemble the selected files under their original
   relative paths in a separate checkout. Copy any mapped duplicate from its
   verified survivor and check its recorded hash. Preserve the receipts unchanged.
   Keep the store, recipes, gzip bases, index and sidecars together.
   Independent backup remains unverified.

## Research evidence, handoffs and working collections

**Run traces live in the checkout.** Use `med runs trace ATTEMPT_ID` to locate
the native Codex session log and Harbor's `agent/trajectory.json`. On December 3,
155 trial directories held both files. None of the 310 trace files matched a
payload in the shared recovery store. An independent trace backup remains
unverified. Preserve the live trial directories while this is their only
verified location. [Run inspection](runs.md)

| Collection and locator | What it is for | Before dropping it |
| --- | --- | --- |
| **Research history and attribution.** `groups/*/history/`, group findings, `docs/research-rounds/`, `docs/evidence/` | Recover why a study or claim was accepted, limited or withdrawn. [History entry points](../archive/README.md#retained-research) · [Retired report figure and license](../archive/report-figure.json) | Check claim, source, license and review references. Preserve original outcomes and append any reassessment with its scope. |
| **Original runs, attempts and replay workspaces.** `runs/` and `.local/attempts/` | Inspect original execution evidence, predictions, logs and work arrays. [Run inspection](runs.md) | Replay users require direct array paths. Keep failed and superseded observations addressable. Clones and verified sparse files can preserve the reader contract. |
| **Inputs, freezes, local studies and repository fixtures.** `.local/inputs/`, `.local/freezes/`, `.local/tasks/`, study-specific `.local/` directories and tracked probe packages | Locate acquisitions, task bytes, labels, predictions and test inputs. Use the owning experiment’s freeze record or package manifest to verify identity. [Reproduction guide](reproduce.md) | Recheck access rights, source notices, frozen-tree digests and test consumers. Identical decoded data can have different pinned file bytes. |
| **September reproduction handoffs.** `runs/support-backfill-20260921/` | The [handoff register](../runs/support-backfill-20260921/HANDOFF.md) names all 11 current packages and their manifest pins. Use `final-corrected/anatomical-landmarks-br040` for BR-040. | Preserve standalone verification, the corrected package and its historical predecessor. Some large files already share APFS blocks. |
| **Other authored archives and exports.** `runs/archive-closeout/before-authored.tar.gz`, `runs/submission-three-case-clean.tar`, `runs/BR-042-research-showcase.zip` | Recover a pre-closeout authored snapshot, a historical three-case package or the BR-042 showcase. Use the adjacent closeout or package record for context. [Submission ownership](submission.md) | Check the rollback, receiving owner or presentation that needs that specific delivery. The maintained independent submission has separate ownership. |
| **Explainer builds, visual witnesses and maintenance snapshots.** `.local/explainers/`, `.local/explainer-review-20261002/` and dated QA directories | [Restore historical exports](#historical-explainer-exports) to inspect the same assets as a reviewer. | Follow the acceptance receipt and browser witness. Earlier holds outside the retired explainer tree still apply. |
| **Verification bundles and pruning records.** `.artifacts/<outcome>/` and `.local/artifact-representation-20261202/` | Use the [sweep](../.artifacts/archive-pruning-sweep-20261203/README.md) for pre-pruning measurements and the [applied receipt](../.artifacts/archive-pruning-apply-20261203/README.md) for readbacks, net savings and metadata holds. | Review spent diagnostics after their conclusion is recorded. Keep the indexes, dependency lists and recovery overlays that a restore still uses. |
| **Tool installs, caches, source mirrors and Git databases.** `.venv*`, `.cache/`, `.git/` and nested checkouts | These can hold wheels, compiler archives, downloaded sources and Git packs. The file list identifies their physical locations. | Check offline or pinned toolchain requirements. Use the owning tool for cleanup. Some historical rollback bundles also live under `.cache/`; their entries are listed above. |

When a collection is created, retired, moved or handed off, update its entry here with the consumer, locator, recovery dependency and condition for release. Keep hashes and file-level details in the owning manifests. The dated file list can then be refreshed independently of the historical records.
