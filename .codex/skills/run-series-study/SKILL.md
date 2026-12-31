---
name: run-series-study
description: Manually orchestrate a TB3 longitudinal imaging study with one blinded read per exam and one independent read of the entire dated series. Validate the comparison and deliver a private interactive report.
metadata:
  version: "1.0.0"
---

# Run a series study

Use only on explicit invocation. Own the study through the requested stop
condition. For N distinct exams of one patient, the medical deliverable is
N isolated single-exam reports and one independent dated series report.
Qualification and failed attempts are separate ledger entries.

## Establish the scope

- Start at the root containing `workbench.toml`. Check Git status, active
  writers and `uv run med list QUERY`. Read the group contract, idea decisions
  and relevant protocol. For the prior CT design use
  `groups/longitudinal-reading/experiments/ct-span-v1/protocol.md`.
- Resolve the series, exam count, authorized source and data transfer,
  model, effort, timeout, replacement budget and requested deliverable from
  the current request and applicable decisions. A study ID or skill mention
  alone grants no launch. Respect plan-only and report-only requests. Reuse
  existing authorization within scope. Never import another patient's
  permissions, quota exception, pilot outcomes or case clues. For an explicit
  repeat of the 5935 design, the prior condition was GPT-6.3 Astra high
  with 3600 seconds per read. Record the exact selected condition.
- For an existing run, use `$babysit` and the same checkpoint before starting
  anything. For completed reads, verify the locks and continue at comparison.
  Create a separate owner session only if requested. Pass operational scope
  without answers, reference findings or hypotheses.
- Before background work state the trigger, scope, extra attempts, private
  retention and stop condition. Keep one owner and an append-only decision
  ledger in the study's private directory. Record user decisions separately
  from operator judgments and note any departures from the prior design.

## Prepare and blind

Use `docs/workflow.md` for authoring, shared Colima, independent case batches,
the local Codex launch rulebook and collection. For a new study use
`med new GROUP EXPERIMENT --title TITLE` to scaffold a fresh experiment
revision and private workspace. Register the study with its group and dataset
before collecting evidence. Use current generated runtime files. Preserve
prior freezes and do not execute historical preparation scripts.

1. Select only the authorized examinations. Verify source revision, file hashes,
   patient membership, actual dates, anatomy, coverage, orientation, voxel
   geometry, intensity scaling and acquisition differences. Resolve ties and
   alternate reconstructions explicitly. Keep the source mapping private.
2. Give each fresh solo session only its own exam and the same neutral prompt.
   Give a separate fresh session the exact same exams in verified order with
   approved dates and technical metadata. Never feed the joint reader solo
   answers. Inspect all solver-visible paths and mounts for leaks, including
   names and headers. Keep source reports, keys, review notes, other readers'
   output and authoring instructions outside the solver.
3. Use the [CT recipe](references/ct-recipe.md) for the one-volume layout,
   prompts and preview example. For multi-sequence studies preserve each
   exam's phase grouping and verify every shared input by digest. Record the
   verifier contract and lock the assessment plan before reading outputs.

## Run and supervise

- Check `med doctor`, available resources, the approved model route and the
  rulebook's start-only quota policy. Preserve the requested model and effort.
  Set both retry limits explicitly. Default to zero fresh replacement turns
  without authorization. Keep credentials out of the ledger.
- Preview the exact batches. Qualify a new or changed route first with a
  bounded synthetic image on the same client, base, network, capabilities,
  Compose and verifier arrangement. Confirm image delivery, a completed
  turn, a correct shell-written answer and an independent verifier pass.
- Use `med batch` with explicit cases and one checkpoint owner. Keep the toy
  out of the medical queue. Plan N singles and exactly one joint read, in one
  queue or disjoint queues. Limit combined workers by actual disk, memory
  and CPU. Reserve capacity for the larger joint package. The joint reader
  need not wait for the solo reports.
- Follow `$babysit` through collection. Save stdout on failures. Check
  `med batch status --id ID`, live writers and the original receipts before
  recovery. Resume the original plan only under the current rulebook.
  Never replace delivered answers, reset retry budgets or count transport
  failures as medical findings. On a blocker preserve partial evidence,
  name the missing cases and stop only the affected work.

## Lock, compare and report

1. Before opening answers or source reports, complete and hash an independent
   image-only review. Record native centers, landmarks, neighboring slices,
   visibility, competing matches, measurement rules and uncertainty. This
   can overlap inference. If prior knowledge compromises blinding, disclose
   it and label the review retrospective. Avoid reading answers in progress
   logs. Bind all original answers, receipts, task digests, model conditions,
   traces and returned views by case and hash before unsealing. If a read is
   missing, settle recovery before any partial comparison.
2. Use `$explain-medical-evidence`. Compare the locked sample, pooled singles,
   explicit joint links and private source reports. Count unique sites and
   site–date pairs separately. Keep the original denominator fixed and mark
   later discoveries. For each apparent gap inspect delivered views, candidate
   lists, targeted measurements and final wording. Separate missing full
   points, reported ranges, uncertain identity and absent evidence. Image
   delivery alone cannot establish recognition. Report unequal budgets and
   reference limits. Verifier success establishes delivery only.
3. Retain scoped records per the workflow and verify `med evidence collect`
   and `med evidence check` against the final catalogue. Check dependent
   inventories when registry entries change. Preserve prior evidence hashes.
4. Use the repository's `skills/build-medical-report/SKILL.md` and its
   longitudinal example for a standalone private timeline. Include complete
   readings, native views, measurements, location and trace evidence, source
   limitations, and per-read runtime and cost including interruptions.
   Run its series HTML audit and offline browser checks on the delivered file.
5. Reconcile N + 1 expected answers with accepted deliveries and outstanding
   jobs. Link the report, ledger, evidence and checks. State which answers
   arrived, what remained ambiguous, the estimated cost and any retries. Record consequential
   findings in the group, run the applicable gates and commit only owned
   records locally. Stop after delivery. Do not publish or launch follow-ups.

Review [active lessons](references/feedback-ledger.md) at closeout.
