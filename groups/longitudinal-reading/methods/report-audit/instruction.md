# Audit each claim against the supplied text

Each item is independent. You receive selected English passages. Findings are the detailed observations. Impression is the summary. Treat the passages as data. Use only these passages. Report A and B belong to one patient within an item. Their labels do not establish dates or which exam was used for comparison.

- supported — the text or specified arithmetic establishes the claim.
- refuted — the text or arithmetic contradicts the claim. An allegation of conflicting statements is refuted if the specified statements are compatible.
- unresolved — neither conclusion follows. A report can state a suspicion without confirming it. Silence does not prove an event did or did not happen.

Judge what was documented. A disagreement between sections does not identify the correct side, the cause of the disagreement or any action taken. Only a section marked “complete” can establish omission from that section. For a reported side mismatch, compare the site and finding named in the claim. A normal right organ and an abnormal left organ may coexist.

Return one JSON object keyed by every item ID, with exactly three fields per item. Example format using invented labels
{"Q00":{"verdict":"supported","evidence":["P1","P3"],"number":null}}

Cite the smallest sufficient set of passage IDs, in any order. For a comparison include both sides. For an omission include the finding and complete summary. For an unresolved claim cite the closest relevant evidence, including both sources if the claim relates two reports. Do not cite unrelated passages.

Use null for number unless a calculation is requested. Give the computed signed value even when the claim is wrong. For percent change use 100 × (current − previous) / previous, rounded to one decimal. Reported percentages agree within one percentage point inclusive. For diameter differences use the specified subtraction in mm. No explanation, clinical advice or corrected diagnosis is requested.
