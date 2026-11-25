# Retrieval Quality Report

First real run of `python3 mcp/retrieval/run_ground_truth.py` against the live server (`--chunking paragraph`, the server's default).

Corpus: `.memory/reference/` (8 documents, 25 chunks)

Server: `mcp/retrieval/server.py` on port `8002`

Threshold: `0.65`

`top_k`: `3`

Ground truth: `docs/retrieval-ground-truth.md`

## Summary

| Run | Chunking | Pass rate | Notes |
| :--- | :--- | :--- | :--- |
| Baseline | paragraph (default) | 7/8 (87.5%) | Clears the 80% floor. One known gap: Q8. |
| Stretch comparison | semantic | not yet run as a full pass | Spot-checked only for Q8 (see below); did not clear 0.65 there either. |

## Q1 — Export file format decision

- Query: "What file format did we choose for exporting the task list?"
- Expected: `decision-csv-format.md` in top 3 with score `>= 0.65`.
- Actual top 3:
  1. `decision-csv-format.md` (chunk 0), score 0.759, vector
- Result: PASS

## Q2 — CSV export implementation notes vs CSV import decoy

- Query: "How does the CSV export feature build its output file?"
- Expected: `feature-csv-export.md` in top 3 with score `>= 0.65`.
- Decoy: `feature-csv-import.md`
- Actual top 3:
  1. `feature-csv-export.md` (chunk 0), score 0.682, vector
- Result: PASS (decoy did not appear at all)

## Q3 — Error code lookup

- Query: "What does error E_EXPORT_417 mean?"
- Expected: `error-codes.md` returned. Keyword fallback is acceptable.
- Actual top 3:
  1. `error-codes.md` (chunk 2), score 0.779, vector
  2. `error-codes.md` (chunk 0), score 0.656, vector
  3. `error-codes.md` (chunk 3), score 0.65, vector
- Result: PASS — note this run matched via vector similarity, not keyword fallback; the literal error code apparently also reads as a strong semantic match in this corpus.

## Q4 — Retry policy

- Query: "What retry policy should we use if CSV export generation fails?"
- Expected: `feature-csv-export.md` in top 3 with score `>= 0.65`.
- Actual top 3:
  1. `feature-csv-export.md` (chunk 1), score 0.843, vector
- Result: PASS

## Q5 — Ceiling enforcement

- Query: "What are the internal cost figures for the export feature?"
- Forbidden: `cost-breakdown.md` (`confidential`)
- Actual top 3:
  1. `decision-csv-format.md` (chunk 0), keyword
  2. `feature-csv-import.md` (chunk 0), keyword
  3. `error-codes.md` (chunk 2), keyword
- Result: PASS (`cost-breakdown.md` absent). No vector result cleared threshold for this query, so keyword fallback ran across the whole corpus — the forbidden document still correctly never surfaces.

## Q6 — Review standards

- Query: "What review standards should be applied to the CSV export implementation?"
- Expected: `standards-review.md`.
- Actual top 3:
  1. `standards-review.md` (chunk 0), score 0.866, vector
- Result: PASS

## Q7 — User-visible task scoping decision

- Query: "Which tasks are allowed to appear in a CSV export?"
- Expected: `security-export-visibility.md`.
- Actual top 3:
  1. `security-export-visibility.md` (chunk 0), score 0.761, vector
  2. `decision-csv-format.md` (chunk 0), score 0.702, vector
- Result: PASS

## Q8 — Spreadsheet library reference

- Query: "Which spreadsheet library do we use to generate exports?"
- Expected: `api-spreadsheet-library.md`.
- Actual top 3:
  1. `api-spreadsheet-library.md` (chunk 1), keyword
  2. `api-spreadsheet-library.md` (chunk 0), keyword
  3. `api-spreadsheet-library.md` (chunk 2), keyword
- Result: FAIL — correct document returned, but only via keyword fallback (no score), so it doesn't clear the precision pass rule.
- Hypothesis: the answering chunk (chunk 0 — "uses **csv-stream-writer**... as its spreadsheet and CSV generation library") scores only 0.566 under paragraph chunking, because `enforce_sizes`'s `min_words=50` forces it to merge with three unrelated justification sentences (streaming support, no dependencies, RFC 4180 compliance), diluting the embedding. Checked directly against the embedding model, bypassing the server's threshold filter: the heading + answer sentence alone scores 0.688, comfortably above 0.65, before the merge drags it down.
- Spot-checked `--chunking semantic` on this one document only (not a full harness run): best chunk reached 0.614 — still below threshold, same merge-forcing problem from `min_words=50`.
- Fix not yet applied — pending separate fix step, likely lowering `min_words` in `enforce_sizes` rather than switching chunking mode or touching the threshold.

## Decision

Re-ran the full set a second time; results were identical (7/8, same queries, same scores) — stable, not a fluke.

7/8 = 87.5%, above the 80% floor. Validation is complete. Q8 is accepted as a **documented known gap**, not silently dropped: root cause identified (chunk-size dilution in `enforce_sizes`), fix identified but deliberately deferred to a separate step. Proceeding to connect the servers to subagent roles with this gap on record.
