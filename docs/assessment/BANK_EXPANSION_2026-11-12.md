# Question bank expansion, 2026-11-12

Goal: question banks deep enough for every exam (SAT, GRE, GMAT, CFA I-III), with provisional approvals so the full mocks can be served from approved items.

## Coverage

Full mocks the bank can fill (`scripts/bank/mock_capacity.py`; CFA uses `scripts/bank/cfa/bank_readiness.py`).

| Exam | Full mocks from approved items, before | After |
|---|---|---|
| SAT | 6 | 19 (math alone 28) |
| GRE | 0 approved (8 with drafts) | 20 |
| GMAT | 0 approved (8 with drafts) | 17 |
| CFA L1 | all topics above one mock, mostly draft | all 10 topics OK, 860 approved items |
| CFA L2 | same | all 9 topics OK, 452 approved items |
| CFA L3 | item sets short in places | item sets OK, 168 approved; essays still SHORT (AA, ETH, PC, each pathway) |

## Method

1. Authored about 1,050 new original items (GRE quant/verbal, GMAT quant/verbal/DI/TA, CFA L1 conceptual, L2 and L3 item sets) from skill briefs. No official or provider text.
2. Key-free sheets went to independent solvers (Sonnet 5.5 and Fable 5). An item is approved only when both agree with the key and neither flags it. Haiku never counts.
3. Automated gates: schema, artefacts, length cues, duplicates. Ambiguous CFA sets were dropped whole.
4. SAT: 1,597 drafts approved, 59 held (37 solver disagreement or flag, 21 length cue, 1 gate); see `content/sat/review/approvals-2026-11-12.json`.
5. Approvals are recorded per item version in `content/<exam>/review/approvals-*.json`. CFA items now follow the same rule (`scripts/bank/cfa/approvals.py`, test `test_cfa_approvals.py`).

## Limits

- Approvals are provisional: AI solvers only, no human reviewer, and both solvers share a model family. AI solvers are a biased difficulty judge, so difficulty tags are unchecked against real learner data.
- 59 SAT drafts stay held.
- CFA L3 essays are still too few for a full mock on every pathway; the essay marker remains a labelled practice mark (ADR 0002).
- Nothing is deployed.
