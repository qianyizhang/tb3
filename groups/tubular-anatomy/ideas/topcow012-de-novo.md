+++
schema_version = 2
kind = "idea"
id = "topcow012-de-novo"
group_id = "tubular-anatomy"
title = "How much of each arterial tree survives a from-scratch read?"
idea_state = "exploring"
source = "codex://threads/01a2c797-ef7b-7c91-986f-bdcc66bd3341"
+++

# How much of each arterial tree survives a from-scratch read?

Can a single blinded paired read recover arterial extent, names, continuity and cross-scan alignment?

## Prior findings

The [earlier paired read](../findings/cow-pair-v1-results.md) described supply routes. It did not test voxel recovery. The [user decision](../decisions/decision-8872c0484ce043e3.json) authorized one new blinded [reconstruction](../experiments/cow-scratch-v1/protocol.md).

## Result

The [private comparison and receipt](../findings/cow-scratch-v1-results.md) show some same-name overlap for all reference-present classes but many extra components. Treat route continuity and annotation extent separately.

The [v1 reference audit](../findings/cow-scratch-v1-reference-audit.md) supports additional paths in the frozen maps but leaves their total accuracy unresolved. Preserve the distinction between omitted annotation, segment name, missed extent and competing venous labels.

## Reopen when

Independent review can adjudicate additional branches or a separately authorized unseen pair can test transfer. No more attempts are queued.
