# Downstream repositories

Use this registry to find the repository that owns a submitted task or a
research program. TB3 keeps the original experiments and evidence. Each
downstream repository owns its current plans, implementation and results.

| Repository | Scope | TB3 handoff and source revision | Start in the downstream checkout |
| --- | --- | --- | --- |
| `tb3-clean` | Independent submission package for organ ownership, aneurysm localization and heart omission | [Submission ownership](submission.md#qualification-and-handoff) · `6ca76458` | `README.md` for the tasks, `EVALUATION.md` for qualification, `evidence/package-manifest.json` for provenance |
| `neurovascular-lab` | Explore cerebral vessel anatomy and measurements with potential clinical value. Test how reliably and efficiently agents can produce those analyses. | [Tubular anatomy](../groups/tubular-anatomy/README.md#independent-neurovascular-lab) · `ab1cb486` | `README.md` for setup, `RESEARCH.md` for proposals, `neurovascular/study.py` for CTA/MRA packets, `neurovascular/attachments.py` for branch checks, `cases/topcow012.json` for calibration inputs |
| `longitudinal-lab` | Explain clinically relevant changes across CT and MRI visits. Evaluate agent localization, correspondence, reporting and cost. | [Longitudinal reading](../groups/longitudinal-reading/README.md#independent-longitudinal-lab) · `8d9e3ba1` | `README.md` for setup, `RESEARCH.md` for proposals, `longitudinal/study.py` for packets, `cases/study.md` for verification, `.codex/skills/run-series-study/SKILL.md` for manual orchestration, `viewer/README.md` for visual review, `cases/baseline.json` for study provenance |

The revisions identify the TB3 sources recorded in the downstream manifests.
Resolve each repository by name in your own workspace. Paths in the last
column are relative to that repository. A TB3 clone does not include these
checkouts or their private data.
