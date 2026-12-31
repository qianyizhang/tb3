# Historical sources and recovery

Use the [archive index](../docs/archive-index.md) to find a collection by name
or original path, see how to open or rebuild it, and decide when its last copy
could be released.

Current work uses the [workbench guides](../docs/README.md). Historical status,
commands and proposed next actions describe their capture date. Restoring a
source does not authorize executing it or establish reproducibility.

## Retained research

[Medical probe recovery](../docs/archive-index.md#medical-probe-recovery) lists the retained readers and the Git revision for retired probe packages.

Group READMEs link their dated closeouts and trace accounts under `history/`.
Current findings and presentation stay separate from those sources.

| Source | Where to read it |
| --- | --- |
| Anatomy, registration, cardiac and landmark session histories | [Anatomy](../groups/anatomy-audit/README.md), [registration](../groups/registration/README.md), [cardiac motion](../groups/cardiac-motion/README.md), [landmarks](../groups/anatomical-landmarks/README.md) |
| Original protocols, outcomes and receipts | [Round register](../docs/research-rounds.md); the owning experiments cite files in `docs/research-rounds/` and `docs/evidence/`. BR numbers are historical provenance, not unique experiment IDs. |
| Dated support and replay baseline | [2026-09-21 receipt](../docs/evidence/experiment-support-backfill-20260921.json); current operations are in [reproduction](../docs/reproduce.md). |
| External-task source research | [Task and source indexes](../presentation/README.md#external-research-index) · original survey at `d4adcf97` |
| Retired figure attribution and hashes | [Figure provenance](report-figure.json) |
| Native migration evidence | [MRI replay receipt](../docs/migration/recovery-check.json) and [retired interfaces](../docs/migration/retired-interfaces.json) |

Retained protocols and receipts keep their original bytes. Append corrections or
scoped reviews through the owning experiment. Old `site/`, `site_med/` and `runs/`
links may require retired sources or local artifacts; do not regenerate evidence
to repair them. Build the current presentation with `uv run med present --serve`.

## Recover retired files

For the later [retired pilot evidence](../docs/archive-index.md#retired-pilot-evidence)
and [medical probes](../docs/archive-index.md#medical-probe-recovery), use the
September bundle and the paths in the archive index.

The [manifest](manifest.json) records each earlier path, source commit, SHA-256,
reason and ignored local copy. It covers the closed interview investigation,
retired nonmedical probes, superseded guides and completed design proposals.
Use the entry's own commit: later retirements are not in the pre-pivot snapshot.

Inspect with `git show SOURCE_COMMIT:ORIGINAL_PATH`. To restore an example into a
fresh directory, then compare its digest with the manifest:

```sh
history_dir=$(mktemp -d /tmp/tb3-history.XXXXXX)
git show f5b2ced2d85e13e325bf535d444b574fedd9dd39:docs/requirements.md > "$history_dir/requirements.md"
shasum -a 256 "$history_dir/requirements.md"
```

Use `git archive SOURCE_COMMIT PATH | tar -x -C "$history_dir"` when original
relative paths matter. Never overlay recovery onto the active checkout or import
old authoring modules; some mutate artifacts.

If a shallow clone lacks the commit, fetch the entry's verified Git bundle into
a separate repository. An available `local_copy` is another exact-byte source;
check its hash before use. Completed September maintenance receipts are condensed
below; original source commits and bundle recovery identities remain available.
The per-file cleanup inventories and routine test receipts are retired.

| Source commit | Local recovery bundle | SHA-256 |
| --- | --- | --- |
| `d85f388deb9a3f993b9c3e9fc47d71e3f81458a4` | `.cache/docs-cleanup-20260922/pre-cleanup.bundle` | `aa0208ad6ddc069b0da69909578218e4ec30936fed520c734c83cec2e3805202` |
| `8a07094da83d74012030b57d8c7df38819b9a29d` | `.cache/docs-prune-20260922/pre-prune.bundle` | `c69b3723f6c11e374fe141da1d45931d3ae9454589b80b84604faad5e0629537` |
| `8a07094da83d74012030b57d8c7df38819b9a29d` | `.cache/docs-prune-20260922/retired-docs.tar.gz` | `561534f4c1ba7cc2c75a254f42771d731e40e28792becdb28fd7cc394029dc92` |

These are same-disk recovery copies, not independently verified backups.


The 2026-09-26 retirement originals were restored from their bundle into an empty
repository and compared byte for byte. The [quality record](../discussions/records/source-package-quality.json)
records that scope. These same-disk bundles are recovery conveniences, not
independent backups. Raw runs, scans and environments need their own recorded
recovery sources. See [governance](../docs/governance.md) for retention.

## Consolidated worktrees

The [2026-10-02 recovery record](worktree-consolidation-20261002.json) documents
the three removed worktrees, their original commits, archive hashes and merge
dispositions. Only the main checkout and local `main` branch remain. The bilingual
feature was integrated with current source boundaries; the Harbor implementation
had already been incorporated. Both original histories are reachable from `main`.

Complete checkout archives, including ignored outputs, environments and untracked
symlinks, are retained under `archive/legacy/worktree-consolidation-20261002/`.
Each archive was read back and compared with its source; every source file was
rechecked before removal. The Git bundle was restored into an empty repository
and passed a full object check. Verify the recorded hashes and restore only into
a fresh directory. Two stale Chinese brief translations remain recoverable from
their original commit and archive; current English briefs remain authoritative.

## Consolidated explainer artifacts

The two October passes saved **90.23 GB of logical storage**, after added store
objects, manifests and local recovery records. Each batch passed a fresh restore
and exact byte, mode and modification-time checks before source retirement.
These are recorded closeout measurements, not a current disk survey or a physical
APFS reclamation claim.

| Recovery record | Scope | Verified batches | Net logical reduction |
| --- | --- | ---: | ---: |
| [Initial migration](artifact-migration-20261002.json) | 36 baseline archives, 185 copied workspaces and 814 superseded HTML files | 219 | 78.83 GB |
| [Referenced workspace follow-up](referenced-workspace-consolidation-20261002.json) | Copied source in 47 previously held workspaces | 47 | 11.40 GB |

The initial pass migrated **123.31 GB** of original file occurrences. Its
preservation check covered **302,541 files (28.50 GB) and 218 symlinks** before the
follow-up below. That number describes a checkpoint and includes the copied
workspaces subsequently consolidated.

## Referenced workspace follow-up

The [follow-up recovery record](referenced-workspace-consolidation-20261002.json)
narrows the earlier holds on 47 entire workspace copies. At October closeout,
the retained material included report-listed files, complete task asset
bundles, local/projection evidence, symlinks and unclassified outputs. Copied
repository source is recoverable from the shared object store.

Those roots went from **272,013 to 4,256 regular files**.
All **267,757 archived occurrences** passed restoration and source/restore
comparisons before retirement. A separate retained-path check covered **41,788
files and 218 symlinks**, including additional traced reports; its scope differs
from the initial preservation check. The 272,013-to-4,256 comparison measures the
same 47 roots. Both migration records retain their original measurements.

One RadAgent copy did not record its original Git HEAD. That gap remains explicit;
its exact bytes are retained without assigning an inferred historical commit.

## Recover consolidated explainer files

For September exports and files previously left loose by the October passes,
start with [December 31 recovery](../docs/archive-index.md#historical-explainer-exports).
Each October recovery record pins an `index.json` under its local campaign root:

- Initial pass: `.local/artifact-migration-20261002/`.
- Follow-up: `.local/artifact-reference-consolidation-20261002/`.

1. Compare the index's SHA-256 with `recovery.index_sha256` in the corresponding
   tracked record. Find the original scope and take its `manifest_sha256`.
2. Verify `.local/artifact-store/manifests/MANIFEST_SHA256.json` against that digest,
   then use `med artifacts verify` to check the objects in `.local/artifact-store`.
3. Use `med artifacts restore` to restore the selected manifest into a fresh
   directory. The original workspace-relative hierarchy is preserved beneath it.
   Follow the campaign's local `RECOVERY.md` to reconstruct excluded/retained
   occurrences from their separate recorded hashes when a full workspace is needed.

The [retention guide](../docs/artifact-retention.md#cli-scaffold) gives command
syntax and path requirements. Materialize archived source before using a
historical rebuild command; a retained target directory alone is incomplete.
Keep active checkout paths and original evidence intact during reconstruction.
On macOS, use a fresh directory under `/private/tmp` in place of the `/tmp`
alias in the two October `RECOVERY.md` examples. The reader rejects paths
through symlinks.

The October checks covered the paths retained at that time. Some now need
restoration before replay. Hash-pinned sidecars retain extended filesystem metadata. Automatic
restoration covers regular-file bytes, modes and modification times. The Git
bundle chain was checked in an empty repository. Recovery material remains on
the same disk; independent backup has not been established.

## Storage cleanup ledger

The archive-wide HTML compaction saved **36.66 GB**. Store payloads fell from
39.83 GB to 3.17 GB. The 266 original manifests occupy a further 468 MB.
All 673 selected HTML objects now restore from deltas against 32 retained gzip
bases. The [rollout receipt](../.local/artifact-representation-20261202/html-rollout/result.json)
has SHA-256 `3e1767c45caf05951ba37902a287d5ae6313faa0233d9e855ad6d40c411adb54`.

Each of the 33 affected manifests restored into a fresh directory using only its
portable file list. All 814 paths (68.95 GB) matched their original contents,
sizes, modes and modification times. The live store then passed verification
for all 33 manifests with the old gzip objects in a rollback hold. The hold was
released after verification.

To copy one of these manifests, take `store.json`, the original
`manifests/<manifest-sha256>.json`, and every `required_store_files` entry in its
[verified file list](../.local/artifact-representation-20261202/html-rollout/verified).
Preserve their paths relative to the store. Thirty manifests need extra gzip
dependencies outside their occurrence lists. Restore with the recipe-aware
reader from `653f2c46` or later and `zstd`. The portable restores used local
disk. An independent backup remains unverified.

The earlier 2026-12-02 recovery-store pass removed **3.53 GB of stored payloads** after
restoring all replaced occurrences. The original manifests still identify the
same paths, bytes and hashes. The [local result](../.local/artifact-representation-20261202/result.json)
records the exact scope and checks. Use the recipe-aware `med artifacts` reader.
The [saved reader patch](../.local/artifact-representation-20261202/reader.patch)
applies to `c8d7f8f0` if recovering from that checkout. The HTML pilot requires
`zstd`.

| Finding | Solution and evidence |
| --- | --- |
| Retired tour outputs duplicated the active tree | Compared all 2,078 files by SHA-256, then retired the 92 MB legacy tree. |
| Older QA bundles and September handoffs shared exact payloads | Replaced four QA bundles with APFS clones. The later handoff pass replaced 128 large files and eliminated 10.1 GiB of private file allocation. All 11 handoff packages verified. Creation timestamps were preserved for the handoffs. |
| Baseline tars repeated worker checkout files already in the recovery store | Replaced 18 compressed objects with 7.6 MB of recipes recording original tar headers, padding and references to existing file objects. All 36 original paths restored with matching hashes, modes and modification times. |
| Superseded HTML often differed by small changes to a large shared bundle | Replaced five blobs covering six paths with verified deltas against three retained gzip basis objects. Both original HTML manifests passed verification. All six paths restored exactly. |
| Browser packages loaded image and code from unrelated legacy stories | The GRAPPA split matched three captured frames, and the selected CT-ORG package loaded in 319 KB. Use selected dependencies for new packages. Lossless WebP reduced the DENTEX display image from 2.42 MB to 0.78 MB, with matching decoded pixels and five matching browser frames. |
| The TIGER 114S input and reference preview repeated the same thumbnail | For new builds, share the reference-free image and draw source ROI marks in a coordinate-matched SVG overlay. Reveal the overlay only with the reference. Keep the original archived raster bytes. See the [preview recipe](../datasets/previews/recipes.json). |

### Archive-wide sweep

Before the rollout, the read-only sweep reconciled all 266 store manifests. All
10,478 object identities were reachable, including existing recipe dependencies.
The [local census](../.local/artifact-representation-20261202/sweep/census.json)
also inventories loose archive containers under `archive/legacy`, `.local`,
`.cache`, `.artifacts` and the top level of `runs/`.

| Slice | Finding and decision |
| --- | --- |
| Shared store HTML | All 771 identities classified. The existing delta format reconstructed 673 candidates exactly against 32 retained gzip bases. Measured potential is **36.66 GB** across the September 30 campaign (14.58 GB), September 29 core builds (11.76 GB), September 27 completion builds (9.31 GB) and smaller slices (1.01 GB). Keep the over-limit and marginal candidates as gzip. |
| Rest of shared store | 289 MB of payloads, including the already compacted worker baselines. Keep their current representations and the plain gzip objects used by recipes. Keep manifest lookups on plain JSON. Gzip could save 404 MB on manifests and would require changing readers and locators. |
| Loose checkout and source archives | Eleven recorded package pins match and the pre-pivot Git bundle passes `git bundle verify`. Keep these recovery packages and their locators. The 247 MB IU X-Ray worker baseline was later [retired after exact restoration](#december-3-live-path-pruning). |
| Legacy source copies and packaged inputs | All 1,852 manifest-listed legacy copies match their Git sources. Keep the convenient copies given the 62 MB at stake. The 184 loose containers include 15 exact duplicate groups, many tied to research inputs or staged workspaces. Keep those paths and resolve ownership before considering same-volume clones. Keep the 15 tracked probe archives as fixtures. |

The first test used `site-v11` through `site-v18`, sharing the preserved
`site-v10` gzip basis. An isolated CLI restore reproduced all 25 occurrences
of the unchanged original manifest with the eight target gzip objects absent. The batch accounts
for **624 MB** of the measured total. Astra High audited the accounting and
recovery plan. Its review identified cross-manifest dependencies, a grouping
error in framework and review builds, and a conflicting catalogue basis. The
corrected sweep retains `site-v10` and includes 218 candidates worth 12.83 GB whose
bases are already in every manifest naming them. The other 455 candidates need
an explicit basis copy for at least one manifest. A second isolated CLI restore
rejected a missing external basis and passed after that gzip object was copied.
An extra basis can offset the savings in a standalone recovery package.
Recompressing three HTML samples with stronger gzip saved under 0.2% per object.

[Measured portfolio](../.local/artifact-representation-20261202/sweep/html-portfolio.json),
[first restore](../.local/artifact-representation-20261202/sweep/full-restore.json),
[cross-manifest restore](../.local/artifact-representation-20261202/sweep/cross-restore.json),
and [recovery pins](../.local/artifact-representation-20261202/sweep/pinned-containers.json).


### December 3 live-path pruning

The December 3 pass released about **41.6 GB of APFS file allocation**. Catalogue
records, recovery plans, handoff payloads and clinical arrays retain their direct
paths. Exact duplicates share blocks. Zero-filled array regions use sparse
storage. All 30 frozen task digests and 11 handoff packages verified. The
[pruning receipt](../.artifacts/archive-pruning-apply-20261203/README.md) records
the allocation method, verification and remaining holds.

Five September verification workspaces rebuilt from the checkout history and
a small local overlay. Their original gate logs and scientific results remain
with their owners. The [workspace recovery guide](../.local/artifact-representation-20261202/gate-workspaces-20261203/README.md)
gives the rebuild command. The model-route WSI fixtures remain at their existing
paths. The [IU X-Ray worker recovery guide](../.local/artifact-representation-20261202/loose-worker-baseline/README.md)
locates the additional occurrence manifest. The existing archive payloads
reconstruct the original tar without storing another copy.
