# Documentation

New to the codebase? Open the [developer field guide](developer-guide.html) for a
standalone, visual why → what → how walkthrough, extension recipes and FAQs.
It works offline; source links use this checkout.

## Use the workbench

| Need | Start here |
| --- | --- |
| Set up, find work, capture an idea, author/run a study, collect and review results | [Daily workflow](workflow.md) |
| Design a useful medical question, curate references and interpret evidence | [Research design](research-design.md) |
| Track experiment support/backfill, restore inputs, replay outputs, build views and media | [Reproduction and presentation](reproduce.md) |
| Explain an internal or external task and build the Task Explorer | [Task Brief rulebook](../presentation/task-explorer/RULEBOOK.md) |
| Browse by task capability, distinguish conditions and separate supporting research | [Task taxonomy](task-taxonomy.md) |
| Explain results, traces, failures or multi-run comparisons from pinned evidence | [Evidence explanation workflow](evidence-explanations.md) |
| Export a research draft or hand work to a submission owner | [Exports and submission](submission.md) |
| Inspect indexed attempts, find traces, compare results, or preview smoke cleanup | [Run inspection](runs.md) |
| Analyze local Codex and med-run tokens, cost estimates, purpose and tool calls | [Workload analytics](workload-analytics.md) |

## Reference

| Need | Start here |
| --- | --- |
| Understand components, research records and execution/presentation flow | [Architecture](architecture.md) |
| Understand story compilation, reader views and export packaging | [Explainer framework](explainer-framework.md#backend-compiler-and-packager) |
| Choose types, validation boundaries and shared versus experiment-local code | [Coding style](coding-style.md) |
| Choose where to put code, experiments, findings, docs or generated files | [Repository layout and file placement](repository-layout.md) |
| Understand ownership, preserved evidence and what belongs in Git | [Governance](governance.md) |
| Find an archive, reuse it or review what still depends on it | [Archive index](archive-index.md) |
| Control local artifact growth, deduplicate payloads and verify recovery | [Artifact retention](artifact-retention.md) |
| Write concise, structured summaries and reports | [Writing style](writing-style.md) |
| Design reader-facing presentation and provenance disclosure | [Presentation design](../presentation/DESIGN.md) |
| Choose and construct concise conceptual, quantitative and source-derived visuals | [Visual explanation rulebook](visual-explanations.md) |
| Add LiteMedSAM / a SAM segmentation tool to an experiment | [Segmentation tool rulebook](segmentation-tools.md) |
| Interpret badges, assessments and the attention queue | [Status vocabulary](status-vocabulary.md) |
| Look up canonical domain terms and examples | [Domain glossary](glossary.md) |

[Contribution rules](../CONTRIBUTING.md) cover setup and checks. Use `med --help`
and `med COMMAND --help` for arguments. [doc-links.json](../configs/doc-links.json)
defines maintained-link coverage; frozen historical sources retain their citations.

## Historical records

[The archive guide](../archive/README.md) links retained research, verification
baselines and exact-byte recovery for retired material.

[The October explainer framework review](explainer-framework.md) records the
migration proposal, its first implementation slice and the storage baseline.
