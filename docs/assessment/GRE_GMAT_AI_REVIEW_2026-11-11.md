# GRE and GMAT bank: delegated AI approval (2026-11-11)

Atif said "go for AI approval" on 2026-11-11, following his 31 Oct delegation for the SAT bank
([DELEGATED_REVIEW_2026-10-31.md](DELEGATED_REVIEW_2026-10-31.md)). No human has read these items. The two-human rule is
waived, not met, and every approval is **provisional** until pilot response statistics exist. Approved items are recorded
as `Atif (delegated, AI-verified)`, method `ai-blind-solve-v3`.

## Result

| Exam | Items | Approved | Held (stay draft) |
|---|---|---|---|
| GRE | 2,166 | 2,084 | 82 |
| GMAT | 2,292 | 2,189 | 103 |

Records: `content/gre/review/approvals-2026-11-11.json` and `content/gmat/review/approvals-2026-11-11.json`. Each lists the
exact approved version of every item and the reason for every held item. `scripts/bank/gre_gmat/build.py` stamps
`approved` only on a version named in a record (an edit makes a new version and sends the item back to draft,
invariant 4). `scripts/review/make_approvals_gg.py` writes the records; `scripts/review/delegated_audit_gg.py` holds the
automated gates.

## What was checked

1. **Automated gates on every item**: schema, formatting artefacts (double signs such as `- -9`, "and and", "salarys",
   "copys", stray braces), answer-length cue on verbal multiple choice (key at least 1.3 times the next longest), distinct
   options, provenance, copyright declaration, exact duplicate text (the later copy is held).
2. **A fresh blind solve of all 4,458 items** against the current text, with no keys, by Sonnet 5.5 (53 sheets). 4,434
   matched the key. The 24 that did not were adjudicated by hand: for 3 the key was right and the solver wrong
   (GM-QR-03-S109, GM-QR-01-G011, GRE-QR-06-G001), so they stay approved; the other 21 are held.
3. **Earlier solves**: 2,375 items also had earlier blind solves (Sonnet, Fable, Haiku, 2026-11-11). Where an earlier
   Sonnet or Fable solve disagreed with the current key the item is held (60 items); Haiku-only disagreements are
   ignored because Haiku is a weak judge of hard items.
4. **Quant keys** come from exact arithmetic in the generators (Fractions, enumeration), not from the solver.
5. **Holds from solver flags**: AMBIGUOUS or BROKEN notes (9 items, for example a table that is not shown, a tie for
   "highest", two defensible strengthen options) and one garbled tolerance wording ("any loaf less than 11 g of that
   passes", 10 items).

Data and scripts: `/mnt/project-files/review/gre-gmat-ai-approval-2026-11-11/` (sheets, answers, comparison, gates).

## Mock forms

Forms are assembled from the bank at run time, so mocks are a property of the approved pool
(`scripts/bank/mock_capacity.py`). Full mocks from approved items alone (after round 2): **GRE 19, GMAT 10** (SAT 6).
`tests/test_ai_approved_mocks.py` builds two disjoint full forms per exam from approved items only and checks that every
item in them is approved.

## Limits to know

- One AI family solved everything. Sonnet's agreement is evidence, not proof; the hard band and verbal items with
  several defensible options are where a human or outside model would most likely disagree.
- Difficulty bands are author estimates (shifted one band down on 2026-11-11), not data.
- Solvers set confidence 3 on nearly everything, so "confident" carries no extra signal.
- Round 2 (below) made GRE and GMAT live in `content/exams.json`; nothing is deployed until Atif says so.

## Round 2 (2026-11-12): rewrite, re-review, go live

Atif: "rewrite and rereview all the pending questions, gre gmat scoring design looks fine. make them live".

- 185 held items handled: 101 hand-written items rewritten as new versions (draft, version+1); 36 template items fixed
  in the generators (plural nouns, "of the rest", tolerance wording, minus signs); 43 exact duplicates retired
  (`retired-2026-11-12.json`, GRE 14, GMAT 29); 5 gate false positives (legitimate maths notation) waived by hand.
- The 137 rewritten or fixed items were solved blind, without keys, by two models (Sonnet 5.5 and Fable 5). 134 matched
  the key with no flag and were approved (`approvals-2026-11-12.json`), plus the 5 waived items.
- **Held (3):** GM-DI-04-D002 (Sonnet disagreed on a two-part answer), GM-VR-03-P023 and GRE-VR-03-X025 (both solvers
  flagged them AMBIGUOUS). They stay draft and need a human rewrite.
- Result: GRE 2,151 approved, GMAT 2,261 approved, 3 draft, 43 retired.
- Scoring design signed off by Atif on 2026-11-12. GRE and GMAT are `live` and `listed`.
- Scripts: `scripts/review/make_approvals_gg_round2.py`. Same limits as above apply (one AI family, bands are estimates).

## Still needs Atif

- Deploy: the code is on the branch; deploying to the server needs his explicit go-ahead.
- Still SAT-only per ADDING_AN_EXAM.md: traps, videos, study plans (check what the app shows for GRE/GMAT).
- Decide on the 3 held items; spot-check by a human or outside model remains the best extra evidence.
