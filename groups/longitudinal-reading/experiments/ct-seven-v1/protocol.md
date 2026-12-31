# Seven matched CT examinations

Can an uncued longitudinal reader connect observations that are missing or
ambiguous when seven independent single-exam reports are pooled?

The user authorized one series of seven matched CT-RATE v2 training volumes
and eight diagnostic reads. The user approved the official gated source after
the mirror refused anonymous access, and permitted selected de-identified
views, measurements and acquisition metadata including study dates to reach
OpenAI Codex for this study and review. Keep files and results private.

## Before reading

Join by full volume filename. Check dates, scanner, reconstruction, dimensions,
spacing, orientation, coverage and scaled intensities against metadata and
images. Verify hashes, suppress gzip identifiers and retain native coordinates.
Keep the mapping, hashes and source reports outside every solver.

Use the [single-exam instruction](../ct-open-read-v1/protocol.md) unchanged
for each individual. The joint reader receives all seven scans, dates and
technical metadata, with a neutral request to compare the entire series.
No reader gets other answers, reports, clinical context or target cues.

Use one fresh isolated GPT-6.3 Astra high session per condition and exam, one
hour each. Verify the pinned client and image route with a synthetic shape
first. Use a model-only proxy, dropped capabilities and a separate offline
verifier. The diagnostic delivery criterion is a regular, non-symlink report
with at least 80 stripped characters. No clinical grade or medical retry.

The initial synthetic route check used GPT-6 Astra high per handoff. Before
any medical read the user specified GPT-6.3 Astra high. Preserve the first
check separately and require a fresh catalogue and synthetic image pass at
the corrected setting. Only the latter setting is eligible for medical reads.

## Review plan

Lock original answers and an independent image review before opening the
comparison. Inventory candidates from each channel including the translated
reports. Compare the union of single reads with the joint read for supported
site mentions, native locations and temporal links. Keep cohort selection,
hindsight discoveries and post-comparison measurements explicit. For each
candidate check nearby slices, site, shape, alternative matches and field of
view. Report measurement method, units and sensitivity. Separate uncertain
identity, lack of coverage, absence on review and silence in a report.

One selected person, unequal total reading budgets and imperfect references
preclude accuracy estimates, causal comparisons and clinical adjudication.
Keep evidence and verification under `.local/ct-seven-v1/`.

## Route observations

The original synthetic task passed at GPT-6 Astra high. The first GPT-6.3
Astra high attempt stopped at the fresh catalog check before inference.
The zero from the file verifier describes a missing file during that
infrastructure error. A fresh isolated GPT-6.3 Astra high attempt after
the downloads completed returned the synthetic image, wrote the correct
shape by shell and passed the separate verifier. These are route checks only.

## Launch amendments and evidence boundaries

The prelaunch protocol above describes the initial authorization. The
default Colima data disk filled before any medical run. The user authorized
an increase from 50 to 100 GiB and unused build cache cleanup. The images
were rebuilt as needed and their solver-visible data hashes verified.

The user subsequently authorized one replacement for C after a timed-out
turn delivered no report. Keep that first attempt as an infrastructure
observation. A new catalog check when no turn began is also separate from
a model result. Never replace a delivered report.

The user permitted adaptation of the isolated orchestration fix. Five
attempts for the joint case stopped at catalog lookup without a turn.
The new toyguard and atlasguard tasks use the preflight file from
`a1a28f67`. The base, client version, prompt, metadata, NIfTI files,
network, capabilities, timeouts and verifier sources match their respective
earlier packages. Only the launcher file and rebuilt image IDs differ.
The new synthetic test passed with a returned image and correct shell answer.
One guarded joint launch exhausted three probes before a fresh attempt
delivered the report. These observations do not estimate reliability.

The host recorded image observations before comparison. The private review
selects seven provisional tracks and 18 visible site–date pairs. Check
explicit exam-specific point anchors within 12 mm in three dimensions,
repeat at 8 mm and inspect competing anatomical explanations. A grouped
description or slice range can support a regional finding without uniquely
identifying a focus. Keep these separate in reporting. This endpoint is
exploratory, established before reading the locked answers, after reviewing
the images. No disputed diagnosis is resolved by the delivery verifier.

The first D turn also timed out without a report after repeated stream
interruptions. The user separately authorized one blinded replacement
for D on the identical frozen task. The other seven reports were hashed
before this launch and had not been opened for comparison. Keep the two
timeouts visible and distinguish them from the cases rejected before
inference and from delivered reports.

## Bounded D recovery and closeout

The authorized D replacement also timed out. The user delegated completion
decisions through the coordinating session. The coordinator allowed up to
two more fresh turns for D only after a confirmed transport failure, no
answer, no live writer, verification of the seven existing locks and
qualification of any changed wrapper. The assistant verified the terminal
receipts. Both D sessions had structured WebSocket-to-HTTPS fallback events
without a completed turn or answer. A timeout alone would not establish
this. No delivered read was replaced.

The private toywatch and agatewatch tasks used the preflight and transport
watchdog from `b4d03ce9`. The input NIfTI, instruction, runtime base,
capabilities, memory, network, timeout and verifier files matched the
original D condition. The synthetic test passed and the first recovery turn
delivered D. No second turn was used. This demonstrates delivery on one
session, without establishing a causal improvement in network reliability.
The shared launcher and integration branch were left untouched.

All eight original reports were locked before comparison. The seven earlier
hashes matched. The [study finding](../../findings/ct-seven-v1-results.md)
records the point checks, limitations and effort. This study is closed.
No further runs are authorized by this protocol.
