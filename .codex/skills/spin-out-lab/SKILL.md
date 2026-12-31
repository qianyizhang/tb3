---
name: spin-out-lab
description: Transfer a TB3 research direction to a new or existing lab, verify independent use and retire superseded source scaffolds within scope. Invoke explicitly for a lab spin-out or handoff update.
metadata:
  version: "1.5.0"
---

# Spin out a lab

Use on explicit request. Start with one reproducible experiment. Keep related
tasks together when they share tools and evaluation. Read the source and
destination instructions and the approved scope. Check both Git states,
active writers and the destination before creating files. Preserve existing
work and use a fresh destination for a new repo.
For an existing lab, compare the current handoff with the requested scope.
Fill gaps in place. Preserve downstream decisions, tools and newer results.

## Define both research questions

- **Which analyses could deliver clinical value?** Explore new ways to
  answer a clinical question. Explain who could use the result, what it
  could help them decide and how to test whether it helps. Show the
  supporting evidence, competing interpretations and uncertainty.
  Treat improved patient outcomes as a hypothesis until directly evaluated.
- **How can agents deliver those analyses reliably and efficiently?**
  Compare tools, instructions and workflows against a matched baseline.
  State quality measures and budgets. Track omissions, uncertainty and
  costs separately from technical delivery.

Make both questions concrete for the domain. A neurovascular lab might
explore how to distinguish arteries from veins on a single scan. A
longitudinal lab might examine whether a finding changed across visits.

## Draw the boundary

- Locate the owning group with `med list`. Read its decisions, protocols,
  findings and methods. Inspect relevant ignored scripts as text. Never run
  historical launchers to discover dependencies.
- Record the source revision, experiment IDs, file digests for private inputs,
  reference versions, usage restrictions and expected numbers before porting.
  Mark previously investigated cases as development data. Group by patient
  across visits, scans and releases. Keep held-out patients outside tuning.
- Keep frozen evidence and original scores in the source. Extract only the
  reusable methods, study workflow, tests, evaluator and viewer. Replace checkout paths with explicit
  inputs. Keep raw data, private runs, credentials and checkpoints outside Git.
  Retain source attribution. Resolve redistribution rights before publication.

## Make the next study possible

- Follow one study from source selection through preparation, reader
  instructions, independent review, scoring and interpretation. Look for
  group methods, local study skills and private scripts that supply steps
  the replay skips. Record what already works, what to port and what
  stays with the original evidence. Keep runtime supervision with its owner.
- In the lab's research guide, connect each open question to its baseline,
  failed or inconclusive approaches, proposed control and decision to
  reopen. Cite the source revision, protocol and findings. Preserve who
  decided what. Historical launch approvals never transfer.
- Give contributors a runnable offline starting point for a fresh case.
  Use synthetic inputs to exercise the actual study design, including
  grouping, reader isolation, measurements and a meaningful failure.
  Keep review keys and receipts separate from reader inputs. Document
  what still needs manual review or a separate runtime. A synthetic
  Harbor exercise alone may omit these research steps.
- From an unrelated clean checkout follow the README through the new
  study example without the source repo. Check the affected historical
  comparisons separately. For a scoped update, rerun affected checks
  and repository gates without rebuilding unchanged deliverables.

## Carry over the visualization

Treat visual inspection as a core research tool. Find the rendered examples,
builders, input contracts and private dependencies, including ignored scripts.
Port the reusable builder and assets. Keep access to original reports separate
from newly rendered views. Give the lab its own synthetic demo with working
controls, a static fallback, native coordinates, units, sources and a legend.
Keep private builds separate from any public output.

For independent private replay, pin an explicit input bundle with relative
paths. Where authorized, stage only the required local files outside Git.
Verify hashes before processing. Keep the bundle relocatable without a
parent checkout. Rebuild a representative view from that bundle. Check it
and the demo in a browser, including keyboard use and the no-script fallback.

## Build and prove independence

1. Give contributors a fast local test and a synthetic replay using only lab
   dependencies. Exercise a meaningful negative control. Keep solver inputs,
   reference answers and evaluation code separate.
2. Provide a native Harbor task with a reproducible public Docker base, an
   oracle and a separate offline verifier. No parent checkout, private image,
   model login or custom launcher should be needed for the controls.
   Include the [optional agent launcher](references/agent-launcher.md) in
   the lab. Adapt the bundled files to its synthetic task and test both
   previews when TB3 is available. Use the sibling TB3 runtime if present
   and plain Harbor otherwise. Never retry a failed launch on another route.
3. Replay each requested study against frozen metrics when available.
   Identify shared attempts and distinguish recomputation from viewing a saved report.
   Verify hashes before reading. Report missing evidence or mismatches and
   keep them distinct from model performance.
4. Test a clean clone in an unrelated directory with a fresh environment.
   Run the documented checks. For authorized Docker checks run Harbor directly
   with oracle and nop in a Docker-shared jobs directory. Inspect trial exceptions and rewards (1 and 0).
   Distinguish local verification from Docker execution and live inference.
5. Link the source group and lab by stable repository name, revision and
   relative record paths. Identify the owner of future changes.

## Consolidate the source

Assess source retirement on every handoff, including updates to existing
labs. Follow TB3's governance and the current request. If removal is outside
scope, report concrete candidates and the remaining consumers or decisions.
When authorized, complete the following steps.

1. Trace imports, dynamic discovery, skill registration, build scripts,
   docs, external users, evidence paths and hashes. Separate active shared
   services, frozen evidence and their dependencies from finished authoring
   scripts. Check ignored inputs and live writers without running launchers.
2. Consolidate by capability. Keep a reusable measurement, test or domain
   rule in its new owner. Drop obsolete launch variants and one-off builders
   when their outputs or replacements suffice. Do not duplicate whole trees
   or create archives by default. Preserve source contracts, licenses, path
   ledgers, private import dependencies and original judgments.
3. Verify the destination first. Check representative successes and failures,
   compare pinned outputs at the required precision and record any limits.
   Distinguish opening saved layers from rebuilding the original analysis.
   Check the actual source bytes at a named revision, including any required
   LFS payloads. Resolve symlinks before removal. Keep uncertain files in
   place and continue with independent cuts.
4. Remove only the identified obsolete files and their dedicated tests or
   registrations after moving needed coverage. Update callers, group guides
   and recovery links together. Record the revision and former paths in
   `docs/archive-index.md` where historical readers still need them. Never
   rewrite an evidence hash to accommodate retirement.
5. Check a clean staged source tree with the old paths absent. Run both
   repositories' gates and verify the lab still works independently. Report
   what disappeared, the replacement or loss, retained exceptions and any
   remaining recovery obligations. Keep commits scoped by repository.

## Register the handoff

- In TB3, add or update one row per independent repository in
  `docs/downstream-repos.md`. Look up the repository by name first.
  Describe its research scope and ownership beyond the initial exercise.
  Link to the owning TB3 handoff and use the source revision pinned in the
  downstream manifest. List entry points relative to the downstream root.
- Check the root README link, the handoff anchor and each downstream path.
  Reconcile stale group descriptions with the downstream README. Keep
  current plans and run status in the downstream repository. Include the
  research guide and offline study entry point in the handoff.
- If nothing was retired, still run each repository's gates. Report local
  commits, limitations and remaining work.

Stop at the authorized handoff. No implicit model reads, publication, source
deletion, data relocation or ongoing synchronization. Record reusable lessons
only in the [feedback ledger](references/feedback-ledger.md).
