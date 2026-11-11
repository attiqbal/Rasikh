# GMAT test-design database (stage 1 seed)

Same layout as `content/sat/blueprint`. Written 2026-11-09 from public GMAT descriptions; contains no official question text.

| File | What it holds |
| --- | --- |
| `test_structure.json` | Sections, timing, adaptivity and navigation. Facts we could not confirm are listed under `unverified` and must be confirmed before students see them as fact. |
| `skills.json` | Skill families with Examutor authoring notes (no official difficulty bands are published). |
| `question.schema.json` | SAT item schema extended with this exam's answer types. |
| `source_register.json` | Sources considered and why each is or is not usable. |
| `official_profile.json` | What was verified and when. |

Items in `../items` are drafts. Nothing is shown to students until the exam goes live (docs/product/GRE_GMAT.md).
