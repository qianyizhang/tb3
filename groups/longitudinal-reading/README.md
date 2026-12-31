# Longitudinal reading

Can agents compare examinations with reproducible measurements and source-grounded interpretations?

Mechanical contract success is not a clinical pass. Sequence selection, measurement definition and reference units must be stated.

Use `uv run med list --group longitudinal-reading` from the repository root to find TB3 protocols and frozen evidence. Start new cross-visit research in the lab below.

[Capability story](presentation/story.md) · [Working contract](AGENTS.md)

## Independent longitudinal lab

The sibling repository `longitudinal-lab` owns new work on explaining
clinically relevant changes across visits and evaluating how reliably and
efficiently agents produce those analyses. Start with its `RESEARCH.md`
and `longitudinal/study.py` for independent and joint CT or breast MRI
reading packets. Invoke `$run-series-study` in that checkout.
See its offline viewer, `cases/baseline.json` and native Harbor task
`tasks/visit-links`. It has no required dependency on this checkout.

TB3 retains the original protocols, scores and private evidence for
[four CT reads](findings/ct-open-read-v1-results.md), their
[five-scan extension](findings/ct-series-read-v1-results.md),
[seven CT scans](findings/ct-seven-v1-results.md),
[five CT scans over 638 days](findings/ct-span-v1-results.md) and
[four breast MRI visits](findings/mr-series-v1-results.md).
The lab's viewer can evolve independently of TB3's general report skill.
Replays do not authorize new reads or change the original adjudication.

[Data sources](sources.json) · [Retained examples](examples/README.md) · [Methods](methods/README.md)

[Five individual reads and one dated series read](findings/ct-series-read-v1-results.md) compare temporal interpretation, spatial correspondence and reporting gaps.

[Four blinded CT reads](findings/ct-open-read-v1-results.md) distinguish spontaneous reporting, localization and interpretation on a selected single-patient series.

[Longitudinal-CT data/GT review](examples/longitudinal-ct-review-20260922.md) ·
[Proposed lesion-correspondence task](presentation/briefs/longitudinal-ct-correspondence.md)

[Image-only Astra-medium / Sol-xhigh pilot](findings/longitudinal-ct-image-only-comparison.md):
separate detection, segmentation and correspondence scores with native image
review; exact merging interpretation remains under review.

[Trace methodology and failure attribution](findings/longitudinal-ct-trace-attribution.md):
separates lesion acceptance, instance partitioning, boundary construction and
upstream effects on links/events using saved actions and quantitative diagnostics.

[Revised Astra medium and localized recognition](findings/longitudinal-ct-v2-and-localized.md):
strict localization improves from 2/6 to 3/6, but exact center cues do not rescue
the remaining separate focus; both indicated structures are explicitly rejected
as normal/benign. Recognition relative to GT and clinical adjudication are distinct.

[Second case selection](examples/longitudinal-ct-case02-selection.md): source documentation,
300-patient metadata screen, and a new liver-dominant pair with persistence and
new lesions; the revised image-only contract is retained.

[Second-case Astra result](findings/longitudinal-ct-case02-astra-medium.md):
3/22 instances and 2/15 exact events despite foreground Dice 0.799/0.891;
one reported vessel exclusion falls inside a missed new reference lesion.

[Could the new liver findings be seen on the prior CT?](findings/longitudinal-ct-prior-visibility.md)
Cued review of all eight sites, including a possible prior correlate near a rib,
a wrong-site control and a proposed blinded reporting task.

[Clinical-context study](findings/longitudinal-ct-context-hypothesis.md): supplying
verified broad context recovers the same three instances; explicit recognition
disagreement and incomplete rendered coverage remain distinct explanations.

[Comprehensive curation](findings/longitudinal-ct-curation-comparison.md): an explicit
all-size inventory goal and permissive candidate policy retain additional
uncertainty, but recovery stays 3/22. One target is gained and another rejected
as vascular; exact events fall to 1/15 because the gained target is unresolved.

[Report-backed reading proposal](ideas/report-backed-diagnostic-reading.md): BR-018
keeps source reports private for evaluation. Its recovered preparation scaffold
has no admitted case or model trial; the case-backed explainer remains unfinished.
