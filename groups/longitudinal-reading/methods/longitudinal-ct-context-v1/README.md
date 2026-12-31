# CT clinical-context experiments

The [two conditions](protocol.md) used the same cleaned scans and pinned
solver image as case02. The supplied arm reused the case02 evaluator.
Inference used a schema-only evaluator. Neither session saw the other's
output. Original controls checked the input allowlist, mounts and egress.
Each arm had one attempt without automatic retry. See the [method index](../README.md)
for the retired preparation and launch workflow.

## Analysis

`audit.py {inference,supplied}` reads saved terminal evidence and counts image
observations, tool calls and permitted/blocked transport destinations. An image
observation does not prove the model attended to each displayed feature. A
source-string search is supplementary evidence, not an isolation guarantee.

`analyze_supplied.py` independently replays the frozen lesion scorer, compares
saved scores, reports predeclared GT size strata, and renders native CT/reference/
prediction views into a new analysis directory. It requires the verified case02
geometry JSON copied under the supplied condition's author-only review folder.
Clinical context does not change reference labels or scoring. The inference
validator's reward is only schema/report validity; assess the actual claims,
uncertainties and evidence separately, field by field.

`compare.py` compares immutable per-reference identities and metrics and renders
the predeclared GT14 view. `trace_review.py` retains public statements, checks
reported exclusion points against private GT, and reconstructs native slice
coverage from explicit render commands without executing model-written code.
`plot_rejection.py` illustrates the newly observed GT2 rejection at the exact
reported coordinates; it is a post-hoc author figure. Use writable local
`MPLCONFIGDIR` and `XDG_CACHE_HOME` paths for these Matplotlib renderers.

The CT-only inference condition may legitimately leave exact diagnosis, recorded
demographics, dates and treatment history unknown. The context-supplied result
tests use of a restricted background block, not access to the unreleased clinical
reports. One patient and one new lesion attempt cannot establish causal effects.
