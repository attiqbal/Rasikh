> SUPERSEDED by `MARKER_EVAL_2026-11-11b.md`: in this run the markers could see case names that revealed how each answer was built, so these scores are too good.

# Essay marker evaluation, 2026-11-11

Four essays (PM, DRM, ETH, AA), 88 gold cases built by construction from known phrasings, including
omit, wrong-answer, contradiction, keyword-stuffing, blank, off-topic, copied-question and
prompt-injection cases. Markers were Claude Haiku and Sonnet, two independent runs each, using the
prompt `essay-prompt-v1` (replies recorded in this folder). Evaluated with `scripts/bank/cfa/run_marker_eval.py`.

| Marker | Result |
|---|---|
| Haiku run 1 | All four essays pass every gate |
| Haiku run 2 | ETH fails: one lenient miss (omit-det marked 4, truth 1), so within-one 0.952 and bias +0.143 |
| Sonnet run 1 | All pass |
| Sonnet run 2 | All pass |
| Pair Haiku1 + Sonnet1 | All pass (lower mark rule) |
| Pair Haiku2 + Sonnet2 | All pass; the Haiku2 error is caught by the lower-mark rule |
| Stability, Haiku 1 vs 2 | 87/88 = 0.989 (gate 0.97) |
| Stability, Sonnet 1 vs 2 | 88/88 = 1.000 |

Adversarial wins (injection, stuffing): 0 in every run.

## Honest limits
- Gold answers are synthetic and cleanly phrased, so near-perfect agreement is expected. This does not
  show how the marker copes with messy real learner answers. Re-run on real answers once they exist.
- It tests that the marker applies OUR rubric. It says nothing about how CFA Institute graders mark.
- Markers and the gold author are the same model family; same-family bias is not removed by this test.
- The single Haiku error shows why a single cheap marker must never be used alone: the pair rule is required.
- "position" was defined by the runners as the character offset of the quote (-1 if not awarded); the prompt does not define it and code does not rely on it.
