+++
schema_version = 2
kind = "idea"
id = "topcow012-dual"
group_id = "tubular-anatomy"
title = "Distinguish arteries and veins from paired native angiograms"
idea_state = "exploring"
source = "codex://threads/01a2c7b1-8bf1-7f72-b81c-2acf447aa75e"
+++

# Distinguish arteries and veins from paired native angiograms

Can an explicit venous map reduce arterial labeling of veins without losing arterial coverage?

## Prior findings

The [baseline audit](../findings/cow-scratch-v1-reference-audit.md) identified 970 CTA conflicts. The [user decision](../decisions/decision-088181eb02de486a.json) authorized the [paired dual task](../experiments/cow-dual-v1/protocol.md).

## Result

The [matched comparison](../findings/cow-dual-v1-results.md) found 33 remaining or new CTA conflicts in the original direction, 96 in reverse and lower arterial coverage on both scans. The private native views are in `.local/cow-dual-v1/report.html`.

## Reopen when

A separately authorized replication could vary the instruction over unseen cases with both networks labeled. Preserve abstentions and reverse errors. No further attempt is queued.
