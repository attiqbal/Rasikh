# Math trap mapping: review sheet

`math_trap_mapping.csv` has one row per distinct wrong-answer reason in the Math bank (numbers replaced by `#`), 142 rows covering 3,867 wrong options. A script (`scripts/traps/math_trap_mapping.py`, `math-trap-proposal-v1`) proposes one of the 13 Math trap codes for each row; the codes and their meanings are the pages in `content/sat/traps/m-*.json` (see `docs/product/TRAPS_AND_PITFALLS.md`).

How to review (approved process, PERSONALIZED_LEARNING 4.1 A):
1. Read `pattern`, `example` and `proposed_code`.
2. Put the code you agree with in `reviewed_code` (copy the proposal if it is right, or choose another code), and add a short `reviewer_note` if you changed it.
3. Rows that are too vague to diagnose (for example "Off by one: a small arithmetic slip") stay `m-slip`; they should get better rationales later.

Re-running `python scripts/traps/math_trap_mapping.py propose` keeps the reviewer columns. Only rows with a `reviewed_code` are later written into items, as new item versions (invariant 4).
