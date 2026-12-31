# Skill lifecycle

Repository-owned skills use semantic versions in `metadata.version` and keep a
local `references/feedback-ledger.md`. TB3 operations skills in `.codex/skills/`
are discovered directly in this checkout. Authoring skills in `skills/` and
packaged solver skills may have installation mirrors under `~/.codex/skills`.
The repository copy owns the instructions and feedback.

`make skills-check` validates all canonical skills. Workspace contracts resolve
from `workbench.toml`; keep relative resource links inside the skill. Compare
mirrored skills without changing them:

```sh
.venv/bin/python -m tb3_medical.skill_checks --installed-root ~/.codex/skills
# Add --skill NAME to select one skill.
```

Matching versions do not prove matching bytes. Inspect differences and preserve
independent feedback before mirroring. CI needs only canonical sources.

The authoring workflow has separate owners: `design-medical-study` prepares a
question and protocol; `author-task-brief` explains the task;
`explain-medical-evidence` interprets retained results.
[Build Medical Report](../skills/build-medical-report/SKILL.md) turns reviewed
single-exam or longitudinal evidence into a private offline comparison with
time and token costs.
[Babysit](../.codex/skills/babysit/SKILL.md)
handles authorized pickup, monitoring and resumption of an existing TB3 job.

[Run Series Study](../.codex/skills/run-series-study/SKILL.md) is local to TB3
and requires explicit invocation with `$run-series-study`. It coordinates one
blinded read per exam, one dated joint read, independent review and the private
report. Use its [CT recipe](../.codex/skills/run-series-study/references/ct-recipe.md)
to check prepared inputs without dispatching a reader.

[Spin out a lab](../.codex/skills/spin-out-lab/SKILL.md) is a manual TB3
authoring workflow. Invoke `$spin-out-lab` to transfer research decisions,
study preparation, analysis methods, visual tools and agent benchmarks to
a new or existing lab. Keep original evidence here. Check that a contributor
can prepare a fresh synthetic study in addition to running baseline replays,
the viewer and native Harbor controls in a clean checkout.
Contributors to the resulting lab do not need the skill or this checkout.

The evidence skill has maintenance review cases. Packaging checks and case
definitions alone establish packaging and documented expectations. New agent
evaluations need their own execution scope and receipts.

The story production campaign and its `author-task-story` skill retired after the original review. The last source is at `d4adcf97`.

The retired `complete-explainers`, `govern-artifacts` and `video-explainer` skill
trees and their feedback ledgers are recoverable from Git at `6286327f`. Use the
[retained story guide](../presentation/EXPLAINERS.md),
[artifact retention guide](artifact-retention.md), or
[video guide](../presentation/tours/TOOL.md#video-from-an-established-explanation)
for current operations.

Version changes describe instruction behavior:

- **Patch:** correction or clarification without a material workflow change.
- **Minor:** new mode, decision rule or materially improved workflow.
- **Major:** incompatible invocation, output or safety contract.

When condensing or consolidating a skill, review the semantic diff: preserve
required outcomes, inspection steps and claim boundaries. Moving a requirement
into a mode must not make it disappear from other applicable modes; replacing an
explicit action with a general preference is a behavior change.

Every ledger entry records the version that was actually invoked. Use
`unversioned` only for a genuinely historical invocation. Do not silently replace
it with the version containing the eventual fix.

## Material-only feedback

At closeout, a skill invocation considers whether it exposed reusable evidence:
explicit user feedback, a correctness/safety caveat, recurring footgun, material
wasted effort, instruction ambiguity, or a successful pattern worth standardizing.
Routine success creates no entry. Ledger work must not block the requested output
or broaden the task.

Each ledger keeps a short **Active lessons** section for normal invocations and an
append-only **History** for maintenance. A severe confirmed correctness or safety
issue can justify one-entry action. Other generalizations normally need repeated
independent evidence or explicit user direction. Retain resolved and declined
entries with their resolution version.

Never put patient data, credentials, bulky traces or unsupported interpretation in
a skill ledger. Link to a durable task or artifact and state only the reusable
workflow lesson. If the canonical skill source is not writable or is outside the
current task's scope, provide a compact suggested entry instead of creating a
second ledger.

## Shared engineering skills

The shared skill suite is installed once at user scope from repo-kit;
its lock and update procedure live in the sibling checkout at
`../repo-kit/docs/skill-suite.md`.
The medical skills described above remain canonical here and keep their separate
versions, evidence boundaries and installation mirrors.

Resolve `GLOSSARY.md` to the [domain glossary](glossary.md) and relevant group
contracts; resolve ADRs to consequential decisions in the owning group or
architecture docs.
`CODING_STANDARDS.md` maps to [coding style](coding-style.md),
[CONTRIBUTING.md](../CONTRIBUTING.md) and the existing checks. `next-slice` reads
the relevant group's goals and findings. Use `show-me` for visual explanation and
the evidence skill for medical interpretation from pinned sources.
Accepted decisions and launch authorizations retain their original scope.

For completed slices, `finish-work` uses [governance](governance.md), the owning
group contracts, and [artifact retention](artifact-retention.md). Run the existing
staged-artifact gate for tooling changes. Frozen bytes and original scores remain
historical evidence; a code correction does not reinstate invalidated findings.
