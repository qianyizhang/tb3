# Image-only paired CT pilot

The [pilot](../README.md) used two authorized attempts. Raw CTs,
reference masks, isolated images, freezes and saved outputs remain local.

The [instruction](instruction.md) is the complete task. Each model receives only
`baseline.nii.gz` and `followup.nii.gz`, plus this generic output contract. The
private [scorer](score.py) independently measures localization, mask agreement,
cross-visit edges and exact event groups. Its scalar Harbor reward measures only
artifact validity. [Synthetic checks](check_score.py) test those distinctions.

Current source/reference suitability has a scoped [instance-boundary question](../../examples/longitudinal-ct-instance-boundary-review.md).
Original task bytes and scores remain unchanged. This pilot is not task promotion.

## Historical controls and saved-output replay

- Preparation removed free text and verified unchanged values and geometry.
  The initial Docker build failed before a model ran. Tagging the existing
  image fixed a bare-ID lookup. Its digest was
  `sha256:3de5f01c3d98a0ed47c9c6ac2ef202807e2761e0ece826d0b514c994f033f107`.
- Both models had one attempt each with a 7200-second ceiling after oracle
  and no-op controls. Sol's diagnostic flag recorded the convention question
  without changing inputs or sharing results.
- `analyze.py` runs only the frozen private scorer against saved outputs, requires
  equal discrete outcomes and floating-point agreement within 1e-12 (with exact
  equality and any numerical differences recorded), and builds a new local comparison reader
  and static figures. Run with the existing `.venv-br037/bin/python`, setting
  `MPLCONFIGDIR=.cache/matplotlib`. It refuses to overwrite an existing review.
  It never launches a model.

Protocols: [Astra medium](../../experiments/longitudinal-ct-image-only-astra-medium/protocol.md)
and [Sol xhigh](../../experiments/longitudinal-ct-image-only-sol-xhigh/protocol.md).

Use the [lab handoff](../../README.md#independent-longitudinal-lab) for new studies.
