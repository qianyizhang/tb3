# Guided replay of the December 2 RCA tracing attempt

Open the generated HTML directly in a browser. Select a chapter to see the images returned to GPT-6.2 Sol/high and pseudocode summarizing its recorded commands. **Full image** opens the original sheet. **Source CTA** locates the work on an axial crop of the supplied scan.

In **Trace the main RCA**, switch to Source CTA and compare the first and revised path samples. In **Compare with GT**, toggle the submitted line and private annotation over the same voxels, or switch to an individual native slice. The submitted distal tip lies 13.82 mm from the annotation in 3D. The scorer credited 324 of 325 reference points within 1 mm. Distal annotation extent remains a separate anatomical question.

## Rebuild locally

From the repository root, with the pinned attempt and freeze available locally, run the following command. The existing BR-019 interpreter supplies NumPy, nibabel and Pillow.

```sh
.venv-br019/bin/python groups/tubular-anatomy/presentation/br041-replay/build.py .artifacts/br041-guided-replay/index.html
```

The [case chapters](chapters.json) own commentary, pseudocode, trace-step selection and representative panels. The [builder](build.py) verifies source hashes, pairs image returns with the recorded calls, and transforms both curves through the inverse input affine. The [player](../../../../presentation/agent-replay/player.html) handles chapter playback, full sheets, native slices, overlays and a script-free reading view. The generated page includes the selected evidence and works offline. Keep it local with the research artifacts.

The source views are retrospective crops. The first and revised path dots reproduce every fifth voxel printed by the solver. Single slices show geometry within half a native voxel of the selected plane. Slabs project the brightest CT intensity and the in-slab geometry independently. The distance score uses the original 3D points.

The frozen [task metadata](../../experiments/br041/reproduction/cases/named-rca/task/task.toml) mentions gap repair, CPR and mesh. The [solver instructions](../../experiments/br041/reproduction/cases/named-rca/task/instruction.md) and [scorer](../../experiments/br041/reproduction/cases/named-rca/task/tests/score.py) define the tracing task shown here.
