# P03 retrospective follow-up lock

Written before inspecting V3 or V4 pixels in this follow-up, after V1/V2
review (d8dc24d8). This author has already seen the historical results report,
including the smaller V3 diameter, V3 FTV of about 1.65 cc and the pathology
outcome. No blinding or forecast credit. Pathology is excluded from the
analysis. Do not revise this record after opening later scans.

## Predictions

1. Preserve the [original prediction](../../findings/ispy2-paired-extent-audit.md#a-falsifiable-follow-up-target)
   for V3. The V2 candidate (373,325,64) should remain a distinct rounded
   enhancing maximum within 5 mm of its transferred position, on two adjacent
   slices, separate at 70% from the main bed. A vessel, merger or confident
   absence contradicts this. Predict persistence again at V4 as an extension.
2. Predict the more distant (>25 mm) qualifying volume falls below V2 in
   both V3 and V4, using a fixed physical region transferred from V2.
3. Predict that at least a quarter of that distant volume remains connected
   beyond the region in each follow-up (26 neighbors, extend search at
   least 5 mm past all faces). Test as a spatial proxy, never a vessel label.

## Matching and scoring

Process V3 then V4, both directly against V2. Register the local background
before evaluating signal. Transfer the V2 dominant center (384,303,63),
candidate and V2 source box by a common translation estimated in physical
space. Use normalized correlation in surrounding tissue on precontrast and
late postcontrast images separately, excluding a 10 mm radius around both
targets. Inspect glandular and vascular landmarks. Use the mean displacement
if both correlations reach 0.25 and estimates agree within 4 mm, otherwise
mark the primary match inconclusive. Check sensitivity to individual
estimates. A target with ambiguous morphology or conflicting plausible
matches stays inconclusive. No recentering on a new bright spot.

Use the same pre, second and fifth postcontrast phases as V2 if comparable
in sequence and sampling (within 20% of V2 relative acquisition offsets).
Use the region's rounded 60% of precontrast p95 floor, ≥70% early increase,
≥4 qualifying neighbors among 26 before clipping, positive late subtraction.
Check ±10 percentage points of floor fraction. Label incompatible or missing
data inconclusive. Report each of six calls separately. Preserve failed
predictions, exploratory checks and denominator. Accept no inference about
cancer from component identity or a change in signal.
