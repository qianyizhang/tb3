# Historical sources and recovery

Current work uses the [workbench guides](../docs/README.md). Historical status,
commands and proposed next actions describe their capture date. Restoring a
source does not authorize executing it or establish reproducibility.

## Retained research

Group READMEs link their dated closeouts and trace accounts under `history/`.
Current findings and presentation stay separate from those sources.

| Source | Where to read it |
| --- | --- |
| Anatomy, registration, cardiac and landmark session histories | [Anatomy](../groups/anatomy-audit/README.md), [registration](../groups/registration/README.md), [cardiac motion](../groups/cardiac-motion/README.md), [landmarks](../groups/anatomical-landmarks/README.md) |
| Original protocols, outcomes and receipts | [Round register](../docs/research-rounds.md); the owning experiments cite files in `docs/research-rounds/` and `docs/evidence/`. BR numbers are historical provenance, not unique experiment IDs. |
| Dated support and replay baseline | [2026-09-21 receipt](../docs/evidence/experiment-support-backfill-20260921.json); current operations are in [reproduction](../docs/reproduce.md). |
| External-task source research | [Repository survey](../presentation/external-tasks/sources/repository-survey-2026-09-20.md) |
| Retired figure attribution and hashes | [Figure provenance](report-figure.json) |
| Native migration evidence | [MRI replay receipt](../docs/migration/recovery-check.json) and [retired interfaces](../docs/migration/retired-interfaces.json) |

Retained protocols and receipts keep their original bytes. Append corrections or
scoped reviews through the owning experiment. Old `site/`, `site_med/` and `runs/`
links may require retired sources or local artifacts; do not regenerate evidence
to repair them. Build the current presentation with `uv run med present --serve`.

## Recover retired files

The [manifest](manifest.json) records each original path, source commit, SHA-256,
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

The two completed passes saved **90.23 GB of logical storage**, after added store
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
narrows the earlier holds on 47 entire workspace copies. Their historical target
and rebuild references now retain the report-listed files, complete task asset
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

Each tracked recovery record pins an `index.json` under its local campaign root:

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

Accepted/live references, local evidence and original acquisitions remain in
place. Hash-pinned sidecars retain extended filesystem metadata; automatic
restoration covers regular-file bytes, modes and modification times. The Git
bundle chain was checked in an empty repository. Recovery material remains on
the same disk; independent backup has not been established.

## Storage cleanup ledger

The 2026-12-02 recovery-store pass removed **3.53 GB of stored payloads** after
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
