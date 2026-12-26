# SENTINEL — investigation protocol v0

SENTINEL is RELAY's investigation layer. Its job is to surface reviewable leads across separate reports, explain why each lead appeared, and preserve uncertainty. It is not a root-cause oracle.

## Current implementation

The current engine is deterministic and runs locally in the FastAPI backend. For each source report, it compares other reports using four explicit signals:

| Signal | Heuristic contribution |
|---|---:|
| Same reported location label | 0.35 |
| Same category | 0.15 |
| Shared descriptive terms | 0.07 per shared term, capped at 0.35 |
| Submitted within seven days | 0.15 |

Time proximity is supporting context only. It cannot create a candidate by itself: at least one substantive overlap (location, category, or descriptive terms) is required. Scores are capped at 0.95.

The separate related-report candidate list uses a lexical Jaccard score weighted at 0.85, with 0.05 supporting weights for matching location and category labels. It does not surface candidates below 0.20. The 41-pair benchmark evaluates this candidate matcher, not the investigation-brief scoring described above.

The score is a ranking heuristic, **not a probability, confidence calibration, or proof**. Reporter-entered place labels and categories may be inaccurate. Shared vocabulary can be coincidental.

## Investigation response

`GET /api/reports/{report_id}/investigation` returns:

- Engine/version identifier.
- Candidate report IDs and titles.
- Explicit evidence signals for each candidate.
- An interpretation label.
- Limitations that must be considered by a coordinator.
- Signal weights and an explicit `score_is_probability: false` marker.

SENTINEL never edits or merges source reports.

## Human review

A coordinator can record `related` or `not_related` with a required rationale using:

`POST /api/reports/{report_id}/relationships/{candidate_id}/review`

Decisions are stored independently and added to the source report's audit history. They do not merge records or assert a verified physical cause. The endpoint requires a coordinator or administrator role when configured staff authentication is enabled; the unauthenticated development fallback is a clearly documented demo administrator.

## Current benchmark

The repository includes 41 synthetic, author-labelled report pairs. The added cases deliberately include hard negatives: unrelated incidents sharing a building, category, or location label. The benchmark is a diagnostic check of the lexical candidate matcher at a fixed threshold; its labels have not been independently reviewed, and the corpus is not representative of a live campus. Treat every reported metric as a property of this small authored test set only. After reducing the weight of matching place/category metadata and requiring a minimum candidate score of 0.20, the fixed-threshold run reports precision 0.720, recall 0.900, specificity 0.667, and F1 0.800 (18 true positives, 7 false positives, 2 false negatives, 14 true negatives). The remaining errors are retained and printed by the benchmark; these figures are not an estimate of live-campus performance.

## Failure modes to test

- Similar words used for unrelated incidents.
- Different wording for the same underlying issue.
- Incorrect or overly broad location labels.
- Reports submitted days apart for one continuing incident.
- Multiple unrelated incidents in the same building.
- Deliberately misleading or duplicate submissions.
- Missing descriptions and sparse metadata.

## Next evaluation steps

1. Expand the labelled corpus beyond the tiny synthetic baseline. The benchmark reports precision, recall, specificity, F1, and concrete false-positive/false-negative examples at a fixed threshold.
2. Have multiple human reviewers label candidate pairs independently.
3. Report precision, recall, F1, and disagreement—not just an aggregate score.
4. Compare the heuristic against a simple keyword baseline.
5. Measure false-positive cost separately from missed relationships.
6. Only then evaluate model-assisted reasoning, with evidence citations and calibrated abstention.

Until those steps are complete, describe SENTINEL as an explainable investigation baseline, not an AI root-cause detection system.
