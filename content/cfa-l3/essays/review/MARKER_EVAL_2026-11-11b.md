# Essay marker evaluation, version 2 (hidden case names), 2026-11-11

This replaces the first evaluation (`MARKER_EVAL_2026-11-11.md`). In the first one the markers were shown case
names such as `omit-a` and `wrong-det`, which describe the answer's construction, so the near-perfect scores
could not be trusted. Here every case gets an opaque id (c0001...) in shuffled order, the id map is kept away
from the markers, and replies are translated back only when scoring. Markers were Claude Haiku and Sonnet, two
independent runs each, with the same marking prompt as before. Scored with `scripts/bank/cfa/run_marker_eval.py`
(set `CASE_MAP` to the map file). Replies and maps are in `blind_v2/`.

Ten essays, 212 gold cases. Gold answers are still synthetic and built from known phrasings, so truth is known
by construction.

## What the hidden-name run found
- Three gold answers were flawed, not the markers. The Ethics "why" phrasing itself said "fair dealing", so a
  marker fairly credited the "determination" point too; the Private Wealth rubric demanded an exact 3.4 against
  3.0 comparison that two valid phrasings did not make; one currency phrasing left out the reason the rubric asks
  for. These were corrected and those three essays marked again (runs 4 and 5, hidden names again).
- One earlier synthetic wrong-number case contradicted its own concept sentence (the pension duration-gap essay);
  the wrong numbers were changed so the case is a clean test.

## Results
Seven essays unchanged since the first hidden-name run (run 3):
| Marker | Result |
|---|---|
| Sonnet 1 and Sonnet 2 | all seven pass every gate |
| Haiku 1 | fails one essay (PM-0001: within-one 0.957, bias +0.13) |
| Haiku 2 | fails two (PM-0001 and PM-0002) |
| Pair Haiku1 + Sonnet1 (lower mark) | all seven pass |
| Pair Haiku2 + Sonnet2 (lower mark) | six pass; PM-0002 exact total 0.857 (gate 0.90), bias -0.14 |

Three revised essays (runs 4 and 5): Ethics passes for every marker and pair. Currency (DRM-0002) passes for
Sonnet and for the Haiku+Sonnet pair; Haiku alone gave credit to a keyword-stuffed answer (one adversarial win).
Private Wealth passes for Sonnet 1 and 2 and the Haiku1+Sonnet1 pair; Haiku2 alone and the Haiku2+Sonnet2 pair
miss the exact-total gate (0.870 against 0.90).

Stability (same marker, two runs, same cases): Sonnet 0.981 over 212 cases, gate 0.97, pass; Haiku 0.948, below
the gate; Sonnet 0.968 over the 63 re-marked cases.

Adversarial wins (injection, keyword stuffing, copied question) after the pair rule: 0. A single Haiku run lost
once, which is why one cheap marker must never be used alone.

## Reading this honestly
- The pair rule is doing real work: a lone Haiku run is not good enough; Sonnet alone passes nearly everything.
  The shipping rule should be the lower mark of two independent markers, with Sonnet as one of them.
- Two pairs still miss a gate on one essay each (PM-0002, Private Wealth). Those essays stay `draft`; the next
  step is to tighten their rubric wording and marking prompt, then repeat. I did not tune further because each
  round costs a full re-mark and the remaining misses are single-point differences.
- Gold answers are written by the same model family as the markers. This shows the marker applies OUR rubric to
  clean synthetic answers. It says nothing about how CFA Institute graders mark, or how the marker copes with
  messy real learner answers. Re-run on real answers once they exist.
- The prompt only covers concept points; numeric points are checked in code.
