# Audit a claim against report text

Given an allegation and numbered excerpts, decide whether the words support it, refute it or leave it unresolved. Cite the passages that make the difference. This group method builds two private development packets and grades answers offline. It has no model launch condition and does not change BR-018.

## What the benchmark measures

The first CT-RATE set uses 12 distinct patients. Each form contains one claim per patient. Its counterpart changes the question while keeping the passages fixed. Selection removes whole-report search. The agent must resolve site, side, negation, scope, timing and uncertainty. Three items per form also require arithmetic.

Only the selected form's `instruction.md` and `items.json` are inputs. No scans, specialist tools, external retrieval, source identifiers, answers or explanations are supplied. See the [exact prompt](instruction.md). A valid response looks like this illustrative single item.

```json
{"Q00":{"verdict":"refuted","evidence":["P2","P4"],"number":null}}
```

For example, a normal organ on one side and a mass on the opposite side are compatible. The presence of two side words alone cannot establish an error. The private reader shows actual input first and discloses proposed answers separately.

## Reference and scoring

The source is the locally supplied English [CT-RATE training file](https://huggingface.co/datasets/ibrahimhamamci/CT-RATE). The [paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13658014/) describes translation. The source owner retains the CSV, private spec, answer keys and case walkthrough locally under the dataset terms. The upstream revision is unknown. A new checkout needs those private inputs.

1. Read the relevant report context and identify the narrowest claim. Record source fields, zero-based half-open character ranges in decoded CSV cells, hashes, alternative sufficient citation sets and a rationale. Only entire cells may be tagged complete.
2. Verify file and excerpt identity, agreement across reconstructions, one patient per pair, distinct patients across pairs and unchanged evidence between forms. The host key preserves one-based record numbers after the header. Keep the key and walkthrough outside solver access.
3. Independently recheck numerical operands against the cited vessel, target and timepoint. The grader computes the requested number from curated operands. Semantic labels are author judgments. No keyword detector or model judges the answer.
4. Before promotion, have another reviewer answer from the blind packets, check disagreements in the source and record alternatives or exclude ambiguous items in a new revision. A text conflict does not identify the true clinical finding. This pilot has no independent sign-off.

The [grader](audit.py) reports verdict, exact unordered evidence set, numeric accuracy where requested, and joint success. A pair succeeds only if both forms are fully correct. Report both component counts and paired results. Invalid submissions, missing cases or altered inputs stop evaluation. Keep such failures separate from agent findings. No population inference, clinical error rate or capability result follows from the development controls.

## Private replay

From the repository root with the project environment active, choose a fresh private destination. Input selection and authored references stay outside Git. The two forms must be answered in independent contexts with no access to the other form, prior answers, private source or host tree. The file layout enables isolation but does not enforce a runtime sandbox.

```sh
method=groups/longitudinal-reading/methods/report-audit
private=.local/report-audit
python3.12 "$method/check.py"
python3.12 "$method/audit.py" build .local/datasets/ct-rate/train_reports.csv "$private/spec.json" "$private/rebuilt"
python3.12 "$method/check.py" "$private/rebuilt"
python3.12 "$method/audit.py" grade "$private/rebuilt" A answers-a.json --other-answer answers-b.json
```

The last command expects previously collected answers. The [regressions](check.py) use synthetic data by default and can check both private forms without inference. They exercise changed source, partial summaries, malformed answers, incorrect verdicts, overcitation, numerical substitutions, copied answers and input drift. Reference round trips check implementation consistency only.
