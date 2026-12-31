# Efficient artifact retention

Preserve provenance for every occurrence; store identical bytes once. A task's
identity, role, original location and review history remain separate from the
content hash of its payload.

This guide defines the workflow implemented by `med artifacts`. General
ownership and retirement boundaries remain in [the checkout retention policy](governance.md#keep-the-checkout-lean).

## Archive rulebook

At closeout or during a pruning review, ask what a future consumer must still
be able to do. First check the owner, active writers, access and licensing
boundary, and [retention obligations](governance.md#lifecycles). Hold an active
or unresolved scope in place and record the question its owner needs to settle.
For closed material, choose the simplest action that meets every known need.

| Future need | Action |
| --- | --- |
| The work is finished and the output has served its last consumer. | **Prune.** Once the useful conclusion is recorded and evidence and recovery dependencies are checked, retire authorized scratch restores, spent logs or disposable builds under the [verification-bundle rules](governance.md#verification-bundles). |
| An equivalent build will suffice. | **Rebuild on demand.** Retain the inputs, tool versions and build instructions. Check that they can reproduce what the consumer needs before retiring the generated copy. A cited witness has an exact-byte obligation. |
| A tool, receipt or person needs the original path to open directly. | **Keep live.** On APFS, use copy-on-write clones for byte-identical files when their private disk allocation justifies the work. Verify the live path, content hash, required metadata and independent editability. |
| The exact original is needed later and the consumer can restore it first. | **Archive.** Use one gzip object per distinct content hash within the same access and licensing boundary. Record each occurrence's path, role and metadata in its manifest. Follow [verification and retirement](#verification-and-retirement) before releasing the original. |

Use a supported single-level recipe only when measured savings justify its
extra recovery dependency. Count the base, recipe and manifest, including any
extra base a standalone handoff must carry. Prefer ordinary gzip when the
difference is small. Preserve required metadata beyond the reader's coverage
separately, or keep the original live.

Label an estimate **measured candidate** until the change is applied and
verified. Report the storage actually reduced and its unit. Count overlapping
clone, compression and retirement candidates once. For new builds and workers,
[avoid making the repeated copy in the first place](#prevent-the-next-accumulation).

### Keeping large files directly readable

- **Sparse arrays.** When a replay opens or memory-maps an array at its original
  path, long runs of zero bytes can be stored as filesystem holes. Reads still
  return zeros. On a closed file, verify that each aligned range is entirely
  zero, keep a rollback copy through readback, and check the full hash, inode
  and required metadata. Exercise the original reader. A dense array or a
  volume without sparse-file support may offer little saving.
- **Choose the clone source by metadata.** Two byte-identical files can carry
  different provenance or group metadata. When a replacement cannot preserve
  one occurrence, keep that file as the source and try cloning the other
  occurrence. Verify its extended attribute values, ACL, ownership, flags and
  timestamps before releasing the original. Hold the pair if neither direction
  works. For already-shared files, measure the old blocks as the last reference
  releases them.
- **Rebuild disposable checkouts from history and a small overlay.** A gate
  checkout can contain staged source that never landed in a commit. Record the
  file inventory, modes and index entries, reference reachable Git blobs, and
  keep the few missing blobs locally. Rebuild into a fresh directory and compare
  the result before retiring the checkout. Preserve its check results and any
  local fixtures a future check still opens.

In the [December pruning pass](../archive/README.md#december-3-live-path-pruning),
verified zero ranges released 7.69 GB with the research files still directly
readable. The [archive index](archive-index.md) identifies which consumers need
live paths and which collections can be restored or rebuilt.

## Retention decisions

For a scope needing exact recovery, record the owner, closed writer state,
consumer references, roles, licenses and original receipt/source hashes. Retain
failed/rejected attempts' identities and decisive evidence separately from later
successes. Copied workspaces need their baseline commit, dirty bytes, tool/lock
identity and a tested restore route. Active or unclassified scopes stay in place.
For accepted explainers, trace the ledger through the receipt and packet or batch
to its outputs, inspection witnesses and source pins. Treat direct references as
the starting point for checking consumers of the whole bundle.

`keep`, `archive`, `rebuild` and `unknown` are retention intentions in a job;
`active`/`closed` describe writer ownership. These fields do not change original
scientific acceptance, promote a task, or authorize deletion. A rebuild recipe
alone is not proof that historical byte-identical recovery will work.

## Directory references and copied workspaces

A directory named as a historical apply target or rebuild working directory
does not by itself define a live dependency on every file below it. Inspect the
actual report fields and consumers. Keep explicit receipt/report files, complete
task asset bundles needed by relative manifest paths, local evidence, environment
links and unclassified outputs. Use recorded Git trees to identify copied source
paths; preserve exact bytes through occurrence manifests even when the original
baseline is unknown. Record that gap instead of inventing a commit.

Source needed by an old rebuild command must first be materialized from its
archive. Track only a concise recovery record; share metadata sidecars and use
incremental Git bundles against an already verified base when that avoids
redundant provenance copies.

## Shared bytes, separate occurrences

A retention job records owner, source task, provenance links and disjoint scopes.
Each scope supplies role, state, retention intention, reason, references and an
optional rebuild recipe. A plan snapshots the entire job and its hash, timestamp,
Git commit if available, and each regular file's original workspace-relative path,
SHA-256, byte count, mode and modification time. Dirty source bytes are captured
by file hashes; a Git commit by itself does not describe uncommitted work.

The local object store uses:

```text
store.json                      Store format marker
objects/ab/<sha256>.gz           One compressed exact-byte object
recipes/ab/<sha256>.json.gz      Optional recipe for the exact same object bytes
manifests/<manifest-sha256>.json Portable occurrence/provenance manifest
```

Objects are verified after compression and reused only after checking their
uncompressed digest and length. Publication is exclusive; receipts never replace
existing receipts. Repeated occurrences can have different modes, timestamps,
roles and review outcomes. Restoration writes separate regular files with their
original contents, permissions and modification times; it does not create shared
writable hard links. Store objects are read-only against accidental edits, not a
security or immutability guarantee against the filesystem owner.

A recipe takes precedence when both representations exist. A splice combines
literal bytes with whole, verified gzip objects. A Zstandard delta reconstructs
an object from one verified gzip basis and requires the `zstd` executable.
Recipes use plain gzip dependencies and never chain. The reconstructed bytes
must match the size and digest in the original occurrence manifest. Keep recipes
and their dependencies together when copying a store. Referenced stored bytes in
pack receipts include each recipe and its dependency files once.

Use a shared store within one access/licensing boundary to deduplicate across
jobs. Do not merge private and public publication stores merely because bytes
match. Source notices and case/reference roles remain occurrence metadata.

## CLI scaffold

Run from the workspace with its existing environment. All outputs must be fresh;
store and output locations must be separate from source scopes. An external
store can be supplied as an absolute path, subject to filesystem permissions.
Paths must not traverse symlinks; on macOS, use `/private/tmp` rather than the
`/tmp` alias for temporary destinations.

| Command | Result | Source files |
| --- | --- | --- |
| `init` | Editable job with active, unclassified scopes | Unchanged |
| `plan` | Exact occurrence manifest and duplicate-byte summary | Unchanged |
| `pack` | Compressed objects, stored manifest and fresh receipt | Unchanged |
| `verify` | Object digest/length check against a supplied manifest | Not required |
| `restore` | Separate files under a fresh recovery directory | Not required |
| `retire` | Intent, removal journal and completion result | Enumerated, authorized copies removed after verification |

```sh
uv run --no-sync med artifacts init .local/campaign/worker-finished \
  --id campaign-worker-retention --owner assistant \
  --source-task codex://threads/THREAD_ID \
  --output .local/retention/job.json
```

Edit the generated job after ownership/reference review. Its defaults are
`active`, `unknown` role and retention; planning works immediately but packing
requires closed, classified scopes with reasons. If a folder mixes roles, narrow
the disjoint scopes. Add evidence and handoff paths to `references`; add baseline
commit, dirty patch and source acquisition locators to `provenance`. These are
contextual references, **not automatically followed or copied**; include required
recovery files explicitly in the scopes.

```sh
uv run --no-sync med artifacts plan .local/retention/job.json \
  --output .local/retention/plan.json
uv run --no-sync med artifacts pack .local/retention/plan.json \
  --store .local/artifact-store --output .local/retention/pack.json
uv run --no-sync med artifacts verify .local/retention/plan.json \
  --store .local/artifact-store
uv run --no-sync med artifacts restore .local/retention/plan.json \
  --store .local/artifact-store --output .local/retention/recovery
```

The plan reports file count, unique objects, logical bytes and duplicate logical
bytes. The pack receipt pins the exact portable manifest and reports added and
referenced compressed bytes. Keep its manifest hash outside the object store in a
concise retained record when needed. Later recovery can use the stored manifest
without the original job, source paths or checkout bytes; `verify` and `restore`
do not require a workbench checkout. `verify` checks payloads
against the supplied manifest; compare that manifest's reported hash to the
retained receipt to establish the provenance chain.

Default limits are **20,000 files / 10 GB** per job, checked before hashing.
Deliberate job edits can raise them, but scope by owner or snapshot first. A plan
hashes all selected files for provenance. Packing rehashes sources once, checks
membership and metadata again at completion, and verifies compressed objects.
It does not repeatedly audit unrelated raw runs. Summaries stay small; potentially
large plans stay local. Do not track whole inventories of every intermediate file.

Restoration keeps the original workspace-relative hierarchy beneath the fresh
destination. Excluded paths are outside the manifest. To reconstruct a workspace
that used exclusions, combine the archived source with separately retained files
after checking their recorded hashes. Environment links and availability need
their own recovery record. See [completed migrations](#applied-migration) for the
existing archive indexes and checkpoint-specific instructions.

## Verification and retirement

The tool aborts on changed source content/membership, unknown or active packing
scopes, escaping paths, symlinks, special files, unsupported permissions, corrupt
objects or non-fresh outputs. Failed packing can leave verified unreferenced
objects without publishing a successful pack receipt. Restore verifies every
distinct object before creating the destination. A failure after materialization
starts leaves the partial destination and its `.artifact-restore-incomplete`
marker for diagnosis.
There is no automatic garbage collection or age-based prune. Explicit retirement
requires a pinned plan, a verified store and a complete restored copy.

Before retiring an existing live copy:

1. Identify the exact closed scope and consumer references, including source
   receipts, failed attempts, handoffs and dirty changes. A campaign inventory
   is a starting point, not a complete retention graph.
2. Pack, verify and restore. Compare original occurrence hashes, not merely file
   counts. If independent backup is required, copy the store/manifest to the
   designated independent destination and verify there. A same-disk pack does
   not establish independent backup or reclaim any source storage.
3. Retain a compact archive map with original path, manifest/store locator,
   manifest hash, reason, actual actor/source and recovery-verification record.
   Legacy acceptance readers still expect their original paths; materialize exact
   bytes there through an explicitly reviewed recovery operation before use.
4. Retire only the enumerated scope already authorized by the user. Unknown
   dependencies, active writers or missing recovery evidence keep it in place.
   Never rewrite old acceptance hashes to point at newer renders.

Current recovery covers regular file contents, basic modes and modification times.
It does not preserve symlinks, empty directories, hard-link topology, ownership,
ACLs, extended attributes or sparse-file allocation. Directory permissions are
created using the current environment. This limits what can be retired from a
workspace snapshot; preserve unsupported metadata separately or use an appropriate
verified archive. Explicit retirement removes only the enumerated regular files;
parent directories and excluded paths remain in place.

## Authorized migration

`med artifacts retire` applies an already authorized, exact archive scope after
verification. Scope `exclusions` map normalized workspace-relative descendants
to preservation reasons. They must be enumerated; there are no ignore globs.
Use exclusions to retain live references and environment symlinks. Excluded paths
are not archived, so include their separate recovery needs in the record.

```sh
uv run --no-sync med artifacts retire PLAN.json --store STORE \
  --recovery FRESH_RESTORED_DIRECTORY --plan-sha256 EXACT_PLAN_SHA256 \
  --authorization codex://threads/AUTHORIZING_TASK --output NEW_RETIREMENT_RECORD
```

The command rejects tracked files and raw run/input/freeze roots. It verifies the
stored occurrence manifest, every stored object, all restored bytes/modes/mtimes,
and all source fingerprints before proceeding. The recovery, store and record
must be separate from source scopes. Its durable `intent.json` pins the full
manifest before removal; `events.jsonl` records progress in batches of 128, and
`result.json` exists only on completion. After interruption, reconcile the pinned
manifest against live path existence/hashes; absence of a buffered event does not
prove that a source still exists. Never rerun a changed or partial plan blindly.

Keep the compact retirement result and manifest/store locator in the archive map.
Temporary restored copies made solely for verification can be removed after a
successful retirement, preserving their verification receipt and the object store.
This does not confer independent-backup status.

## Applied migration

Completed migrations, dated measurements, pinned indexes and recovery routes
remain in the [archive overview](../archive/README.md#consolidated-explainer-artifacts).

## Prevent the next accumulation

- **Production:** one immutable catalogue build per identical source/build hash;
  export only the dependencies of a selected task. Share identical images by
  content hash across served pages. Use lossless WebP for display previews when
  it saves bytes and the decoded pixels and rendered view have been checked.
  Keep original acquisitions and hash-pinned historical outputs byte-exact.
- **Workers:** recoverable baseline plus a focused patch and unique inputs; reuse
  shared objects across jobs instead of repeated full `baseline.tar` and extracted
  snapshots. Keep each worker's handoff and failures independently addressable.
- **Closeout:** pack completed exact-recovery scopes once and link their compact
  manifest/receipt. Remove spent maintenance output under the lifecycle rules.
- **Budgets:** report per-family and per-batch sizes using existing packaging
  receipts. Establish budgets from representative native-image/spatial pilots.
- **Deletion:** no time-based purge or automatic object GC. A future GC requires a
  complete manifest-root set, a grace period, recovery validation and explicit
  retirement authority. Absence from one ledger does not make an object disposable.

Packing is additive and writes ordinary gzip objects. When changing their
representation, pin the targets and reserve every plain gzip base needed by a
recipe. Restore each affected manifest from its portable file list with the
target gzip files absent. Compare paths, hashes, modes and modification times.
Keep the originals in a rollback hold until the published store verifies.
The [storage cleanup ledger](../archive/README.md#storage-cleanup-ledger)
records the applied scope, portable copy lists and recovery tools.
